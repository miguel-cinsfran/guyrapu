# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El complemento obs-backgroundremoval de OBS: reconocerlo, instalarlo y
eliminarlo.

Guyrapu no lo trae: lo baja de su release oficial con la versión, el tamaño
y la suma fijos acá, y lo deja en la carpeta de complementos de terceros de
OBS. Deja al lado una ficha propia para reconocer su instalación; una
carpeta sin ficha es de otro camino y no se toca. Nada de esto reinicia OBS.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import zipfile
from pathlib import Path
from typing import NamedTuple

from guyrapu.core import red
from guyrapu.core import rutas_complementos
from guyrapu.core.idioma import _

logger = logging.getLogger(f"guyrapu.{__name__}")

_NOMBRE = "obs-backgroundremoval"
_PREFIJO = "obs-studio/plugins/obs-backgroundremoval/"
_FICHA = "guyrapu-complemento.json"

# Situaciones que devuelve `estado`.
NINGUNO = "ninguno"
PROPIO = "propio"
AJENO = "ajeno"


class Version(NamedTuple):
    etiqueta: str
    url: str
    bytes: int
    sha256: str


# Cambiar de versión es cambiar esta entrada: la URL, el tamaño y la suma
# salen del release oficial y se miden antes de fijarlos.
VERSION = Version(
    "2.0.0-beta.0",
    "https://github.com/royshil/obs-backgroundremoval/releases/download/"
    "2.0.0-beta.0/obs-backgroundremoval-2.0.0-beta.0-windows-x64.zip",
    569377,
    "6581755deefc31f4f3dc2bed81f7f57da9793bd8efbe5e38d5a7d27b57a88e87",
)


class Estado(NamedTuple):
    situacion: str
    version: str | None
    frase: str

    @property
    def instalado(self) -> bool:
        return self.situacion != NINGUNO


class Resultado(NamedTuple):
    correcta: bool
    frase: str
    cancelada: bool = False


def _base(base) -> Path:
    return Path(base) if base is not None else rutas_complementos.carpeta_complementos()


def _base_vieja(base_vieja) -> Path:
    if base_vieja is not None:
        return Path(base_vieja)
    return rutas_complementos.carpeta_complementos_vieja()


def _destino(base) -> Path:
    return _base(base) / _NOMBRE


def _leer_ficha(carpeta: Path) -> dict | None:
    try:
        ficha = json.loads((carpeta / _FICHA).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return ficha if isinstance(ficha, dict) and ficha.get("version") else None


def _frase_ajeno() -> str:
    return _("Instalado por otro camino. Dos copias del mismo filtro chocan.")


def estado(base=None, base_vieja=None) -> Estado:
    """Dice si está instalado por Guyrapu, por otro camino o no está."""
    destino = _destino(base)
    if destino.is_dir():
        ficha = _leer_ficha(destino)
        if ficha is not None:
            return Estado(
                PROPIO, ficha["version"],
                _("Instalado por Guyrapu, versión {version}.").format(
                    version=ficha["version"]))
        return Estado(AJENO, None, _frase_ajeno())
    if (_base_vieja(base_vieja) / f"{_NOMBRE}.dll").is_file():
        return Estado(AJENO, None, _frase_ajeno())
    return Estado(
        NINGUNO, None,
        _("El complemento para eliminar el fondo de la cámara no está instalado."))


def _borrar_arbol(carpeta: Path) -> None:
    if carpeta.is_dir() and not carpeta.is_symlink():
        shutil.rmtree(carpeta)
    elif carpeta.exists() or carpeta.is_symlink():
        carpeta.unlink()


def _borrar_si_existe(carpeta: Path) -> None:
    try:
        _borrar_arbol(carpeta)
    except OSError as error:
        logger.debug("no se pudo borrar %s: %s", carpeta, error)


def _sha256(ruta: Path) -> str:
    resumen = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            resumen.update(bloque)
    return resumen.hexdigest().lower()


def _extraer(zip: Path, destino: Path) -> None:
    """Extrae solo lo que va bajo el prefijo del complemento.

    Una entrada que apuntaría fuera de `destino` se rechaza antes de escribir.
    """
    base = destino.resolve()
    with zipfile.ZipFile(zip) as archivo:
        for entrada in archivo.infolist():
            if entrada.is_dir() or not entrada.filename.startswith(_PREFIJO):
                continue
            relativa = entrada.filename[len(_PREFIJO):]
            ruta = (destino / relativa).resolve()
            if ruta != base and base not in ruta.parents:
                raise ValueError(
                    _("El complemento trae una ruta fuera de lugar: {entrada}.")
                    .format(entrada=entrada.filename))
            ruta.parent.mkdir(parents=True, exist_ok=True)
            with archivo.open(entrada) as origen, ruta.open("wb") as salida:
                shutil.copyfileobj(origen, salida)


def _reemplazar(destino: Path, nuevo: Path) -> None:
    vieja = destino.parent / f".{_NOMBRE}.vieja"
    _borrar_si_existe(vieja)
    if destino.exists():
        os.replace(destino, vieja)
    try:
        os.replace(nuevo, destino)
    except OSError:
        if vieja.exists():
            os.replace(vieja, destino)
        raise
    _borrar_si_existe(vieja)


def _comprobar(zip: Path, version: Version) -> str | None:
    """Devuelve la frase del fallo, o None si el zip es el esperado."""
    if zip.stat().st_size != version.bytes:
        return _("El tamaño del complemento no coincide.")
    if _sha256(zip) != version.sha256.lower():
        return _("La suma del complemento no coincide.")
    return None


def _instalar_zip(base: Path, zip: Path, extraida: Path,
                  version: Version) -> Resultado:
    _borrar_si_existe(extraida)
    extraida.mkdir(parents=True)
    _extraer(zip, extraida)
    (extraida / _FICHA).write_text(
        json.dumps({"version": version.etiqueta, "sha256": version.sha256},
                   ensure_ascii=False, indent=2),
        encoding="utf-8")
    _reemplazar(_destino(base), extraida)
    return Resultado(
        True, _("Complemento instalado. Hay que cerrar y volver a abrir OBS "
                "para que lo cargue."))


def instalar(aviso=None, cancelar=None, base=None, base_vieja=None,
             version=None) -> Resultado:
    """Baja, verifica e instala el complemento; deja todo o nada."""
    version = version or VERSION
    actual = estado(base=base, base_vieja=base_vieja)
    if actual.situacion == AJENO:
        return Resultado(False, actual.frase)
    if actual.situacion == PROPIO and actual.version == version.etiqueta:
        return Resultado(True, _("El complemento ya estaba instalado."))
    carpeta = _base(base)
    carpeta.mkdir(parents=True, exist_ok=True)
    zip = carpeta / f".{_NOMBRE}.descarga.zip"
    extraida = carpeta / f".{_NOMBRE}.nueva"
    try:
        red.descargar_archivo(version.url, zip, aviso=aviso, cancelar=cancelar)
    except red.DescargaCancelada:
        _borrar_si_existe(zip)
        return Resultado(False, _("Instalación cancelada."), True)
    except OSError:
        _borrar_si_existe(zip)
        return Resultado(
            False, _("Sin conexión. Comprueba la conexión y vuelve a intentarlo."))
    try:
        fallo = _comprobar(zip, version)
        if fallo is not None:
            return Resultado(False, fallo)
        return _instalar_zip(carpeta, zip, extraida, version)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        logger.warning("no se pudo instalar el complemento del fondo: %s", error)
        return Resultado(False, _("No se pudo instalar el complemento."))
    finally:
        _borrar_si_existe(zip)
        _borrar_si_existe(extraida)


def desinstalar(base=None, base_vieja=None) -> Resultado:
    """Elimina solo una instalación hecha por Guyrapu."""
    actual = estado(base=base, base_vieja=base_vieja)
    if actual.situacion == NINGUNO:
        return Resultado(True, _("El complemento no está instalado."))
    if actual.situacion == AJENO:
        return Resultado(
            False, _("Instalado por otro camino. No se elimina desde Guyrapu."))
    try:
        _borrar_arbol(_destino(base))
    except OSError as error:
        logger.warning("no se pudo eliminar el complemento del fondo: %s", error)
        return Resultado(False, _("No se pudo eliminar el complemento."))
    return Resultado(True, _("Complemento eliminado."))
