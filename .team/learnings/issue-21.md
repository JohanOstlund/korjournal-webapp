# Lärdomar issue-21

- Delade reportlab-tabeller ärver inte instansattribut som satts tillfälligt: en ändring av `split` provas med vanliga rader *efter* den delade raden.
- Ett delat objekt i en trådad endpoint (registrerat typsnitt, cache) provas genom att läsa bibliotekets källkod eller med tusentals körningar och kort `sys.setswitchinterval`; några tiotal körningar bevisar inget.
- Kriterier för förfiningen: vad händer efter en delning, och vid samtidiga anrop.
- Ett nytt typsnitt kan ta bort tecken som reportlabs reserv ritade: jämför vad som går att läsa före och efter.
- Hela `scripts/test-api.sh` kan slå i gränsen på 600 s när datorn är lastad: sätt `TIDSGRANS=1800`.
- Jämför CI-jobbets tid på main med `timeout-minutes` i förfiningen: 9,6 av 10 min märktes först på PR:en.
