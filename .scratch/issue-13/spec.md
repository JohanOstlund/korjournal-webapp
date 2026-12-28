# Spec: Uppgradera Next.js till senaste 14.2.x (issue #13)

Status: klar

## Problem Statement

Webben bygger på Next.js 14.2.10. npm varnar för att versionen har kända säkerhetshål. Den som driftar körjournalen vill inte köra en webb med hål som redan är rättade i samma major-version.

## Solution

Webben byggs med Next.js 14.2.35 och beter sig som förut. Det som ändå står kvar i `npm audit` redovisas öppet i PR:en, så att den som driftar vet att uppgraderingen inte löser allt.

## User Stories

1. Som driftansvarig vill jag köra den senaste 14.2.x, så att de hål som är rättade i 14 är stängda.
2. Som driftansvarig vill jag att `npm ci` inte längre varnar för `next`, så att en ny varning syns.
3. Som driftansvarig vill jag veta vilka fynd som står kvar och varför, så att jag kan besluta om 15 eller 16.
4. Som driftansvarig vill jag att funktioner i Next som appen inte använder är avstängda, så att de inte ligger öppna i onödan.
5. Som förare vill jag logga in och använda resor, mallar och inställningar som förut, så att uppgraderingen inte märks.
6. Som utloggad besökare ska jag hamna på inloggningen, så att appens sidor inte visas för mig.

## Implementation Decisions

- `next` låses exakt till 14.2.35. React, Node och övriga direkta beroenden ändras inte. Låsfilen genereras med npm, inte för hand.
- `npm audit fix` utan `--force` körs efteråt. Bara låsfilen ändras (`nanoid`, `source-map-js`). Inga `overrides`: `postcss` är exakt låst av `next`.
- Bildoptimeringen stängs av (`images: { unoptimized: true }`). Appen använder den inte.
- CHANGELOG får en ny `## [Unreleased]` överst. Releasen och driftsättningen är människans.
- Middleware, rewriten `/api`, inloggningssidan, Dockerfile, entrypoint och API:t ändras inte.
- "`npm audit` genomgången" betyder att varje paket som står kvar finns i PR:en med skäl. Det betyder inte en ren audit, som inte går att få på 14.x.
- "`npm ci` varnar inte" betyder att ingen rad `npm warn deprecated next@` skrivs.

## Testing Decisions

- Repot har inga webbtester, och sprinten lägger inte till några eller nya beroenden. Beviset är ett engångsprov.
- En söm: den byggda web-imagens HTTP-gränssnitt, med API-imagen bakom. Bara yttre beteende kontrolleras.
- Provet har HTTP-fall och ett inloggningsflöde i Chromium, och tar under 5 minuter. Det körs före ändringen som baslinje och efter.
- Repots CI-jobb `api` och `web` körs i sin helhet.

## Acceptanskriterier

1. **Version.** Given branchen, when man läser `package.json` och låsfilen, then `next` är `14.2.35` och `react` fortfarande `18.3.1`.
2. **Installation.** Given en ren katalog, when `npm ci` körs, then ingen rad börjar med `npm warn deprecated next@`.
3. **Audit.** Given den nya låsfilen, when `npm audit --omit=dev` körs, then `nanoid` och `source-map-js` flaggas inte, och varje flaggat paket (2026-12-28: `next` och `postcss`) står i PR-texten med skäl, till exempel "`postcss` 8.4.31 är exakt låst av `next`".
4. **Utloggad.** Given ingen session, when man öppnar `/` eller `/settings`, then svaret är en redirect till `/login?returnTo=%2F` respektive `/login?returnTo=%2Fsettings` på samma värd som man anropade.
5. **Inloggning.** Given användaren `admin` med rätt lösenord, when man loggar in på `/login`, then man hamnar på `/` och sidan hämtar sina data via `/api` på samma origin. Även `/settings` laddar. (`returnTo` används inte efter inloggning i dag och ändras inte.)
6. **Fel lösenord.** Given `admin` med fel lösenord, when man loggar in, then man är kvar på `/login` och ser "Fel användarnamn eller lösenord".
7. **Utloggning.** Given en inloggad användare, when man loggar ut och öppnar `/settings`, then man hamnar på `/login`.
8. **API genom webben.** Given en inloggad användare, when man skapar, ändrar och tar bort en resa och exporterar PDF genom `/api`, then svaren är desamma som före uppgraderingen och PDF:en går att öppna. Utloggad ger `/api/auth/me` 401, inte en redirect.
9. **Bildoptimering.** Given den byggda imagen, when man anropar `/_next/image?url=%2Ficons%2Ficon-192.png&w=64&q=75`, then svaret är 404, medan `/icons/icon-192.png` ger 200.
10. **Image och CI.** Given branchen, when web-imagen byggs och startas med `NEXT_PUBLIC_API_URL=/api`, then `/login` ger 200 utan `__NEXT_PUBLIC_API_URL__` i sidan, och CI-jobben är gröna.
11. **Changelog.** Given CHANGELOG, then den har en rad om uppgraderingen under `## [Unreleased]` överst.

## Antaganden att verifiera

- Du vill stanna på 14.x, som issuet säger, trots att `npm audit` fortfarande flaggar `next` som kritisk. Resten kräver 15.x eller 16 och föreslås som eget issue.
- Att stänga av den oanvända bildoptimeringen och lyfta `nanoid` och `source-map-js` i låsfilen ryms i uppdraget.
- Du släpper och driftsätter själv. Säkerhetsvinsten kommer först när web-imagen är utbytt.
- Inloggningen genom nginx-grinden och i iPhone-appen på hemskärmen fungerar som förut. Det är inte provat: kontrollera efter driftsättningen.

## Out of Scope

- Uppgradering till Next 15 eller 16 och React 19.
- Ändringar i nginx-grinden eller annan driftkonfiguration.
- Testsvit för API:t (#14).
- Att `returnTo` ska följas efter inloggning.
