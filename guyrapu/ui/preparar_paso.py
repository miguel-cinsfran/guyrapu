# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Base común de los pasos del Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import _
from guyrapu.ui import filas_ajuste, formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta


def acomodar(encabezado, cuerpo, pie, margen):
    """Las tres partes de la ventana, con la barra del paso en el margen.

    El paso guarda siempre el lugar de su barra: dentro de la columna, sus
    controles quedarían más angostos que el título y los botones."""
    barra = min(margen, wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X))
    centro = wx.BoxSizer(wx.HORIZONTAL)
    centro.Add(cuerpo, 1, wx.EXPAND)
    centro.AddSpacer(margen - barra)
    marco = wx.BoxSizer(wx.VERTICAL)
    marco.Add(encabezado, 0, wx.EXPAND | wx.LEFT | wx.TOP | wx.RIGHT, margen)
    marco.AddSpacer(formulario.CONTROL_A_ETIQUETA)
    marco.Add(centro, 1, wx.EXPAND | wx.LEFT, margen)
    marco.Add(pie, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, margen)
    return marco


def _mostrar_entero(panel, evento):
    """Baja lo que falta para ver entero el control con el foco."""
    evento.Skip()
    abajo = panel.ClientToScreen((0, 0)).y + panel.GetClientSize().height
    rect = evento.GetWindow().GetScreenRect()
    falta = rect.y + rect.height - abajo
    if falta > 0:
        unidad = panel.GetScrollPixelsPerUnit()[1]
        # wx redondea hacia abajo y deja cortado el último renglón.
        panel.Scroll(0, panel.GetViewStart()[1] + -(-falta // unidad))


class Paso:
    """Lo que un paso le ofrece a la ventana del asistente."""

    id = ""
    nombre = ""
    titulo = ""
    frase = ""
    nombre_panel = "Paso"
    a_medida = False

    @classmethod
    def corresponde(cls, contexto) -> bool:
        return True

    def __init__(self, contexto):
        self._contexto = contexto
        self.nombre = _(self.nombre)
        self.titulo = _(self.titulo)
        self.frase = _(self.frase)
        self.panel = None

    @property
    def contexto(self):
        return self._contexto

    @property
    def frame(self):
        return self._contexto.frame

    def leer(self, seccion: str, clave: str):
        from guyrapu.ui import gui_aplicar_preferencias

        entrada = catalogo_ajustes.ajuste(seccion, clave)
        return gui_aplicar_preferencias.leer_ajuste(self.frame, entrada)

    def boton(self, etiqueta: str, manejador) -> wx.Button:
        boton = wx.Button(self.panel, label=etiqueta,
                          name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(boton, boton.GetName())
        boton.Bind(wx.EVT_BUTTON, manejador)
        return boton

    def tarjeta_con_nota(self, sizer, control, nota, titulo=""):
        """Agrega una tarjeta de opciones con su nota y un título opcional."""
        if titulo:
            seccion = wx.BoxSizer(wx.VERTICAL)
            interior = formulario.agregar_seccion(
                seccion, self.panel, _(titulo))
            formulario.agregar_bloque(interior, control)
            sizer.Add(seccion, 0, wx.EXPAND | wx.TOP,
                      self.panel.FromDIP(formulario.ANTES_DE_TITULO))
        else:
            formulario.agregar_bloque(sizer, control)
        sizer.Add(nota, 0, wx.EXPAND | wx.TOP,
                  self.panel.FromDIP(formulario.ENTRE_CASILLAS))

    def construir(self, padre):
        # Solo vertical: el ancho lo fija la ventana y el foco desplaza hasta
        # el control, como en las páginas de Preferencias.
        self.panel = wx.ScrolledWindow(
            padre, name=self.nombre_panel,
            style=wx.TAB_TRAVERSAL | wx.VSCROLL)
        self.panel.SetScrollRate(0, 20)
        self.panel.Bind(wx.EVT_CHILD_FOCUS,
                        lambda evento: _mostrar_entero(self.panel, evento))
        self.panel.ShowScrollbars(wx.SHOW_SB_NEVER, wx.SHOW_SB_DEFAULT)
        filas_ajuste.declarar(self.panel, margen=0, ancho_rotulo=150)
        vs = wx.BoxSizer(wx.VERTICAL)
        self._armar(vs)
        formulario.armar_pagina(self.panel, vs)
        return self.panel

    def _armar(self, vs):
        raise NotImplementedError

    def refrescar(self) -> None:
        pass

    def cortar(self) -> None:
        """Detiene lo que el paso tenga sonando o midiendo."""

    def primer_control(self):
        if self.panel is None:
            return None
        for hijo in self.panel.GetChildren():
            if hijo.AcceptsFocusFromKeyboard():
                return hijo
        return None

    def guardar(self) -> bool:
        return True

    def omitido_cuenta(self) -> bool:
        return True
