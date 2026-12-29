"""Spike issue-20: mäter statuskod för ovanliga värden. Påstår inget, skriver en tabell.

Kopiera till en KOPIA av api/tests/ och kör: scripts/test-api.sh -s -k spike_varden
"""
import json

T0, T1 = "2025-03-01T10:00:00", "2025-03-01T11:00:00"


def visa(namn, r):
    print(f"{r.status_code}  {namn:46} {r.text[:110]!r}", flush=True)


def sand(k, metod, vag, kropp):
    return k.request(metod, vag, content=json.dumps(kropp), headers={"Content-Type": "application/json"})


def test_spike_varden(anvandare, admin, ny_anvandare, latsas_ha):
    k, n = anvandare, iter(range(10**6))
    print()

    def resa(namn, vag="/trips", **falt):
        bas = {"vehicle_reg": f"S{next(n)}", "started_at": T0}
        if vag == "/trips":
            bas["ended_at"] = T1
        visa(namn, sand(k, "POST", vag, bas | falt))

    for v in (float("nan"), float("inf"), float("-inf"), "nan", 1e308, -5.0):
        resa(f"/trips start_odometer_km={v!r}", start_odometer_km=v)
        resa(f"/trips distance_km={v!r}", distance_km=v)
        resa(f"/trips/start start_odometer_km={v!r}", "/trips/start", start_odometer_km=v)
        visa(f"/templates default_distance_km={v!r}",
             sand(k, "POST", "/templates", {"name": f"m{next(n)}", "default_distance_km": v}))
    resa("start -1e308 slut 1e308", start_odometer_km=-1e308, end_odometer_km=1e308)
    for falt in ("start_odometer_km", "end_odometer_km", "distance_km"):
        r = sand(k, "POST", "/trips/start", {"vehicle_reg": f"F{falt}", "started_at": T0}).json()
        if falt != "start_odometer_km":
            visa(f"/trips/finish {falt}=nan", sand(k, "POST", "/trips/finish",
                 {"trip_id": r["id"], "ended_at": T1, falt: float("nan")}))
        visa(f"PUT /trips {falt}=nan", sand(k, "PUT", f"/trips/{r['id']}",
             {"vehicle_reg": f"F{falt}", "started_at": T0, "ended_at": T1, falt: float("nan")}))

    for t in ("0001-01-01T00:00:00+01:00", "0001-01-01T00:00:00", "9999-12-31T23:59:59-01:00", "0999-06-01T00:00:00Z"):
        resa(f"started_at={t}", "/trips/start", started_at=t)
    resa("ended_at=9999-12-31T23:59:59-01:00", ended_at="9999-12-31T23:59:59-01:00")

    ren = ny_anvandare()
    sand(ren, "POST", "/trips", {"vehicle_reg": "REN", "started_at": T0, "ended_at": T1, "distance_km": 1})
    for f in ("csv", "pdf"):
        for ar in (-1, 0, 1, 9998, 9999, 10000, 10**30):
            visa(f"{f} year={ar if ar < 10**9 else '10**30'}", ren.get(f"/exports/journal.{f}", params={"year": ar}))

    for d in (36500, 2_000_000, 3_000_000, 10**9, 10**30):
        visa(f"expires_days={d}", sand(k, "POST", "/auth/tokens", {"name": "t", "expires_days": d}))
    for l in (100, 101):
        visa(f"token name {l}", sand(k, "POST", "/auth/tokens", {"name": "x" * l}))
        visa(f"token scope {l}", sand(k, "POST", "/auth/tokens", {"name": "x", "scope": "x" * l}))

    resa("vehicle_reg 33", vehicle_reg="R" * 33)
    resa("driver_name 191", driver_name="x" * 191)
    resa("purpose 20000 å", purpose="å" * 20000)
    resa("purpose 70000", purpose="x" * 70000)
    resa("purpose ensam surrogat", purpose="\ud800")
    resa("purpose NUL", purpose="a\0b")
    for f, l in (("name", 191), ("default_driver_name", 191), ("default_vehicle_reg", 65)):
        visa(f"mall {f} {l}", sand(k, "POST", "/templates", {"name": "m", f: "x" * l}))
    visa("admin username 191", sand(admin, "POST", "/admin/users", {"username": "x" * 191, "password": "Losenord-1"}))
    for l in (72, 73):
        visa(f"admin password {l}", sand(admin, "POST", "/admin/users", {"username": f"pw{l}", "password": "x" * l}))
    visa("admin password NUL", sand(admin, "POST", "/admin/users", {"username": "pwnul", "password": "abcdefgh\0i"}))
    visa("trip_id 10**30", sand(k, "POST", "/trips/finish", {"trip_id": 10**30}))
    visa("DELETE /trips/10**30", k.delete(f"/trips/{10**30}"))

    ha = latsas_ha()
    h = ny_anvandare()
    for f, l in (("ha_odometer_entity", 256), ("ha_vehicle_reg", 65), ("force_domain", 256), ("ha_token", 70000)):
        visa(f"settings {f} {l}", sand(h, "PUT", "/settings", {f: "x" * l}))
    POLL, FORCE = (f"/integrations/home-assistant/{p}" for p in ("poll", "force-update-and-poll?wait_seconds=0"))
    for tok in ("hej-åäö", "a b", "a\nb", "a\x7fb", "a\u200bb"):
        visa(f"settings ha_token={tok!r}", sand(h, "PUT", "/settings",
             {"ha_base_url": ha.url, "ha_odometer_entity": "sensor.odo", "ha_token": tok}))
        for v in (POLL, FORCE):
            visa(f"  {v[29:34]} med den token", sand(h, "POST", v, {}))
    sand(h, "PUT", "/settings", {"ha_token": "ok"})
    for v in ("-5", "-0.04", "0", "1e308", "-inf"):
        ha.svarar_varde(v)
        visa(f"HA state={v}", sand(h, "POST", POLL, {}))
    for u in ("inte en adress", "http://å.invalid", "http://[", "http://127.0.0.1:99999", "http://" + "a" * 300, "http://a..b"):
        sand(h, "PUT", "/settings", {"ha_base_url": u})
        visa(f"HA-adress {u[:30]}", sand(h, "POST", POLL, {}))
    sand(h, "PUT", "/settings", {"ha_base_url": ha.url})
    visa("force_data_json nan", sand(h, "PUT", "/settings", {"force_data_json": {"a": float("nan")}}))
    visa("GET /settings efteråt", h.get("/settings"))
    visa("wait_seconds 10**400", sand(h, "POST", f"{POLL[:-4]}force-update-and-poll?wait_seconds={10**400}", {}))
