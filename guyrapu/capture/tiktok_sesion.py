# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo empieza y termina la sesión de TikTok del perfil propio de Edge."""

from __future__ import annotations

import json
import shutil
import subprocess
import time

from guyrapu.capture.tiktok_edge import (
    ORIGEN, EdgeInvisible, perfil_en_uso, ruta_edge)
from guyrapu.capture.tiktok_escritura import (
    ErrorEscritura, Motivo, cerrar_compartido)
from guyrapu.core import diagnostico, rutas_tiktok

logger = diagnostico.obtener_logger(__name__)

NOMBRE_MARCA = "sesion.ok"
INTERVALO_ESPERA = 0.5
TOPE_APERTURA = 30.0
TOPE_BORRADO = 3.0
INTERVALO_BORRADO = 0.1
_JS_CUENTA = (
    "() => {"
    "const nodo=document.getElementById('__UNIVERSAL_DATA_FOR_REHYDRATION__');"
    "if(!nodo)return {};"
    "try{const datos=JSON.parse(nodo.textContent||'{}');"
    "const alcance=datos['__DEFAULT_SCOPE__'];"
    "const contexto=alcance&&alcance['webapp.app-context'];"
    "const user=contexto&&contexto.user;"
    "if(!user)return {};"
    "return {usuario:user.uniqueId?String(user.uniqueId):'',"
    "identificador:user.uid?String(user.uid):''};"
    "}catch(e){return {};}"
    "}"
)


def cuenta_de_pagina(edge, campo):
    """Lee un campo de la cuenta de la página ya abierta por Edge."""
    resultado = edge.evaluar(_JS_CUENTA)
    if not isinstance(resultado, dict):
        return ""
    return str(resultado.get(campo) or "")


def _marca():
    return rutas_tiktok.perfil() / NOMBRE_MARCA


def marcar_sesion(usuario="", identificador=""):
    """Deja constancia de la sesión, su usuario y su identificador."""
    marca = _marca()
    marca.parent.mkdir(parents=True, exist_ok=True)
    datos = {
        "usuario": str(usuario or ""),
        "identificador": str(identificador or ""),
    }
    marca.write_text(json.dumps(datos), encoding="utf-8")


def olvidar_sesion():
    """Borra la marca cuando un envío descubre que ya no hay sesión."""
    try:
        _marca().unlink()
    except FileNotFoundError:
        return
    except OSError as error:
        logger.debug("no se pudo borrar la marca de sesión de TikTok: %s",
                     error)


def hay_sesion():
    """Dice si hay sesión sin abrir Edge: mira el archivo marca del perfil."""
    return _marca().is_file()


def _leer_marca():
    if not hay_sesion():
        return {}
    try:
        texto = _marca().read_text(encoding="utf-8").strip()
    except OSError:
        return {}
    if not texto:
        return {}
    try:
        datos = json.loads(texto)
    except ValueError:
        return {"usuario": texto}
    return datos if isinstance(datos, dict) else {}


def usuario():
    """Devuelve el usuario de la marca sin abrir Edge, o «» si no hay sesión."""
    return str(_leer_marca().get("usuario") or "")


def identificador():
    """Devuelve el identificador de la cuenta, o «» si no hay sesión."""
    return str(_leer_marca().get("identificador") or "")


def _lanzar_ventana():
    ruta = ruta_edge()
    if not ruta:
        raise ErrorEscritura(Motivo.SIN_EDGE)
    perfil = rutas_tiktok.perfil()
    if perfil_en_uso(perfil):
        raise ErrorEscritura(Motivo.PERFIL_EN_USO)
    argumentos = [
        ruta,
        f"--user-data-dir={perfil}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-sync",
        "--disable-features=msImplicitSignin",
        "--new-window",
        f"{ORIGEN}/login",
    ]
    try:
        subprocess.Popen(argumentos)
    except OSError as error:
        raise ErrorEscritura(Motivo.SIN_EDGE) from error


def _esperar_perfil(parada, en_uso, tope=None):
    limite = None if tope is None else time.monotonic() + tope
    while True:
        if parada is not None and parada.is_set():
            return False
        if perfil_en_uso(rutas_tiktok.perfil()) == en_uso:
            return True
        if limite is not None and time.monotonic() >= limite:
            raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
        espera = INTERVALO_ESPERA
        if limite is not None:
            espera = min(espera, max(0.0, limite - time.monotonic()))
        if parada is not None:
            if parada.wait(espera):
                return False
        else:
            time.sleep(espera)


def _comprobar_sesion():
    edge = EdgeInvisible(rutas_tiktok.perfil(), ORIGEN)
    try:
        edge.abrir()
        con_sesion = edge.tiene_sesion()
        cuenta = edge.usuario() if con_sesion else ""
        identificador_cuenta = edge.identificador() if con_sesion else ""
    finally:
        edge.cerrar()
    if con_sesion:
        marcar_sesion(cuenta, identificador_cuenta)
    else:
        olvidar_sesion()
    return con_sesion


def iniciar(parada):
    """Abre la ventana de acceso, espera a cerrarla y dice si hay sesión."""
    cerrar_compartido()
    if parada is not None and parada.is_set():
        return False
    _lanzar_ventana()
    if not _esperar_perfil(parada, True, TOPE_APERTURA):
        return False
    if not _esperar_perfil(parada, False):
        return False
    return _comprobar_sesion()


def _borrar_perfil(perfil):
    limite = time.monotonic() + TOPE_BORRADO
    while True:
        try:
            shutil.rmtree(perfil)
            return
        except FileNotFoundError:
            return
        except OSError:
            if time.monotonic() >= limite:
                raise ErrorEscritura(Motivo.PERFIL_EN_USO)
            time.sleep(min(
                INTERVALO_BORRADO, max(0.0, limite - time.monotonic())))


def cerrar():
    """Borra el perfil entero, salvo que un Edge lo tenga tomado."""
    cerrar_compartido()
    perfil = rutas_tiktok.perfil()
    if not perfil.exists():
        return
    if perfil_en_uso(perfil):
        raise ErrorEscritura(Motivo.PERFIL_EN_USO)
    olvidar_sesion()
    _borrar_perfil(perfil)
