"""Prov, issue #21: varje tecken i U+0020-FFFD genom PDF:en, före och efter.

    <venv>/bin/python .team/issue-21/prov/tecken.py <api-mapp före> <api-mapp efter>

Inga undantag, inget NUL, och inget som gick att läsa före får försvinna (cirka 2 min).
"""
import io
import json
import re
import subprocess
import sys
import unicodedata

TECKEN = [c for c in range(0x20, 0xFFFE) if unicodedata.category(chr(c)) not in ("Cs", "Co", "Cn")] + [0x1F600, 0x20000]


def las(api):
    """I en egen process: kod -> det som går att läsa mellan markörerna."""
    sys.path.insert(0, api)
    from app.pdf import render_journal_pdf
    from pypdf import PdfReader
    rader = [{"datum": "2025-01-01", "regnr": "A", "driver": "", "start_odo": None, "end_odo": None, "km": 1,
              "tjanst": True, "start_adress": "", "slut_adress": "",
              "syfte": " ".join(f"[{c:05X}|{chr(c)}|]" for c in TECKEN[i:i + 60])} for i in range(0, len(TECKEN), 60)]
    sidor = PdfReader(io.BytesIO(render_journal_pdf(rader))).pages
    text = "".join("".join(s.extract_text().split()) for s in sidor)
    print(json.dumps({"nul": text.count("\x00"), "ut": dict(re.findall(r"\[([0-9A-F]{5})\|(.{0,4}?)\|\]", text, re.S))}))


if sys.argv[1] == "--las":
    las(sys.argv[2])
    sys.exit()
fore, efter = (json.loads(subprocess.run([sys.executable, "-B", __file__, "--las", a], capture_output=True, check=True,
                                         text=True).stdout) for a in sys.argv[1:3])
synliga = [c for c in TECKEN if not chr(c).isspace() and unicodedata.category(chr(c))[0] not in "CZM"]


def laser(res, c):
    return res["ut"].get(f"{c:05X}") == "".join(chr(c).split())


for namn, res in (("före", fore), ("efter", efter)):
    print(f"{namn}: {len(res['ut'])} av {len(TECKEN)} markörer, NUL {res['nul']}, läsbara synliga "
          f"{sum(laser(res, c) for c in synliga)} av {len(synliga)}", flush=True)
tappade = [c for c in synliga if laser(fore, c) and not laser(efter, c)]
print(f"lästes före men inte efter: {len(tappade)}:",
      [f"U+{c:04X} {chr(c)!r}->{efter['ut'].get(f'{c:05X}')!r}" for c in tappade[:12]])
