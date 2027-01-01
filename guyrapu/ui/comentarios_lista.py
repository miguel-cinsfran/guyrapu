# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La lista de comentarios: cómo se crea y qué muestra cuando no tiene filas."""

from __future__ import annotations

import wx

from guyrapu.capture import redaccion
from guyrapu.core.idioma import _
from guyrapu.ui import fila_comentario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.lista_acciones import ListaConAcciones
from guyrapu.ui.skin import filas
from guyrapu.ui.tema import _tc, poner_fuente_de_lista


def crear_lista(padre, config, coms, acciones):
    """La lista de comentarios con su pieza de acciones, con su letra y cada
    comentario dibujado. Devuelve la lista y la pieza.

    `coms` es la lista de comentarios del panel: la fila de un índice sale de ahí.
    """
    lb = wx.ListBox(padre, style=filas.estilo(), name=_("Lista de comentarios"))
    _tc(lb)
    pt = int(config.get("tamanio_fuente_chat", 12))
    poner_fuente_de_lista(lb, pt)
    # Leer/copiar/responder van por Enter, Ctrl+C y la tecla Aplicaciones
    # (menú contextual), igual que el chat del live: no hacen falta botones.
    lb.SetToolTip(_("Intro lee el comentario con la voz. Ctrl+C copia. "
                    "La tecla de aplicaciones abre el menú."))
    # msaa=False: lista de contenido dinámico (igual que el chat en vivo);
    # ver el porqué en gui.nombre_accesible().
    nombre_accesible(lb, _("Lista de comentarios"), msaa=False)
    filas.poner(lb, lambda indice: _fila_de(coms, indice), negrita=True)
    return lb, ListaConAcciones(lb, acciones, _("No hay comentarios para mostrar."))


def _fila_de(coms, indice):
    """La fila dibujada del comentario de un índice. El aviso no es comentario: sin fila."""
    if indice >= len(coms):
        return None
    return fila_comentario.fila(coms[indice])


def poner_vacio_comentarios(lista_acciones, hay_video, cargando=False) -> None:
    """Deja en la lista de comentarios el texto que le toca."""
    lista_acciones.fijar(
        [], vacio=redaccion.texto_lista_comentarios(bool(hay_video), cargando))


def poner_aviso_comentarios(coms, lista_acciones, texto) -> None:
    """Deja en la lista de comentarios un aviso que reemplaza sus filas."""
    coms.clear()
    lista_acciones.fijar([], vacio=texto)


def es_de_otro_video(generacion, actual) -> bool:
    return generacion is not None and generacion != actual
