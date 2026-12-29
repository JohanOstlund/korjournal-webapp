# Backlogg från sprint issue-21

## Drift

- **CI bygger inte API-imagen** (`.github/workflows/ci.yml`, jobbet `api`; `api/Dockerfile`). Den som ändrar imagen eller filer som exporten läser, till exempel typsnitten, märker felet först när imagen byggs på en tagg eller startas. Åtgärd: bygg imagen i CI och starta den en gång. läst i koden

- **API-testsviten tar cirka 12 minuter i CI** (`api/tests/conftest.py`; `.github/workflows/ci.yml`, jobbet `api`). Alla som öppnar en PR väntar på den, och 9 min 34 s av en gräns på 10 min räckte inte när fler tester kom; gränsen är nu 20. Allvar medel. Åtgärd: mät med `pytest --durations`, och kör sviten parallellt (till exempel `pytest-xdist`). kört

## PDF-export

- **Mycket stora mängder gammal fritext tar minuter att exportera** (`api/app/pdf.py`, `render_journal_pdf`). Den som har fritext sparad före längdgränsen, till exempel 65 000 tecken i tre fält (137 s), eller hundratals resor med 10 000 tecken (336 resor, 39 s): webben bryter vid 180 s och en nginx-grind vid 60 s. Åtgärd: korta texten i de resorna; händer det på riktigt, mät och dela upp långa texter före utritningen. kört
- **Rubriken "Mätarställning start" är bredare än sin kolumn** (`api/app/pdf.py`, `render_journal_pdf`). Alla som exporterar: rubriken går några punkter in i nästa cells marginal, som före sprinten. Åtgärd: radbryt rubriken eller bredda kolumnen. kört
