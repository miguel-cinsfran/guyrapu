# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las entradas del carril que leen los botones de Preferencias mientras trabajan.

Cada una recorre solo lo necesario para llegar a su botón: el botón cambia de
nombre mientras espera, y el segundo gesto va sobre el foco, que no se movió.
Los servicios los dejan sin contestar los dobles de `dobles_esperas`.
"""

from __future__ import annotations

from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import _
from qa.nvda import dobles_esperas

PAGINAS = tuple(_(nombre) for nombre in categorias_preferencias.CATEGORIAS)
PLAZO_S = 10.0


def _entrada(nombre, pagina, primero, acciones, sonidos_variables):
    return {
        "nombre": nombre,
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": primero,
        "pagina": pagina,
        "paginas": PAGINAS,
        "preparar": [{"clase": "estado", "nombre": dobles_esperas.ESTADO}],
        "deshacer": [{"clase": "estado", "nombre": dobles_esperas.SOLTAR}],
        "sonidos_variables": list(sonidos_variables),
        "acciones": list(acciones),
    }


VENTANAS = (
    _entrada(
        "espera_ia", "Inteligencia artificial", "Proveedor",
        (
            {"control": "Comprobar clave", "gesto": "space",
             "espera": "Probando la clave…", "plazo_s": PLAZO_S},
            {"gesto": "space", "espera": "Probando la clave.",
             "plazo_s": PLAZO_S},
            {"control": "Actualizar lista de modelos", "gesto": "space",
             "espera": "Actualizando la lista de modelos…",
             "plazo_s": PLAZO_S},
            {"gesto": "space",
             "espera": "Actualizando la lista de modelos.",
             "plazo_s": PLAZO_S},
        ),
        ("espera", "ia_analizando"),
    ),
    _entrada(
        "espera_elevenlabs", "Voces", "Motor de voz",
        (
            {"control": "Comprobar clave", "gesto": "space",
             "espera": "Comprobando la clave", "plazo_s": PLAZO_S},
            {"gesto": "space", "espera": "Comprobando la clave.",
             "plazo_s": PLAZO_S},
        ),
        ("espera",),
    ),
    _entrada(
        "espera_youtube", "YouTube", "Iniciar sesión",
        (
            {"control": "Iniciar sesión", "gesto": "space",
             "espera": "Abriendo el navegador para iniciar sesión",
             "plazo_s": PLAZO_S},
            {"gesto": "space",
             "espera": "Esperando la autorización en el navegador.",
             "plazo_s": PLAZO_S},
        ),
        ("espera",),
    ),
)
