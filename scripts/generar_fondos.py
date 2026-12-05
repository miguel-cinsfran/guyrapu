# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Genera los fondos de fábrica de la galería con el ffmpeg de imageio_ffmpeg.

Los archivos declarados en `galeria_fondos.FONDOS` se escriben en `fondos/`,
en la raíz del repositorio. Los colores y parámetros de cada uno viven en la
tabla `PARAMETROS` de acá, junto a su identificador. Salida reproducible: los
mismos parámetros dan el mismo archivo, byte por byte.

Uso:  python scripts/generar_fondos.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import imageio_ffmpeg  # noqa: E402

from guyrapu.obs import galeria_fondos  # noqa: E402

ANCHO = 1280
ALTO = 720
FPS = 24
SEGUNDOS_IDA = 6
CRF = 23

# Colores y forma del degradado de cada archivo, por identificador. El
# destino de un degradado va al último píxel (`ANCHO - 1`, `ALTO - 1`): con
# el ancho entero el degradado se aplana antes de llegar al borde.
PARAMETROS = {
    "azul-de-noche": {
        "tipo": "linear", "colores": ("0x0F1B2D", "0x23395B"),
        "desde": (0, ALTO // 2), "hasta": (ANCHO - 1, ALTO // 2), "seed": 7,
    },
    "gris-de-estudio": {
        "tipo": "radial", "colores": ("0x5A5F66", "0x1E2024"),
        "desde": (ANCHO // 2, ALTO // 2), "hasta": (0, 0), "seed": 3,
    },
    "violeta-profundo": {
        "tipo": "linear", "colores": ("0x1B1035", "0x3D2466"),
        "desde": (0, 0), "hasta": (ANCHO - 1, 0), "seed": 5,
    },
    "turquesa-oscuro": {
        "tipo": "linear", "colores": ("0x0B2A2F", "0x145A63"),
        "desde": (0, 0), "hasta": (ANCHO - 1, 0), "seed": 9,
    },
    "luces-suaves": {
        "tipo": "linear", "colores": ("0x1B2A4A", "0x3B2F6B", "0x0F3D4A"),
        "desde": (0, 0), "hasta": (ANCHO, ALTO), "seed": 11, "speed": 0.02,
    },
    "aurora": {
        "tipo": "linear",
        "colores": ("0x0F3D4A", "0x24476B", "0x3D2466",
                    "0x0F3D4A", "0x24476B", "0x3D2466"),
        "desde": (0, 0), "hasta": (ANCHO, ALTO), "seed": 21, "speed": 0.02,
    },
}


def _fuente(parametros, duracion):
    """La entrada `gradients` de lavfi para esos parámetros."""
    colores = parametros["colores"]
    partes = [
        f"gradients=size={ANCHO}x{ALTO}",
        f"type={parametros['tipo']}",
        f"speed={parametros.get('speed', 0)}",
        f"r={FPS}",
        f"seed={parametros['seed']}",
        f"d={duracion}",
        f"x0={parametros['desde'][0]}", f"y0={parametros['desde'][1]}",
        f"x1={parametros['hasta'][0]}", f"y1={parametros['hasta'][1]}",
    ]
    partes.extend(f"c{indice}={color}"
                  for indice, color in enumerate(colores))
    partes.append(f"nb_colors={len(colores)}")
    return ":".join(partes)


def _comun(ffmpeg, fuente, destino, extra):
    return [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", fuente,
        *extra,
        "-fflags", "+bitexact", "-flags:v", "+bitexact", "-map_metadata", "-1",
        str(destino),
    ]


def _generar_imagen(ffmpeg, fondo, parametros, destino):
    orden = _comun(ffmpeg, _fuente(parametros, 1), destino,
                   ["-frames:v", "1"])
    subprocess.run(orden, check=True)


def _generar_video(ffmpeg, fondo, parametros, destino):
    filtro = (
        "[0:v]split[a][b];[b]reverse[r];"
        "[a][r]concat=n=2:v=1:a=0,format=yuv420p[v]"
    )
    orden = _comun(ffmpeg, _fuente(parametros, SEGUNDOS_IDA), destino, [
        "-filter_complex", filtro, "-map", "[v]",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(CRF),
        "-movflags", "+faststart", "-an",
    ])
    subprocess.run(orden, check=True)


def main():
    carpeta = RAIZ / "fondos"
    carpeta.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    for fondo in galeria_fondos.FONDOS:
        parametros = PARAMETROS[fondo.id]
        destino = carpeta / fondo.archivo
        if fondo.modo == "video":
            _generar_video(ffmpeg, fondo, parametros, destino)
        else:
            _generar_imagen(ffmpeg, fondo, parametros, destino)
        print(f"  {fondo.archivo:24s} {destino.stat().st_size:8d} bytes")


if __name__ == "__main__":
    main()
