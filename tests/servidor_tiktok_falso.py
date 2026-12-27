# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Servidor HTTP local que imita lo poco que la escritura de TikTok necesita."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


_COOKIE_POR_DEFECTO = "sesion-de-prueba"
_USUARIO_POR_DEFECTO = "cuenta-uno"
_IDENTIFICADOR_POR_DEFECTO = "1001"
_SALA_POR_DEFECTO = {
    "status_code": 0,
    "data": {"user": {"roomId": "sala-1"},
             "liveRoom": {"status": 2}},
}
_ENTRAR_POR_DEFECTO = {"status_code": 0, "data": {}}
_MENSAJE_POR_DEFECTO = {
    "status_code": 0,
    "data": {"msg_id_str": "mensaje-1"},
}
_FIRMA = (
    "aid=1988&X-Bogus=1&X-Gnarly=2&X-Dynosaur=3&msToken=4&channel_id=5"
    "&req_from=6&search_keywords=7&max_time=8&related_live_tag=9"
    "&content_type=10&need_room_count=11"
)



class _Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.server.dueno._atender(self, "GET")

    def do_POST(self):
        self.server.dueno._atender(self, "POST")

    def log_message(self, formato, *argumentos):
        return


class ServidorTikTokFalso:
    """Atiende las rutas de sala, entrada y mensaje y guarda lo recibido."""

    def __init__(self):
        self.cookie_sesion = _COOKIE_POR_DEFECTO
        self._lock = threading.Lock()
        self._pedidos = []
        self._servidor = None
        self._hilo = None
        self.origen = ""
        self.usuario_sesion = _USUARIO_POR_DEFECTO
        self.identificador_sesion = _IDENTIFICADOR_POR_DEFECTO
        self.reiniciar()

    def reiniciar(self):
        """Vuelve a las respuestas de fábrica y olvida los pedidos."""
        with self._lock:
            self._pedidos.clear()
            self.usuario_sesion = _USUARIO_POR_DEFECTO
            self.identificador_sesion = _IDENTIFICADOR_POR_DEFECTO
            self._configurar("sala", _SALA_POR_DEFECTO)
            self._configurar("entrar", _ENTRAR_POR_DEFECTO)
            self._configurar("mensaje", _MENSAJE_POR_DEFECTO)

    def configurar_usuario(self, usuario, identificador=None):
        with self._lock:
            self.usuario_sesion = usuario
            self.identificador_sesion = identificador

    def _configurar(self, clave, cuerpo, estado=200):
        setattr(self, f"_estado_{clave}", estado)
        setattr(self, f"_cuerpo_{clave}", cuerpo)

    def configurar_sala(self, cuerpo, estado=200):
        with self._lock:
            self._configurar("sala", cuerpo, estado)

    def configurar_entrar(self, cuerpo, estado=200):
        with self._lock:
            self._configurar("entrar", cuerpo, estado)

    def configurar_mensaje(self, cuerpo, estado=200):
        with self._lock:
            self._configurar("mensaje", cuerpo, estado)

    def iniciar(self):
        """Levanta el servidor en 127.0.0.1 y devuelve su origen."""
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Manejador)
        servidor.dueno = self
        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        self._servidor = servidor
        self._hilo = hilo
        self.origen = f"http://127.0.0.1:{servidor.server_address[1]}"
        return self.origen

    def detener(self):
        if self._servidor is None:
            return
        self._servidor.shutdown()
        self._servidor.server_close()
        self._hilo.join(timeout=5.0)
        self._servidor = None
        self._hilo = None

    def pedidos_de(self, ruta):
        with self._lock:
            return [dict(pedido) for pedido in self._pedidos
                    if pedido["ruta"] == ruta]

    def ultimo(self, ruta):
        pedidos = self.pedidos_de(ruta)
        return pedidos[-1] if pedidos else None

    def _atender(self, manejador, metodo):
        partes = urlsplit(manejador.path)
        largo = int(manejador.headers.get("Content-Length") or 0)
        cuerpo = manejador.rfile.read(largo).decode("utf-8", "replace")
        pedido = {
            "metodo": metodo,
            "ruta": partes.path,
            "consulta": parse_qs(partes.query),
            "consulta_cruda": partes.query,
            "cuerpo": cuerpo,
        }
        with self._lock:
            self._pedidos.append(pedido)
        self._responder(manejador, partes.path)

    def _pagina(self):
        with self._lock:
            usuario = self.usuario_sesion
            identificador = self.identificador_sesion
        contexto = {}
        if usuario:
            user = {"uniqueId": usuario}
            if identificador:
                user["uid"] = identificador
            contexto["user"] = user
        datos = {"__DEFAULT_SCOPE__": {"webapp.app-context": contexto}}
        return (
            "<!DOCTYPE html><html><body>TikTok falso"
            "<script id=\"__UNIVERSAL_DATA_FOR_REHYDRATION__\""
            " type=\"application/json\">" + json.dumps(datos) + "</script>"
            "<script>fetch('/webcast/feed/?" + _FIRMA + "',"
            " {credentials: 'include'});</script></body></html>"
        )

    def _responder(self, manejador, ruta):
        if ruta == "/live/explore/Popular":
            cabeceras = {}
            if self.cookie_sesion is not None:
                cabeceras["Set-Cookie"] = (
                    f"sessionid={self.cookie_sesion}; Path=/")
            self._escribir(manejador, 200, "text/html; charset=utf-8",
                           self._pagina().encode("utf-8"), cabeceras)
            return
        if ruta == "/webcast/feed/":
            self._escribir(manejador, 200, "application/json",
                           b"{}")
            return
        claves = {
            "/api-live/user/room/": ("sala",),
            "/webcast/room/enter/": ("entrar",),
            "/webcast/room/chat/": ("mensaje",),
        }
        if ruta not in claves:
            self._escribir(manejador, 404, "text/plain", b"no existe")
            return
        clave = claves[ruta][0]
        with self._lock:
            estado = getattr(self, f"_estado_{clave}")
            cuerpo = getattr(self, f"_cuerpo_{clave}")
        if isinstance(cuerpo, (dict, list)):
            datos = json.dumps(cuerpo).encode("utf-8")
            tipo = "application/json; charset=utf-8"
        elif isinstance(cuerpo, bytes):
            datos, tipo = cuerpo, "text/plain; charset=utf-8"
        else:
            datos = str(cuerpo).encode("utf-8")
            tipo = "text/plain; charset=utf-8"
        self._escribir(manejador, estado, tipo, datos)

    def _escribir(self, manejador, estado, tipo, datos, cabeceras=None):
        manejador.send_response(estado)
        manejador.send_header("Content-Type", tipo)
        manejador.send_header("Content-Length", str(len(datos)))
        manejador.send_header("Connection", "close")
        for nombre, valor in (cabeceras or {}).items():
            manejador.send_header(nombre, valor)
        manejador.end_headers()
        manejador.wfile.write(datos)
        manejador.close_connection = True
