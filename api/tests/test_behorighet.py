"""Behörighet: inloggning, adminvägar, att ingen når en annans data, API-token, radera användare."""
import uuid
from datetime import datetime, timedelta

import bcrypt
import pytest
from sqlalchemy import create_engine, text

from conftest import LOSENORD
from pdftext import pdf_text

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
    for text in (csv, pdf_text(pdf)):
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


# ----- Orimliga värden i API-token och konton (issue #20) -----

def tokens(klient):
    return ok(klient.get("/auth/tokens")).json()


def anvandare_i_listan(admin):
    return ok(admin.get("/admin/users")).json()


def nytt_namn(langd=14):
    return f"u-{uuid.uuid4().hex[:12]}".ljust(langd, "x")


def logga_in_status(ny_klient, namn, losenord, vag="/auth/login"):
    return ny_klient().post(vag, json={"username": namn, "password": losenord}).status_code


@pytest.mark.parametrize("dagar", [36501, 3_000_000, 10**20])
def test_for_lang_giltighetstid_avvisas(anvandare, dagar):
    r = anvandare.post("/auth/tokens", json={"name": "automation", "expires_days": dagar})

    assert r.status_code == 422, f"{r.status_code} {r.text[:200]}"
    assert any("expires_days" in fel["loc"] for fel in r.json()["detail"]), r.text
    assert tokens(anvandare) == []


def test_giltighetstid_36500_dagar_godtas(anvandare):
    r = ok(anvandare.post("/auth/tokens", json={"name": "automation", "expires_days": 36500}))

    kvar = datetime.fromisoformat(r.json()["expires_at"]) - datetime.fromisoformat(r.json()["created_at"])
    assert abs(kvar - timedelta(days=36500)) < timedelta(minutes=1)


@pytest.mark.parametrize("falt", ["name", "scope"])
@pytest.mark.parametrize("tecken", ["å", "\U0001F697"], ids=["a-ring", "emoji"])
def test_tokenfalt_far_vara_100_tecken_men_inte_101(anvandare, falt, tecken):
    r = anvandare.post("/auth/tokens", json={"name": "t", falt: tecken * 101})

    assert r.status_code == 422, f"{r.status_code} {r.text[:200]}"
    assert any(falt in fel["loc"] for fel in r.json()["detail"]), r.text
    assert tokens(anvandare) == []

    ok(anvandare.post("/auth/tokens", json={"name": "t", falt: tecken * 100}))
    [sparad] = tokens(anvandare)
    assert sparad[falt] == tecken * 100


def test_anvandarnamn_far_vara_190_tecken_men_inte_191(admin, ny_klient):
    namn = nytt_namn(190)
    fore = anvandare_i_listan(admin)

    r = admin.post("/admin/users", json={"username": namn + "x", "password": LOSENORD})

    assert r.status_code == 422, f"{r.status_code} {r.text[:200]}"
    assert any("username" in fel["loc"] for fel in r.json()["detail"]), r.text
    assert anvandare_i_listan(admin) == fore

    ok(admin.post("/admin/users", json={"username": namn, "password": LOSENORD}))
    assert logga_in_status(ny_klient, namn, LOSENORD) == 200


# 72 byte i UTF-8 är bcrypts gräns: ASCII, två byte per tecken och fyra byte per tecken.
LOSENORD_72_BYTE = ["a" * 72, "å" * 36, "\U0001F697" * 18]
LOSENORD_OVER_72_BYTE = ["a" * 73, "å" * 37, "\U0001F697" * 18 + "a", "a" * 10_000]
LANGA_IDS = ["ascii", "a-ring", "emoji"]


def begripligt_nekat(r, falt, losenord):
    assert r.status_code in (400, 422), f"{r.status_code} {r.text[:200]}"
    detalj = r.json()["detail"]
    if r.status_code == 400:
        assert "lösenord" in detalj.lower(), r.text
    else:
        assert any(falt in fel["loc"] for fel in detalj), r.text
    assert losenord not in r.text


@pytest.mark.parametrize("losenord", LOSENORD_OVER_72_BYTE, ids=LANGA_IDS + ["10000-tecken"])
def test_for_langt_losenord_skapar_ingen_anvandare(admin, losenord):
    fore = anvandare_i_listan(admin)

    r = admin.post("/admin/users", json={"username": nytt_namn(), "password": losenord})

    begripligt_nekat(r, "password", losenord)
    assert anvandare_i_listan(admin) == fore


@pytest.mark.parametrize("losenord", LOSENORD_OVER_72_BYTE, ids=LANGA_IDS + ["10000-tecken"])
def test_for_langt_losenord_byter_inget(anvandare, ny_klient, losenord):
    namn = namn_pa(anvandare)

    r = anvandare.post("/auth/change-password", json={"current_password": LOSENORD, "new_password": losenord})

    begripligt_nekat(r, "new_password", losenord)
    assert logga_in_status(ny_klient, namn, LOSENORD) == 200


@pytest.mark.parametrize("losenord", LOSENORD_72_BYTE, ids=LANGA_IDS)
def test_losenord_pa_72_byte_gar_att_skapa_och_logga_in_med(admin, ny_klient, losenord):
    namn = nytt_namn()

    ok(admin.post("/admin/users", json={"username": namn, "password": losenord}))

    assert logga_in_status(ny_klient, namn, losenord) == 200


@pytest.mark.parametrize("losenord", LOSENORD_72_BYTE, ids=LANGA_IDS)
def test_losenord_pa_72_byte_gar_att_byta_till_och_logga_in_med(anvandare, ny_klient, losenord):
    namn = namn_pa(anvandare)

    ok(anvandare.post("/auth/change-password", json={"current_password": LOSENORD, "new_password": losenord}))

    assert logga_in_status(ny_klient, namn, losenord) == 200
    assert logga_in_status(ny_klient, namn, LOSENORD) == 401


def test_losenord_under_8_tecken_avvisas_som_forut(admin, anvandare):
    fore = anvandare_i_listan(admin)

    svar = [
        admin.post("/admin/users", json={"username": nytt_namn(), "password": "a" * 7}),
        anvandare.post("/auth/change-password", json={"current_password": LOSENORD, "new_password": "a" * 7}),
    ]

    assert [r.status_code for r in svar] == [400, 400], [r.text for r in svar]
    assert anvandare_i_listan(admin) == fore


# Långa lösenord sparade med bcrypt 4, som tyst bara läste de första 72 byten.
# I det andra går byte 72 mitt i ett å: kapningen ska ske på byte, inte tecken.
GAMLA_LOSENORD = ["Langt-losen-" + "x" * 68, "a" + "å" * 50]


def med_gammal_hash(api, klient, losenord):
    """Ger användaren den hash som bcrypt 4 hade sparat. API:t kan inte skapa den."""
    namn = namn_pa(klient)
    hashad = bcrypt.hashpw(losenord.encode()[:72], bcrypt.gensalt()).decode()
    motor = create_engine(api.databas_url)
    with motor.begin() as c:
        r = c.execute(text("UPDATE users SET password_hash = :h WHERE username = :n"), {"h": hashad, "n": namn})
        assert r.rowcount == 1
    motor.dispose()
    return namn


@pytest.mark.parametrize("vag", ["/auth/login", "/auth/token"])
@pytest.mark.parametrize("losenord", GAMLA_LOSENORD, ids=["ascii", "kapat-mitt-i-a-ring"])
def test_langt_losenord_sparat_med_aldre_bcrypt_gar_att_logga_in_med(api, anvandare, ny_klient, losenord, vag):
    namn = med_gammal_hash(api, anvandare, losenord)

    assert logga_in_status(ny_klient, namn, losenord, vag) == 200
    # Fel redan i början, inom de 72 byten.
    assert logga_in_status(ny_klient, namn, "F" + losenord[1:], vag) == 401
    assert logga_in_status(ny_klient, namn, losenord[:20], vag) == 401


def test_langt_losenord_sparat_med_aldre_bcrypt_gar_att_byta(api, anvandare, ny_klient):
    namn = med_gammal_hash(api, anvandare, GAMLA_LOSENORD[0])

    ok(anvandare.post(
        "/auth/change-password", json={"current_password": GAMLA_LOSENORD[0], "new_password": "Nytt-losen-1"},
    ))

    assert logga_in_status(ny_klient, namn, "Nytt-losen-1") == 200
