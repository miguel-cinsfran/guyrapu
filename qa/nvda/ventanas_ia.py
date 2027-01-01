# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La ventana Preguntar a la IA en el carril, con la conversación vacía."""

from __future__ import annotations

from guyrapu.ai import ventana_ia
from guyrapu.capture import redaccion
from guyrapu.core.idioma import _
from guyrapu.ui import ia_guardar_conversacion

_FILA = _(ventana_ia.FILA_GUIA)
# Sin mensajes, el menú solo ofrece guardar, con el motivo por el que no se puede.
_GUARDAR = redaccion.etiqueta_con_motivo(
    _("Guardar conversación…"), _(ia_guardar_conversacion.MOTIVO_VACIA))

VENTANA = {
    "nombre": "ia",
    "menu": "Inteligencia artificial > Preguntar a la IA sobre la imagen…",
    "titulo": _("Preguntar a la IA"),
    "primero": "Mensaje",
    "acciones": [
        {"control": _FILA, "gesto": "shift+f10", "espera": "Contexto"},
        {"control": "Contexto", "gesto": "downArrow", "espera": _GUARDAR},
        {"control": _GUARDAR + "\tCtrl+S", "gesto": "escape",
         "espera": _FILA},
    ],
}
