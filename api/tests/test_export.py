"""Export av ett år i CSV och PDF: rätt resor, rätt summor, å ä ö."""
import csv
import io
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from pdftext import pdf_text, utan_blanksteg

SYFTE = "Överlämning i Växjö"


def skapa(klient, regnr, dag, tid="08:00", **falt):
    start = f"{dag}T{tid}:00"
    kropp = {"vehicle_reg": regnr, "started_at": start, "ended_at": start[:11] + f"{int(tid[:2]) + 1:02d}{tid[2:]}:00"}
    klient.post("/trips", json=kropp | falt).raise_for_status()


def hamta(klient, format, **params):
    r = klient.get(f"/exports/journal.{format}", params={"year": 2025} | params)
    assert r.status_code == 200, f"{r.status_code} {r.text}"
    return r.content


def csv_rader(klient, **params):
    text = hamta(klient, "csv", **params).decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text), delimiter=";"))


def pdf(klient, **params):
    return utan_blanksteg(pdf_text(hamta(klient, "pdf", **params)))


@pytest.fixture
def arets_resor(anvandare, regnr):
    """2025: 10 km i januari, 12,5 och 0 km i mars. Plus en resa sista dagen 2024."""
    for dag, start, slut, syfte in [
        ("2024-12-31", 993, 1000, "Fjolårets resa"),
        ("2025-01-15", 1000, 1010, SYFTE),
        ("2025-03-10", 1010, 1022.5, SYFTE),
        ("2025-03-20", 1022.5, 1022.5, SYFTE),
    ]:
        skapa(
            anvandare, regnr, dag, tid="12:00", start_odometer_km=start, end_odometer_km=slut, purpose=syfte,
            driver_name="Åsa Öberg", start_address="Ängsgatan 1", end_address="Örnvägen 2",
        )
    return anvandare


# ----- Rätt resor och summor -----

def test_csv_for_aret_har_ratt_resor_och_summa(arets_resor, regnr):
    rader = csv_rader(arets_resor)

    assert [r["Datum"] for r in rader] == ["2025-01-15", "2025-03-10", "2025-03-20"]
    assert sum(float(r["Antal km"]) for r in rader) == 22.5
    assert [r["År"] for r in rader] == ["2025"] * 3
    andra = rader[1]
    assert (andra["Regnr"], andra["Ärende/Syfte"], andra["Förare"]) == (regnr, SYFTE, "Åsa Öberg")
    assert (andra["Startadress"], andra["Slutadress"]) == ("Ängsgatan 1", "Örnvägen 2")
    assert (andra["Start mätarställning"], andra["Slut mätarställning"], andra["Antal km"]) == ("1010.0", "1022.5", "12.5")
    assert andra["Tjänst/Privat"] == "Tjänst"


def test_csv_borjar_med_bom_sa_att_excel_laser_a_a_o(arets_resor):
    assert hamta(arets_resor, "csv").startswith(b"\xef\xbb\xbf")


def test_pdf_for_aret_har_ratt_resor_manadssummor_och_total(arets_resor, regnr):
    text = pdf(arets_resor)

    assert text.count(regnr) == 3
    for datum in ("2025-01-15", "2025-03-10", "2025-03-20"):
        assert datum in text
    assert "2024-12-31" not in text
    assert "Månadssumma2025-0110.0km" in text
    assert "Månadssumma2025-0312.5km" in text
    assert "Totalt22.5km" in text
    for ord_ in (SYFTE, "Åsa Öberg", "Ängsgatan 1", "Örnvägen 2"):
        assert utan_blanksteg(ord_) in text


@pytest.mark.parametrize("format", ["csv", "pdf"])
def test_arets_forsta_och_sista_dag_hor_till_aret(anvandare, regnr, format):
    # Mitt på dagen, så att datumet är detsamma i UTC och svensk tid.
    for dag in ("2024-12-31", "2025-01-01", "2025-12-31", "2026-01-01"):
        skapa(anvandare, regnr, dag, tid="12:00", distance_km=1)

    text = hamta(anvandare, format)
    text = text.decode("utf-8-sig") if format == "csv" else utan_blanksteg(pdf_text(text))

    assert "2025-01-01" in text and "2025-12-31" in text
    assert "2024-12-31" not in text and "2026-01-01" not in text


# ----- Vad som inte är med -----

@pytest.mark.parametrize("format", ["csv", "pdf"])
def test_pagaende_resa_och_andras_resor_ar_inte_med(anvandare, ny_anvandare, regnr, format):
    skapa(anvandare, regnr, "2025-02-01", purpose="Egen")
    anvandare.post(
        "/trips/start", json={"vehicle_reg": f"{regnr}P", "started_at": "2025-02-02T08:00:00", "purpose": "Pagaende"}
    ).raise_for_status()
    skapa(ny_anvandare(), f"{regnr}X", "2025-02-03", purpose="Annans")

    text = hamta(anvandare, format)
    text = text.decode("utf-8-sig") if format == "csv" else utan_blanksteg(pdf_text(text))

    assert "Egen" in text
    assert "Pagaende" not in text and "Annans" not in text


@pytest.mark.parametrize("format", ["csv", "pdf"])
def test_filter_pa_regnr_ger_bara_det_fordonet(anvandare, regnr, format):
    skapa(anvandare, f"{regnr}A", "2025-02-01", purpose="ForstaBilen", distance_km=3)
    skapa(anvandare, f"{regnr}B", "2025-02-02", purpose="AndraBilen", distance_km=4)

    text = hamta(anvandare, format, vehicle=f"{regnr}B")
    text = text.decode("utf-8-sig") if format == "csv" else utan_blanksteg(pdf_text(text))

    assert "AndraBilen" in text
    assert "ForstaBilen" not in text


# ----- Noll och tomt -----

def test_noll_skrivs_som_noll_i_csv(anvandare, regnr):
    skapa(anvandare, regnr, "2025-02-01", start_odometer_km=0, end_odometer_km=0)

    [rad] = csv_rader(anvandare)

    for kolumn in ("Start mätarställning", "Slut mätarställning", "Antal km"):
        assert rad[kolumn] != "" and float(rad[kolumn]) == 0, f"{kolumn}: {rad[kolumn]!r}"


def test_noll_skrivs_ut_i_pdf(anvandare, regnr):
    skapa(anvandare, regnr, "2025-02-01", start_odometer_km=0, end_odometer_km=0)

    # Raden: datum, regnr, (ingen förare), start, slut, antal km.
    assert f"2025-02-01{regnr}0.00.00.0" in pdf(anvandare)


def test_saknade_varden_ar_tomma_falt_i_csv(anvandare, regnr):
    skapa(anvandare, regnr, "2025-02-01")

    [rad] = csv_rader(anvandare)

    for kolumn in ("Start mätarställning", "Slut mätarställning", "Antal km", "Ärende/Syfte", "Förare"):
        assert rad[kolumn] == "", f"{kolumn}: {rad[kolumn]!r}"


# ----- Svensk tid -----

def resa_vid(klient, regnr, start, syfte, **falt):
    """start har svensk förskjutning. Resan är tio minuter lång."""
    slut = datetime.fromisoformat(start) + timedelta(minutes=10)
    kropp = {"vehicle_reg": regnr, "started_at": start, "ended_at": slut.isoformat(), "purpose": syfte}
    klient.post("/trips", json=kropp | falt).raise_for_status()


@pytest.mark.parametrize("format", ["csv", "pdf"])
@pytest.mark.parametrize("start, ar, annat_ar", [
    ("2025-01-01T00:30:00+01:00", 2025, 2024),
    ("2025-01-01T00:00:00+01:00", 2025, 2024),
    ("2024-12-31T23:30:00+01:00", 2024, 2025),
])
def test_resa_strax_efter_nyar_svensk_tid_hor_till_det_nya_aret(anvandare, regnr, format, start, ar, annat_ar):
    resa_vid(anvandare, regnr, start, "Grans")
    for a in (2024, 2025):
        resa_vid(anvandare, regnr, f"{a}-06-01T12:00:00+02:00", "Mitt")  # så att PDF:en inte blir 404
    datum = start[:10]

    if format == "csv":
        rader = {r["Ärende/Syfte"]: (r["År"], r["Datum"]) for r in csv_rader(anvandare, year=ar)}
        assert rader.get("Grans") == (str(ar), datum)
        assert "Grans" not in [r["Ärende/Syfte"] for r in csv_rader(anvandare, year=annat_ar)]
    else:
        text = pdf(anvandare, year=ar)
        assert "Grans" in text and datum in text
        assert "Grans" not in pdf(anvandare, year=annat_ar)


@pytest.mark.parametrize("format", ["csv", "pdf"])
@pytest.mark.parametrize("start", ["2025-07-01T00:30:00+02:00", "2025-06-30T23:30:00+02:00"])
def test_sommartid_ger_svenskt_datum(anvandare, regnr, format, start):
    resa_vid(anvandare, regnr, start, "Sommar")

    if format == "csv":
        [rad] = csv_rader(anvandare)
        assert rad["Datum"] == start[:10]
    else:
        assert f"{start[:10]}{regnr}" in pdf(anvandare)


def test_manadssumman_i_pdf_foljer_svenskt_datum(anvandare, regnr):
    resa_vid(anvandare, regnr, "2025-07-01T00:30:00+02:00", "Natt", distance_km=7)
    resa_vid(anvandare, regnr, "2025-03-10T12:00:00+01:00", "Dag", distance_km=3)

    text = pdf(anvandare)

    assert "Månadssumma2025-077.0km" in text
    assert "Månadssumma2025-06" not in text
    assert "Totalt10.0km" in text


def test_csv_utan_ar_ger_alla_ar_med_svenska_datum(anvandare, regnr):
    resa_vid(anvandare, regnr, "2024-12-31T23:30:00+01:00", "Gammalt")
    resa_vid(anvandare, regnr, "2025-01-01T00:30:00+01:00", "Nytt")

    text = anvandare.get("/exports/journal.csv").raise_for_status().content.decode("utf-8-sig")
    rader = csv.DictReader(io.StringIO(text), delimiter=";")

    assert [(r["Ärende/Syfte"], r["År"], r["Datum"]) for r in rader] == [
        ("Gammalt", "2024", "2024-12-31"),
        ("Nytt", "2025", "2025-01-01"),
    ]


def test_pdf_utan_ar_ger_svenskt_ar_vid_varje_anrop(starta_api, ny_anvandare, regnr, tmp_path):
    """Klockan går över svenskt nyår medan API:t kör. Framtida år, så att inloggningen inte går ut."""
    klocka = tmp_path / "nu"
    klocka.write_text("2030-06-15T12:00:00")
    api = starta_api({"PYTHONPATH": str(Path(__file__).parent / "klocka"), "TEST_NU_FIL": str(klocka)})
    klient = ny_anvandare(mot=api)
    resa_vid(klient, regnr, "2030-06-01T12:00:00+02:00", "Gammalt")
    resa_vid(klient, regnr, "2031-01-01T00:10:00+01:00", "Nytt")

    def utan_ar():
        r = klient.get("/exports/journal.pdf")
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        return r.headers["content-disposition"], utan_blanksteg(pdf_text(r.content))

    assert "korjournal_2030.pdf" in utan_ar()[0]

    klocka.write_text("2030-12-31T23:30:00")  # 00:30 den 1 januari 2031 i Sverige
    filnamn, text = utan_ar()

    assert "korjournal_2031.pdf" in filnamn
    assert "Nytt" in text and "Gammalt" not in text


def test_ar_1_ger_tom_export(anvandare, regnr):
    resa_vid(anvandare, regnr, "2025-06-01T12:00:00+02:00", "Mitt")

    assert csv_rader(anvandare, year=1) == []
    assert hamta(anvandare, "csv", year=1).decode("utf-8-sig").startswith("År;Regnr;Datum;")
    r = anvandare.get("/exports/journal.pdf", params={"year": 1})
    assert r.status_code == 404, f"{r.status_code} {r.text}"


def test_resa_vid_kalenderns_slut_faller_inte_exporten(anvandare, regnr):
    resa_vid(anvandare, regnr, "9999-12-31T23:30:00+00:00", "Sist")

    text = anvandare.get("/exports/journal.csv").raise_for_status().content.decode("utf-8-sig")
    [rad] = csv.DictReader(io.StringIO(text), delimiter=";")

    assert (rad["År"], rad["Datum"]) == ("9999", "9999-12-31")


def test_fritext_syns_ordagrant_i_pdf(anvandare, regnr):
    falt = {
        "purpose": "Möte <b>x</b> & <AB> &amp; 3<4",
        "driver_name": "Bo <i> & co",
        "start_address": "A<B>& gatan",
        "end_address": "C > D <br/> E & F",
    }
    bil = f"{regnr}<&>"
    skapa(anvandare, bil, "2025-02-01", **falt)

    text = pdf(anvandare)

    for varde in [bil, *falt.values()]:
        assert utan_blanksteg(varde) in text, varde


def test_adress_i_fritext_hamtas_aldrig(anvandare, regnr, latsas_ha):
    server = latsas_ha()
    bild = f'<img src="{server.url}/b.png" width="5" height="5"/>'
    skapa(anvandare, regnr, "2025-02-01", purpose=bild)

    text = pdf(anvandare)

    assert utan_blanksteg(bild) in text
    assert server.anrop == []


# ----- Orimligt år (issue #20) -----

@pytest.mark.parametrize("format", ["csv", "pdf"])
@pytest.mark.parametrize("ar", ["-1", "0", "9999", "10000", "99999999999999999999"])
def test_ar_utanfor_1_till_9998_avvisas(anvandare, regnr, format, ar):
    skapa(anvandare, regnr, "2025-06-01")  # year=0 får inte ge alla år

    r = anvandare.get(f"/exports/journal.{format}", params={"year": ar})

    assert r.status_code == 422, f"{r.status_code} {r.text[:200]}"
    assert any("year" in fel["loc"] for fel in r.json()["detail"]), r.text


def test_ar_9998_ger_tom_export(anvandare, regnr):
    skapa(anvandare, regnr, "2025-06-01")

    assert csv_rader(anvandare, year=9998) == []
    r = anvandare.get("/exports/journal.pdf", params={"year": 9998})
    assert r.status_code == 404, f"{r.status_code} {r.text}"
