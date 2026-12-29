"""PDF-exporten: lång text finns med och bara en rad som inte ryms på en sida delas,
och latin, nutida grekiska och kyrilliska går att läsa."""
import io
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from pypdf import PdfReader
from pypdf.generic import ContentStream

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


def hamta(klient, **params):
    """Årets PDF, som en läsare."""
    r = klient.get("/exports/journal.pdf", params={"year": 2025} | params, timeout=60)
    assert r.status_code == 200, f"{r.status_code} {r.text[:200]}"
    return PdfReader(io.BytesIO(r.content))


def sidor(klient, **params):
    """Texten sida för sida, utan blanksteg, sidnummer och (upprepad) tabellrubrik."""
    return [
        utan_blanksteg(sida.extract_text()).replace(f"Sida{nr}", "", 1).replace(RUBRIK, "")
        for nr, sida in enumerate(hamta(klient, **params).pages, start=1)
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


# ----- Tecken -----

NAMN = "Łódź Źródlana Plzeň Šiauliai Rīga Θεσσαλονίκη Київ"
TEXTFALT = ["purpose", "driver_name", "start_address", "end_address"]


def radtext(klient):
    """All text som den går att kopiera, med blanksteg och radbrytningar kvar."""
    return "\n".join(sida.extract_text() for sida in hamta(klient).pages)


def saknas(text, ord_):
    """Orden som inte går att läsa. Jämförs sammansatta (NFC) och utan blanksteg."""
    return [o for o in ord_ if utan_blanksteg(unicodedata.normalize("NFC", o)) not in utan_blanksteg(text)]


@pytest.mark.parametrize("falt", TEXTFALT)
def test_europeiska_namn_gar_att_lasa(anvandare, falt):
    skapa(anvandare, 0, **{falt: NAMN})

    assert saknas(radtext(anvandare), NAMN.split()) == []


@pytest.mark.parametrize("regnr", ["Łódź-Źródlana-Plzeň", "Šiauliai-Rīga", "Θεσσαλονίκη-Київ"])
def test_europeiska_namn_i_regnr_gar_att_lasa(anvandare, regnr):
    skapa(anvandare, 0, regnr=regnr)

    assert saknas(radtext(anvandare), [regnr]) == []


def bokstaver(forsta, sista):
    return [chr(c) for c in range(forsta, sista + 1) if unicodedata.category(chr(c)).startswith("L")]


@pytest.mark.parametrize("tecken", [
    bokstaver(0x00C0, 0x017F),                      # svenska, polska, tjeckiska, baltiska m.fl.
    bokstaver(0x0388, 0x03CE),                      # nutida grekiska
    [chr(c) for c in range(0x0400, 0x0500)],        # kyrilliska, hela blocket
], ids=["latin", "grekiska", "kyrilliska"])
def test_hela_alfabetet_gar_att_lasa(anvandare, tecken):
    skapa(anvandare, 0, purpose=" ".join(tecken))

    fel = saknas(radtext(anvandare), tecken)

    assert not fel, f"{len(fel)} av {len(tecken)} går inte att läsa: {[f'U+{ord(t):04X}' for t in fel[:10]]}"


def test_kombinerande_accenter_lases_som_ett_tecken(anvandare):
    nfd = unicodedata.normalize("NFD", "Łódź")  # Ł, o, U+0301, d, z, U+0301
    skapa(anvandare, 0, regnr=f"R-{nfd}", **{falt: nfd for falt in TEXTFALT})

    assert utan_blanksteg(radtext(anvandare)).count("Łódź") == 5
    # Bara PDF:en sätts samman; det sparade är orört.
    assert nfd in anvandare.get("/exports/journal.csv").raise_for_status().content.decode("utf-8-sig")


@pytest.mark.parametrize("falt", TEXTFALT)
def test_tecken_som_typsnittet_saknar_blir_en_fylld_ruta(anvandare, falt):
    # En emoji, två kinesiska och fem arabiska tecken: inget av dem finns ens i reservtypsnitten.
    skapa(anvandare, 0, **{falt: "Åka \U0001F600 till 北京 och مرحبا & <hem>"})

    text = radtext(anvandare)

    assert "Åka■till■■och■■■■■&<hem>" in utan_blanksteg(text)
    assert "\x00" not in text


# Liberation saknar dem; de går att läsa i dag och ritas med reservtypsnitt. ❤️ har en variantväljare.
SYMBOLER = "✓ ✔ ★ ❤\uFE0F ☎ ✈ ① ⇒"


@pytest.mark.parametrize("falt", TEXTFALT)
def test_symboler_gar_att_lasa_bredvid_annan_text(anvandare, falt):
    skapa(anvandare, 0, **{falt: f"Łódź <{SYMBOLER}> & Київ"})

    text = radtext(anvandare)

    assert "Łódź<✓✔★❤☎✈①⇒>&Київ" in utan_blanksteg(text)
    assert "■" not in text and "\x00" not in text


@pytest.mark.parametrize("skrivet, last", [
    ("Anna\u2011Lena", "Anna-Lena"),          # hårt bindestreck
    ("Stor\uFEFFgatan", "Storgatan"),          # osynlig BOM, följer med inklistrad text
    ("Hjärta ❤\uFE0E slut", "Hjärta❤slut"),    # variantväljare för text
], ids=["U+2011", "U+FEFF", "U+FE0E"])
def test_osynliga_tecken_och_hart_bindestreck_ger_ingen_ruta(anvandare, skrivet, last):
    skapa(anvandare, 0, purpose=skrivet)

    text = radtext(anvandare)

    assert last in utan_blanksteg(text)
    assert "■" not in text and "\x00" not in text


def ritat_med(lasare):
    """(typsnitt, inbäddat) för varje typsnitt som det faktiskt ritas text med.

    Resurslistan duger inte: reportlab listar Helvetica även när ingen text ritas med det.
    """
    anvanda = set()
    for sida in lasare.pages:
        typsnitt = sida["/Resources"]["/Font"]
        aktuellt, sparade = None, []
        for argument, op in ContentStream(sida.get_contents(), lasare).operations:
            if op == b"q":
                sparade.append(aktuellt)
            elif op == b"Q":
                aktuellt = sparade.pop()
            elif op == b"Tf":
                aktuellt = argument[0]
            elif op in (b"Tj", b"TJ", b"'", b'"'):
                delar = argument[0] if op == b"TJ" else argument[-1:]
                if any(isinstance(d, (str, bytes)) and len(d) for d in delar):
                    f = typsnitt[aktuellt].get_object()
                    beskrivning = f.get("/FontDescriptor")
                    inbaddat = beskrivning is not None and "/FontFile2" in beskrivning.get_object()
                    anvanda.add((str(f["/BaseFont"]).split("+")[-1].lstrip("/"), inbaddat))
    return anvanda


def test_all_text_ritas_med_inbaddad_liberation_sans(anvandare):
    # En resa ger titel, period, månad, tabellrubrik, cell, adresser, summor och sidnummer.
    # Inga reservtecken (■ eller symboler): då får inget annat typsnitt användas.
    skapa(anvandare, 0, purpose=NAMN, driver_name="Åsa", start_address="Ängsgatan 1", end_address="B 2 & <C>")

    assert ritat_med(hamta(anvandare)) == {("LiberationSans", True), ("LiberationSans-Bold", True)}


@pytest.mark.parametrize("regnr", ["ABC123", "MMM99M"])
def test_datum_och_regnr_bryts_inte(anvandare, regnr):
    skapa(anvandare, 0, manad=3, regnr=regnr)

    rader = [rad.split() for rad in radtext(anvandare).splitlines()]

    # Tabellraden börjar med datum och regnr; bryts någon av dem blir raden en annan.
    assert ["2025-03-01", regnr] in [rad[:2] for rad in rader], rader


# ----- Samtidiga exporter -----

def test_samtidiga_exporter_bygger_inte_samma_typsnitt_samtidigt(monkeypatch):
    """Undantag från "bara HTTP": kapplöpningen går nästan alltid väl genom API:t.

    Ett TTF-typsnitt delas av alla exporter i processen, och reportlab läser det med en
    gemensam filposition när delmängden byggs in. Två samtidiga byggen av samma typsnitt
    ger 500 eller en trasig PDF. Här hålls det första bygget kvar så att det andra hinner fram.
    """
    from reportlab.pdfbase.ttfonts import TTFontFace

    from app.pdf import render_journal_pdf

    original = TTFontFace.makeSubset
    pagar, byggda, vakt, krock = set(), [], threading.Lock(), threading.Event()

    def bevakad(face, subset):
        with vakt:
            byggda.append(face)
            if face in pagar:
                krock.set()
            pagar.add(face)
        try:
            krock.wait(0.5)
            return original(face, subset)
        finally:
            pagar.discard(face)

    monkeypatch.setattr(TTFontFace, "makeSubset", bevakad)
    rad = {"datum": "2025-01-01", "regnr": REGNR, "driver": "Åsa", "start_odo": 1, "end_odo": 2, "km": 1,
           "syfte": NAMN, "tjanst": True, "start_adress": "", "slut_adress": ""}
    start = threading.Barrier(2)

    def exportera(_):
        start.wait(10)
        return render_journal_pdf([rad])

    with ThreadPoolExecutor(2) as pool:
        jobb = [pool.submit(exportera, i) for i in range(2)]

    assert not krock.is_set(), "två exporter byggde in samma typsnitt samtidigt"
    assert all(j.result().startswith(b"%PDF") for j in jobb)
    assert byggda, "inget typsnitt byggdes in: provet bevakar inte längre något"
