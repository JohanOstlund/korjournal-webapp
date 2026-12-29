# 02: Latin, nutida grekiska och kyrilliska går att läsa i PDF:en

**What to build:** Namn och orter med latinska, nutida grekiska och kyrilliska (U+0400–04FF) bokstäver går att läsa; symboler som går att läsa i dag gör det fortfarande, övriga tecken blir `■`. Typsnittet följer med appen (Liberation Sans, med licens), och journalen ser i övrigt ut som förut. Se specens "Tecken", "Oförändrat" och "Leverans".

**Blocked by:** 01

**Status:** öppen

- [ ] `Łódź`, `Źródlana`, `Plzeň`, `Šiauliai`, `Rīga`, `Θεσσαλονίκη`, `Київ` i syfte, förare, adresser och regnr går att läsa.
- [ ] `o` följt av U+0301 går att läsa som `ó`.
- [ ] `✓ ★ ☎ ①` går att läsa ur textutdraget, som i dag (inga tomma rutor eller NUL). Vinkelparenteserna U+2329/232A får bli `■`.
- [ ] Emoji, kinesisk och arabisk text: 200, `■` för varje sådant tecken (inget NUL), övrig text oförändrad.
- [ ] `2025-03-01`, `ABC123` och `MMM99M` står var för sig hela på en rad.
- [ ] Typsnittet är inbäddat i PDF:en; för text utan reservtecken (`■` eller symboler) används inget annat.
- [ ] Byggd API-image: PDF med `Łódź` ger 200, namnet går att läsa och glyferna är riktiga (glyfprov i egen miljö, inget nytt beroende i repot).
- [ ] Typsnittets licens följer med i repot och imagen.
- [ ] Testerna från 01 och befintliga exportprov gröna.
- [ ] CHANGELOG: en rad under Unreleased / Fixed.

## Acceptanstester (testare)

Commit 51c364f, `api/tests/test_export_pdf.py`.

`PYTHON=<venv>/bin/python scripts/test-api.sh tests/test_export_pdf.py tests/test_export.py`

- Nu (pdf.py som 26c6ce8): **19 röda, 50 gröna**. Röda: namnen per fält och i regnr, hela alfabeten, kombinerande accenter, symboler bredvid annan text, U+2011/U+FEFF/U+FE0E, inbäddad Liberation Sans.
- Gröna vakter: `■` för 😀, kinesiska och arabiska; datum och regnr obrutna.
- Tillfällig kopia med Liberation 2.1.5 och designens `_text()`: 69 gröna.

## Manuell checklista (testaren, efter bygget)

Image (CI bygger den inte):
- [ ] `docker build api` går igenom; `ls /app/app/fonts` i imagen visar Regular, Bold och `LICENSE`.
- [ ] Mot byggd image och MariaDB: PDF med `Łódź` i syfte, förare, adresser och regnr ger 200; texten stämmer.
- [ ] `prov/glyfer.py` på den PDF:en, utan `■` och symboler (fonttools i provets venv): inga saknade glyfer, inget reservtypsnitt.
- [ ] Mot byggd image: en andra PDF med `✓ ✔ ★ ❤️ ☎ ✈ ① ⇒` går att läsa ur texten.
- [ ] En tillfällig kopia utan typsnittsfilen: API:t startar inte (ingen tyst reserv till Helvetica).

Licens och filer:
- [ ] `LICENSE` är SIL OFL 1.1, oförändrad från utgåva 2.1.5, och incheckad bredvid typsnitten.
- [ ] sha256 för de incheckade TTF-filerna stämmer med `design.md`.

Oförändrat utseende:
- [ ] Samma journal (cirka 300 resor) före och efter: samma sidantal och samma text per sida.
- [ ] `prov/radbryt.py` utan undantag, tappad text eller delad vanlig resa.
