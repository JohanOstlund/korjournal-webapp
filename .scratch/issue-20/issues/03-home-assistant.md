# 03: Home Assistant: oanvändbar token och orimliga värden ger begripligt fel

**What to build:** En token med otillåtna tecken nekas när den sparas och när den används. Ett orimligt mätarvärde från Home Assistant ger `502` och inget värde. Orimlig väntetid och för långa HA-inställningar avvisas. Se specens Acceptanskriterier 14-19 och 25-26.

**Blocked by:** 01

**Redan i 01:** längdgränserna för token-, konto- och HA-fälten. Kriterierna nedan gäller fortfarande och ska visas här.

**Status:** pågår

**Dokument:** README (Home Assistant, felsökningen), CHANGELOG (`Unreleased`), `docs/backlog/issue-23.md` (raden om felsökningen borttagen).

- [x] Token med icke utskrivbar ASCII: `400` vid sparning, tidigare token kvar.
- [x] Redan sparad token och `HA_TOKEN`: `400` vid poll och force utan anrop till HA.
- [x] HA-värde under 0 eller över 10 000 000: `502`; `0`, `-0.0`, `10000000` godtas.
- [x] `wait_seconds` utanför 0-120: `422` utan anrop till HA.
- [x] För långa HA-inställningar: `400` eller `422`, inget sparat.
- [x] `force_data_json` med ensamt surrogat i nyckel eller värde: `400`, inget sparat, `GET /settings` fortsatt `200`.
- [x] `ha_vehicle_reg` som blir längre än 64 tecken som versaler (64 `ß`): `400` eller `422`, inget sparat.
- [x] README (HA-avsnittet, även felsökningen som bara nämner `HA_TOKEN`) och CHANGELOG uppdaterade; den raden tas bort ur `docs/backlog/issue-23.md`.
- [ ] För djupt nästlad `force_data_json`: `400`, inget sparat.
- [ ] HA-svar som inte går att tolka (jättelikt tal, extremt djup JSON): `502`.
- [ ] `HA_TOKEN` trimmas från blanksteg och radbrytning i ändarna.
