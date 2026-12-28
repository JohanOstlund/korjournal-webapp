"""Läser texten ur en exporterad PDF."""
import io

from pypdf import PdfReader


def pdf_text(innehall):
    return " ".join(sida.extract_text() for sida in PdfReader(io.BytesIO(innehall)).pages)


def utan_blanksteg(text):
    """Smala celler bryter rader mitt i ord; jämför därför utan blanksteg."""
    return "".join(text.split())
