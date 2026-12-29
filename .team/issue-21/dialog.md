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

## Arkitekten svarar testaren (runda 1)
- **Image och typsnitt:** ja. Filen i `api/app/fonts/`, sökväg från modulen, ingen reserv till Helvetica, och export mot byggd image med glyfkontroll.
- **Söm:** ja till HTTP-exporten och inga enhetstester mot `pdf.py`. Nej till `fonttools` i `requirements-dev.txt`: ett saknat tecken syns redan i textutdraget (`■` eller NUL), och inbäddningen syns med pypdf. `prov/glyfer.py` används i imageprovet med egen miljö.
- **Svepet:** stämmer med underklassen. Inga ord borta, och tiden växer snabbare än längden för en enskild rad.
- **Typsnitt:** Liberation Sans i stället för DejaVu. R7 (bredare text) faller, eftersom bredderna är som Helvetica.

## Uppdelning (po, 2026-12-29)
- Två tickets enligt arkitektens skiss: `01` lång text, `02` typsnitt och tecken (blockerad av `01`).
- Spec: räckvidden preciserad till latin, nutida grekiska och kyrilliska (U+0400–04FF). Inget `fonttools` i `requirements-dev.txt`.

## Symboler som går att läsa i dag (po, 2026-12-29)
- Fråga (arkitekt): cirka 225 symboler går att läsa i dag men hade blivit `■` med Liberation. Behålla dem via Helvetica-reserven (`design.md` beslut 3, 9bae630)?
- Beslut: ja. Att tappa dem vore en försämring, och kostnaden är cirka sex rader. U+2329/232A som `■` accepteras. Inbäddningskravet gäller text utan reservtecken. Spec och ticket 02 uppdaterade.

## Demo och avslut (po, 2026-12-29)
- Ticket 02 godkänd på `5755cd0`. Spec: kriterium för samtidiga exporter och undantaget i testbesluten.
- Inga issues. Tre låga rader i `docs/backlog/issue-21.md`. Releasenivå: patch.
