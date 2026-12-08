"""Single-user local fixture dashboard and durable job store."""
import hashlib
from statistics import median
import os
import json
import sqlite3
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from contextlib import contextmanager
from broker import Blocked
from collector import collect
from task_pack import CORE_URL, PUBLIC_URL
from fixtures import PAGES
from scoring import VERSION, score

ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("AGENTSPEED_PORT", "8765"))
HOST = f"127.0.0.1:{PORT}"
PUBLIC = os.environ.get("AGENTSPEED_PUBLIC") == "1"
slot = threading.BoundedSemaphore(1)

@contextmanager
def database():
    db = sqlite3.connect(ROOT / "audits.sqlite", timeout=15)
    try:
        with db:
            yield db
    finally:
        db.close()

def run_job(uid, url):
    try:
        if url not in PAGES:
            from public_worker import audit
            report = audit(url)
        elif os.environ.get("AGENTSPEED_WORKER") == "container":
            from isolated import run
            report = run(url)
        else:
            report = score(collect(url))
        report["requestedPageKey"] = hashlib.sha256(url.encode()).hexdigest()
        state = "completed"
    except Blocked as exc:
        state="blocked"
        report={"error":str(exc)}
    except Exception:
        report = {"error":"Browser collection failed"}
        state = "failed"
    try:
        with database() as db:
            db.execute("UPDATE audit SET state=?,report=? WHERE id=?", (state,json.dumps(report),uid))
    finally:
        slot.release()

class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, mime="application/json", export=False):
        body = json.dumps(data).encode() if mime=="application/json" else data
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        if export:
            self.send_header("Content-Disposition",'attachment; filename="agentspeed-report.json"')
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.headers.get("Host")!=HOST or self.headers.get("Origin")!="http://"+HOST:
            return self.send(403,{"error":"Local origin required"})
        if self.path not in ("/v1/audits", "/v1/task-audits"):
            return self.send(404,{})
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 2048:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            url = payload["url"]
            if self.path == "/v1/task-audits":
                packs = {CORE_URL: "core-fixture.v0.1", PUBLIC_URL: "example-title.v0.1"}
                if url not in packs or payload.get("taskPack") != packs[url]:
                    return self.send(400, {"error":"No matching authored task pack for this URL"})
            if url not in PAGES:
                if not PUBLIC:
                    return self.send(403,{"error":"Public worker disabled"})
                from transport import resolve
                try:
                    resolve(url)
                except (ValueError,OSError):
                    return self.send(403,{"error":"Ineligible destination"})
        except (ValueError,TypeError,KeyError):
            return self.send(400,{"error":"Invalid request"})
        if not slot.acquire(False):
            return self.send(429,{"error":"An audit is already running"})
        uid = uuid.uuid4().hex
        try:
            with database() as db:
                db.execute("INSERT INTO audit VALUES(?,?,?,NULL)",(uid,urlsplit(url)._replace(query="",fragment="").geturl(),"running"))
            threading.Thread(target=run_job,args=(uid,url),daemon=True).start()
        except (sqlite3.Error, RuntimeError):
            slot.release()
            try:
                with database() as db:
                    db.execute("UPDATE audit SET state='failed' WHERE id=?",(uid,))
            except sqlite3.Error:
                pass
            return self.send(503,{"error":"Unable to start audit"})
        self.send(202,{"auditId":uid,"status":"running"})

    def do_GET(self):
        if self.headers.get("Host")!=HOST or self.headers.get("Origin") not in (None,"http://"+HOST):
            return self.send(403,{})
        path = urlsplit(self.path).path
        for route,file,mime in [("/","index.html","text/html"),("/app.js","app.js","text/javascript"),("/style.css","style.css","text/css")]:
            if path==route:
                return self.send(200,(ROOT/file).read_bytes(),mime)
        if path=="/v1/verified-benchmark/demo":
            from verified_benchmark import demo
            return self.send(200,demo())
        if path=="/v1/protocols":
            return self.send(200,{"protocol":VERSION,"urls":list(PAGES),"public":PUBLIC})
        with database() as db:
            if path=="/v1/audits":
                return self.send(200,[dict(id=i,url=u,status=s) for i,u,s in db.execute("SELECT id,url,state FROM audit ORDER BY rowid DESC LIMIT 100")])
            if path in ("/v1/compare", "/v1/task-audits/compare"):
                ids=parse_qs(urlsplit(self.path).query)
                reports=[]
                for name in ("baseline","candidate"):
                    row=db.execute("SELECT report FROM audit WHERE id=? AND state='completed'",(ids.get(name,[""])[0],)).fetchone()
                    if not row: return self.send(404,{})
                    reports.append(json.loads(row[0]))
                if path == "/v1/task-audits/compare":
                    packs = [next((r["taskAudit"] for r in report["observation"]["runs"] if "taskAudit" in r), None)
                             for report in reports]
                    if not all(packs):
                        return self.send(409, {"error":"Task pack unavailable"})
                    for field in ("pack", "policy", "tokenizer", "priceTable"):
                        if packs[0][field] != packs[1][field]:
                            return self.send(409, {"error":"Incompatible "+field})
                    for field in ("protocol","chromium"):
                        values = [r["protocol"] if field == "protocol" else r["observation"]["chromium"] for r in reports]
                        if values[0] != values[1]:
                            return self.send(409, {"error":"Incompatible "+field})
                    return self.send(200, {a["id"]: b["raw"] - a["raw"] if None not in (a["raw"], b["raw"]) else None
                                           for a,b in zip(packs[0]["metrics"],packs[1]["metrics"])})
                if reports[0]["protocol"]!=reports[1]["protocol"] or reports[0]["observation"]["chromium"]!=reports[1]["observation"]["chromium"]:
                    return self.send(409,{"error":"Incompatible observations"})
                deltas = {a["id"]:b["raw"]-a["raw"] if None not in (a["raw"],b["raw"]) else None for a,b in zip(reports[0]["metrics"],reports[1]["metrics"])}
                if ids.get("provenance")==["1"] and reports[0].get("requestedPageKey") and reports[0]["requestedPageKey"] == reports[1].get("requestedPageKey"):
                    shares = []
                    for report in reports:
                        observations = [r.get("productEvidence", {}) for r in report["observation"]["runs"]]
                        if len(observations) == 3 and all(e.get("protocol") == "product-evidence.v1" and e["provenance"]["declaredAIShare"] is not None for e in observations):
                            shares.append(median(e["provenance"]["declaredAIShare"] for e in observations))
                    if len(shares) == 2:
                        deltas["declaredAIShare"] = round(shares[1] - shares[0],1)
                return self.send(200,deltas)
            parts=path.strip("/").split("/")
            if len(parts) in (3,4,5) and parts[:2] == ["v1","task-audits"]:
                row = db.execute("SELECT state,report,url FROM audit WHERE id=?", (parts[2],)).fetchone()
                if row and row[2] in (CORE_URL, PUBLIC_URL):
                    if len(parts) == 3:
                        return self.send(200, {"status":row[0]})
                    if row[0] == "completed":
                        runs = json.loads(row[1])["observation"]["runs"]
                        pack = next((r["taskAudit"] for r in runs if "taskAudit" in r), None)
                        if pack and len(parts) == 4 and parts[3] in ("report","export"):
                            return self.send(200,pack,export=parts[3]=="export")
                        if pack and len(parts) == 5 and parts[3] == "tasks":
                            for task in pack["tasks"]:
                                if task["taskId"] == parts[4]:
                                    return self.send(200, task)
            if len(parts) in (3,4) and parts[:2]==["v1","audits"]:
                row=db.execute("SELECT state,report FROM audit WHERE id=?",(parts[2],)).fetchone()
                if row:
                    if len(parts)==3: return self.send(200,{"status":row[0], **(json.loads(row[1]) if row[0]=="blocked" else {})})
                    if parts[3] in ("report","export") and row[0]=="completed":
                        return self.send(200,json.loads(row[1]),export=parts[3]=="export")
        self.send(404,{})

if __name__=="__main__":
    with database() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY,url TEXT NOT NULL,state TEXT NOT NULL,report TEXT)")
        db.execute("UPDATE audit SET state='failed' WHERE state='running'")
    with ThreadingHTTPServer(("127.0.0.1",PORT),Handler) as server:
        HOST=f"127.0.0.1:{server.server_port}"
        print("AgentSpeed at http://"+HOST,flush=True)
        server.serve_forever()


