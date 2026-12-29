# 01: Orimliga värden i resor och mallar ger 422

**What to build:** Den som skickar orimliga tal, tidpunkter eller texter till en resa eller mall får `422` som pekar ut fältet, och inget sparas. Redan sparade udda resor går att avsluta, visa, exportera och rätta. Ger de gemensamma reglerna och felsvaret som 02 och 03 bygger på. Se specens Acceptanskriterier 1-7 och 20.

**Blocked by:** None (can start immediately)

**Status:** klar

**Dokument:** README (Resor, Mallar), CHANGELOG (`Unreleased`), `docs/backlog/issue-17.md` (raden om övre gräns borttagen).

- [x] `NaN`, `Infinity`, `"nan"`, `"inf"`, `1e309` i mätarställning och sträcka: `422`, inget sparat.
- [x] Gränserna 0 och 10 000 000 godtas, `-5` och `10000000.1` nekas; negativ sträcka i en resa ger fortsatt `400`.
- [x] Tidpunkter som inte går att räkna om till UTC: `422`; ingen årsgräns i övrigt.
- [x] För långa texter, ensamt surrogat och `NaN` i textfält: `422`, även oinloggad.
- [x] Ingen indatamodell har kvar en oskyddad strängtyp; ensamt surrogat mot oinloggad `/auth/login` ger `422`.
- [x] Valideringsfel har `type`, `loc`, `msg` och ekar inte värdet.
- [x] Resa med sparad start `-5`: avsluta, lista, CSV, PDF och rättning fungerar.
- [x] README och CHANGELOG uppdaterade; raden om övre gräns för km tas bort ur `docs/backlog/issue-17.md`.
