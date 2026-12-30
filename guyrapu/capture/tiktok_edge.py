# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Abrir, manejar y cerrar el Edge invisible del perfil de TikTok.

Solo sabe del proceso de Edge y de su conexión de depuración. No conoce
mensajes ni salas: eso vive en `tiktok_escritura`.
"""

from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.core import diagnostico, subprocesos
from guyrapu.core.red_websocket import connect

logger = diagnostico.obtener_logger(__name__)

ORIGEN = "https://www.tiktok.com"
TOPE_PUERTO = 15.0
TOPE_PAGINA = 20.0
TOPE_EVALUAR = 20.0
TOPE_CIERRE = 5.0
INTERVALO = 0.05
_URLS_BLOQUEADAS = (
    "*.flv*", "*.m3u8*", "*.m4s*", "*.mp4*", "*pull-f*", "*pull-hls*",
    "*pull-flv*", "*/stage/stream-*", "*.css*", "*slardar*", "*.webp*",
    "*.png*", "*.jpg*", "*.jpeg*", "*.gif*", "*.avif*", "*.image*",
    "*.woff*", "*.svg*",
)


def ruta_edge():
    """Ruta de msedge.exe, o None si no está instalado en este equipo."""
    if os.name != "nt":
        return None
    import winreg
    clave = "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\msedge.exe"
    candidatos = []
    for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(raiz, clave) as subclave:
                valor, _tipo = winreg.QueryValueEx(subclave, "")
            if valor:
                candidatos.append(Path(str(valor).strip().strip('"')))
        except (OSError, ValueError):
            continue
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(variable)
        if base:
            candidatos.append(
                Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe")
    for ruta in candidatos:
        if ruta.is_file():
            return str(ruta)
    return None


def puerto_libre():
    """Un puerto de este equipo que nadie está usando.

    Con el puerto 0 la página ve un navegador automatizado y TikTok contesta
    vacío a la lista y 403 al resto. Medido el 28/12/2026.
    """
    with socket.socket() as sonda:
        sonda.bind(("127.0.0.1", 0))
        return sonda.getsockname()[1]


def perfil_en_uso(perfil):
    """Si algún Edge tiene tomado el perfil: su `lockfile` no se deja abrir."""
    archivo = Path(perfil) / "lockfile"
    try:
        with open(archivo, "rb"):
            return False
    except FileNotFoundError:
        return False
    except OSError:
        return True


class EdgeInvisible:
    """Edge sin ventana, manejado por la conexión de depuración de Chromium."""

    def __init__(self, perfil, origen=ORIGEN):
        self._perfil = Path(perfil)
        self._origen = str(origen).rstrip("/")
        self._proceso = None
        self._puerto = None
        self._ruta_navegador = None
        self._pid_navegador = None
        self._ws = None
        self._siguiente_id = 0

    def _argumentos(self, ruta):
        return [
            ruta,
            "--headless=new",
            "--mute-audio",
            f"--remote-debugging-port={self._puerto}",
            f"--user-data-dir={self._perfil}",
            "--no-first-run",
            "--disable-extensions",
            "--disable-gpu",
            "--disable-background-networking",
            "--disable-component-update",
            "--disable-sync",
            "about:blank",
        ]

    def abrir(self):
        """Abre Edge y deja lista la página del perfil, o no deja nada."""
        if self._ws is not None and perfil_en_uso(self._perfil):
            return
        if (self._ws is not None or self._proceso is not None
                or self._puerto is not None):
            self.cerrar()
        ruta = ruta_edge()
        if not ruta:
            raise ErrorEscritura(Motivo.SIN_EDGE)
        if perfil_en_uso(self._perfil):
            raise ErrorEscritura(Motivo.PERFIL_EN_USO)
        self._puerto = puerto_libre()
        try:
            self._proceso = subprocess.Popen(
                self._argumentos(ruta),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as error:
            raise ErrorEscritura(Motivo.SIN_EDGE) from error
        subprocesos.vincular_a_la_app(self._proceso)
        try:
            self._conectar_pagina()
        except Exception as error:
            self.cerrar()
            if isinstance(error, ErrorEscritura):
                raise
            raise ErrorEscritura(Motivo.PAGINA_NO_CARGO) from error

    def _pedir_json(self, ruta, tope):
        """Lo que contesta el puerto de depuración, o None si no contesta."""
        try:
            with closing(http.client.HTTPConnection(
                    "127.0.0.1", self._puerto, timeout=tope)) as conexion:
                conexion.request("GET", ruta)
                cuerpo = conexion.getresponse().read()
            return json.loads(cuerpo.decode("utf-8"))
        except (OSError, ValueError, http.client.HTTPException):
            return None

    def _esperar_navegador(self, limite):
        while time.monotonic() < limite:
            datos = self._pedir_json("/json/version", 1.0)
            direccion = (datos.get("webSocketDebuggerUrl")
                         if isinstance(datos, dict) else None)
            if direccion:
                return urlsplit(direccion).path
            time.sleep(INTERVALO)
        raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)

    def _conectar_pagina(self):
        self._ruta_navegador = self._esperar_navegador(
            time.monotonic() + TOPE_PUERTO)
        limite_pagina = time.monotonic() + TOPE_PAGINA
        self._pedir_pid_navegador(limite_pagina)
        direccion = self._direccion_pagina(limite_pagina)
        restante = max(0.1, limite_pagina - time.monotonic())
        self._ws = connect(direccion, max_size=None, proxy=None,
                           open_timeout=min(restante, 10.0), legacy=True)
        self._configurar_pagina(limite_pagina)
        resultado = self._mandar(
            self._ws, "Page.navigate",
            {"url": f"{self._origen}/live/explore/Popular"},
            self._tope(limite_pagina))
        if resultado.get("errorText"):
            raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
        self._esperar_feed(limite_pagina)

    def _pedir_pid_navegador(self, limite):
        if not self._ruta_navegador:
            return
        direccion = f"ws://127.0.0.1:{self._puerto}{self._ruta_navegador}"
        restante = max(0.1, limite - time.monotonic())
        try:
            with connect(direccion, max_size=None, proxy=None,
                         open_timeout=min(restante, 5.0)) as navegador:
                resultado = self._mandar(
                    navegador, "SystemInfo.getProcessInfo", {},
                    min(restante, 5.0))
        except Exception:
            return
        navegador = next((
            proceso for proceso in resultado.get("processInfo", [])
            if (isinstance(proceso, dict)
                and proceso.get("type") == "browser"
                and isinstance(proceso.get("id"), int))), None)
        if navegador is not None:
            self._pid_navegador = navegador["id"]

    def _direccion_pagina(self, limite):
        while True:
            restante = limite - time.monotonic()
            if restante <= 0:
                raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
            destinos = self._pedir_json("/json", min(restante, 5.0))
            if isinstance(destinos, list):
                for destino in destinos:
                    if (isinstance(destino, dict)
                            and destino.get("type") == "page"
                            and destino.get("webSocketDebuggerUrl")):
                        return destino["webSocketDebuggerUrl"]
            time.sleep(min(INTERVALO, max(0.0, limite - time.monotonic())))

    def _tope(self, limite):
        return max(0.1, min(TOPE_EVALUAR, limite - time.monotonic()))

    def _mandar(self, conexion, metodo, parametros=None, tope=TOPE_EVALUAR):
        self._siguiente_id += 1
        ident = self._siguiente_id
        mensaje = {"id": ident, "method": metodo, "params": parametros or {}}
        try:
            conexion.send(json.dumps(mensaje))
        except Exception as error:
            raise ErrorEscritura(Motivo.PAGINA_NO_CARGO) from error
        limite = time.monotonic() + tope
        while True:
            restante = limite - time.monotonic()
            if restante <= 0:
                raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
            try:
                texto = conexion.recv(timeout=restante)
            except Exception as error:
                raise ErrorEscritura(Motivo.PAGINA_NO_CARGO) from error
            try:
                respuesta = json.loads(texto)
            except (TypeError, ValueError):
                continue
            if not isinstance(respuesta, dict):
                continue
            if respuesta.get("id") != ident:
                continue
            if "error" in respuesta:
                raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
            resultado = respuesta.get("result")
            return resultado if isinstance(resultado, dict) else {}

    def _configurar_pagina(self, limite):
        for metodo in ("Page.enable", "Network.enable", "Runtime.enable"):
            self._mandar(self._ws, metodo, {}, self._tope(limite))
        resultado = self._mandar(self._ws, "Runtime.evaluate", {
            "expression": "navigator.userAgent",
            "returnByValue": True,
        }, self._tope(limite))
        valor = resultado.get("result") or {}
        agente = str(valor.get("value") or "") if isinstance(valor, dict) else ""
        agente = agente.replace("HeadlessChrome", "Chrome").replace(
            "HeadlessEdg", "Edg")
        self._mandar(self._ws, "Network.setUserAgentOverride", {
            "userAgent": agente, "acceptLanguage": "es",
        }, self._tope(limite))
        self._mandar(self._ws, "Network.setBypassServiceWorker",
                     {"bypass": True}, self._tope(limite))
        self._mandar(self._ws, "Network.setBlockedURLs",
                     {"urls": list(_URLS_BLOQUEADAS)}, self._tope(limite))
        self._mandar(self._ws, "Page.addScriptToEvaluateOnNewDocument",
                     {"source": (
                         "HTMLMediaElement.prototype.play=function()"
                         "{this.muted=true;return Promise.reject(new "
                         "DOMException('x','NotAllowedError'))};"
                         "performance.setResourceTimingBufferSize(5000)"
                     )}, self._tope(limite))

    def _esperar_feed(self, limite):
        expresion = (
            "performance.getEntriesByType('resource')"
            ".some(e => e.name.includes('/webcast/feed/'))")
        while True:
            restante = limite - time.monotonic()
            if restante <= 0:
                raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
            try:
                resultado = self._mandar(self._ws, "Runtime.evaluate", {
                    "expression": expresion,
                    "returnByValue": True,
                }, min(restante, 2.0))
            except ErrorEscritura:
                resultado = {}
            if (resultado.get("result") or {}).get("value") is True:
                return
            time.sleep(min(INTERVALO, max(0.0, limite - time.monotonic())))

    def evaluar(self, funcion, *datos):
        """Evalúa una función de la página con los datos como argumentos JSON."""
        argumentos = ", ".join(json.dumps(dato, ensure_ascii=True) for dato in datos)
        expresion = f"({funcion})({argumentos})"
        resultado = self._mandar(self._ws, "Runtime.evaluate", {
            "expression": expresion,
            "returnByValue": True,
            "awaitPromise": True,
        }, TOPE_EVALUAR)
        if "exceptionDetails" in resultado:
            raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
        valor = resultado.get("result")
        return valor.get("value") if isinstance(valor, dict) else None

    def tiene_sesion(self):
        """Dice si hay cookie `sessionid` con valor, sin devolver el valor."""
        resultado = self._mandar(
            self._ws, "Network.getCookies", {}, TOPE_EVALUAR)
        for cookie in resultado.get("cookies", []):
            if (isinstance(cookie, dict)
                    and cookie.get("name") == "sessionid"
                    and cookie.get("value")):
                return True
        return False

    def usuario(self):
        """Devuelve el usuario de la cuenta iniciada, o «» si falta."""
        from guyrapu.capture import tiktok_sesion
        return tiktok_sesion.cuenta_de_pagina(self, "usuario")

    def identificador(self):
        """Devuelve el uid de la cuenta iniciada, o «» si falta."""
        from guyrapu.capture import tiktok_sesion
        return tiktok_sesion.cuenta_de_pagina(self, "identificador")

    def _pedir_cierre(self):
        if self._ws is not None:
            try:
                self._mandar(self._ws, "Browser.close", {}, 3.0)
                return
            except Exception:
                logger.debug("Edge no respondió al cierre por la página")
        if not self._puerto or not self._ruta_navegador:
            return
        direccion = (
            f"ws://127.0.0.1:{self._puerto}{self._ruta_navegador}")
        try:
            with connect(direccion, max_size=None, proxy=None,
                         open_timeout=2.0) as navegador:
                self._mandar(navegador, "Browser.close", {}, 3.0)
        except Exception:
            logger.debug("Edge no respondió al cierre por el navegador")

    def _esperar_sin_perfil(self, tope=TOPE_CIERRE):
        limite = time.monotonic() + tope
        while time.monotonic() < limite:
            if not perfil_en_uso(self._perfil):
                return True
            time.sleep(INTERVALO)
        return not perfil_en_uso(self._perfil)

    def cerrar(self):
        """Pide cerrar Edge y, si su perfil sigue tomado, mata su árbol."""
        if (self._ws is None and self._proceso is None
                and self._puerto is None and self._pid_navegador is None):
            return
        self._pedir_cierre()
        if self._ws is not None:
            try:
                self._ws.close()
            except Exception:
                logger.debug("no se pudo cerrar la conexión con Edge")
        self._ws = None
        self._esperar_sin_perfil()
        if perfil_en_uso(self._perfil):
            pid = self._pid_navegador
            if pid is None and self._proceso is not None:
                pid = getattr(self._proceso, "pid", None)
            if pid and os.name == "nt":
                try:
                    subprocess.run(
                        ["taskkill", "/PID", str(pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        check=False, timeout=10,
                        creationflags=getattr(
                            subprocess, "CREATE_NO_WINDOW", 0))
                except (OSError, subprocess.SubprocessError):
                    logger.debug("no se pudo terminar el árbol de Edge")
            self._esperar_sin_perfil()
        if self._proceso is not None:
            try:
                self._proceso.wait(timeout=1.0)
            except Exception:
                logger.debug("el lanzador de Edge no terminó a tiempo")
        self._puerto = None
        self._ruta_navegador = None
        self._pid_navegador = None
        self._proceso = None
