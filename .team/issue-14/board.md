# Sprint issue-14: Bygg en testsvit för API:t

Uppdrag: GitHub-issue #14 (JohanOstlund/korjournal-webapp). Branch: team/issue-14.
Tracker: lokal, `.scratch/issue-14/` (repot saknar `docs/agents/issue-tracker.md`).

## Uppdraget (ur issue #14)

Repot saknar tester. CI kontrollerar att API:t startar, att det går att logga in och att webben bygger, men inte att något räknas eller sparas rätt. Därför kan PR:er inte mergas utan att någon provar för hand.

**Gör:** bygg en testsvit för API:t med pytest, mot det publika HTTP-gränssnittet och inte mot interna funktioner, så att testerna överlever uppdelningen av `main.py` i #11. Det som är viktigast först:

1. **Resor:** starta, avsluta, skapa i efterhand, ändra och ta bort. Mätarställning och sträcka, inklusive ogiltiga värden (slut före start). Syftet ska stå kvar när en resa avslutas efter omladdning (felet i #2).
2. **Behörighet:** en användare kommer inte åt en annans resor, mallar eller inställningar. Adminvägarna kräver admin. API-token fungerar och slutar fungera när den tas bort.
3. **Export:** CSV och PDF för ett år har rätt resor och summor, även med å, ä och ö.
4. **Home Assistant-kopplingen:** lyckat svar, tidsgräns och fel, med ett låtsas-HA. Inga riktiga anrop.
5. **Migrationer:** en databas från före `api/alembic/versions` går att uppgradera, och stämmer med modellerna.

**Klart när**
- `pytest` körs i CI (`.github/workflows/ci.yml`) mot MariaDB, som i drift, och tar högst några minuter.
- Testerna fallerar om beteendet går sönder. Visa det för minst en regel per punkt ovan.
- README säger hur man kör dem lokalt.
- Produktkoden är oförändrad, utom det som krävs för att kunna testa. Fel som testerna hittar blir egna issues, eller rättas här om rättningen är liten.

**Ingår inte:** webbläsartester av webben och uppdelningen av `main.py`.

**Storlek:** en sprint. Ryms inte allt, ta punkterna i ordning.


## Roster

| Roll | Agent-id |
|---|---|

## Verifiering

(hämtas av arkitekten ur .github/workflows/ci.yml)

## Andra sprintar i repot

team/issue-13 (PR #16, klar, inte mergad): rör web/ och CHANGELOG.md.

## Läge

- Förberedelse klar, grillning startar.
