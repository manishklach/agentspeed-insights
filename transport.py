"""Read-only pinned HTTP transport. Call once for each authorized resource.
Redirect locations must re-enter the caller's policy before further collection.
"""
import http.client
import ipaddress
import re
import socket
import ssl
from wire import WireStream
from dataclasses import dataclass
from urllib.parse import urlsplit

DENIED_SUFFIXES = ("localhost", "local", "internal", "home.arpa", "invalid", "test", "onion")
TRANSITION = tuple(map(ipaddress.ip_network, ("2002::/16", "2001::/32", "64:ff9b::/96", "64:ff9b:1::/48")))
# Azure platform virtual address is routable even on an otherwise public subnet.
PLATFORM = {ipaddress.ip_address("168.63.129.16")}

def public_address(value):
    ip = ipaddress.ip_address(value)
    return (ip.is_global and not ip.is_multicast and not ip.is_reserved and ip not in PLATFORM
            and not getattr(ip, "ipv4_mapped", None) and not any(ip in network for network in TRANSITION))

@dataclass(frozen=True)
class Target:
    host: str
    port: int
    secure: bool
    path: str
    family: int
    address: tuple

def resolve(url, resolver=None):
    if not isinstance(url,str) or len(url)>2048 or any(ord(c)<33 or ord(c)>126 or c==chr(92) for c in url):
        raise ValueError("Invalid URL")
    parsed=urlsplit(url)
    secure=parsed.scheme=="https"
    port=443 if secure else 80
    host=(parsed.hostname or "").lower()
    if (parsed.scheme not in ("http","https") or parsed.username is not None or parsed.fragment
        or parsed.port not in (None,port) or not host or "%" in host or host.endswith(".")):
        raise ValueError("Ineligible URL")
    if any(host==suffix or host.endswith("."+suffix) for suffix in DENIED_SUFFIXES):
        raise ValueError("Ineligible hostname")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        labels=host.split(".")
        if len(labels)<2 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",label) for label in labels):
            raise ValueError("Invalid hostname")
    records=(resolver or socket.getaddrinfo)(host,port,type=socket.SOCK_STREAM)
    if not records or not all(public_address(record[4][0]) for record in records):
        raise ValueError("Destination denied")
    family,_,_,_,address=next((r for r in records if r[0]==socket.AF_INET),records[0])
    return Target(host,port,secure,(parsed.path or "/")+("?"+parsed.query if parsed.query else ""),family,address)

def fetch(url, remaining_bytes):
    return fetch_target(resolve(url), remaining_bytes)[:4]

def fetch_target(target, remaining_bytes):
    with socket.socket(target.family,socket.SOCK_STREAM) as raw:
        raw.settimeout(5)
        raw.connect(target.address)
        stream=ssl.create_default_context().wrap_socket(raw,server_hostname=target.host) if target.secure else raw
        with stream:
            host="["+target.host+"]" if ":" in target.host else target.host
            request=f"GET {target.path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: AgentSpeed/0.1\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n"
            stream.sendall(request.encode("ascii"))
            wire = WireStream(stream)
            with http.client.HTTPResponse(wire) as response:
                response.begin()
                if response.getheader("Content-Encoding","identity").lower()!="identity":
                    raise ValueError("Unsupported encoding")
                media=response.getheader("Content-Type","").split(";")[0].strip().lower()
                response_cap=(6 if media=="text/html" else 2)*1024*1024
                limit=min(remaining_bytes,response_cap)
                if limit<0: raise ValueError("Transfer budget exhausted")
                body=response.read(limit+1)
                if len(body)>limit: raise ValueError("Transfer limit exceeded")
                selected = ("Content-Security-Policy","X-Content-Type-Options","Referrer-Policy","Permissions-Policy","Cross-Origin-Opener-Policy","Cross-Origin-Embedder-Policy","Cross-Origin-Resource-Policy","Content-Type","Content-Disposition")
                headers = {key:response.getheader(key) for key in selected if response.getheader(key)}
                if "attachment" in headers.get("Content-Disposition","").lower():
                    raise ValueError("Downloads are disabled")
                return response.status,response.getheader("Content-Type",""),response.getheader("Location"),body,headers,wire.size



