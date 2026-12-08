"""Run from this checkout after building the benchmark and standard gateway images."""
import json
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
import public_worker
import supervisor

default_launch = supervisor.launch_command
default_gateway = public_worker.gateway
events = []


def launch(name):
    cmd = default_launch(name)
    assert cmd[-1] == "agentspeed-worker:dev"
    return [*cmd[:-1], "agentspeed-top-five:v1"]


@contextmanager
def gateway(url):
    with default_gateway(url) as read:
        def recorded(target, limit):
            parts = urlsplit(target)
            event = {"elapsedSeconds":round(time.monotonic()-start,3),"host":parts.hostname,
                     "resource":"robots" if parts.path == "/robots.txt" else "homepage" if parts.path == "/" else "subresource"}
            events.append(event)
            try:
                result = read(target,limit)
                event.update(status=result[0],media=result[1],decodedBytes=len(result[3]),wireBytes=result[5])
                return result
            except Exception as exc:
                event["errorType"] = type(exc).__name__
                raise
        yield recorded


supervisor.launch_command = launch
public_worker.gateway = gateway
for host in ["www.google.com","www.youtube.com","www.facebook.com","www.instagram.com","chatgpt.com"]:
    url = "https://"+host+"/"
    folder = HERE/host.removeprefix("www.")
    folder.mkdir(exist_ok=True)
    start = time.monotonic()
    events.clear()
    data = {"url":url,"startedUtc":datetime.now(timezone.utc).isoformat(),
            "workerImage":subprocess.check_output(["docker","image","inspect","agentspeed-top-five:v1","--format","{{.Id}}"],text=True).strip()}
    try:
        data["report"] = public_worker.audit(url)
        data["status"] = "completed"
    except Exception as exc:
        data.update(status="stopped",errorType=type(exc).__name__,error=str(exc))
    data["durationSeconds"] = round(time.monotonic()-start,3)
    data["gatewayEvents"] = list(events)
    (folder/"audit.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    print(host,data["status"],data.get("error",""),flush=True)
