# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Estado (F2) del diálogo de Preferencias.

Dueña de sus controles. El diálogo la construye por composición y lee su
lista de casillas para guardarla aparte de la tabla de opciones simples.
"""

from __future__ import annotations

import wx

from guyrapu.capture import estado_sesion
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.lista_acciones import ListaConAcciones
from guyrapu.ui.preferencias_comun import ANCHO_NOTA, crear_panel
from guyrapu.ui.tema import _T, _pintar

# Traductores: fila de la lista de estado sin componentes que mostrar.
VACIO = N_(
    "No hay nada que F2 pueda decir. Los componentes se cargan al abrir "
    "Preferencias.")


class PaginaEstado:
    """Una lista con casillas por componente del anuncio de estado (tecla F2)."""

    def __init__(self, config):
        self._config = config
        self._lista = None
        self._pieza = None

    def construir(self, parent):
        p = crear_panel(parent, "PagEstado")
        vs = wx.BoxSizer(wx.VERTICAL)

        nota = wx.StaticText(p, name="NotaEstado", label=_(
            "Elige qué dice la tecla F2 (estado de sesión). Marca lo que quieras "
            "oír; por defecto, los datos del vídeo y del chat. El orden en que se "
            "dice es fijo."))
        nota.SetForegroundColour(_T.dim)
        nota.Wrap(ANCHO_NOTA)
        formulario.agregar_fila(vs, None, nota, expandir=False)

        rotulo = wx.StaticText(p, label=_("&Lo que dice F2:"))
        rotulo.SetForegroundColour(_T.text)

        self._lista = wx.ListCtrl(
            p, style=wx.LC_REPORT | wx.LC_SINGLE_SEL,
            name=_("Lo que dice F2"))
        _pintar(self._lista, _T.field, _T.text)
        # Traductores: nombre accesible de la lista de lo que dice F2.
        nombre_accesible(self._lista, _("Lo que dice F2"))
        # Traductores: columna con lo que dice cada componente de F2.
        self._lista.InsertColumn(0, _("Lo que dice F2"))
        self._lista.EnableCheckBoxes(True)
        self._lista.Bind(wx.EVT_SIZE, self._on_tamanio_lista)
        self._pieza = ListaConAcciones(self._lista, (), _(VACIO))
        formulario.agregar_lista(vs, rotulo, self._lista)
        self._cargar_filas()

        formulario.armar_pagina(p, vs)
        return p

    def _cargar_filas(self):
        activos = self._config.get("estado_toggles") or estado_sesion.ACTIVOS_DEFECTO
        filas = [estado_sesion.etiqueta(componente)
                 for componente in estado_sesion.COMPONENTES]
        marcadas = [indice for indice, componente
                    in enumerate(estado_sesion.COMPONENTES)
                    if componente in activos]
        self._pieza.fijar(filas, marcadas=marcadas)

    def _on_tamanio_lista(self, event):
        # La única columna ocupa el ancho de la lista: sin franja vacía a la
        # derecha cuando la ventana se agranda.
        self._lista.SetColumnWidth(0, self._lista.GetClientSize().width)
        event.Skip()

    def guardar(self, fijar, en_memoria):
        activos = set()
        for indice, componente in enumerate(estado_sesion.COMPONENTES):
            on = self._lista.IsItemChecked(indice)
            fijar("estado", componente, "true" if on else "false")
            if on:
                activos.add(componente)
        en_memoria["estado_toggles"] = activos
