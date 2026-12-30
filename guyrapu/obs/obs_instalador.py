# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Instala OBS Studio en silencio desde su release oficial de una versión fija.

Baja el instalador a una subcarpeta de los datos de Guyrapu, comprueba
tamaño y suma con el archivo retenido en solo lectura, lo ejecuta con
permisos de administrador y prepara la configuración de OBS. El archivo
bajado se borra siempre al terminar. La vuelta atrás la da Windows en
Aplicaciones instaladas: Guyrapu no desinstala OBS.
"""

from __future__ import annotations

import hashlib
import logging
import os
import shutil
from pathlib import Path
from typing import NamedTuple

from guyrapu.core import ejecutar_elevado
from guyrapu.core import red
from guyrapu.core import rutas_complementos
from guyrapu.core.idioma import _
from guyrapu.obs import obs_activacion
from guyrapu.obs import obs_lanzador
from guyrapu.obs import obs_primera_configuracion

logger = logging.getLogger(f"guyrapu.{__name__}")

_ESPACIO_MINIMO = 1024 ** 3
_ESPERA = 15 * 60

INSTALADO = "instalado"
YA_ESTABA = "ya_estaba"
CANCELADO = "cancelado"
SIN_CONEXION = "sin_conexion"
SIN_ESPACIO = "sin_espacio"
NO_COINCIDE = "no_coincide"
SIN_PERMISO = "sin_permiso"
FALLO = "fallo"


class Version(NamedTuple):
    etiqueta: str
    url: str
    bytes: int
    sha256: str


# Cambiar de versión es cambiar esta entrada: la URL, el tamaño y la suma
# salen del release oficial y se miden antes de fijarlos.
VERSION = Version(
    "33.0.3",
    "https://github.com/obsproject/obs-studio/releases/download/"
    "33.0.3/OBS-Studio-33.0.3-Windows-x64-Installer.exe",
    193809816,
    "700be33c01468c2a1e43820bbcc49ba914f570f0f82250022bb680fba43b2a67",
)


class Resultado(NamedTuple):
    correcta: bool
    frase: str
    motivo: str


def _borrar_si_existe(ruta: Path) -> None:
    try:
        ruta.unlink()
    except FileNotFoundError:
        pass
    except OSError as error:
        logger.debug("no se pudo borrar %s: %s", ruta, error)


def _sha256(archivo) -> str:
    archivo.seek(0)
    resumen = hashlib.sha256()
    for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
        resumen.update(bloque)
    return resumen.hexdigest().lower()


def _comprobar(archivo, version: Version) -> str | None:
    if os.fstat(archivo.fileno()).st_size != version.bytes:
        return _("El tamaño del instalador de OBS no coincide. "
                 "Vuelve a intentarlo.")
    if _sha256(archivo) != version.sha256.lower():
        return _("La suma del instalador de OBS no coincide. "
                 "Vuelve a intentarlo.")
    return None


def _unidad(ruta) -> str:
    return str(Path(ruta).anchor or ruta)


def _carpeta_programas() -> str:
    programas = os.environ.get("ProgramFiles")
    if programas:
        return programas
    return f"{os.environ.get('SystemDrive', 'C:')}\\"


def _hay_espacio(carpeta: Path) -> bool:
    for ruta in (carpeta, _carpeta_programas()):
        if shutil.disk_usage(_unidad(ruta)).free < _ESPACIO_MINIMO:
            return False
    return True


def _descargar(version: Version, destino: Path, aviso, cancelar):
    try:
        red.descargar_archivo(
            version.url, destino, aviso=aviso, cancelar=cancelar)
    except red.DescargaCancelada:
        return Resultado(False, _("Instalación cancelada."), CANCELADO)
    except OSError:
        return Resultado(
            False, _("Sin conexión. Comprueba la conexión y vuelve a "
                     "intentarlo."), SIN_CONEXION)
    return None


def _instalar_archivo(ruta: Path, version: Version, al_pedir_permiso):
    """Comprueba el archivo retenido y ejecuta el instalador.

    Devuelve un Resultado de fallo, o None si el instalador terminó.
    """
    try:
        with ejecutar_elevado.retenido(ruta) as archivo:
            fallo = _comprobar(archivo, version)
            if fallo is not None:
                return Resultado(False, fallo, NO_COINCIDE)
            if al_pedir_permiso is not None:
                al_pedir_permiso()
            try:
                codigo = ejecutar_elevado.ejecutar(ruta, "/S", _ESPERA)
            except ejecutar_elevado.PermisoRechazado:
                return Resultado(
                    False,
                    _("OBS no se instaló porque no se concedieron permisos de "
                      "administrador. Vuelve a intentarlo y acepta el aviso "
                      "de permisos."),
                    SIN_PERMISO)
            except ejecutar_elevado.TiempoAgotado:
                return Resultado(
                    False,
                    _("La instalación de OBS tardó demasiado. Comprueba si "
                      "terminó y vuelve a intentarlo."),
                    FALLO)
            except OSError:
                return Resultado(
                    False, _("No se pudo iniciar el instalador de OBS. "
                             "Vuelve a intentarlo."), FALLO)
    except OSError:
        return Resultado(
            False, _("No se pudo leer el instalador de OBS. "
                     "Vuelve a intentarlo."), FALLO)
    logger.info("el instalador de OBS terminó con código %s", codigo)
    return None


def _preparar_configuracion() -> Resultado:
    if obs_activacion.obs_esta_en_ejecucion():
        return Resultado(
            True,
            _("OBS se instaló, pero está abierto y no se cambió su "
              "configuración. Ciérralo y vuelve a intentarlo."),
            INSTALADO)
    resultado = obs_primera_configuracion.preparar()
    if not resultado.correcta:
        detalle = resultado.frase.rstrip(".")
        frase = _("OBS se instaló, pero no se pudo preparar su "
                  "configuración. {detalle}.").format(detalle=detalle)
        return Resultado(True, frase, INSTALADO)
    return Resultado(
        True, _("OBS se instaló y su configuración quedó lista."), INSTALADO)


def _preparar_ya_instalado() -> Resultado:
    if obs_activacion.obs_esta_en_ejecucion():
        return Resultado(
            True,
            _("OBS ya está instalado. Está abierto, así que no se cambió su "
              "configuración. Ciérralo y vuelve a intentarlo."),
            YA_ESTABA)
    resultado = obs_primera_configuracion.preparar()
    if not resultado.correcta:
        detalle = resultado.frase.rstrip(".")
        frase = _("OBS ya estaba instalado, pero no se pudo preparar su "
                  "configuración. {detalle}.").format(detalle=detalle)
        return Resultado(True, frase, YA_ESTABA)
    return Resultado(
        True, _("OBS ya estaba instalado y su configuración quedó lista."),
        YA_ESTABA)


def instalar(aviso=None, cancelar=None, al_pedir_permiso=None) -> Resultado:
    """Baja, comprueba e instala OBS; deja su configuración lista."""
    version = VERSION
    if obs_lanzador.ruta_obs():
        return _preparar_ya_instalado()
    carpeta = rutas_complementos.carpeta_instalador_obs()
    if not _hay_espacio(carpeta):
        return Resultado(
            False,
            _("No hay suficiente espacio libre para instalar OBS. Libera "
              "espacio en el disco y vuelve a intentarlo."),
            SIN_ESPACIO)
    destino = (carpeta
               / f"OBS-Studio-{version.etiqueta}-Windows-x64-Installer.exe")
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
    except OSError:
        return Resultado(
            False, _("No se pudo preparar la carpeta de descarga de OBS. "
                     "Vuelve a intentarlo."), FALLO)
    try:
        fallo = _descargar(version, destino, aviso, cancelar)
        if fallo is not None:
            return fallo
        fallo = _instalar_archivo(destino, version, al_pedir_permiso)
        if fallo is not None:
            return fallo
    finally:
        _borrar_si_existe(destino)
    if not obs_lanzador.ruta_obs():
        return Resultado(
            False,
            _("El instalador de OBS terminó, pero OBS no se encuentra en el "
              "equipo. Vuelve a intentarlo."),
            FALLO)
    return _preparar_configuracion()
