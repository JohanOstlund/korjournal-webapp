# Spec: PDF-exporten tål lång text och visar europeiska tecken (issue #21)

Status: ready-for-agent

## Problem Statement

Föraren som ska lämna underlag till deklarationen får inte ut årets PDF om en enda resa har för lång text: hela exporten svarar 500, redan vid cirka 990 tecken syfte. Namn och orter med till exempel Ł eller ź blir svarta rutor.

## Solution

PDF:en går alltid att hämta och innehåller all sparad text. En resa som inte ryms på en sida fortsätter på nästa. Latin, nutida grekiska och kyrilliska (U+0400–04FF) går att läsa; symboler som går att läsa i dag (till exempel ✓ ★ ☎ ①) gör det fortfarande; övriga tecken blir `■`. I övrigt ser journalen ut som förut.

## User Stories

1. Som deklarant vill jag kunna hämta årets PDF även om någon resa har mycket lång text, så att jag får ut mitt underlag.
2. Som deklarant vill jag att all text finns med, så att journalen är fullständig.
3. Som deklarant vill jag att redan sparade långa resor fungerar utan att jag behöver korta dem.
4. Som förare vill jag kunna läsa namn och orter som Łódź, Plzeň, Rīga, Θεσσαλονίκη och Київ.
5. Som mottagare av journalen vill jag att en vanlig resa hålls samlad på en sida och att datum och regnr inte bryts.
6. Som förare vill jag att symboler som ✓ och ★ går att läsa som förut.
7. Som förare vill jag att en emoji eller ett kinesiskt tecken syns som en ruta och aldrig fäller exporten.

## Acceptanskriterier

Exempelvärden: regnr `ABC123`, datum i 2025.

### Lång text
- Given en resa med 10 000 tecken i syfte, startadress och slutadress (numrerade ord), when årets PDF hämtas, then 200 inom 30 s och varje ord finns i PDF:en.
- Given en sådan resa mellan två korta resor, when PDF:en hämtas, then alla tre finns med och månadssumma och totalsumma räknar varje resa en gång.
- Given ett syfte på 6000 tecken, when årets PDF hämtas, then 200.
- Given en lång resa som är först i sin månad, eller där månaden börjar långt ned på en sida, when PDF:en hämtas, then 200 och ingen text saknas.
- Given många resor som var och en ryms på en sida, även en som är först i sin månad längst ned på en sida och de som kommer efter en lång resa, when PDF:en hämtas, then ingen av dem är delad mellan två sidor.

### Tecken
- Given syfte, förare, startadress, slutadress och regnr med latinska (svenska, polska, tjeckiska, baltiska), nutida grekiska och kyrilliska (U+0400–04FF) bokstäver, till exempel `Łódź`, `Źródlana`, `Plzeň`, `Šiauliai`, `Rīga`, `Θεσσαλονίκη`, `Київ`, when PDF:en hämtas, then varje tecken ritas med en riktig glyf och går att läsa ur texten.
- Given samma namn inskrivet med kombinerande accenter (`o` följt av U+0301), then det går att läsa som `ó`.
- Given ett syfte med `✓ ★ ☎ ①`, when PDF:en hämtas, then tecknen går att läsa ur texten, som i dag.
- Given ett syfte med en emoji (till exempel 😀), kinesisk och arabisk text, when PDF:en hämtas, then 200, varje sådant tecken visas som `■` (inte en tom ruta eller NUL vid kopiering) och övrig text är oförändrad.

### Samtidiga exporter
- Given flera exporter samtidigt, when de körs i samma API-process, then alla ger 200 och en PDF med riktiga tecken.

### Oförändrat
- Given en vanlig journal, then datum (`2025-03-01`) och regnr på sex tecken (`ABC123`, `MMM99M`) står var för sig hela på en rad.
- Befintliga exportprov är gröna: å ä ö, summor, nollvärden, svensk tid och fritext ordagrant.

### Leverans
- Given den byggda API-imagen, when en PDF med `Łódź` hämtas, then 200 och namnet går att läsa. Exporten är inte beroende av typsnitt installerade i systemet.
- Typsnittets licens följer med i repot och imagen. CHANGELOG har en rad under Unreleased.

## Implementation Decisions

- Ingen längdgräns läggs till eller ändras. Raddelning löser även redan sparad text.
- Bara en rad som inte ryms på en hel sida (tillsammans med tabellrubriken) delas.
- Över en sådan rad får tabellrubriken upprepas mitt på sidan, och fortsättningen har tomma celler för datum, regnr och övriga kolumner.
- All text i PDF:en, även rubriker och sidnummer, får Liberation Sans (normal och fet), incheckad i repot. Den har samma teckenbredder som dagens typsnitt, så sidindelningen ändras inte.
- Tecken som Liberation saknar ritas med dagens reserv (Helvetica, som tar Symbol eller ZapfDingbats), annars `■`. Variantväljare (U+FE0E, U+FE0F) och U+FEFF tas bort, hårt bindestreck (U+2011) skrivs som `-`.
- Reservtecknen bäddas inte in, precis som i dag. Text utan dem ritas bara med inbäddat typsnitt.
- Typsnittet bäddas in under ett lås, en export i taget; resten av exporten körs parallellt.
- Bara PDF-genereringen ändras: ingen ändring i endpoint, datamodell, webb, CSV eller beroenden för drift.

## Testing Decisions

- En befintlig söm: PDF-exporten över HTTP mot en riktig API-process och MariaDB. Testerna prövar vad PDF:en innehåller, inte hur den byggs. Ett undantag: att typsnittet bäddas in av en tråd i taget prövas direkt mot PDF-genereringen, eftersom felet inte går att framkalla pålitligt över HTTP.
- Nya tester läggs i en egen testfil för PDF-exporten, så att de inte krockar med PR #32.
- Tecken bevisas med textutdraget (pypdf): ett saknat tecken syns som `■` eller NUL. Inget nytt testberoende; en separat glyfkontroll körs bara mot byggd image i egen miljö.
- Testdata skapad via API:t håller sig inom 10 000 tecken per fält och förutsätter ingen gräns i API:t.
- Provet "vanliga rader delas inte" ska gå rött om alla rader tillåts delas.
- Imagen byggs och provas en gång för hand, eftersom CI inte bygger den.

## Out of Scope

- Emoji, kinesiska, japanska och koreanska tecken. Arabiska och hebreiska lovas inte (höger-till-vänster stöds inte).
- Ny kolumnlayout, bättre ordbrytning, CSV.
- Gränser för fritext (PR #32), ändringar i API:ts indata.

## Antaganden att verifiera

1. Latin, nutida grekiska och kyrilliska (U+0400–04FF) räcker. Symboler som går att läsa i dag behålls, utom vinkelparenteserna U+2329 och U+232A som blir `■`. Övriga tecken blir `■`: emoji, andra skriftsystem och vissa tilläggstecken (enligt arkitektens mätning saknas bland annat 9 latinska och 24 kyrilliska).
2. Det är godtagbart att en mycket lång resa fortsätter på nästa sida utan datum och regnr, med upprepad tabellrubrik ovanför.
3. Extrema mängder redan sparad text får ta lång tid: uppmätt 137 s för en resa med 65 000 tecken i tre fält och 39 s för 336 resor med 10 000 tecken. Webben bryter vid 180 s, en nginx-grind framför redan vid 60 s.
4. Ett typsnitt på cirka 825 kB (SIL OFL 1.1) får checkas in i det publika repot.

## Further Notes

PR #32 är mergad och inmergad i sprintens branch.
