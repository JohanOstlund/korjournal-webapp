# Lärdomar issue-17

- Ett typbyte på en datakolumn mäts i en riktig databas före spec: rakt `FLOAT` till `DOUBLE` gör 12,2 till 12,199999809265137, och det som "försvunnit" fanns kvar.
- Ta reda på allt den gamla typen dolde (visning, indata utifrån), inte bara kolumnerna: HA:s långa decimaler kom fram först efter bygget.
- Ändras metoden medan en annan roll mäter, säg vilken commit mätningen gäller.
- `ci-smoke.sh` får alltid en ledig `PORT` här: 8080 är driftens API, och skriptet pratar med det som redan lyssnar.
- Compose-filernas `container_name` och portar är driftens: prov mot byggd image kräver eget projektnamn och egna namn.
- Att köra de röda testerna mot en tillfällig provisorisk lösning före bygget gjorde "klar" entydigt.
