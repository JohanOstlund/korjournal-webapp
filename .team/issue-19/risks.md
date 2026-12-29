# Risker issue-19 (grillning runda 1)

S = sannolikhet, K = konsekvens (L, M, H). H i K: fel eller saknad mätarställning i journalen.

## #19, webben

| Id | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | Fälten töms inte efter start och avslut. Nästa start på samma sida har förra resans startvärde ifyllt: HA frågas inte, det gamla värdet sparas, och API:t kan skriva det som förra resans slut. Samma sak för slutfältet när nästa resa startats utanför sidan eller bilfiltret byts. Gör den nya spärren verkningslös. | H | H | Beslutat: ingår. Prov: `tva_resor`, `byte_av_resa`, `kortet_visar_sparat_varde` |
| R2 | Utan HA-inställning svarar API:t 400 och `haCoversVehicle` är sann. Förare utan HA måste efter ändringen alltid fylla i värdet, och får ett engelskt fel. | M | M | Beslutat: samma spärr, svensk text. Prov: `inte_installt` |
| R3 | Ingen väg att avsluta när mätaren inte går att läsa (föraren har lämnat bilen). En öppen resa spärrar nästa start för bilen. | M | M | Beslutat: ingen knapp, utvägen är Redigera. Bevisad i nuläget: `utvagen_redigera` (resan avslutas utan slutvärde, nästa start fyller i 14,4 km) |
| R4 | Next-rewriten har normalt 30 s proxytimeout (ej uppmätt här). `force-update-and-poll` väntar minst 35 s. På LAN faller den då alltid, och felet är ett `500 Internal Server Error` i klartext, inte HA:s. | H | M | Uppmätt av arkitekten: bryter efter 30 s. Höjs till 180 s. Prov: `langsam_force` |
| R5 | Svaret är inte JSON (Next 500, nginx 504 i HTML), `detail` är en lista (422) eller nätet är borta. Visas rått, som `[object Object]`, eller inte alls. | M | M | Prov: `html_504`, `sidans_felbesked`; 422-listan och övriga sidor i ticket 02 |
| R6 | `/trips/start` och `/trips/finish` saknar `catch`: vid nätfel händer ingenting synligt, föraren tror att det sparades. | M | H | Beslutat: ingår. Prov: `natfel_sparande`, `natfel_hamtning` |
| R7 | Spärren går för långt: ifyllt värde, `0`, decimalkomma, HA som lyckas, eller den andra HA-vägen som lyckas efter att den första fallit, stoppas. | L | H | Prov: `avslut_andra_vagen`, `start_andra_vagen`, `tva_resor`, `mellanslag` |
| R8 | Pågående resa som redan har sparat slutvärde (via Redigera) spärras fast värde finns. | L | L | Beslutat: sparat värde används. Prov: `sparat_slutvarde` |
| R9 | Väntan kan bli flera minuter (två anrop). Värde som skrivs under väntan används inte. | M | L | Accepteras; knappen är spärrad |
| R10 | `12 345` tolkas som `12` (`parseFloat`). Finns redan, men ett ifyllt värde blir nu vanligare. | M | M | Beslutat: ingår. Prov: `mellanslag` (även hårt mellanslag) |
| R11 | HA svarar med ett gammalt värde: resan sparas med 0 km. Täcks inte av #19. | H | H | Accepteras, utanför omfattningen; nämns i rapporten |
| R12 | Webben har inget testramverk: inget bestående skydd mot att spärren försvinner. | M | M | Accepteras; engångsprov. Inför inte testramverk i den här sprinten |
| R13 | Startfältet töms inte när bilen byts (mallen sätter bilen efteråt): ett skrivet värde för bil A kan startas på bil B. | L | M | Accepteras: värdet syns i fältet. Prov: `mall_behaller_startvarde` |
| R14 | Redigera kan inte spara en sluttid i samma minut som starten (backlogg issue-15), så utvägen nekas för en alldeles nystartad resa. | L | L | Accepteras; går en minut senare |
| R15 | Genom nginx bryts en force över 60 s; avläsningen kan då ge ett gammalt värde. Inte provat. | L | M | Utanför; förslag vid avslutningen |
| R16 | Sent svar efter bilbyte hamnar på fel kort eller resa. | M | H | Byggd nyckel på felrutan. Prov: `sent_ha_svar_efter_bilbyte`, `byte_under_sparandet` |
| R17 | Fel som kommer efter bilbyte visas ingenstans. | L | M | Löst: ruta med regnr. Prov: `alert_vid_annan_resa`. Kvar: byte till annan sida under väntan är tyst (fråga till PO) |
| R18 | Sparandet får 5xx: servern kan ha sparat. | L | M | Löst: "osäkert". Prov: `serverfel_sparande` |

#20 och #21 ingår inte (dialog.md), deras risker har tagits bort.

## Hur #19 bevisas

`.team/issue-19/prov/kor.sh`: byggd web-image, riktigt API, låtsas-HA (`api/tests/fake_ha.py`), resorna läses tillbaka genom API:t. Chromium 26 fall, WebKit 2, ett långsamt fall med riktig force. Cirka 1 minut utan bygge. `page.route` används bara där ett riktigt HA inte kan ge svaret (504 med HTML, nätfel, fel på `/trips`) eller skulle kosta 35 s (`start_andra_vagen`). Ticket 02 får egna fall för övriga sidor.
