"""En databas från före api/alembic/versions går att uppgradera och stämmer sedan med modellerna."""
import subprocess
import sys

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from conftest import API_DIR, ren_miljo

GAMMALT_SCHEMA = API_DIR / "tests" / "data" / "schema_fore_001.sql"


def las_in_gammal_databas(databas_url):
    rader = [r for r in GAMMALT_SCHEMA.read_text(encoding="utf-8").splitlines() if not r.startswith("--")]
    motor = create_engine(databas_url)
    with motor.begin() as c:
        for sats in "\n".join(rader).split(";\n"):
            if sats.strip():
                c.exec_driver_sql(sats)
    motor.dispose()


def uppgradera(databas_url):
    r = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=API_DIR, env=ren_miljo(databas_url), capture_output=True, text=True, timeout=60,
    )
    assert r.returncode == 0, r.stderr[-2000:]


def schema(databas_url):
    """Kolumner, index och främmande nycklar. Index- och nyckelnamn och standardvärden jämförs inte."""
    motor = create_engine(databas_url)
    fragor = {
        "kolumner": """
            SELECT table_name, column_name, column_type, is_nullable FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name <> 'alembic_version'""",
        "index": """
            SELECT table_name, non_unique, GROUP_CONCAT(column_name ORDER BY seq_in_index)
            FROM information_schema.statistics
            WHERE table_schema = DATABASE() AND table_name <> 'alembic_version'
            GROUP BY table_name, index_name, non_unique""",
        "frammande_nycklar": """
            SELECT table_name, column_name, referenced_table_name, referenced_column_name
            FROM information_schema.key_column_usage
            WHERE table_schema = DATABASE() AND referenced_table_name IS NOT NULL""",
    }
    with motor.connect() as c:
        resultat = {namn: sorted(tuple(rad) for rad in c.execute(text(q))) for namn, q in fragor.items()}
    motor.dispose()
    return resultat


@pytest.fixture
def gammal_databas(ny_databas):
    url = ny_databas()
    las_in_gammal_databas(url)
    return url


def test_alembic_upgrade_head_gar_att_kora_aven_en_andra_gang(gammal_databas):
    uppgradera(gammal_databas)
    uppgradera(gammal_databas)


def test_upgrade_head_tal_procentkodat_losenord_i_url(gammal_databas):
    losenord = make_url(gammal_databas).password
    kodat = "".join(f"%{b:02X}" for b in losenord.encode())

    uppgradera(gammal_databas.replace(f":{losenord}@", f":{kodat}@"))


def test_data_finns_kvar_efter_uppgradering(gammal_databas, starta_api, logga_in):
    uppgradera(gammal_databas)
    api = starta_api(databas_url=gammal_databas)

    klient = logga_in("gammal", "Gammalt-losen-1", mot=api)

    [resa] = klient.get("/trips").json()
    assert (resa["vehicle_reg"], resa["purpose"], resa["driver_name"]) == ("ÅÄÖ123", "Överlämning i Växjö", "Åsa Öberg")
    assert (resa["start_address"], resa["end_address"], resa["distance_km"]) == ("Ängsgatan 1", "Örnvägen 2", 12.5)
    installning = klient.get("/settings").json()
    assert installning["ha_base_url"] == "http://127.0.0.1:1"
    assert installning["ha_odometer_entity"] == "sensor.matarstallning"
    assert installning["ha_token_set"] is True
    assert installning["ha_vehicle_reg"] is None


def test_uppgraderad_databas_stammer_med_en_nyskapad(gammal_databas, ny_databas, starta_api):
    uppgradera(gammal_databas)
    starta_api(databas_url=gammal_databas)  # create_all skapar de tabeller som ingen migration skapar
    ny = ny_databas()
    starta_api(databas_url=ny)

    uppgraderad, nyskapad = schema(gammal_databas), schema(ny)

    for del_ in nyskapad:
        assert uppgraderad[del_] == nyskapad[del_], del_
