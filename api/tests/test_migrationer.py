"""Varje befintlig databas uppgraderas med `alembic upgrade head` och stämmer sedan med en nyskapad."""
import re
import subprocess
import sys
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from conftest import ADMIN, API_DIR, ren_miljo

DATA = API_DIR / "tests" / "data"
# Utgångsläge: (fryst schema, satser därefter).
UTGANGSLAGEN = {
    "fore_001": ("schema_fore_001.sql", []),
    "omarkt": ("schema_omarkt_float.sql", []),
    "omarkt_utan_vehicle_reg": ("schema_omarkt_float.sql", ["ALTER TABLE ha_settings DROP COLUMN vehicle_reg"]),
}

# Km-värden som visas likadant före och efter uppgraderingen: NULL, 0 och högst en decimal under 100 000.
KM_DATA = [
    """INSERT INTO trips (user_id, vehicle_id, started_at, ended_at, start_odometer_km, end_odometer_km,
                          distance_km, business, created_at, updated_at) VALUES
       (1, 1, '2025-04-01 08:00:00', '2025-04-01 09:00:00', 0, 12.2, 12.2, 1, NOW(), NOW()),
       (1, 1, '2025-04-02 08:00:00', '2025-04-02 09:00:00', 45678.9, 99999.9, NULL, 1, NOW(), NOW()),
       (1, 1, '2025-04-03 08:00:00', NULL, NULL, NULL, NULL, 0, NOW(), NOW())""",
    """INSERT INTO trip_templates (user_id, name, business, default_distance_km, created_at, updated_at) VALUES
       (1, 'Kontoret', 1, 12.2, NOW(), NOW()), (1, 'Utan sträcka', 1, NULL, NOW(), NOW())""",
    """INSERT INTO odometer_snapshots (vehicle_id, at, value_km) VALUES
       (1, '2025-04-01 08:00:00', 0), (1, '2025-04-02 08:00:00', 99999.9)""",
]


def kor_satser(databas_url, satser):
    motor = create_engine(databas_url)
    with motor.begin() as c:
        for sats in satser:
            c.exec_driver_sql(sats)
    motor.dispose()


def las_in_gammal_databas(databas_url, utgangslage):
    fil, darefter = UTGANGSLAGEN[utgangslage]
    rader = [r for r in (DATA / fil).read_text(encoding="utf-8").splitlines() if not r.startswith("--")]
    kor_satser(databas_url, [s for s in "\n".join(rader).split(";\n") if s.strip()] + darefter)


def innehall(databas_url, kolumner=None):
    """Alla rader per tabell, som databasen visar dem. `kolumner` begränsar till dem som fanns före."""
    motor = create_engine(databas_url)
    with motor.connect() as c:
        if kolumner is None:
            kolumner = {}
            for tabell, kolumn in c.execute(text(
                """SELECT table_name, column_name FROM information_schema.columns
                   WHERE table_schema = DATABASE() AND table_name <> 'alembic_version'
                   ORDER BY table_name, ordinal_position""")):
                kolumner.setdefault(tabell, []).append(kolumn)
        rader = {
            tabell: [tuple(r) for r in c.execute(text(
                f"SELECT {', '.join(f'`{k}`' for k in namn)} FROM `{tabell}` ORDER BY id"))]
            for tabell, namn in kolumner.items()
        }
    motor.dispose()
    return kolumner, rader


def uppgradera(databas_url):
    r = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=API_DIR, env=ren_miljo(databas_url), capture_output=True, text=True, timeout=60,
    )
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout + r.stderr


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


@pytest.fixture(params=list(UTGANGSLAGEN))
def gammal_databas(request, ny_databas):
    url = ny_databas()
    las_in_gammal_databas(url, request.param)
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


def test_alla_rader_finns_kvar_och_lases_som_fore(gammal_databas):
    kor_satser(gammal_databas, KM_DATA)
    kolumner, fore = innehall(gammal_databas)

    for _ in range(2):
        uppgradera(gammal_databas)

        assert innehall(gammal_databas, kolumner)[1] == fore


def test_tom_databas_uppgraderas_och_api_startar(ny_databas, starta_api):
    tom, ny = ny_databas(), ny_databas()

    uppgradera(tom)
    uppgradera(tom)

    starta_api(databas_url=tom)
    starta_api(databas_url=ny)
    assert schema(tom) == schema(ny)


def test_uppgraderingen_sager_databastyp_och_databas_men_inte_losenordet(ny_databas):
    url = make_url(ny_databas())
    las_in_gammal_databas(url.render_as_string(hide_password=False), "omarkt")
    # Eget, unikt lösenord: testserverns är så kort att det kan förekomma i vilken utskrift som helst.
    namn, losenord = f"u{uuid.uuid4().hex[:10]}", f"Hemligt{uuid.uuid4().hex}"
    motor = create_engine(url, isolation_level="AUTOCOMMIT")
    with motor.connect() as c:
        c.exec_driver_sql(f"CREATE USER '{namn}'@'%%' IDENTIFIED BY '{losenord}'")
        c.exec_driver_sql(f"GRANT ALL ON `{url.database}`.* TO '{namn}'@'%%'")
    try:
        utskrift = uppgradera(url.set(username=namn, password=losenord).render_as_string(hide_password=False))
    finally:
        with motor.connect() as c:
            c.exec_driver_sql(f"DROP USER '{namn}'@'%%'")
        motor.dispose()

    assert url.database in utskrift
    assert re.search(r"\b(mysql|mariadb)\b", utskrift, re.IGNORECASE), utskrift
    assert losenord not in utskrift


def test_sqlite_tom_databas_gar_att_uppgradera(tmp_path):
    url = f"sqlite:///{tmp_path / 'tom.db'}"

    uppgradera(url)
    uppgradera(url)


def test_sqlite_dagens_omarkta_databas_uppgraderas_utan_andrade_varden(tmp_path, starta_api, logga_in):
    url = f"sqlite:///{tmp_path / 'app.db'}"
    api = starta_api(databas_url=url)  # create_all: dagens schema, utan alembic_version
    klient = logga_in(*ADMIN, mot=api)
    klient.post("/trips", json={
        "vehicle_reg": "ABC123", "started_at": "2025-03-01T08:00:00", "ended_at": "2025-03-01T09:00:00",
        "start_odometer_km": 45678.9, "end_odometer_km": 45691.1,
    }).raise_for_status()
    fore = klient.get("/trips").json()

    uppgradera(url)
    uppgradera(url)

    assert klient.get("/trips").json() == fore


def test_utskriften_namnger_databasen_forst_och_sager_nar_den_ar_tom(tmp_path):
    databas = tmp_path / "tom.db"

    utskrift = uppgradera(f"sqlite:///{databas}")

    assert f"Databas: sqlite {databas}" in utskrift
    assert utskrift.index("Databas: sqlite") < utskrift.index("Running upgrade")
    assert "Databasen är tom (saknar tabellen users)" in utskrift
