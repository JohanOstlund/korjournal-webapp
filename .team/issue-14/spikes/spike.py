"""Engångsspike, se kor.sh. Körs med api/ som arbetsmapp."""
import io, os, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import httpx, pypdf
from sqlalchemy import create_engine, text

T0 = time.time()
def ut(*a): print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)
def url(db): return f"{os.environ['DB']}/{db}?charset=utf8mb4"

def env(db):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("HA_", "ADMIN_", "COOKIE_"))}
    return e | {"DATABASE_URL": url(db), "SECRET_KEY": "x" * 64, "ADMIN_USERNAME": "admin", "ADMIN_PASSWORD": "Test-admin-1"}

def starta(db):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)],
                         env=env(db), stdout=open(f"/tmp/spike-{db}.log", "w"), stderr=subprocess.STDOUT)
    b = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            if httpx.get(b + "/health").status_code == 200: return p, b
        except httpx.HTTPError: time.sleep(0.1)
    raise SystemExit("startar inte")

n = 0
def klient(b, u="admin", pw="Test-admin-1"):
    global n; n += 1
    c = httpx.Client(base_url=b, timeout=30, limits=httpx.Limits(max_keepalive_connections=0))
    r = c.post("/auth/login", json={"username": u, "password": pw}, headers={"X-Forwarded-For": f"10.0.0.{n}"})
    assert r.status_code == 200, r.text
    return c

class HA(BaseHTTPRequestHandler):
    lage = "ok"
    def _svar(self):
        if HA.lage == "hang": time.sleep(12)
        kod, kropp = (500, b"trasig") if HA.lage == "fel" else (200, b'{"state":"12345.6"}')
        try:
            self.send_response(kod); self.send_header("Content-Length", str(len(kropp))); self.end_headers(); self.wfile.write(kropp)
        except BrokenPipeError: pass
    do_GET = _svar
    def do_POST(self): self.rfile.read(int(self.headers.get("Content-Length", 0))); self._svar()
    def log_message(self, *a): pass

def kolumner(db):
    q = "select table_name,column_name,column_type,is_nullable,column_default from information_schema.columns where table_schema=:d and table_name<>'alembic_version'"
    with create_engine(url(db)).connect() as c: return {tuple(r) for r in c.execute(text(q), {"d": db})}

p, b = starta("ny"); ut("API uppe")
adm = klient(b)
for i in range(7): klient(b)
ut("8 inloggningar i rad med egen X-Forwarded-For: gränsen 5/minut slår inte till")
r = adm.post("/admin/users", json={"username": "anna", "password": "Test-anna-1"}); anna = klient(b, "anna", "Test-anna-1")
def resa(c, **k): return c.post("/trips", json={"vehicle_reg": "ABC123", "started_at": "2025-03-01T08:00:00", "ended_at": "2025-03-01T09:00:00", **k})
r = resa(anna, start_odometer_km=100, end_odometer_km=50); ut("slut före start vid POST /trips:", r.status_code, r.json())
r = resa(anna, vehicle_reg="ÅÄÖ1", start_odometer_km=100, end_odometer_km=142.5, purpose="Möte på Åkerö i Växjö"); ut("resa", r.status_code)
r = resa(anna, vehicle_reg="TZ1", started_at="2025-12-31T23:30:00Z", ended_at="2026-01-01T01:00:00+01:00", distance_km=10); ut("tidszon:", r.status_code, r.text[:200])
r = resa(anna, vehicle_reg="TZ2", started_at="2025-05-01T08:00:00", ended_at="2025-05-01T09:00:00Z"); ut("blandad tidszon:", r.status_code)
pdf = anna.get("/exports/journal.pdf", params={"year": 2025}).content
t = " ".join(s.extract_text() for s in pypdf.PdfReader(io.BytesIO(pdf)).pages); ut("PDF:", repr(t))
ut("CSV:", anna.get("/exports/journal.csv", params={"year": 2025}).content[:3])
r = anna.post("/auth/tokens", json={"name": "t"}); ut("POST /auth/tokens:", r.status_code, dict(r.headers), "lista:", anna.get("/auth/tokens").json())
r = adm.delete(f"/admin/users/{[u['id'] for u in adm.get('/admin/users').json() if u['username']=='anna'][0]}"); ut("ta bort användare med resor:", r.status_code)
ha = ThreadingHTTPServer(("127.0.0.1", 0), HA); ha.daemon_threads = True
threading.Thread(target=ha.serve_forever, daemon=True).start()
adm.put("/settings", json={"ha_base_url": f"http://127.0.0.1:{ha.server_port}", "ha_token": "t", "ha_odometer_entity": "sensor.o"})
P = "/integrations/home-assistant/"
for HA.lage in ("ok", "fel", "hang"):
    s = time.time(); r = adm.post(P + "poll", json={}); ut("HA poll", HA.lage, r.status_code, r.text[:80], f"{time.time()-s:.1f}s")
HA.lage = "ok"; s = time.time(); r = adm.post(P + "force-update-and-poll?wait_seconds=0", json={}); ut("HA force", r.status_code, f"{time.time()-s:.1f}s")

# gammal databas = dagens schema minus det som kom med 001, 2025-10-22 (api_tokens) och 002
q, _ = starta("gammal"); q.terminate(); q.wait()
with create_engine(url("gammal")).begin() as c:
    for s in ("drop table api_tokens", "alter table users drop is_admin", "alter table ha_settings drop vehicle_reg"): c.execute(text(s))
r = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], env=env("gammal"), capture_output=True, text=True)
ut("alembic, repots env.py:", r.returncode, r.stderr.strip().splitlines()[-1])
egen = open("alembic/env.py").read().replace("from app.db import Base, DATABASE_URL", "from app.db import DATABASE_URL").replace("from app.models import User, Vehicle, Trip, Location, Template", "from app.models import Base")
import shutil, tempfile
with tempfile.TemporaryDirectory() as d:
    shutil.copytree("alembic", d + "/alembic"); open(d + "/alembic/env.py", "w").write(egen)
    ini = open("alembic.ini").read().replace("script_location = alembic", f"script_location = {d}/alembic"); open(d + "/a.ini", "w").write(ini)
    def al(*a): return subprocess.run([sys.executable, "-m", "alembic", "-c", d + "/a.ini", *a], env=env("gammal") | {"PYTHONPATH": "."}, capture_output=True, text=True)
    r = al("upgrade", "head"); ut("alembic, rättad env.py:", r.returncode, r.stderr.strip().splitlines()[-2:])
    ut("saknas efter alembic:", sorted({x[0] for x in kolumner("ny")} - {x[0] for x in kolumner("gammal")}))
    q, _ = starta("gammal"); q.terminate(); q.wait()
    ut("skillnad efter alembic + API-start:", kolumner("ny") ^ kolumner("gammal"))
    r = al("check"); ut("alembic check:", r.returncode, (r.stdout + r.stderr).strip()[-600:])
p.terminate(); p.wait(); ut("klart")
