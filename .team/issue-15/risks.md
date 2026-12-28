# Risker, sprint issue-15

Ägare: tester. S = sannolikhet, K = konsekvens (L/M/H). Inget är mätt ännu. Uppgifter om Next 15/16 och React 19 nedan är ur minnet tills arkitekten eller baslinjen bekräftat dem.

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

| # | Risk | S | K | Hantering (förslag) |
|---|---|---|---|---|
| R1 | Middleware slutar gälla eller ändrar beteende (i 16 heter den `proxy` och kör i Node): utloggad får sidan, eller inloggad hamnar i loop | M | H | HTTP: utloggad och inloggad mot alla fem skyddade sidor |
| R2 | Redirecten får fel värd eller schema (`0.0.0.0:3000`, `http` bakom https) eller tappar `returnTo` | M | H | HTTP med `Host`/`X-Forwarded-Proto`, jämfört mot baslinjen |
| R3 | Rewriten `/api` tappar metod, kropp, query, cookie eller binära svar | L | H | HTTP-fallen från #13 plus utloggad PDF 401 |
| R4 | Ny bundlare (Turbopack i 16) lägger platshållaren där `entrypoint.sh` inte byter den | M | H | grep i hela `/app/.next` efter start, och inloggning i webbläsare |
| R5 | Imagen bygger men startar inte (standalone-layout, Node-version, nytt beroende för bildbibliotek) | L | H | Prov: build och start |
| R6 | React 19 ändrar klientbeteendet: fält, mallval, decimalkomma, redigering, dialoger. Bygget är grönt men det går inte att registrera resor | L | H | Webbläsare: skrivflöde genom gränssnittet, kontrollerat mot API:t |
| R7 | PDF/CSV-knappen (`window.open`) ger inget, eller ny flik utan session | L | H | Webbläsare: klicka, kontrollera svaret i den nya fliken |
| R8 | En sida som inte öppnas i provet kraschar eller ger hydreringsfel | M | M | Öppna alla sidor direkt och via menyn, inga konsolfel eller `pageerror` |
| R9 | Årtalet förrenderas vid bygget (`/` och `/reseavdrag`): visning ett senare år ger hydreringsfel. Finns sannolikt redan i dag, och React 19 kan hantera det annorlunda | H | M | Webbläsare med klockan satt till nästa år, före och efter |
| R10 | 16 kräver nyare webbläsare (Safari 16.4) än 14: en äldre iPhone får en trasig app | L | H | Antagande hos PO, plus WebKit-varv |
| R11 | Typbygget faller på `@types/react` 19, eller Next skriver om `tsconfig.json`/`next-env.d.ts` vid bygget utan att det committas | M | L | CI-jobbet web, `git status` efter bygget |
| R12 | Gammal service worker eller öppen flik över versionsbytet | L | L | Accepteras: navigeringar går alltid till nätet, chunkar har hashade namn |
| R13 | Driftsatt image byts inte, så vinsten uteblir | M | H | PR:en säger att webben måste byggas om och driftsättas |

Säkerhetsbedömning av enskilda advisories ligger utanför repot. `npm audit` mäts av arkitekten.

## Bevisnivå (förslag)

Engångsprov i `.team/issue-15/prov/`, byggt ur #13:s, mot den byggda imagen. Körs **först mot 14.2.35** (baslinje), sedan efter lyftet. Under 5 minuter.

- `statiskt`: versioner, `npm ci`, build, audit flaggar inte `next` (kräver riktigt svar), CHANGELOG.
- `http`: #13:s fall plus R1, R2, R3 ovan.
- `webb` Chromium: alla sidor (direkt och via menyn), skrivflöde, PDF/CSV-knapp, utgången session, nästa år, service worker, konsolfel.
- `webb` WebKit: inloggning, alla sidor, ett skrivflöde. Ingen service worker.

Utanför: nginx-grinden, riktig iPhone/PWA, riktig Home Assistant (skrivflödet fyller i mätarställningen).

## Föreslagna kriterier och exempel

- K-a. Inloggad öppnar `/`, `/templates`, `/reseavdrag`, `/settings`, `/admin`, direkt och via menyn: rätt rubrik eller innehåll, inga konsolfel.
- K-b. Regnr `PRV123`, start `1000`, "Starta resa", slut `1042,5`, "Avsluta resa": listan och API:t visar 42,5 km. "Redigera" syftet och spara: kvar efter omladdning. "Ta bort" och bekräfta: borta.
- K-c. Mall skapas på `/templates`, väljs på `/`: fälten fylls i. Inställningar sparas på `/settings` och finns kvar efter omladdning.
- K-d. "PDF" med år 2026 och `PRV123` ger `application/pdf` med regnumret. "CSV" ger filen. Utloggad `GET /api/exports/journal.pdf` ger 401.
- K-e. Utloggad på alla fem sidorna ger redirect till `/login` med `returnTo`, på anropad värd och med samma schema som i baslinjen.
- K-f. Cookien tas bort, klick på en menylänk: `/login`.
