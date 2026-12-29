# Design issue-21

All kod hör hemma i `api/app/pdf.py`. Datamodell, migreringar, endpoint, webb, `Dockerfile` och `requirements.txt` ändras inte. Mätt med reportlab 4.2.2 och pypdf 7.4.2 (Python 3.13 lokalt; CI och image har 3.12).

## Orsak
- `LongTable(..., splitByRow=1)` (`pdf.py:150`) delar bara mellan rader. En rad högre än en sida ger `LayoutError`, och därmed 500 för hela året. Alla celler kan utlösa det, men bara syfte och adresser når dit: 190 tecken förare och 32 tecken regnr (kolumnernas längd i `models.py`) ryms.
- `Helvetica` är ett inbyggt PDF-typsnitt med bara Latin-1-tecken (ungefär). Övriga blir `■`.

## Beslut 1: dela raden bara när den inte ryms på en hel sida
| Alternativ | Resultat |
|---|---|
| A. `splitInRow=1` på `LongTable` | Inga fel, ingen text tappad. Men en **vanlig** kort rad som är först i sin månad kan delas mitt i när månaden börjar längst ned på en sida (återgång från 1.5.0 i CHANGELOG) |
| **B. Liten underklass av `LongTable` (valt)** | Som A, men en rad som ryms på en sida delas aldrig |
| C. Längdgräns på fritext | Hjälper inte sparade rader. Gränsen i dag är 989 tecken syfte med vanliga ord (`risks.md`). Avvisat |
| D. Egen uppdelning i fortsättningsrader | Mer kod, ingen vinst för läsaren. Avvisat |

Skiss (`full_height` = `doc.height` minus ramens 12 punkters innermarginal):

```python
class _TripTable(LongTable):
    def split(self, availWidth, availHeight):
        parts = super().split(availWidth, availHeight)
        if parts or sum(self._rowHeights[:2]) <= full_height:   # rubrik + första raden
            return parts
        self.splitInRow = 1
        parts = super().split(availWidth, availHeight)
        for table in (self, *parts):    # delarna ärver 1 och skulle annars dela vanliga rader
            table.splitInRow = 0
        return parts
```

Rättat efter granskning: första skissen återställde bara `self`, så vanliga resor efter en lång kunde delas. Mina mätningar nedan hade inget sådant läge. Provet behöver en lång resa följd av vanliga resor över en sidbrytning.

Underklassen skapas om av reportlab med samma konstruktor, så höjden ska vara en konstant eller ett klassattribut, inte ett nytt konstruktorargument. `_rowHeights` är internt i reportlab; versionen är låst och sömmens tester fångar ett byte.

Mätt med B:
- 120 lägen (0–23 rader före × fem längder) och 240 längder runt sidgränsen: inga fel, ingen text borta, ingen kort rad delad.
- 10 000 tecken i syfte och båda adresserna samtidigt: 25 sidor, 2,7 s.
- 10 000 radbrytningar, eller 10 000 blanksteg: en sida (blanktecken slås ihop, som i dag). `"a\n"` × 5000: 7 sidor.
- 65 000 tecken (ryms i `TEXT`, kan vara sparat före #20): 53 sidor, 12 s. Tiden växer kvadratiskt med en rads längd men linjärt med antalet rader, 0,1–0,4 s per resa med 10 000 tecken (100 sådana resor: 810 sidor, 9 s). Underklassen är inte långsammare än A i testarens svep.
- 1000 vanliga resor: 60 sidor, cirka 1 s, som i dag.

Känt utseende: tabellrubriken upprepas mitt på sidan ovanför den långa raden, och fortsättningen på nästa sida har tomma celler i övriga kolumner. Accepteras.

## Beslut 2: Liberation Sans, incheckad
| | Liberation Sans 2.1.5 | DejaVu Sans 2.37 |
|---|---|---|
| Bredd | samma som Helvetica: 300 resor gav **samma text och sidindelning** | bredare: annan sidindelning, `Mätarställning start` blir 102 pt i en cell på 77 (i dag 83) |
| Tecken | all latin till U+024F, vietnamesiska, polytonisk grekiska, kyrilliska och hebreiska, i både normal och fet. Saknas: 8 arkaiska grekiska tecken, 24 i kyrilliskans tillägg (U+0500–052F), 9 i U+1E00–1EFF | dessutom arabiska (utan rätt formning), `✓` och fler symboler |
| Emoji, kinesiska | nej | nej (några äldre symboler finns, som `☺`) |
| Storlek normal + fet | 825 kB (424 kB packat) | 1 463 kB |
| Licens | SIL OFL 1.1 | Bitstream Vera, fri |

Liberation väljs för att vanliga journaler ser ut precis som förut. Vera, som följer med reportlab, saknar `ź`.

**Incheckad fil, inte apt-paket.** CI och `scripts/test-api.sh` kör utanför imagen, så ett paket i `Dockerfile` skulle inte provas där och ge en miljöberoende app. `COPY app ./app` tar med filerna utan ändring.

- `api/app/fonts/`: `LiberationSans-Regular.ttf`, `LiberationSans-Bold.ttf`, `LICENSE` (OFL kräver att den följer med). Oförändrade filer från utgåva 2.1.5 på github.com/liberationfonts/liberation-fonts.
- sha256: Regular `76d04c18ea243f426b7de1f3ad208e927008f961dc5945e5aad352d0dfde8ee8`, Bold `788abee4c806d660e8aee46689dd8540cd4bb98da03dcc9d171ce3efd99a9173`.
- Registreras en gång när modulen laddas, med sökväg från `Path(__file__)`. Aldrig bara ett filnamn (reportlab letar då även i systemets mappar) och **ingen reserv till Helvetica när filen saknas**. Saknas den startar inte API:t, så felet syns direkt (`ci-smoke.sh`).
- **Inbäddningen görs under ett lås.** Endpointen körs i trådar och det registrerade `TTFont`-objektet delas av alla exporter. `addObjects` läser typsnittsfilen med en gemensam filposition, så samtidiga exporter kunde ge 500 eller ett trasigt typsnitt (7 av 1500 i testarens belastningsprov). `_LockedTTFont` har ett lås som är gemensamt för normal och fet; resten av exporten körs parallellt. Med lås: 1500 av 1500 rätt. Min tidigare kontroll (60 exporter i 8 trådar) var för liten för att visa felet.
  - Bortvalt: lås runt hela exporten (en lång export skulle stoppa alla andra) och ett typsnitt per export (filen läses om varje gång, och reportlabs register är globalt).
- `registerFontFamily` behövs, och **alla** `Helvetica` byts: stilar, tabellrubrik och sidnumret i `_page_fn`. Enda undantaget är reserven i beslut 3.
- En PDF med en resa växer från 3 till 42 kB, 1000 resor från 116 till 155 kB.

## Beslut 3: tecken som Liberation saknar skrivs med Helvetica, som i dag
Med ett TTF-typsnitt använder reportlab inga reservtypsnitt: `✓ ★ ☎ ①` blir tomma rutor och NUL i utdraget. Med `Helvetica` väljer reportlab själv Symbol eller ZapfDingbats, och `■` när inget har tecknet. `_text()` märker därför bara ut de tecken som saknas. Ingen egen symboltabell och ingen egen `■`-ersättning behövs.

```python
text = unicodedata.normalize("NFC", str(value or "")).translate(_REPLACE)
return "".join(
    escape("".join(run)) if known else f'<font name="Helvetica">{escape("".join(run))}</font>'
    for known, run in groupby(text, lambda c: ord(c) in _GLYPHS or c.isspace())
)
```
- `_GLYPHS` är Regular-typsnittets `face.charToGlyph`. `_REPLACE` tar bort U+FE0E, U+FE0F och U+FEFF, och gör U+2011 till `-`.
- **NFC** gör `o` + U+0301 till `ó`. Utan det placerar reportlab inte accenten efter bokstaven, och radbrytningen kan skilja dem åt. Bara PDF:en normaliseras, inte sparade data eller CSV. Tester jämför med NFC-text.

Kostnad: cirka sex rader, inget nytt beroende, ingen ny fil. Mätt:
- Alla tecken i U+0021–2FFF och U+F001–FFFD (utom privata och oanvända): 528 gick att läsa förut, 2358 nu. 225 av de gamla kommer via reserven. Av de 528 läses tre inte ordagrant: U+2126 (ohm) blir `Ω` genom NFC och ser likadant ut, och vinkelparenteserna U+2329 och U+232A blir `■`. Accepteras.
- `"✓"` × 10 000 i tre fält: 8 s. Kinesiska tecken × 10 000 i tre fält: 12 s. 1000 vanliga resor: 1 s, som förut.

Emoji, kinesiska och arabiska blir `■` som i dag. Reservtecknen bäddas inte in, precis som i dag: Symbol och ZapfDingbats hör till PDF:ens standardtypsnitt.

Följd för proven: text utan reservtecken ritas bara med inbäddad Liberation. Med `■` eller en symbol används även ZapfDingbats eller Symbol, som inte är inbäddade. `prov/glyfer.py` räknar dem som saknade och körs därför på en PDF utan sådana tecken.

## Sömmar
En befintlig: `GET /exports/journal.pdf`, läst med `api/tests/pdftext.py`, i en egen testfil under `api/tests/`. Den räcker för allt, även sparade långa rader. Ingen ny söm; `_TripTable` och typsnittet är interna.

`render_journal_pdf(rows)` är ett internt anrop som får användas för svepet över sidlägen, om testaren tycker att det blir för långsamt genom API:t. `pdf_text` lägger blanksteg mellan sidor; jämför med `utan_blanksteg`.

Inga enhetstester mot `pdf.py` i repots svit.

**Inget nytt testberoende.** `fonttools` behövs inte i `requirements-dev.txt`: med beslut 3 blir ett saknat tecken `■` i utdraget, och utan beslutet NUL, så ordagrann text räcker som bevis. Att typsnittet är inbäddat syns med pypdf (`/FontFile2` i sidans typsnitt). Testarens `prov/glyfer.py` används i provet mot byggd image, med `fonttools` i provets egen miljö. Den ser inte `■` som ett fel, så provet jämför även texten.

Imagen: bygg, exportera en PDF med "Łódź" i alla fritextfält och kontrollera glyferna, eftersom CI inte bygger den.

## Verifiering
`ci.yml` saknar `paths`, så båda jobben körs alltid. Kommandona i `board.md` stämmer med filen:
- api, i `api/`: `pip install -r requirements-dev.txt`, `../scripts/ci-smoke.sh`, `python -m pytest`. Lokalt från roten: `PYTHON=<venv>/bin/python scripts/test-api.sh`.
- web, i `web/`: `npm ci`, `npm run build` med `NEXT_PUBLIC_API_URL=/api`.
- Utöver CI: `docker build api`. `docker-publish` körs bara på taggar.

## PR #32 (`team/issue-20`)
Mergad till `main` 2026-12-29. Vår branch går ihop med `main` utan konflikt (provat med `git merge-tree` på c655109). Svitens slutkörning görs med `main` inmergad, eftersom #32 ändrar indatagränserna i `main.py`.

README får en rad om typsnittets licens i avsnittet Licens, efter `MIT`. Den går också ihop utan konflikt.

## Backloggen
- `docs/backlog/` på den här branchen: inget fynd rör `pdf.py`, `test_export.py` eller typsnitt.
- På #32:s branch, `issue-20.md`: år före 1000 grupperas per dag i PDF:en. **Låt stå**: rättas i `main.py`, som #32 har öppen.
- Samma fil: olåsta beroenden. **Låt stå**: `reportlab` är redan låst.

## ADR
Ingen. Typsnitt och radbrytning är billiga att byta och påverkar bara `pdf.py`.
