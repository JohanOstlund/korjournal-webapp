"""Km-kolumnerna blir DOUBLE

FLOAT visar sex siffror, så 123456,7 lästes som 123457. Decimalen finns kvar i
det sparade värdet och tas fram här: under 100 000 läses värdet exakt som före,
från 100 000 avrundas det till en decimal. Ett rakt typbyte hade gjort 12,2 till
12,199999809265137.

PostgreSQL och SQLite har redan dubbel precision.

Revision ID: 003
Revises: 002
Create Date: 2026-12-29

"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None

# Tabell -> {kolumn: nullbarhet}
KM = {
    "trips": {"start_odometer_km": "NULL", "end_odometer_km": "NULL", "distance_km": "NULL"},
    "trip_templates": {"default_distance_km": "NULL"},
    "odometer_snapshots": {"value_km": "NOT NULL"},
}


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name not in ("mysql", "mariadb"):
        return
    for tabell, kolumner in KM.items():
        typer = {namn: typ.lower() for namn, typ in bind.execute(sa.text(
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = DATABASE() AND table_name = :t"), {"t": tabell})}
        # decimal är mellanläget efter en avbruten körning.
        kvar = {k: null for k, null in kolumner.items() if typer.get(k) in ("float", "decimal")}
        if not kvar:
            continue
        logging.getLogger("alembic.003").info(
            "Ändrar till DOUBLE i %s: %s", tabell, ", ".join(kvar))
        # Via DECIMAL: en kolumn som är DOUBLE är då alltid klar, så en avbruten körning går att köra om.
        op.execute(f"ALTER TABLE {tabell} " + ", ".join(
            f"MODIFY {k} DECIMAL(65,12) {null}" for k, null in kvar.items()))
        for k in kvar:
            # Under 100 000: databasens egen text för FLOAT, alltså exakt det som lästes före.
            # ROUND till sex siffror avrundar exakta halvor åt andra hållet (1024,125).
            op.execute(
                f"UPDATE {tabell} SET {k} = IF(ABS({k}) < 100000, CAST(CAST({k} AS FLOAT) AS CHAR), ROUND({k}, 1)) "
                f"WHERE {k} <> 0")
        op.execute(f"ALTER TABLE {tabell} " + ", ".join(
            f"MODIFY {k} DOUBLE {null}" for k, null in kvar.items()))


def downgrade() -> None:
    # FLOAT skulle kasta decimaler, och äldre API-versioner fungerar med DOUBLE.
    pass
