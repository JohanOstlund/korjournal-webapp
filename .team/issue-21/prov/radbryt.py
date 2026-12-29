"""Prov, issue #21: tappar splitInRow=1 text, och vad kostar långa rader?

    <venv>/bin/python .team/issue-21/prov/radbryt.py
Sätter splitInRow=1 utifrån; produktionskoden ändras inte.
"""
import io
import sys
import time
from functools import partial
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "api"))
from app import pdf as modul  # noqa: E402

modul.LongTable = partial(modul.LongTable, splitInRow=1)


def ord_(prefix, langd):
    delar, i = [], 0
    while sum(len(d) + 1 for d in delar) < langd:
        delar.append(f"{prefix}{i:04d}x")
        i += 1
    return delar


def rad(syfte="", start="", slut=""):
    return {"datum": "2025-01-01", "regnr": "ABC123", "driver": "", "start_odo": 1.0, "end_odo": 2.0, "km": 1.0,
            "syfte": syfte, "tjanst": True, "start_adress": start, "slut_adress": slut}


def kor(namn, rader, ord_alla):
    t = time.monotonic()
    try:
        data = modul.render_journal_pdf(rader)
    except Exception as e:
        print(f"{namn}: {type(e).__name__} {str(e)[:100]}", flush=True)
        return
    t = time.monotonic() - t
    sidor = PdfReader(io.BytesIO(data)).pages
    text = "".join("".join(s.extract_text().split()) for s in sidor)
    # Sidfot och upprepad rubrik kan hamna mitt i ett ord vid sidbrytning.
    saknas = [o for o in ord_alla if o not in text]
    print(f"{namn}: {len(sidor)} sidor, {t:.2f}s, saknade ord {len(saknas)}/{len(ord_alla)} {saknas[:3]}", flush=True)


for langd in (1000, 6000, 10000, 65000):
    a, b, c = ord_("s", langd), ord_("a", langd), ord_("b", langd)
    kor(f"en rad, tre fält à {langd}", [rad(" ".join(a), " ".join(b), " ".join(c))], a + b + c)
# Var på sidan den långa raden börjar: svep antalet korta rader före.
for fore in range(0, 40, 3):
    a = ord_("s", 3000)
    kor(f"{fore} korta rader före", [rad("kort")] * fore + [rad(" ".join(a)), rad("sistaraden")], a + ["sistaraden"])
for antal in (100, 336):
    a = ord_("s", 10000)
    kor(f"{antal} rader à 10000", [rad(" ".join(a))] * antal, a)
