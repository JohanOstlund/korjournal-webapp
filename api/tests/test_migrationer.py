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
    klient.post("/trips", json={
        "vehicle_reg": "ABC123", "started_at": "2025-03-02T08:00:00", "ended_at": "2025-03-02T09:00:00",
        "start_odometer_km": 123456.78, "end_odometer_km": 700000.12,
    }).raise_for_status()
    fore = klient.get("/trips").json()

    uppgradera(url)
    uppgradera(url)

    assert klient.get("/trips").json() == fore
    assert "alembic upgrade head" not in api.logg(1000)


def test_utskriften_namnger_databasen_forst_och_sager_nar_den_ar_tom(tmp_path):
    databas = tmp_path / "tom.db"

    utskrift = uppgradera(f"sqlite:///{databas}")

    assert f"Databas: sqlite {databas}" in utskrift
    assert utskrift.index("Databas: sqlite") < utskrift.index("Running upgrade")
    assert "Databasen är tom (saknar tabellen users)" in utskrift


# ----- Mätarställningar sparas exakt (issue #17, ticket 02) -----

KM_KOLUMNER = [
    ("odometer_snapshots", "value_km"),
    ("trip_templates", "default_distance_km"),
    ("trips", "distance_km"),
    ("trips", "end_odometer_km"),
    ("trips", "start_odometer_km"),
]

# Specens kriterium 4: (inmatat, läses före, läses efter).
UNDER_100000 = [
    (None, None, None),
    (0, 0, 0),
    (1024.125, 1024.12, 1024.12),
    (12.2, 12.2, 12.2),
    (12.5, 12.5, 12.5),
    (45678.9, 45678.9, 45678.9),
    (99999.9, 99999.9, 99999.9),
    (12345.67, 12345.7, 12345.7),
    (99999.96, 100000, 100000),  # gränsen går på det sparade värdet
]
FRAN_100000 = [
    (123456.7, 123457, 123456.7),
    (123457, 123457, 123457),
    (700000.1, 700000, 700000.1),
]


def lagg_in_km(databas_url, varden):
    """Varje värde i alla fem kolumnerna, på rader med id 100 och uppåt. value_km tar inte NULL."""
    satser = []
    for i, v in enumerate(varden, 100):
        km = "NULL" if v is None else repr(v)
        satser += [
            f"""INSERT INTO trips (id, user_id, vehicle_id, started_at, ended_at, start_odometer_km, end_odometer_km,
                                   distance_km, business, created_at, updated_at) VALUES
                ({i}, 1, 1, '2025-04-{i - 99:02d} 08:00:00', '2025-04-{i - 99:02d} 09:00:00',
                 {km}, {km}, {km}, 1, NOW(), NOW())""",
            f"""INSERT INTO trip_templates (id, user_id, name, business, default_distance_km, created_at, updated_at)
                VALUES ({i}, 1, 'mall {i}', 1, {km}, NOW(), NOW())""",
        ]
        if v is not None:
            satser.append(f"INSERT INTO odometer_snapshots (id, vehicle_id, at, value_km) VALUES ({i}, 1, NOW(), {km})")
    kor_satser(databas_url, satser)


def las_km(databas_url):
    """{(tabell, kolumn): {id: värde}} för raderna från lagg_in_km, som API:ts databasdrivrutin läser dem."""
    motor = create_engine(databas_url)
    with motor.connect() as c:
        km = {
            (t, k): dict(tuple(r) for r in c.execute(text(f"SELECT id, {k} FROM {t} WHERE id >= 100")))
            for t, k in KM_KOLUMNER
        }
    motor.dispose()
    return km


def vantat(varden):
    return {
        (t, k): {i: v for i, v in enumerate(varden, 100) if v is not None or t != "odometer_snapshots"}
        for t, k in KM_KOLUMNER
    }


def km_typer(databas_url):
    motor = create_engine(databas_url)
    with motor.connect() as c:
        alla = {(t, k): (typ, null) for t, k, typ, null in c.execute(text(
            """SELECT table_name, column_name, data_type, is_nullable FROM information_schema.columns
               WHERE table_schema = DATABASE()"""))}
    motor.dispose()
    return {kolumn: alla[kolumn] for kolumn in KM_KOLUMNER if kolumn in alla}


DUBBEL = {kolumn: ("double", "NO" if kolumn[1] == "value_km" else "YES") for kolumn in KM_KOLUMNER}


@pytest.mark.parametrize("tabell", [UNDER_100000, FRAN_100000], ids=["under_100000", "fran_100000"])
def test_varden_genom_uppgraderingen(gammal_databas, tabell):
    inmatat, fore, efter = zip(*tabell)
    lagg_in_km(gammal_databas, inmatat)
    assert las_km(gammal_databas) == vantat(fore), "testdatan läses inte som specen säger före uppgraderingen"

    for _ in range(2):
        uppgradera(gammal_databas)

        assert km_typer(gammal_databas) == DUBBEL
        assert las_km(gammal_databas) == vantat(efter)


@pytest.mark.parametrize("avbrott", ["efter_typbyte", "efter_avrundning"])
def test_avbruten_uppgradering_kors_om(ny_databas, avbrott):
    """trips står i mellanläget, mallarna är klara och mätaravläsningarna är orörda."""
    url = ny_databas()
    las_in_gammal_databas(url, "omarkt")
    inmatat, _, efter = zip(*(UNDER_100000 + FRAN_100000))
    lagg_in_km(url, inmatat)

    trips = ["start_odometer_km", "end_odometer_km", "distance_km"]
    satser = ["ALTER TABLE trips " + ", ".join(f"MODIFY {k} DECIMAL(65,12) NULL" for k in trips)]
    if avbrott == "efter_avrundning":
        satser += [
            f"UPDATE trips SET " + ", ".join(f"{k} = {'NULL' if v is None else v}" for k in trips) + f" WHERE id = {i}"
            for i, v in enumerate(efter, 100)
        ]
    # En klar tabell: kolumnen är DOUBLE och värdena ska inte röras, hur många decimaler de än har.
    satser.append("ALTER TABLE trip_templates MODIFY default_distance_km DOUBLE NULL")
    satser += [
        f"UPDATE trip_templates SET default_distance_km = {'NULL' if v is None else v} WHERE id = {i}"
        for i, v in enumerate(efter, 100)
    ]
    satser.append("UPDATE trip_templates SET default_distance_km = 123456.789 WHERE id = 1000")
    satser.insert(-1, """INSERT INTO trip_templates (id, user_id, name, business, created_at, updated_at)
                         VALUES (1000, 1, 'ny', 1, NOW(), NOW())""")
    kor_satser(url, satser)

    uppgradera(url)

    assert km_typer(url) == DUBBEL
    resultat = las_km(url)
    assert resultat[("trip_templates", "default_distance_km")].pop(1000) == 123456.789
    assert resultat == vantat(efter)


def test_uppgraderingen_sager_vilka_kolumner_den_andrar(ny_databas):
    url = ny_databas()
    las_in_gammal_databas(url, "omarkt")

    utskrift = uppgradera(url)

    rader = "\n".join(r for r in utskrift.splitlines() if "[alembic." in r and "[alembic.runtime" not in r)
    for _, kolumn in KM_KOLUMNER:
        assert re.search(rf"\b{kolumn}\b", rader), f"{kolumn} saknas i:\n{utskrift}"


def test_tabeller_som_saknas_hoppas_over(ny_databas):
    url = ny_databas()
    las_in_gammal_databas(url, "omarkt")
    kor_satser(url, ["DROP TABLE odometer_snapshots", "DROP TABLE trip_templates"])

    uppgradera(url)

    assert km_typer(url) == {kolumn: typ for kolumn, typ in DUBBEL.items() if kolumn[0] == "trips"}


def test_downgrade_byter_inte_tillbaka_till_float(ny_databas):
    url = ny_databas()
    las_in_gammal_databas(url, "omarkt")
    uppgradera(url)

    r = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "002"],
        cwd=API_DIR, env=ren_miljo(url), capture_output=True, text=True, timeout=60,
    )

    assert r.returncode == 0, r.stderr[-2000:]
    assert km_typer(url) == DUBBEL


def test_pagaende_resa_fran_fore_uppgraderingen_gar_att_avsluta(ny_databas, starta_api, logga_in):
    url = ny_databas()
    las_in_gammal_databas(url, "omarkt")
    kor_satser(url, ["""INSERT INTO trips (id, user_id, vehicle_id, started_at, start_odometer_km, business,
                                           created_at, updated_at)
                        VALUES (100, 1, 1, '2025-04-01 08:00:00', 123456.7, 1, NOW(), NOW())"""])
    uppgradera(url)
    klient = logga_in("gammal", "Gammalt-losen-1", mot=starta_api(databas_url=url))

    r = klient.post("/trips/finish", json={"trip_id": 100, "ended_at": "2025-04-01T09:00:00",
                                           "end_odometer_km": 123456.9})

    assert r.status_code == 200, r.text
    assert (r.json()["start_odometer_km"], r.json()["end_odometer_km"], r.json()["distance_km"]) == (
        123456.7, 123456.9, 0.2)


# ----- Varningen vid start -----

@pytest.mark.parametrize("kvar_som_float", ["alla", "en"])
def test_api_mot_float_kolumner_startar_och_varnar_utan_att_andra_schemat(ny_databas, starta_api, kvar_som_float):
    url = ny_databas()
    if kvar_som_float == "alla":
        las_in_gammal_databas(url, "omarkt")
    else:
        starta_api(databas_url=url)
        kor_satser(url, ["ALTER TABLE odometer_snapshots MODIFY value_km FLOAT NOT NULL"])
    fore = schema(url)["kolumner"]

    logg = starta_api(databas_url=url).logg(1000)

    assert " - WARNING - " in logg and "alembic upgrade head" in logg, logg
    # create_all får lägga till saknade tabeller, men ingen befintlig kolumn ändras.
    assert set(fore) <= set(schema(url)["kolumner"])


@pytest.mark.parametrize("lage", ["nyskapad", "uppgraderad"])
def test_api_mot_ratt_databas_varnar_inte(ny_databas, starta_api, lage):
    url = ny_databas()
    if lage == "uppgraderad":
        las_in_gammal_databas(url, "omarkt")
        uppgradera(url)

    api = starta_api(databas_url=url)

    assert "alembic upgrade head" not in api.logg(1000)
