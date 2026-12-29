# Dialog issue-21

## Grillning runda 2 (po, 2026-12-29)

Underlag: `design.md` (444835c) och `risks.md` (3f408a4).

| Fråga | Från | Beslut |
|---|---|---|
| Emoji, CJK, arabiska blir `■`? | arkitekt | Ja, krav |
| Längdgräns här? | arkitekt | Nej |
| Upprepad rubrik och fortsättning utan datum och regnr? | arkitekt | Godtas, antagande |
| En resa som ryms på en sida delas aldrig? | arkitekt | Ja, krav |
| Vilken längd? | testare | 10 000 i syfte och båda adresserna, alla ord kvar, under 30 s. Extrema gamla data accepteras |
| Lovade tecken? | testare | Latin, grekiska, kyrilliska i alla fält. Arabiska och hebreiska lovas inte |
| Datum och regnr på en rad? | testare | Ja, krav |

- Mitt förslag i runda 1 (DejaVu) ersätts av Liberation Sans enligt arkitektens mätning.
- Tillagt av po: kombinerande accenter ska gå att läsa (i dag `■` enligt baslinjen).
- Tester i ny fil `api/tests/test_export_pdf.py` (facilitator), inte i `test_export.py` som `design.md` säger.
- Fronten är tom. Spec: `.scratch/issue-21/spec.md`.
