# Lärdomar issue-23

- Ett nytt råd i dokumentationen kontrolleras lika noga som det gamla det ersätter: sök var variabeln används (`PUBLIC_ORIGIN` styr även nginx-grinden).
- API:t ignorerar okända fält och frågeparametrar: ett exempel är bevisat först när värdet läses tillbaka eller fältet finns i schemat.
- `docker-compose.prod.yml` har egna miljövärden som går före grundfilen; råd om compose ska gälla båda.
- Att köra exemplen mot ett riktigt API före specen hittade fel som issuet inte nämnde.
