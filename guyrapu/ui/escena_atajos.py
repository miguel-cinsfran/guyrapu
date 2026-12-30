# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué hacen los atajos de escena y de la IA y dónde valen.

Ctrl+F2 describe la escena de OBS y Ctrl+Mayús+F2 hace la consulta rápida a
la IA. Los dos atajos pueden valer en cualquier programa si la casilla de
Preferencias lo pide.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_
from guyrapu.ui import grupo_de_atajos
from guyrapu.ui.atajos_globales import combinacion_funcion


# Traductores: confirmación de que los atajos de escena e IA valen fuera de la app.
TEXTO_ACTIVOS = N_("Atajos de escena e IA en cualquier aplicación")
# Traductores: confirmación de que los atajos de escena e IA valen solo en la app.
_TEXTO_SOLO = N_("Atajos de escena e IA solo en {app}")

# Acciones de escena e IA con atajo global, en orden: el índice da el id.
ORDEN = ("describir_escena", "consulta_rapida_ia")

# Base de los ids propios para `RegisterHotKey`, lejos de los de cámara.
BASE_IDS = 0xB300


def _consultar_rapida(frame):
    from guyrapu.ui import ia_consulta_rapida
    ia_consulta_rapida.consultar(frame)


class EscenaAtajos(grupo_de_atajos.GrupoDeAtajos):
    """Los atajos de escena e IA dentro de la app o en todo el sistema.

    `frame` es la ventana principal: de ella salen los atajos configurados,
    la configuración y la ventana que registra las combinaciones. Nunca
    lanza: registrar o soltar puede fallar y se informa con el anuncio.
    """

    def __init__(self, frame) -> None:
        acciones = {
            "describir_escena": lambda: frame._describir_escena(),
            "consulta_rapida_ia": lambda: _consultar_rapida(frame),
        }
        super().__init__(
            frame, acciones, ORDEN, BASE_IDS, combinacion_funcion,
            lambda: grupo_de_atajos.textos_de_la_ventana(frame, ORDEN),
            getattr(frame, "_config", {}),
            clave="escena_atajos_globales",
            texto_activos=TEXTO_ACTIVOS, texto_solo=_TEXTO_SOLO)
