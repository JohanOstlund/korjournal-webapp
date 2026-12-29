Kan mergas utan granskning: nej, det går inte längre att starta en resa utan mätarställning i webben (obekräftat antagande), och inloggningssidans felvisning ändras.

# Sprint issue-19: ingen resa utan mätarställning i tysthet

## Antaganden att verifiera
1. Ingen behöver **starta** en resa utan startvärde i webben. Den som saknar Home Assistant fyller i värdet.
2. Redigera räcker som väg att **avsluta** utan värde; ingen egen knapp. Sluttiden får inte ligga i samma minut som starten.
3. Det går bra att vänta upp till cirka 70 s när HA hänger, innan webben ber om värdet.
4. Releasenivån är `patch`. Räknar du 1 som att något slutar fungera, höj till `major`.

## Byggt
- **01, klar:** start och avslut sparar inget utan mätarställning, och webben säger varför. Fälten töms efter resan, `12 345` blir 12345, inget fel försvinner tyst vid byte av bil eller sida, och proxyn väntar 180 s i stället för 30.
- **02, klar:** mallar, inställningar, admin och inloggning visar felsvar i klartext. Redigera och Ta bort säger till när servern inte svarar.

Två fel som issuet inte nämnde hittades och rättades: ett gammalt startvärde kunde återanvändas för nästa resa, och den tvingade avläsningen kunde aldrig lyckas direkt mot webben. #20 och #21 togs inte med (annan del av koden). Ticket 01 tog tre granskningsvarv.

## Driftsättning
Web-imagen måste byggas om (tidsgränsen bakas in vid bygget). API och databas är orörda.

## Öppna risker
- HA kan fortfarande svara med ett gammalt värde, så att resan får 0 km. Testaren bedömer risken som hög, PO fyndet som medel (API:t ber redan om färskt värde; hur ofta det händer är inte mätt).
- Inte provat mot riktigt Home Assistant, genom nginx eller på iPhone (WebKit, två fall).
- Webben har inga tester i CI. Provet i `.team/issue-19/prov/` körs inte igen.

## Verifiering (4a33c02; därefter bara dokument)
Webbprov 42 av 42, web-bygget grönt, `ci-smoke` och 223 API-tester gröna (54bf88e, `api/` oförändrad sedan dess).
Ändrade dokument: README.md, CHANGELOG.md.

## Förslag att granska
Inga nya issues.

## Nytt i backloggen
10 rader, varav 3 `medel` (`12.345,6` sparas som 12,345; nginx bryter avläsningen efter 60 s; gammalt värde från HA): [docs/backlog/issue-19.md](../../docs/backlog/issue-19.md). Inga rader borttagna.

## Så justerar du
Ändra spec eller tickets i `.scratch/issue-19/` eller filerna i `.team/issue-19/`, eller skriv i `feedback.md`, och kör `/ai-team:sprint issue-19`.

## Release
- Webben startar eller avslutar inte längre en resa utan mätarställning i tysthet. Går värdet inte att hämta från Home Assistant visar den varför och ber dig fylla i det.
- Utan Home Assistant måste du nu fylla i mätarställningen för att starta en resa i webben. En pågående resa kan avslutas utan värde under Redigera.
- Förra resans mätarställningar ligger inte längre kvar i fälten.
- `12 345` sparas nu som 12345, inte som 12.
- Hämtning som tar mer än 30 sekunder bryts inte längre när du går direkt mot webben.
- Får du inget svar när en resa sparas, ändras eller tas bort säger webben att det är osäkert om det gick igenom.
- Felmeddelanden visas som vanlig text i stället för rå kod.
