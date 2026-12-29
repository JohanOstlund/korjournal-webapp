"""Acceptansfall för ticket 01 (issue #19): webbläsare mot byggd web-image, riktigt API, låtsas-HA.

Förväntade värden och texter kommer från specen i .scratch/issue-19/spec.md. Varje fall läser
tillbaka resorna genom API:t. Körs av kor.sh: python prov.py chromium|webkit|langsam|sidor
"""
import os
import re
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

from playwright.sync_api import expect, sync_playwright

from fake_ha import FakeHA

B = "http://localhost:3000"
ADMIN = ("admin", "Bara-for-ci-123")
UTAN_HA = ("utanha", "Bara-for-prov-456")
START_FALT, SLUT_FALT = "t.ex. 12345,6", "t.ex. 12358,1"
HA_500 = "Home Assistant svarade med status 500"
INTE_INSTALLT = "Home Assistant är inte fullständigt inställt"
expect.set_options(timeout=8000)


def krav(villkor, text):
    if not villkor:
        raise AssertionError(text)


def ha_fel(ha):
    ha.svarar("/api/states/", 500, {})
    ha.svarar("/api/services/", 500, {})


def ha_avlasning(ha, varde):
    """Den vanliga avläsningen lyckas, force faller direkt (riktig force tar 35 s)."""
    ha.svarar_varde(varde)
    ha.svarar("/api/services/", 500, {})


class Prov:
    """Ett falls sida, med allt den visat i dialogrutor och skickat till API:t."""

    def __init__(self, ctx, ha):
        self.ctx, self.ha = ctx, ha
        self.page = ctx.new_page()
        self.dialoger, self.avslut = [], 0
        self.page.on("dialog", self._dialog)
        self.page.on("request", self._anrop)

    def _dialog(self, d):
        self.dialoger.append(d.message)
        d.accept()

    def _anrop(self, r):
        if r.method == "POST" and r.url.endswith("/api/trips/finish"):
            self.avslut += 1

    # --- API (går förbi sidan och page.route) ---
    def api(self, metod, vag, data=None):
        r = self.ctx.request.fetch(B + "/api" + vag, method=metod, data=data)
        krav(r.ok, f"provets API-anrop {metod} {vag} gav {r.status} {r.text()[:200]}")
        return r.json()

    def resor(self, reg=None):
        return [t for t in self.api("GET", "/trips?include_active=true") if reg in (None, t["vehicle_reg"])]

    def resa(self, reg="ABC123"):
        t = self.resor(reg)
        krav(len(t) == 1, f"väntade en resa för {reg}, fick {len(t)}")
        return t[0]

    def pagaende(self, reg="ABC123", start=12345.6, slut=None):
        tid = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        data = {"vehicle_reg": reg, "started_at": tid, "business": True}
        if start is not None:
            data["start_odometer_km"] = start
        t = self.api("POST", "/trips/start", data)
        if slut is not None:
            self.api("PUT", f"/trips/{t['id']}", {**data, "started_at": t["started_at"], "ended_at": None,
                                                  "end_odometer_km": slut})
        return t

    # --- sidan ---
    def oppna(self, reg="ABC123"):
        self.page.goto(B + "/")
        self.page.wait_for_load_state("networkidle")
        if reg is not None:
            self.regnr(reg)

    def regnr(self, reg):
        self.falt("Regnr", self.page.locator(".toolbar")).fill(reg)
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(300)

    def falt(self, etikett, scope=None):
        scope = scope or self.page
        return scope.locator(f".field:has(> span.field-label:text-is('{etikett}'))").locator("input, select").first

    def startfalt(self):
        return self.page.get_by_placeholder(START_FALT)

    def slutfalt(self):
        return self.page.get_by_placeholder(SLUT_FALT)

    def kort(self):
        return self.page.locator(".card-warning, .card-success").first

    def synligt(self):
        return "\n".join(self.dialoger) + "\n" + self.page.locator("body").inner_text()

    def vanta_klart(self, timeout=15000):
        self.page.wait_for_function(
            "![...document.querySelectorAll('button')].some(b => /Startar…|Avslutar…/.test(b.textContent))",
            timeout=timeout)
        self.page.wait_for_timeout(250)

    def tryck(self, knapp, timeout=15000):
        self.page.get_by_role("button", name=knapp).click()
        self.vanta_klart(timeout)

    def starta(self):
        self.tryck("Starta resa")

    def avsluta(self, timeout=15000):
        self.tryck("Avsluta resa", timeout)


# --- fallen ---------------------------------------------------------------

def avslut_ha_fel(p):
    p.pagaende()
    p.oppna()
    p.avsluta()
    krav(p.resa()["ended_at"] is None, f"resan avslutades utan värde: {p.resa()}")
    krav(p.avslut == 0, "ett avslut skickades")
    text = p.kort().inner_text()
    krav(HA_500 in text, f"HA-felet saknas på kortet: {text!r}")
    krav(re.search("fyll i", text, re.I), f"kortet ber inte om värdet: {text!r}")
    krav("Redigera" in text, f"kortet nämner inte Redigera: {text!r}")
    expect(p.slutfalt()).to_be_focused()
    anrop = len(p.ha.anrop)
    p.slutfalt().press_sequentially("12358,1")
    p.avsluta()
    t = p.resa()
    krav(t["ended_at"] and t["end_odometer_km"] == 12358.1 and t["distance_km"] == 12.5, f"efter ifyllt: {t}")
    krav(len(p.ha.anrop) == anrop, "HA frågades trots ifyllt fält")


def start_ha_fel(p):
    p.oppna()
    p.starta()
    krav(p.resor() == [], f"resa startad utan värde: {p.resor()}")
    text = p.kort().inner_text()
    krav(HA_500 in text and re.search("fyll i", text, re.I), f"beskedet på startkortet: {text!r}")
    krav("Redigera" not in text, f"startkortet hänvisar till Redigera: {text!r}")
    expect(p.startfalt()).to_be_focused()
    p.startfalt().press_sequentially("12345,6")
    p.starta()
    krav(p.resa()["start_odometer_km"] == 12345.6, f"efter ifyllt: {p.resa()}")


def avslut_andra_vagen(p):
    """Force faller, avläsningen lyckas: värdet sparas utan felbesked."""
    ha_avlasning(p.ha, "12358.1")
    p.pagaende()
    p.oppna()
    p.avsluta()
    t = p.resa()
    krav(t["ended_at"] and t["end_odometer_km"] == 12358.1, f"{t}")
    krav(not p.dialoger and "status 500" not in p.synligt(), f"felbesked visas: {p.dialoger}")


def start_andra_vagen(p):
    """Avläsningen faller, force lyckas (svaret styrs i webbläsaren, riktig force tar 35 s)."""
    p.page.route("**/integrations/home-assistant/poll", lambda r: r.fulfill(status=502, json={"detail": "X"}))
    p.page.route("**/integrations/home-assistant/force-update-and-poll",
                 lambda r: r.fulfill(json={"status": "ok", "value_km": 12345.6}))
    p.oppna()
    p.starta()
    krav(p.resa()["start_odometer_km"] == 12345.6, f"{p.resa()}")
    krav(not p.dialoger, f"felbesked visas: {p.dialoger}")


def pollens_fel_visas(p):
    """Båda vägarna faller med olika fel: den vanliga avläsningens visas."""
    p.ha.svarar("/api/services/", 503, {})
    p.pagaende()
    p.oppna()
    p.avsluta()
    krav(p.resa()["ended_at"] is None, "resan avslutades utan värde")
    text = p.kort().inner_text()
    krav(HA_500 in text and "503" not in text, f"{text!r}")


def inte_installt(p):
    """Körs som en användare utan HA-inställning."""
    p.oppna()
    p.starta()
    krav(p.resor() == [], f"resa startad utan värde: {p.resor()}")
    text = p.kort().inner_text()
    krav(INTE_INSTALLT in text, f"startkortet: {text!r}")
    krav("not configured" not in p.synligt(), "den engelska texten visas")
    p.pagaende()
    p.oppna()
    p.avsluta()
    krav(p.resa()["ended_at"] is None, "resan avslutades utan värde")
    krav(INTE_INSTALLT in p.kort().inner_text(), f"avslutskortet: {p.kort().inner_text()!r}")


def annan_bil(p):
    text = "Home Assistant är kopplat till ABC123, inte XYZ789"
    p.oppna("XYZ789")
    p.starta()
    krav(p.resor() == [] and text in p.synligt(), f"start: {p.resor()} {p.dialoger}")
    p.pagaende("XYZ789")
    p.oppna("XYZ789")
    p.dialoger.clear()
    p.avsluta()
    krav(p.resa("XYZ789")["ended_at"] is None and text in p.synligt(), f"avslut: {p.dialoger}")
    krav(p.ha.anrop == [], f"HA anropades för fel bil: {[a.vag for a in p.ha.anrop]}")


def sparat_slutvarde(p):
    p.pagaende(slut=12350)
    p.pagaende("XYZ789", start=500, slut=510)
    for reg, slut, km in (("ABC123", 12350, 4.4), ("XYZ789", 510, 10)):
        p.oppna(reg)
        p.avsluta()
        t = p.resa(reg)
        krav(t["ended_at"] and t["end_odometer_km"] == slut and t["distance_km"] == km, f"{t} {p.dialoger}")
    krav(p.ha.anrop == [], f"HA frågades: {[a.vag for a in p.ha.anrop]}")


def utvagen_redigera(p):
    """Utvägen utan värde: Redigera, sätt Sluttid, spara. Nästa start fyller i slutvärdet."""
    p.pagaende()
    p.oppna()
    p.page.locator("table.data-table tbody tr", has_text="ABC123").get_by_role("button", name="Redigera").click()
    panel = p.page.locator("#edit-panel")
    tider = panel.locator("input[type=datetime-local]")
    start = datetime.fromisoformat(tider.first.input_value())
    tider.nth(1).fill((start + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M"))
    panel.get_by_role("button", name="Spara ändringar").click()
    expect(p.page.get_by_role("button", name="Starta resa")).to_be_visible()
    t = p.resa()
    krav(t["ended_at"] and t["end_odometer_km"] is None and t["distance_km"] is None, f"{t}, {p.dialoger}")
    p.startfalt().fill("12360")
    p.starta()
    forra = [t for t in p.resor() if t["ended_at"]][0]
    krav(forra["end_odometer_km"] == 12360 and forra["distance_km"] == 14.4, f"nästa start fyllde inte i: {forra}")


def tva_resor(p):
    p.oppna()
    p.startfalt().press_sequentially("12345,6")
    p.starta()
    p.slutfalt().press_sequentially("12358,1")
    p.avsluta()
    expect(p.startfalt()).to_have_value("")
    ha_avlasning(p.ha, "12360.0")
    p.starta()
    nya = [t for t in p.resor() if not t["ended_at"]]
    krav(len(nya) == 1 and nya[0]["start_odometer_km"] == 12360.0, f"nästa start hämtade inte från HA: {nya}")
    expect(p.slutfalt()).to_have_value("")


def byte_av_resa(p):
    p.pagaende()
    p.pagaende("DEF456", start=700)
    p.oppna("ABC123")
    p.slutfalt().press_sequentially("12350")
    p.regnr("DEF456")
    expect(p.slutfalt()).to_have_value("")
    p.regnr("ABC123")
    p.avsluta()
    krav(HA_500 in p.kort().inner_text(), f"inget besked att nolla: {p.kort().inner_text()!r}")
    p.regnr("DEF456")
    krav("status 500" not in p.kort().inner_text(), f"gammalt besked kvar: {p.kort().inner_text()!r}")


def kortet_visar_sparat_varde(p):
    p.pagaende("DEF456", start=None)
    p.oppna("ABC123")
    p.startfalt().press_sequentially("999")
    p.regnr("DEF456")
    text = p.kort().inner_text()
    krav("Start-odo: –" in text, f"{text!r}")


def mall_behaller_startvarde(p):
    for m in p.api("GET", "/templates"):
        p.api("DELETE", f"/templates/{m['id']}")
    p.api("POST", "/templates", {"name": "Annan bil", "business": True, "default_vehicle_reg": "DEF456"})
    p.oppna("ABC123")
    p.startfalt().press_sequentially("12345,6")
    p.falt("Mall").select_option(label="Annan bil")
    p.page.wait_for_load_state("networkidle")
    p.page.wait_for_timeout(300)
    expect(p.falt("Regnr", p.page.locator(".toolbar"))).to_have_value("DEF456")
    expect(p.startfalt()).to_have_value("12345,6")


def mellanslag(p):
    p.oppna()
    p.startfalt().press_sequentially("12 345")
    expect(p.startfalt()).to_have_value("12 345")  # fältet skrivs inte om medan man skriver
    p.starta()
    krav(p.resa()["start_odometer_km"] == 12345, f"start: {p.resa()['start_odometer_km']}")
    p.slutfalt().press_sequentially("12\u00a0358,5")  # hårt mellanslag, som vid inklistring
    p.avsluta()
    krav(p.resa()["end_odometer_km"] == 12358.5, f"slut: {p.resa()['end_odometer_km']}")
    p.page.locator("table.data-table tbody tr", has_text="ABC123").get_by_role("button", name="Redigera").click()
    panel = p.page.locator("#edit-panel")
    tider = panel.locator("input[type=datetime-local]")
    start = datetime.fromisoformat(tider.first.input_value())
    tider.nth(1).fill((start + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M"))
    p.falt("Slut mätarställning", panel).fill("12 400")
    panel.get_by_role("button", name="Spara ändringar").click()
    expect(panel.get_by_role("button", name="Spara ändringar")).to_have_count(0)
    krav(p.resa()["end_odometer_km"] == 12400, f"redigera: {p.resa()['end_odometer_km']}")


def natfel_sparande(p):
    for knapp, vag, falt, varde in (("Starta resa", "**/api/trips/start", p.startfalt, "12345,6"),
                                    ("Avsluta resa", "**/api/trips/finish", p.slutfalt, "12358,1")):
        if knapp == "Starta resa":
            p.oppna()
        p.page.route(vag, lambda r: r.abort())
        falt().press_sequentially(varde)
        p.dialoger.clear()
        p.tryck(knapp)
        text = p.synligt()
        krav(re.search(r"\bnå(dde)?\b[^.\n]*server|server[^\n]*\bnå", text, re.I), f"{knapp}: inget om servern: {p.dialoger} {p.kort().inner_text()!r}")
        krav(re.search("osäkert", text, re.I) and re.search("ladda om", text, re.I),
             f"{knapp}: säger inte att det är osäkert och att sidan ska laddas om: {p.kort().inner_text()!r}")
        expect(p.page.get_by_role("button", name=knapp)).to_be_enabled()
        p.page.unroute(vag)
        p.tryck(knapp)
    t = p.resa()
    krav(t["ended_at"] and t["distance_km"] == 12.5, f"nytt försök: {t}")


def natfel_hamtning(p):
    p.page.route("**/api/integrations/**", lambda r: r.abort())
    p.oppna()
    p.starta()
    krav(p.resor() == [], f"resa startad utan värde: {p.resor()}")
    krav(re.search("server", p.kort().inner_text(), re.I), f"{p.kort().inner_text()!r}")


def html_504(p):
    p.page.route("**/api/integrations/**", lambda r: r.fulfill(
        status=504, content_type="text/html", body="<html><body><h1>504 Gateway Time-out</h1></body></html>"))
    p.pagaende()
    p.oppna()
    p.avsluta()
    krav(p.resa()["ended_at"] is None and p.avslut == 0, f"avslutad utan värde: {p.resa()}")
    text = p.kort().inner_text()
    krav("HTTP 504" in text and "<" not in text and "Gateway" not in text, f"{text!r}")


def sidans_felbesked(p):
    lagre = "Slutmätarställningen 12000 är lägre än startmätarställningen 12345.6"

    def klartext(var, detail):
        text = p.synligt()
        krav(detail in text and '"detail"' not in text and "{" not in text, f"{var}: {p.dialoger}")
        p.dialoger.clear()

    p.pagaende()
    p.oppna()
    p.slutfalt().press_sequentially("12000")
    p.avsluta()
    klartext("avsluta", lagre)

    p.page.locator("table.data-table tbody tr", has_text="ABC123").get_by_role("button", name="Redigera").click()
    panel = p.page.locator("#edit-panel")
    p.falt("Slut mätarställning", panel).fill("12000")
    with p.page.expect_response(lambda r: r.request.method == "PUT"):
        panel.get_by_role("button", name="Spara ändringar").click()
    p.page.wait_for_timeout(300)
    klartext("redigera", lagre)

    p.page.route(re.compile(r".*/api/trips/\d+$"), lambda r: r.fulfill(status=409, json={"detail": "Resan är låst"}))
    with p.page.expect_response(lambda r: r.request.method == "DELETE"):
        panel.get_by_role("button", name="Ta bort").click()
    p.page.wait_for_timeout(300)
    klartext("ta bort", "Resan är låst")

    p.page.route("**/api/trips/start", lambda r: r.fulfill(status=400, json={"detail": "Bilen är upptagen"}))
    p.regnr("DEF456")
    p.startfalt().press_sequentially("1")
    p.starta()
    klartext("starta", "Bilen är upptagen")


def sent_ha_svar_efter_bilbyte(p):
    """HA:s fel kommer efter att föraren bytt bil: inget sparas och beskedet visas inte på den andra bilens kort."""
    p.pagaende()
    p.pagaende("DEF456", start=700)
    p.oppna("ABC123")
    ko = []
    p.page.route("**/api/integrations/home-assistant/*", lambda r: ko.append(r))

    def slapp():
        for _ in range(100):
            if ko:
                return ko.pop(0).fulfill(status=502, json={"detail": HA_500})
            p.page.wait_for_timeout(50)
        raise AssertionError("inget HA-anrop")

    p.page.get_by_role("button", name="Avsluta resa").click()
    p.page.wait_for_timeout(200)
    p.regnr("DEF456")
    slapp()
    slapp()
    p.vanta_klart()
    krav(all(t["ended_at"] is None for t in p.resor()), f"något avslutades: {p.resor()}")
    krav("status 500" not in p.kort().inner_text(), f"ABC:s besked på DEF:s kort: {p.kort().inner_text()!r}")
    expect(p.slutfalt()).to_be_editable()


def byte_under_sparandet(p):
    """Bilbyte medan avslutet är på väg: resan som trycktes sparas med sitt värde, den andra rörs inte."""
    p.pagaende()
    p.pagaende("DEF456", start=700)
    p.oppna("ABC123")
    ko = []
    p.page.route("**/api/trips/finish", lambda r: ko.append(r))
    p.slutfalt().press_sequentially("12358,1")
    p.page.get_by_role("button", name="Avsluta resa").click()
    p.page.wait_for_timeout(200)
    p.regnr("DEF456")
    ko.pop(0).continue_()
    p.vanta_klart()
    abc, annan = p.resa(), p.resa("DEF456")
    krav(abc["end_odometer_km"] == 12358.1 and abc["distance_km"] == 12.5, f"{abc}")
    krav(annan["ended_at"] is None and annan["end_odometer_km"] is None, f"{annan}")


def sparrat_falt(p):
    """Kortets mätarfält går inte att skriva i medan start eller avslut pågår."""
    ko = []
    p.page.route("**/api/integrations/home-assistant/*", lambda r: ko.append(r))
    p.oppna()
    for knapp, falt in (("Starta resa", p.startfalt), ("Avsluta resa", p.slutfalt)):
        if knapp == "Avsluta resa":
            p.pagaende()
            p.oppna()
        p.page.get_by_role("button", name=knapp).click()
        expect(falt()).not_to_be_editable(timeout=2000)
        for _ in range(2):
            for _ in range(100):
                if ko:
                    break
                p.page.wait_for_timeout(50)
            ko.pop(0).fulfill(status=502, json={"detail": HA_500})
        p.vanta_klart()
        expect(falt()).to_be_editable()
        expect(falt()).to_be_focused()


def ha_ko(p):
    """Håller HA-anropen tills fallet släpper dem. Returnerar släpp(): båda vägarna svarar 502."""
    ko = []
    p.page.route("**/api/integrations/home-assistant/*", lambda r: ko.append(r))

    def slapp():
        for _ in range(2):
            for _ in range(100):
                if ko:
                    break
                p.page.wait_for_timeout(50)
            ko.pop(0).fulfill(status=502, json={"detail": HA_500})
        p.vanta_klart()

    return slapp


def tappat_startsvar(p):
    """Servern sparar men svaret tappas: efter avslutet ligger startvärdet inte kvar till nästa resa."""
    def tappa(r):
        r.fetch()
        r.abort()

    p.page.route("**/api/trips/start", tappa)
    p.oppna()
    p.startfalt().press_sequentially("12345,6")
    p.starta()
    p.page.unroute("**/api/trips/start")
    p.regnr("XYZ789")
    p.regnr("ABC123")
    p.slutfalt().press_sequentially("12358,1")
    p.avsluta()
    expect(p.startfalt()).to_have_value("")
    ha_avlasning(p.ha, "12360.0")
    p.starta()
    nya = [t for t in p.resor() if not t["ended_at"]]
    krav(len(nya) == 1 and nya[0]["start_odometer_km"] == 12360.0, f"{nya}")


def tappat_startsvar_bilbyte(p):
    """Som tappat_startsvar, men regnr byts medan avslutet är på väg."""
    def tappa(r):
        r.fetch()
        r.abort()

    p.page.route("**/api/trips/start", tappa)
    p.oppna()
    p.startfalt().press_sequentially("12345,6")
    p.starta()
    p.page.unroute("**/api/trips/start")
    p.regnr("XYZ789")
    p.regnr("ABC123")
    ko = []
    p.page.route("**/api/trips/finish", lambda r: ko.append(r))
    p.slutfalt().press_sequentially("12358,1")
    p.page.get_by_role("button", name="Avsluta resa").click()
    p.page.wait_for_timeout(200)
    p.regnr("DEF456")
    ko.pop(0).continue_()
    p.vanta_klart()
    expect(p.startfalt()).to_have_value("")
    p.regnr("ABC123")
    ha_avlasning(p.ha, "12360.0")
    p.starta()
    nya = [t for t in p.resor() if not t["ended_at"]]
    krav(len(nya) == 1 and nya[0]["start_odometer_km"] == 12360.0, f"{nya}")


def fel_efter_sidbyte(p):
    """Föraren byter sida under väntan och hämtningen faller: en ruta säger att resan inte sparades."""
    slapp = ha_ko(p)
    p.pagaende()
    p.oppna()
    p.page.get_by_role("button", name="Avsluta resa").click()
    p.page.get_by_role("link", name="Mallar").first.click()
    p.page.wait_for_url("**/templates")
    p.page.wait_for_load_state("networkidle")
    slapp()
    p.page.wait_for_timeout(500)
    krav(len(p.dialoger) == 1 and "ABC123" in p.dialoger[0] and HA_500 in p.dialoger[0]
         and "inte sparad" in p.dialoger[0], f"{p.dialoger}")
    krav(p.resa()["ended_at"] is None, f"{p.resa()}")


def regnr_i_tomt_filter(p):
    """Samma resa visas när regnr skrivits under väntan: beskedet står på kortet."""
    slapp = ha_ko(p)
    p.pagaende()
    p.oppna(None)
    p.page.get_by_role("button", name="Avsluta resa").click()
    p.regnr("ABC123")
    slapp()
    text = p.kort().inner_text()
    krav(HA_500 in text and not p.dialoger, f"{text!r} {p.dialoger}")
    expect(p.slutfalt()).to_be_focused()


def alert_vid_annan_resa(p):
    """Annan resa eller annat regnr visas när felet kommer: en ruta med det ursprungliga regnumret."""
    slapp = ha_ko(p)
    p.pagaende()
    p.pagaende("DEF456", start=700)
    for reg, knapp, annan in (("ABC123", "Avsluta resa", "DEF456"), ("XYZ789", "Starta resa", "GHI012")):
        p.api("PUT", "/settings", {"ha_vehicle_reg": ""})
        p.oppna(reg)
        p.dialoger.clear()
        p.page.get_by_role("button", name=knapp).click()
        p.regnr(annan)
        slapp()
        krav(len(p.dialoger) == 1 and reg in p.dialoger[0] and HA_500 in p.dialoger[0]
             and "inte sparad" in p.dialoger[0], f"{knapp}: {p.dialoger}")
        krav(HA_500 not in p.kort().inner_text(), f"{knapp}: {p.kort().inner_text()!r}")


def klart_efter_bilbyte(p):
    """Avslutet blir klart efter bilbyte: listan och kortet gäller den bil som visas."""
    p.pagaende()
    p.pagaende("DEF456", start=700)
    p.oppna("ABC123")
    ko = []
    p.page.route("**/api/trips/finish", lambda r: ko.append(r))
    p.slutfalt().press_sequentially("12358,1")
    p.page.get_by_role("button", name="Avsluta resa").click()
    p.page.wait_for_timeout(200)
    p.regnr("DEF456")
    ko.pop(0).continue_()
    p.vanta_klart()
    p.page.wait_for_load_state("networkidle")
    p.page.wait_for_timeout(300)
    text = p.kort().inner_text()
    krav("Start-odo: 700" in text, f"{text!r}")


def serverfel_sparande(p):
    """500 på sparandet: osäkert om resan sparades."""
    for knapp, vag, falt, varde in (("Starta resa", "**/api/trips/start", p.startfalt, "12345,6"),
                                    ("Avsluta resa", "**/api/trips/finish", p.slutfalt, "12358,1")):
        if knapp == "Avsluta resa":
            p.pagaende()
        p.oppna()
        p.page.route(vag, lambda r: r.fulfill(status=500, body="Internal Server Error"))
        falt().press_sequentially(varde)
        p.tryck(knapp)
        text = p.kort().inner_text()
        krav("HTTP 500" in text and "osäkert" in text and re.search("ladda om", text, re.I) and not p.dialoger,
             f"{knapp}: {text!r} {p.dialoger}")
        p.page.unroute(vag)


def langsam_force(p):
    """Riktig force (minst 35 s) genom webbens rewrite. HA:s värde ändras först vid cacheuppdateringen."""
    p.ha.svarar_varde("12345.6")
    p.ha.svarar("/api/services/", 200, [])
    # API:t läser av direkt efter cacheuppdateringen: svaret dröjer så att värdet hinner bytas.
    p.ha.svarar("/api/services/kia_uvo/update", 200, [], fordrojning=1)

    def bilen_laddar_upp():
        while not any(a.vag.endswith("/update") for a in p.ha.anrop):
            time.sleep(0.2)
        p.ha.svarar_varde("12360.0")

    threading.Thread(target=bilen_laddar_upp, daemon=True).start()
    p.pagaende()
    p.oppna()
    fore = time.monotonic()
    p.avsluta(timeout=120000)
    tid = time.monotonic() - fore
    t = p.resa()
    krav(t["end_odometer_km"] == 12360.0, f"gammalt eller inget värde efter {tid:.0f} s: {t['end_odometer_km']}")
    krav(tid >= 35 and not p.dialoger, f"{tid:.0f} s, {p.dialoger}")


# --- ticket 02: felsvar på övriga sidor -----------------------------------

def meddelanden(p):
    """Det sidan säger om fel: dialogrutor, felrutor och statusraden."""
    return "\n".join(p.dialoger + p.page.locator(".alert-error, .status-bar").all_inner_texts())


def vanta_besked(p, var, monster):
    for _ in range(40):
        text = meddelanden(p)
        if re.search(monster, text):
            break
        p.page.wait_for_timeout(100)
    krav(re.search(monster, text), f"{var}: väntade /{monster}/, fick {text!r}")
    krav(not re.search(r'[{}<>]|"detail"|"error"', text), f"{var}: rått svar: {text!r}")


def falla(p, monster, metod, **svar):
    """Anrop med rätt metod får det styrda svaret (inget svar alls = nätfel). Övriga går till API:t."""
    def hantera(r):
        if r.request.method != metod:
            r.fallback()
        elif svar:
            r.fulfill(**svar)
        else:
            r.abort()

    p.page.route(monster, hantera)


def tre_svar(p, monster, metod, utlos):
    """`detail` som text, svar som inte är JSON och nätfel. utlos() öppnar sidan och trycker."""
    for var, svar, vantat in (
            ("detail", {"status": 400, "json": {"detail": "Provets felbesked"}}, "Provets felbesked"),
            ("inte JSON", {"status": 502, "content_type": "text/html", "body": "<html>Bad Gateway</html>"}, "HTTP 502"),
            ("nätfel", {}, r"(?i)server[^\n]*\bnå|\bnå(dde)?\b[^\n]*server")):
        falla(p, monster, metod, **svar)
        p.dialoger.clear()
        utlos()
        vanta_besked(p, var, vantat)
        p.page.unroute(monster)


def sida(p, vag):
    p.page.goto(B + vag)
    p.page.wait_for_load_state("networkidle")


def knapp(scope, namn):
    scope.get_by_role("button", name=namn, exact=True).click()


def rad(p, text):
    return p.page.locator("table.data-table tbody tr", has_text=text)


def fyll_mall(p, namn):
    sida(p, "/templates")
    p.falt("Namn").fill(namn)
    knapp(p.page, "Skapa mall")


def admin_skapa(p):
    def utlos():
        sida(p, "/admin")
        p.falt("Användarnamn").fill("provare")
        p.falt("Lösenord (minst 8 tecken)").fill("Bara-for-prov-456")
        knapp(p.page, "Skapa användare")

    tre_svar(p, "**/api/admin/users", "POST", utlos)


def admin_ta_bort(p):
    if not any(u["username"] == "tabort" for u in p.api("GET", "/admin/users")):
        p.api("POST", "/admin/users", {"username": "tabort", "password": "Bara-for-prov-456"})

    def utlos():
        sida(p, "/admin")
        knapp(rad(p, "tabort"), "Ta bort")

    tre_svar(p, re.compile(r".*/api/admin/users/\d+$"), "DELETE", utlos)


def mall_spara(p):
    tre_svar(p, "**/api/templates", "POST", lambda: fyll_mall(p, "Ny mall"))


def mall_ta_bort(p):
    if not any(m["name"] == "Kvar" for m in p.api("GET", "/templates")):
        p.api("POST", "/templates", {"name": "Kvar", "business": True})

    def utlos():
        sida(p, "/templates")
        knapp(rad(p, "Kvar"), "Ta bort")

    tre_svar(p, re.compile(r".*/api/templates/\d+$"), "DELETE", utlos)


def installningar_spara(p):
    def utlos():
        sida(p, "/settings")
        knapp(p.page, "Spara")

    tre_svar(p, "**/api/settings", "PUT", utlos)


def testknapp(p, namn, vag):
    p.api("PUT", "/settings", {"ha_vehicle_reg": ""})

    def utlos():
        sida(p, "/settings")
        knapp(p.page, namn)

    utlos()  # riktig kedja: låtsas-HA svarar 500
    vanta_besked(p, "HA-fel", HA_500)
    tre_svar(p, f"**/api/integrations/home-assistant/{vag}", "POST", utlos)


def testa_poll(p):
    testknapp(p, "Testa Poll", "poll")
    # Ett lyckat svar visas som förut.
    p.ha.svarar_varde("4711.0")
    p.dialoger.clear()
    sida(p, "/settings")
    knapp(p.page, "Testa Poll")
    vanta_tills = time.monotonic() + 5
    while not p.dialoger and time.monotonic() < vanta_tills:
        p.page.wait_for_timeout(100)
    krav(p.dialoger and p.dialoger[0].startswith("Poll OK:") and "4711" in p.dialoger[0], f"lyckad poll: {p.dialoger}")


def testa_force(p):
    testknapp(p, "Testa Force", "force-update-and-poll")


def logga_in(p, losen):
    sida(p, "/login")
    p.falt("Användarnamn").fill(ADMIN[0])
    p.falt("Lösenord").fill(losen)
    knapp(p.page, "Logga in")


def inloggning(p):
    logga_in(p, "fel-losenord")
    vanta_besked(p, "fel lösenord", "Fel användarnamn eller lösenord")
    tre_svar(p, "**/api/auth/login", "POST", lambda: logga_in(p, "x"))
    falla(p, "**/api/auth/login", "POST", status=429, json={"error": "Rate limit exceeded: 5 per 1 minute"})
    logga_in(p, "x")
    vanta_besked(p, "hastighetsgränsen", "Rate limit exceeded")
    p.page.unroute("**/api/auth/login")
    logga_in(p, ADMIN[1])
    p.page.wait_for_url(B + "/")


def lista_422(p):
    """422: fält och meddelande, aldrig det inskickade värdet (vid inloggning är det lösenordet)."""
    for var, monster, falt, utlos in (
            ("mall", "**/api/templates", "name", lambda: fyll_mall(p, "Ny mall")),
            ("inloggning", "**/api/auth/login", "password", lambda: logga_in(p, "x"))):
        falla(p, monster, "POST", status=422, json={"detail": [
            {"type": "string_type", "loc": ["body", falt], "msg": "Input should be a valid string",
             "input": "HEMLIGT-INSKICKAT"}]})
        p.dialoger.clear()
        utlos()
        vanta_besked(p, var, f"{falt}: Input should be a valid string")
        krav("HEMLIGT" not in meddelanden(p), f"{var}: det inskickade värdet visas: {meddelanden(p)!r}")
        p.page.unroute(monster)


def redigera_utan_svar(p, knappen, metod, pagar):
    p.pagaende()
    p.oppna()
    rad(p, "ABC123").get_by_role("button", name="Redigera").click()
    falla(p, re.compile(r".*/api/trips/\d+$"), metod)
    p.dialoger.clear()
    knapp(p.page, knappen)
    vanta_besked(p, knappen, r"Servern gick inte att nå[^\n]*osäkert om " + pagar)
    expect(p.page.get_by_role("button", name=knappen, exact=True)).to_be_enabled()


def redigera_spara_utan_svar(p):
    redigera_utan_svar(p, "Spara ändringar", "PUT", "ändringen sparades")


def redigera_ta_bort_utan_svar(p):
    redigera_utan_svar(p, "Ta bort", "DELETE", "resan togs bort")


CHROMIUM = [avslut_ha_fel, start_ha_fel, avslut_andra_vagen, start_andra_vagen, pollens_fel_visas, inte_installt,
            annan_bil, sparat_slutvarde, utvagen_redigera, tva_resor, byte_av_resa, kortet_visar_sparat_varde,
            mall_behaller_startvarde, mellanslag, natfel_sparande, natfel_hamtning, html_504, sidans_felbesked,
            sent_ha_svar_efter_bilbyte, byte_under_sparandet, sparrat_falt,
            tappat_startsvar, regnr_i_tomt_filter, alert_vid_annan_resa, klart_efter_bilbyte, serverfel_sparande,
            tappat_startsvar_bilbyte, fel_efter_sidbyte]
DELAR = {"chromium": ("chromium", CHROMIUM), "webkit": ("webkit", [avslut_ha_fel, start_ha_fel]),
         "langsam": ("chromium", [langsam_force]),
         "sidor": ("chromium", [admin_skapa, admin_ta_bort, mall_spara, mall_ta_bort, installningar_spara,
                                testa_poll, testa_force, inloggning, lista_422,
                                redigera_spara_utan_svar, redigera_ta_bort_utan_svar])}


def vanta_pa_stacken(ctx):
    for _ in range(100):
        try:
            if ctx.request.get(B + "/api/health").ok and ctx.request.get(B + "/login").ok:
                return
        except Exception:
            pass
        time.sleep(0.3)
    raise SystemExit("webben eller API:t svarar inte inom 30 s")


def main():
    delen = sys.argv[1]
    motor, fallen = DELAR[delen]
    valda = [x for x in os.environ.get("FALL", "").split(",") if x]
    fallen = [f for f in fallen if not valda or f.__name__ in valda]
    gron = 0
    with sync_playwright() as pw:
        br = getattr(pw, motor).launch()

        def kontext(uppgifter):
            ctx = br.new_context(locale="sv-SE", timezone_id="Europe/Stockholm", viewport={"width": 1280, "height": 900})
            ctx.set_default_timeout(8000)
            vanta_pa_stacken(ctx)
            r = ctx.request.post(B + "/api/auth/login", data={"username": uppgifter[0], "password": uppgifter[1]})
            krav(r.ok, f"inloggning {uppgifter[0]}: {r.status}")
            return ctx

        admin = kontext(ADMIN)
        utan_ha = None
        if inte_installt in fallen:
            admin.request.post(B + "/api/admin/users", data={"username": UTAN_HA[0], "password": UTAN_HA[1]})
            utan_ha = kontext(UTAN_HA)

        for i, fn in enumerate(fallen):
            ha = FakeHA()
            ha_fel(ha)
            p = None
            try:
                p = Prov(utan_ha if fn is inte_installt else admin, ha)
                for t in p.resor():
                    p.api("DELETE", f"/trips/{t['id']}")
                if fn is not inte_installt:
                    p.api("PUT", "/settings", {"ha_base_url": ha.url, "ha_token": "prov",
                                               "ha_odometer_entity": "sensor.odo", "ha_vehicle_reg": "ABC123"})
                fn(p)
                gron += 1
                print(f"OK  {delen} {fn.__name__}", flush=True)
            except Exception as e:
                rad = " | ".join(x for x in str(e).split("\n")[:6] if x)[:400]
                print(f"RÖD {delen} {fn.__name__}: {rad}", flush=True)
            finally:
                if p:
                    p.page.close()
                ha.stang()
        br.close()
    print(f"delen {delen}: {len(fallen)} klara, {len(fallen) - gron} röda", flush=True)


main()
