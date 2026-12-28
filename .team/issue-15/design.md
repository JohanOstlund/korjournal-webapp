# Design issue-15: Next.js 16.5.3 och React 19

Mätt 2026-12-28 med npm-registret, Next.js supportpolicy och migreringsguider (15 och 16), samt provbyggen på kopior av `web/`. `docs/backlog/` finns inte, så inga äldre fynd berörs.

## Valet: 16.x

| | 15.5.31 | 16.5.3 (**vald**) |
|---|---|---|
| Säkerhetsrättelser | till och med **2027-01-31** (redan förlängt) | Active LTS, enligt endoflife.date till 2027-10-22 |
| `npm audit --omit=dev` | 2 flaggade: `postcss` (hög) och `next` (måttlig, bara via `postcss`). Kriteriet "flaggar inte `next`" faller | **0** |
| `postcss` (exakt låst av `next`) | 8.4.31 | 8.5.23 |
| Node | 18.18 eller 20+ | 20.9+ (`node:20-alpine` ger 20.20.2) |
| Kodändringar som krävs | inga | inga för bygget, se listan nedan |
| Bygge och provet från #13 (`http webb`) mot imagen | 30 av 30 | 30 av 30 |
| Webbläsargolv | lägre | Chrome/Edge/Firefox 111, Safari 16.4 |

15 kostar lika mycket kod och köper en månad. 16 med `middleware.ts` kvar bygger också, med varning.

## Ändringen

1. **`web/package.json`, `web/package-lock.json`**: `next` 16.5.3, `react` och `react-dom` 19.3.1, exakt som i dag. `@types/react` `^19.3.4`. Generera i `node:20-alpine`:
   `npm i --save-exact next@16.5.3 react@19.3.1 react-dom@19.3.1 && npm i -D @types/react@^19.3.4`.
   TypeScript stannar på 5.x (låst till 5.9.3) och `@types/node` på 20. Finns en nyare 16.5.x vid bygget: ta den bara om den är en rättning.
2. **`web/middleware.ts` → `web/proxy.ts`** med `git mv`; funktionen heter `proxy`. Logik, `PUBLIC_PATHS` och `matcher` oförändrade. Kommentaren "middleware kör på Edge" blir fel: `proxy` kör i Node. Rätta den och ordet middleware i övriga kommentarer.
3. **`web/tsconfig.json`**: `"jsx": "react-jsx"` och `".next/dev/types/**/*.ts"` sist i `include`. Utan dem skriver Next om hela filen vid varje bygge. Med just de två ändringarna lät bygget filen vara (provat).
4. **`README.md` rad 33**: `Next.js 16 + React 19`.
5. **`CHANGELOG.md`**: se överlappet nedan.

Oförändrat, och varför:

- **Sidorna i `web/app/`**: allt utom `layout.tsx` är klientkod. Inga `params`, `searchParams`, `cookies()`, `headers()`, `forwardRef`, `useRef` eller `next/image`, så de asynkrona API:erna och React 19:s borttagningar berör inget. Typbygget är grönt.
- **`next.config.js`**: `output: standalone`, rewriten och `images.unoptimized` gäller som förut. Turbopack är förval; ingen webpack-konfiguration finns, så `--webpack` behövs inte.
- **`entrypoint.sh`**: Turbopack lägger platshållaren i 6 `.html` och 21 `.js`, inga andra filtyper. Skriptet byter alla; ingen kvar i `/app/.next` efter start.
- **`Dockerfile`, `ci.yml`**: Node 20 räcker, och PO har lagt Node-bytet utanför. Som underlag till det: samma ändring på `node:24-alpine` var också 30 av 30.

## Beteende att känna till

- Utloggad mjuk navigering (RSC-anrop, även prefetch per segment) ger 307 till `/login?returnTo=%2Fsettings`, utan `_rsc` i `returnTo`.
- API:t nere: sidan ger 307 till `/login`, som koden avser.
- `INTERNAL_API_URL` läses av `proxy` vid körning. Rewrite-målet bakas fortfarande in vid bygget (`http://korjournal-api:8080`).
- `next` 16 drar in `sharp` (valfritt) och `@next/safe-image-optimization` (vanligt beroende, bara i låsfilen och bygget). `sharp` med libvips följer med in i imagen via standalone, ca 46 MB, men används inte: bildoptimeringen är avstängd och `/_next/image` ger 404. Accepterat; `outputFileTracingExcludes` skulle kunna ta bort det men är en extra inställning att underhålla. En framtida `npm audit`-varning för `sharp` gäller alltså kod som ligger i imagen men inte nås genom webben.

## Söm

En, samma som i #13: **den byggda web-imagens HTTP-gränssnitt på port 3000** med API-imagen bakom, från HTTP och från en webbläsare. Den täcker proxy, rewrite, platshållarbyte, standalone och React 19. Inga nya testberoenden i `web/`. Utgå från `.team/issue-13/prov/`: `http` och `webb` gick mot 16 utan ändring; `statiskt.js` är låst till 14.2.35 och måste skrivas om.

## Överlapp med #14 (`team/issue-14`)

| Fil | Hos dem | Hos oss | Hantering |
|---|---|---|---|
| `CHANGELOG.md` | nytt `### Fixed` mellan `Security` och `Notes` i `[Unreleased]` | första punkten under `Security` skrivs om (14.2.35 är aldrig släppt, och "flaggar fortfarande" blir osant), ny rad sist i `Notes` | rör inte punkten om bildoptimeringen: den håller isär ändringarna. Simulerad sammanslagning gav ingen konflikt |
| `README.md` | rad 161 och framåt | rad 33 | ingen konflikt (simulerad) |
| `.github/workflows/ci.yml`, `.gitignore` | ändras | rörs inte | ingen |

De rör inte `web/`. Ordningen för merge spelar ingen roll. Mergas #14 först kör jobbet `api` även `python -m pytest` på vår PR; då gäller deras kommando `scripts/test-api.sh`. Ändras deras `CHANGELOG.md` i samma stycke löser den som mergar sist det.

## Uppdelning

Ryms i en sprint: **en ticket**, hela bytet. `next` 16, React 19, `proxy` och `tsconfig` kan byggas var för sig, men ingen del ger användaren något ensam och alla kräver samma prov. Baslinjen är testarens och görs före.

Ingen ADR: valet är lätt att förklara ur supportpolicyn och påverkar bara `web/`.

## Verifiering

`docker-publish.yml` körs bara på `v*`-taggar. `ci.yml` saknar `paths`-filter: jobben `api` och `web` körs alltid. Kör från worktreens rot, byt `-dev` mot din roll.

CI-jobbet `web`, plus audit (exit 0 krävs nu av båda) och kontroll att bygget inte ändrar `tsconfig.json`:

```bash
P=korjournal-issue15-dev
trap 'docker stop $P-ci 2>/dev/null' EXIT
timeout 600 docker run --rm --name $P-ci --memory 4g -v "$PWD/web:/src:ro" \
  -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api node:20-alpine sh -c \
  'mkdir /w && cd /src && tar c --exclude=node_modules --exclude=.next . | tar x -C /w && cd /w &&
   npm ci && npm run build && cmp tsconfig.json /src/tsconfig.json && npm audit --omit=dev'
```

CI-jobbet `api`: kommandot i `.team/issue-13/design.md` gäller oförändrat, med `P=korjournal-issue15-dev`.

`docker build web`, start och beteende: sprintens prov i `.team/issue-15/prov/` (testaren). Tills det finns: `P=korjournal-issue15-dev .team/issue-13/prov/kor.sh http webb` (ca 30 s med varm cache).

Provbygg inte i `/tmp`: det är en RAM-disk på 16 GB som delas med andra sprintar och tog slut under utredningen. Använd `~/.cache` eller containerns eget filsystem, och ta bort images efteråt (`-pw`-imagen är 3,6 GB).
