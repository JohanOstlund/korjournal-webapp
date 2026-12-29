# 02: Felsvar i klartext på övriga sidor

**What to build:** Admin, mallar, inställningar (spara och testknapparna) och inloggning visar felsvar som text, med samma tolkning som i 01. Bara texten ändras: texten om osäkert sparande, spärrade fält och rutan vid sidbyte gäller resor och ingår inte här. Lyckade svar visas som i dag.

**Blocked by:** 01

**Status:** öppen

- [ ] Varje sida visar `detail` utan klamrar eller nyckelnamn.
- [ ] 422-lista visas som fält och meddelande, utan det inskickade värdet.
- [ ] Svar som inte är JSON visas som `HTTP <status>`, nätfel som text.
- [ ] CHANGELOG.
