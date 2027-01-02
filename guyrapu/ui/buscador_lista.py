# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué acciones y textos tiene la lista de resultados del buscador de descargas.

Una sola razón para cambiar: qué acciones ofrece la lista, cómo se llama cada
una y qué explica cuando está vacía. Los motivos salen de `buscador_acciones`.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import buscador_acciones, filas_enteras, formulario
from guyrapu.ui.lista_pura import Accion

# Traductores: fila antes de buscar; «Buscar» es el botón de la búsqueda.
VACIO = N_(
    "No hay resultados. Aquí aparecen los vídeos de YouTube que coinciden con "
    "tu búsqueda. Escribe un texto y usa Buscar.")
# Traductores: fila mientras llegan los resultados de la búsqueda.
CARGANDO = N_(
    "Buscando vídeos. Aquí aparecerán los resultados de YouTube. "
    "Espera a que termine la búsqueda.")
# Traductores: fila sin resultados; {texto} es lo escrito en el campo.
SIN_RESULTADOS = N_(
    "No hay resultados para «{texto}». Aquí aparecen los vídeos de YouTube "
    "que coinciden con tu búsqueda. Prueba con otro texto y usa Buscar.")


def mostrar_detalles(pagina, visible) -> None:
    """Muestra u oculta Detalles con su rótulo; si lo tenía, el foco va a la lista."""
    etiqueta = pagina.lbl_detalles
    detalles = pagina.txt_detalles
    if visible:
        etiqueta.Show()
        detalles.Show()
    else:
        if wx.Window.FindFocus() in (etiqueta, detalles):
            pagina.lista.SetFocus()
        etiqueta.Hide()
        detalles.Hide()
    pagina.Layout()


def mostrar_mas(pagina, visible) -> None:
    """Mostrar más solo con filas o una lista abierta; si tenía el foco, va a la lista."""
    if not visible and wx.Window.FindFocus() is pagina.btn_mas:
        pagina.lista.SetFocus()
    pagina.btn_mas.Show(visible)


def ajustar_lista(pagina) -> None:
    """La lista toma filas enteras; lo que sobra queda abajo, como aire.

    El alto libre es lo que queda del panel sin contar la lista: así no se
    queda con el alto de antes si ya no cabe.
    """
    demas = (pagina.GetSizer().CalcMin().height
             - pagina.lista.GetEffectiveMinSize().height)
    libre = pagina.GetClientSize().height - demas
    filas_enteras.ajustar(pagina.lista, libre)
    wx.Window.Layout(pagina)


def poner_error(pagina, texto) -> None:
    """Deja el error en la fila vacía de la lista y oculta Detalles."""
    pagina._lista_acciones.fijar([], vacio=texto)
    mostrar_detalles(pagina, False)


def crear_retorno(pagina):
    """Los botones de volver y de la lista entera, juntos a la izquierda.

    Van arriba de la tabla y solo ocupan lugar cuando se ven.
    """
    fila = wx.BoxSizer(wx.HORIZONTAL)
    volver = wx.Button(
        pagina, label=_("&Volver a los resultados"), name="VolverResultados")
    todo = wx.Button(
        pagina, label=_("Agregar l&ista entera"), name="AgregarListaEntera")
    for boton in (volver, todo):
        boton.Show(False)
        fila.Add(boton, 0, wx.RIGHT | wx.BOTTOM, formulario.ENTRE_BOTONES)
    return fila, volver, todo


def _unico(resultados):
    """El resultado de la fila única, o None si hay otra cantidad."""
    return resultados[0] if len(resultados) == 1 else None


def acciones_de(elegidos, hay_app, hay_musica, acciones, al_ver_contenido,
                al_agregar, al_escuchar) -> tuple:
    """Las acciones de la lista, con el rótulo y el motivo de cada una."""
    textos = buscador_acciones.textos()

    def motivo(opcion, indices):
        return buscador_acciones.motivo_de(
            opcion, elegidos(indices), hay_app, hay_musica)

    return (
        Accion("agregar", textos["agregar"], lambda: al_agregar(),
               varios=True,
               motivo_indices=lambda indices: motivo("agregar", indices)),
        Accion("escuchar", textos["escuchar"],
               lambda: al_escuchar(_unico(elegidos())),
               motivo_indices=lambda indices: motivo("escuchar", indices)),
        Accion("audio", textos["audio"],
               lambda: acciones.como_audio(elegidos()), varios=True,
               motivo_indices=lambda indices: motivo("audio", indices)),
        Accion("video", textos["video"],
               lambda: acciones.como_video(elegidos()), varios=True,
               motivo_indices=lambda indices: motivo("video", indices)),
        Accion("formato", textos["formato"],
               lambda: acciones.elegir_formato(_unico(elegidos())),
               motivo_indices=lambda indices: motivo("formato", indices)),
        Accion("app", textos["app"],
               lambda: acciones.en_app(_unico(elegidos())),
               motivo_indices=lambda indices: motivo("app", indices)),
        Accion("musica", textos["musica"],
               lambda: acciones.a_musica(_unico(elegidos())),
               motivo_indices=lambda indices: motivo("musica", indices)),
        Accion("contenido", textos["contenido"],
               lambda: al_ver_contenido(_unico(elegidos())),
               motivo_indices=lambda indices: motivo("contenido", indices)),
        Accion("copiar", textos["copiar"],
               lambda: acciones.copiar(_unico(elegidos())),
               motivo_indices=lambda indices: motivo("copiar", indices)),
        Accion("navegador", textos["navegador"],
               lambda: acciones.abrir_en_navegador(_unico(elegidos())),
               motivo_indices=lambda indices: motivo("navegador", indices)),
        Accion("sitios", textos["sitios"], lambda: acciones.ver_sitios(),
               necesita_elemento=False),
    )
