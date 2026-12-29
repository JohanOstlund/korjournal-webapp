import threading
import unicodedata
from io import BytesIO
from typing import List, Dict, Any
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, LongTable
)


class _LockedTTFont(TTFont):
    """Typsnittet delas av alla exporter, men reportlab läser filen med en gemensam
    position när det bäddas in. Bara en export i taget får göra det."""

    _lock = threading.Lock()

    def addObjects(self, doc):
        with self._lock:
            super().addObjects(doc)


# Liberation Sans (SIL OFL, se fonts/LICENSE) har samma teckenbredder som Helvetica.
# Hel sökväg och ingen reserv: saknas filen ska API:t inte starta.
FONT = "KorjournalSans"
FONT_BOLD = "KorjournalSans-Bold"
for _name, _file in ((FONT, "LiberationSans-Regular.ttf"), (FONT_BOLD, "LiberationSans-Bold.ttf")):
    pdfmetrics.registerFont(_LockedTTFont(_name, str(Path(__file__).parent / "fonts" / _file)))
pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=FONT_BOLD, italic=FONT, boldItalic=FONT_BOLD)

_GLYPHS = pdfmetrics.getFont(FONT).face.charToGlyph
# Variantväljare och BOM syns inte men blir rutor; hårt bindestreck saknas i typsnittet.
_REPLACE = str.maketrans({"\ufe0e": None, "\ufe0f": None, "\ufeff": None, "\u2011": "-"})

TOP_MARGIN = 18 * mm
BOTTOM_MARGIN = 15 * mm


class _TripTable(LongTable):
    """Månadens resor. En rad delas bara om den inte ryms på en hel sida."""

    # Sidan minus marginalerna och ramens 6 punkters innermarginal uppe och nere.
    full_height = A4[1] - TOP_MARGIN - BOTTOM_MARGIN - 12

    def split(self, availWidth, availHeight):
        parts = super().split(availWidth, availHeight)
        # [:2] är rubriken och första resan. Ryms de på en sida flyttas raden hel.
        if parts or sum(self._rowHeights[:2]) <= self.full_height:
            return parts
        self.splitInRow = 1
        try:
            parts = super().split(availWidth, availHeight)
        finally:
            self.splitInRow = 0
        # Delarna ärver 1:an, och då skulle resorna efter den långa också delas.
        for part in parts:
            part.splitInRow = 0
        return parts


def _format_bool_tjanst(val):
    if val is True:
        return "Tjänst"
    if val is False:
        return "Privat"
    return ""


def _text(value) -> str:
    """Fritext till en Paragraph, som annars tolkar <, > och & som markup.

    Tecken som typsnittet saknar skrivs med Helvetica: reportlab väljer då Symbol
    eller ZapfDingbats, och ■ när inget av dem har tecknet.
    """
    text = unicodedata.normalize("NFC", str(value or "")).translate(_REPLACE)
    parts = []
    for known, chars in groupby(text, lambda c: ord(c) in _GLYPHS or c.isspace()):
        part = escape("".join(chars))
        parts.append(part if known else f'<font name="Helvetica">{part}</font>')
    return "".join(parts)


def _page_fn(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 8)
    w, h = A4
    canvas.drawRightString(w - 15 * mm, 10 * mm, f"Sida {doc.page}")
    canvas.restoreState()


def render_journal_pdf(rows: List[Dict[str, Any]]) -> bytes:
    """
    rows: lista av dicts (kronologiskt stigande i API):
      - datum (str 'YYYY-MM-DD')
      - start_odo (float|str|None)
      - end_odo   (float|str|None)
      - km        (float|str|None)
      - syfte     (str|None)
      - tjanst    (bool)
      - start_adress (str|None)
      - slut_adress  (str|None)
      - regnr (valfritt, om du skickar in det)
      - driver (valfritt, om du skickar in det)
    """
    buf = BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        title="Körjournal",
        author="Körjournal",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleSE", fontName=FONT_BOLD, fontSize=16, leading=20, spaceAfter=6))
    styles.add(ParagraphStyle(name="SubtitleSE", fontName=FONT, fontSize=9, leading=12, textColor=colors.grey))
    styles.add(ParagraphStyle(name="Cell", fontName=FONT, fontSize=9, leading=12, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="CellSmallGrey", fontName=FONT, fontSize=8, leading=10, textColor=colors.grey, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="MonthHeader", fontName=FONT_BOLD, fontSize=12, leading=14, spaceBefore=6, spaceAfter=3))
    styles.add(ParagraphStyle(name="SumLabel", fontName=FONT_BOLD, fontSize=9, leading=12))
    styles.add(ParagraphStyle(name="SumValue", fontName=FONT_BOLD, fontSize=10, leading=12, alignment=2))  # right

    story = []

    # Titel + period (om data finns)
    story.append(Paragraph("Körjournal", styles["TitleSE"]))
    if rows:
        first = rows[0]["datum"]
        last = rows[-1]["datum"]
        story.append(Paragraph(f"Period: {first} – {last}", styles["SubtitleSE"]))
    story.append(Spacer(1, 4 * mm))

    # Grupp per månad (YYYY-MM)
    months = defaultdict(list)
    for r in rows:
        d = (r.get("datum") or "")[:7]  # 'YYYY-MM'
        months[d].append(r)

    # Kolumnrubriker
    headers = ["Datum", "Regnr", "Förare", "Mätarställning start", "Mätarställning slut", "Antal km", "Syfte"]

    # Kolumnbredder (i mm) – justerade: smal Regnr, Syfte -1/3
    # Summa bredd ≈ 180 mm (A4 minus marginaler)
    col_widths_mm = [22, 18, 24, 30, 30, 16, 40]  # Syfte kortare
    col_widths = [w * mm for w in col_widths_mm]

    grand_total = 0.0

    # Bygg en LongTable per månad
    for month in sorted(months.keys()):
        month_rows = months[month]

        # Månadshuvud
        story.append(Paragraph(f"Månad: {month}", styles["MonthHeader"]))

        data = [headers]

        month_total = 0.0

        for r in month_rows:
            datum = r.get("datum", "")
            regnr = r.get("regnr", "") or r.get("Regnr", "")  # om du skickar med i rows
            driver = r.get("driver", "") or r.get("Förare", "")
            start_odo = "" if r.get("start_odo") is None else str(r.get("start_odo"))
            end_odo = "" if r.get("end_odo") is None else str(r.get("end_odo"))
            km_val = r.get("km", "")
            km_str = "" if km_val is None else str(km_val)
            if isinstance(km_val, (int, float)):
                try:
                    month_total += float(km_val)
                except Exception:
                    pass

            syfte = _text(r.get("syfte"))
            sa = _text(r.get("start_adress"))
            ea = _text(r.get("slut_adress"))

            # Lägg adresser i samma cell (mindre grå text)
            if sa or ea:
                syfte_html = f"{syfte}<br/><font size=8 color='grey'>"
                if sa:
                    syfte_html += f"Start: {sa}"
                if ea:
                    syfte_html += f"{'<br/>' if sa else ''}Slut: {ea}"
                syfte_html += "</font>"
            else:
                syfte_html = syfte

            row = [
                Paragraph(str(datum), styles["Cell"]),
                Paragraph(_text(regnr), styles["Cell"]),
                Paragraph(_text(driver), styles["Cell"]),
                Paragraph(start_odo, styles["Cell"]),
                Paragraph(end_odo, styles["Cell"]),
                Paragraph(km_str, styles["Cell"]),
                Paragraph(syfte_html, styles["Cell"]),
            ]
            data.append(row)

        # LongTable för månaden
        tbl = _TripTable(data, colWidths=col_widths, repeatRows=1, splitByRow=1)
        tbl.setStyle(TableStyle([
            ("FONT", (0, 0), (-1, 0), FONT_BOLD, 9),
            ("ALIGN", (0, 0), (-1, 0), "LEFT"),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEEEEE")),
            ("LINEBELOW", (0, 0), (-1, 0), 0.75, colors.HexColor("#CCCCCC")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDDDDD")),

            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(tbl)

        # Månadssumma – separat liten boxad tabell (två kolumner)
        sum_tbl = Table(
            [
                [Paragraph(f"Månadssumma {month}", styles["SumLabel"]),
                 Paragraph(f"{round(month_total, 1)} km", styles["SumValue"])]
            ],
            colWidths=[sum(col_widths[:-1]) - 10 * mm, col_widths[-1] + 10 * mm]  # ge lite extra utrymme åt värdet
        )
        sum_tbl.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#AAAAAA")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7F7F7")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(Spacer(1, 2 * mm))
        story.append(sum_tbl)
        story.append(Spacer(1, 5 * mm))

        grand_total += month_total

    # Totalsumma i slutet
    if rows:
        first = rows[0]["datum"]
        last = rows[-1]["datum"]
        tot_tbl = Table(
            [
                [Paragraph(f"Period {first} – {last}", styles["SumLabel"]),
                 Paragraph(f"Totalt {round(grand_total, 1)} km", styles["SumValue"])]
            ],
            colWidths=[sum(col_widths[:-1]) - 10 * mm, col_widths[-1] + 10 * mm]
        )
        tot_tbl.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1.0, colors.black),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EDEDED")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(Spacer(1, 4 * mm))
        story.append(tot_tbl)

    doc.build(story, onFirstPage=_page_fn, onLaterPages=_page_fn)
    pdf = buf.getvalue()
    buf.close()
    return pdf
