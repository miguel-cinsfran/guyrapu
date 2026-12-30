# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo común de una página de Interacción: lista, botones y foco.

Cada página declara qué muestra y cómo se llama su lista; el armado, los
botones y el foco salen de acá.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import botonera
from guyrapu.ui import pagina_de_lista
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.lista_acciones import ListaConAcciones
from guyrapu.ui.preferencias_comun import fila_label
from guyrapu.ui.skin import filas


class PanelDeLista(wx.Panel):
    """Una página con rótulo, lista con acciones y fila de botones."""

    NOMBRE_PANEL = ""
    ROTULO = ""
    NOMBRE_LISTA = ""
    NOMBRE_ACCESIBLE = ""
    VACIO = ""
    BOTONES = ()
    BORDE_SUPERIOR_LISTA = True

    def __init__(self, padre):
        super().__init__(padre, name=self.NOMBRE_PANEL)

    def _armar_acciones(self):
        raise NotImplementedError

    def _textos(self):
        raise NotImplementedError

    def _fila_dibujada(self, _indice):
        raise NotImplementedError

    def crear_controles(self):
        vs = wx.BoxSizer(wx.VERTICAL)
        self._antes_de_lista(vs)
        rotulo = fila_label(self, _(self.ROTULO))
        self.lista = wx.ListBox(
            self, style=filas.estilo(), name=self.NOMBRE_LISTA)
        nombre_accesible(self.lista, _(self.NOMBRE_ACCESIBLE))
        self._acciones = self._armar_acciones()
        self.lista_acciones = ListaConAcciones(
            self.lista, self._acciones, _(self.VACIO))
        filas.poner(self.lista, self._fila_dibujada, negrita=True)
        self.lista_acciones.fijar(self._textos())
        pagina_de_lista.agregar_lista(
            vs, rotulo, self.lista,
            borde_superior=self.BORDE_SUPERIOR_LISTA)
        self._despues_de_lista(vs)
        pagina_de_lista.agregar_botones(vs, self._fila_de_botones())
        self.SetSizer(vs)
        self.lista.SetFocus()

    def _antes_de_lista(self, _sizer):
        pass

    def _despues_de_lista(self, _sizer):
        pass

    def _fila_de_botones(self):
        return botonera.armar_pagina(
            self, self._acciones, self.lista_acciones, self.BOTONES)

    def fijar(self, indice=-1):
        self.lista_acciones.fijar(self._textos(), indice)
        self.lista.SetFocus()

    def elegido(self):
        return self.lista_acciones.indice()

