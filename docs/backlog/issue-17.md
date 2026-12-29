# Backlogg från sprint issue-17

## Drift

- **Röktestet i `/deploy` läser `ADMIN_*` ur `.env` utan att hantera citattecken eller mellanslag** (`.claude/commands/deploy.md`, steg 4). Den som har ett sådant lösenord får en nekad inloggning i röktestet. Fanns före sprinten. Åtgärd: läs värdena med samma `E()` som i steg 2. läst i koden
