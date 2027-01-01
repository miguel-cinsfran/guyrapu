# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Capturas de cada diseño del chat en el vídeo sobre fondo claro y oscuro.

Corre Microsoft Edge sin ventana sobre una página temporal con un marco de
480 por 720 y recorta el PNG a esa medida. Guarda un archivo por diseño y
fondo en `qa/salida/chat_video/<fecha>/`. Si no encuentra Edge en sus rutas
de instalación, lo dice y sale con código 2.
"""

from __future__ import annotations

import datetime
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from guyrapu.obs import disenos_chat  # noqa: E402

ANCHO = 480
ALTO = 720
FONDOS = ("claro", "oscuro")
MARGEN_VENTANA = 120


def rutas_de_edge():
    """Rutas donde Windows instala Microsoft Edge."""
    rutas = []
    for base in (os.environ.get("ProgramFiles(x86)"),
                 os.environ.get("ProgramFiles"),
                 os.environ.get("LOCALAPPDATA")):
        if base:
            rutas.append(Path(base) / "Microsoft" / "Edge" / "Application"
                         / "msedge.exe")
    rutas.extend((
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ))
    return tuple(dict.fromkeys(rutas))


def encontrar_edge(rutas=None):
    """La ruta de Edge instalada, o None si no está en ninguna."""
    for ruta in (rutas if rutas is not None else rutas_de_edge()):
        if Path(ruta).is_file():
            return Path(ruta)
    return None


def carpeta_de_salida(ahora=None):
    """`qa/salida/chat_video/AAAA-MM-DD_HH-MM`."""
    momento = ahora or datetime.datetime.now()
    return (RAIZ / "qa" / "salida" / "chat_video"
            / momento.strftime("%Y-%m-%d_%H-%M"))


def direccion_de_muestra(clave, fondo):
    """La página en modo muestra con el diseño y el fondo pedidos."""
    base = (RAIZ / "web" / "chat.html").as_uri()
    return (f"{base}?muestra=1&diseno={clave}&fondo={fondo}")


def pagina_de_marco(clave, fondo):
    """Página temporal con el marco de 480 por 720 arriba a la izquierda."""
    return (
        "<!doctype html><meta charset=\"utf-8\">"
        "<style>html,body{margin:0;overflow:hidden}"
        f"iframe{{position:fixed;top:0;left:0;width:{ANCHO}px;"
        f"height:{ALTO}px;border:0}}</style>"
        f'<iframe src="{direccion_de_muestra(clave, fondo)}"></iframe>'
    )


def argumentos_de_edge(edge, destino, perfil, pagina):
    return [
        str(edge),
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--allow-file-access-from-files",
        "--force-device-scale-factor=1",
        f"--window-size={ANCHO + MARGEN_VENTANA},{ALTO + MARGEN_VENTANA}",
        f"--user-data-dir={perfil}",
        f"--screenshot={destino}",
        Path(pagina).resolve().as_uri(),
    ]


_APP_CONSOLA = None


def _wx_consola():
    global _APP_CONSOLA
    import wx

    if _APP_CONSOLA is None and wx.GetApp() is None:
        _APP_CONSOLA = wx.AppConsole()
    return wx


def recortar_png(ruta):
    """Recorta el PNG a 480 por 720 desde la esquina superior izquierda."""
    wx = _wx_consola()

    imagen = wx.Image(str(ruta), wx.BITMAP_TYPE_PNG)
    if not imagen.IsOk():
        raise RuntimeError(f"No se pudo leer la captura {ruta}")
    if imagen.GetWidth() < ANCHO or imagen.GetHeight() < ALTO:
        raise RuntimeError(
            f"La captura mide {imagen.GetWidth()}x{imagen.GetHeight()}; "
            f"hacen falta {ANCHO}x{ALTO}")
    recorte = imagen.GetSubImage(wx.Rect(0, 0, ANCHO, ALTO))
    if not recorte.SaveFile(str(ruta), wx.BITMAP_TYPE_PNG):
        raise RuntimeError(f"No se pudo guardar la captura {ruta}")


def capturar(edge, carpeta, clave, fondo):
    """Una captura en su carpeta; devuelve la ruta o levanta RuntimeError."""
    destino = carpeta / f"{clave}_{fondo}.png"
    anterior = destino.stat().st_mtime_ns if destino.is_file() else None
    with tempfile.TemporaryDirectory(
            prefix="guyrapu-edge-", ignore_cleanup_errors=True) as temporal:
        perfil = Path(temporal) / "perfil"
        perfil.mkdir()
        pagina = Path(temporal) / "marco.html"
        pagina.write_text(pagina_de_marco(clave, fondo), encoding="utf-8")
        proceso = subprocess.run(
            argumentos_de_edge(edge, destino, perfil, pagina),
            capture_output=True, text=True, timeout=90, check=False)
        limite = time.monotonic() + 30
        while time.monotonic() < limite:
            if (destino.is_file()
                    and (anterior is None
                         or destino.stat().st_mtime_ns != anterior)):
                break
            time.sleep(0.1)
    nuevo = (destino.is_file()
             and (anterior is None
                  or destino.stat().st_mtime_ns != anterior))
    if proceso.returncode != 0 or not nuevo:
        detalle = (proceso.stderr or proceso.stdout or "").strip()
        raise RuntimeError(
            f"No se pudo capturar {clave} sobre fondo {fondo}: "
            f"{detalle or 'Edge no generó la imagen'}")
    recortar_png(destino)
    return destino


def main():
    edge = encontrar_edge()
    if edge is None:
        print("No se encontró Microsoft Edge en sus rutas de instalación.")
        return 2
    carpeta = carpeta_de_salida()
    carpeta.mkdir(parents=True, exist_ok=True)
    for clave in disenos_chat.CLAVES:
        for fondo in FONDOS:
            try:
                destino = capturar(edge, carpeta, clave, fondo)
            except Exception as exc:
                print(exc)
                return 1
            print(destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
