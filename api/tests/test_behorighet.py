"""Behörighet: inloggning, adminvägar, att ingen når en annans data, API-token, radera användare."""
import io

import pytest
from pypdf import PdfReader
from sqlalchemy import create_engine, text

from conftest import LOSENORD

OPPNA = {("post", "/auth/login"), ("post", "/auth/token"), ("post", "/auth/logout"), ("get", "/health")}

ADMINVAGAR = [
    ("post", "/admin/users", {"username": "smyg", "password": LOSENORD}),
    ("get", "/admin/users", None),
    ("delete", "/admin/users/{user_id}", None),
]
TUR = {"vehicle_reg": "ABC123", "started_at": "2025-03-01T08:00:00", "ended_at": "2025-03-01T09:00:00"}
SKYDDADE = ADMINVAGAR + [
    ("get", "/auth/me", None),
    ("post", "/auth/change-password", {"current_password": LOSENORD, "new_password": LOSENORD}),
    ("post", "/auth/tokens", {"name": "x"}),
    ("get", "/auth/tokens", None),
    ("delete", "/auth/tokens/{token_id}", None),
    ("get", "/settings", None),
    ("put", "/settings", {}),
    ("post", "/integrations/home-assistant/poll", {}),
    ("post", "/integrations/home-assistant/force-update-and-poll", {}),
    ("post", "/trips/start", {"vehicle_reg": "ABC123"}),
    ("post", "/trips/finish", {"vehicle_reg": "ABC123"}),
    ("post", "/trips", TUR),
    ("put", "/trips/{trip_id}", TUR),
    ("delete", "/trips/{trip_id}", None),
    ("get", "/trips", None),
    ("get", "/templates", None),
    ("post", "/templates", {"name": "x"}),
    ("put", "/templates/{tpl_id}", {"name": "x"}),
    ("delete", "/templates/{tpl_id}", None),
    ("get", "/exports/journal.csv", None),
    ("get", "/exports/journal.pdf", None),
]


def anrop(klient, metod, vag, kropp=None, **kwargs):
    vag = vag.format(user_id=999999, token_id=999999, trip_id=999999, tpl_id=999999)
    return klient.request(metod.upper(), vag, json=kropp, **kwargs)


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text}"
    return r


def namn_pa(klient):
    return ok(klient.get("/auth/me")).json()["username"]


def anvandar_id(admin, namn):
    [u] = [u for u in ok(admin.get("/admin/users")).json() if u["username"] == namn]
    return u["id"]


def skapa_resa(klient, regnr, **falt):
    return ok(klient.post("/trips", json=TUR | {"vehicle_reg": regnr} | falt)).json()


def skapa_mall(klient, **falt):
    return ok(klient.post("/templates", json={"name": "Kundbesök"} | falt)).json()


def skapa_token(klient):
    """Ger (API-tokenens id, klartexten)."""
    r = ok(klient.post("/auth/tokens", json={"name": "automation"}))
    return r.json()["id"], r.headers["X-Plain-API-Token"]


def med_token(ny_klient, klartext):
    klient = ny_klient()
    klient.headers["Authorization"] = f"Bearer {klartext}"
    return klient


def resor(klient, **params):
    return ok(klient.get("/trips", params=params)).json()


# ----- Utan inloggning, och adminvägarna -----

@pytest.mark.parametrize("metod,vag,kropp", SKYDDADE, ids=[f"{m}-{v}" for m, v, _ in SKYDDADE])
def test_skyddad_vag_ger_401_utan_inloggning(ny_klient, metod, vag, kropp):
    r = anrop(ny_klient(), metod, vag, kropp)

    assert r.status_code == 401, f"{r.status_code} {r.text}"


def test_alla_vagar_ar_antingen_provade_eller_uttalat_oppna(ny_klient):
    """En ny väg i API:t ska in i SKYDDADE eller OPPNA."""
    schema = ny_klient().get("/openapi.json").json()
    finns = {(metod, vag) for vag, metoder in schema["paths"].items() for metod in metoder}

    assert finns == OPPNA | {(metod, vag) for metod, vag, _ in SKYDDADE}


@pytest.mark.parametrize("bevis", [{"Authorization": "Bearer pahittad"}, {"Cookie": "session=pahittad"}])
def test_pahittad_inloggning_ger_401(ny_klient, bevis):
    assert ny_klient().get("/trips", headers=bevis).status_code == 401


@pytest.mark.parametrize("metod,vag,kropp", ADMINVAGAR, ids=[f"{m}-{v}" for m, v, _ in ADMINVAGAR])
def test_adminvag_ger_403_for_vanlig_anvandare(anvandare, metod, vag, kropp):
    r = anrop(anvandare, metod, vag, kropp)

    assert r.status_code == 403, f"{r.status_code} {r.text}"


def test_vanlig_anvandare_kan_inte_radera_en_annan(admin, ny_anvandare):
    a, b = ny_anvandare(), ny_anvandare()
    a_id = anvandar_id(admin, namn_pa(a))

    assert b.delete(f"/admin/users/{a_id}").status_code == 403
    assert anvandar_id(admin, namn_pa(a)) == a_id


# ----- En annans data -----

def test_en_annans_resa_kan_inte_andras_tas_bort_eller_avslutas(ny_anvandare, regnr):
    a, b = ny_anvandare(), ny_anvandare()
    ok(a.post("/trips/start", json={"vehicle_reg": regnr, "started_at": "2025-03-01T08:00:00", "purpose": "A"}))
    [fore] = resor(a)

    svar = [
        b.put(f"/trips/{fore['id']}", json=TUR | {"vehicle_reg": regnr, "purpose": "B"}),
        b.delete(f"/trips/{fore['id']}"),
        b.post("/trips/finish", json={"trip_id": fore["id"]}),
        b.post("/trips/finish", json={"vehicle_reg": regnr}),
    ]

    assert [r.status_code for r in svar] == [404, 404, 404, 404], [r.text for r in svar]
    assert resor(a) == [fore]
    assert fore["ended_at"] is None


def test_en_annans_mall_kan_inte_andras_eller_tas_bort(ny_anvandare):
    a, b = ny_anvandare(), ny_anvandare()
    mall = skapa_mall(a, default_purpose="A")

    svar = [
        b.put(f"/templates/{mall['id']}", json={"name": "Kapad"}),
        b.delete(f"/templates/{mall['id']}"),
    ]

    assert [r.status_code for r in svar] == [404, 404], [r.text for r in svar]
    assert ok(a.get("/templates")).json() == [mall]


def test_en_annans_token_kan_inte_tas_bort(ny_anvandare, ny_klient):
    a, b = ny_anvandare(), ny_anvandare()
    token_id, klartext = skapa_token(a)

    assert b.delete(f"/auth/tokens/{token_id}").status_code == 404
    ok(med_token(ny_klient, klartext).get("/trips"))


def test_listor_och_export_visar_bara_egna_uppgifter(ny_anvandare, regnr):
    a, b = ny_anvandare(), ny_anvandare()
    skapa_resa(a, regnr, purpose="HemligtArende", start_address="Hemliggatan")
    skapa_mall(a, name="HemligMall")
    skapa_resa(b, f"{regnr}B", purpose="EgetArende")

    assert [t["purpose"] for t in resor(b)] == ["EgetArende"]
    assert resor(b, vehicle=regnr) == []
    assert ok(b.get("/templates")).json() == []
    assert ok(b.get("/auth/tokens")).json() == []
    csv = ok(b.get("/exports/journal.csv", params={"year": 2025})).content.decode("utf-8-sig")
    pdf = ok(b.get("/exports/journal.pdf", params={"year": 2025})).content
    pdf_text = " ".join(sida.extract_text() for sida in PdfReader(io.BytesIO(pdf)).pages)
    for text in (csv, pdf_text):
        assert "EgetArende" in text
        assert "Hemlig" not in text


def test_en_annans_installningar_syns_inte_och_paverkas_inte(ny_anvandare):
    a, b = ny_anvandare(), ny_anvandare()
    fore = ok(a.put("/settings", json={
        "ha_base_url": "http://127.0.0.1:1", "ha_token": "a-token", "ha_odometer_entity": "sensor.a",
    })).json()

    tomt = ok(b.get("/settings")).json()
    ok(b.put("/settings", json={"ha_odometer_entity": "sensor.b"}))

    assert tomt["ha_base_url"] is None
    assert tomt["ha_odometer_entity"] is None
    assert tomt["ha_token_set"] is False
    assert ok(a.get("/settings")).json() == fore


# ----- API-token -----

def test_api_token_lamnas_en_gang_fungerar_och_slutar_fungera_nar_den_tas_bort(anvandare, ny_klient, regnr):
    skapa_resa(anvandare, regnr)

    token_id, klartext = skapa_token(anvandare)

    lista = ok(anvandare.get("/auth/tokens"))
    assert [t["id"] for t in lista.json()] == [token_id]
    assert klartext not in lista.text
    automation = med_token(ny_klient, klartext)
    assert [t["vehicle_reg"] for t in resor(automation)] == [regnr]

    ok(anvandare.delete(f"/auth/tokens/{token_id}"))

    assert automation.get("/trips").status_code == 401


def test_inloggnings_jwt_som_bearer_far_skapa_och_aterkalla_tokens(anvandare, ny_klient):
    """Sparren gäller API-token, inte allt som skickas i Authorization."""
    r = ok(ny_klient().post("/auth/token", json={"username": namn_pa(anvandare), "password": LOSENORD}))
    inloggad = med_token(ny_klient, r.json()["access_token"])

    token_id, klartext = skapa_token(inloggad)
    ok(inloggad.delete(f"/auth/tokens/{token_id}"))

    assert med_token(ny_klient, klartext).get("/trips").status_code == 401


def test_utgangen_api_token_ger_401(api, anvandare, ny_klient):
    token_id, klartext = skapa_token(anvandare)
    ok(med_token(ny_klient, klartext).get("/trips"))
    # API:t kan inte skapa en utgången token, och den går inte att vänta ut: flytta utgången i databasen.
    motor = create_engine(api.databas_url)
    with motor.begin() as c:
        c.execute(text("UPDATE api_tokens SET expires_at = '2000-01-01' WHERE id = :id"), {"id": token_id})
    motor.dispose()

    svar = med_token(ny_klient, klartext).get("/trips")

    assert svar.status_code == 401, f"{svar.status_code} {svar.text}"


# ----- Radera användare -----

def test_anvandare_utan_data_kan_raderas(admin, anvandare, ny_klient):
    namn = namn_pa(anvandare)

    ok(admin.delete(f"/admin/users/{anvandar_id(admin, namn)}"))

    assert namn not in [u["username"] for u in ok(admin.get("/admin/users")).json()]
    assert ny_klient().post("/auth/login", json={"username": namn, "password": LOSENORD}).status_code == 401
    assert anvandare.get("/trips").status_code == 401


DATA = {
    "resa": (lambda k, regnr: skapa_resa(k, regnr), "/trips"),
    "mall": (lambda k, regnr: skapa_mall(k), "/templates"),
    "token": (lambda k, regnr: skapa_token(k), "/auth/tokens"),
    "installning": (lambda k, regnr: ok(k.put("/settings", json={"ha_odometer_entity": "sensor.o"})), "/settings"),
}


@pytest.mark.parametrize("sort", DATA)
def test_anvandare_med_data_kan_inte_raderas(admin, anvandare, logga_in, regnr, sort):
    skapa, vag = DATA[sort]
    skapa(anvandare, regnr)
    fore = ok(anvandare.get(vag)).json()
    namn = namn_pa(anvandare)

    r = admin.delete(f"/admin/users/{anvandar_id(admin, namn)}")

    assert r.status_code == 409, f"{r.status_code} {r.text}"
    assert isinstance(r.json()["detail"], str) and r.json()["detail"]
    assert ok(logga_in(namn, LOSENORD).get(vag)).json() == fore


# ----- Inloggningsgränsen -----

@pytest.mark.parametrize("vag", ["/auth/login", "/auth/token"])
def test_sjatte_inloggningsforsoket_pa_en_minut_ger_429(anvandare, ny_klient, vag):
    namn = namn_pa(anvandare)
    klient = ny_klient()
    fel = [klient.post(vag, json={"username": namn, "password": "fel-losenord"}).status_code for _ in range(5)]

    r = klient.post(vag, json={"username": namn, "password": LOSENORD})

    assert fel == [401] * 5
    assert r.status_code == 429, f"{r.status_code} {r.text}"


def test_api_token_far_varken_skapa_eller_aterkalla_tokens(anvandare, ny_klient):
    forsta_id, forsta = skapa_token(anvandare)
    andra_id, andra = skapa_token(anvandare)
    automation = med_token(ny_klient, forsta)
    fore = ok(anvandare.get("/auth/tokens")).json()

    svar = [
        automation.post("/auth/tokens", json={"name": "ny"}),
        automation.delete(f"/auth/tokens/{andra_id}"),
        automation.delete(f"/auth/tokens/{forsta_id}"),
    ]

    assert [r.status_code for r in svar] == [403, 403, 403], [r.text for r in svar]
    assert ok(anvandare.get("/auth/tokens")).json() == fore
    assert ok(automation.get("/auth/tokens")).json() == fore
    ok(med_token(ny_klient, andra).get("/trips"))


@pytest.mark.parametrize("dagar", [0, -1])
def test_api_token_med_giltighet_under_en_dag_avvisas(anvandare, dagar):
    r = anvandare.post("/auth/tokens", json={"name": "automation", "expires_days": dagar})

    assert r.status_code == 422, f"{r.status_code} {r.text}"
    assert ok(anvandare.get("/auth/tokens")).json() == []
