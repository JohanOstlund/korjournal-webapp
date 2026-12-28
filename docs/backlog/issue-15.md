# Backlogg från sprint issue-15

## Inloggning

- **Med utgången session visar ett menyklick "Fel: GET ... 401" i stället för inloggningen** (`web/app/templates/page.tsx`, `fetchAuth`). Föraren vars session gått ut, tills sidan laddas om; inga uppgifter visas, och det var likadant på Next 14. Åtgärd: låt webben gå till `/login` när API:t svarar 401. kört

## Resor

- **En resa kortare än en klockminut går inte att redigera utan att tiden ändras** (`web/app/page.tsx`, `saveEdit`). Föraren som vill rätta till exempel syftet får "Sluttiden måste vara efter starttiden" eller motsvarande fel. Åtgärd: skicka bara tiderna när föraren har ändrat dem. kört
- **Konsolfelet React #418 när sidan visas ett senare år än den byggdes** (`web/app/page.tsx`, `web/app/reseavdrag/page.tsx`, `year`). Rätt år visas och sidan går att använda. Åtgärd: sätt året först när sidan körs i webbläsaren. kört

## Drift

- `medel` **Web-imagen och CI kör Node 20, som inte får rättelser sedan 2026-04-30** (`web/Dockerfile`, `.github/workflows/ci.yml`, `web/package.json`). Den som driftar; Node 24 gav 30 av 30 i provet. Åtgärd: byt basimage, CI-version och `@types/node` till 24. kört
- **`sharp`, cirka 46 MB, följer med i web-imagen fast bildoptimeringen är avstängd** (`web/next.config.js`, `outputFileTracingExcludes`). Den som driftar får en större image än nödvändigt. Åtgärd: uteslut paketet ur standalone-bygget (inte provat). kört
- **CI bygger webben men provar inte hur den beter sig** (`.github/workflows/ci.yml`, jobbet `web`). Den som lyfter beroenden kan få grönt bygge med trasig inloggning eller trasigt skrivflöde. Åtgärd: gör ett litet webbläsarprov av inloggning och en resa till CI-steg, utgående från `.team/issue-15/prov/`. läst i koden
