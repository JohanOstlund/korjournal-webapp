"""Home Assistant-kopplingen mot ett låtsas-HA: lyckat svar, tidsgräns, fel och fordonslåset."""
import json
import socket

import pytest
from sqlalchemy import create_engine, text

POLL = "/integrations/home-assistant/poll"
FORCE = "/integrations/home-assistant/force-update-and-poll"


def koppla(klient, url, **falt):
    kropp = {"ha_base_url": url, "ha_token": "egen-token", "ha_odometer_entity": "sensor.odo"} | falt
    klient.put("/settings", json=kropp).raise_for_status()


def hamta(klient, vag, **kropp):
    params = {"wait_seconds": 0} if vag == FORCE else None
    return klient.post(vag, params=params, json=kropp)


def fel_i_klartext(r, status):
    assert r.status_code == status, f"{r.status_code} {r.text}"
    besked = r.json()["detail"]
    assert isinstance(besked, str) and besked, r.text
    assert "value_km" not in r.json()
    return besked


@pytest.fixture
def ha(latsas_ha, anvandare):
    """Användarens eget låtsas-HA, redan inkopplat."""
    ha = latsas_ha()
    koppla(anvandare, ha.url)
    return ha


@pytest.fixture
def stangd_adress():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return f"http://127.0.0.1:{port}"


# ----- Lyckat svar -----

@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_matarstallningen_lases_fran_ha(anvandare, ha, vag):
    r = hamta(anvandare, vag)

    assert r.status_code == 200, r.text
    assert r.json()["value_km"] == 1234.5
    avlasning = ha.anrop[-1]
    assert (avlasning.metod, avlasning.vag, avlasning.auth) == ("GET", "/api/states/sensor.odo", "Bearer egen-token")


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
@pytest.mark.parametrize("fran_ha,vantat", [("76543.2109375", 76543.2), ("123456.789", 123456.8)])
def test_ha_vardet_avrundas_till_en_decimal(anvandare, ha, vag, fran_ha, vantat):
    ha.svarar_varde(fran_ha)

    r = hamta(anvandare, vag)

    assert r.status_code == 200, r.text
    assert r.json()["value_km"] == vantat


def test_force_ber_ha_uppdatera_fore_avlasningen(anvandare, ha):
    hamta(anvandare, FORCE).raise_for_status()

    assert [(a.metod, a.vag) for a in ha.anrop] == [
        ("POST", "/api/services/kia_uvo/force_update"),
        ("POST", "/api/services/kia_uvo/update"),
        ("GET", "/api/states/sensor.odo"),
    ]


def test_force_ger_vardet_aven_om_cacheuppdateringen_misslyckas(anvandare, ha):
    ha.svarar("/api/services/kia_uvo/update", 500, b"trasig")

    r = hamta(anvandare, FORCE)

    assert r.status_code == 200, r.text
    assert r.json()["value_km"] == 1234.5


# ----- Tidsgräns och fel -----

def test_tyst_ha_ger_504(anvandare, ha):
    # Tar 10 s: gränsen är fast. Force-anropets 60 s provas inte (accepterat).
    ha.svarar("/api/states/", 200, {"state": "1234.5"}, fordrojning=15)

    fel_i_klartext(hamta(anvandare, POLL), 504)


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_ha_som_inte_gar_att_na_ger_502(anvandare, stangd_adress, vag):
    koppla(anvandare, stangd_adress)

    fel_i_klartext(hamta(anvandare, vag), 502)


@pytest.mark.parametrize("ha_status", [401, 404, 500])
@pytest.mark.parametrize("vag,ha_vag", [
    (POLL, "/api/states/"),
    (FORCE, "/api/services/kia_uvo/force_update"),
    (FORCE, "/api/states/"),
], ids=["poll", "force-tjansten", "force-avlasningen"])
def test_fel_fran_ha_ger_502_med_has_statuskod(anvandare, ha, vag, ha_vag, ha_status):
    ha.svarar(ha_vag, ha_status, b"nej")

    besked = fel_i_klartext(hamta(anvandare, vag), 502)

    assert str(ha_status) in besked, besked


INTE_ETT_TAL = {
    "unavailable": {"state": "unavailable"},
    "nan": {"state": "nan"},
    "inf": {"state": "inf"},
    "state-null": {"state": None},
    "utan-state": {"entity_id": "sensor.odo"},
    "json-lista": [1234.5],
    "inte-json": b"<html>Logga in</html>",
    "tom-kropp": b"",
}


@pytest.mark.parametrize("svar", INTE_ETT_TAL.values(), ids=INTE_ETT_TAL)
def test_svar_utan_andligt_tal_ger_502(anvandare, ha, svar):
    ha.svarar("/api/states/", 200, svar)

    fel_i_klartext(hamta(anvandare, POLL), 502)


def test_force_med_obegripligt_varde_ger_502(anvandare, ha):
    ha.svarar_varde("unavailable")

    fel_i_klartext(hamta(anvandare, FORCE), 502)


# ----- Fordonslåset -----

@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_annat_fordon_an_det_kopplade_ger_409_utan_anrop_till_ha(anvandare, ha, vag):
    koppla(anvandare, ha.url, ha_vehicle_reg="ABC123")

    r = hamta(anvandare, vag, vehicle_reg="XYZ999")

    assert r.status_code == 409, f"{r.status_code} {r.text}"
    assert ha.anrop == []


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_det_kopplade_fordonet_far_sitt_varde(anvandare, ha, vag):
    koppla(anvandare, ha.url, ha_vehicle_reg="ABC123")

    r = hamta(anvandare, vag, vehicle_reg="ABC123")

    assert r.status_code == 200, r.text
    assert r.json()["value_km"] == 1234.5


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_utan_installningar_anropas_inget_ha(anvandare, vag):
    # Testmiljön ärver inga HA_*-variabler; annars hade det här kunnat nå ett riktigt HA.
    fel_i_klartext(hamta(anvandare, vag), 400)


@pytest.fixture
def globalt(latsas_ha, starta_api, ny_anvandare):
    """En API-process med globalt HA i miljön: (globalt låtsas-HA, ny användare mot den processen)."""
    ha = latsas_ha()
    process = starta_api({"HA_BASE_URL": ha.url, "HA_TOKEN": "global-token", "HA_ODOMETER_ENTITY": "sensor.global"})
    return ha, ny_anvandare(mot=process)


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_egen_adress_utan_egen_token_far_inga_anrop(globalt, latsas_ha, vag):
    _, klient = globalt
    egen = latsas_ha()
    klient.put("/settings", json={"ha_base_url": egen.url}).raise_for_status()

    r = hamta(klient, vag)

    assert egen.anrop == []
    fel_i_klartext(r, 400)


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_adress_som_bara_borjar_som_den_globala_raknas_som_egen(globalt, latsas_ha, vag):
    ha, klient = globalt
    egen = latsas_ha()
    # Den globala adressen som användarnamnsdel; värden är i själva verket den egna.
    lurig = f"{ha.url}@{egen.url.removeprefix('http://')}"
    klient.put("/settings", json={"ha_base_url": lurig}).raise_for_status()

    r = hamta(klient, vag)

    assert egen.anrop == [] and ha.anrop == []
    fel_i_klartext(r, 400)


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_utan_egna_installningar_anvands_det_globala(globalt, vag):
    ha, klient = globalt

    r = hamta(klient, vag)

    assert r.status_code == 200, r.text
    assert {a.auth for a in ha.anrop} == {"Bearer global-token"}


@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_egen_adress_och_egen_token_skickar_bara_den_egna(globalt, latsas_ha, vag):
    ha, klient = globalt
    egen = latsas_ha()
    koppla(klient, egen.url)

    r = hamta(klient, vag)

    assert r.status_code == 200, r.text
    assert {a.auth for a in egen.anrop} == {"Bearer egen-token"}
    assert ha.anrop == []


@pytest.mark.parametrize("snedstreck", ["", "/"], ids=["lika", "med-snedstreck"])
@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_egen_adress_lika_med_den_globala_anvander_global_token(globalt, vag, snedstreck):
    ha, klient = globalt
    klient.put("/settings", json={"ha_base_url": ha.url + snedstreck}).raise_for_status()

    r = hamta(klient, vag)

    assert r.status_code == 200, r.text
    assert {a.auth for a in ha.anrop} == {"Bearer global-token"}


HEMLIGT = "svarskropp-som-inte-far-synas"


@pytest.mark.parametrize("vag,ha_vag,status,kropp", [
    (POLL, "/api/states/", 500, HEMLIGT.encode()),
    (FORCE, "/api/services/kia_uvo/force_update", 500, HEMLIGT.encode()),
    (POLL, "/api/states/", 200, {"state": HEMLIGT}),
    (POLL, "/api/states/", 200, HEMLIGT.encode()),
], ids=["poll-fel", "force-fel", "state-text", "inte-json"])
def test_has_svar_speglas_inte_i_felet(anvandare, ha, vag, ha_vag, status, kropp):
    ha.svarar(ha_vag, status, kropp)

    r = hamta(anvandare, vag)

    assert r.status_code >= 400
    assert HEMLIGT not in r.text


# ----- Oanvändbar token och orimliga värden (issue #20) -----

OANVANDBARA_TOKEN = {
    "a-ring": "abcå",
    "typografisk-apostrof": "abc\u2019def",
    "radbrytning": "abc\ndef",
    "tabb": "abc\tdef",
    "del-tecken": "abc\x7fdef",
}


def las(klient):
    r = klient.get("/settings")
    assert r.status_code == 200, f"{r.status_code} {r.text}"
    return r.json()


def spara(klient, **kropp):
    # ensure_ascii: ensamma surrogat går inte att skicka med httpx json=.
    return klient.put("/settings", content=json.dumps(kropp), headers={"Content-Type": "application/json"})


def skickad_token(klient, ha):
    hamta(klient, POLL).raise_for_status()
    return ha.anrop[-1].auth.removeprefix("Bearer ")


def inget_ekas(r, token):
    assert token not in r.text
    assert json.dumps(token)[1:-1] not in r.text


@pytest.mark.parametrize("token", OANVANDBARA_TOKEN.values(), ids=OANVANDBARA_TOKEN)
def test_oanvandbar_token_nekas_vid_sparning_och_den_gamla_ligger_kvar(anvandare, ha, token):
    fore = las(anvandare)

    r = spara(anvandare, ha_token=token, ha_odometer_entity="sensor.ny", force_domain="ny")

    fel_i_klartext(r, 400)
    inget_ekas(r, token)
    assert las(anvandare) == fore
    assert skickad_token(anvandare, ha) == "egen-token"


def test_token_med_nul_ger_422_och_den_gamla_ligger_kvar(anvandare, ha):
    fore = las(anvandare)

    r = spara(anvandare, ha_token="abc\x00def", ha_odometer_entity="sensor.ny")

    assert r.status_code == 422, f"{r.status_code} {r.text}"
    assert "ha_token" in r.json()["detail"][0]["loc"]
    assert las(anvandare) == fore
    assert skickad_token(anvandare, ha) == "egen-token"


@pytest.mark.parametrize("inklistrad,vantad", [
    ("eyJ0.eyJp-_9.sig+/=", "eyJ0.eyJp-_9.sig+/="),
    ("  abc def!~\r\n", "abc def!~"),
], ids=["jwt-tecken", "blanktecken-runt-om"])
def test_token_med_utskrivbar_ascii_godtas(anvandare, ha, inklistrad, vantad):
    spara(anvandare, ha_token=inklistrad).raise_for_status()

    assert skickad_token(anvandare, ha) == vantad


def nekas_utan_anrop(klient, ha, vag, token):
    r = hamta(klient, vag)

    assert ha.anrop == []
    fel_i_klartext(r, 400)
    inget_ekas(r, token)


@pytest.mark.parametrize("token", OANVANDBARA_TOKEN.values(), ids=OANVANDBARA_TOKEN)
@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_redan_sparad_oanvandbar_token_ger_400_utan_anrop(api, anvandare, ha, vag, token):
    motor = create_engine(api.databas_url)
    with motor.begin() as c:
        andrade = c.execute(
            text("UPDATE ha_settings h JOIN users u ON u.id = h.user_id SET h.token = :t WHERE u.username = :n"),
            {"t": token, "n": anvandare.get("/auth/me").json()["username"]},
        ).rowcount
    motor.dispose()
    assert andrade == 1

    nekas_utan_anrop(anvandare, ha, vag, token)


@pytest.mark.parametrize("token", OANVANDBARA_TOKEN.values(), ids=OANVANDBARA_TOKEN)
def test_oanvandbar_ha_token_i_miljon_ger_400_utan_anrop(latsas_ha, starta_api, ny_anvandare, token):
    ha = latsas_ha()
    process = starta_api({"HA_BASE_URL": ha.url, "HA_TOKEN": token, "HA_ODOMETER_ENTITY": "sensor.global"})
    klient = ny_anvandare(mot=process)

    for vag in (POLL, FORCE):
        nekas_utan_anrop(klient, ha, vag, token)


@pytest.mark.parametrize("fran_ha", ["-1", "-0.04", "10000000.04", "10000001", "1e308"])
@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_orimligt_varde_fran_ha_ger_502_utan_varde(anvandare, ha, vag, fran_ha):
    ha.svarar_varde(fran_ha)

    fel_i_klartext(hamta(anvandare, vag), 502)


@pytest.mark.parametrize("fran_ha,vantat", [("0", 0), ("-0.0", 0), ("10000000", 10_000_000)])
@pytest.mark.parametrize("vag", [POLL, FORCE], ids=["poll", "force"])
def test_vardet_vid_gransen_godtas(anvandare, ha, vag, fran_ha, vantat):
    ha.svarar_varde(fran_ha)

    r = hamta(anvandare, vag)

    assert r.status_code == 200, r.text
    assert r.json()["value_km"] == vantat


def force_som_fastnar_i_tjansten(klient, ha, wait_seconds):
    """HA nekar tjänsteanropet, så att inget test hinner börja vänta."""
    ha.svarar("/api/services/", 500, b"nej")
    return klient.post(FORCE, params={"wait_seconds": wait_seconds}, json={})


@pytest.mark.parametrize("sekunder", [-1, 121, 10**20, 10**400], ids=["-1", "121", "20-siffror", "401-siffror"])
def test_orimlig_vantetid_ger_422_utan_anrop_till_ha(anvandare, ha, sekunder):
    r = force_som_fastnar_i_tjansten(anvandare, ha, sekunder)

    assert ha.anrop == []
    assert r.status_code == 422, f"{r.status_code} {r.text}"
    assert "wait_seconds" in r.json()["detail"][0]["loc"]


def test_vantetid_120_sekunder_godtas(anvandare, ha):
    r = force_som_fastnar_i_tjansten(anvandare, ha, 120)

    assert [a.metod for a in ha.anrop] == ["POST"]
    fel_i_klartext(r, 502)


LANGSTA_HA_FALT = {
    "ha_base_url": 10_000,
    "ha_token": 10_000,
    "ha_odometer_entity": 255,
    "ha_vehicle_reg": 64,
    "force_domain": 255,
    "force_service": 255,
}


@pytest.mark.parametrize("falt,langd", LANGSTA_HA_FALT.items(), ids=LANGSTA_HA_FALT)
def test_for_lang_ha_installning_sparar_ingenting(anvandare, ha, falt, langd):
    fore = las(anvandare)

    r = spara(anvandare, **{"force_data_json": {"ny": 1}, falt: "A" * (langd + 1)})

    assert r.status_code == 422, f"{r.status_code} {r.text}"
    assert falt in r.json()["detail"][0]["loc"]
    assert las(anvandare) == fore
    assert skickad_token(anvandare, ha) == "egen-token"


@pytest.mark.parametrize("falt,langd", LANGSTA_HA_FALT.items(), ids=LANGSTA_HA_FALT)
def test_langsta_tillatna_ha_installning_sparas(anvandare, falt, langd):
    r = spara(anvandare, **{falt: "A" * langd})

    assert r.status_code == 200, f"{r.status_code} {r.text}"
    sparat = las(anvandare)
    if falt == "ha_token":
        assert sparat["ha_token_set"] is True
    else:
        assert sparat[falt] == "A" * langd


@pytest.mark.parametrize("antal", [33, 64])
def test_regnr_som_blir_for_langt_som_versaler_sparar_ingenting(anvandare, ha, antal):
    fore = las(anvandare)

    r = spara(anvandare, ha_vehicle_reg="ß" * antal, ha_odometer_entity="sensor.ny")

    assert r.status_code in (400, 422), f"{r.status_code} {r.text}"
    assert las(anvandare) == fore


def test_regnr_som_blir_64_tecken_som_versaler_sparas(anvandare):
    spara(anvandare, ha_vehicle_reg="ß" * 32).raise_for_status()

    assert las(anvandare)["ha_vehicle_reg"] == "SS" * 32


@pytest.mark.parametrize("data", [
    {"a": "x" * 10_001},
    {"x" * 10_001: 1},
    {"a": "x" * 70_000},
], ids=["varde", "nyckel", "storre-an-kolumnen"])
def test_for_stor_force_data_json_sparar_ingenting(anvandare, ha, data):
    fore = las(anvandare)

    r = spara(anvandare, force_data_json=data, ha_odometer_entity="sensor.ny")

    assert r.status_code in (400, 422), f"{r.status_code} {r.text[:300]}"
    assert las(anvandare) == fore


@pytest.mark.parametrize("data", [
    {"a": "x" * 9_000},
    {"bil": "\U0001F697 å", "nästlad": {"lista": [1, None]}},
], ids=["9000-tecken", "emoji-och-a-ring"])
def test_rimlig_force_data_json_sparas(anvandare, data):
    spara(anvandare, force_data_json=data).raise_for_status()

    assert las(anvandare)["force_data_json"] == data


@pytest.mark.parametrize("data", [
    {"\ud800": 1},
    {"a": "\ud800"},
    {"a": {"b": ["ok", "\udfff"]}},
    {"a": [{"\udfff": 1}]},
], ids=["nyckel", "varde", "nastlat-varde", "nastlad-nyckel"])
def test_ensamt_surrogat_i_force_data_json_ger_400(anvandare, ha, data):
    fore = las(anvandare)

    r = spara(anvandare, force_data_json=data, ha_odometer_entity="sensor.ny")

    assert r.status_code == 400, f"{r.status_code} {r.text}"
    assert las(anvandare) == fore


def test_for_djupt_nastlad_force_data_json_sparar_ingenting(anvandare):
    """Inom teckengränsen, men för djup för att gå att lämna tillbaka i svaret."""
    fore = las(anvandare)
    data = 1
    for _ in range(400):
        data = {"a": data}

    r = spara(anvandare, force_data_json=data, ha_odometer_entity="sensor.ny")

    assert r.status_code == 400, f"{r.status_code} {r.text[:200]}"
    assert las(anvandare) == fore


@pytest.mark.parametrize("kropp", [
    b'{"state": ' + b"9" * 400 + b"}",
    b'{"state": ' + b"[" * 100_000 + b"]" * 100_000 + b"}",
], ids=["heltal-400-siffror", "djupt-nastlad"])
def test_svar_fran_ha_som_inte_gar_att_tolka_ger_502(anvandare, ha, kropp):
    ha.svarar("/api/states/", 200, kropp)

    fel_i_klartext(hamta(anvandare, POLL), 502)


def test_ha_token_i_miljon_trimmas(latsas_ha, starta_api, ny_anvandare):
    ha = latsas_ha()
    process = starta_api({"HA_BASE_URL": ha.url, "HA_TOKEN": "  miljo-token\n", "HA_ODOMETER_ENTITY": "sensor.global"})
    klient = ny_anvandare(mot=process)

    r = hamta(klient, POLL)

    assert r.status_code == 200, f"{r.status_code} {r.text}"
