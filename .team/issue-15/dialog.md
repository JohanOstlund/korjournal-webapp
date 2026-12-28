# Dialog issue-15

## Grillning runda 1 (po, 2026-12-28)

**Problem.** Den som driftar körjournalen kan inte få säkerhetsrättelser till webben på 14.x. Bättre när: webben går på en linje som fortsätter få rättelser, och föraren märker ingen skillnad. Förutsättningen (#13 mergad, PR #16) är uppfylld.

### Beslutsträd
1. Målversion (avgjord)
   - 2. React 18 eller 19
     - 3. Vilka kodändringar: `middleware` eller `proxy`, Turbopack eller webpack
       - 5. Bevis: baslinje, prov mot byggd image (nästa runda)
   - 4. Node-version
   - 6. Vem stänger ute äldre webbläsare (antagande)
7. Överlapp med #14 (arkitekten utreder)

### Avgjort av PO
- **F1. Målversion: 16.x, senaste stabila (16.5.3 den 2026-12-28), låst exakt.** Enligt https://nextjs.org/support-policy får 15 säkerhetsrättelser bara till och med 2027-01-31, alltså en månad till. 15.5 löser därför inte problemet, och har dessutom kvar `postcss` 8.4.31.
- **F2. React 19** (`react`, `react-dom`, `@types/*`), exakt låst för körberoendena. 15 och senare anger 19 som minsta version för App Router. Appen är klientkomponenter utan `params`, `cookies()` eller `headers()` i sidorna, så kodändringarna väntas bli små.
- **F4. Node står kvar på 20.** 16 kräver 20.9 eller senare. Node 20 slutade få rättelser 2026-04-30 (nodejs/Release), men är ett eget byte: förslag till backloggen vid sprintens slut.
- **F8. Omfattning.** Inga nya funktioner, ingen lint, ingen React Compiler, inga `overrides`. README:s rad "Next.js 14 + React 18" och CHANGELOG uppdateras. `/_next/image` förblir 404.
- **Ryms i en sprint: ja.** En ticket (hela bytet, det går inte att dela så att varje del går att demonstrera), högst två.

### Till arkitekten (rekommendation, du bestämmer)
- **F3.** Byt `middleware.ts` till `proxy.ts`: det gamla namnet är avvecklat i 16. `proxy` kör i Node, inte Edge.
- **F5.** Behåll Turbopack, som är förval i 16. `--webpack` bara om provet visar ett hinder.

### Till testaren (rekommendation, du bestämmer)
- **F6.** Utgå från `.team/issue-13/prov/kor.sh`, med baslinje på 14.2.35 före bytet. Lägg till ett kort varv genom alla sidor i Chromium utan konsolfel, eftersom React byter major.

### Antaganden att verifiera
- Förarnas webbläsare är minst Safari/iOS 16.4 eller Chrome 111. Det är 16:s golv. Äldre enheter kan sluta fungera.
- Node-bytet får vänta till en egen körning.
- Du släpper och driftsätter själv. Grinden och iPhone-appen på hemskärmen kontrolleras efter driftsättning.
