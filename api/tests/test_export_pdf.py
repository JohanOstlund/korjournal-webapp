"""PDF-exporten med lång text: allt finns med, och bara en rad som inte ryms på en sida delas."""
import io
import time
from datetime import datetime, timedelta

import pytest
from pypdf import PdfReader

from pdftext import utan_blanksteg

REGNR = "ABC123"  # kort, så att regnr-cellen aldrig bryts och radhöjden blir densamma varje körning
RUBRIK = "DatumRegnrFörareMätarställningstartMätarställningslutAntalkmSyfte"


def skapa(klient, nr, manad=1, regnr=REGNR, **falt):
    """Resa nummer nr i månaden: en timme per nummer, så att inga resor överlappar."""
    start = datetime(2025, manad, 1) + timedelta(hours=nr, minutes=60 * 12)
    kropp = {"vehicle_reg": regnr, "started_at": start.isoformat(),
             "ended_at": (start + timedelta(minutes=30)).isoformat(), "distance_km": 1}
    r = klient.post("/trips", json=kropp | falt)
    assert r.status_code == 200, r.text


def sidor(klient, **params):
    """Texten sida för sida, utan blanksteg, sidnummer och (upprepad) tabellrubrik."""
    r = klient.get("/exports/journal.pdf", params={"year": 2025} | params, timeout=60)
    assert r.status_code == 200, f"{r.status_code} {r.text[:200]}"
    return [
        utan_blanksteg(sida.extract_text()).replace(f"Sida{nr}", "", 1).replace(RUBRIK, "")
        for nr, sida in enumerate(PdfReader(io.BytesIO(r.content)).pages, start=1)
    ]


def numrerade(prefix, tecken):
    """Unika ord, sammanlagt högst så många tecken. Börjar, fortsätter och slutar i tur och ordning."""
    return [f"{prefix}{i:04d}q" for i in range((tecken + 1) // (len(prefix) + 6))]


def fel_antal(text, ord_):
    """Orden som saknas eller förekommer mer än en gång."""
    return {o: text.count(o) for o in ord_ if text.count(o) != 1}


def ingen_text_fel(text, ord_):
    fel = fel_antal(text, ord_)
    assert not fel, f"{len(fel)} av {len(ord_)} ord saknas eller är dubbla: {list(fel.items())[:5]}"


def test_tiotusen_tecken_i_tre_falt_finns_med_inom_30_sekunder(anvandare):
    syfte, start, slut = numrerade("s", 10_000), numrerade("a", 10_000), numrerade("b", 10_000)
    skapa(anvandare, 0, purpose=" ".join(syfte), start_address=" ".join(start), end_address=" ".join(slut))

    borjan = time.monotonic()
    text = "".join(sidor(anvandare))

    assert time.monotonic() - borjan < 30
    ingen_text_fel(text, syfte + start + slut)


def test_syfte_pa_6000_tecken(anvandare):
    syfte = numrerade("s", 6000)
    skapa(anvandare, 0, purpose=" ".join(syfte))

    ingen_text_fel("".join(sidor(anvandare)), syfte)


@pytest.mark.parametrize("falt, langder", [
    ("purpose", range(1150, 1351, 10)),
    ("start_address", range(1120, 1321, 10)),
])
def test_rad_omkring_en_sidas_hojd(anvandare, falt, langder):
    # Gränsen mellan "ryms på en sida" och "måste delas": ingen längd får falla mellan stolarna.
    for nr, langd in enumerate(langder):
        ord_ = numrerade("s", langd)
        skapa(anvandare, nr, regnr=f"L{langd}", **{falt: " ".join(ord_)})

        ingen_text_fel("".join(sidor(anvandare, vehicle=f"L{langd}")), ord_)


def test_lang_resa_mellan_tva_korta_raknas_en_gang(anvandare):
    lang = numrerade("s", 6000)
    skapa(anvandare, 0, manad=3, purpose="ForeResan", distance_km=1)
    skapa(anvandare, 1, manad=3, purpose=" ".join(lang), distance_km=10)
    skapa(anvandare, 2, manad=3, purpose="EfterResan", distance_km=25)

    text = "".join(sidor(anvandare))

    ingen_text_fel(text, ["ForeResan", *lang, "EfterResan"])
    assert text.count(REGNR) == 3
    assert "Månadssumma2025-0336.0km" in text
    assert "Totalt36.0km" in text


# 0: först i hela journalen. 29-37: februari börjar längst ned på första sidan eller strax efter.
@pytest.mark.parametrize("fore", [0, 29, 33, 35, 37])
def test_lang_resa_forst_i_sin_manad(anvandare, fore):
    lang = numrerade("s", 6000)
    for nr in range(fore):
        skapa(anvandare, nr, purpose="kort")
    skapa(anvandare, 0, manad=2, purpose=" ".join(lang))

    ingen_text_fel("".join(sidor(anvandare)), lang)


def odelade(sidtexter, resor):
    """Varje resas alla ord ska stå på en och samma sida."""
    for ord_ in resor:
        pa = [sum(o in sida for o in ord_) for sida in sidtexter]
        assert len(ord_) in pa, f"resan {ord_[0]} är delad eller ofullständig, ord per sida: {[n for n in pa if n]}"


def test_resor_som_ryms_pa_en_sida_delas_inte(anvandare):
    # Många sidbrytningar, med rader på 5 och drygt 20 textrader: någon brytning hamnar mitt i en rad.
    resor = []
    for nr in range(70):
        ord_ = numrerade(f"r{nr:02d}w", 480 if nr % 10 == 5 else 118)
        resor.append(ord_)
        skapa(anvandare, nr, manad=1 + nr // 25, purpose=" ".join(ord_))

    odelade(sidor(anvandare), resor)


@pytest.mark.parametrize("fore", [28, 29, 30])
def test_vanlig_resa_forst_i_sin_manad_langst_ned_delas_inte(anvandare, fore):
    ord_ = numrerade("w", 120)
    for nr in range(fore):
        skapa(anvandare, nr, purpose="kort")
    skapa(anvandare, 0, manad=2, purpose=" ".join(ord_))

    odelade(sidor(anvandare), [ord_])


def test_vanliga_resor_efter_en_lang_resa_delas_inte(anvandare):
    # Tabellen som delats inne i den långa raden får inte fortsätta dela raderna efter den.
    lang = numrerade("s", 2100)
    skapa(anvandare, 0, purpose=" ".join(lang))
    resor = []
    for nr in range(1, 41):
        ord_ = numrerade(f"r{nr:02d}w", 200)
        resor.append(ord_)
        skapa(anvandare, nr, purpose=" ".join(ord_))

    texter = sidor(anvandare)

    ingen_text_fel("".join(texter), lang)
    odelade(texter, resor)
