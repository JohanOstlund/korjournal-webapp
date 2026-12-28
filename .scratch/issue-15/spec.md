# Spec: Uppgradera Next.js till en underhållen major-version (issue #15)

Status: ready-for-agent

## Problem Statement

Webben går på Next.js 14.2.35, den sista 14.2.x. `npm audit --omit=dev` flaggar `next` och `postcss`, och rättelserna finns inte i 14.x. Den som driftar körjournalen kan alltså inte få säkerhetsrättelser till webben utan att byta major-version.

## Solution

Webben byggs med Next.js 16, som får säkerhetsrättelser, och `npm audit --omit=dev` flaggar ingenting. Förare märker ingen skillnad. Den som driftar får veta vilka webbläsare som nu krävs, och att bytet gäller först när web-imagen byggts om och driftsatts.

## User Stories

1. Som driftansvarig vill jag att webben går på en major-version som får säkerhetsrättelser, så att nästa rättelse bara är ett litet lyft.
2. Som driftansvarig vill jag att `npm audit --omit=dev` är ren, så att ett nytt fynd syns.
3. Som driftansvarig vill jag veta att web-imagen måste byggas om och driftsättas, så att jag inte tror att hålen är stängda innan de är det.
4. Som driftansvarig vill jag veta vilka webbläsare som nu krävs, så att jag kan varna en förare med en gammal telefon.
5. Som förare vill jag logga in och ut som förut, och se ett tydligt fel vid fel lösenord.
6. Som förare vill jag starta, avsluta, redigera och ta bort resor som förut.
7. Som förare vill jag skapa mallar och använda dem när jag startar en resa.
8. Som förare vill jag spara mina inställningar och hitta dem kvar.
9. Som förare vill jag exportera min körjournal som PDF och CSV.
10. Som förare vill jag byta sida i menyn utan att något går sönder.
11. Som förare med utgången session ska inga uppgifter visas för mig, och jag ska komma till inloggningen när sidan laddas om.
12. Som förare vill jag kunna använda appen från hemskärmen som förut.
13. Som administratör vill jag att adminsidan fungerar som förut.
14. Som utloggad besökare ska jag inte se någon av appens sidor eller kunna hämta data.

## Implementation Decisions

- `next` 16.5.3 låst exakt. En nyare 16.5.x vid bygget tas bara om den är en rättning. 15.5 valdes bort: dess säkerhetsrättelser upphör 2027-01-31 och `postcss` står kvar.
- `react` och `react-dom` 19.3.1, exakt låsta, med typer för React 19. TypeScript 5 och Node 20 står kvar.
- Inloggningsspärren byter till det namn 16 använder (`proxy`) och kör därmed i Node. Vilka vägar som är publika och hur sessionen kontrolleras ändras inte.
- Turbopack, förval i 16, används.
- De ändringar 16 själv gör i typkonfigurationen committas, så att ett bygge inte ändrar arbetskatalogen.
- Bildoptimeringen förblir avstängd. Rewriten `/api`, entrypoint, Dockerfile, CI och API:t ändras inte.
- README:s rad om frontendens versioner uppdateras. I CHANGELOG, under `## [Unreleased]`, skrivs raden om 14.2.35 om (den versionen släpptes aldrig) så att den gäller 16 och React 19, och webbläsarkravet och ombyggnaden nämns. Den parallella sprinten #14 ändrar samma fil: punkten om bildoptimeringen rörs inte.
- PR-texten säger: web-imagen måste byggas om och driftsättas, webbläsarkravet, och audit-resultatet med mätdatum.

## Testing Decisions

- En söm: den byggda web-imagens HTTP-gränssnitt med API-imagen bakom, anropat med HTTP och från en webbläsare. Bara yttre beteende kontrolleras.
- Engångsprov, byggt ur provet för #13. Inga nya testberoenden i repot.
- Baslinjen körs mot 14.2.35 före bytet. Schema och värd i redirects, och allt som avviker, jämförs mot den.
- Skrivflöde genom gränssnittet, kontrollerat mot API:t, i Chromium. Ett kortare varv i WebKit; det bevisar inte golvet Safari 16.4, och PR-texten får inte antyda det.
- Repots CI-jobb `api` och `web` körs i sin helhet.

## Acceptanskriterier

1. **Version.** Given branchen, when man läser `package.json` och låsfilen, then `next` är `16.5.3` (eller en senare 16.5-rättning), `react` och `react-dom` `19.3.1`.
2. **Audit.** Given den nya låsfilen, when `npm audit --omit=dev` körs, then 0 paket flaggas, och PR:en anger resultatet med datum (2026-12-28: `found 0 vulnerabilities`). Ett svar från audit-tjänsten krävs, ett nätfel räknas inte. En advisory som publiceras efter mätningen fäller inte sprinten: finns rättningen i en 16.5.x tas den, annars redovisas paketet i PR:en med skäl.
3. **Bygge och image.** Given branchen, when CI-jobben körs och web-imagen byggs och startas med `NEXT_PUBLIC_API_URL=/api`, then jobben är gröna, `/login` ger 200, ingen `__NEXT_PUBLIC_API_URL__` finns kvar i den byggda appen, och bygget ändrar ingen spårad fil.
4. **Utloggad (K-e).** Given ingen session, when man öppnar `/`, `/templates`, `/reseavdrag`, `/settings` eller `/admin`, then svaret är en redirect till `/login` med `returnTo` (till exempel `/login?returnTo=%2Fsettings`), på den anropade värden och med samma schema som i baslinjen, även bakom `Host` och `X-Forwarded-Proto: https`. Det gäller också en ogiltig sessionscookie och mjuk navigering (anrop med headern `RSC: 1`): redirect till `/login`, utan `_rsc` i `returnTo`.
5. **Inloggning.** Given `admin` med rätt lösenord, when man loggar in, then man hamnar på `/` utan redirect-loop. Med fel lösenord står man kvar och ser "Fel användarnamn eller lösenord". Efter "Logga ut" ger `/settings` inloggningen.
6. **Alla sidor (K-a).** Given inloggad, when man öppnar `/`, `/templates`, `/reseavdrag`, `/settings` och `/admin`, både direkt och via menyn, then sidans innehåll visas utan konsolfel eller sidfel.
7. **Resa (K-b).** Given inloggad, when man anger regnr `PRV123` och start `1000`, väljer "Starta resa", anger slut `1042,5` och väljer "Avsluta resa", then listan och API:t visar 42,5 km. Ett ändrat syfte via "Redigera" finns kvar efter omladdning. Efter "Ta bort" och bekräftelse är resan borta.
8. **Mall och inställningar (K-c).** Given en mall "Kundbesök" skapad på `/templates`, when den väljs på `/`, then fälten fylls i med mallens värden. Given entiteten `sensor.prov_odometer` sparad på `/settings`, when sidan laddas om, then den står kvar.
9. **Export (K-d).** Given en resa för `PRV123` år 2026, when man klickar "PDF", then svaret är `application/pdf` med regnumret; "CSV" ger filen med resan. Utloggad ger `GET /api/exports/journal.pdf` 401.
10. **Utgången session (K-f).** Given en inloggad sida där sessionscookien tas bort, when man klickar en menylänk, till exempel "Mallar", then visas inga resor eller uppgifter, och en omladdning ger `/login`. Att sidan först står kvar med "Fel: GET /templates 401" är samma som på 14.2.35 och godtas.
11. **API genom webben.** Given inloggad, when man skapar, ändrar och tar bort via `/api`, then svaren är som i baslinjen. Utloggad ger `/api/auth/me` 401, inte en redirect.
12. **Oförändrat i övrigt.** `/_next/image` ger 404. `/sw.js`, manifest och ikoner ger 200 utloggad.
13. **Dokument.** README säger Next.js 16 och React 19. CHANGELOG har raden, webbläsarkravet och att web-imagen måste byggas om.

## Antaganden att verifiera

- Alla förare har minst Safari/iOS 16.4 eller Chrome/Edge/Firefox 111. Det är golvet i 16. En äldre enhet kan sluta fungera, och det är inte provat på riktiga gamla enheter.
- Att React lyfts till 19 ryms i uppdraget.
- Node 20, som inte längre får rättelser, får bytas i en egen körning.
- Du släpper och driftsätter själv. Säkerhetsvinsten kommer först när web-imagen är utbytt.
- Inloggningen genom nginx-grinden och i iPhone-appen på hemskärmen fungerar som förut. Det är inte provat: kontrollera efter driftsättningen.
- Ifyllnad av mätarställning från Home Assistant fungerar som förut. Provet anropar ingen riktig Home Assistant.

## Out of Scope

- Byte av Node-version.
- Nya funktioner, lint, React Compiler, `overrides`.
- Ändringar i API:t, nginx-grinden eller annan driftkonfiguration.
- Testsvit (#14).
- Att ett menyklick med utgången session direkt ska leda till inloggningen. Det gör det inte i dag heller.
- Årtalet som förrenderas vid bygget, om baslinjen visar samma fel som 16.

## Further Notes

- Årtalet på `/` och `/reseavdrag`: provet kör med klockan satt till nästa år, före och efter, och noterar vad sidan visar. Samma som i baslinjen: bara konsolfel men rätt år ger en rad i backloggen; fel år eller obrukbar sida ger ett issue. Sämre efter bytet: rättas i sprinten.
- Gammal service worker eller öppen flik över versionsbytet accepteras som risk.
- Till förslaget om Node: 16.5.3 på `node:24-alpine` gav 30 av 30 i provet från #13. Bytet rör Dockerfile, CI och `@types/node`.
