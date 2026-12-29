# Lärdomar issue-20

- En gräns i indatamodellen räcker inte: FastAPI:s 422 ekar värdet, och `nan` eller ett surrogattecken gör felsvaret till en 500.
- "Aldrig 500" gäller mekanismen, inte issuets exempel: låt testaren mäta alla fält av samma slag före specen.
- Kontrollera kolumnens längd i modellen innan ett längdkriterium skrivs (regnr: resan 32, mallen 64).
- En skärpt kontroll av nya lösenord eller tokens ska provas mot sparade konton och värden skapade med föregående kod och bibliotek.
- Hela sviten tar 6 till 9 minuter på den här datorn: kör den i förgrunden med `TIDSGRANS=900`, och bara berörda filer under arbetet.
- En testserver utanför Docker överlever en avbruten körning: kontrollera med `ps` att inget eget är kvar, inte bara med `docker ps`.
