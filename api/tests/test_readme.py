"""README:s vägar, parametrar och exempel provas som de står (issue #23).

Bara adress, lösenord och token byts. Allt går mot sviten egna API-processer: ett exempel
körs aldrig mot den adress som står i README (8080 kan vara en riktig journal).
"""
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jinja2
import pytest
import yaml

from conftest import ADMIN

README = Path(__file__).resolve().parents[2] / "README.md"
METODER = "GET|POST|PUT|PATCH|DELETE"
# En sökväg i löptext räknas som API-väg om den börjar så här (inte /api eller /etc/nginx).
PREFIX = ("/auth", "/trips", "/templates", "/exports", "/admin", "/integrations", "/settings", "/health")
FALT = {"car_reg": "ABC123", "start_odo": 12345, "end_odo": 12420, "purpose": 'Möte "A"',
        "start_addr": "Storgatan 1", "end_addr": "Kundvägen 2", "driver": "Testförare"}


@pytest.fixture
def readme():
    return README.read_text(encoding="utf-8")


@pytest.fixture
def schema(ny_klient):
    return ny_klient().get("/openapi.json").json()


def kodblock(text, sprak):
    """(position, innehåll) för varje kodblock på språket. Inga block är ett fel."""
    block = [(m.start(), m[1]) for m in re.finditer(rf"^```{sprak}[ \t]*\n(.*?)^```[ \t]*$", text, re.M | re.S)]
    assert block, f"README har inga ```{sprak}-block"
    return block


# ----- Vägar och parametrar -----

def vagar_i(text):
    """{(metod eller None, väg): frågeparametrar} ur tabellrader och `kod` i löptext."""
    utan_block = re.sub(r"^```.*?^```[ \t]*$", "", text, flags=re.M | re.S)
    funna = {}

    def notera(metod, mal, extra=""):
        vag, _, fraga = mal.partition("?")
        params = funna.setdefault((metod, re.sub(r"\{[^}]*\}", "{}", vag)), set())
        params.update(re.findall(r"(?:^|&)(\w+)=", fraga))
        for q in re.findall(r"`\?([^`]*)`", extra):
            params.update(re.findall(r"(?:^|&)(\w+)=", q))

    tabellrader = 0
    for rad in utan_block.splitlines():
        m = re.match(rf"\|\s*`({METODER})`\s*\|\s*`(/[^`]*)`\s*\|(.*)", rad)
        if m:
            tabellrader += 1
            notera(m[1], m[2], m[3])
            continue
        for m in re.finditer(rf"`(?:({METODER}) )?(/[^`\s]*)`", rad):
            if m[1] or m[2].startswith(PREFIX):
                notera(m[1], m[2])
    assert tabellrader, "README har inga tabellrader med `METOD` och `/väg`"
    return funna


def kontrollera_vagar(text, schema):
    finns = {}
    for vag, metoder in schema["paths"].items():
        for metod, op in metoder.items():
            finns[metod.upper(), re.sub(r"\{[^}]*\}", "{}", vag)] = {
                p["name"] for p in op.get("parameters", []) if p["in"] == "query"}
    fel = []
    for (metod, vag), params in vagar_i(text).items():
        traffar = [q for (m, v), q in finns.items() if v == vag and metod in (None, m)]
        if not traffar:
            fel.append(f"{metod or ''} {vag}: finns inte i API:t")
        elif params - set().union(*traffar):
            fel.append(f"{metod or ''} {vag}: okända parametrar {sorted(params - set().union(*traffar))}")
    assert not fel, "\n".join(fel)


def test_varje_vag_och_parameter_i_readme_finns_i_api(readme, schema):
    kontrollera_vagar(readme, schema)


def test_installningarna_och_resornas_parametrar_star_i_readme(readme):
    vagar = vagar_i(readme)

    assert ("GET", "/settings") in vagar and ("PUT", "/settings") in vagar
    assert vagar[("GET", "/trips")] == {"vehicle", "include_active"}


@pytest.mark.parametrize("andring", [
    lambda t: t + "\n| `GET` | `/integrations/home-assistant/settings` | Fel väg |\n",
    lambda t: t + "\n| `GET` | `/trips?limit=10` | Fel parameter |\n",
    lambda t: t.replace("|", "¦"),
], ids=["fel-vag", "fel-parameter", "inga-tabellrader"])
def test_vagkontrollen_blir_rod_for_en_andrad_readme(readme, schema, andring):
    kontrollera_vagar(readme, schema)  # annars bevisar det röda nedan ingenting

    with pytest.raises(AssertionError):
        kontrollera_vagar(andring(readme), schema)


@pytest.mark.parametrize("sprak", ["bash", "json", "yaml"])
def test_saknade_exempelblock_gor_testet_rott(readme, sprak):
    with pytest.raises(AssertionError):
        kodblock(readme.replace(f"```{sprak}", "```text"), sprak)


def test_get_raderna_med_parametrar_gar_att_anropa_som_de_star(readme, anvandare):
    mal = re.findall(r"^\|\s*`GET`\s*\|\s*`(/[^`]*\?[^`]*)`", readme, re.M)
    assert mal, "README har ingen GET-rad med frågeparametrar"
    # Exporterna svarar 404 för ett år utan resor.
    anvandare.post("/trips", json={"vehicle_reg": "ABC123", "started_at": "2025-03-01T08:00:00",
                                   "ended_at": "2025-03-01T09:00:00"}).raise_for_status()

    fel = {m: r.status_code for m in mal if (r := anvandare.get(m)).status_code != 200}

    assert not fel, fel


# ----- curl-exemplen -----

def kor_curl(block, bas):
    """Kör ett curl-block efter variabelblocket och ger [(statuskod, svarskropp)]."""
    skript = re.sub(r"\bBASE=.*", f'BASE="{bas}"', block)
    skript = skript.replace("ditt_lösenord", ADMIN[1])
    for adress in re.findall(r"https?://[^\s\"']+", skript):
        assert adress.startswith(bas), f"exemplet går mot en annan adress än testets API: {adress}"
    for rad in re.findall(r"^\s*curl\b.*$", skript, re.M):
        assert "$BASE" in rad, f"curl-exemplet använder inte $BASE på första raden: {rad}"
    forspel = "curl() { command curl -q --noproxy '*' --max-time 30 -w '\\n%{http_code}\\n' \"$@\"; }\n"
    r = subprocess.run(["bash", "-euo", "pipefail", "-c", forspel + skript], capture_output=True,
                       text=True, timeout=60, env={"PATH": "/usr/bin:/bin"})
    assert r.returncode == 0, r.stderr
    rader = [rad for rad in r.stdout.splitlines() if rad]
    return [(int(kod), kropp) for kropp, kod in zip(rader[::2], rader[1::2])]


def test_inloggningsexemplen_gar_att_kora_och_svaret_ser_ut_som_readme_sager(readme, starta_api, ny_databas):
    bas = starta_api(databas_url=ny_databas()).url
    variabler, svar, provade = "", {}, []
    for _, block in kodblock(readme, "bash"):
        if re.search(r"^BASE=", block, re.M):
            variabler += block
        if not re.search(r"^\s*curl\b", block, re.M):
            continue
        assert variabler, f"variabelblocket (BASE=...) står inte före exemplet:\n{block}"
        resultat = kor_curl(variabler + block, bas)
        assert resultat and all(kod == 200 for kod, _ in resultat), f"{resultat}\n{block}"
        for vag in re.findall(r"\$BASE(/[^\"'?\s]*)", block):
            svar[vag] = json.loads(resultat[-1][1])
            provade.append(vag)

    assert {"/auth/login", "/auth/token"} <= set(provade), provade
    [exempel] = [json.loads(b) for _, b in kodblock(readme, "json") if "access_token" in b]
    verkligt = svar["/auth/token"]
    assert set(exempel) == set(verkligt) == {"ok", "user", "access_token"}
    assert set(exempel["user"]) == set(verkligt["user"]) == {"username"}


# ----- Home Assistant-exemplen -----

class Hemlighet(str):
    """Ett värde som kom in via en riktig !secret-tagg."""


def ha_yaml(text):
    """(secrets, rest_command) ur README:s YAML-block."""
    block = [b for _, b in kodblock(text, "yaml")]
    konfig = [b for b in block if re.search(r"^rest_command:", b, re.M)]
    assert len(konfig) == 1, "README ska ha ett YAML-block med rest_command"
    secrets = {}
    for b in block:
        if b not in konfig:
            secrets |= yaml.safe_load(b)
    assert secrets, "README har inget secrets.yaml-block"

    class Lasare(yaml.SafeLoader):
        pass

    Lasare.add_constructor("!secret", lambda lasare, nod: Hemlighet(secrets[lasare.construct_scalar(nod)]))
    return secrets, yaml.load(konfig[0], Loader=Lasare)["rest_command"]


def strangar(varde):
    if isinstance(varde, dict):
        for v in varde.values():
            yield from strangar(v)
    elif isinstance(varde, list):
        for v in varde:
            yield from strangar(v)
    elif isinstance(varde, str):
        yield varde


def test_varje_secret_ar_en_tagg_for_ett_helt_varde(readme):
    _, kommandon = ha_yaml(readme)

    assert not [s for s in strangar(kommandon) if "!secret" in s]
    for namn, kommando in kommandon.items():
        assert isinstance(kommando["url"], Hemlighet), f"{namn}: url ska vara !secret"
        assert isinstance(kommando["headers"]["Authorization"], Hemlighet), f"{namn}: Authorization ska vara !secret"


def mall(text, **variabler):
    miljo = jinja2.Environment(undefined=jinja2.StrictUndefined)
    nu = datetime(2025, 3, 3, 8, 0, tzinfo=timezone(timedelta(hours=1)))
    return miljo.from_string(text).render(now=lambda: nu, timedelta=timedelta, **variabler)


def skicka(kommando, api_url, token, klient, params=None):
    """Skickar ett rest_command som HA skulle göra, med testets adress och API-token."""
    url, antal = re.subn(r"^https?://[^/]+", api_url, kommando["url"])
    assert antal == 1, f"url ska vara en hel adress: {kommando['url']}"
    huvuden = dict(kommando["headers"])
    assert huvuden["Authorization"].startswith("Bearer "), "secrets.yaml ska ha hela 'Bearer <token>'"
    huvuden["Authorization"] = f"Bearer {token}"
    assert huvuden.get("Content-Type") == "application/json"
    kropp = mall(kommando["payload"], **FALT)
    return klient.request(kommando["method"].upper(), url, params=params, headers=huvuden,
                          content=kropp.encode()), json.loads(kropp)


@pytest.fixture
def api_token(anvandare):
    r = anvandare.post("/auth/tokens", json={"name": "ha"})
    r.raise_for_status()
    return r.headers["X-Plain-API-Token"]


def test_kj_create_trip_sparar_resan(readme, api, schema, anvandare, api_token, ny_klient):
    _, kommandon = ha_yaml(readme)

    r, kropp = skicka(kommandon["kj_create_trip"], api.url, api_token, ny_klient())

    assert r.status_code == 200, r.text
    # API:t ignorerar okända fält tyst, så 200 räcker inte.
    assert set(kropp) <= set(schema["components"]["schemas"]["TripIn"]["properties"])
    [resa] = anvandare.get("/trips", params={"vehicle": "ABC123"}).json()
    assert (resa["vehicle_reg"], resa["start_odometer_km"], resa["end_odometer_km"], resa["distance_km"]) == (
        "ABC123", 12345, 12420, 75)
    assert resa["purpose"] == 'Möte "A"'
    assert resa["business"] is True
    assert (resa["start_address"], resa["end_address"], resa["driver_name"]) == (
        "Storgatan 1", "Kundvägen 2", "Testförare")


def test_kj_force_update_uppdaterar_och_far_vanta(readme, api, anvandare, api_token, ny_klient, latsas_ha):
    ha = latsas_ha()
    anvandare.put("/settings", json={"ha_base_url": ha.url, "ha_token": "egen-token",
                                     "ha_odometer_entity": "sensor.odo"}).raise_for_status()
    _, kommandon = ha_yaml(readme)
    kommando = kommandon["kj_force_update"]

    r, kropp = skicka(kommando, api.url, api_token, ny_klient(), params={"wait_seconds": 0})

    assert r.status_code == 200, r.text
    assert kropp == {}
    assert r.json()["value_km"] == 1234.5
    assert ha.anrop, "låtsas-HA fick inga anrop"
    # HA avbryter efter 10 s utan timeout; API:t får ta upp till 165 s.
    assert kommando.get("timeout", 10) >= 165
