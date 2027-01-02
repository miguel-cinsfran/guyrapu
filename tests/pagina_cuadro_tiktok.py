# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página local con la estructura del cuadro de TikTok, para las pruebas.

Sirve en 127.0.0.1 una página con la forma del cuadro de TikTok. No entra a
TikTok ni usa ninguna cuenta. Cada ruta cambia un solo dato: `/` tiene sesión, `/sin_sesion`
no, `/sin_cuadro` no trae el cuadro y `/desaparece` lo quita a la segunda.
Todo pedido que llega al servidor queda anotado en `pedidos`.
"""

import http.server
import json
import threading
from urllib.parse import parse_qs, urlsplit

_CUADRO = """<div data-e2e="live-chat-input-container"><div style="width:calc(100% - 40px)"><div><div><div tabindex="0">
<div contenteditable="plaintext-only" data-e2e="room-chat-input-field" maxlength="150" style="min-height:38px" placeholder="Escribe algo..."></div>
<div aria-expanded="false" aria-haspopup="dialog"></div></div></div></div><div><div data-e2e="room-chat-emoji-btn" aria-expanded="false" aria-haspopup="dialog"><svg width="24" height="24"></svg></div>
<div data-e2e="room-chat-send-btn"><svg width="14" height="14"></svg></div></div></div><div><div data-e2e="room-chat-like-btn" aria-haspopup="dialog"><svg width="24" height="24"></svg></div></div></div></div>"""

_PLANTILLA = """<!doctype html><html><head><title>Fulana (@fulana) está emitiendo LIVE - TikTok LIVE</title></head><body>
<div><a href="#x">Iniciar sesión</a><button>Seguir</button></div><div><div>mensajes</div>
__CUADRO__
</div>
<video src="/pull-flv/video.flv" autoplay preload="auto"></video>
<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">{"__DEFAULT_SCOPE__":{"webapp.app-context":{"user":{"uniqueId":"__CUENTA__"}}}}</script>
<script>
window.enviarPrueba = (t) => fetch('/webcast/room/chat/?content=' + encodeURIComponent(t), {method: 'POST'});
window.irFuera = () => { location.href = 'http://localhost:' + location.port + '/fuera'; };
window.abrirFuera = () => window.open('http://localhost:' + location.port + '/ventana');
fetch('/pull-flv/video.flv').catch(() => {});
__QUITAR__
window.guyrapu.postMessage(JSON.stringify({tipo: 'prueba', valor: 'cargada'}));
</script></body></html>"""

_QUITAR_DESPUES = ("setTimeout(() => document.querySelector("
                   "'[data-e2e=live-chat-input-container]').remove(), 1000);")


def pagina(ruta):
    """El HTML de una ruta de la prueba."""
    cuenta = "" if ruta == "/sin_sesion" else "fulana"
    cuadro = "" if ruta == "/sin_cuadro" else _CUADRO
    quitar = _QUITAR_DESPUES if ruta == "/desaparece" else ""
    return (_PLANTILLA.replace("__CUADRO__", cuadro)
            .replace("__CUENTA__", cuenta).replace("__QUITAR__", quitar))


class Servidor:
    """Sirve la página de prueba y anota los pedidos que recibe."""

    def __init__(self):
        self.pedidos = []
        servidor = self

        class Manejador(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                ruta = urlsplit(self.path)
                servidor.pedidos.append(ruta.path)
                if ruta.path == "/webcast/room/chat/":
                    self._responder_chat(ruta.query)
                    return
                self._enviar(200, "text/html; charset=utf-8",
                             pagina(ruta.path).encode("utf-8"))

            def do_POST(self):
                ruta = urlsplit(self.path)
                servidor.pedidos.append(ruta.path)
                if ruta.path == "/webcast/room/chat/":
                    self._responder_chat(ruta.query)
                    return
                self._enviar(404, "text/plain", b"")

            def _responder_chat(self, consulta):
                texto = parse_qs(consulta).get("content", [""])[0]
                if texto == "mal":
                    datos = {"status_code": 40001, "data": {"prompts": "No"}}
                else:
                    datos = {"status_code": 0,
                             "data": {"msg_id_str": "123"}}
                self._enviar(200, "application/json",
                             json.dumps(datos).encode("utf-8"))

            def _enviar(self, codigo, tipo, cuerpo):
                self.send_response(codigo)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)

            def log_message(self, *args):
                pass

        self._servidor = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), Manejador)
        threading.Thread(target=self._servidor.serve_forever,
                         daemon=True).start()

    @property
    def puerto(self):
        return self._servidor.server_port

    def direccion(self, ruta="/"):
        return f"http://127.0.0.1:{self.puerto}{ruta}"

    def cerrar(self):
        self._servidor.shutdown()
        self._servidor.server_close()
