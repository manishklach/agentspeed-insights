"""Container launcher for a single fixture audit."""
import json
import subprocess
import uuid
from pathlib import Path

def run(url: str) -> dict:
    name = "agentspeed-" + uuid.uuid4().hex
    command = ["docker","run","--rm","--init","-i","--name",name,
               "--network","none","--read-only","--cap-drop","ALL",
               "--security-opt","no-new-privileges","--security-opt",
               "seccomp="+str(Path(__file__).with_name("chromium-seccomp.json").resolve()),"--pids-limit","180",
               "--memory","1g","--memory-swap","1g","--cpus","1",
               "--shm-size","128m","--tmpfs","/tmp:rw,nosuid,nodev,size=192m",
               "-e","HOME=/tmp","agentspeed-worker:dev"]
    try:
        result=subprocess.run(command,input=json.dumps({"url":url}).encode(),
                              capture_output=True,check=True,timeout=120)
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker","rm","-f",name],capture_output=True,timeout=15)
        raise

