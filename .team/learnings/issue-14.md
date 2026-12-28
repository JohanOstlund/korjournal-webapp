# Lärdomar issue-14

- Publikt repo: bestäm före första commit vad säkerhetstester och dokumentrader får visa; att i efterhand lyfta ut dem krävde omskriven, opushad historik.
- Tester mot riktig API-process och MariaDB (`scripts/test-api.sh`) fann fel som SQLite och läsning dolde; kör spike före spec.
- Testaren skriver röda tester per ticket innan utvecklaren börjar; då är "klar" entydigt.
- `/tmp` är en delad tmpfs som kan vara nästan full; lägg venv och kopior i jobbets tmp-mapp.
- FLOAT-kolumnerna avrundar mätarställningar; jämförelser mot sparade värden måste tåla det.
