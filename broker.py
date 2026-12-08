"""Per-job request policy for the renderer transport."""
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from transport import fetch

class Blocked(ValueError):
    pass

class Broker:
    def __init__(self, start, reader=fetch):
        self.start=start
        self.origin=self.origin_of(start)
        self.read=reader
        self.deadline=time.monotonic()+120
        self.count=0
        self.remaining=20*1024*1024
        self.robots=None

    @staticmethod
    def origin_of(url):
        u=urlsplit(url)
        return u.scheme,u.hostname,u.port or (443 if u.scheme=="https" else 80)

    def bounded(self,url):
        if time.monotonic()>self.deadline or self.count>=300 or self.remaining<=0:
            raise Blocked("Job budget exhausted")
        if self.origin_of(url)!=self.origin:
            raise Blocked("Cross-origin resource")
        self.count+=1
        status,media,location,body=self.read(url,self.remaining)
        self.remaining-=len(body)
        if self.remaining<0: raise Blocked("Transfer budget exceeded")
        return status,media,location,body

    def load_policy(self):
        policy_url=urljoin(self.start,"/robots.txt")
        status,_,_,body=self.bounded(policy_url)
        if status not in (404,410,200) or len(body)>512000:
            raise Blocked("Robots policy unavailable")
        policy=RobotFileParser()
        policy.parse(body.decode("utf-8","replace").splitlines() if status==200 else [])
        if policy.crawl_delay("AgentSpeed") or policy.request_rate("AgentSpeed"):
            raise Blocked("Crawl pacing unsupported")
        self.robots=policy

    def resource(self,url,method="GET"):
        if method!="GET": raise Blocked("Read-only collection")
        if self.robots is None: self.load_policy()
        for _ in range(6):
            if not self.robots.can_fetch("AgentSpeed",url): raise Blocked("Robots restriction")
            status,media,location,body=self.bounded(url)
            if status in (301,302,303,307,308):
                if not location: raise Blocked("Incomplete redirect")
                url=urljoin(url,location)
                continue
            if status!=200: raise Blocked(f"The site returned HTTP {status}")
            return url,media.split(";")[0].lower(),body
        raise Blocked("Redirect budget exhausted")
