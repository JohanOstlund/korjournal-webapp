# Backlogg från sprint issue-18

## Milersättning

- `medel` **Sidan räknar år och resdagar i UTC, inte i svensk tid** (`web/app/reseavdrag/page.tsx`, `calc`). Föraren med en resa strax efter midnatt: vid nyår hamnar den i fel års avdrag och sidan visar andra resor än exporten, och antalet resdagar kan bli fel. Åtgärd: tolka API:ts tider som UTC (som `web/app/page.tsx` gör) och bestäm år och dag i svensk tid. läst i koden
- `medel` **Årets summa räknas bara på de 500 senaste resorna** (`api/app/main.py`, `list_trips`; `web/app/reseavdrag/page.tsx`). Den som har fler än 500 resor totalt får för få mil och för lågt avdrag utan varning, medan exporten har alla. Åtgärd: låt sidan hämta hela det valda året i stället för de 500 senaste. läst i koden
