"""Home Assistant-kopplingen mot ett låtsas-HA: lyckat svar, tidsgräns, fel och fordonslåset."""
import socket

import pytest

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
