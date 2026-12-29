"""Sviten pratar bara HTTP med riktiga API-processer mot en egen MariaDB-databas.

Ingen import av `app`: testerna ska överleva att main.py delas upp.

Fixturer:
  api          den gemensamma API-processen
  starta_api   starta_api({"NAMN": "värde"}) ger en extra process med vald miljö
  ny_databas   ny_databas() ger URL:en till en tom, egen databas
  logga_in     logga_in(namn, lösenord, mot=api) ger en inloggad klient
  ny_anvandare ny_anvandare(mot=api) skapar en användare och loggar in den
  ny_klient    ny_klient(mot=api) ger en klient utan inloggning
  latsas_ha    latsas_ha() ger ett nytt låtsas-HA (se fake_ha.py)
  admin, anvandare, regnr
"""
import itertools
import os
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from fake_ha import FakeHA

API_DIR = Path(__file__).resolve().parent.parent
ADMIN = ("admin", "Test-admin-1")
LOSENORD = "Test-losen-1"
_ip = itertools.count(1)
_processer = []


def pytest_sessionstart(session):
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.exit(
            "TEST_DATABASE_URL saknas. Kör scripts/test-api.sh, eller ange en MariaDB-server "
            "där sviten får skapa och ta bort egna databaser.",
            returncode=4,
        )


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """Visa API-loggen när ett test faller."""
    rapport = yield
    if rapport.failed:
        for p in _processer:
            rapport.sections.append((f"API-logg {p.url}", p.logg(40)))
    return rapport


@pytest.fixture(scope="session")
def ny_databas():
    # Aldrig DATABASE_URL: den kan peka på driften. Databasnamnet i URL:en används inte.
    server = make_url(os.environ["TEST_DATABASE_URL"]).set(database=None)
    motor = create_engine(server, isolation_level="AUTOCOMMIT")
    skapade = []

    def skapa():
        namn = f"korjournal_test_{uuid.uuid4().hex[:12]}"
        with motor.connect() as c:
            c.execute(text(f"CREATE DATABASE `{namn}` CHARACTER SET utf8mb4"))
        skapade.append(namn)
        return server.set(database=namn, query={"charset": "utf8mb4"}).render_as_string(hide_password=False)

    yield skapa
    with motor.connect() as c:
        for namn in skapade:
            c.execute(text(f"DROP DATABASE `{namn}`"))
    motor.dispose()


def ren_miljo(databas_url, extra_env=None):
    """Miljön för API:t och alembic, byggd från grunden: inga HA_*, ADMIN_*, COOKIE_* eller proxyvariabler ärvs."""
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
    env |= {
        "PYTHONDONTWRITEBYTECODE": "1",
        # Inte maskinens zon: svensk tid ska komma ur koden, på en svensk dator också.
        "TZ": "UTC",
        "DATABASE_URL": databas_url,
        "SECRET_KEY": "bara-for-test-" + "0" * 50,
        "ADMIN_USERNAME": ADMIN[0],
        "ADMIN_PASSWORD": ADMIN[1],
    }
    return env | (extra_env or {})


class ApiProcess:
    def __init__(self, databas_url, extra_env):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        self.databas_url = databas_url
        self._loggfil = tempfile.NamedTemporaryFile(prefix="api-", suffix=".log")
        env = ren_miljo(databas_url, extra_env)
        self._p = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=API_DIR, env=env, stdout=self._loggfil, stderr=subprocess.STDOUT,
        )

    def vanta(self, sekunder=30):
        slut = time.monotonic() + sekunder
        while time.monotonic() < slut and self._p.poll() is None:
            try:
                if httpx.get(f"{self.url}/health", timeout=2, trust_env=False).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        raise RuntimeError(f"API:t startade inte:\n{self.logg(60)}")

    def logg(self, rader):
        return "\n".join(Path(self._loggfil.name).read_text(errors="replace").splitlines()[-rader:])

    def stoppa(self):
        self._p.terminate()
        try:
            self._p.wait(10)
        except subprocess.TimeoutExpired:
            self._p.kill()
            self._p.wait()
        self._loggfil.close()


def _starta(databas_url, extra_env=None):
    p = ApiProcess(databas_url, extra_env)
    try:
        p.vanta()
    except BaseException:
        p.stoppa()
        raise
    _processer.append(p)
    return p


def _stoppa(p):
    _processer.remove(p)
    p.stoppa()


@pytest.fixture(scope="session")
def api(ny_databas):
    p = _starta(ny_databas())
    yield p
    _stoppa(p)


@pytest.fixture
def starta_api(request):
    """Extra API-process. Delar databas med `api` om ingen annan anges."""
    startade = []

    def starta(extra_env=None, databas_url=None):
        p = _starta(databas_url or request.getfixturevalue("api").databas_url, extra_env)
        startade.append(p)
        return p

    yield starta
    for p in startade:
        _stoppa(p)


@pytest.fixture
def ny_klient(api):
    """En klient utan inloggning, med egen klientadress."""
    klienter = []

    def skapa(mot=None):
        n = next(_ip)
        klient = httpx.Client(
            base_url=(mot or api).url,
            timeout=30,
            trust_env=False,
            # uvicorn stänger anslutningen efter en ohanterad 500; återanvänd den inte.
            limits=httpx.Limits(max_keepalive_connections=0),
            # uvicorn litar på huvudet från 127.0.0.1: egen räknare i inloggningsgränsen.
            headers={"X-Forwarded-For": f"10.{n >> 16 & 255}.{n >> 8 & 255}.{n & 255}"},
        )
        klienter.append(klient)
        return klient

    yield skapa
    for klient in klienter:
        klient.close()


@pytest.fixture
def logga_in(ny_klient):
    def logga_in_som(namn, losenord, mot=None):
        klient = ny_klient(mot)
        r = klient.post("/auth/login", json={"username": namn, "password": losenord})
        assert r.status_code == 200, r.text
        return klient

    return logga_in_som


@pytest.fixture
def admin(logga_in):
    return logga_in(*ADMIN)


@pytest.fixture
def ny_anvandare(logga_in):
    def skapa(mot=None):
        namn = f"u-{uuid.uuid4().hex[:12]}"
        r = logga_in(*ADMIN, mot=mot).post("/admin/users", json={"username": namn, "password": LOSENORD})
        assert r.status_code == 200, r.text
        return logga_in(namn, LOSENORD, mot=mot)

    return skapa


@pytest.fixture
def anvandare(ny_anvandare):
    return ny_anvandare()


@pytest.fixture
def regnr():
    return f"T{uuid.uuid4().hex[:8].upper()}"


@pytest.fixture
def latsas_ha():
    startade = []

    def starta():
        startade.append(FakeHA())
        return startade[-1]

    yield starta
    for ha in startade:
        ha.stang()
