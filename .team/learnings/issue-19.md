# Lärdomar issue-19

- Skriv i förfiningen kriterier för väntan i webben: byte av bil eller sida, tappat svar, 5xx och fält som går att skriva i. De kom fram i granskningen och gav tre varv.
- Ett långt anrop genom webbens `/api` provas med verklig tid: Nexts proxy bryter efter 30 s om inget annat sägs, och `proxyTimeout` bakas in vid bygget.
- Ett webbprov mot byggd image med låtsas-HA och `FALL=<namn>` gör varje granskningsfynd rött och grönt på under en halv minut.
