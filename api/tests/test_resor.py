"""Resor: starta, avsluta, skapa i efterhand, ändra, ta bort. Mätarställning, sträcka och tid."""
from datetime import datetime, timezone

import pytest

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

def test_start_och_avslut_over_100000_lases_tillbaka_ofortandrade(anvandare, regnr):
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
