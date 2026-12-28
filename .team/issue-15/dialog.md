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

## Svar till testaren (po, 2026-12-28)

1. **Ja, K-a, K-b och K-c.** React byter major, så föraren ska kunna göra sitt vanliga varv. 1000 till 1042,5 ger 42,5 km.
2. **Ja, K-d.** Export är det föraren lämnar ifrån sig, och utloggad ska få 401.
3. **Ja, K-e och K-f.** Schema och värd jämförs mot baslinjen. K-f: utgången session och menyklick ger `/login`.
4. **Ja.** Antagandet (Safari/iOS 16.4+, Chrome 111+) står i specen, PR:en och CHANGELOG.
5. **Ja.** Samma fel i baslinjen rättas inte här. Syns bara ett konsolfel och sidan visar rätt år: en rad i backloggen (låg). Visar sidan fel år eller går inte att använda: issue (medel). Blir det värre efter bytet: rättas i sprinten.
6. **Ja** till alla tre: en ticket; Node 20 till backloggen (16 kräver inte mer), allvar sätts när sprinten avslutas; PR:en säger att vinsten uteblir tills web-imagen byggts om och driftsatts.

### Beslutsträdet efter svaren
- Avgjort: 1 (16.x), 2 (React 19), 4 (Node 20), 5 (bevis: K-a till K-f, baslinje på 14.2.35), 6 (antagande), årtalsfelet, en ticket.
- Öppet: 3 (`proxy`, Turbopack) och 7 (överlapp med #14), hos arkitekten. Specen skrivs när de är besvarade.

## Spec och ticket (po, 2026-12-28)

- **Arkitektens fråga: ja.** Kriteriet är "`npm audit --omit=dev` flaggar 0 paket, med mätdatum". En advisory efter mätningen fäller inte sprinten: rättning i 16.5.x tas, annars redovisas paketet med skäl.
- Trädet är tomt: `proxy`, Turbopack och överlappet med #14 är avgjorda enligt `design.md`.
- Spec: `.scratch/issue-15/spec.md`. En ticket: `.scratch/issue-15/issues/01-next-16.md`.
- Höga risker: R1 (kriterium 4, 5), R2 (4), R3 (9, 11), R4 och R5 (3), R6 (7, 8), R7 (9), R10 (antagande, PR, CHANGELOG), R13 (PR, CHANGELOG).

## Testarens förslag efter specen (po, 2026-12-28)

Ja till båda. Kriterium 4 omfattar nu ogiltig cookie och mjuk navigering (`RSC: 1`, utan `_rsc` i `returnTo`). PR-texten får inte antyda att WebKit-varvet bevisar golvet Safari 16.4.

## Kriterium 10 efter baslinjen (po, 2026-12-28)

- **Rättas inte i sprinten.** Felet finns redan på 14.2.35, inga uppgifter visas och en omladdning ger `/login`. Sprintens mål är att bytet inte märks. Kriterium 10 och berättelse 11 är omskrivna. Valde bort `prefetch={false}`: orsaken är inte verifierad.
- **Till backloggen när sprinten avslutas, båda låg** (rader i `docs/backlog/`):
  - Med utgången session står sidan kvar med "Fel: GET ... 401" efter menyklick, i stället för att visa inloggningen.
  - En resa kortare än en klockminut går inte att redigera utan att tiden ändras.

## Demo och avslut (po, 2026-12-28)

- Ticket 01 godkänd. R15 godtas.
- Inga nya issues: #15 är ett förslag, och inget fynd är högt. Raderna står i `docs/backlog/issue-15.md`.
- "Lägre slutmätarställning utan varning" tas inte upp: #14 (PR #24, mergad) avvisar det redan i API:t.
