"""Ett låtsas-HA: en riktig HTTP-server på loopback som testet bestämmer svaren för."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace


class FakeHA:
    def __init__(self):
        self.anrop = []          # SimpleNamespace(metod, vag, auth, kropp)
        self._svar = {}          # början av vägen -> (status, kropp, fördröjning)
        self._slapp = threading.Event()
        self.svarar_varde("1234.5")
        self.svarar("/api/services/", 200, [])
        ha = self

        class Hanterare(BaseHTTPRequestHandler):
            def _hantera(self):
                langd = int(self.headers.get("Content-Length", 0))
                vag = "/" + self.path.lstrip("/")
                ha.anrop.append(SimpleNamespace(
                    metod=self.command, vag=vag, auth=self.headers.get("Authorization"),
                    kropp=self.rfile.read(langd).decode(),
                ))
                traffar = [v for v in ha._svar if vag.startswith(v)]
                status, kropp, fordrojning = ha._svar[max(traffar, key=len)] if traffar else (404, b"", 0)
                if fordrojning:
                    ha._slapp.wait(fordrojning)
                try:
                    self.send_response(status)
                    self.send_header("Content-Length", str(len(kropp)))
                    self.end_headers()
                    self.wfile.write(kropp)
                except OSError:
                    pass  # klienten har gett upp

            do_GET = do_POST = _hantera

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Hanterare)
        self._server.daemon_threads = True
        self._server.block_on_close = False
        self.url = f"http://127.0.0.1:{self._server.server_port}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def svarar(self, vag, status, kropp, fordrojning=0):
        """kropp: bytes skickas som de är, allt annat som JSON."""
        data = kropp if isinstance(kropp, bytes) else json.dumps(kropp).encode()
        self._svar[vag] = (status, data, fordrojning)

    def svarar_varde(self, varde):
        self.svarar("/api/states/", 200, {"state": varde})

    def stang(self):
        self._slapp.set()
        self._server.shutdown()
        self._server.server_close()
