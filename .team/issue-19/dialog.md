# Dialog issue-19

## po: grillning runda 1 (issue #19)

Paket: bara #19. #20 (indatavalidering i API:t) och #21 (PDF-exporten) rör inte webben.

Beslutsträd (rekommendationer tills arkitekt och testare svarat):

1. Inget värde (tomt fält, HA gav inget) -> ingen resa sparas tyst. Start och slut lika.
   - "Spara utan mätarställning?" erbjuds som ett aktivt val (confirm, Avbryt ber om värdet). Skäl: utan HA alls får ingen spärras, och nästa starts värde fyller förra resans slut.
   - HA-felet: API:ets `detail` ordagrant. Nätfel: egen svensk text. Ingen egen gren för "inte konfigurerat".
2. Annan bil än den kopplade: oförändrat (spärr, befintlig text). Misslyckad läsning av /settings täcks av 1 (409 med detail).
3. Fälten för start- och slutvärde töms efter lyckad start/avslut. Idag ligger startvärdet kvar och återanvänds vid nästa start i samma sidvisning utan att HA frågas (läst i koden, inte kört). Ingår.
4. Startvägar i webben: bara Starta resa (mall fyller bara i fälten, PWA-genvägen går till /). API-anrop från HA ingår inte.
5. Rå JSON: en gemensam tolkning av felsvar (`detail` som text eller 422-lista) på alla ställen i webben. Ingår.
6. Utanför: HA svarar med ett gammalt värde; API:et oförändrat.

Storlek: 2-3 tickets.

## Paketval (facilitator)
PO och arkitekt: nej till #20 (API-validering) och #21 (PDF). Testaren föreslog #20 för felvisningens skull. PO och arkitekt äger omfattningen och säger nej; #19 ändrar bara hur webben visar `detail`, inte API:ts svar. Beslut: inget paket. Raden `paket=` borttagen ur registreringen.

## po: beslut runda 2

- a) Ingen knapp och ingen confirm; testarens väg. Redigera kan redan avsluta utan slutvärde, och nästa start fyller i det. Beskedet hänvisar dit. Valt bort: arkitektens knapp (mer tillstånd och risken att gälla fel resa) och min confirm. Arkitektens beslut 3 utgår. Start utan värde går inte i webben.
- b) Annan bil oförändrat. Utan HA samma väg, med svensk text.
- c) Proxyns tidsgräns och tömning av fälten ingår. Slutfältet töms även när den visade pågående resan byts, och kortet visar bara sparat startvärde.
- d) F4 och F5 ja. F6: vid dubbelt fel visas den vanliga avläsningens fel (arkitekten), inte "det sista"; vid start är de olika. Ej tolkbart svar: `HTTP <status>`.
- e) Övriga sidor i ticket 02. R10 (`12 345`) tas med i 01: ett par rader, och fler kommer att skriva värdet för hand.
- nginx-grinden (`proxy_read_timeout`) ingår inte: kräver driftsättning med sudo, och felet ger ett gammalt värde, inte en resa utan värde. Förslag vid avslutningen (allvar medel, obekräftat hur ofta force tar över 60 s).

Spec och tickets: `.scratch/issue-19/`.

## po: svar till testaren

- Sparat slutvärde avslutar resan även för annan bil än den kopplade. Inskrivet i kriteriet.
- R13 (startvärde kvar vid bilbyte): accepteras, värdet syns i fältet. Att tömma vid bilbyte skulle radera det föraren skrivit före regnumret.

## po: efter granskningen av ticket 01

- Uteblivet svar vid sparandet: servern kan ha sparat, så texten säger att det är osäkert och ber föraren ladda om och kontrollera. Gäller start och avslut.
- R9 omprövad: kortets mätarfält spärras medan start eller avslut pågår. Väntan är nu upp till cirka 70 s, och ett värde skrivet då raderades.

## po: granskarens STOPP och R18

- Byter kortet under väntan sägs även HA-felet i en alert med regnr (granskaren). Testarens "bara sparfel" valt bort: föraren kan annars tro att resan avslutats.
- R18: 5xx vid start eller avslut ger samma "osäkert om resan sparades". Alla 5xx, inte bara 502/504: webbens vidarebefordran svarar 500 när den bryter.

## Ticket 01, varv 3 (facilitator)
Granskare varv 2: STOPP, startvärdet töms inte när föraren byter bil under avslutet. Testare: fel sägs inte om föraren byter sida under väntan; rekommenderat rätta om koden ändå rörs. Beslut: båda rättas i tredje varvet (det andra följer av kriteriet att inget fel försvinner tyst). PO bekräftar vid demot.

## po: demo ticket 01

- Godkänd på 5c953c2. Fel efter sidbyte sägs i en ruta: bekräftat. Att ett lyckat avslut tömmer även ett startvärde för en annan bil accepteras (fältet syns tomt). Båda inskrivna i specen.
- Ticket 02 avgränsad: bara feltexterna, inget av skyddet kring resors sparande.
- Till avslutningen (inte nytt, inte rättat): `12.345,6` sparas som 12,345 utan varning (bedöms medel: fel mätarställning i journalen); `-5` godtas; engelska felsvar ("Not authenticated", "Trip already finished").

## po: ticket 02

- Spara och ta bort under Redigera utan svar tas med i 02 (arkitekten): utvägen vi hänvisar till får inte vara tyst. Bara ett felbesked, inget annat av skyddet i 01.
- Sidornas laddfel lämnas utanför (testaren). Till avslutningen, låg.

## po: avslutning

- Ticket 02 godkänd på 4a33c02.
- Inga issues: inget högt fynd, inget medel eller högt som sprinten infört, inget ogjort. Resten i `docs/backlog/issue-19.md`.
- Kan mergas utan granskning: nej. Testarens risk R11 (HA svarar med gammalt värde) är hög och öppen, start utan mätarställning går inte längre i webben (obekräftat antagande), och inloggningssidans felvisning ändras.
- Releasenivå: patch. Det är en rättning; att lämna fältet tomt har alltid betytt "hämta från Home Assistant", och för annan bil fylls värdet redan i för hand. Människan kan höja den om någon medvetet sparar utan värde.

## po: allvar för R11 (gammalt värde från HA)

- Medel, inte hög: force följs redan av `<domain>/update`, övrigt kräver att force faller eller att integrationen släpar, och hur ofta det händer är inte mätt. Vid tvekan gäller den lägre nivån. Rad i backloggen, inget issue.
- Mergebedömningen är fortfarande nej, på de två andra skälen (start utan mätarställning går inte längre, inloggningssidans felvisning ändras). R11 räknas inte längre som hög öppen risk.
