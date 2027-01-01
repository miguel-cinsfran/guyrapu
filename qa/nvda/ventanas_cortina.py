# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La entrada del carril para la cortina de pantalla antes de transmitir.

El comando del menú revisa OBS con la cortina puesta, cambia la captura a
Windows 10 y después pregunta si se transmite. La entrada guarda lo que NVDA
dice al abrir el cuadro, elige el cambio y cancela el cuadro siguiente.
"""

from __future__ import annotations

from qa.nvda import dobles_cortina

ESPERA_CAMBIO = "Método de captura cambiado a Windows 10"
ESPERA_PRINCIPAL = "No se transmitió"


def _entrada():
    return {
        "nombre": "cortina_captura",
        "menu": "Transmisión > Transmitir en directo…",
        "titulo": "Antes de transmitir",
        "primero": "Cambiar a Windows 10",
        "anuncio_inicial": True,
        "preparar": [{"clase": "estado", "nombre": dobles_cortina.ESTADO}],
        "deshacer": [{"clase": "estado", "nombre": dobles_cortina.SOLTAR}],
        "acciones": [
            {"control": "Cambiar a Windows 10", "gesto": "space",
             "espera": ESPERA_CAMBIO, "plazo_s": 10.0},
            {"gesto": "escape", "espera": ESPERA_PRINCIPAL, "cierra": True,
             "plazo_s": 10.0},
        ],
    }


VENTANAS = (_entrada(),)
