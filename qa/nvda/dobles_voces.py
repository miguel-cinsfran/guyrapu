# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El catálogo de voces fijo del carril de NVDA.

El de verdad se baja de internet: si tarda, el recorrido lee la ventana a
medio cargar, y si suma una voz, cambia lo transcrito.
"""

from __future__ import annotations

import json

ESTADO = "voces_catalogo_fijo"
SOLTAR = "voces_catalogo_real"
_PENDIENTES = []


def _paquete(identificador, proveedor, nombre, licencia, voces):
    return {
        "id": identificador, "tipo": "voz", "proveedor": proveedor,
        "nombre": nombre, "idioma": "es", "version": 1,
        "guyrapu_minima": "0.0.1", "licencia": licencia,
        "licencia_url": "https://ejemplo.test/licencia", "origen": "prueba",
        "voces": [{"nombre": voz, "idioma": "es-ES", "genero": genero,
                   "muestra": None} for voz, genero in voces],
        "archivos": [{"url": "https://ejemplo.test/voz.bin",
                      "bytes": 10 * 1024 * 1024, "sha256": "a" * 64,
                      "ruta": "voz.bin"}],
    }


CATALOGO = json.dumps({"formato": 1, "paquetes": [
    _paquete("phonon-es", "phonon", "Phonon español", "CC BY-NC 4.0",
             (("Noa", "female"), ("Marc", "male"))),
    _paquete("piper-ana", "piper", "Piper Ana", "CC BY 4.0",
             (("Ana", "female"),)),
]})


def _reemplazar(modulo, nombre, valor):
    _PENDIENTES.append((modulo, nombre, getattr(modulo, nombre)))
    setattr(modulo, nombre, valor)


def poner(_ventana=None):
    """Deja un catálogo de dos paquetes y ninguna voz instalada."""
    from guyrapu.core import (
        paquetes_catalogo, paquetes_instalacion, red, voces_naturales_fichas)

    pedir = red.pedir_texto

    def pedir_fijo(url, *args, **kwargs):
        if url == paquetes_catalogo.URL_CATALOGO:
            return CATALOGO
        return pedir(url, *args, **kwargs)

    _reemplazar(red, "pedir_texto", pedir_fijo)
    _reemplazar(paquetes_instalacion, "instalados", lambda *_args: [])
    _reemplazar(voces_naturales_fichas, "instaladas", lambda: [])


def devolver(_ventana=None):
    """Devuelve el catálogo y las voces instaladas de verdad."""
    while _PENDIENTES:
        modulo, nombre, anterior = _PENDIENTES.pop()
        setattr(modulo, nombre, anterior)


ESTADOS = {ESTADO: poner, SOLTAR: devolver}
