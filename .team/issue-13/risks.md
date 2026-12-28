# Risker, sprint issue-13

Ägare: tester. S = sannolikhet, K = konsekvens (L/M/H). Status: ticket 01 testad på 9761810, inga defekter.

## Mätt före ändringen (next 14.2.10)

- Rewrite-målet för `/api` **bakas in vid bygget** (`routes-manifest.json` och `server.js` i imagen: `http://korjournal-api:8080`). `INTERNAL_API_URL` vid körning ändrar bara middleware, som läser den vid körning (med reserven `host.docker.internal:8080`). Ett prov måste därför nå API:t under namnet `korjournal-api`, och båda vägarna måste bevisas var för sig.
- `__NEXT_PUBLIC_API_URL__` ligger i `.next/server` (js, html) och byts av `entrypoint.sh` vid start.
- Standalone-imagen innehåller inte `sharp`.
- `next@14.2.35` är inte märkt `deprecated`. Dess `@next/swc-*` är 14.2.33: det är väntat i låsfilen.
- `npm audit --omit=dev` efter 14.2.35 (lockfil i temp): 4 paket kvar (next critical, postcss, nanoid, source-map-js high). `next` har kvar advisories som bara rättas i 15/16.

## Risker

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | Middleware beter sig annorlunda efter patcharna: utloggad får sidan, eller inloggad kastas till `/login` (loop) | L | H | Prov: utloggad och inloggad mot `/` och `/settings` |
| R2 | Redirecten pekar på fel värd (`0.0.0.0:3000`, containernamn) eller tappar `returnTo` | M | H | Prov: följ `Location` mot anropad värd, även med `Host`/`X-Forwarded-Proto` som nginx sätter |
| R3 | Rewriten `/api/*` tappar metod, kropp, query eller `Set-Cookie`, eller förstör binära svar (PDF) | L | H | Prov: POST inloggning, GET med query, PUT/DELETE, PDF-export, utloggning |
| R4 | `entrypoint.sh` missar platshållaren i ny byggstruktur: klienten anropar `__NEXT_PUBLIC_API_URL__/...` och inloggning fungerar inte, trots grön CI (CI bygger med `/api`, inte imagens väg) | L | H | Prov: ingen platshållare kvar i `/app/.next` efter start, och inloggning i riktig webbläsare |
| R5 | Imagen bygger men startar inte, eller `entrypoint.sh` får inte skriva som `nextjs` | L | H | Prov: starta imagen, vänta på 200 på `/login`, läs loggen efter fel |
| R6 | Service worker: `/sw.js`, manifest eller ikoner kräver inloggning, eller gammal cache blandar gamla och nya chunkar efter driftsättning | L | M | Prov: 200 utloggad, workern registreras. Navigeringar går alltid till nätet och chunkar har hashade namn, så gammal cache accepteras |
| R7 | Låsfilen får mer än `next` uppdaterat, eller saknar plattformsbinärer (musl) | M | M | Granska diffen: bara `next`, `@next/env`, `@next/swc-*` (och det PO beslutar ur F1). React oförändrat. `docker build` och `npm ci` |
| R8 | "Klart när" tolkas som att audit blir ren. Det går inte på 14.x | H | M | PR:en listar kvarvarande advisories per paket med skäl. Se F1, F2 |
| R9 | Issuet mergas men driftsatt image byts inte, så säkerhetsvinsten uteblir | M | H | PR:en säger att webben måste byggas om och driftsättas |

Säkerhetsbedömningen av kvarvarande och nuvarande advisories för just den här appen ligger utanför repot.

## Bevisnivå (förslag)

Repot har inga webbtester och får inga i den här sprinten. Ett engångsprov i `.team/issue-13/prov/`, mot den **byggda imagen**:

1. Skript som bygger `web` och `api`, skapar ett eget dockernät, startar API:t (SQLite, engångslösenord, nätalias `korjournal-api`) och webben med `NEXT_PUBLIC_API_URL=/api`. Inga publicerade portar, allt städas i `trap`.
2. HTTP-fall (R1, R2, R3, R5, R6).
3. Ett webbläsarflöde i Chromium (lokala playwright-imagen): utloggad `/` och `/settings` till `/login`, logga in, resor och inställningar laddar via samma origin, service workern registrerad, inga konsolfel, logga ut (R4). Webbläsaren delar webbcontainerns nätrymd så att `localhost` är secure context.

Körs först mot 14.2.10 (baslinje, ska vara grönt utom det som ändringen gäller) och sedan mot 14.2.35. Skillnad i svarskoder och headers mellan körningarna granskas. Under 5 minuter.

Utanför provet: den riktiga nginx-grinden och iPhone-PWA:n. Grinden går direkt till API:t för `/api/` och berörs inte av rewriten.

## Täckning (`prov/kor.sh`, ticket 01)

R1, R2, R3: `http`. R4, R6: `webb` och platshållarkontrollen. R5: `http` (start). R7: `statiskt`. R8: PR-texten, kontrolleras för hand. R9: PR-texten. Inte täckt: nginx-grinden, iPhone-PWA:n, gammal service worker-cache över ett versionsbyte.

## Efter ticket 01

- `prov/kor.sh`: 43 kontroller, 0 röda. CI-jobbet `api` grönt.
- Differens 14.2.10 mot 14.2.35, 117 anrop: skillnader bara på `/_next/image` (väntat, 404) och en `Cache-Control` på en 404-sida. Cookieflaggor lika, `Secure` följer `X-Forwarded-Proto`. CSV med åäö identisk med API:ts eget svar.
- Kvar oprövat: nginx-grinden, iPhone-PWA:n, gammal service worker-cache över versionsbytet (accepterad).

## Frågor

F1 och F2 är avgjorda enligt förslagen (se spec och `dialog.md`).
