# Exporten ska följa svensk tid och svenskt år (#18)

**Kan mergas utan granskning: ja**, ingen data ändras, inget i inloggning, CI eller driftsättning rörs, verifieringen är grön och PO, testare och arkitekt säger ja.

## Antaganden att verifiera
- **Alla sparade tider är UTC.** En resa som sparats med tidszon före den ännu osläppta rättningen av tider kan ligga i lokal tid och förskjutas 1-2 timmar i exporten. Jämför gärna en ny export med en tidigare hämtad efter driftsättningen.
- Alla användare deklarerar i Sverige.

## Byggt
- **Ticket 01, klar:** CSV och PDF väljer, daterar och summerar resor efter svensk tid. PDF utan `year` ger innevarande svenska år vid varje anrop. API-imagen måste byggas om. Ingen databasändring.
- Granskningen stoppade ett fel som sprinten själv infört: en resa daterad sent 9999-12-31 gav 500 i CSV utan år. Rättat och testat.
- #23 togs inte med: den gäller dokumentationen för hela API:t, inte exporten.

## Bra att veta
- **Sidan Milersättning räknar fortfarande i UTC** och kan för resor nära nyår visa andra resor än exporten.
- Sidan räknar dessutom bara på de 500 senaste resorna. Den som har fler får för lågt avdrag utan varning.
- Båda står i backloggen som `medel`, inte som issues: #18 kom själv från ett förslag. Skapa issue om du vill ha dem byggda.

## Verifiering
API-sviten 168 gröna, 1 xfail (#17), röktestet OK (commit 70dd36d). Webbygget och provet av tidszonsdata i byggd API-image gröna före STOPP-rättningen, som bara rör API-koden.

**Dokument:** `README.md`, `CHANGELOG.md`, `GLOSSARY.md` (ny, begreppet Resdatum).

## Förslag att granska
Inga nya.

## Nytt i backloggen
Två rader i `docs/backlog/issue-18.md`. Inga borttagna. #23 har fått en kommentar om `scripts/populate_trips.sh`.

## Så justerar du
Ändra `.scratch/issue-18/` eller `.team/issue-18/`, eller skriv i `.team/issue-18/feedback.md`, och kör `/ai-team:sprint issue-18`.

## Release

- CSV- och PDF-exporten räknar nu datum, månad och år i svensk tid. En resa strax efter midnatt får rätt dag, och vid nyår hamnar den i rätt års journal och summa.
- PDF utan angivet år ger innevarande år, även efter ett årsskifte utan omstart.
- En ny export kan därför skilja sig från en tidigare hämtad för resor nära midnatt.
- Sidan Milersättning räknar fortfarande i UTC och kan för resor nära nyår visa andra resor än exporten.
- API-imagen är ombyggd: hämta den och starta om API:t. Ingen databasändring.
