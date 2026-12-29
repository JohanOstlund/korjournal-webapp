"""Engångsprov, issue #21: vad ger PDF-exporten i dag, mot riktig API-process.

    cp .team/issue-21/prov/test_baslinje.py api/tests/test_zz_baslinje.py
    PYTHON=<venv>/bin/python NAMN=korjournal-issue21-bas scripts/test-api.sh -k baslinje -s
    rm api/tests/test_zz_baslinje.py
"""
import io
import time
import uuid

from pypdf import PdfReader


def export(klient, falt, antal=1):
    bil = f"B{uuid.uuid4().hex[:8].upper()}"
    ar = 2025
    for i in range(antal):
        r = klient.post("/trips", json={"vehicle_reg": bil, "started_at": f"{ar}-{i % 12 + 1:02d}-{i // 12 + 1:02d}T08:00:00",
                                        "ended_at": f"{ar}-{i % 12 + 1:02d}-{i // 12 + 1:02d}T09:00:00"} | falt)
        if r.status_code != 200:
            return f"POST {r.status_code}"
    t = time.monotonic()
    r = klient.get("/exports/journal.pdf", params={"year": ar, "vehicle": bil}, timeout=120)
    t = time.monotonic() - t
    csv = klient.get("/exports/journal.csv", params={"year": ar, "vehicle": bil}).status_code
    if r.status_code != 200:
        return f"PDF {r.status_code}, CSV {csv}"
    sidor = PdfReader(io.BytesIO(r.content)).pages
    return f"200, {len(sidor)} sidor, {t:.2f}s", " ".join(s.extract_text() for s in sidor)


def kort(res):
    return res[0] if isinstance(res, tuple) else res


def grans(ny, gor, hogst):
    """Längsta längd som ger 200 (bisektion)."""
    if kort(export(ny(), gor(hogst))).startswith("200"):
        return f">= {hogst}"
    lo, hi = 0, hogst
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if kort(export(ny(), gor(mid))).startswith("200"):
            lo = mid
        else:
            hi = mid
    return f"200 till {lo}, fel från {hi}"


def ord_(n):
    return ("Kundbesök hos leverantör " * 3000)[:n]


def test_baslinje_langder(ny_anvandare):
    # En användare räcker: varje export filtrerar på en egen bil, men dagarna får inte krocka.
    fall = {
        "syfte, vanliga ord": (lambda n: {"purpose": ord_(n)}, 10000),
        "syfte, a utan blanksteg": (lambda n: {"purpose": "a" * n}, 10000),
        "syfte, W utan blanksteg": (lambda n: {"purpose": "W" * n}, 10000),
        "startadress": (lambda n: {"start_address": ord_(n)}, 10000),
        "slutadress": (lambda n: {"end_address": ord_(n)}, 10000),
        "syfte+start+slut, lika långa": (lambda n: {"purpose": ord_(n), "start_address": ord_(n), "end_address": ord_(n)}, 10000),
        "förare (kolumn 190)": (lambda n: {"driver_name": "W" * n}, 190),
    }
    for namn, (gor, hogst) in fall.items():
        print(f"BAS {namn}: {grans(ny_anvandare, gor, hogst)}", flush=True)
    for namn, falt in {
        "förare 190 + regnr-rad": {"driver_name": "W" * 190},
        "förare 191": {"driver_name": "W" * 191},
        "syfte 65535": {"purpose": "a " * 32767},
        "syfte 65536": {"purpose": "a " * 32768},
        "300 radbrytningar i syfte": {"purpose": "x\n" * 300},
        "max km": {"start_odometer_km": 9999999.9, "end_odometer_km": 10000000},
    }.items():
        print(f"BAS {namn}: {kort(export(ny_anvandare(), falt))}", flush=True)
    r = ny_anvandare().post("/trips", json={"vehicle_reg": "R" * 33, "started_at": "2025-01-01T08:00:00"})
    print(f"BAS regnr 33: POST {r.status_code}", flush=True)


def test_baslinje_tecken(ny_anvandare):
    for namn, tecken in {
        "Łódź": "Łódź", "Łódź NFD": "Ło\u0301dz\u0301", "emoji": "\U0001F697", "kyrilliska": "Москва",
        "grekiska": "Αθήνα", "kinesiska": "北京", "arabiska": "مرحبا", "hebreiska": "שלום", "typografiska": "€ – — ’ ” …",
        "NBSP/mjukt bindestreck/nollbredd": "a\u00a0b\u00adc\u200bd", "tabb/CRLF": "a\tb\r\nc",
        "U+0001": "a\u0001b", "U+000B": "a\u000bb", "U+000C": "a\u000cb", "U+001F": "a\u001fb", "U+007F": "a\u007fb",
        "U+0085": "a\u0085b", "U+2028": "a\u2028b", "U+FFFE": "a\ufffeb", "U+FFFF": "a\uffffb", "privat U+E000": "a\ue000b",
    }.items():
        for falt in ("purpose", "driver_name"):
            res = export(ny_anvandare(), {falt: f"<<{tecken}>>"})
            ut = res[1] if isinstance(res, tuple) else ""
            visat = ut[ut.find("<<"):ut.find(">>") + 2] if "<<" in ut else ""
            print(f"BAS {namn} [{falt}]: {kort(res)} extraherat={visat!r}", flush=True)


def test_baslinje_volym(ny_anvandare):
    for antal, falt in [(336, {"purpose": "Kundbesök"}), (100, {"purpose": ord_(1000)}), (336, {"purpose": ord_(1000)})]:
        print(f"BAS {antal} resor, syfte {len(falt['purpose'])}: {kort(export(ny_anvandare(), falt, antal))}", flush=True)
