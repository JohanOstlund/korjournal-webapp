# 01: README:s exempel fungerar som de står

**What to build:** Den som följer README får vägar, parametrar, inloggning och Home Assistant-exempel som fungerar mot API:t, och ett test håller dem så. Döda exempel och dokument är borttagna. Besluten står i `../spec.md`, raderna som ska rättas i `.team/issue-23/design.md`.

**Blocked by:** None (can start immediately). Kontrollera först om PR #28 är mergad (spec, Implementation Decisions).

**Status:** klar

Dokument: README.md (vägar, parametrar, exempel, installation, felsökning, testavsnittet) och CHANGELOG.md. IMPROVEMENTS.md, exempelskriptet och Postman-samlingen borttagna. `.claude/commands/` genomsökt: inget behövdes (samma variabelnamn som förut).

Kriterierna med konkreta värden står i specen, numren hänvisar dit.

- [x] Testet finns, är rött mot dagens README och grönt efter rättningen (1-6)
- [x] README rättad enligt inventeringen, bara platshållare (1-5, 8)
- [x] Förbättringsdokumentet, exempelskriptet och Postman-samlingen borttagna (7)
- [x] CHANGELOG-rad under `[Unreleased]`
- [x] CI-jobben `api` och `web` gröna

## Manuell checklista (testaren)

Det `api/tests/test_readme.py` inte visar. Kontrollerad på 50b4fd8.

- [x] (7) `ls IMPROVEMENTS.md scripts/populate_trips.sh postman` finner inget, och `git grep -nI -e IMPROVEMENTS -e populate_trips -e '[Pp]ostman' -- ':!.team' ':!.scratch' ':!CHANGELOG.md'` är tom (utan `-i`: ordet "improvements" är ingen hänvisning)
- [x] (8) `grep -n ACCESS_PEOPLE README.md` träffar; `grep -nw PEOPLE README.md` och ``grep -n 'CORS_ORIGINS`* i `*\.env' README.md`` är tomma (`CORS_ORIGINS` får nämnas för compose-filerna, inte för `.env`)
- [ ] Inventeringens rader utan kriterium: allt finns och stämmer utom CORS-rådet, se Fynd
- [x] Bara platshållare i diffen
- [x] Exporttabellen, felsökningsraderna om HA-integration och PDF samt `conftest.py` är orörda (PR #28 öppen)

## Testresultat (testaren, 50b4fd8)

- Sviten 165 passed, 3 xfailed. `ci-smoke.sh` OK. Webbygget i docker OK.
- Kriterium 1-6: `test_readme.py`. 7-8: checklistan.
- `test_readme.py` blir röd för fem avsiktliga fel i en README-kopia: okänt fält i payloaden, saknad `timeout`, gammalt tokensvar, saknat variabelblock, saknad `Content-Type`.
- Home Assistant 2026.12.2 (engångscontainer på internt nät, `.team/issue-23/prov/ha_prov.py`): laddar README:s `secrets.yaml` och `rest_command` och skickar båda anropen med rätt huvuden. Dess kropp för `kj_create_trip`, med citattecken, `\`, å, `<&>` och apostrof, gav 200 mot test-API:t och lästes tillbaka ordagrant.
- README:s påståenden mot test-API:t: `POST` utan kropp ger 422, `include_active` och `vehicle` filtrerar, API-token får 403 på att skapa token.

## Fynd

1. **CORS-rådet i Felsökning skadar grinden.** README säger att `PUBLIC_ORIGIN` ska sättas till den andra webbsidans adress. `PUBLIC_ORIGIN` är appens egen adress: `scripts/deploy-access.sh` rad 46 tar värdnamnet därifrån. Den som följer rådet får vid nästa körning en vhost för fel värdnamn. Se även README, "Åtkomst utifrån". Förslag: hänvisa till raden `CORS_ORIGINS` i `docker-compose.yml`, och låt `PUBLIC_ORIGIN` vara.
2. Lågt, inte nytt: `kj_create_trip` sätter sluttiden en timme fram, så ett andra anrop för samma bil inom timmen ger `400` (överlapp).

## Åtgärdsvarv 1 (utvecklaren)

- Fynd 1: rättat i 1081939. `PUBLIC_ORIGIN` anges som appens egen adress; en annan sidas adress läggs i `CORS_ORIGINS` i compose-filerna.
- Även 1081939: raden för `GET /trips` är anropbar som den står.
- Fynd 2: ingen ändring (lågt, inte nytt).
- På 1081939: `NAMN=korjournal-webapp-issue23-test PYTHON=$HOME/.cache/korjournal-issue23/venv/bin/python scripts/test-api.sh tests/test_readme.py -q -p no:cacheprovider` gav 12 passed.
- Hela sviten för 50b4fd8 (körd på 22b92ac, som bara skiljer i den här ticketen): samma kommando utan testfil gav 165 passed, 3 xfailed (174 s). `ci-smoke.sh` och webbygget OK.

## Testresultat åtgärdsvarv 1 (testaren, 1081939)

- CORS: en adress tillagd sist i `CORS_ORIGINS` kommer med i `docker compose config` för grundfilen, med prod och med postgres. API:t släpper in den och nekar en okänd. Fynd 1 är löst.
- Nytt i `test_readme.py`: varje GET-rad med frågeparametrar anropas som den står och ska ge `200`. Röd mot 85f2083 (`/trips?vehicle=&include_active=` gav `422`). Hela sviten: 166 passed, 3 xfailed.
- Fynd 3 (lågt): raden för `GET /trips` säger att `vehicle` jämförs exakt. Mot MariaDB ger `qqq111` samma träff som `QQQ111`. Förslag: stryk "jämförs exakt mot sparat regnummer" och skriv "är ett regnummer".
- På 30aaa6e (påståendet om exakt jämförelse av `vehicle` struket): samma `test_readme.py`-kommando gav 13 passed.

## Demo (po, 2026-12-29)

Godkänd på 053f841. Kriterium 1-6 bevisas av `test_readme.py` (sviten 166 passed, 3 xfailed), 7-8 av checklistan, HA-exemplet dessutom i en engångs-HA. `ci-smoke.sh` och webbygget gröna. Den okryssade raden i checklistan gällde CORS-rådet, som är löst (testresultat åtgärdsvarv 1). Dokumentraden stämmer.
