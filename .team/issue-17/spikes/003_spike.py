"""Spike: km-kolumner till DOUBLE. Underlag för migration 003, inte färdig kod."""
from alembic import op
import sqlalchemy as sa

revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None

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
        typ = {k: t.lower() for k, t in bind.execute(sa.text(
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = DATABASE() AND table_name = :t"), {"t": tabell})}
        kvar = {k: n for k, n in kolumner.items() if typ.get(k) in ("float", "decimal")}
        if not kvar:
            continue
        op.execute(f"ALTER TABLE {tabell} " + ", ".join(f"MODIFY {k} DECIMAL(65,12) {n}" for k, n in kvar.items()))
        for k in kvar:
            # Under 100 000: databasens egen text för FLOAT, alltså exakt det som lästes före.
            # ROUND till sex siffror avrundar exakta halvor åt andra hållet (1024,125).
            op.execute(
                f"UPDATE {tabell} SET {k} = IF(ABS({k}) < 100000, CAST(CAST({k} AS FLOAT) AS CHAR), ROUND({k}, 1)) "
                f"WHERE {k} <> 0")
        op.execute(f"ALTER TABLE {tabell} " + ", ".join(f"MODIFY {k} DOUBLE {n}" for k, n in kvar.items()))


def downgrade() -> None:
    # FLOAT skulle kasta decimaler, och äldre API-versioner fungerar med DOUBLE.
    pass
