# Webben ska inte spara en resa utan mätarställning i tysthet

Issue: #19

## Problem Statement

När Home Assistant inte ger något värde startar eller avslutar webben resan ändå, utan mätarställning och utan att säga något. Föraren upptäcker det ofta först vid deklarationen. Ett värde som ligger kvar i formuläret kan dessutom hamna på nästa resa.

## Solution

Kommer inget värde och fältet är tomt sparas ingenting. Webben visar varför och ber föraren fylla i mätarställningen. Går den inte att läsa av kan en pågående resa avslutas utan värde under Redigera, som i dag, och webben säger det. Felsvar visas som text i stället för rå JSON.

## User Stories

1. Som förare vill jag att resan förblir pågående när mätaren inte kan hämtas vid avslut, så att inget sparas utan att jag vet det.
2. Som förare vill jag att ingen resa startas utan startvärde när hämtningen misslyckas.
3. Som förare vill jag se varför hämtningen misslyckades, på svenska.
4. Som förare utan Home Assistant vill jag få veta att det inte är inställt och kunna fylla i värdet.
5. Som förare som inte kan läsa av mätaren vill jag ändå kunna avsluta resan, medvetet.
6. Som förare vill jag att förra resans värden inte ligger kvar i fälten.
7. Som förare vill jag få veta när servern inte gick att nå, så att jag inte tror att resan sparades.
8. Som användare vill jag att felmeddelanden går att läsa på alla sidor.

## Acceptanskriterier

Bil ABC123, kopplingen gäller den bilen om inget annat står.

- **Avslut, HA-fel:** Given en pågående resa med start 12345,6, ett tomt slutfält och ett HA som svarar 500, when föraren trycker Avsluta, then är resan pågående (`ended_at` tom), inget avslut har skickats, och webben visar `Home Assistant svarade med status 500`, ber om mätarställningen och nämner att resan annars kan avslutas under Redigera.
- **Sedan ifyllt:** When föraren fyller i `12358,1` och trycker Avsluta, then avslutas resan med slutvärde 12358,1 och sträcka 12,5 km, utan att HA frågas.
- **Start:** Given ingen pågående resa, tomt startfält och samma HA-fel, when föraren trycker Starta, then finns ingen ny resa och webben visar samma slags besked (utan Redigera-hänvisningen). With `12345,6` ifyllt startas resan med det värdet.
- **Lyckad hämtning:** Given ett HA som svarar 12358,1, when föraren avslutar med tomt fält, then avslutas resan med 12358,1. Faller den första hämtningsvägen och den andra lyckas sparas värdet utan felbesked.
- **Inte inställt:** Given ingen HA-inställning, when föraren trycker Starta med tomt fält, then finns ingen ny resa och webben säger `Home Assistant är inte fullständigt inställt`, inte den engelska texten.
- **Annan bil:** Given kopplingen på ABC123 och en resa med XYZ789, when fältet är tomt, then stoppas start och avslut med samma text som i dag.
- **Utväg:** Given en pågående resa och HA-fel, when föraren under Redigera sätter Sluttid och sparar, then är resan avslutad utan slutvärde.
- **Sparat slutvärde:** Given en pågående resa med start 12345,6 och redan sparat slutvärde 12350, when föraren trycker Avsluta med tomt fält, then avslutas den med 12350 (4,4 km) och HA frågas inte. Det gäller även en annan bil än den kopplade: den resan stoppas inte.
- **Två resor i följd:** Given att en resa startats med ifyllt `12345,6` och avslutats med `12358,1`, when sidan inte laddats om, then är båda fälten tomma, och nästa Starta hämtar från HA. Varje lyckat avslut tömmer båda fälten, även ett startvärde som skrivits för en annan bil.
- **Byte av resa:** Given ett ifyllt slutfält för ABC123, when bilfiltret byts så att en annan pågående resa visas, then är slutfältet tomt och inget gammalt felbesked visas på kortet.
- **Byte under väntan:** Given att HA-hämtningen pågår, when en annan resa (vid start: ett annat regnr) visas när felet kommer, then säger en ruta (alert) med den ursprungliga resans regnr att den inte sparades och varför. Visas samma resa, även om regnr skrivits i ett tomt filter, står beskedet på kortet. Har föraren bytt sida kommer felet också i en ruta. Inget fel försvinner tyst.
- **Kortet för pågående resa** visar bara resans sparade startvärde; saknas det visas `–`.
- **Mellanslag:** Given `12 345` i ett mätarfält, when det sparas, then sparas 12345.
- **Nätfel:** Given att start- eller avslutsanropet inte får något svar eller får 5xx (till exempel 500, 502, 504), then säger webben vad som hände (servern gick inte att nå, eller `HTTP <status>`/`detail`) och att det är osäkert om resan sparades, ber föraren ladda om sidan och kontrollera, och knappen går att trycka igen.
- **Spärrat fält:** Given att en start eller ett avslut pågår, then går kortets mätarfält inte att skriva i; när det är klart går det igen, och vid misslyckad hämtning får det fokus.
- **Svar som inte är JSON:** Given att hämtningen får 504 med HTML, then visas `HTTP 504`, ingen HTML, och inget sparas.
- **Långsam hämtning:** Given ett HA där force-hämtningen tar minst 35 s, when resan avslutas direkt mot webben (utan nginx), then sparas det nya värdet.
- **Redigera utan svar:** Given att spara eller ta bort en resa under Redigera inte får något svar, then säger webben att servern inte gick att nå och att det är osäkert om ändringen sparades (resan togs bort), och knappen går att trycka igen.
- **Övriga sidor:** Given att API:t svarar fel med `detail` `X`, when admin, mallar, inställningar (spara och testknapparna) eller inloggning får det, then visas `X` utan klamrar eller nyckelnamn. En 422-lista visas som fält och meddelande, utan det inskickade värdet.

## Implementation Decisions

- Bara webben. API, databas och schema är oförändrade: HA-automationer får fortsatt spara utan mätarställning, och förra resans slutvärde fylls i vid nästa start.
- Ingen knapp och ingen dialog för att spara utan värde. Utvägen är Redigera.
- Ett ifyllt fält används direkt. Ett tomt fält frågar HA igen vid varje tryck. Ordningen mellan de två hämtningsvägarna behålls.
- Faller båda vägarna visas felet från den vanliga avläsningen.
- En gemensam tolkning av felsvar: `detail` som text; 422-lista som fält och meddelande; `error` (hastighetsgränsen); annars `HTTP <status>`. Svaret "not configured" får svensk text.
- Beskedet vid misslyckad hämtning visas på start- eller avslutskortet och fältet får fokus. Beskedet hör till den resa försöket gällde (vid avslut resans id) och nollas vid nytt försök. Visas en annan resa när svaret kommer sägs det i en ruta med regnr, både för hämtning och sparande.
- Webbens vidarebefordran till API:t ska tåla minst 180 s (bryter i dag efter 30 s, mätt).
- CHANGELOG under `Unreleased`, och README:s avsnitt om bilar utan Home Assistant: webben ber om värdet även när HA inte svarar. Web-imagen måste byggas om.

## Testing Decisions

- En söm: webbläsare mot byggd web-image, riktigt API och låtsas-HA. Varje fall läser tillbaka resan genom API:t.
- Engångsprov enligt testarens riskfil; avslutsfallet körs först mot nuvarande webb och ska bli rött. Inget testramverk införs.
- Chromium för alla fall, WebKit för issue-exemplet och start.

## Antaganden att verifiera

- Det räcker att Redigera är utvägen för att avsluta utan värde; ingen egen knapp behövs.
- Ingen behöver starta en resa utan startvärde i webben. Den som saknar Home Assistant fyller i värdet.
- Efter ändringen väntar en förare med hängande HA längre (upp till cirka 70 s) innan webben ber om värdet, och det är godtagbart.

## Out of Scope

- HA svarar med ett gammalt värde (resan kan få 0 km).
- nginx-grindens tidsgräns (60 s): kräver driftsättning av nginx. Tas som förslag vid avslutningen.
- Ett startvärde som skrivits innan bilen byts (även via mall) ligger kvar i fältet. Det syns innan resan startas.
- Felbesked när en sida eller lista inte går att ladda (till exempel `GET /admin/users 500`).
- #20 och #21. Utgången session (backlogg issue-15).

## Further Notes

Genom nginx-grinden kan en mycket långsam force-hämtning fortfarande brytas. Då används den vanliga avläsningen, som kan ge ett gammalt värde.
