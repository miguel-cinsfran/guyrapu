# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Atajos de lo que sale en el vídeo, activos en cualquier programa.

Ctrl+Alt+Mayús más una letra. Son globales de fábrica: se registran al
arrancar y, si otro programa ya usa uno, se dice una vez con su nombre.
Dentro de la app valen igual por los aceleradores del menú Interacción.
"""

from __future__ import annotations

from guyrapu.ui import comando_en_directo, diseno_atajo, grupo_de_atajos
from guyrapu.ui.atajos_globales import combinacion_ctrl_alt_mayus

# Acciones de interacción en directo con atajo global, en orden: el índice
# da el id.
ORDEN = (
    "video_pausar",
    "video_saltar",
    "video_vaciar",
    "video_silenciar",
    "video_panico",
    "mensajes_automaticos_alternar",
    "comandos_pausar",
    "encuesta_cerrar",
    "pregunta_siguiente",
    "interaccion_estado",
    "diseno_volver_a_aplicar",
)

# Base de los ids propios para `RegisterHotKey`, lejos de las otras áreas.
BASE_IDS = 0xB400


def _acciones(frame):
    return {
        "video_pausar": lambda: comando_en_directo.alternar_pausa(frame),
        "video_saltar": lambda: comando_en_directo.saltar(frame),
        "video_vaciar": lambda: comando_en_directo.vaciar(frame),
        "video_silenciar":
            lambda: comando_en_directo.alternar_silencio(frame),
        "video_panico":
            lambda: comando_en_directo.alternar_panico(frame),
        "mensajes_automaticos_alternar":
            lambda: comando_en_directo.alternar_mensajes(frame),
        "comandos_pausar":
            lambda: comando_en_directo.alternar_comandos(frame),
        "encuesta_cerrar":
            lambda: comando_en_directo.cerrar_encuesta(frame),
        "pregunta_siguiente":
            lambda: comando_en_directo.pregunta_siguiente(frame),
        "interaccion_estado":
            lambda: comando_en_directo.estado_interaccion(frame),
        "diseno_volver_a_aplicar":
            lambda: diseno_atajo.volver_a_aplicar(frame),
    }


class InteraccionAtajos(grupo_de_atajos.GrupoDeAtajos):
    """Los atajos de interacción en directo, activos siempre.

    `frame` es la ventana principal: de ella salen los atajos configurados y
    la ventana que registra las combinaciones. Nunca lanza: registrar o
    soltar puede fallar y se informa con el aviso.
    """

    def __init__(self, frame) -> None:
        super().__init__(
            frame, _acciones(frame), ORDEN, BASE_IDS,
            combinacion_ctrl_alt_mayus,
            lambda: grupo_de_atajos.textos_de_la_ventana(frame, ORDEN),
            getattr(frame, "_config", {}))
