#!/usr/bin/env python
# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Genera el icono de la aplicación y la imagen de la página del navegador.

Escribe `app.ico` con nueve tamaños y `web/guyrapu.png` de 128 por 128.
Pillow no es dependencia del proyecto: se corre con `uv run --with pillow`.

Uso:
    uv run --with pillow python scripts/generar_icono.py
"""

from __future__ import annotations

import argparse
import io
import struct
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

LADO = 1024
TAMANOS = (16, 20, 24, 32, 40, 48, 64, 128, 256)
PEQUENOS = (16, 20, 24, 32, 40)
FONDO = "#0A3634"
SOL = "#E8BE62"
D = ("dia", "leyendo")


def _pose():
    from guyrapu.ui.guy import estados, movimiento
    base = movimiento.pose(None, 0, estados.BASES["leyendo"])
    return dict(base, cara=10, ladeo=0)


def _sin_rama(pose, par):
    from guyrapu.ui.guy import escena, figura
    from guyrapu.ui.guy.ave import Ave
    a = Ave(pose)
    figura._armar(a, False, "rosa", escena.luz(par))
    return a.lamina.ordenados()


def _pintar(pose, par, centro, lado_u, sol, marco=0):
    """Pinta el cuadro a 1024 píxeles y devuelve su RGB crudo."""
    import wx

    from guyrapu.ui.guy import pintor
    bitmap = wx.Bitmap(LADO, LADO, 32)
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(FONDO))
    dc.Clear()
    gc = wx.GraphicsContext.Create(dc)
    escala = LADO / lado_u
    gc.Scale(escala, escala)
    gc.Translate(-(centro[0] - lado_u / 2), -(centro[1] - lado_u / 2))
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(sol[3]))
    gc.DrawEllipse(sol[0] - sol[2], sol[1] - sol[2],
                   2 * sol[2], 2 * sol[2])
    pintor.pintar(gc, _sin_rama(pose, par))
    if marco:
        gc.SetBrush(wx.TRANSPARENT_BRUSH)
        gc.SetPen(gc.CreatePen(wx.GraphicsPenInfo(FONDO).Width(2 * marco)))
        gc.DrawRoundedRectangle(centro[0] - lado_u / 2,
                                centro[1] - lado_u / 2,
                                lado_u, lado_u, lado_u * .2)
    gc.Flush()
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bytes(bitmap.ConvertToImage().GetData())


def _imagen(rgb, lado):
    from PIL import Image, ImageDraw
    imagen = Image.frombytes("RGB", (LADO, LADO), rgb)
    mascara = Image.new("L", (LADO, LADO), 0)
    ImageDraw.Draw(mascara).rounded_rectangle(
        (0, 0, LADO - 1, LADO - 1), radius=LADO * 0.2, fill=255)
    imagen.putalpha(mascara)
    return imagen.resize((lado, lado), Image.Resampling.LANCZOS)


def _ico(imagenes):
    cabecera = struct.pack("<HHH", 0, 1, len(imagenes))
    entradas, datos = [], []
    inicio = 6 + 16 * len(imagenes)
    for lado, imagen in imagenes:
        bufer = io.BytesIO()
        imagen.save(bufer, format="PNG")
        contenido = bufer.getvalue()
        ancho = 0 if lado == 256 else lado
        entradas.append(struct.pack(
            "<BBBBHHII", ancho, ancho, 0, 0, 1, 32,
            len(contenido), inicio))
        datos.append(contenido)
        inicio += len(contenido)
    return cabecera + b"".join(entradas) + b"".join(datos)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Genera app.ico y web/guyrapu.png con el Guy de la aplicación.",
        epilog="Pillow no es dependencia del proyecto: corre con "
               "`uv run --with pillow python scripts/generar_icono.py`.")
    parser.parse_args(argv)
    import wx

    app = wx.App(False)
    pose = _pose()
    cuadros = {
        "g1": _pintar(pose, D, (114, 71), 98, (117, 69, 40, SOL)),
        "p1": _pintar(pose, D, (120, 65), 66, (122, 64, 29.5, SOL), 4.1),
    }
    imagenes = []
    for lado in TAMANOS:
        origen = cuadros["p1" if lado in PEQUENOS else "g1"]
        imagenes.append((lado, _imagen(origen, lado)))
    (RAIZ / "app.ico").write_bytes(_ico(imagenes))
    (RAIZ / "web").mkdir(exist_ok=True)
    dict(imagenes)[128].save(RAIZ / "web" / "guyrapu.png", format="PNG")
    app.Destroy()
    print(f"app.ico: {len(imagenes)} tamaños")
    print("web/guyrapu.png: 128 por 128")
    return 0


if __name__ == "__main__":
    sys.exit(main())
