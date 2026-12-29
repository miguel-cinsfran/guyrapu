# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Registro de Windows para la configuración y el registro del adaptador.

Solo cambia si cambia dónde guarda el adaptador su configuración o cómo se
registra su biblioteca.
"""

from __future__ import annotations

import os
import winreg
from pathlib import Path

from guyrapu.core import rutas_actualizacion

_CLAVE = r"Software\NaturalVoiceSAPIAdapter\Enumerator"
_VALOR_CARPETA = "NarratorVoicePath"
_VALOR_SIN_EDGE = "NoEdgeVoices"
_NOMBRE_DLL = "naturalvoicesapiadapter.dll"
_CLAVE_ENUMS = r"\Microsoft\Speech\Voices\TokenEnums"
_FUENTES_ENUMS = (
    (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE" + _CLAVE_ENUMS),
    (winreg.HKEY_CURRENT_USER, "Software" + _CLAVE_ENUMS),
)
_VISTAS = (
    (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_64KEY),
    (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_32KEY),
)
_CLASES = (
    (winreg.HKEY_CLASSES_ROOT, "CLSID"),
)


def leer():
    """Devuelve la carpeta de voces y NoEdgeVoices, o None en lo que falte."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CLAVE) as clave:
            try:
                carpeta, _tipo = winreg.QueryValueEx(clave, _VALOR_CARPETA)
            except OSError:
                carpeta = None
            try:
                sin_edge, _tipo = winreg.QueryValueEx(clave, _VALOR_SIN_EDGE)
            except OSError:
                sin_edge = None
    except OSError:
        return None, None
    return carpeta, sin_edge


def escribir(carpeta):
    """Deja la carpeta de voces y NoEdgeVoices en la clave del adaptador."""
    with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, _CLAVE, 0, winreg.KEY_WRITE) as clave:
        winreg.SetValueEx(
            clave, _VALOR_CARPETA, 0, winreg.REG_SZ, str(carpeta))
        winreg.SetValueEx(clave, _VALOR_SIN_EDGE, 0, winreg.REG_DWORD, 1)


def borrar():
    """Borra la configuración propia del adaptador, si existe."""
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, _CLAVE)
    except FileNotFoundError:
        pass


def _ruta_clsid(clsid, vista):
    for hive, subclave in _CLASES:
        ruta_clave = f"{subclave}\\{clsid}\\InprocServer32"
        try:
            with winreg.OpenKey(
                    hive, ruta_clave, 0,
                    winreg.KEY_READ | vista) as clave:
                ruta, _tipo = winreg.QueryValueEx(clave, "")
        except OSError:
            continue
        if isinstance(ruta, str):
            return ruta
    return None


def _revisar_enumerador(enumeradores, nombre, vista):
    try:
        with winreg.OpenKey(enumeradores, nombre) as enumerador:
            clsid, _tipo = winreg.QueryValueEx(enumerador, "CLSID")
    except OSError:
        return None
    if not isinstance(clsid, str):
        return None
    ruta = _ruta_clsid(clsid, vista)
    if not ruta:
        return None
    ruta = os.path.expandvars(ruta).strip('"')
    if Path(ruta).name.lower() != _NOMBRE_DLL:
        return None
    return Path(ruta)


def _buscar_en_fuente(hive, subclave, vista_enums, vista_clases):
    try:
        with winreg.OpenKey(
                hive, subclave, 0,
                winreg.KEY_READ | vista_enums) as enumeradores:
            i = 0
            while True:
                try:
                    nombre = winreg.EnumKey(enumeradores, i)
                except OSError:
                    break
                i += 1
                ruta = _revisar_enumerador(enumeradores, nombre, vista_clases)
                if ruta is not None:
                    return ruta
    except OSError:
        return None
    return None


def _es_nuestra(ruta: Path) -> bool:
    programa = os.path.normcase(os.path.abspath(
        str(rutas_actualizacion.carpeta_programa_voces_naturales())))
    ruta = os.path.normcase(os.path.abspath(str(ruta)))
    return ruta.startswith(programa + os.sep)


def adaptador_registrado():
    """La biblioteca del adaptador registrada, o None si no está.

    Recorre los enumeradores de SAPI en las vistas de 64 y de 32 bits. Si
    alguna vista apunta fuera de la carpeta de Guyrapu, esa ruta gana para
    que el adaptador cuente como ajeno.
    """
    rutas = []
    for vista_enums, vista_clases in _VISTAS:
        for hive, subclave in _FUENTES_ENUMS:
            ruta = _buscar_en_fuente(
                hive, subclave, vista_enums, vista_clases)
            if ruta is not None:
                rutas.append(ruta)
    if not rutas:
        return None
    for ruta in rutas:
        if not _es_nuestra(ruta):
            return ruta
    return rutas[0]
