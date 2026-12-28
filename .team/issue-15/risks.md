# Risker, sprint issue-15

Ägare: tester. S = sannolikhet, K = konsekvens (L/M/H). Provet för sprinten är inte skrivet och baslinjen inte körd. Vald version: Next 16.5.3, React 19.3.1, `proxy.ts` i Node, Turbopack (`design.md`). Sömmen är godkänd: den byggda web-imagens HTTP-gränssnitt med riktigt API bakom, från HTTP och webbläsare.

## Vad provet från #13 täcker, och inte

Täcker: redirect för `/` och `/settings` (även annan `Host`), API-skrivning och PDF med HTTP, 401 på `me` och POST, `/_next/image` 404, PWA-filer 200, i Chromium: fel lösenord, inloggning, `/` och `/settings` laddar, utloggning, konsolfel, platshållaren utbytt.

Saknas:
- `/templates`, `/reseavdrag` och `/admin` öppnas aldrig.
- Inget skrivs genom gränssnittet, och PDF- och CSV-knapparna klickas aldrig.
- Navigering med menylänkarna (klientrouting) körs aldrig, inte heller med utgången session.
- Utloggad PDF-export (401) prövas inte.
- Med `X-Forwarded-Proto: https` kontrolleras värden i `Location`, inte schemat.
- Bara Chromium, och bara byggårets datum.
- `statiskt.js` är låst till 14.2.35 och låsfilens diff i #13: skrivs om.

## Risker

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | `proxy` (tidigare `middleware`, nu i Node) slutar gälla eller ändrar beteende: utloggad får sidan, eller inloggad hamnar i loop | M | H | **Test** `http`: utloggad, ogiltig cookie och inloggad mot alla fem sidorna (K-e); mjuk navigering utloggad (`RSC: 1`) ger 307 utan `_rsc` i `returnTo` |
| R2 | Redirecten får fel värd eller schema (`0.0.0.0:3000`, `http` bakom https) eller tappar `returnTo` | M | H | **Test** `http` med `Host`/`X-Forwarded-Proto`, jämfört mot baslinjen (K-e) |
| R3 | Rewriten `/api` tappar metod, kropp, query, cookie eller binära svar | L | H | **Test** `http`: #13:s fall plus utloggad PDF 401 (K-d) |
| R4 | Turbopack lägger platshållaren där `entrypoint.sh` inte byter den | L | H | **Test**: grep i hela `/app/.next` efter start, och inloggning i webbläsare. **Design**: arkitekten mätte bara `.html` och `.js` |
| R5 | Imagen bygger men startar inte (standalone, nya valfria beroenden) | L | H | **Test**: build, start, `/login` 200, `/_next/image` 404 |
| R6 | React 19 ändrar klientbeteendet: det går inte att registrera resor trots grönt bygge | L | H | **Test** `webb`: K-b och K-c genom gränssnittet, kontrollerat mot API:t |
| R7 | PDF/CSV-knappen (`window.open`) ger inget, eller ny flik utan session | L | H | **Test** `webb`: K-d |
| R8 | En sida som inte öppnas i provet kraschar eller ger hydreringsfel | M | M | **Test** `webb`: K-a, och K-f för utgången session |
| R9 | Årtalet förrenderas vid bygget (`/`, `/reseavdrag`): visning ett senare år ger hydreringsfel | H | M | **Test** `webb` med klockan satt till nästa år. Baslinjen noterar konsolfel och vilket år sidan visar. PO: samma fel rättas inte (rätt år men konsolfel: backlogg låg; fel år eller oanvändbar: issue medel), värre efter bytet rättas |
| R10 | 16 kräver Safari 16.4 eller Chrome/Edge/Firefox 111: en äldre enhet får en trasig app | L | H | **Accepterad** (PO, antagande i spec, PR och CHANGELOG). WebKit-varvet prövar bara dagens motor, inte golvet |
| R11 | Bygget skriver om `tsconfig.json`, eller typbygget faller | L | L | **Test**: CI-jobbet web och `cmp` av `tsconfig.json` |
| R12 | Gammal service worker eller öppen flik över versionsbytet | L | L | **Accepterad**: navigeringar går alltid till nätet, chunkar har hashade namn |
| R13 | Driftsatt image byts inte, så vinsten uteblir | M | H | **Accepterad** i sprinten: PR:en säger att webben måste byggas om och driftsättas |
| R14 | nginx-grinden eller PWA:n på iPhone beter sig annorlunda, vilket provet inte når | L | H | **Accepterad** i sprinten: människan kontrollerar efter driftsättning (spec, antaganden). `Host`/`X-Forwarded-Proto` i `http` täcker en del |

Säkerhetsbedömning av enskilda advisories ligger utanför repot. `npm audit` mäts av arkitekten.

## Bevisnivå

Engångsprov i `.team/issue-15/prov/`, byggt ur #13:s, mot den byggda imagen. Körs **först mot 14.2.35** (baslinje), sedan efter lyftet. Under 5 minuter.

- `statiskt` (skrivs om): versioner, `npm ci`, build, `tsconfig.json` orörd, audit flaggar inte `next` (kräver riktigt svar), CHANGELOG.
- `http`: #13:s fall plus R1, R2, R3 ovan.
- `webb` Chromium: alla sidor (direkt och via menyn), skrivflöde, PDF/CSV-knapp, utgången session, nästa år, service worker, konsolfel.
- `webb` WebKit: inloggning, alla sidor, ett skrivflöde. Ingen service worker.

Bygg inte i `/tmp` (delad RAM-disk) utan under `~/.cache`, och ta bort `-pw`-imagen efteråt.

Utanför: nginx-grinden, riktig iPhone/PWA, riktig Home Assistant (skrivflödet fyller i mätarställningen).

## Kriterier och exempel (godkända av PO)

- K-a. Inloggad öppnar `/`, `/templates`, `/reseavdrag`, `/settings`, `/admin`, direkt och via menyn: rätt rubrik eller innehåll, inga konsolfel.
- K-b. Regnr `PRV123`, start `1000`, "Starta resa", slut `1042,5`, "Avsluta resa": listan och API:t visar 42,5 km. "Redigera" syftet och spara: kvar efter omladdning. "Ta bort" och bekräfta: borta.
- K-c. Mall skapas på `/templates`, väljs på `/`: fälten fylls i. Inställningar sparas på `/settings` och finns kvar efter omladdning.
- K-d. "PDF" med år 2026 och `PRV123` ger `application/pdf` med regnumret. "CSV" ger filen. Utloggad `GET /api/exports/journal.pdf` ger 401.
- K-e. Utloggad på alla fem sidorna ger redirect till `/login` med `returnTo`, på anropad värd och med samma schema som i baslinjen.
- K-f. Cookien tas bort, klick på en menylänk: `/login`.

## Baslinje 14.2.35 (prov `a3513e6`)

R1-R8 gröna utom R8:s K-f: menyklick efter borttagen cookie ger inte `/login`, i båda webbläsarna och även på en 16-kopia (troligen förhämtade sidor i klientcachen, inte verifierat). R9: rätt år, konsolfel före och efter. Nytt, lågt: en resa kortare än en klockminut går inte att spara om utan att ändra tiden.

## Efter ticket 01 (`2138ff1`)

Provet 71/0. R1-R9 och R11 täckta enligt tabellen; R4, R5: ingen platshållare kvar, imagen startar och kör som `nextjs`. R9: samma år som före, färre konsolfel. R10, R12-R14 accepterade som förut.

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| R15 | `proxy` i 16 kapar kroppar över 10 MB på väg genom `/api` (422 i stället för 200) | L | L | **Accepterad**: appen skickar bara små kroppar, och utifrån går `/api` förbi Next |

Fanns före bytet, inte rättat här: en resa kan avslutas med lägre slutmätarställning än start utan varning (kortet visar "100.5 → 90", sträckan "–"), lika på 14.2.35 och 16.
