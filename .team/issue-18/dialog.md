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
