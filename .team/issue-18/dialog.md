# Dialog, sprint issue-18

## PO, grillning runda 1

Beslut (vad och varför):
- Målet: deklarationsunderlaget visar rätt datum, månad och år.
- Resdatum är starttidens dag i svensk tid (se GLOSSARY.md). En resa över midnatt hör till startdagen.
- Omfattning: CSV och PDF, det vill säga årsurval, "År", "Datum", månadsgrupper, periodrad. Inte webben, API:ts JSON eller lagringen.
- PDF utan `year` tar innevarande svenska år, räknat vid varje anrop. CSV utan `year` ger fortsatt alla år.
- Fast tidszon, ingen inställning.
- README-raden "PDF kräver year" rättas här, och CHANGELOG får en rad under Fixed. Resten av README är #23.
- Releasenivå: patch.
- Storlek: en ticket.
- #23 tas inte med: annan del (dokumentation mot hela API:t), läses inte som samma ändring som exporten.

Antaganden (människan bekräftar i efterhand):
- Sparade tider är UTC. Resor sparade med tidszonsoffset före issue-14 kan ha lokal tid; de ändras inte av den här sprinten.
- Alla användare deklarerar i Sverige.

## Paketet (facilitator)
#23 tas inte med (PO och arkitekt överens): den gäller dokumentation för HA, token och resor, inte exportkoden. Raden `paket=` är borttagen ur registreringen.

## Runda 1 (facilitator)
Arkitekt och testare har lämnat design.md och risks.md. Frågorna F1-F7 och arkitektens frågor går till PO och testare.

## PO, runda 2
- F1: Milersättningssidan ingår inte. Issuet gäller exporten; webben kräver webbläsarprov och ny image, och felet märks bara nära nyår (årsurval) eller som avvikande antal resdagar. Eget issue (medel) vid avslut, skillnaden skrivs i rapporten.
- F2: kriterierna tillagda i specen.
- F4: antagande i specen, inga data ändras.
- F6: inga nya 500 för year=1; klämning av gränsen i hjälpfunktionen. Övrig validering hör till #20.
- CHANGELOG: rad i Notes om att gamla exporter kan skilja sig.

Till avslutet:
- `GET /trips` ger högst 500 resor och Milersättning räknar på det svaret. Finns varken i backlogg eller issues. Slås ihop med issuet om Milersättning (tyst för låg summa, medel).
- #23: `scripts/populate_trips.sh` skickar samma okända fält som README-exemplet. Lägg till i issuet.

## Avgöranden före bygget (facilitator)
- F1: sidan Milersättning ingår inte (PO, omfattning). Testarens villkor tas med: CHANGELOG `Notes` säger att sidan fortfarande räknar i UTC.
- year=1: kläms i hjälparen (PO). Inget nytt 500, så inget att anteckna i #20.
- F3: fast klocka via `sitecustomize.py` i en extra API-process (testare, bevis). `TZ=UTC` sätts för API-processen i testerna.

## Granskning och test av ticket 01 (facilitator)
- Arkitekt: ingen designglidning. Testare: alla kriterier visade (a6170a4).
- Granskare STOPP: resa 9999-12-31 sent UTC ger 500 i CSV utan år (nytt fel). Arkitekt och testare föreslog att acceptera (#20). Avgjort: rättas, eftersom sprinten infört felet, det är tre rader och följer PO:s linje för year=1. Utvecklaren rättar.

## Avslut (facilitator)
- PO godkände ticket 01. Kan mergas: PO ja, testare ja, arkitekt ja. Releasenivå patch (PO).
- Arkitekten föreslog issue för sidan Milersättning. PO: backlog (`medel`), eftersom kedjan stannar.
