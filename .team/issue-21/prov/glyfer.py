"""Prov, issue #21: hitta tecken i en PDF som inte ritas med en riktig glyf.

    <venv>/bin/python .team/issue-21/prov/glyfer.py     (kräver reportlab, pypdf, fonttools, DejaVu)

Textutdrag ensamt räcker inte: ett tecken som saknas blir en ruta (Helvetica) eller glyf 0,
.notdef (TTF, utdraget ger då U+0000). Kontrollen går på glyfen som faktiskt ritas.
"""
import io
import re
import unicodedata

from fontTools.ttLib import TTFont as FtFont
from pypdf import PdfReader
from pypdf.generic import ContentStream
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


def saknade_glyfer(pdf):
    """Tecken som ritas med .notdef, en tom kontur eller ett typsnitt som inte är inbäddat."""
    fel = []
    for sida in PdfReader(io.BytesIO(pdf)).pages:
        typsnitt = {}
        for namn, ref in sida["/Resources"]["/Font"].items():
            f = ref.get_object()
            beskrivning = f.get("/FontDescriptor")
            if beskrivning is None or "/FontFile2" not in beskrivning.get_object():
                typsnitt[namn] = (str(f["/BaseFont"]), None, {})
                continue
            program = FtFont(io.BytesIO(beskrivning.get_object()["/FontFile2"].get_data()))
            unicode = {int(k, 16): bytes.fromhex(v).decode("utf-16-be", "replace") for k, v in
                       re.findall(r"^<([0-9A-F]{2})> <([0-9A-F]+)>", f["/ToUnicode"].get_data().decode(), re.M)}
            typsnitt[namn] = (str(f["/BaseFont"]), program, unicode)
        aktuellt = None
        for argument, op in ContentStream(sida.get_contents(), sida.pdf).operations:
            if op == b"Tf":
                aktuellt = argument[0]
                continue
            if op not in (b"Tj", b"TJ", b"'", b'"'):
                continue
            bas, program, unicode = typsnitt[aktuellt]
            delar = argument[0] if op == b"TJ" else [argument[-1]]
            for del_ in delar:
                if isinstance(del_, (int, float)):
                    continue
                for kod in getattr(del_, "original_bytes", del_):
                    if program is None:
                        if bas.lstrip("/").startswith(("ZapfDingbats", "Symbol")):
                            fel.append((bas, "reserv för saknat tecken", kod))
                        continue
                    tecken = unicode.get(kod, "?")
                    if tecken.isspace() or unicodedata.category(tecken[0]) == "Cf":  # ritar inget
                        continue
                    glyf = None
                    for tabell in program["cmap"].tables:
                        glyf = glyf or tabell.cmap.get(kod)
                    if glyf in (None, ".notdef") or program.getGlyphID(glyf) == 0 \
                            or program["glyf"][glyf].numberOfContours == 0:
                        fel.append((bas, tecken, f"U+{ord(tecken[0]):04X}"))
    return fel


if __name__ == "__main__":
    pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    for typsnitt in ("DejaVu", "Helvetica"):
        for text in ("Łódź Åsa € –", "Москва Αθήνα", "emoji \U0001F697", "北京", "Ło\u0301dz\u0301", "a\u0001b",
                     "a\u00adb\u200bc"):
            buf = io.BytesIO()
            c = Canvas(buf)
            c.setFont(typsnitt, 10)
            c.drawString(50, 700, text)
            c.save()
            utdrag = PdfReader(io.BytesIO(buf.getvalue())).pages[0].extract_text().strip()
            print(f"{typsnitt:9} {text!r}: utdrag={utdrag!r} saknas={[f[1:] for f in saknade_glyfer(buf.getvalue())]}")
