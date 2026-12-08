"""Run the broker and network-disabled renderer under an independent wall-clock limit."""
import base64
import json
from pathlib import Path
import subprocess
from threading import Timer
import uuid
from broker import Broker, Blocked

def launch_command(name):
    return ["docker","run","--rm","--init","-i","--name",name,"--network","none",
            "--read-only","--user","pwuser","--cap-drop","ALL","--security-opt","no-new-privileges",
            "--security-opt","seccomp="+str(Path(__file__).with_name("chromium-seccomp.json").resolve()),
            "--pids-limit","180","--memory","1g","--memory-swap","1g","--cpus","1",
            "--shm-size","128m","--tmpfs","/tmp:rw,nosuid,nodev,size=192m","-e","HOME=/tmp","agentspeed-worker:dev"]

def execute(url, broker=None):
    broker=broker or Broker(url)
    name="agentspeed-"+uuid.uuid4().hex
    proc=subprocess.Popen(launch_command(name),stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def terminate():
        subprocess.run(["docker","rm","-f",name],timeout=15,capture_output=True)
        proc.kill()
    watchdog=Timer(120,terminate)
    watchdog.start()
    def send(record):
        proc.stdin.write(json.dumps(record).encode()+b"\n")
        proc.stdin.flush()
    try:
        send(dict(url=url,mode="brokered"))
        for _ in range(305):
            line=proc.stdout.readline(1_000_001)
            if not line or len(line)>1_000_000: raise ValueError("Incomplete worker response")
            message=json.loads(line)
            if "report" in message:
                if proc.wait(timeout=10)!=0: raise ValueError("Worker failed")
                return message["report"]
            try:
                final,media,body=broker.resource(message["request"],document=message.get("resourceType")=="document")
                response=dict(url=final,media=media,wireBytes=getattr(broker.read,"wire_bytes",None),headers=getattr(broker.read,"headers",{}),body=base64.b64encode(body).decode("ascii"))
            except (ValueError,OSError) as exc:
                if message.get("resourceType")=="document":
                    raise Blocked(str(exc)) from exc
                response=dict(blocked=True)
            send(response)
        raise ValueError("Worker request budget")
    finally:
        watchdog.cancel()
        if proc.poll() is None: terminate()
        proc.stdin.close()
        proc.stdout.close()


