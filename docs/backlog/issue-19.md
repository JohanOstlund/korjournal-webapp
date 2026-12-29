# Backlogg från sprint issue-19

## Mätarfält

- `medel` **`12.345,6` sparas som 12,345 utan varning** (`web/app/page.tsx`, `tolkaDecimal`). Föraren som skriver punkt som tusentalsavgränsare får fel startvärde i journalen. Åtgärd: avvisa värden med både punkt och komma, eller tolka punkten som avgränsare. kört
- **Text som inte är ett tal lämnar det tidigare värdet kvar** (`web/app/page.tsx`, `DecimalInput`). Den som klistrar in till exempel `km 12358` ser en sak i fältet medan en annan sparas, eller ingen. Åtgärd: nollställ värdet och markera fältet när texten inte går att tolka. läst i koden

## Resor

- `medel` **Svarar Home Assistant med ett gammalt värde sparas resan med 0 km utan varning** (`web/app/page.tsx`, `finishTrip`). Föraren som avslutar i webben innan bilens integration hunnit uppdatera mätaren. API:t ber redan om färskt värde efter force; hur ofta det ändå är gammalt är inte mätt. Åtgärd: säg till när slutvärdet från Home Assistant är lika med startvärdet, och spara först när föraren bekräftat. läst i koden
- `medel` **nginx-grinden bryter force-hämtningen efter 60 s** (`scripts/deploy-access.sh`, `location ^~ /api/`, saknar `proxy_read_timeout`). Föraren utifrån som avslutar en resa: webben går då över till vanlig avläsning, som kan ge mätarställningen från före resan utan varning. Hur ofta force tar över 60 s är inte mätt. Åtgärd: `proxy_read_timeout 180s` för `/api/` och driftsätt nginx. läst i koden
- **Vid 502 eller 504 under Redigera sägs bara `HTTP <status>`** (`web/app/page.tsx`, `saveEdit`, `deleteEdit`). Ändringen kan ha gått igenom utan att föraren får veta att det är osäkert. Åtgärd: samma besked vid 5xx som vid uteblivet svar. kört
- **Medan ett start eller avslut pågår är det andra kortets mätarfält spärrat men knappen går att trycka på** (`web/app/page.tsx`, `starting`, `stopping`). Föraren som byter bil under väntan; resorna sparas rätt. Åtgärd: spärra knappen och fältet på samma villkor. kört
- **Ett sent svar för ett tidigare bilfilter kan skriva över reslistan** (`web/app/page.tsx`, `loadTrips`). Den som byter filter snabbt på långsam uppkoppling ser fel bils resor. Åtgärd: släng svar som inte hör till aktuellt filter. läst i koden

## Felbesked och inloggning

- **Sidor som inte går att ladda visar metod och status, till exempel `GET /admin/users 500`** (`web/app/page.tsx`, `web/app/admin/page.tsx`, `web/app/templates/page.tsx`, `web/app/settings/page.tsx`). Alla användare när API:t svarar fel. Åtgärd: samma feltolkning som när något sparas. läst i koden
- **Efter inloggning hamnar man alltid på `/`** (`web/app/login/page.tsx`, `returnTo`). Den som gick till en annan sida utan session. Åtgärd: gå till `returnTo` när den är en sökväg inom appen. kört
- **Vissa felbesked är på engelska, till exempel `Trip already finished` och `Not authenticated`** (`api/app/main.py`, `finish_trip`, `get_current_user`). Föraren som trycker igen efter ett osäkert avslut, eller vars session gått ut. Åtgärd: svenska texter i API:t. kört
