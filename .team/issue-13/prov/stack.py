"""Kriterium 4-10 mot den byggda web-imagen (localhost:3000) med riktigt API bakom."""
import io, json, sys, time, traceback, urllib.error, urllib.request
from http.cookiejar import CookieJar

B = "http://localhost:3000"
PASSWORD = "Bara-for-ci-123"
delar = sys.argv[1:] or ["http", "webb"]


def check(nr, ok, text):
    print(f"{'OK ' if ok else 'RÖD'} {nr}: {text}", flush=True)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def client():
    return urllib.request.build_opener(NoRedirect, urllib.request.HTTPCookieProcessor(CookieJar()))


def call(c, path, method="GET", body=None, headers=None):
    h = dict(headers or {})
    data = None
    if body is not None:
        data, h["Content-Type"] = json.dumps(body).encode(), "application/json"
    req = urllib.request.Request(B + path, data=data, headers=h, method=method)
    try:
        r = c.open(req, timeout=15)
    except urllib.error.HTTPError as e:
        r = e
    return r.status, r.headers, r.read()


def vanta():
    for _ in range(60):
        try:
            if call(client(), "/api/health")[0] == 200 and call(client(), "/login")[0] == 200:
                return True
        except OSError:
            pass
        time.sleep(0.5)
    return False


def trip(reg, **kw):
    return {"vehicle_reg": reg, "started_at": "2026-03-02T08:00:00", "ended_at": "2026-03-02T09:00:00",
            "start_odometer_km": 1000, "end_odometer_km": 1042, "purpose": "Prov åäö", **kw}


def http():
    from urllib.parse import urlsplit
    from pypdf import PdfReader
    anon, me = client(), client()

    # 4: redirect på samma värd, även med den Host nginx skickar vidare
    for extra in ({}, {"Host": "korjournal.example.test", "X-Forwarded-Proto": "https"}):
        host = extra.get("Host", "localhost:3000")
        for path, q in (("/", "returnTo=%2F"), ("/settings", "returnTo=%2Fsettings")):
            s, h, _ = call(anon, path, headers=extra)
            loc = h.get("Location", "")
            u = urlsplit(loc)
            check(4, s in (302, 307) and u.netloc in ("", host) and u.path == "/login" and u.query == q,
                  f"utloggad {path} (Host {host}) -> {s} {loc}")

    s, h, b = call(anon, "/login")
    check(10, s == 200 and b"__NEXT_PUBLIC_API_URL__" not in b, f"/login -> {s} utan platshållare")
    s, h, _ = call(anon, "/api/auth/me")
    check(8, s == 401 and not h.get("Location"), f"utloggad /api/auth/me -> {s}")
    s, _, _ = call(anon, "/api/trips", "POST", trip("ANON123"))
    check(8, s == 401, f"utloggad POST /api/trips -> {s}")
    for p in ("/sw.js", "/manifest.webmanifest", "/icons/icon-192.png"):
        s, _, _ = call(anon, p)
        check(9, s == 200, f"utloggad {p} -> {s}")
    s, _, _ = call(anon, "/_next/image?url=%2Ficons%2Ficon-192.png&w=64&q=75")
    check(9, s == 404, f"/_next/image -> {s} (ska vara 404)")

    s, h, _ = call(me, "/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    cookie = h.get("Set-Cookie", "")
    check(8, s == 200 and "session=" in cookie and "httponly" in cookie.lower(), f"login via /api -> {s}, cookie satt")
    for p in ("/", "/settings"):
        s, _, _ = call(me, p)
        check(4, s == 200, f"inloggad {p} -> {s}")

    s, _, b = call(me, "/api/trips", "POST", trip("PROV123"))
    d = json.loads(b) if s == 200 else {}
    check(8, s == 200 and d.get("distance_km") == 42 and d.get("purpose") == "Prov åäö", f"skapa resa -> {s} {d.get('distance_km')} km")
    tid = d.get("id")
    s, _, b = call(me, f"/api/trips/{tid}", "PUT", trip("PROV123", end_odometer_km=1050))
    d = json.loads(b) if s == 200 else {}
    check(8, s == 200 and d.get("distance_km") == 50, f"ändra resa -> {s} {d.get('distance_km')} km")
    s, _, b = call(me, "/api/trips?vehicle=PROV123")
    check(8, s == 200 and [t["id"] for t in json.loads(b)] == [tid], f"lista med query -> {s}")
    s, h, b = call(me, "/api/exports/journal.pdf?year=2026&vehicle=PROV123")
    try:
        text = "".join(p.extract_text() for p in PdfReader(io.BytesIO(b), strict=True).pages)
    except Exception as e:
        text = f"går inte att öppna: {e}"
    check(8, s == 200 and h.get_content_type() == "application/pdf" and "PROV123" in text,
          f"PDF -> {s} {h.get_content_type()} {len(b)} byte, regnr i texten: {'PROV123' in text}")
    s, _, b = call(me, f"/api/trips/{tid}", "DELETE")
    check(8, s == 200 and json.loads(b) == {"status": "deleted"}, f"ta bort resa -> {s}")
    s, _, b = call(me, "/api/trips?vehicle=PROV123")
    check(8, s == 200 and json.loads(b) == [], "resan är borta")

    # en resa som webbläsarflödet ska visa
    s, _, _ = call(me, "/api/trips", "POST", trip("SYNS123"))
    check(8, s == 200, f"skapa resa för webbflödet -> {s}")


def webb():
    from urllib.parse import urlsplit, parse_qs
    from playwright.sync_api import sync_playwright, expect
    expect.set_options(timeout=10000)
    with sync_playwright() as p:
        br = p.chromium.launch()
        page = br.new_page()
        page.set_default_timeout(10000)
        errors, foreign, api, bad = [], [], {}, []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errors.append(m.text))
        page.on("request", lambda r: urlsplit(r.url).netloc not in ("localhost:3000", "") and foreign.append(r.url))

        def on_response(r):
            u = urlsplit(r.url)
            if u.path.startswith("/api/"):
                api[u.path] = r.status
            elif r.status >= 400:
                bad.append(f"{r.status} {u.path}")
        page.on("response", on_response)

        def pa_login():
            page.wait_for_url(lambda u: urlsplit(u).path == "/login")

        def logga_in(password):
            page.locator("input[type=text]").fill("admin")
            page.locator("input[type=password]").fill(password)
            page.get_by_role("button", name="Logga in").click()

        page.goto(B + "/")
        pa_login()
        check(5, parse_qs(urlsplit(page.url).query).get("returnTo") == ["/"], f"utloggad / -> {page.url}")
        page.wait_for_load_state("networkidle")  # hydrerad innan formuläret används
        logga_in("fel-losenord")
        expect(page.get_by_text("Fel användarnamn eller lösenord")).to_be_visible()
        check(6, urlsplit(page.url).path == "/login" and api.get("/api/auth/login") == 401,
              "fel lösenord: kvar på /login med felmeddelandet")
        logga_in(PASSWORD)
        page.wait_for_url(B + "/")
        expect(page.get_by_text("SYNS123").locator("visible=true").first).to_be_visible()
        page.wait_for_load_state("networkidle")
        got = {k: api.get(k) for k in ("/api/auth/login", "/api/trips", "/api/templates", "/api/settings")}
        check(5, all(s == 200 for s in got.values()), f"inloggad, resan syns, data via /api: {got}")
        api.clear()
        page.goto(B + "/settings")
        expect(page.get_by_role("heading", name="Inställningar")).to_be_visible()
        page.wait_for_load_state("networkidle")
        check(5, urlsplit(page.url).path == "/settings" and api.get("/api/settings") == 200, f"/settings laddar: {api}")
        scope = page.evaluate("Promise.race([navigator.serviceWorker.ready.then(r => r.active.scriptURL),"
                              "new Promise(r => setTimeout(() => r(''), 8000))])")
        check(5, scope == B + "/sw.js", f"service worker: {scope or 'inte registrerad'}")
        page.get_by_role("button", name="Logga ut").click()
        pa_login()
        page.goto(B + "/settings")
        pa_login()
        check(7, parse_qs(urlsplit(page.url).query).get("returnTo") == ["/settings"], f"utloggad, /settings -> {page.url}")
        check(5, not foreign, f"anrop till annan origin: {foreign[:3] or 'inga'}")
        check(5, not errors and not bad, f"konsolfel: {errors[:3] or 'inga'}, svar >= 400 utanför /api: {bad[:3] or 'inga'}")
        br.close()


if not vanta():
    check(10, False, "imagen svarar inte på /login och /api/health inom 30 s")
    sys.exit(1)
failed = False
for name, f in (("http", http), ("webb", webb)):
    if name in delar:
        try:
            f()
        except Exception:
            traceback.print_exc()
            check("-", False, f"delen {name} avbröts")
            failed = True
try:
    exec(compile(open("/extra.py").read(), "extra", "exec"))
except FileNotFoundError:
    pass
sys.exit(1 if failed else 0)
