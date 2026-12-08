"""Lock a fresh Linux network namespace to one public origin before reading requests."""
import base64
import ipaddress
import json
import os
import socket
import subprocess
import sys
from transport import resolve, public_address, fetch_target

def main():
    address, port, expected_host = sys.argv[1:]
    ip = ipaddress.ip_address(address)
    if ip.version != 4 or not public_address(address) or port not in ("80","443"):
        raise ValueError("Ineligible destination")
    for family in ("iptables","ip6tables"):
        subprocess.run([family,"-P","OUTPUT","DROP"],check=True)
    subprocess.run(["iptables","-A","OUTPUT","-p","tcp","-d",address,"--dport",port,"-j","ACCEPT"],check=True)
    os.setgroups([])
    os.setgid(65534)
    os.setuid(65534)
    # Verify the installed filter denies loopback even when a listener is available.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1",0))
        listener.listen()
        with socket.socket() as probe:
            probe.settimeout(0.1)
            if probe.connect_ex(listener.getsockname()) == 0:
                raise RuntimeError("Egress firewall verification failed")
    print("READY",flush=True)
    def pin(host, requested_port, **kwargs):
        if host != expected_host or requested_port != int(port): raise ValueError("Unexpected origin")
        return [(socket.AF_INET,socket.SOCK_STREAM,0,"",(address,int(port)))]
    for line in sys.stdin.buffer:
        try:
            req=json.loads(line)
            status,media,location,body,headers,wire_bytes=fetch_target(resolve(req["url"],pin),req["limit"])
            result=dict(wireBytes=wire_bytes,status=status,media=media,location=location,headers=headers,body=base64.b64encode(body).decode())
        except TimeoutError:
            result={"error":"The site timed out while sending its response"}
        except ValueError as exc:
            allowed={"Unsupported encoding","Transfer budget exhausted","Transfer limit exceeded","Downloads are disabled"}
            result={"error":str(exc) if str(exc) in allowed else "Ineligible resource"}
        except Exception:
            result={"error":"Unavailable resource"}
        print(json.dumps(result),flush=True)

if __name__=="__main__":
    main()

