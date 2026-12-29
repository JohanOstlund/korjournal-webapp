# Risker issue-21

## Baslinje (b0d1810-koden, riktig API-process + MariaDB 11, reportlab 4.2.2)

Längsta längd som ger 200; en enda sådan resa fäller hela årets PDF. CSV ger 200 i alla fallen.

| Fält | Gräns |
|---|---|
| syfte, vanliga ord | 989 tecken |
| syfte, ett ord av `a` / `W` | 1239 / 708 |
| start- eller slutadress | 1442 |
| syfte + båda adresserna, lika långa | 417 var |
| förare (max 190), 300 radbrytningar, mätarställning 10 000 000 | ingen 500 |

- Volym: 336 korta resor ger 200 på 0,25 s. 100 resor med syfte 1000 tecken ger 500.
- Tecken: inget av de provade ger 500 (även styrtecken, U+FFFE). Ruta (`■`) i dag: Ł ź, kombinerande accenter, emoji, kyrilliska, delar av grekiska, kinesiska, arabiska, hebreiska, U+0001, U+007F.
- Utanför #21 (rättas av PR #32): förare 191 och regnr 33 tecken ger 500 vid sparandet.

Prov: `prov/test_baslinje.py` (cirka 2,5 min).

## Bevisteknik för tecken

- Helvetica: saknat tecken syns i textutdraget som `■`.
- TTF (DejaVu): saknat tecken blir glyf 0 (.notdef), utdraget ger U+0000. Att "Łódź" går att läsa ur utdraget räcker i praktiken, men säger inget om typsnittet är inbäddat.
- `prov/glyfer.py` går på det som ritas: varje kod i sidans textoperatorer slås upp i det inbäddade typsnittets cmap; glyf 0, tom kontur eller reservtypsnittet ZapfDingbats/Symbol räknas som saknad. Provad på DejaVu och Helvetica. Kräver `fonttools` i `requirements-dev.txt`.

## Risker (S = sannolikhet, K = konsekvens)

| Nr | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | Lång rad fäller fortfarande exporten: kriteriet 6000 syfte uppfylls men inte 3 x 10 000 (gränsen i PR #32) eller redan sparad längre text | med | med | test: 3 x 10 000, en resa |
| R2 | 200 men text saknas eller klipps vid sidbrytning | låg | hög (journalen är underlag) | test: numrerade ord, alla finns kvar; lång rad mellan korta rader, summorna rätt. `splitInRow=1` tappade inget i `prov/radbryt.py` |
| R3 | Lång export tar minuter. Uppmätt med `splitInRow=1`: 3 x 10 000 3 s; 100 rader à 10 000 12 s; 336 rader 39 s; 3 x 65 000 137 s (webbens proxy bryter vid 180 s) | låg | låg | fråga 3 |
| R4 | Grön svit på utvecklingsdatorn (har DejaVu i `/usr/share/fonts`) men imagen `python:3.12-slim` saknar typsnittet | med | hög (all PDF-export död) | design: filen i repot, sökväg relativt modulen, ingen tyst reserv; prov i byggd image |
| R5 | Bara syftet får nytt typsnitt: förare, regnr, adresser (egen `<font>`-tagg) blir kvar | låg | med | test: tecknen i alla fält |
| R6 | DejaVu saknar emoji (utom vissa), CJK m.m.; arabiska och hebreiska ritas utan formning och i fel riktning | med | låg | fråga 2; accepteras |
| R7 | DejaVu är bredare: datum (52,3 av 54,4 pt) eller regnr bryts på två rader. Befintliga tester tar bort blanksteg och ser det inte | låg | med | test: datum och `ABC123`, `MMM99M` hela i utdraget med blanksteg kvar |
| R8 | Fritext tolkas som markup efter ändringen | låg | med | täckt av `test_fritext_syns_ordagrant_i_pdf` och `test_adress_i_fritext_hamtas_aldrig` |
| R9 | Typsnittet läggs i ett publikt repo utan sin licens | med | låg | design: licensfilen följer med |
| R10 | Konflikt med PR #32 i `test_export.py` | med | låg | nya tester i egen fil |

## Befintlig täckning

`test_export.py` prövar urval, summor, svensk tid, å ä ö och markup. Inget prövar långa rader, sidbrytning, tecken utanför WinAnsi eller layout.

## Läge efter testvarvet för ticket 01

- R1: täckt av `test_export_pdf.py`.
- R2: täckt av testerna och `prov/radbryt.py` (inga tappade ord).
- R3: 100 resor à 10 000 tecken 14 s; inom det accepterade.
- R11 (ny, inträffad): tillstånd från en delad tabell följer med till delarna så att vanliga resor delas. Rött test 0110506; kör om `prov/radbryt.py` efter rättningen.

## Läge efter testvarvet för ticket 02

- R4: täckt av prov mot byggd image (typsnitt med, start stoppas utan).
- R5: täckt, test per fält och regnr.
- R6: kvar som accepterad (emoji, kinesiska, arabiska).
- R7: faller med Liberation Sans; före och efter ger samma text och sidindelning.
- R8, R9: täckta. R10: testerna ligger i egen fil.
- R12 (symboler som gick att läsa blir `■`): täckt av tester och `prov/tecken.py`.
- R13 (ny): samtidiga exporter delar typsnittsobjektet och kan ge 500 eller trasig PDF. Hög sannolikhet att missas av prov genom HTTP. Rött test 68367c7.
- R13: täckt efter låset (9960911); belastningsprov och byggd image gröna på 5755cd0.
