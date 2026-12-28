# Sprintrapport issue-15: Next.js 16 och React 19

Kan mergas utan granskning: nej, ändringen bär inloggningskontrollen (`proxy.ts`), releasenivån är major och driftsättningen måste kontrolleras av dig.

## Antaganden att verifiera
1. **Alla förare har minst Safari/iOS 16.4 eller Chrome, Edge eller Firefox 111.** Äldre enheter kan sluta fungera. Provet i WebKit bevisar inte den gränsen.
2. Nginx-grinden och iPhone-appen på hemskärmen beter sig som förut. De är inte provade; kontrollera efter driftsättning.
3. Ingen skickar kroppar över 10 MB genom webbens `/api`. De kapas nu (422).

## Vad som byggdes
| Ticket | Innehåll | Status |
|---|---|---|
| 01 | Next.js 16.5.3 och React 19.3.1, `middleware.ts` blev `proxy.ts` med samma logik, två värden i `tsconfig.json` | klar |

16 valdes före 15.5: 15 får säkerhetsrättelser bara till 2027-01-31, och 15.5 har kvar flaggade paket ([dialog](dialog.md), [design](design.md)).

## Före driftsättning
Ändringen syns först när web-imagen byggts om och driftsatts. main innehåller nu även #14 (PR #24): läs dess [rapport](../issue-14/report.md) och din anteckning utanför repot före deploy. Releasetexten nedan gäller bara den här PR:en.

## Öppna risker som inte blev förslag
- Med utgången session visar ett menyklick "Fel: GET ... 401" i stället för inloggningen. Inga uppgifter visas, omladdning ger `/login`, och det var likadant före bytet. Står i backloggen.
- Node 20 får inga rättelser längre. I backloggen som `medel`: uppdragets issue kom från ett förslag, så bara höga fynd blir nya issues.

## Verifiering (på `cbc3af2`, efter merge av main)
Provet 71 kontroller, 0 röda. CI-jobbet `web` grönt, `npm audit --omit=dev` 0 flaggade (2026-12-28). CI-jobbet `api`: smoke grönt, pytest 137 godkända och 3 väntade fel.

Dokument: `README.md` (version och webbläsarkrav), `CHANGELOG.md`, `docs/backlog/README.md`.

**Förslag att granska:** inga nya issues.

**Nytt i backloggen:** 6 rader i [docs/backlog/issue-15.md](../../docs/backlog/issue-15.md). Inga rader togs bort.

**Så justerar du:** ändra spec, ticket eller filerna i `.team/issue-15/`, eller skriv i `feedback.md`, och kör `/ai-team:sprint issue-15`.

## Release

- Webben går nu på Next.js 16 och React 19, som får säkerhetsrättelser. Den ska fungera som förut.
- Webben kräver nu minst Safari/iOS 16.4 eller Chrome, Edge eller Firefox 111. På äldre enheter kan den sluta fungera.
- Web-imagen måste bytas ut för att ändringen ska gälla. Den här ändringen rör inte databasen.
- Uppgradera när releasens images är byggda, i den här ordningen:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
```

- Kontrollera sedan inloggningen genom nginx-grinden och i iPhone-appen på hemskärmen.
