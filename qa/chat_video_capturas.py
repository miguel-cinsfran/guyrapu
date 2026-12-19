# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Capturas de cada diseño del chat en el vídeo sobre fondo claro y oscuro.

Corre Microsoft Edge sin ventana en modo muestra, a 480 por 720, y guarda
un PNG por diseño y fondo en `qa/salida/chat_video/<fecha>/`. Si no
encuentra Edge en sus rutas de instalación, lo dice y sale con código 2.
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


def argumentos_de_edge(edge, destino, perfil, clave, fondo):
    return [
        str(edge),
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--force-device-scale-factor=1",
        f"--window-size={ANCHO},{ALTO}",
        f"--user-data-dir={perfil}",
        f"--screenshot={destino}",
        direccion_de_muestra(clave, fondo),
    ]


def capturar(edge, carpeta, clave, fondo):
    """Una captura en su carpeta; devuelve la ruta o levanta RuntimeError."""
    destino = carpeta / f"{clave}_{fondo}.png"
    anterior = destino.stat().st_mtime_ns if destino.is_file() else None
    with tempfile.TemporaryDirectory(
            prefix="guyrapu-edge-", ignore_cleanup_errors=True) as perfil:
        proceso = subprocess.run(
            argumentos_de_edge(edge, destino, perfil, clave, fondo),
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
