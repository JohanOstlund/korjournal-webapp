# 03: Home Assistant: oanvändbar token och orimliga värden ger begripligt fel

**What to build:** En token med otillåtna tecken nekas när den sparas och när den används. Ett orimligt mätarvärde från Home Assistant ger `502` och inget värde. Orimlig väntetid och för långa HA-inställningar avvisas. Se specens Acceptanskriterier 14-19.

**Blocked by:** 01

**Redan i 01:** längdgränserna för token-, konto- och HA-fälten. Kriterierna nedan gäller fortfarande och ska visas här.

**Status:** pågår

- [ ] Token med icke utskrivbar ASCII: `400` vid sparning, tidigare token kvar.
- [ ] Redan sparad token och `HA_TOKEN`: `400` vid poll och force utan anrop till HA.
- [ ] HA-värde under 0 eller över 10 000 000: `502`; `0`, `-0.0`, `10000000` godtas.
- [ ] `wait_seconds` utanför 0-120: `422` utan anrop till HA.
- [ ] För långa HA-inställningar: `400` eller `422`, inget sparat.
- [ ] `force_data_json` med ensamt surrogat i nyckel eller värde: `400`, inget sparat, `GET /settings` fortsatt `200`.
- [ ] `ha_vehicle_reg` som blir längre än 64 tecken som versaler (64 `ß`): `400` eller `422`, inget sparat.
- [ ] README (HA-avsnittet, även felsökningen som bara nämner `HA_TOKEN`) och CHANGELOG uppdaterade; den raden tas bort ur `docs/backlog/issue-23.md`.
