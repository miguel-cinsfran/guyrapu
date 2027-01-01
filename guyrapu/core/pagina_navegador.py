# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página que el navegador muestra al volver de Restream.

Única razón para cambiar: cómo se ve esa página.
"""

from __future__ import annotations

import base64
import html

from guyrapu.core import paths
from guyrapu.core.config import APP_NAME

_ESTILO = """<style>
:root {
  --fondo: #F1F5F5; --tarjeta: #FFFFFF; --borde: #D5DEDD;
  --titulo: #0B6E63; --texto: #1C2629;
}
@media (prefers-color-scheme: dark) {
  :root {
    --fondo: #121A1B; --tarjeta: #1B2526; --borde: #2F3D3E;
    --titulo: #45C9B6; --texto: #E8F0EF;
  }
}
html { background: var(--fondo); }
body {
  margin: 0; min-height: 100vh; display: flex;
  align-items: center; justify-content: center;
  background: var(--fondo); color: var(--texto);
  font-family: "Atkinson Hyperlegible Next", "Segoe UI", system-ui, sans-serif;
}
main {
  width: calc(100% - 2rem); max-width: 30rem; box-sizing: border-box;
  background: var(--tarjeta); border: 1px solid var(--borde);
  border-radius: 8px; padding: 2rem;
}
img { display: block; width: 64px; height: 64px; margin-bottom: 1rem; }
h1 { font-size: 1.5rem; color: var(--titulo); margin: 0 0 1rem; line-height: 1.25; }
p { font-size: 1.05rem; line-height: 1.6; color: var(--texto); margin: 0; }
</style>"""


def _imagen():
    """La imagen de Guy en base64, o nada si el archivo no está."""
    try:
        datos = paths.imagen_guyrapu().read_bytes()
    except OSError:
        return ""
    if not datos:
        return ""
    codificado = base64.b64encode(datos).decode("ascii")
    return f'<img src="data:image/png;base64,{codificado}" alt="">\n'


def pagina(titulo, texto, idioma):
    """HTML completo de la página, en bytes UTF-8, sin recursos externos."""
    titulo_escapado = html.escape(titulo)
    nombre = html.escape(APP_NAME)
    documento = (
        "<!DOCTYPE html>\n"
        f'<html lang="{html.escape(idioma or "")}">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{titulo_escapado}, {nombre}</title>\n"
        f"{_ESTILO}\n"
        "</head>\n"
        "<body>\n"
        "<main>\n"
        f"{_imagen()}"
        f"<h1>{titulo_escapado}</h1>\n"
        f"<p>{html.escape(texto)}</p>\n"
        "</main>\n"
        "</body>\n"
        "</html>\n"
    )
    return documento.encode("utf-8")
