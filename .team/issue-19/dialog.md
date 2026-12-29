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
