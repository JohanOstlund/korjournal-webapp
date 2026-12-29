# 02: Orimliga värden i export, API-token och konton ger 400 eller 422

**What to build:** Ett omöjligt exportår, en orimlig giltighetstid, ett för långt tokennamn, användarnamn eller lösenord ger ett begripligt fel. Konton med ett långt lösenord sedan tidigare kan fortfarande logga in. Se specens Acceptanskriterier 8-13 och 21-24.

**Blocked by:** 01

**Redan i 01:** längdgränserna för token-, konto- och HA-fälten. Kriterierna nedan gäller fortfarande och ska visas här.

**Status:** klar

**Dokument:** README (Autentisering, Resor, Mallar, Export, Home Assistant), CHANGELOG (`Unreleased`).

- [x] `year` utanför 1-9998 ger `422` i CSV och PDF, även `year=0`.
- [x] `expires_days` över 36500 ger `422`.
- [x] Tokennamn och `scope` över 100 tecken samt för långt användarnamn ger `422`.
- [x] Nytt lösenord över 72 byte ger `400` eller `422`; 72 byte går att logga in med.
- [x] Hash gjord av de första 72 byten: inloggning med hela lösenordet ger `200`, fel lösenord `401`.
- [x] Mall ändrad till tomt namn när en annan redan har det: `400`, inte `500`.
- [x] NUL-tecken i någon sträng i indatamodellerna (resor, mallar, token, konton, HA): `422`, inget sparat.
- [x] README och CHANGELOG uppdaterade.
- [x] `vehicle` med NUL i `GET /trips`, CSV och PDF: `422`.
- [x] En mall räknas inte som sin egen dubblett: `Kund` till `kund` och `" "` till tomt namn ger `200`.
- [x] README och CHANGELOG säger att NUL-regeln gäller textfält i JSON-kroppen och `vehicle` (inte `force_data_json`).
