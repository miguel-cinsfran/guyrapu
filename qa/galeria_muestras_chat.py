# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de los cuadros que se abren desde la lista del chat.

Cada `armar(datos)` devuelve el cuadro ya construido sobre un chat vacío.
Los dobles y el aislamiento de archivos los pone quien llama.
"""

from __future__ import annotations

import logging
from unittest import mock

logger = logging.getLogger(__name__)

MUESTRAS = []


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


def destruir(ventana):
    import wx
    try:
        ventana.Destroy()
        wx.SafeYield()
    except Exception as exc:
        logger.debug("No se pudo destruir la ventana: %s", exc)


def _sembrar_comentarios_e_info(frame, parche):
    from guyrapu.ui import gui_comentarios
    from guyrapu.youtube import youtube_api

    frame.set_metadatos({
        "titulo": "Directo de prueba",
        "canal": "Canal de prueba",
        "vistas": 120,
        "en_vivo": True,
        "descripcion": "Descripción de muestra del directo.",
    })
    panel = frame._com_panel
    panel.set_video("abcdefghijk", autocargar=False)
    parche(mock.patch.object(gui_comentarios, "anunciar"))
    parche(mock.patch.object(gui_comentarios._snd, "reproducir"))
    panel._pagina_ok((
        youtube_api.Comentario(
            "Ana", "Comentario de muestra con me gusta y respuestas", 4,
            "2026-01-15T12:00:00Z", 2, "comentario-1", "canal-ana"),
        youtube_api.Comentario(
            "Beto", "Segundo comentario de muestra, más largo que el primero, "
            "para ver cómo se corta en la lista cuando no entra en la pestaña.\n"
            "Con un salto de línea.", 0,
            "2026-01-15T12:05:00Z", 0, "comentario-2", "canal-beto"),
        youtube_api.Comentario(
            "Cris", "Respuesta de muestra", 0,
            "2026-01-15T12:06:00Z", 0, "comentario-3", "canal-cris",
            es_respuesta=True),
    ), "", panel._generacion)


def con_directo(datos, frame):
    """Deja la ventana principal con un directo conectado y su chat."""
    from guyrapu.core.idioma import _
    from guyrapu.ui import chat_vivo, gui, gui_construccion, riel_estado
    from guyrapu.ui.guy import boton

    parche = datos.pila.enter_context
    frame.txt_url.SetValue("https://www.youtube.com/watch?v=abcdefghijk")
    frame._conectado = True
    frame._voz_nombre = "Valentina"
    frame._stats.superchats = 1
    frame._mostrar_zona(True)
    frame._set_conectado_ui(True)
    frame.set_titulo_stream(
        "Directo de prueba con un título largo que se corta con puntos "
        "suspensivos al final")
    gui_construccion.fijar_tipo(frame, _("Directo de YouTube"))
    _sembrar_comentarios_e_info(frame, parche)
    parche(mock.patch.object(chat_vivo.wx, "CallLater",
                             return_value=mock.Mock()))
    for autor, texto, tipo, monto in (("Ana", "¡Hola a todos!", "text", ""),
        ("Beto", "Buen directo", "text", ""), ("Cris", "Gracias por venir", "text", ""),
        ("Dani", "Mensaje muy largo que sigue y sigue " * 4, "text", ""),
        ("Eva", "¡Genial!", "superchat", "$5")):
        frame.agregar_mensaje_chat(autor, texto, "20:15:00", tipo, monto, plataforma="youtube")
    parche(mock.patch.object(chat_vivo.wx.Window, "FindFocus", return_value=None))
    frame.chat_vivo.volcar()
    parche(mock.patch.object(riel_estado, "_hay_chat", return_value=True))
    # Sin esto, Guy sale en la captura a mitad de un gesto, distinto cada vez.
    with mock.patch.object(boton, "_animaciones_activas", return_value=False):
        frame._actualizar_sb()
    parche(mock.patch.object(gui.wx, "GetMousePosition",
                             side_effect=lambda: frame._boton_chat.centro(1)))


def _acciones_chat(datos):
    import wx
    from guyrapu.ui import chat_acciones
    from guyrapu.ui.chat_vivo import ControladorChat

    padre = wx.Frame(None)
    datos.pila.callback(destruir, padre)
    lista = wx.ListBox(padre)
    chat = ControladorChat(
        lista, 500, activo=lambda: True,
        autor_oculto=lambda autor: False,
        formatear=lambda *a: "", al_superchat=lambda monto: None)
    return padre, chat_acciones.AccionesChat(
        lista, chat, mock.Mock(), {}, lambda: None, padre)


def _buscar_chat(datos):
    from guyrapu.ui import chat_buscar

    padre, acciones = _acciones_chat(datos)
    return chat_buscar.CuadroBuscarChat(padre, acciones)


# Seis personas con mensajes y regalos de todo tipo, para ver la fila de cada una.
PERSONAS_PARTICIPACION = (
    ("Ana", 12, ""),
    ("Beto", 8, "$5"),
    ("Cris", 3, ""),
    ("Dani", 5, "30 diamantes"),
    ("Eva", 2, ""),
    ("Fer", 1, "$2"),
)


def _sembrar_participacion(chat):
    from types import SimpleNamespace

    from guyrapu.core.config import TIPO_STICKER, TIPO_TEXTO

    for indice, (autor, mensajes, monto) in enumerate(PERSONAS_PARTICIPACION):
        for numero in range(mensajes):
            sobrante = monto if numero == 0 else ""
            tipo = TIPO_STICKER if sobrante.endswith("diamantes") else TIPO_TEXTO
            chat.participacion.sumar(SimpleNamespace(
                plataforma="youtube", autor=autor, identificador=autor,
                tipo=tipo, monto=sobrante))


def _participacion(datos, con_personas=True):
    from guyrapu.ui import chat_participacion

    padre, acciones = _acciones_chat(datos)
    if con_personas:
        _sembrar_participacion(acciones.chat_vivo)
    return chat_participacion.VentanaParticipacion(padre, acciones)


_registrar("participacion", "VentanaParticipacion", "con_datos", _participacion)
_registrar("participacion_vacia", "VentanaParticipacion", "vacia",
           lambda datos: _participacion(datos, con_personas=False))
_registrar("buscar_chat", "CuadroBuscarChat", "con_datos", _buscar_chat)
