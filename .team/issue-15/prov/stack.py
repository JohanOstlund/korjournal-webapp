"""Kriterium 3-12 mot den byggda web-imagen (localhost:3000) med riktigt API bakom."""
import io, json, sys, time, traceback, urllib.error, urllib.request
from datetime import datetime, timedelta
from http.cookiejar import CookieJar
from urllib.parse import parse_qs, urlsplit

from pypdf import PdfReader

B = "http://localhost:3000"
PASSWORD = "Bara-for-ci-123"
AR = datetime.now().year
SIDOR = ["/", "/templates", "/reseavdrag", "/settings", "/admin"]
delar = sys.argv[1:] or ["http", "webb", "webkit"]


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


def inloggad_klient():
    c = client()
    call(c, "/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    return c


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


def pdf_text(data):
    return "".join(p.extract_text() for p in PdfReader(io.BytesIO(data), strict=True).pages)


def http():
    anon, me = client(), client()

    # 4: redirect till /login på anropad värd. Schemat är baslinjens (14.2.35).
    lagen = [
        ("utan cookie", {}),
        ("bakom https", {"Host": "korjournal.example.test", "X-Forwarded-Proto": "https"}),
        ("ogiltig cookie", {"Cookie": "session=skrap.skrap.skrap"}),
        ("RSC: 1", {"RSC": "1"}),
        ("RSC: 1, ogiltig cookie", {"RSC": "1", "Cookie": "session=skrap"}),
    ]
    for namn, extra in lagen:
        fel, schema = [], set()
        for path in SIDOR:
            # Riktiga mjuka navigeringar bär ?_rsc=<hash>.
            url = path + ("?_rsc=abc12" if "RSC" in extra else "")
            s, h, _ = call(anon, url, headers=extra)
            loc = h.get("Location", "")
            u = urlsplit(loc)
            host = extra.get("Host", "localhost:3000")
            schema.add(u.scheme or "relativ")
            if not (s in (302, 307) and u.netloc in ("", host) and u.path == "/login"
                    and parse_qs(u.query).get("returnTo") == [path]):
                fel.append(f"{url} -> {s} {loc}")
        check(4, not fel, f"utloggad, {namn}: {fel or 'alla fem till /login med rätt returnTo'}")
        print(f"NOT schema i Location, {namn}: {sorted(schema)}", flush=True)
    s, h, _ = call(anon, "/settings", headers={"Host": "korjournal.example.test", "X-Forwarded-Proto": "https"})
    print(f"NOT Location bakom https: {h.get('Location')}", flush=True)

    s, _, _ = call(anon, "/login")
    check(3, s == 200, f"/login -> {s}")
    s, h, _ = call(anon, "/api/auth/me")
    check(11, s == 401 and not h.get("Location"), f"utloggad /api/auth/me -> {s}")
    s, _, _ = call(anon, "/api/trips", "POST", trip("ANON123"))
    check(11, s == 401, f"utloggad POST /api/trips -> {s}")
    s, _, _ = call(anon, f"/api/exports/journal.pdf?year={AR}")
    check(9, s == 401, f"utloggad GET /api/exports/journal.pdf -> {s}")
    for p in ("/sw.js", "/manifest.webmanifest", "/icons/icon-192.png"):
        s, _, _ = call(anon, p)
        check(12, s == 200, f"utloggad {p} -> {s}")
    s, _, _ = call(anon, "/_next/image?url=%2Ficons%2Ficon-192.png&w=64&q=75")
    check(12, s == 404, f"/_next/image -> {s} (ska vara 404)")

    s, h, _ = call(me, "/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    cookie = h.get("Set-Cookie", "")
    check(11, s == 200 and "session=" in cookie and "httponly" in cookie.lower(), f"login via /api -> {s}, cookie satt")
    for p in SIDOR:
        s, _, _ = call(me, p)
        check(5, s == 200, f"inloggad {p} -> {s}")

    s, _, b = call(me, "/api/trips", "POST", trip("HTTP123"))
    d = json.loads(b) if s == 200 else {}
    check(11, s == 200 and d.get("distance_km") == 42 and d.get("purpose") == "Prov åäö", f"skapa resa -> {s} {d.get('distance_km')} km")
    tid = d.get("id")
    s, _, b = call(me, f"/api/trips/{tid}", "PUT", trip("HTTP123", end_odometer_km=1050))
    d = json.loads(b) if s == 200 else {}
    check(11, s == 200 and d.get("distance_km") == 50, f"ändra resa -> {s} {d.get('distance_km')} km")
    s, _, b = call(me, "/api/trips?vehicle=HTTP123")
    check(11, s == 200 and [t["id"] for t in json.loads(b)] == [tid], f"lista med query -> {s}")
    s, _, b = call(me, f"/api/trips/{tid}", "DELETE")
    check(11, s == 200 and json.loads(b) == {"status": "deleted"}, f"ta bort resa -> {s}")


class Flik:
    """En webbläsarkontext som samlar konsolfel, sidfel, främmande anrop och svar >= 400 utanför /api."""

    def __init__(self, br):
        self.ctx = br.new_context(locale="sv-SE", timezone_id="Europe/Stockholm",
                                  viewport={"width": 1280, "height": 900}, accept_downloads=True)
        self.ctx.set_default_timeout(8000)
        self.fel, self.frammande, self.nedladdat = [], [], []
        self.ctx.on("page", self._ny)
        self.page = self.ctx.new_page()

    def _ny(self, page):
        page.on("pageerror", lambda e: self.fel.append(f"{urlsplit(page.url).path}: {e}"))
        page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
                and self.fel.append(f"{urlsplit(page.url).path}: {m.text[:200]}"))
        page.on("download", lambda d: self.nedladdat.append(d))
        page.on("request", lambda r: urlsplit(r.url).netloc not in ("localhost:3000", "") and self.frammande.append(r.url))
        page.on("response", lambda r: r.status >= 400 and not urlsplit(r.url).path.startswith("/api/")
                and self.fel.append(f"{r.status} {urlsplit(r.url).path}"))

    def ta_fel(self):
        ut, self.fel = self.fel, []
        return ut[:3]


def falt(scope, etikett):
    # Fälten har <span>-etiketter, inte <label>.
    return scope.locator(f".field:has(> span.field-label:text-is('{etikett}'))").locator("input, select").first


def webblasare(motor, reg):
    from playwright.sync_api import sync_playwright, expect
    expect.set_options(timeout=8000)
    full = motor == "chromium"
    me = inloggad_klient()

    def api(path):
        return json.loads(call(me, "/api" + path)[2])

    with sync_playwright() as p:
        br = getattr(p, motor).launch()
        f = Flik(br)
        page = f.page

        def fall(nr, namn, fn):
            """Ett fall som hänger eller kastar blir rött och stoppar inte resten."""
            try:
                ok, text = fn()
                check(nr, ok, f"{motor} {namn}: {text}")
            except Exception as e:
                check(nr, False, f"{motor} {namn}: {' | '.join(str(e).split(chr(10))[:12])[:900]} [vid {path()}: {page.locator('body').inner_text()[:300]!r}]")

        def path():
            return urlsplit(page.url).path

        def pa(sida):
            page.wait_for_url(lambda u: urlsplit(u).path == sida)

        def ga(sida):
            page.goto(B + sida)
            page.wait_for_load_state("networkidle")

        def innehall(sida):
            if sida == "/":
                return page.get_by_text("Resuppgifter")
            rubrik = {"/templates": "Mallar", "/reseavdrag": f"Milersättning {AR}",
                      "/settings": "Inställningar", "/admin": "Admin"}[sida]
            return page.get_by_role("heading", level=1, name=rubrik, exact=True)

        def logga_in(losen):
            page.locator("input[type=text]").fill("admin")
            page.locator("input[type=password]").fill(losen)
            page.get_by_role("button", name="Logga in").click()

        def inloggning():
            ga("/")
            pa("/login")
            logga_in("fel-losenord")
            expect(page.get_by_text("Fel användarnamn eller lösenord")).to_be_visible()
            kvar = path() == "/login"
            logga_in(PASSWORD)
            pa("/")
            expect(innehall("/")).to_be_visible()
            page.wait_for_load_state("networkidle")
            return kvar and path() == "/", "fel lösenord stannar kvar med text, rätt lösenord ger /"
        fall(5, "inloggning", inloggning)
        # Det väntade 401-svaret vid fel lösenord räknas inte.
        f.ta_fel()

        for sida in SIDOR:
            def direkt(sida=sida):
                ga(sida)
                expect(innehall(sida)).to_be_visible()
                fel = f.ta_fel()
                return path() == sida and not fel, f"innehåll visas, fel: {fel or 'inga'}"
            fall(6, f"direkt {sida}", direkt)

        def menyn():
            ga("/")
            page.evaluate("window.__mjuk = 1")
            for sida, lank in [("/templates", "Mallar"), ("/reseavdrag", "Milersättning"),
                               ("/settings", "Inställningar"), ("/admin", "Admin"), ("/", "Resor")]:
                lankn = page.locator("nav.nav").get_by_role("link", name=lank, exact=True)
                if sida == "/":
                    # Startsidan hämtar mallar och inställningar: vänta in svaren, annars avbryter
                    # nästa fall dem och WebKit loggar det som fel.
                    with page.expect_response(lambda r: "/api/templates" in r.url), \
                            page.expect_response(lambda r: "/api/settings" in r.url):
                        lankn.click()
                else:
                    lankn.click()
                pa(sida)
                expect(innehall(sida)).to_be_visible()
                page.wait_for_load_state("networkidle")
            mjuk = page.evaluate("window.__mjuk === 1")
            fel = f.ta_fel()
            return mjuk and not fel, f"alla fem, utan omladdning: {mjuk}, fel: {fel or 'inga'}"
        fall(6, "via menyn", menyn)

        def resor():
            return api(f"/trips?vehicle={reg}&include_active=true")

        def rad():
            return page.locator("table.data-table tbody tr", has_text=reg)

        def starta_avsluta():
            ga("/")
            falt(page, "Regnr").fill(reg)
            page.get_by_placeholder("t.ex. 12345,6").press_sequentially("1000")
            page.get_by_role("button", name="Starta resa").click()
            expect(page.get_by_role("button", name="Avsluta resa")).to_be_visible()
            page.get_by_placeholder("t.ex. 12358,1").press_sequentially("1042,5")
            page.get_by_role("button", name="Avsluta resa").click()
            expect(page.get_by_role("button", name="Starta resa")).to_be_visible()
            expect(rad().locator("td strong", has_text="42.5")).to_be_visible()
            t = resor()
            return len(t) == 1 and t[0]["distance_km"] == 42.5 and bool(t[0]["ended_at"]), f"API: {[x['distance_km'] for x in t]} km"
        fall(7, "starta och avsluta resa 1000 till 1042,5", starta_avsluta)

        if full:
            def knapp(namn, sida):
                def kor():
                    if sida == "/":
                        ga("/")
                        falt(page, "Regnr").fill(reg)
                        expect(rad()).to_have_count(1)
                    else:
                        ga(sida)
                    fore = len(f.nedladdat)
                    page.get_by_role("button", name=namn, exact=True).click()
                    for _ in range(80):
                        if len(f.nedladdat) > fore:
                            break
                        page.wait_for_timeout(100)
                    if len(f.nedladdat) == fore:
                        return False, "ingen fil kom"
                    data = open(f.nedladdat[-1].path(), "rb").read()
                    if namn == "PDF":
                        ok = data.startswith(b"%PDF") and reg in pdf_text(data)
                    else:
                        ok = reg in data.decode("utf-8-sig")
                    return ok, f"{f.nedladdat[-1].suggested_filename}, {len(data)} byte, regnr finns: {ok}"
                return kor
            for sida in ("/", "/reseavdrag"):
                for namn in ("PDF", "CSV"):
                    fall(9, f"knappen {namn} på {sida}", knapp(namn, sida))

            def redigera():
                ga("/")
                rad().get_by_role("button", name="Redigera").click()
                panel = page.locator("#edit-panel")
                falt(panel, "Syfte").fill("Ändrat syfte åäö")
                # Provresan varar under en minut, och fältet har minutupplösning: API:t avvisar
                # då sparandet (även på 14.2.35). En riktig resa är längre, så sluttiden flyttas.
                tider = panel.locator("input[type=datetime-local]")
                slut = datetime.fromisoformat(tider.first.input_value()) + timedelta(hours=1)
                tider.nth(1).fill(slut.strftime("%Y-%m-%dT%H:%M"))
                larm = []

                def pa_larm(d):
                    larm.append(d.message)
                    d.accept()

                page.on("dialog", pa_larm)
                try:
                    with page.expect_response(lambda r: r.request.method == "PUT" and "/api/trips/" in r.url) as svar:
                        page.get_by_role("button", name="Spara ändringar").click()
                    if svar.value.status != 200:
                        page.wait_for_timeout(200)
                        return False, f"PUT {svar.value.status}: {larm} skickat {svar.value.request.post_data}"
                finally:
                    # Annars ligger hanteraren kvar och svarar på bekräftelsen i nästa fall.
                    page.remove_listener("dialog", pa_larm)
                page.reload()
                expect(rad()).to_contain_text("Ändrat syfte åäö")
                t = resor()[0]
                return t["purpose"] == "Ändrat syfte åäö" and t["distance_km"] == 42.5, f"efter omladdning: {t['purpose']}, {t['distance_km']} km"
            fall(7, "redigera syfte", redigera)

            def ta_bort():
                ga("/")
                rad().get_by_role("button", name="Redigera").click()
                fragor = []
                page.once("dialog", lambda d: (fragor.append(d.message), d.accept()))
                page.locator("#edit-panel").get_by_role("button", name="Ta bort").click()
                expect(rad()).to_have_count(0)
                return fragor == ["Ta bort den här resan?"] and resor() == [], f"bekräftelse {fragor}, kvar i API: {len(resor())}"
            fall(7, "ta bort resa", ta_bort)

            def mall():
                ga("/templates")
                for etikett, varde in [("Namn", "Kundbesök"), ("Syfte", "Kundmöte prov"), ("Regnr", "TPL123"),
                                       ("Förare", "Prov Förare"), ("Startadress", "Storgatan 1"), ("Slutadress", "Lillgatan 2")]:
                    falt(page, etikett).fill(varde)
                page.locator("#chk-tpl-biz").uncheck()
                page.get_by_role("button", name="Skapa mall").click()
                expect(page.get_by_text("Kundmöte prov").locator("visible=true").first).to_be_visible()
                page.locator("nav.nav").get_by_role("link", name="Resor").click()
                pa("/")
                falt(page, "Mall").select_option(label="Kundbesök")
                fick = [falt(page, e).input_value() for e in ("Regnr", "Syfte", "Förare", "Startadress", "Slutadress")]
                biz = page.locator("#chk-business").is_checked()
                vill = ["TPL123", "Kundmöte prov", "Prov Förare", "Storgatan 1", "Lillgatan 2"]
                return fick == vill and not biz, f"fälten {fick}, tjänsteresa {biz}"
            fall(8, "mall skapas och väljs", mall)

            def installningar():
                ga("/settings")
                falt(page, "Odometer Entity-ID").fill("sensor.prov_odometer")
                with page.expect_response(lambda r: r.request.method == "PUT" and "/api/settings" in r.url) as svar:
                    page.get_by_role("button", name="Spara", exact=True).click()
                page.reload()
                expect(falt(page, "Odometer Entity-ID")).to_have_value("sensor.prov_odometer")
                return svar.value.status == 200, f"PUT {svar.value.status}, står kvar efter omladdning"
            fall(8, "inställningar sparas", installningar)

            def admin():
                ga("/admin")
                falt(page, "Användarnamn").fill("provare")
                falt(page, "Lösenord (minst 8 tecken)").fill("Bara-for-prov-456")
                page.get_by_role("button", name="Skapa användare").click()
                expect(page.locator("table.data-table", has_text="provare")).to_be_visible()
                page.once("dialog", lambda d: d.accept())
                page.locator("table.data-table tr", has_text="provare").get_by_role("button", name="Ta bort").click()
                expect(page.locator("table.data-table", has_text="provare")).to_have_count(0)
                return True, "skapa och ta bort användare"
            fall(6, "adminsidan", admin)

            def sw():
                ga("/")
                url = page.evaluate("Promise.race([navigator.serviceWorker.ready.then(r => r.active.scriptURL),"
                                    "new Promise(r => setTimeout(() => r(''), 8000))])")
                return url == B + "/sw.js", url or "inte registrerad"
            fall(12, "service worker", sw)

        def inga_fel():
            fel = f.ta_fel()
            return not fel and not f.frammande, f"konsolfel {fel or 'inga'}, anrop till annan origin {f.frammande[:3] or 'inga'}"
        fall(6, "skrivflödena", inga_fel)

        def utgangen():
            # Kända uppgifter som inte får synas utan session.
            mall = call(me, "/api/templates", "POST", {"name": "Hemlig mall KF", "business": True})[0]
            resa = call(me, "/api/trips", "POST", trip("KF999", purpose="Hemligt syfte KF"))[0]
            if (mall, resa) != (200, 200):
                return False, f"kunde inte lägga upp uppgifterna: mall {mall}, resa {resa}"
            ga("/")
            expect(page.locator("table.data-table", has_text="KF999")).to_be_visible()
            f.ctx.clear_cookies()
            page.locator("nav.nav").get_by_role("link", name="Mallar", exact=True).click()
            # Antingen inloggningen, eller mallsidan när dess hämtning är klar.
            page.wait_for_function("location.pathname === '/login' || (location.pathname === '/templates' && "
                                   "/Fel:|\\d+ mallar/.test(document.querySelector('.status-bar')?.innerText ?? ''))")
            text = page.locator("body").inner_text()
            syns = [x for x in ("Hemlig mall KF", "KF999", "Hemligt syfte KF") if x in text]
            efter_klick = path()
            page.reload()
            page.wait_for_load_state("networkidle")
            return not syns and path() == "/login", f"efter menyklick ({efter_klick}) syns {syns or 'inga uppgifter'}, omladdning -> {path()}"
        fall(10, "utgången session", utgangen)

        def logga_ut():
            ga("/login")
            logga_in(PASSWORD)
            pa("/")
            page.wait_for_load_state("networkidle")
            page.get_by_role("button", name="Logga ut").click()
            pa("/login")
            ga("/settings")
            return path() == "/login" and parse_qs(urlsplit(page.url).query).get("returnTo") == ["/settings"], f"/settings -> {page.url}"
        fall(5, "logga ut", logga_ut)

        if full:
            nasta_ar(br)
        br.close()


def nasta_ar(br):
    """R9: årtalet förrenderas vid bygget. Vad visas när klockan står på nästa år?"""
    f = Flik(br)
    page = f.page
    page.clock.set_fixed_time(datetime(AR + 1, 1, 15, 12, 0))
    for sida in ("/", "/reseavdrag"):
        try:
            page.goto(B + "/login")
            if not f.ctx.cookies():
                page.wait_for_load_state("networkidle")
                page.locator("input[type=text]").fill("admin")
                page.locator("input[type=password]").fill(PASSWORD)
                page.get_by_role("button", name="Logga in").click()
                page.wait_for_url(B + "/")
                page.wait_for_load_state("networkidle")
            f.ta_fel()
            page.goto(B + sida)
            page.wait_for_load_state("networkidle")
            val = page.locator("select").filter(has=page.locator(f"option[value='{AR + 1}']")).first
            valt = val.input_value()
            alt = val.locator("option").all_inner_texts()
            rubrik = page.locator("h1").all_inner_texts()
            fel = sorted({x.split(" for the full")[0][:120] for x in f.fel})
            f.fel = []
            print(f"NOT R9 {sida}, klockan {AR + 1}: valt år {valt}, alternativ {alt}, rubrik {rubrik}, "
                  f"konsolfel: {fel or 'inga'}", flush=True)
            # Sidan går att använda: man kan välja ett annat år och det slår igenom.
            val.select_option(str(AR))
            ok = val.input_value() == str(AR) and (sida == "/" or page.locator("h1").inner_text() == f"Milersättning {AR}")
            check("R9", ok, f"{sida} går att använda nästa år (årsvalet slår igenom)")
        except Exception as e:
            check("R9", False, f"{sida}: {str(e).splitlines()[0][:200]}")


if not vanta():
    check(3, False, "imagen svarar inte på /login och /api/health inom 30 s")
    sys.exit(1)
failed = False
for namn, fn in (("http", http), ("webb", lambda: webblasare("chromium", "PRV123")),
                 ("webkit", lambda: webblasare("webkit", "WKT123"))):
    if namn in delar:
        try:
            fn()
        except Exception:
            traceback.print_exc()
            check("-", False, f"delen {namn} avbröts")
            failed = True
sys.exit(1 if failed else 0)
