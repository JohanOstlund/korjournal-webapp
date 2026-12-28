Kan mergas utan granskning: nej, `next` flaggas fortfarande som kritisk och det som listas under antaganden kan bara du kontrollera.

# Sprint issue-13: Next.js 14.2.10 → 14.2.35

## Antaganden att verifiera
- Du vill stanna på 14.x trots att `npm audit` inte blir ren.
- Inloggning genom nginx-grinden och i iPhone-appen är **inte provad**.
- Det finns en lokal säkerhetsanteckning med ett beslut om driften: `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-13.md`. Läs den före merge.
- Ändringen gäller först när web-imagen byggts om och driftsatts.

## Byggt
- **Ticket 01 (klar):** `next` 14.2.35; `nanoid` och `source-map-js` lyfta i låsfilen; bildoptimeringen, som appen inte använder, avstängd; rad i CHANGELOG. React och koden i övrigt är oförändrade.

## Kvar i `npm audit --omit=dev`
| Paket | Nivå | Varför det står kvar |
|---|---|---|
| `next` 14.2.35 | kritisk | Ingen nyare 14.2.x finns. Rättelserna finns i 15.x och 16.x, som är ett brytande byte. |
| `postcss` 8.4.31 | hög | Låst till exakt den versionen av `next`. |

## Verifiering
- Engångsprovet `.team/issue-13/prov/kor.sh`: 43 kontroller och 0 röda (utöver lokala kontroller). Baslinjen på 14.2.10 hade 7 röda.
- CI-jobbet `web` (`npm ci`, bygge) och `api` mot MariaDB 11: gröna lokalt. Web-imagen bygger och startar.
- Dokument: `CHANGELOG.md`.

## Förslag att granska
- [#15](https://github.com/JohanOstlund/korjournal-webapp/issues/15) (ny, hög): uppgradera till Next 15.5 eller 16.

## Så justerar du
Ändra spec eller ticket i `.scratch/issue-13/` eller filerna i `.team/issue-13/`, eller skriv i `.team/issue-13/feedback.md`, och kör `/ai-team:sprint issue-13`.

## Release
- Webben bygger nu på Next.js 14.2.35, med säkerhetsrättningar från Next.js och två uppdaterade underpaket. Allt ska fungera som förut.
- Bildoptimeringen, som appen inte använder, är avstängd.
- Uppgraderingen löser inte alla varningar från `npm audit`. Resten kräver en nyare major-version av Next.js.
- Web-imagen måste bytas ut för att ändringen ska gälla.
