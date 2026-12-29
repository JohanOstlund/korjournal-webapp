"""Resor: starta, avsluta, skapa i efterhand, ändra, ta bort. Mätarställning, sträcka och tid."""
import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, text

from pdftext import pdf_text, utan_blanksteg

DAG = "2025-03-01T"
VAGAR = ["create", "update", "finish"]


def resor(klient, regnr):
    r = klient.get("/trips", params={"vehicle": regnr})
    assert r.status_code == 200, r.text
    return r.json()


def resa(regnr, start="08:00", slut="09:00", **falt):
    return {"vehicle_reg": regnr, "started_at": f"{DAG}{start}:00", "ended_at": f"{DAG}{slut}:00", **falt}


def skapa(klient, regnr, *tider, **falt):
    r = klient.post("/trips", json=resa(regnr, *tider, **falt))
    assert r.status_code == 200, r.text
    return r.json()


def starta(klient, regnr, tid="10:00", **falt):
    r = klient.post("/trips/start", json={"vehicle_reg": regnr, "started_at": f"{DAG}{tid}:00", **falt})
    assert r.status_code == 200, r.text
    return r.json()


def avsluta(klient, trip, tid="11:00", **falt):
    return klient.post("/trips/finish", json={"trip_id": trip["id"], "ended_at": f"{DAG}{tid}:00", **falt})


def forsok(klient, regnr, vag, slut="11:00", **falt):
    """Skickar en resa som börjar 10:00 och har startmätare 1000 via en av de tre vägarna."""
    start_km = falt.pop("start_odometer_km", 1000)
    if vag == "create":
        return klient.post("/trips", json=resa(regnr, "10:00", slut, start_odometer_km=start_km, **falt))
    if vag == "update":
        trip = skapa(klient, regnr, "10:00", "11:00", start_odometer_km=1000, end_odometer_km=1012)
        return klient.put(f"/trips/{trip['id']}", json=resa(regnr, "10:00", slut, start_odometer_km=start_km, **falt))
    trip = starta(klient, regnr, start_odometer_km=start_km)
    return avsluta(klient, trip, slut, **falt)


def avvisas_utan_andring(klient, regnr, vag, **falt):
    """Kräver 400 och att listan är likadan som före det avvisade anropet."""
    if vag == "create":
        fore, anrop = [], lambda: klient.post("/trips", json=resa(regnr, "10:00", **{"slut": "11:00", **falt}))
    elif vag == "update":
        trip = skapa(klient, regnr, "10:00", "11:00", start_odometer_km=1000, end_odometer_km=1012)
        fore = resor(klient, regnr)
        anrop = lambda: klient.put(f"/trips/{trip['id']}", json=resa(regnr, "10:00", **{"slut": "11:00", **falt}))
    else:
        trip = starta(klient, regnr, start_odometer_km=1000)
        fore = resor(klient, regnr)
        kropp = dict(falt)
        kropp.pop("start_odometer_km", None)
        anrop = lambda: avsluta(klient, trip, kropp.pop("slut", "11:00"), **kropp)
    r = anrop()
    assert r.status_code == 400, f"{r.status_code} {r.text}"
    assert resor(klient, regnr) == fore
    return r


def utc(varde):
    """Tidpunkten i ett svar som naiv UTC. API:ts tider utan tidszon är UTC."""
    t = datetime.fromisoformat(varde.replace("Z", "+00:00"))
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


# ----- Starta och avsluta -----

def test_syftet_star_kvar_nar_resan_avslutas_efter_omladdning(anvandare, regnr):
    starta(anvandare, regnr, start_odometer_km=1000, purpose="Kundbesök Åre")
    pagaende = resor(anvandare, regnr)[0]

    r = avsluta(anvandare, pagaende, end_odometer_km=1012.5)

    assert r.status_code == 200, r.text
    [sparad] = resor(anvandare, regnr)
    assert sparad["purpose"] == "Kundbesök Åre"
    assert sparad["distance_km"] == 12.5
    assert sparad["ended_at"] is not None


def test_nasta_resas_start_fyller_i_forra_resans_slut(anvandare, regnr):
    skapa(anvandare, regnr, "06:00", "07:00", start_odometer_km=900)
    skapa(anvandare, regnr, "08:00", "09:00", start_odometer_km=1000)

    starta(anvandare, regnr, "10:00", start_odometer_km=1012.5)

    slut = {t["started_at"][11:16]: (t["end_odometer_km"], t["distance_km"]) for t in resor(anvandare, regnr)}
    assert slut == {"06:00": (None, None), "08:00": (1012.5, 12.5), "10:00": (None, None)}


@pytest.mark.parametrize("forra,start_km", [
    ({"start_odometer_km": 1000, "end_odometer_km": 1010}, 1012),
    ({"start_odometer_km": 1000}, 990),
    ({"start_odometer_km": 1000}, None),
], ids=["har-redan-slut", "lagre-an-forra-starten", "start-saknas"])
def test_forra_resan_ror_sig_inte(anvandare, regnr, forra, start_km):
    fore = skapa(anvandare, regnr, "08:00", "09:00", **forra)

    starta(anvandare, regnr, "10:00", start_odometer_km=start_km)

    assert fore in resor(anvandare, regnr)


def test_bara_samma_anvandare_och_bil_fylls_i(ny_anvandare, regnr):
    en, annan = ny_anvandare(), ny_anvandare()
    fore = skapa(en, regnr, "08:00", "09:00", start_odometer_km=1000)
    andra_bilen = skapa(annan, f"{regnr}X", "08:00", "09:00", start_odometer_km=1000)

    starta(annan, regnr, "10:00", start_odometer_km=1012)

    assert resor(en, regnr) == [fore]
    assert resor(annan, f"{regnr}X") == [andra_bilen]


def test_bara_en_pagaende_resa_per_regnr(anvandare, regnr):
    starta(anvandare, regnr, "10:00")

    r = anvandare.post("/trips/start", json={"vehicle_reg": regnr, "started_at": f"{DAG}12:00:00"})

    assert r.status_code == 400, r.text
    assert len(resor(anvandare, regnr)) == 1


def test_overlappande_resa_avvisas(anvandare, regnr):
    skapa(anvandare, regnr, "08:00", "09:00")

    r = anvandare.post("/trips", json=resa(regnr, "08:30", "09:30"))

    assert r.status_code == 400, r.text
    assert len(resor(anvandare, regnr)) == 1


# ----- Ogiltiga värden -----

@pytest.mark.parametrize("slut", ["10:00", "09:00"])
@pytest.mark.parametrize("vag", VAGAR)
def test_sluttid_fore_eller_lika_med_start_avvisas(anvandare, regnr, vag, slut):
    avvisas_utan_andring(anvandare, regnr, vag, slut=slut)


@pytest.mark.parametrize("vag", VAGAR)
def test_slutmatare_under_start_avvisas_med_besked_pa_svenska(anvandare, regnr, vag):
    r = avvisas_utan_andring(anvandare, regnr, vag, start_odometer_km=1000, end_odometer_km=999)

    besked = r.json()["detail"]
    assert isinstance(besked, str), besked
    assert "999" in besked and "1000" in besked, besked
    assert any(ord_ in besked.lower() for ord_ in ("mätar", "lägre", "mindre")), besked


def test_resan_kan_avslutas_med_ratt_varde_efter_ett_avvisat(anvandare, regnr):
    trip = starta(anvandare, regnr, start_odometer_km=1000)
    assert avsluta(anvandare, trip, end_odometer_km=999).status_code == 400
    assert resor(anvandare, regnr)[0]["ended_at"] is None

    r = avsluta(anvandare, trip, end_odometer_km=1001)

    assert r.status_code == 200, r.text
    assert r.json()["distance_km"] == 1


@pytest.mark.parametrize("vag", VAGAR)
def test_lika_matarstallning_ger_strackan_noll(anvandare, regnr, vag):
    r = forsok(anvandare, regnr, vag, end_odometer_km=1000)

    assert r.status_code == 200, r.text
    assert r.json()["distance_km"] == 0
    assert resor(anvandare, regnr)[0]["distance_km"] == 0


@pytest.mark.parametrize("vag", VAGAR)
def test_negativ_stracka_avvisas(anvandare, regnr, vag):
    avvisas_utan_andring(anvandare, regnr, vag, distance_km=-5)


# ----- Mätarställningar från 100 000 km (issue #17) -----

def test_start_och_avslut_over_100000_lases_tillbaka_oforandrade(anvandare, regnr):
    trip = starta(anvandare, regnr, start_odometer_km=123456.7)

    r = avsluta(anvandare, trip, end_odometer_km=123468.9)

    assert r.status_code == 200, r.text
    [sparad] = resor(anvandare, regnr)
    assert (sparad["start_odometer_km"], sparad["end_odometer_km"], sparad["distance_km"]) == (123456.7, 123468.9, 12.2)


@pytest.mark.parametrize("vag", VAGAR)
def test_slut_strax_under_start_avvisas(anvandare, regnr, vag):
    r = forsok(anvandare, regnr, vag, start_odometer_km=123456.7, end_odometer_km=123456.6)

    assert r.status_code == 400, f"{r.status_code} {r.text}"


@pytest.mark.parametrize("vag", VAGAR)
def test_slut_lika_med_start_over_100000_godtas(anvandare, regnr, vag):
    r = forsok(anvandare, regnr, vag, start_odometer_km=123456.7, end_odometer_km=123456.7)

    assert r.status_code == 200, r.text
    sparad = resor(anvandare, regnr)[0]
    assert (sparad["start_odometer_km"], sparad["end_odometer_km"], sparad["distance_km"]) == (123456.7, 123456.7, 0)


@pytest.mark.parametrize("varde", [123456.7, 123456.78, 700000.1])
def test_nya_varden_avrundas_aldrig(anvandare, regnr, varde):
    skapa(anvandare, regnr, start_odometer_km=varde, end_odometer_km=varde, distance_km=varde)
    mall = {"name": f"m-{regnr}", "default_distance_km": varde}
    anvandare.post("/templates", json=mall).raise_for_status()

    [sparad] = resor(anvandare, regnr)
    assert (sparad["start_odometer_km"], sparad["end_odometer_km"], sparad["distance_km"]) == (varde,) * 3
    assert [m["default_distance_km"] for m in anvandare.get("/templates").json()] == [varde]


# ----- Ändra och ta bort -----

def test_strackan_raknas_fran_matarstallningen_och_andringen_syns_i_listan(anvandare, regnr):
    trip = skapa(anvandare, regnr, start_odometer_km=1000, end_odometer_km=1012.5, purpose="Lunch")
    assert trip["distance_km"] == 12.5

    r = anvandare.put(
        f"/trips/{trip['id']}",
        json=resa(regnr, start_odometer_km=1000, end_odometer_km=1020, purpose="Kundbesök"),
    )

    assert r.status_code == 200, r.text
    [sparad] = resor(anvandare, regnr)
    assert (sparad["end_odometer_km"], sparad["distance_km"], sparad["purpose"]) == (1020, 20, "Kundbesök")


def test_andring_utan_matarvarden_och_stracka_tommer_strackan(anvandare, regnr):
    trip = skapa(anvandare, regnr, start_odometer_km=1000, end_odometer_km=1012)

    r = anvandare.put(f"/trips/{trip['id']}", json=resa(regnr))

    assert r.status_code == 200, r.text
    assert resor(anvandare, regnr)[0]["distance_km"] is None


def test_borttagen_resa_finns_inte_kvar_och_kan_inte_avslutas(anvandare, regnr):
    trip = starta(anvandare, regnr)

    r = anvandare.delete(f"/trips/{trip['id']}")

    assert r.status_code == 200, r.text
    assert resor(anvandare, regnr) == []
    assert avsluta(anvandare, trip).status_code == 404


# ----- Tidszoner -----

def test_tid_med_tidszon_sparas_som_utc_vid_skapande_och_andring(anvandare, regnr):
    kropp = {"vehicle_reg": regnr, "started_at": f"{DAG}10:00:00+02:00", "ended_at": f"{DAG}11:00:00+02:00"}
    r = anvandare.post("/trips", json=kropp)
    assert r.status_code == 200, r.text
    assert utc(r.json()["started_at"]) == datetime(2025, 3, 1, 8, 0)
    assert utc(resor(anvandare, regnr)[0]["started_at"]) == datetime(2025, 3, 1, 8, 0)

    kropp |= {"started_at": f"{DAG}13:00:00+02:00", "ended_at": f"{DAG}14:00:00+02:00"}
    r = anvandare.put(f"/trips/{r.json()['id']}", json=kropp)

    assert r.status_code == 200, r.text
    [sparad] = resor(anvandare, regnr)
    assert utc(sparad["started_at"]) == datetime(2025, 3, 1, 11, 0)
    assert utc(sparad["ended_at"]) == datetime(2025, 3, 1, 12, 0)


def test_tid_med_tidszon_sparas_som_utc_vid_start_och_avslut(anvandare, regnr):
    r = anvandare.post("/trips/start", json={"vehicle_reg": regnr, "started_at": f"{DAG}10:00:00+02:00"})
    assert r.status_code == 200, r.text

    r = anvandare.post("/trips/finish", json={"trip_id": r.json()["id"], "ended_at": f"{DAG}11:00:00+02:00"})

    assert r.status_code == 200, r.text
    [sparad] = resor(anvandare, regnr)
    assert utc(sparad["started_at"]) == datetime(2025, 3, 1, 8, 0)
    assert utc(sparad["ended_at"]) == datetime(2025, 3, 1, 9, 0)


@pytest.mark.parametrize("start_zon,slut_zon", [("", "Z"), ("Z", "")], ids=["naiv-start", "naiv-slut"])
@pytest.mark.parametrize("vag", VAGAR)
def test_blandad_tid_med_och_utan_tidszon_sparas_som_utc(anvandare, regnr, vag, start_zon, slut_zon):
    kropp = {"vehicle_reg": regnr, "started_at": f"{DAG}08:00:00{start_zon}", "ended_at": f"{DAG}09:00:00{slut_zon}"}
    if vag == "create":
        r = anvandare.post("/trips", json=kropp)
    elif vag == "update":
        trip = skapa(anvandare, regnr)
        r = anvandare.put(f"/trips/{trip['id']}", json=kropp)
    else:
        r = anvandare.post("/trips/start", json={"vehicle_reg": regnr, "started_at": kropp["started_at"]})
        assert r.status_code == 200, r.text
        r = anvandare.post("/trips/finish", json={"trip_id": r.json()["id"], "ended_at": kropp["ended_at"]})

    assert r.status_code == 200, f"{r.status_code} {r.text}"
    [sparad] = resor(anvandare, regnr)
    assert utc(sparad["started_at"]) == datetime(2025, 3, 1, 8, 0)
    assert utc(sparad["ended_at"]) == datetime(2025, 3, 1, 9, 0)


# ----- Orimliga indata (issue #20): 422 som pekar ut fältet, och inget sparas -----

GILTIG_MAX_KM = 10_000_000
# Vägen och fältet: varje ställe där ett km-värde skickas in.
MATARFALT = [(vag, falt) for vag in ("create", "update") for falt in ("start_odometer_km", "end_odometer_km")] + [
    ("start", "start_odometer_km"), ("finish", "end_odometer_km"), ("mall", "default_distance_km"),
    ("mallandring", "default_distance_km"),
]
STRACKFALT = [(vag, "distance_km") for vag in ("create", "update", "finish")]
# Rå JSON: httpx kan inte skicka alla av dem via json=.
INTE_ANDLIGA = ["NaN", "Infinity", "-Infinity", '"nan"', '"inf"', "1e309"]


def skicka(klient, metod, vag, kropp, ra=None):
    """Skickar kroppen som rå JSON. `ra` byter värdet "@" mot JSON-text ordagrant."""
    data = json.dumps(kropp)
    if ra is not None:
        data = data.replace('"@"', ra)
    return klient.request(metod, vag, content=data.encode("ascii"), headers={"Content-Type": "application/json"})


def mallar(klient):
    r = klient.get("/templates")
    assert r.status_code == 200, r.text
    return r.json()


def forbered(klient, vag):
    """Lägger upp det som anropet behöver. Ger (metod, sökväg, giltig kropp)."""
    reg = f"T{uuid.uuid4().hex[:8].upper()}"
    if vag == "create":
        return "POST", "/trips", resa(reg, "10:00", "11:00")
    if vag == "update":
        trip = skapa(klient, reg, "10:00", "11:00", start_odometer_km=1000, end_odometer_km=1012)
        return "PUT", f"/trips/{trip['id']}", resa(reg, "10:00", "11:00")
    if vag == "start":
        # En tidigare resa utan slut: ett avvisat anrop får inte fylla i den.
        skapa(klient, reg, "06:00", "07:00", start_odometer_km=0)
        return "POST", "/trips/start", {"vehicle_reg": reg, "started_at": f"{DAG}10:00:00"}
    if vag == "finish":
        trip = starta(klient, reg)
        return "POST", "/trips/finish", {"trip_id": trip["id"], "ended_at": f"{DAG}11:00:00"}
    if vag == "mall":
        return "POST", "/templates", {"name": f"m-{reg}"}
    r = klient.post("/templates", json={"name": f"m-{reg}"})
    assert r.status_code == 200, r.text
    return "PUT", f"/templates/{r.json()['id']}", {"name": f"m-{reg}"}


def fel_i_svaret(r, falt, skickat):
    """None om svaret är ett säkert 422 som pekar ut fältet, annars vad som är fel."""
    vad = f"{falt}={skickat!s:.40}"
    if r.status_code != 422:
        return f"{vad}: {r.status_code} {r.text[:120]}"
    detalj = r.json()["detail"]
    if not all(set(d) == {"type", "loc", "msg"} for d in detalj):
        return f"{vad}: fel form {r.text[:200]}"
    if not any(falt in d["loc"] for d in detalj):
        return f"{vad}: loc pekar inte ut fältet {r.text[:200]}"
    return None


def kravs_avvisade(klient, vag, falt, varden=(), raa=()):
    """Varje värde (eller rå JSON) ska ge 422 och lämna resor och mallar orörda."""
    metod, sokvag, kropp = forbered(klient, vag)
    fore = klient.get("/trips").json(), mallar(klient)
    fel = []
    for varde, ra in [(v, None) for v in varden] + [("@", ra) for ra in raa]:
        skickat = ra or ascii(varde)
        fel.append(fel_i_svaret(skicka(klient, metod, sokvag, kropp | {falt: varde}, ra), falt, skickat))
        assert (klient.get("/trips").json(), mallar(klient)) == fore, f"{falt}={skickat:.40} sparade något"
    assert not any(fel), "\n".join(f for f in fel if f)


def kravs_godtaget(klient, vag, falt, varde):
    metod, sokvag, kropp = forbered(klient, vag)
    r = skicka(klient, metod, sokvag, kropp | {falt: varde})
    assert r.status_code == 200, f"{falt}={varde!r:.40}: {r.status_code} {r.text[:200]}"
    return r.json()


@pytest.mark.parametrize("vag,falt", MATARFALT + STRACKFALT)
def test_tal_som_inte_ar_andliga_avvisas(anvandare, vag, falt):
    kravs_avvisade(anvandare, vag, falt, raa=INTE_ANDLIGA)


@pytest.mark.parametrize("vag,falt", MATARFALT)
def test_matarstallning_utanfor_granserna_avvisas(anvandare, vag, falt):
    kravs_avvisade(anvandare, vag, falt, [-5, -0.1, 10_000_000.1, 1e308])


@pytest.mark.parametrize("vag,falt", STRACKFALT)
def test_for_lang_stracka_avvisas(anvandare, vag, falt):
    kravs_avvisade(anvandare, vag, falt, [10_000_000.1, 1e308])


@pytest.mark.parametrize("varde", [0, 123456.7, GILTIG_MAX_KM])
@pytest.mark.parametrize("vag,falt", MATARFALT + STRACKFALT)
def test_km_varden_inom_granserna_godtas(anvandare, vag, falt, varde):
    assert kravs_godtaget(anvandare, vag, falt, varde)[falt] == varde


def test_oandlig_skillnad_mellan_matarstallningar_avvisas(anvandare, regnr):
    kropp = resa(regnr, start_odometer_km=-1e308, end_odometer_km=1e308)

    r = skicka(anvandare, "POST", "/trips", kropp)

    assert r.status_code == 422, f"{r.status_code} {r.text}"
    assert resor(anvandare, regnr) == []


# ----- Tidpunkter -----

GAR_INTE_TILL_UTC = ["0001-01-01T00:00:00+02:00", "9999-12-31T23:00:00-02:00"]
TIDSFALT = [("create", "started_at"), ("create", "ended_at"), ("update", "started_at"), ("update", "ended_at"),
            ("start", "started_at"), ("finish", "ended_at")]


@pytest.mark.parametrize("vag,falt", TIDSFALT)
def test_tidpunkt_som_inte_gar_att_rakna_om_till_utc_avvisas(anvandare, vag, falt):
    kravs_avvisade(anvandare, vag, falt, GAR_INTE_TILL_UTC)


@pytest.mark.parametrize("tid,sparad", [
    ("0001-01-01T00:00:00", datetime(1, 1, 1)),
    ("0001-01-01T02:00:00+02:00", datetime(1, 1, 1)),
    ("9999-12-31T21:00:00-02:00", datetime(9999, 12, 31, 23)),
], ids=["ar-1-utan-zon", "ar-1-precis-i-utc", "ar-9999-precis-i-utc"])
def test_tidpunkter_i_kalenderns_andar_godtas(anvandare, regnr, tid, sparad):
    r = anvandare.post("/trips/start", json={"vehicle_reg": regnr, "started_at": tid})

    assert r.status_code == 200, f"{r.status_code} {r.text}"
    assert utc(resor(anvandare, regnr)[0]["started_at"]) == sparad


# ----- Texter -----

# Gränsen är kolumnens längd för fält med fast bredd, annars 10 000 tecken.
TEXTFALT = (
    [(vag, "vehicle_reg", 32) for vag in ("create", "update", "start")]
    + [(vag, "driver_name", 190) for vag in ("create", "update", "start", "finish")]
    + [(vag, falt, 10_000) for vag in ("create", "update", "start") for falt in ("purpose", "start_address", "end_address")]
    + [("finish", "purpose", 10_000), ("finish", "end_address", 10_000)]
    + [(vag, falt, langd) for vag in ("mall", "mallandring") for falt, langd in [
        ("name", 190), ("default_driver_name", 190), ("default_vehicle_reg", 64), ("default_purpose", 10_000),
        ("default_start_address", 10_000), ("default_end_address", 10_000),
    ]]
)
SURROGAT = ["\ud800", "Växjö \udfff"]


@pytest.mark.parametrize("vag,falt,langd", TEXTFALT)
def test_for_lang_text_avvisas_och_langsta_tillatna_godtas(anvandare, vag, falt, langd):
    kravs_avvisade(anvandare, vag, falt, ["å" * (langd + 1)])
    # Slumpad början: regnr och mallnamn är unika.
    langst = uuid.uuid4().hex[:8].upper().ljust(langd, "Å")

    svar = kravs_godtaget(anvandare, vag, falt, langst)

    assert svar[falt] == langst


def test_syfte_pa_10000_emoji_ryms(anvandare, regnr):
    """Flest byte per tecken: gränsen får inte släppa igenom mer än kolumnen rymmer."""
    syfte = "\U0001F697" * 10_000

    skapa(anvandare, regnr, purpose=syfte)

    assert resor(anvandare, regnr)[0]["purpose"] == syfte


@pytest.mark.parametrize("vag,falt", [(vag, falt) for vag, falt, _ in TEXTFALT])
def test_ensamt_surrogat_och_nan_i_textfalt_avvisas(anvandare, vag, falt):
    kravs_avvisade(anvandare, vag, falt, SURROGAT, raa=["NaN"])


def test_nan_i_falt_av_annan_typ_avvisas(anvandare):
    kravs_avvisade(anvandare, "create", "business", raa=["NaN"])
    kravs_avvisade(anvandare, "finish", "trip_id", raa=["NaN", "Infinity"])


# Övriga indatamodeller: ingen strängtyp får släppa igenom ett ensamt surrogat.
OVRIGA_STRANGFALT = [
    ("POST", "/trips/finish", "vehicle_reg", {}),
    ("POST", "/auth/change-password", "current_password", {"new_password": "Nytt-losen-1"}),
    ("POST", "/auth/change-password", "new_password", {"current_password": "Test-losen-1"}),
    ("POST", "/auth/tokens", "name", {}),
    ("POST", "/auth/tokens", "scope", {"name": "t"}),
    ("POST", "/admin/users", "username", {"password": "Test-losen-1"}),
    ("POST", "/admin/users", "password", {"username": "surrogat"}),
    ("POST", "/integrations/home-assistant/poll", "vehicle_reg", {}),
    ("POST", "/integrations/home-assistant/poll", "entity_id", {}),
] + [("PUT", "/settings", falt, {}) for falt in (
    "ha_base_url", "ha_odometer_entity", "ha_vehicle_reg", "ha_token", "force_domain", "force_service",
)]


@pytest.mark.parametrize("metod,sokvag,falt,ovrigt", OVRIGA_STRANGFALT,
                         ids=[f"{s}-{f}" for _, s, f, _ in OVRIGA_STRANGFALT])
def test_ensamt_surrogat_avvisas_i_alla_indatamodeller(admin, anvandare, metod, sokvag, falt, ovrigt):
    klient = admin if sokvag.startswith("/admin") else anvandare
    fore = klient.get("/settings").json(), klient.get("/auth/tokens").json(), admin.get("/admin/users").json()

    r = skicka(klient, metod, sokvag, ovrigt | {falt: "Ab-12345\ud800"})

    assert fel_i_svaret(r, falt, "surrogat") is None, fel_i_svaret(r, falt, "surrogat")
    assert (klient.get("/settings").json(), klient.get("/auth/tokens").json(), admin.get("/admin/users").json()) == fore


@pytest.mark.parametrize("sokvag", ["/auth/login", "/auth/token"])
@pytest.mark.parametrize("falt", ["username", "password"])
@pytest.mark.parametrize("ra", ["NaN", '"\\ud800"'], ids=["nan", "surrogat"])
def test_oinloggad_far_422_utan_eko(ny_klient, sokvag, falt, ra):
    kropp = {"username": "admin", "password": "Hemligt-losen-9"} | {falt: "@"}

    r = skicka(ny_klient(), "POST", sokvag, kropp, ra)

    assert fel_i_svaret(r, falt, ra) is None, fel_i_svaret(r, falt, ra)
    assert "Hemligt-losen-9" not in r.text


def test_valideringsfelet_ekar_inte_det_avvisade_vardet(anvandare, regnr):
    r = anvandare.post("/trips", json=resa(regnr, driver_name="hemlighet-" * 20))

    assert r.status_code == 422, f"{r.status_code} {r.text}"
    assert "hemlighet" not in r.text


def test_saknat_falt_ger_type_loc_och_msg(anvandare):
    r = anvandare.post("/trips", json={"started_at": f"{DAG}08:00:00"})

    assert r.status_code == 422, r.text
    [fel] = r.json()["detail"]
    assert set(fel) == {"type", "loc", "msg"}, fel
    assert (fel["type"], fel["loc"]) == ("missing", ["body", "vehicle_reg"])


@pytest.mark.parametrize("ra", ["NaN", "[NaN]", '"\\ud800"'])
def test_kropp_som_inte_ar_ett_objekt_avvisas(anvandare, ra):
    r = skicka(anvandare, "POST", "/trips", "@", ra)

    assert r.status_code == 422, f"{r.status_code} {r.text}"


# ----- Redan sparade udda värden -----

def i_databasen(api, sql, **varden):
    """Lägger in det som API:t inte längre tar emot."""
    motor = create_engine(api.databas_url)
    with motor.begin() as c:
        assert c.execute(text(sql), varden).rowcount == 1
    motor.dispose()


def test_resa_med_sparad_negativ_start_kan_avslutas_visas_exporteras_och_rattas(api, anvandare, regnr):
    trip = starta(anvandare, regnr)
    i_databasen(api, "UPDATE trips SET start_odometer_km = -5 WHERE id = :id", id=trip["id"])

    r = avsluta(anvandare, trip, end_odometer_km=100)

    assert r.status_code == 200, r.text
    assert resor(anvandare, regnr)[0]["start_odometer_km"] == -5
    for format in ("csv", "pdf"):
        export = anvandare.get(f"/exports/journal.{format}", params={"year": 2025})
        assert export.status_code == 200, f"{format}: {export.status_code} {export.text}"
        innehall = utan_blanksteg(pdf_text(export.content)) if format == "pdf" else export.content.decode("utf-8-sig")
        assert regnr in innehall

    fore = resor(anvandare, regnr)
    tillbaka = resa(regnr, "10:00", "11:00", start_odometer_km=-5, end_odometer_km=100)
    r = anvandare.put(f"/trips/{trip['id']}", json=tillbaka)
    assert fel_i_svaret(r, "start_odometer_km", -5) is None, f"{r.status_code} {r.text}"
    assert resor(anvandare, regnr) == fore

    r = anvandare.put(f"/trips/{trip['id']}", json=tillbaka | {"start_odometer_km": 5})
    assert r.status_code == 200, r.text
    assert resor(anvandare, regnr)[0]["distance_km"] == 95


def test_sparade_varden_over_granserna_visas_och_kan_rattas(api, anvandare, regnr):
    trip = skapa(anvandare, regnr)
    i_databasen(
        api,
        "UPDATE trips SET start_odometer_km = 2e7, end_odometer_km = 1e308, distance_km = 1e308, "
        "purpose = REPEAT('x', 12000) WHERE id = :id",
        id=trip["id"],
    )

    [sparad] = resor(anvandare, regnr)

    assert (sparad["end_odometer_km"], len(sparad["purpose"])) == (1e308, 12000)
    export = anvandare.get("/exports/journal.csv", params={"year": 2025})
    assert export.status_code == 200, export.text
    r = anvandare.put(f"/trips/{trip['id']}", json=resa(regnr, start_odometer_km=1000, end_odometer_km=1012))
    assert r.status_code == 200, r.text


def test_mall_med_sparad_negativ_stracka_listas_och_kan_rattas(api, anvandare, regnr):
    r = anvandare.post("/templates", json={"name": regnr, "default_distance_km": 5})
    assert r.status_code == 200, r.text
    mall = r.json()
    i_databasen(api, "UPDATE trip_templates SET default_distance_km = -5 WHERE id = :id", id=mall["id"])

    assert [m["default_distance_km"] for m in mallar(anvandare)] == [-5]

    r = anvandare.put(f"/templates/{mall['id']}", json={"name": regnr, "default_distance_km": -5})
    assert fel_i_svaret(r, "default_distance_km", -5) is None, f"{r.status_code} {r.text}"
    r = anvandare.put(f"/templates/{mall['id']}", json={"name": regnr, "default_distance_km": 5})
    assert r.status_code == 200, r.text


# ----- NUL-tecken och tomt mallnamn (issue #20) -----

NUL = "a\u0000b"


@pytest.mark.parametrize("vag,falt", [(vag, falt) for vag, falt, _ in TEXTFALT])
def test_nul_tecken_i_textfalt_avvisas(anvandare, vag, falt):
    kravs_avvisade(anvandare, vag, falt, [NUL])


@pytest.mark.parametrize("metod,sokvag,falt,ovrigt", OVRIGA_STRANGFALT,
                         ids=[f"{s}-{f}" for _, s, f, _ in OVRIGA_STRANGFALT])
def test_nul_tecken_avvisas_i_alla_indatamodeller(admin, anvandare, metod, sokvag, falt, ovrigt):
    klient = admin if sokvag.startswith("/admin") else anvandare
    if "username" in ovrigt:
        ovrigt = ovrigt | {"username": f"nul-{uuid.uuid4().hex[:12]}"}

    def laget():
        return klient.get("/settings").json(), klient.get("/auth/tokens").json(), admin.get("/admin/users").json()

    fore = laget()

    r = skicka(klient, metod, sokvag, ovrigt | {falt: f"{uuid.uuid4().hex[:8]}\u0000b"})

    assert fel_i_svaret(r, falt, "nul") is None, fel_i_svaret(r, falt, "nul")
    assert laget() == fore


@pytest.mark.parametrize("sokvag", ["/auth/login", "/auth/token"])
@pytest.mark.parametrize("falt", ["username", "password"])
def test_nul_tecken_i_inloggningen_ger_422(ny_klient, sokvag, falt):
    kropp = {"username": "admin", "password": "Hemligt-losen-9"} | {falt: NUL}

    r = skicka(ny_klient(), "POST", sokvag, kropp)

    assert fel_i_svaret(r, falt, "nul") is None, fel_i_svaret(r, falt, "nul")


def test_radbrytning_tabb_och_utskrivet_u0000_godtas(anvandare, regnr):
    """Bara NUL nekas, inte andra styrtecken eller texten som beskriver det."""
    syfte = "rad 1\r\nrad 2\tslut \\u0000"

    skapa(anvandare, regnr, purpose=syfte)

    assert resor(anvandare, regnr)[0]["purpose"] == syfte


def ny_mall(klient, namn):
    r = klient.post("/templates", json={"name": namn})
    assert r.status_code == 200, r.text
    return r.json()


def test_mall_kan_inte_fa_tomt_namn_nar_en_annan_redan_har_det(anvandare):
    ny_mall(anvandare, "")
    mall = ny_mall(anvandare, "Kundbesök")
    fore = mallar(anvandare)

    r = anvandare.put(f"/templates/{mall['id']}", json={"name": "", "default_purpose": "Nytt"})

    assert r.status_code == 400, f"{r.status_code} {r.text}"
    assert r.json()["detail"] == "En mall med detta namn finns redan"
    assert mallar(anvandare) == fore


def test_mall_med_tomt_namn_kan_sparas_om(anvandare):
    mall = ny_mall(anvandare, "")

    r = anvandare.put(f"/templates/{mall['id']}", json={"name": "", "default_purpose": "Nytt"})

    assert r.status_code == 200, f"{r.status_code} {r.text}"
    assert r.json()["default_purpose"] == "Nytt"


def test_mall_far_tomt_namn_nar_ingen_annan_har_det(anvandare, ny_anvandare):
    ny_mall(ny_anvandare(), "")  # en annans mall räknas inte
    mall = ny_mall(anvandare, "Kundbesök")

    r = anvandare.put(f"/templates/{mall['id']}", json={"name": ""})

    assert r.status_code == 200, f"{r.status_code} {r.text}"


@pytest.mark.parametrize("sokvag", ["/trips", "/exports/journal.csv", "/exports/journal.pdf"])
def test_vehicle_med_nul_tecken_ger_422(anvandare, sokvag):
    r = anvandare.get(sokvag, params={"vehicle": NUL})

    assert fel_i_svaret(r, "vehicle", "nul") is None, fel_i_svaret(r, "vehicle", "nul")


@pytest.mark.parametrize("fran,till", [("Kund", "kund"), (" ", "")], ids=["skiftlage", "blanksteg-till-tomt"])
def test_mall_raknas_inte_som_sin_egen_dubblett(anvandare, fran, till):
    mall = ny_mall(anvandare, fran)

    r = anvandare.put(f"/templates/{mall['id']}", json={"name": till})

    assert r.status_code == 200, f"{r.status_code} {r.text}"
    assert [m["name"] for m in mallar(anvandare)] == [till]
