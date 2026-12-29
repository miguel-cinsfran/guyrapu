#!/usr/bin/env python
# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pinta las láminas del paisaje de Guy y las guarda en WebP a escala 2.

Uso:
    python scripts/generar_laminas.py [--salida CARPETA] [nombre ...]

Sin nombres pinta todas las de `laminas.NOMBRES`. Con `--salida` escribe en
otra carpeta; por defecto usa `guyrapu/ui/guy/imagenes`.
"""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import cv2  # noqa: E402

from scripts.laminas import piezas  # noqa: E402

NOMBRES = piezas.NOMBRES
CARPETA = piezas.CARPETA


def guardar(trabajo):
    carpeta, nombre = trabajo
    capa = piezas.pieza(nombre)
    imagen = capa.final(2)
    ruta = os.path.join(carpeta, nombre + ".webp")
    cv2.imencode(
        ".webp", imagen[..., [2, 1, 0, 3]],
        [cv2.IMWRITE_WEBP_QUALITY, 90])[1].tofile(ruta)


def nombres_a_pintar(pedidos):
    """La lista pedida, validada contra `NOMBRES`, o todas si no se pide ninguna."""
    if not pedidos:
        return list(NOMBRES)
    for nombre in pedidos:
        if nombre not in NOMBRES:
            raise ValueError(nombre)
    return list(pedidos)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Genera las láminas pintadas del paisaje de Guy.")
    parser.add_argument(
        "--salida", default=str(CARPETA),
        help="carpeta donde escribir las láminas")
    parser.add_argument(
        "nombres", nargs="*", metavar="nombre",
        help="láminas a pintar; sin nombres, todas")
    args = parser.parse_args(argv)
    try:
        nombres = nombres_a_pintar(args.nombres)
    except ValueError as error:
        print(
            f"No se conoce la lámina {error.args[0]!r}.", file=sys.stderr)
        return 1
    os.makedirs(args.salida, exist_ok=True)
    trabajos = [(args.salida, nombre) for nombre in nombres]
    with ProcessPoolExecutor(max_workers=min(6, len(trabajos))) as ejecutor:
        list(ejecutor.map(guardar, trabajos))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
