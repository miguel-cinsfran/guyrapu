# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Escucha los pedidos de la IA por TCP local y responde.

Una sola razón para cambiar: el protocolo de una línea JSON por pedido y
sus topes. No importa wx: recibe de afuera la función que ejecuta el pedido
en la aplicación.
"""

from __future__ import annotations

import hmac
import json
import socket
import threading
import time

from guyrapu.core.idioma import N_

HOST = "127.0.0.1"
MAX_CONEXIONES = 8
MAX_BYTES = 4 * 1024 * 1024
TIMEOUT_PEDIDO = 10.0
TIMEOUT_RESPUESTA = 60.0

_VENCIDO = object()
_GRANDE = object()
_NO_ENTENDIDO = object()


def _primera_linea(error):
    lineas = str(error).splitlines()
    return lineas[0] if lineas else repr(error)


class Canal:
    """Un servidor TCP local con la clave y los topes del diseño."""

    def __init__(self, despachar, clave, *, max_conexiones=MAX_CONEXIONES,
                 max_bytes=MAX_BYTES, timeout_pedido=TIMEOUT_PEDIDO,
                 timeout_respuesta=TIMEOUT_RESPUESTA):
        self._despachar = despachar
        self._clave = clave
        self._max_conexiones = max_conexiones
        self._max_bytes = max_bytes
        self._timeout_pedido = timeout_pedido
        self._timeout_respuesta = timeout_respuesta
        self._servidor = None
        self._hilo = None
        self._cerrado = threading.Event()
        self._candado = threading.Lock()
        self._activas = 0

    def iniciar(self):
        """Abre el puerto que elige el sistema y devuelve su número."""
        servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        servidor.bind((HOST, 0))
        servidor.listen(16)
        servidor.settimeout(0.2)
        self._servidor = servidor
        self._hilo = threading.Thread(
            target=self._aceptar, name="MCPCanal", daemon=True)
        self._hilo.start()
        return servidor.getsockname()[1]

    def detener(self):
        """Deja de escuchar. Las conexiones en curso terminan solas."""
        self._cerrado.set()
        servidor, self._servidor = self._servidor, None
        if servidor is not None:
            try:
                servidor.close()
            except OSError:
                pass
        if self._hilo is not None:
            self._hilo.join(timeout=2.0)
            self._hilo = None

    def _aceptar(self):
        while not self._cerrado.is_set():
            servidor = self._servidor
            if servidor is None:
                return
            try:
                conexion, _direccion = servidor.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            with self._candado:
                hay_lugar = self._activas < self._max_conexiones
                if hay_lugar:
                    self._activas += 1
            if not hay_lugar:
                try:
                    conexion.close()
                except OSError:
                    pass
                continue
            threading.Thread(
                target=self._atender, args=(conexion,),
                name="MCPConexion", daemon=True).start()

    def _atender(self, conexion):
        try:
            linea = self._leer(conexion)
            if linea is _VENCIDO:
                self._rechazo(
                    conexion,
                    N_("Guyrapu did not receive the request in time; "
                       "nothing was done."))
                return
            if linea is _GRANDE:
                self._rechazo(
                    conexion, N_("The request is too large; nothing was done."))
                return
            if linea is _NO_ENTENDIDO:
                self._rechazo(conexion, N_("The request was not understood."))
                return
            if linea is None:
                return
            respuesta = self._decidir(linea)
            if respuesta is None:
                self._rechazo(
                    conexion,
                    N_("Guyrapu did not answer in time; nothing was done. "
                       "You can try again."))
            else:
                self._responder(conexion, respuesta)
        except Exception as error:
            self._rechazo(conexion, _primera_linea(error))
        finally:
            try:
                conexion.close()
            except OSError:
                pass
            with self._candado:
                self._activas -= 1

    def _leer(self, conexion):
        inicio = time.monotonic()
        datos = b""
        while True:
            restante = self._timeout_pedido - (time.monotonic() - inicio)
            if restante <= 0:
                return _VENCIDO
            conexion.settimeout(restante)
            try:
                trozo = conexion.recv(65536)
            except socket.timeout:
                return _VENCIDO
            except OSError:
                return None
            if not trozo:
                return None
            datos += trozo
            if len(datos) > self._max_bytes:
                return _GRANDE
            if b"\n" in datos:
                linea, _resto = datos.split(b"\n", 1)
                if len(linea) > self._max_bytes:
                    return _GRANDE
                try:
                    return linea.decode("utf-8")
                except UnicodeDecodeError:
                    return _NO_ENTENDIDO

    def _decidir(self, linea):
        try:
            pedido = json.loads(linea)
        except ValueError:
            return {"ok": False, "parts": [{"text": "The request was not understood."}]}
        if not isinstance(pedido, dict):
            return {"ok": False, "parts": [{"text": "The request was not understood."}]}
        clave = pedido.get("key")
        if not isinstance(clave, str) or not hmac.compare_digest(
                clave.encode("utf-8"), self._clave.encode("utf-8")):
            return {"ok": False, "parts": [{"text": "Guyrapu did not accept the request key."}]}
        herramienta = pedido.get("tool")
        if not isinstance(herramienta, str):
            return {"ok": False, "parts": [{"text": "The request has no tool."}]}
        argumentos = pedido.get("arguments")
        if argumentos is None:
            argumentos = {}
        if not isinstance(argumentos, dict):
            return {"ok": False, "parts": [{"text": "The arguments must be an object."}]}
        plazo = time.monotonic() + self._timeout_respuesta
        despacho = {"tool": herramienta, "arguments": argumentos}
        cliente = pedido.get("client")
        if isinstance(cliente, str):
            despacho["client"] = cliente
        return self._despachar(despacho, plazo)

    def _rechazo(self, conexion, texto):
        self._responder(conexion, {"ok": False, "parts": [{"text": texto}]})

    def _responder(self, conexion, respuesta):
        datos = (json.dumps(respuesta, ensure_ascii=False) + "\n").encode("utf-8")
        try:
            conexion.sendall(datos)
        except OSError:
            pass
