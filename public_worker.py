"""Separate broker and renderer processes, with kernel egress policy per audit."""
import base64
from contextlib import contextmanager, ExitStack
import json
import subprocess
import threading
import uuid
from urllib.parse import urlsplit
from broker import Broker
from supervisor import execute
from transport import resolve

@contextmanager
def gateway(url):
    target=resolve(url)
    address=target.address[0]
    name="agentspeed-egress-"+uuid.uuid4().hex
    cmd=["docker","run","--rm","-i","--name",name,"--cap-drop","ALL",
         "--cap-add","NET_ADMIN","--cap-add","SETUID","--cap-add","SETGID",
         "--security-opt","no-new-privileges","--read-only","--memory","96m","--pids-limit","16",
         "agentspeed-gateway:dev",address,str(target.port)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def stop():
        subprocess.run(["docker","rm","-f",name],capture_output=True,timeout=15)
        proc.kill()
    timer=threading.Timer(120,stop)
    timer.start()
    try:
        if proc.stdout.readline(32)!=b"READY\n":
            raise RuntimeError("Gateway qualification failed")
        def read(resource,limit):
            if Broker.origin_of(resource)!=Broker.origin_of(url):
                raise ValueError("Unexpected origin")
            proc.stdin.write(json.dumps(dict(url=resource,limit=limit)).encode()+b"\n")
            proc.stdin.flush()
            result=json.loads(proc.stdout.readline(9_000_000))
            if "error" in result: raise ValueError(result["error"])
            read.wire_bytes=result["wireBytes"]
            read.headers=result["headers"]
            return result["status"],result["media"],result["location"],base64.b64decode(result["body"],validate=True)
        read.headers={}
        yield read
    finally:
        timer.cancel()
        proc.stdin.close()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            stop()
        proc.stdout.close()

def audit(url):
    with ExitStack() as stack:
        readers={}
        def pinned_reader(destination):
            origin=Broker.origin_of(destination)
            if origin not in readers:
                readers[origin]=stack.enter_context(gateway(destination))
            return readers[origin]
        return execute(url,Broker(url,pinned_reader(url),alias_reader=pinned_reader))
