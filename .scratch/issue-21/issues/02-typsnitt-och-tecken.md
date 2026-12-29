# 02: Latin, nutida grekiska och kyrilliska går att läsa i PDF:en

**What to build:** Namn och orter med latinska, nutida grekiska och kyrilliska (U+0400–04FF) bokstäver går att läsa; symboler som går att läsa i dag gör det fortfarande, övriga tecken blir `■`. Typsnittet följer med appen (Liberation Sans, med licens), och journalen ser i övrigt ut som förut. Se specens "Tecken", "Oförändrat" och "Leverans".

**Blocked by:** 01

**Status:** klar

- [x] `Łódź`, `Źródlana`, `Plzeň`, `Šiauliai`, `Rīga`, `Θεσσαλονίκη`, `Київ` i syfte, förare, adresser och regnr går att läsa.
- [x] `o` följt av U+0301 går att läsa som `ó`.
- [x] `✓ ★ ☎ ①` går att läsa ur textutdraget, som i dag (inga tomma rutor eller NUL). Vinkelparenteserna U+2329/232A får bli `■`.
- [x] Emoji, kinesisk och arabisk text: 200, `■` för varje sådant tecken (inget NUL), övrig text oförändrad.
- [x] `2025-03-01`, `ABC123` och `MMM99M` står var för sig hela på en rad.
- [x] Typsnittet är inbäddat i PDF:en; för text utan reservtecken (`■` eller symboler) används inget annat.
- [x] Byggd API-image: PDF med `Łódź` ger 200, namnet går att läsa och glyferna är riktiga (glyfprov i egen miljö, inget nytt beroende i repot).
- [x] Typsnittets licens följer med i repot och imagen.
- [x] Testerna från 01 och befintliga exportprov gröna.
- [x] CHANGELOG: en rad under Unreleased / Fixed.

Dokument: CHANGELOG (`Fixed`), `api/app/fonts/LICENSE` följer med typsnitten. README (avsnittet Licens: typsnittets egen licens). Agentinstruktionerna: inget behövdes, de säger inget om typsnitt eller licens.

## Typsnittets källa

`LiberationSans-Regular.ttf`, `LiberationSans-Bold.ttf` och `LICENSE` (SIL OFL 1.1) oförändrade ur `liberation-fonts-ttf-2.1.5.tar.gz`, den officiella utgåvan på github.com/liberationfonts/liberation-fonts (`/files/7261482/`).
- arkiv: `7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0`
- Regular: `76d04c18ea243f426b7de1f3ad208e927008f961dc5945e5aad352d0dfde8ee8` (som i `design.md`)
- Bold: `788abee4c806d660e8aee46689dd8540cd4bb98da03dcc9d171ce3efd99a9173` (som i `design.md`)

Debians paket `fonts-liberation` har andra checksummor och används inte.



## Acceptanstester (testare)

Commit 51c364f, `api/tests/test_export_pdf.py`.

`PYTHON=<venv>/bin/python scripts/test-api.sh tests/test_export_pdf.py tests/test_export.py`

- Nu (pdf.py som 26c6ce8): **19 röda, 50 gröna**. Röda: namnen per fält och i regnr, hela alfabeten, kombinerande accenter, symboler bredvid annan text, U+2011/U+FEFF/U+FE0E, inbäddad Liberation Sans.
- Gröna vakter: `■` för 😀, kinesiska och arabiska; datum och regnr obrutna.
- Tillfällig kopia med Liberation 2.1.5 och designens `_text()`: 69 gröna.

## Manuell checklista (testaren, efter bygget)

Image (CI bygger den inte):
- [x] `docker build api` går igenom; `ls /app/app/fonts` i imagen visar Regular, Bold och `LICENSE`.
- [x] Mot byggd image och MariaDB: PDF med `Łódź` i syfte, förare, adresser och regnr ger 200; texten stämmer.
- [x] `prov/glyfer.py` på den PDF:en, utan `■` och symboler (fonttools i provets venv): inga saknade glyfer, inget reservtypsnitt.
- [x] Mot byggd image: en andra PDF med `✓ ✔ ★ ❤️ ☎ ✈ ① ⇒` går att läsa ur texten.
- [x] En tillfällig kopia utan typsnittsfilen: API:t startar inte (ingen tyst reserv till Helvetica).

Licens och filer:
- [x] `LICENSE` är SIL OFL 1.1, oförändrad från utgåva 2.1.5, och incheckad bredvid typsnitten.
- [x] sha256 för de incheckade TTF-filerna stämmer med `design.md`.

Oförändrat utseende:
- [x] Samma journal (cirka 300 resor) före och efter: samma sidantal och samma text per sida.
- [x] `prov/radbryt.py` utan undantag, tappad text eller delad vanlig resa.

## Verifiering (utvecklare)

Samma träd som committen med typsnittet. Python 3.13 lokalt, 3.12 i imagen.
- `scripts/test-api.sh`: 263 gröna. `ci-smoke.sh`: OK (ledig port, MariaDB 11).
- Imagen: bygger; `/app/app/fonts` har Regular, Bold och `LICENSE`. `Łódź` m.fl. i syfte, förare, adresser och regnr: 200, texten stämmer, inga saknade glyfer enligt `prov/glyfer.py`. Symbolraden läses ur en andra PDF.
- Utan typsnittsfiler (tom tmpfs monterad över `app/fonts` i stället för en kopia utan filen): API:t startar inte, `TTFError` för Regular, exit 1.
- 300 resor före (26c6ce8) och efter: 35 sidor båda, samma text på varje sida.
- `prov/radbryt.py`: 63 journaler (tidsbudget), 0 undantag, 0 tappad text, 0 delade vanliga resor. 100 resor à 10 000 tecken: 826 sidor, 9,7 s.
- Web-jobbet inte kört: `web/` oförändrad.

## Testvarv på c655109 (testare)

Verifiering (api-jobbet, ur `git archive c655109`):
- `scripts/test-api.sh`: 263 gröna (264 s, Python 3.13).
- `scripts/ci-smoke.sh`: exit 0 på ledig port, MariaDB 11.
- Web-jobbet inte kört: `web/` oförändrad.

Checklistan, omprovad oberoende av utvecklaren:
- Imagen (Python 3.12) bygger; `/app/app/fonts` har Regular, Bold och `LICENSE`. sha256 för alla tre är samma som i en egen nedladdning av utgåva 2.1.5.
- Byggd image mot MariaDB: `Łódź` m.fl. i syfte, förare och båda adresserna plus regnr: 200, inga saknade glyfer enligt `prov/glyfer.py`. Symbolraden läses utan `■` eller NUL; 😀, kinesiska och arabiska blir `■`. Inga spårutskrifter.
- Typsnittsfilerna bortflyttade ur en kopia: imagen avslutas med exit 1, `TTFError` för Regular.
- 300 resor före (26c6ce8) och efter: 26 sidor båda och samma text per sida (egna testdata). Sida 1 renderad till bild (pypdfium2): ingen synlig skillnad. PDF:en växer från 61 till 101 kB.

Utforskat:
- `prov/tecken.py` (55 609 tecken, före och efter): inga undantag, inget NUL. Läsbara synliga tecken 527 före, 2272 efter. Tre lästes före men inte efter, alla väntade: U+2126 (blir `Ω`), U+2329 och U+232A (blir `■`).
- `prov/radbryt.py` med typsnittsbyten i texten: 34 journaler (tidsbudget), 0 undantag, 0 delade vanliga resor. En träff på "tappad text" var provets fel (en 190 tecken lång förarcell hamnade mitt i ett ord som delats över två sidor); provet är rättat och journalen går igenom.
- Täta typsnittsbyten (`a✓` × 5000 i tre fält): 10,5 s mot 7,3 s före. 100 resor à 10 000 tecken: 16 s.


### STOPP (granskarens fynd, bekräftat): samtidiga exporter

Två exporter i samma process delar typsnittets filposition när det byggs in: 500 eller trasig PDF. Mitt testvarv ovan missade det.

Rött test `test_samtidiga_exporter_bygger_inte_samma_typsnitt_samtidigt` i commit 68367c7 (undantag från "inga enhetstester mot `pdf.py`"):
- på c655109: rött 8 av 8 körningar, under 1 s;
- tillfällig kopia med ett lås runt `addObjects` i en underklass till `TTFont`: grönt 5 av 5, cirka 2 s.

Belastningsprov (8 trådar, hela PDF:er, `setswitchinterval(1e-5)`, innehållet kontrollerat): c655109 gav 7 undantag av 1500 (`KeyError`, `IndexError`), kopian med lås 1500 av 1500 rätt.

Hela sviten med `main` (3770301, PR #32) inmergad i 68367c7: 591 gröna, 1 röd (det nya testet), 13 min på en hårt belastad dator.

## Rättning av STOPP: samtidiga exporter (utvecklare)

`addObjects` i en underklass till `TTFont` går under ett `threading.Lock`; resten av exporten körs parallellt. Kört på samma träd som rättningens commit (Python 3.13, datorns last cirka 30): `test_export_pdf.py` 41 gröna, `scripts/test-api.sh` 264 gröna, `ci-smoke.sh` OK (ledig port, MariaDB 11).

## Slutverifiering på 5755cd0 (testare): godkänd

Låset (9960911) och `main` (3770301, PR #32) inmergade. Ur `git archive 5755cd0`:
- `scripts/test-api.sh`: 592 gröna (744 s, Python 3.13, hårt belastad dator).
- `scripts/ci-smoke.sh`: exit 0 på ledig port, MariaDB 11.
- Web-jobbet inte kört: `web/` är identisk med `origin/main`.
- Belastningsprov, hela PDF:er, 8 trådar: 1600 av 1600 rätt (c655109: 7 fel av 1500).
- Byggd image mot MariaDB: startar; namnen i alla fält 200 utan saknade glyfer, symboler läsbara, `■` utan NUL; 100 x 2 samtidiga exporter alla 200 med riktiga glyfer; inga spårutskrifter; typsnittsfilernas sha256 oförändrade.

## Godkänd (PO)

Godkänd på `5755cd0`: alla kriterier är belagda av testarens slutverifiering (592 gröna, `ci-smoke.sh`, byggd image mot MariaDB, belastningsprov 1600 av 1600) och granskaren har inget STOPP. CHANGELOG och README stämmer med det användaren märker. Samtidiga exporter, som kom fram i granskningen, är rättade och införda i specen.

Backlogg: raderna om CI-bygget av imagen och tabellrubriken i docs/backlog/issue-21.md.
