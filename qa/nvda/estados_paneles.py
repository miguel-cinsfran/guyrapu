# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los estados de las pestañas Comentarios e Información de la ventana principal.

Su única razón para cambiar es qué datos inventados muestran esas pestañas y
cómo se llega a cada uno. Los dobles de conexión son los de ventanas_principal.
"""

from __future__ import annotations

from guyrapu.capture import redaccion
from guyrapu.core.idioma import _
from guyrapu.youtube import youtube_api

COMENTARIOS = (
    youtube_api.Comentario(
        "Ana", "Comentario inventado con me gusta y respuestas", 4,
        "2026-01-15T12:00:00Z", 2, "comentario-1", "canal-ana"),
    youtube_api.Comentario(
        "Beto", "Segundo comentario inventado", 0,
        "2026-01-15T12:05:00Z", 0, "comentario-2", "canal-beto"),
    youtube_api.Comentario(
        "Cris", "Respuesta inventada", 0,
        "2026-01-15T12:06:00Z", 0, "comentario-3", "canal-cris",
        es_respuesta=True),
)
ERROR_COMENTARIOS_DESACTIVADOS = "commentsDisabled"
METADATOS = {
    "titulo": "Directo de prueba",
    "canal": "Canal de prueba",
    "fecha": "20260115",
    "descripcion": ("Primera línea de la descripción inventada.\n"
                    "Enlace de prueba: https://example.com"),
}


def _base(ventana):
    from qa.nvda import ventanas_principal as principal

    principal._directo_youtube(ventana)
    return principal


def _sin_clave(ventana):
    principal = _base(ventana)
    with principal._sin_entregas_diferidas():
        principal._lectura_falsa(False)
        ventana._com_panel.actualizar_estado()
        principal._elegir_pagina(ventana, ventana._com_panel)


def _con_comentarios(ventana):
    principal = _base(ventana)
    panel = ventana._com_panel
    with principal._sin_entregas_diferidas():
        panel._pagina_ok(COMENTARIOS, "", panel._generacion)
        principal._elegir_pagina(ventana, panel)


def _cerrados(ventana):
    principal = _base(ventana)
    panel = ventana._com_panel
    with principal._sin_entregas_diferidas():
        panel._pagina_err(Exception(ERROR_COMENTARIOS_DESACTIVADOS),
                          panel._generacion)
        principal._elegir_pagina(ventana, panel)


def _informacion(ventana):
    principal = _base(ventana)
    with principal._sin_entregas_diferidas():
        ventana.set_metadatos(dict(METADATOS))
        principal._elegir_pagina(ventana, ventana._pag_info)


ESTADOS = {
    "comentarios_sin_clave": _sin_clave,
    "comentarios": _con_comentarios,
    "comentarios_cerrados": _cerrados,
    "informacion": _informacion,
}


def _motivo_sin_clave():
    return redaccion.motivo_lectura_comentarios(True, False, True)


def _accion_cargar_mas(lectura="", cerrados=False):
    motivo = redaccion.motivo_cargar_mas(False, False, lectura, cerrados)
    etiqueta = redaccion.etiqueta_con_motivo(_("Car&gar más"), motivo)
    return {"control": etiqueta.replace("&", ""), "espera": f"{motivo}."}


def _entrada(nombre, estado, acciones=()):
    return {
        "nombre": nombre,
        "titulo": "Ventana principal",
        "desde": "Desconectar",
        "primero": "Enlace del directo o vídeo (hay una conexión activa)",
        "tope": 60,
        "grupo": "principal",
        "preparar": [{"clase": "estado", "nombre": estado}],
        "deshacer": [{"clase": "estado", "nombre": "sin_conexion"}],
        **({"acciones": list(acciones)} if acciones else {}),
    }


VENTANAS = (
    _entrada("principal_comentarios_sin_clave", "comentarios_sin_clave",
             [_accion_cargar_mas(_motivo_sin_clave())]),
    _entrada("principal_comentarios", "comentarios",
             [_accion_cargar_mas()]),
    _entrada("principal_comentarios_cerrados", "comentarios_cerrados",
             [_accion_cargar_mas(cerrados=True)]),
    _entrada("principal_informacion", "informacion"),
)
