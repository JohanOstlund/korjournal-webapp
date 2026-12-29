# 02: Latin, nutida grekiska och kyrilliska går att läsa i PDF:en

**What to build:** Namn och orter med latinska, nutida grekiska och kyrilliska (U+0400–04FF) bokstäver går att läsa; övriga tecken blir `■`. Typsnittet följer med appen (Liberation Sans, med licens), och journalen ser i övrigt ut som förut. Se specens "Tecken", "Oförändrat" och "Leverans".

**Blocked by:** 01

**Status:** öppen

- [ ] `Łódź`, `Źródlana`, `Plzeň`, `Šiauliai`, `Rīga`, `Θεσσαλονίκη`, `Київ` i syfte, förare, adresser och regnr går att läsa.
- [ ] `o` följt av U+0301 går att läsa som `ó`.
- [ ] Emoji, kinesisk och arabisk text: 200, `■` för varje sådant tecken (inget NUL), övrig text oförändrad.
- [ ] `2025-03-01`, `ABC123` och `MMM99M` står var för sig hela på en rad.
- [ ] Typsnittet är inbäddat i PDF:en.
- [ ] Byggd API-image: PDF med `Łódź` ger 200, namnet går att läsa och glyferna är riktiga (glyfprov i egen miljö, inget nytt beroende i repot).
- [ ] Typsnittets licens följer med i repot och imagen.
- [ ] Testerna från 01 och befintliga exportprov gröna.
- [ ] CHANGELOG: en rad under Unreleased / Fixed.
