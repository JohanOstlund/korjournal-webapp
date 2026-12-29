"""Engångsprov (R3): README:s secrets.yaml och rest_command laddas av Home Assistants egen kod.

Körs i en engångscontainer på ett internt nät utan väg ut, aldrig i ett HA i drift:
  docker run --rm --network <eget --internal-nät> --memory 2g --name korjournal-webapp-issue23-ha \
    -v "$PWD/README.md:/in/README.md:ro" -v "$PWD/.team/issue-23/prov/ha_prov.py:/in/prov.py:ro" \
    --entrypoint timeout ghcr.io/home-assistant/home-assistant:stable 120 python3 /in/prov.py
Skriver en rad "ANROP {json}" per anrop som HA skickar.
"""
import asyncio
import json
import re
import tempfile
from pathlib import Path

from aiohttp import web
from homeassistant.config import async_hass_config_yaml
from homeassistant.const import __version__
from homeassistant.core import HomeAssistant
from homeassistant import config_entries, loader
from homeassistant.bootstrap import async_load_base_functionality
from homeassistant.setup import async_setup_component


async def main():
    readme = Path("/in/README.md").read_text()
    block = re.findall(r"^```yaml\n(.*?)^```", readme, re.M | re.S)
    [konfig] = [b for b in block if "rest_command:" in b]
    [secrets] = [b for b in block if b != konfig]
    mapp = Path(tempfile.mkdtemp())
    (mapp / "configuration.yaml").write_text(konfig)
    (mapp / "secrets.yaml").write_text(secrets.replace("<SERVER_HOST>:8080", "127.0.0.1:18765"))

    async def ta_emot(req):
        print("ANROP " + json.dumps({"metod": req.method, "vag": req.path, "typ": req.headers.get("Content-Type"),
              "auth": req.headers.get("Authorization"), "kropp": await req.text()}), flush=True)
        return web.json_response({})

    app = web.Application()
    app.router.add_route("*", "/{v:.*}", ta_emot)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 18765).start()

    hass = HomeAssistant(str(mapp))
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    await hass.config_entries.async_initialize()
    await async_load_base_functionality(hass)
    conf = await async_hass_config_yaml(hass)
    await async_setup_component(hass, "network", {})
    print("HA", __version__, "setup:", await async_setup_component(hass, "rest_command", conf), flush=True)

    data = {"car_reg": "ABC123", "start_odo": 12345, "end_odo": 12420, "purpose": 'Möte "A" \\ åäö <b>&',
            "start_addr": "Storgatan 1", "end_addr": "Kundvägen 2", "driver": "Test O'Förare"}
    for namn, d in (("kj_force_update", {}), ("kj_create_trip", data)):
        await hass.services.async_call("rest_command", namn, d, blocking=True)
        print("KLAR", namn, flush=True)
    await hass.async_stop(force=True)
    await runner.cleanup()


asyncio.run(main())
