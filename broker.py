"""Per-job request policy for the renderer transport."""
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from typing import NamedTuple


class Response(NamedTuple):
    status: int
    media: str
    location: str | None
    body: bytes
    headers: dict | None = None
    wire_bytes: int | None = None

class Blocked(ValueError):
    pass

class Broker:
    def __init__(self, start, reader, alias_reader=None):
        self.entry_url=start
        self.entry_reader=reader
        self.start=start
        self.origin=self.origin_of(start)
        self.read=reader
        self.alias_reader=alias_reader
        self.deadline=time.monotonic()+120
        self.count=0
        self.remaining=20*1024*1024
        self.robots=None

    @staticmethod
    def origin_of(url):
        u=urlsplit(url)
        return u.scheme,u.hostname,u.port or (443 if u.scheme=="https" else 80)

    def bounded(self,url,reader=None):
        if time.monotonic()>self.deadline or self.count>=300 or self.remaining<=0:
            raise Blocked("Job budget exhausted")
        if reader is None and self.origin_of(url)!=self.origin:
            raise Blocked("Cross-origin resource")
        self.count+=1
        response=Response(*(reader or self.read)(url,self.remaining))
        self.remaining-=len(response.body)
        if self.remaining<0: raise Blocked("Transfer budget exceeded")
        return response

    def load_policy(self):
        policy_url=urljoin(self.start,"/robots.txt")
        for _ in range(6):
            policy_reader=None
            if self.origin_of(policy_url)!=self.origin:
                if not self.alias_reader or not self.is_www_alias(policy_url):
                    raise Blocked("Robots policy redirected outside the permitted origins")
                policy_reader=self.alias_reader(policy_url)
            response=self.bounded(policy_url,policy_reader)
            status,location,body=response.status,response.location,response.body
            if status not in (301,302,303,307,308):
                break
            if not location:
                raise Blocked("Robots policy redirect has no destination")
            policy_url=urljoin(policy_url,location)
        else:
            raise Blocked("Robots policy redirect limit reached")
        if status not in (404,410,200):
            raise Blocked(f"Robots policy returned HTTP {status}")
        if len(body)>512000:
            raise Blocked("Robots policy exceeds the size limit")
        policy=RobotFileParser()
        policy.parse(body.decode("utf-8","replace").splitlines() if status==200 else [])
        if policy.crawl_delay("AgentSpeed") or policy.request_rate("AgentSpeed"):
            raise Blocked("Crawl pacing unsupported")
        self.robots=policy

    def is_www_alias(self,url):
        scheme,host,port=self.origin_of(url)
        original=self.origin[1]
        return (scheme=="https" and self.origin[0]=="https" and port==self.origin[2]==443
                and host in ({"www."+original} if not original.startswith("www.") else {original[4:]}))

    def resource(self,url,method="GET",*,document=False):
        if method!="GET": raise Blocked("Read-only collection")
        if document and url==self.entry_url:
            self.start=self.entry_url
            self.read=self.entry_reader
            self.origin=self.origin_of(self.start)
            self.robots=None
        if self.robots is None: self.load_policy()
        wire_bytes=0
        entry_document=document and url in (self.start,self.start.rstrip("/")+"/")
        for _ in range(6):
            if not self.robots.can_fetch("AgentSpeed",url): raise Blocked("Robots restriction")
            response=self.bounded(url)
            status,location=response.status,response.location
            wire_bytes=wire_bytes+response.wire_bytes if wire_bytes is not None and response.wire_bytes is not None else None
            if status in (301,302,303,307,308):
                if not location: raise Blocked("Incomplete redirect")
                url=urljoin(url,location)
                if entry_document and self.alias_reader and self.is_www_alias(url):
                    self.read=self.alias_reader(url)
                    self.start=url
                    self.origin=self.origin_of(url)
                    self.load_policy()
                continue
            if status!=200: raise Blocked(f"The site returned HTTP {status}")
            return url,response._replace(wire_bytes=wire_bytes)
        raise Blocked("Redirect budget exhausted")
