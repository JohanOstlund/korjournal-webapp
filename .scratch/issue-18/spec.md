# Exporten ska följa svensk tid och svenskt år

Issue: #18

## Problem Statement

Exporten (CSV och PDF) är underlaget till deklarationen, men den bestämmer datum, månad och år ur tiden i UTC. En resa som startar strax efter midnatt svensk tid får gårdagens datum, kan hamna i fel månadssumma och vid nyår i fel års journal. PDF utan angivet år tar dessutom det år då API:t startades.

## Solution

Exporten följer **resdatum** (se ordlistan): den kalenderdag i svensk tid då resan startade. Det styr årsurval, kolumnerna År och Datum, månadsgrupper, månadssummor och periodraden. PDF utan år ger innevarande år i svensk tid.

## User Stories

1. Som förare vill jag att en resa strax efter midnatt får det datum jag körde, så att journalen stämmer.
2. Som deklarant vill jag att en resa vid nyår hamnar i rätt års journal och summa, så att underlaget blir rätt.
3. Som deklarant vill jag att månadssummorna följer resdatum, så att de går att stämma av.
4. Som förare vill jag att det stämmer både sommar- och vintertid.
5. Som förare vill jag att PDF utan angivet år ger innevarande år, även efter ett årsskifte utan omstart.
6. Som deklarant vill jag få veta att en ny export kan skilja sig från en gammal, så att skillnaden inte förvånar.

## Acceptanskriterier

Alla tider nedan är starttider i svensk tid om inget annat står.

- **Nyår:** Given en resa 2025-01-01 00:30, when 2025 exporteras (CSV och PDF), then finns den med datum 2025-01-01 och, i CSV, År 2025. When 2024 exporteras, then finns den inte.
- **Nyårsafton:** Given en resa 2024-12-31 23:30, when 2024 exporteras, then finns den med datum 2024-12-31. When 2025 exporteras, then finns den inte.
- **Sommartid:** Given en resa 2025-07-01 00:30, then är datumet 2025-07-01. Given en resa 2025-06-30 23:30, then är datumet 2025-06-30.
- **Månadssumma:** Given en resa 2025-07-01 00:30 på 7 km och inga andra resor i juni eller juli, when PDF för 2025 hämtas, then är `Månadssumma 2025-07` 7,0 km (skrivs `7.0 km`), det finns ingen månadssumma för 2025-06 och totalsumman är oförändrad.
- **CSV utan år:** Given resorna 2024-12-31 23:30 och 2025-01-01 00:30, when CSV hämtas utan år, then finns båda, med År och datum 2024 / 2024-12-31 respektive 2025 / 2025-01-01.
- **Förvalt år:** Given att klockan är 2025-12-31 23:30 UTC (00:30 i Sverige), when PDF hämtas utan år, then gäller det 2026, utan att API:t startats om sedan 2025.
- **Ytterkant:** Given `year=1`, when exporten hämtas, then svarar CSV 200 med bara rubrikraden och PDF 404, som före ändringen.
- **Kalenderns slut:** Given en resa med start 9999-12-31 23:30 UTC, when CSV hämtas utan år, then svarar den 200 med datum 9999-12-31.
- De strikta xfail-testerna för svensk tid är borta och testerna gröna.

## Implementation Decisions

- Resdatum räknas i den fasta zonen `Europe/Stockholm`, utan inställning och utan nytt beroende.
- CSV och PDF använder samma omräkning för urval och för visade värden. Årsurvalet görs i databasfrågan med årets svenska gränser uttryckta i UTC.
- PDF:ens förvalda år räknas vid varje anrop. CSV utan år ger fortsatt alla år.
- `year=1` får inte börja ge 500: gränsen som hamnar före kalenderns början kläms till den tidigaste möjliga tiden. På samma sätt får en sparad tid sista timmen år 9999 behålla sitt datum. Ingen ny validering av `year` (#20).
- Lagring, API:ts JSON-svar och PDF-layouten ändras inte.
- README säger att exporten följer svensk tid och vad PDF utan år ger. Den felaktiga raden "PDF kräver year" tas bort.
- CHANGELOG under `Unreleased`: en rad i `Fixed`, och en i `Notes` om att exporter hämtade tidigare kan skilja sig från nya för resor nära midnatt. `Notes` säger också att sidan Milersättning fortfarande räknar i UTC och att API-imagen måste byggas om.
- Releasenivå: patch.

## Testing Decisions

- En söm: HTTP mot den riktiga API-processen. Resor skapas genom API:t och CSV och PDF-text läses, som befintliga exporttester.
- Testerna prövar datum, år, urval och summor, inte hur omräkningen är gjord.
- Förvalt år bevisas med en ställbar klocka i en extra API-process, bara i testkoden. API-processen i testerna går i UTC.
- Byggd API-image provas en gång för att visa att tidszonsdata finns.

## Antaganden att verifiera

- Alla sparade tider är UTC. Ingen data ändras. Resor som sparats med tidszon före rättningen som ligger under `Unreleased` i CHANGELOG (till exempel av en egen automation) kan ligga i lokal tid och förskjutas 1-2 timmar, så att en sen kvällsresa får nästa dag.
- Alla användare deklarerar i Sverige.

## Out of Scope

- Sidan Milersättning, som räknar årsurval och resdagar på UTC i webben. Efter sprinten kan den visa andra resor än exporten för resor nära nyår. Står i backloggen (medel).
- Validering av orimliga `year` och orimliga resedatum (#20).
- README och `IMPROVEMENTS.md` i övrigt (#23).

## Further Notes

Förutsättningen i issuet är uppfylld: testsviten från `team/issue-14` är mergad.
