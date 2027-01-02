# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los argumentos de la galería y lo que el padre le encarga al proceso hijo."""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

_QA = Path(__file__).resolve().parent


def _argumentos(argv=None, descripcion=None):
    parser = argparse.ArgumentParser(
        description=descripcion if descripcion is not None else __doc__)
    parser.add_argument("--solo", action="append", default=[],
                        metavar="NOMBRE", help="arma solo esta muestra; se puede repetir")
    parser.add_argument("--numero", action="append", default=[],
                        metavar="NOMBRE=N", help="arma esta muestra y numera "
                        "sus capturas desde N; se puede repetir")
    parser.add_argument("--salida", metavar="CARPETA",
                        help="carpeta donde se guarda la galería")
    parser.add_argument("--oscura", action="store_true",
                        help="captura las muestras en modo oscuro")
    parser.add_argument("--_muestra", help=argparse.SUPPRESS)
    parser.add_argument("--_carpeta", help=argparse.SUPPRESS)
    parser.add_argument("--_numero", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--_oscura", action="store_true",
                        help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    args.numeros = {nombre: int(numero) for nombre, _, numero
                    in (pedido.partition("=") for pedido in args.numero)}
    args.solo += list(args.numeros)
    return args


def _carpeta_de(args):
    if args.salida:
        return Path(args.salida)
    fecha = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
    return _QA / "salida" / "galeria" / fecha


def orden_del_hijo(galeria, numero, nombre, carpeta, oscura=False):
    """El orden con el que el padre pide una muestra al proceso hijo."""
    orden = [sys.executable, str(galeria), "--_muestra", nombre,
             "--_carpeta", str(carpeta), "--_numero", str(numero)]
    if oscura:
        orden.append("--_oscura")
    return orden


def responder(args, lineas, modulos=None):
    """Lo que el hijo le contesta al padre, con sus archivos ya anotados.

    Cada muestra corre en un proceso propio, así que lo que cargó es lo único
    que puede cambiar su aspecto. `carril_visual.py` lo lee para rehacer solo
    las muestras que usan un archivo tocado.
    """
    raiz = _QA.parent
    usados = set()
    for modulo in list((sys.modules if modulos is None else modulos).values()):
        archivo = Path(getattr(modulo, "__file__", None) or "")
        if (archivo.is_absolute() and archivo.is_relative_to(raiz)
                and ".venv" not in archivo.parts):
            usados.add(archivo.relative_to(raiz).as_posix())
    destino = Path(args._carpeta) / "usos" / f"{args._muestra}.txt"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text("\n".join(sorted(usados)), encoding="utf-8")
    return json.dumps({"lineas": lineas})


def apariencia_de(oscura):
    return "oscura" if oscura else "clara"


def preparar_apariencia(app, oscura):
    """Deja la paleta oscura y el modo oscuro de wx en la aplicación hija."""
    if not oscura:
        return
    import wx
    from guyrapu.ui import tema

    tema.usar_paleta(True)
    if not app.MSWEnableDarkMode(wx.App.DarkMode_Always):
        raise RuntimeError(
            f"No se pudo activar el modo oscuro de wx {wx.version()}")
