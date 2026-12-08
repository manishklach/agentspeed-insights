"""Check the actual renderer runtime before exercising a controlled browser audit."""
import subprocess
import uuid
from supervisor import launch_command
from verify_worker import fixture_reader
from broker import Broker
from supervisor import execute

def verify():
    command=launch_command("agentspeed-check-"+uuid.uuid4().hex)
    probe="""
import os,socket
from pathlib import Path
assert os.getuid()!=0
assert set(name for _,name in socket.if_nameindex())=={"lo"}
status=Path("/proc/self/status").read_text().splitlines()
assert int(next(line.split()[1] for line in status if line.startswith("CapEff:")),16)==0
assert next(line.split()[1] for line in status if line.startswith("NoNewPrivs:"))=="1"
with socket.socket() as sock:
    sock.settimeout(.5)
    assert sock.connect_ex(("1.1.1.1",443))!=0
"""
    subprocess.run(command[:-1]+["--entrypoint","python",command[-1],"-c",probe],check=True,timeout=20)
    url="https://example.com/"
    result=execute(url,Broker(url,fixture_reader))
    assert len(result["observation"]["runs"])==3
    assert all(r["denied"]==0 for r in result["observation"]["runs"])
    print("Renderer isolation and brokered Chromium capture passed.")

if __name__=="__main__":
    verify()
