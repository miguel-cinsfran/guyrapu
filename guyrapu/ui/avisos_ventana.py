# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana Avisos recientes: los últimos avisos con su hora y su texto completo.

Se abre como cuadro desde el menú Herramientas y se actualiza sola si llega otro aviso
mientras está abierta, sin mover la fila elegida ni el foco.
"""

from __future__ import annotations

import wx

from guyrapu.core import avisos_recientes
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, paleta, tecla_escape
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.skin import filas

TITULO = N_("Avisos recientes")
TEXTO_COMPLETO = N_("Texto completo:")
# Traductores: línea de la lista de avisos recientes cuando está vacía.
VACIO = N_(
    "No hay avisos. Aquí aparecen los avisos de Guyrapu desde que se abrió, "
    "para volver a leerlos.")
COPIAR = N_("&Copiar")
CERRAR = N_("C&errar")
AVISO_COPIADO = N_("Aviso copiado")
PREFIJO_ERROR = N_("Error: ")
# Traductores: fila de avisos recientes; {texto} es el aviso y {hora} su hora.
FILA = N_("{texto}, {hora}")

_ABIERTA = None


def abrir(parent) -> None:
    """Abre Avisos recientes como cuadro; si ya está abierto, lo trae al frente."""
    global _ABIERTA
    if _ABIERTA is not None and _ABIERTA:
        _ABIERTA.Raise()
        return
    dialogo = VentanaAvisos(parent)
    try:
        dialogo.ShowModal()
    finally:
        dialogo.Destroy()
        if _ABIERTA is dialogo:
            _ABIERTA = None


def refrescar() -> None:
    """Pone al día la ventana abierta, sin tocar la fila elegida ni el foco."""
    if _ABIERTA is None:
        return
    try:
        if _ABIERTA:
            _ABIERTA.recargar()
    except RuntimeError:
        pass


def _principal(aviso) -> str:
    if aviso.error:
        return _(PREFIJO_ERROR) + aviso.texto
    return aviso.texto


def texto_fila(aviso) -> str:
    """La fila accesible: texto, prefijo de error y hora."""
    return _(FILA).format(texto=_principal(aviso), hora=aviso.hora)


class VentanaAvisos(wx.Dialog):
    """Los últimos avisos, su texto completo y los botones Copiar y Cerrar."""

    def __init__(self, parent):
        global _ABIERTA
        super().__init__(
            parent, title=_(TITULO),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="VentanaAvisos")
        self._avisos = []
        self._crear_controles()
        self._recargar(inicial=True)
        self.SetEscapeId(wx.ID_CANCEL)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        paleta.pintar_ventana(self)
        tamano = self.FromDIP((640, 480))
        self.SetMinSize(tamano)
        self.SetSize(tamano)
        self.Centre()
        _ABIERTA = self
        self._lista.SetFocus()

    def _crear_controles(self):
        panel = wx.Panel(self, name="PanelAvisos")
        self._panel = panel
        vs = wx.BoxSizer(wx.VERTICAL)
        self._lista = wx.ListBox(
            panel, style=filas.estilo(), name="ListaAvisos")
        nombre_accesible(self._lista, _(TITULO))
        filas.poner(self._lista, self._fila, negrita=True)
        self._acciones = (
            Accion("copiar", _(COPIAR), self._copiar, tecla="intro"),
        )
        self._lista_acciones = ListaConAcciones(
            self._lista, self._acciones, _(VACIO))
        self._lista.Bind(wx.EVT_LISTBOX, self._al_elegir)
        self._lista.Bind(wx.EVT_KEY_DOWN, self._al_tecla_lista)
        vs.Add(self._lista, 1, wx.EXPAND)
        rotulo = wx.StaticText(panel, label=_(TEXTO_COMPLETO))
        self.txt_completo = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL,
            name=_("Texto completo"))
        nombre_accesible(self.txt_completo, _("Texto completo"))
        dc = wx.ClientDC(self.txt_completo)
        dc.SetFont(self.txt_completo.GetFont())
        self.txt_completo.SetMinSize(
            (-1, 3 * dc.GetCharHeight() + formulario.ENTRE_BOTONES))
        formulario.agregar_fila(vs, rotulo, self.txt_completo)
        self._btn_copiar = wx.Button(
            panel, label=_(COPIAR), name=_("Copiar"))
        self._btn_cerrar = wx.Button(
            panel, wx.ID_CANCEL, _(CERRAR), name=_("Cerrar"))
        self._btn_copiar.Bind(
            wx.EVT_BUTTON,
            lambda _evento: self._lista_acciones.ejecutar("copiar"))
        self._btn_cerrar.Bind(wx.EVT_BUTTON, lambda _evento: self._cerrar())
        formulario.agregar_pie(vs, [self._btn_copiar, self._btn_cerrar])
        formulario.armar_pagina(panel, vs)

    def _fila(self, indice):
        if not 0 <= indice < len(self._avisos):
            return None
        aviso = self._avisos[indice]
        return filas.Fila(
            _principal(aviso), "", aviso.hora,
            "warning" if aviso.error else "",
            "error" if aviso.error else "")

    def recargar(self) -> None:
        """Relee los avisos sin mover la fila elegida ni el foco."""
        self._recargar()

    def _recargar(self, inicial=False) -> None:
        elegido = None if inicial else self._lista_acciones.indice()
        anterior = (self._avisos[elegido]
                    if elegido is not None
                    and 0 <= elegido < len(self._avisos) else None)
        nuevos = avisos_recientes.recientes()
        self._avisos = nuevos
        indice = self._indice_de(anterior, nuevos)
        self._lista_acciones.fijar(
            [texto_fila(aviso) for aviso in nuevos], elegido=indice)
        self._actualizar_texto()

    @staticmethod
    def _indice_de(anterior, nuevos) -> int:
        if anterior is None:
            return 0
        for indice, aviso in enumerate(nuevos):
            if aviso is anterior:
                return indice
        for indice, aviso in enumerate(nuevos):
            if aviso.texto == anterior.texto:
                return indice
        return 0

    def _elegido(self):
        indice = self._lista_acciones.indice()
        if indice is None or not 0 <= indice < len(self._avisos):
            return None
        return self._avisos[indice]

    def _actualizar_texto(self) -> None:
        aviso = self._elegido()
        valor = aviso.texto if aviso is not None else ""
        if self.txt_completo.GetValue() != valor:
            self.txt_completo.ChangeValue(valor)

    def _al_elegir(self, evento) -> None:
        self._actualizar_texto()
        evento.Skip()

    def _copiar(self) -> None:
        aviso = self._elegido()
        if aviso is None:
            return
        from guyrapu.ui import gui
        gui.copiar_al_portapapeles(aviso.texto)
        anunciar(_(AVISO_COPIADO), a_la_vista=False)

    @staticmethod
    def _es_copiar(evento) -> bool:
        return (evento.GetKeyCode() in (ord("C"), ord("c"))
                and evento.ControlDown()
                and not evento.AltDown()
                and not evento.ShiftDown())

    def _al_tecla_lista(self, evento) -> None:
        if self._es_copiar(evento):
            self._lista_acciones.ejecutar("copiar")
            return
        evento.Skip()

    def _al_tecla(self, evento) -> None:
        if self._es_copiar(evento):
            self._lista_acciones.ejecutar("copiar")
            return
        if tecla_escape.es_escape(evento.GetKeyCode()):
            self._cerrar()
            return
        evento.Skip()

    def _cerrar(self) -> None:
        global _ABIERTA
        if _ABIERTA is self:
            _ABIERTA = None
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Destroy()

    def _al_destruir(self, evento) -> None:
        global _ABIERTA
        if evento.GetEventObject() is self and _ABIERTA is self:
            _ABIERTA = None
        evento.Skip()
