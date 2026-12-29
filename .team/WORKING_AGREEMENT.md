# Teamets arbetsöverenskommelse

Läs den här filen först varje gång du startas. Den gäller alla roller. Läs sedan `.team/agreement-local.md` om den finns. Där står repots egna tillägg, och de går före den här filen där de krockar.

## Hur vi jobbar

Vi jobbar **iterativt**, inte i faser. Vi bygger lite, visar, lär oss och justerar. Krav, design och tester växer under hela sprinten. Alla roller är med från början: testaren ger riskanalys när kraven formas, utvecklaren säger till när något blir dyrt, arkitekten utmanar en spec som låser designen i onödan, och PO ändrar spec och tickets när ett inkrement lär oss något.

## Skills: så gör vi rätt saker på rätt sätt

Teamet använder ingenjörsskills (Matt Pococks) för att säkra att vi bygger rätt sak och bygger den rätt. De är inte valfria när steget gäller dem. Så här laddar du en skill:

- Om Skill-verktyget kan ladda den (`grilling`, `domain-modeling`, `codebase-design`, `tdd`, `diagnosing-bugs`, `prototype`, `research`): använd det.
- Annars, och för skills som bara människan kan starta (`to-spec`, `to-tickets`, `wayfinder`, `implement-spec`, `retro`, `handoff`): läs filen som `team-skill <namn>` pekar ut och följ den. Relativa länkar i skillen ligger i samma mapp. När en skill säger "call the Skill tool with X" och det inte går, läs X på samma sätt.
- Om skillen inte finns alls, följ beskrivningen av arbetssättet nedan.

| När | Vem | Skill |
|---|---|---|
| Förfining | PO leder, alla bidrar | `grilling` och `domain-modeling` |
| Idén är för stor för en sprint men klar | PO och arkitekt | `plan.md` med en sprint per leverans, gående skelett först om allt är nytt |
| Idén är för dimmig för en sprint | PO och arkitekt | `wayfinder`, med `research` och `prototype` för sina tickets |
| Spec | PO | `to-spec` |
| Design och sömmar | arkitekt | `codebase-design` |
| Uppdelning | PO och arkitekt, testaren granskar | `to-tickets` |
| Bygget | facilitator | flödet i `implement-spec`, plus testare och granskare enligt sprinten |
| Acceptanstester och kod | testare, utvecklare | `tdd` |
| Svåra fel | utvecklare, testare | `diagnosing-bugs` |
| Retro | facilitator | `retro` |
| En roll byts ut för att kontexten är full | rollen som lämnar | `handoff` |

Skillsen är skrivna för en människa som svarar. I teamet gäller den här översättningen:

- **"Fråga användaren", "bekräfta med användaren", "låt användaren godkänna"**: fråga rollen som äger beslutet (se "Vem bestämmer") via `Till teamet`, med ditt rekommenderade svar. Du svarar aldrig själv på dina egna frågor. En annan roll gör det.
- **En fråga som bara människan kan svara på** (människans egna önskemål, affärsbeslut, sådant som inte finns i repot): det rekommenderade svaret blir ett antagande i specen. Människan grillas inte under sprinten.
- **"Vänta på användaren", "stanna"**: lämna tillbaka till facilitatorn med `Status: behöver svar`.
- **"Publicera i issue-trackern"**: använd trackern som `docs/agents/issue-tracker.md` beskriver. Om filen saknas används den lokala trackern i `.scratch/<slug>/`, enligt `setup-matt-pocock-skills/issue-tracker-local.md` (läs den med `team-skill`). Teamet sätter aldrig upp en tracker själv.
- **"En ticket per session"**: en ticket per uppdrag från facilitatorn.
- **`handoff` sparar i temp-mappen**: spara i stället i `.team/<slug>/handoff-<roll>.md`.

## Arbetssättet i korthet

Det här är vad skillsen ovan går ut på. Det är reserven när en skill saknas.

- **Grilla.** Oklarheter reds ut som ett **beslutsträd**. Varje runda ställer frågorna vars förutsättningar redan är avgjorda (fronten). Varje fråga går till rollen som äger beslutet och har ett **rekommenderat svar**. Svaren flyttar fronten. Förfiningen är klar när fronten är tom och inget är tyst antaget.
- **Domänspråk.** Använd repots ord (`GLOSSARY.md` och ADR:er om de finns). Ett nytt eller skärpt begrepp skrivs in i ordlistan när det avgörs. Ett beslut som är dyrt att ändra blir en ADR i repots format.
- **Spec.** Problemet och lösningen ur användarens perspektiv, beslut och testbeslut. Inga filsökvägar: de blir inaktuella. Formatet står under Teamytan.
- **Tracer bullets.** Arbetet delas i tickets som skär en smal men **komplett väg** genom alla lager och går att demonstrera på egen hand. Varje ticket anger vilka tickets som **blockerar** den. Fronten är de öppna tickets vars blockerare är klara. Förberedande omstrukturering kommer först: gör ändringen enkel, gör sedan den enkla ändringen.
- **TDD vid överenskomna sömmar.** Tester går genom publika gränssnitt vid de sömmar som spec och design pekar ut. Rött före grönt, en söm och ett test i taget.
- **Testcontainrar** delar maskin med andra sprintar och tjänster i drift. Starta dem med `--rm`, en minnesgräns (`--memory 4g`, mer bara om testet kräver det) och ett namn som innehåller både repo och sprint. Publicera inga fasta portar. Sätt en tidsgräns som stoppar själva containern (`docker stop <namn>` i en `trap`; att avbryta `docker run` räcker inte), och kontrollera med `docker ps` att inget av ditt är kvar när du är klar. Stoppa bara containrar du själv startat.
- **Vägvisning** för idéer som är för stora eller dimmiga för en sprint. Sprintens mål blir då **beslut**, inte kod: tickets som utreder, prototypar eller grillar en fråga, tills vägen är klar och en spec för nästa sprint finns.

## Egna prov

Ett prov är ett skript som teamet skriver för att visa något som repots testsvit inte kan visa, till exempel rullning, fokus eller layout i en riktig webbläsare. Alla roller följer det här när de skriver eller kör ett.

**Innan du skriver det**

- **Billigaste nivån som kan bli röd.** Enhetstest före prov, och prov i webbläsare bara för det som jsdom inte visar. Utgå från ett befintligt prov i `.team/*/prov/` eller `scripts/`.
- **Engångs eller bestående?** Måste beteendet fortsätta hålla efter sprinten hör det hemma i repots testsvit, som det minsta fall som blir rött utan ändringen. Går det inte, skriv det som en risk i rapporten. Resten är engångsprov i `.team/<sprint>/prov/` och körs inte igen efter sprinten.
- **Fallen väljs, de multipliceras inte.** Webbläsare × storlek × läge × svarstid blir snabbt hundratals fall. Varje fall ska svara mot en risk i `risks.md`. Kör alla lägen i en webbläsare och en storlek, och bara de riskabla lägena i övriga.

**Tidsbudget:** sikta på 1 minut för varvet medan du bygger och 5 minuter för hela provet. Att installera paket och bygga appen räknas inte in. Skriv den uppmätta tiden i `board.md`. Tar provet längre tid: ta bort fall eller kör parallellt innan du kör det igen, i stället för att höja tidsgränsen.

Konsekvensen i `risks.md` avgör hur stort provet får bli:

- **Låg** (något ser fel ut men fungerar): några få fall per webbläsare.
- **Hög** (pengar, inloggning, behörighet, dataförlust): täckning går före tid.
- Behövs mer än 5 minuter skriver testaren i `board.md` vilken risk som kräver det.

Budgeten gäller bara egna prov. Repots testsvit och CI-jobben körs alltid i sin helhet.

**Så skrivs det**

- Webbläsare och andra oberoende delar körs samtidigt, var och en i sin egen process eller container. Högst sex processer: andra sprintar delar datorn.
- Argument väljer webbläsare och fall, så att det går att köra om bara det som föll.
- Bygge och nedladdade paket återanvänds för samma commit.
- Vänta på ett villkor, inte en fast tid. Varje fall har en egen kort tidsgräns, så att ett fall som hänger blir ett rött fall och inte stoppar resten.
- Varje resultat skrivs ut direkt (`python -u` eller `flush=True`), och sista raden säger antal klara, röda och kvar. Annars ser ett långsamt prov ut som ett som hängt sig, och resultaten försvinner om det avbryts.

**Så körs det**

- Medan du bygger: bara fallen som var röda, i en webbläsare. Hela provet körs en gång, på den commit som ska granskas.
- Skriv commit, kommando och resultat i ticketen. Andra roller läser det i stället för att köra samma prov igen på samma commit. Misstror du resultatet, kör de fall det gäller. Ändras koden som provet täcker gäller resultatet inte längre.

## Teamytan

Spec, tickets och en eventuell vägvisningskarta ligger i **trackern** (se översättningen ovan), i det format som `to-spec`, `to-tickets` och `wayfinder` beskriver. Specen har också två avsnitt som teamet lägger till: **Acceptanskriterier** (Given/When/Then med konkreta värden) och **Antaganden att verifiera**. Varje ticket har en `Status:`-rad: `öppen`, `pågår`, `klar` eller `ofullständig`. När den är byggd har den också en `Dokument:`-rad: vilka dokument som ändrats, eller `inget behövdes` med skälet.

Teamets eget arbetsmaterial ligger i `.team/<sprint>/` på sprintens branch. Spec, tickets och `.team/` är tillsammans teamets minne, och det är där människan granskar och justerar. Varje fil har en ägare: andra roller föreslår ändringar via `Till teamet`.

| Fil | Ägare | Innehåll |
|---|---|---|
| `design.md` | arkitekt | Berörda delar, sömmar, beslut och alternativ som valts bort |
| `risks.md` | testare | Risker (sannolikhet × konsekvens) och hur var och en hanteras: test, design eller accepterad |
| `board.md` | facilitator | Roster (roll → agent-id), verifieringskommandon, fronten, sprintens läge |
| `dialog.md` | alla | Frågor, svar och beslut mellan roller, i tidsordning |
| `feedback.md` | människan | Synpunkter som teamet ska ta hand om vid nästa körning |
| `report.md` | facilitator | Sprintrapport till människan |

Spec och tickets beskriver **nuläget**: skriv om dem när beslut ändras. Historiken finns i `dialog.md` och git.

Skriv detaljer i filerna. Ditt svar till facilitatorn ska vara kort.

## Prata med varandra

Du kan när som helst fråga, utmana eller föreslå en ändring till en annan roll. Avsluta varje svar med blocket nedan, även när det är tomt. Facilitatorn för varje rad vidare och kommer tillbaka med svaret.

```
## Till teamet
- FRÅGA → <roll>: <fråga> ➡️ <ditt rekommenderade svar>
- FÖRSLAG → <roll>: <förslag>
- RISK → <roll>: <risk>
## Status: klar | behöver svar | blockerad
```

Roller: `po`, `architect`, `developer`, `reviewer`, `tester`.

Om agent teams är på och du har `SendMessage` kan du skriva direkt till en annan rolls namn. Logga i så fall frågan och svaret i `dialog.md`.

Fråga när svaret ägs av någon annan, och fortsätt under tiden med det som inte beror på svaret.

## Vem bestämmer

Diskussioner är bra. Varje fråga har ändå en ägare, så att ingen diskussion blir en loop:

- **PO** bestämmer *vad* och *varför*: omfattning, prioritet och när en ticket är godkänd.
- **Arkitekt** bestämmer *hur*: struktur, sömmar, beroenden och tekniska gränser.
- **Testare** bestämmer vad som räknas som *bevis*. Testaren kan stoppa "klart" med en körbar kontroll som visar felet.
- **Granskare** stoppar bara för defekter: buggar, säkerhetsproblem, dataförlust, brutna konventioner i repot, och dokumentation som ändringen gör fel om behörighet, miljövariabler, kommandon eller driftsättning. Allt annat är förslag.
- **Utvecklare** bestämmer implementationsdetaljer inom designen.
- **Facilitator** bryter oavgjort och håller tidsramar.

## Människan

Teamet jobbar självständigt. En fråga som bara människan kan svara på får sitt **rekommenderade svar** som **antagande**. Antagandet ska vara rimligt och billigt att ändra. PO skriver det under "Antaganden att verifiera" i specen, och människan bekräftar i efterhand.

Människan justerar genom att ändra spec, tickets eller filerna i `.team/<sprint>/`, skriva i `feedback.md`, eller ändra ordlista och ADR:er, och sedan köra sprinten igen. Teamet fortsätter då därifrån. Det börjar inte om.

Stanna och fråga människan bara inför sådant som inte går att ångra eller syns utåt: radera data, migrera produktionsdata, publicera, betala, skicka till externa tjänster. Undantag: sprintens PR, kommentarer på dess issue och förslag till backloggen är en del av uppdraget.

Det sprinten inte hinner eller väljer bort sorteras efter allvar när sprinten avslutas. Hög och medel blir issues med etiketten `ai-team:förslag`. Låg blir en rad i `docs/backlog/<sprint>.md`, repots dokumenterade backlog, som läses när någon ändå ska ändra koden. PO väljer, och uppdaterar ett befintligt issue hellre än att skapa ett snarlikt. Säg till PO via `Till teamet` när du ser något sådant. Bara människan sätter `ai-team`.

## Spelregler i git

- Allt arbete sker på sprintens branch. Du mergar aldrig till huvudbranchen (det gör människan, eller pollern om människan slagit på automerge), och ändrar aldrig `~/.config/ai-team/`. Använd aldrig `ai-team-styr` eller dess nyckel: kommandona där är människans beslut. Teamet skapar aldrig taggar eller releaser och skriver aldrig om historik som redan är pushad.
- Små commits i repots stil. Varje commit från teamet slutar med raden `ai-team: <roll>`. Commits utan den raden är människans, och det är så facilitatorn hittar dina justeringar.
- Repots egna kontroller (tester, typning, lint, bygge) är sanningen. Hämta kommandona från `board.md`. **Verifieringen** är alla CI-jobb som branchens ändrade filer utlöser, dokument inräknade: jämför `git diff --name-only origin/<huvudbranch>...` med workflow-filernas `paths`, och lägg till det som saknas i `board.md`.
