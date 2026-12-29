"""Prov, issue #21: slumpade journaler mot den byggda radbrytningen.

    <venv>/bin/python .team/issue-21/prov/radbryt.py [api-mapp] [antal]

Tre invarianter per journal: inget undantag, varje ord finns exakt en gång, och en resa
som ryms på en sida (provad ensam) står hel på en sida. Sist tiden för många långa resor.
(Före bygget mätte filen splitInRow=1 genom att byta ut LongTable, se git.)
"""
import io
import random
import sys
import time
from pathlib import Path

from pypdf import PdfReader

API = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[3] / "api")
ANTAL = int(sys.argv[2]) if len(sys.argv) > 2 else 200
sys.path.insert(0, API)
from app.pdf import render_journal_pdf  # noqa: E402

RUBRIK = "DatumRegnrFörareMätarställningstartMätarställningslutAntalkmSyfte"


def rad(nr, manad, slump):
    """En resa och dess ord. Längden väljs bland korta, medelstora, nära en sida och flera sidor."""
    ord_ = {}
    for falt, prefix in (("syfte", "s"), ("start_adress", "a"), ("slut_adress", "b")):
        if falt == "syfte":
            n = slump.choice([1, 3, 3, 3, 12, 12, 40, slump.randint(150, 200), 300, 900])
        else:
            n = slump.choice([0, 0, 0, 2, 10, 60])
        ord_[falt] = [f"{prefix}{nr:03d}x{i:04d}q" for i in range(n)]
    sep = slump.choice([" ", " ", "\n", "  &<  ", " ✓ ", " 😀北 ", " ★Łódź❤️ ", "✓ "])  # även typsnittsbyten
    r = {"datum": f"2025-{manad:02d}-01", "regnr": "ABC123", "driver": slump.choice(["", "Bo", "W" * 190]),
         "start_odo": 1.0, "end_odo": 2.0, "km": 1.0, "tjanst": True} | {f: sep.join(o) for f, o in ord_.items()}
    return r, [o for lista in ord_.values() for o in lista]


def sidtexter(rader):
    # W tas bort: en lång förarcell fortsätter på nästa sida och kan hamna mitt i ett delat ord.
    sidor = PdfReader(io.BytesIO(render_journal_pdf(rader))).pages
    return ["".join(s.extract_text().split()).replace(f"Sida{n}", "", 1).replace(RUBRIK, "").replace("W", "")
            for n, s in enumerate(sidor, 1)]


fel = {"undantag": [], "text": [], "delad": []}
ryms_ensam = {}
borjan = time.monotonic()
for fro in range(ANTAL):
    slump = random.Random(fro)
    manad, rader, ordlistor = 1, [], []
    for nr in range(slump.randint(1, 60)):
        manad = min(12, manad + (slump.random() < 0.08))
        r, o = rad(nr, manad, slump)
        rader.append(r)
        ordlistor.append(o)
    try:
        sidor = sidtexter(rader)
    except Exception as e:
        fel["undantag"].append((fro, type(e).__name__, str(e)[:80]))
        continue
    text = "".join(sidor)
    for r, o in zip(rader, ordlistor):
        if any(text.count(x) != 1 for x in o):
            fel["text"].append((fro, o[0]))
            break
        if sum(any(x in s for x in o) for s in sidor) > 1:
            ensam = sidtexter([r])
            if sum(any(x in s for x in o) for s in ensam) == 1:
                fel["delad"].append((fro, o[0]))
                break
    if time.monotonic() - borjan > 240:
        print(f"avbrutet efter {fro + 1} journaler (tidsbudget)", flush=True)
        ANTAL = fro + 1
        break
print(f"{ANTAL} journaler, {time.monotonic() - borjan:.0f}s: " +
      ", ".join(f"{k} {len(v)} {v[:3]}" for k, v in fel.items()), flush=True)

lang = " ".join(f"s{i:04d}x" for i in range(1430))
for antal in (1, 100):
    t = time.monotonic()
    sidor = sidtexter([{"datum": "2025-01-01", "regnr": "ABC123", "driver": "", "start_odo": 1.0, "end_odo": 2.0,
                        "km": 1.0, "tjanst": True, "syfte": lang, "start_adress": "", "slut_adress": ""}] * antal)
    print(f"{antal} resor à 10000 tecken syfte: {len(sidor)} sidor, {time.monotonic() - t:.2f}s", flush=True)
