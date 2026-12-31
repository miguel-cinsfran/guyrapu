# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro para buscar una opción de Preferencias.

El filtro y el diálogo viven acá; abrir la página elegida y mover el foco
es de `preferencias_ir_a`.
"""

from __future__ import annotations

import wx

from guyrapu.core.busqueda_opciones import buscar
from guyrapu.core.idioma import N_, _
from guyrapu.ui import (ayuda_manual, formulario, paleta, preferencias_ir_a,
                        tecla_escape, temporizador, tema)
from guyrapu.ui.accesibilidad import anunciar, entregar_intro, nombre_accesible
from guyrapu.ui.lista_acciones import ListaConVacio
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta

# Traductores: título del cuadro que busca opciones en Preferencias.
TITULO = N_("Buscar una opción")
# Traductores: fila sin texto escrito; «Buscar una opción» es el campo.
TEXTO_ESCRIBE = N_(
    "No hay opciones. Aquí aparecen las opciones de Preferencias que "
    "coinciden con lo que escribas. Escribe un texto en Buscar una opción "
    "para verlas.")
# Traductores: fila sin coincidencias; {texto} es lo escrito en el campo.
TEXTO_SIN_COINCIDENCIAS = N_(
    "No hay opciones con «{texto}». Aquí aparecen las opciones de "
    "Preferencias que coinciden con tu búsqueda. Prueba con otro texto en "
    "Buscar una opción.")
TEXTO_NINGUNO = N_("Ninguna opción coincide")
TEXTO_UNO = N_("1 opción coincide")
TEXTO_VARIOS = N_("{n} opciones coinciden")


def texto_coincidencias(cantidad: int) -> str:
    """Cuántas opciones coinciden, para anunciar después de teclear."""
    cantidad = max(0, int(cantidad))
    if cantidad == 0:
        return _(TEXTO_NINGUNO)
    if cantidad == 1:
        return _(TEXTO_UNO)
    return _(TEXTO_VARIOS).format(n=cantidad)


class CuadroBuscarOpciones(wx.Dialog):
    """Campo de búsqueda, resultados y botones Ir a la opción y Cancelar."""

    def __init__(self, parent, entradas_busqueda=None):
        super().__init__(parent, title=_(TITULO),
                         name="BuscarOpcionPreferencias")
        self.SetSize((self.FromDIP(560), self.FromDIP(460)))
        self._entradas = list(
            entradas_busqueda if entradas_busqueda is not None
            else preferencias_ir_a.entradas())
        self._resultados = []
        self._temporizador = None
        self.elegida = None
        self._crear_controles()
        self._filtrar()
        self.txt_buscar.SetFocus()
        self.Centre()
        paleta.pintar_ventana(self)
        ayuda_manual.enlazar(self, "preferencias")

    def _crear_controles(self):
        panel = wx.Panel(self, name="PanelBuscarOpciones")
        self._panel = panel
        vs = wx.BoxSizer(wx.VERTICAL)

        rotulo_buscar = wx.StaticText(panel, label=_("&Buscar una opción:"))
        self.txt_buscar = wx.TextCtrl(
            panel, style=wx.TE_PROCESS_ENTER, name=_("Buscar una opción"))
        nombre_accesible(self.txt_buscar, _("Buscar una opción"))
        formulario.agregar_fila(vs, rotulo_buscar, self.txt_buscar)

        rotulo_resultados = wx.StaticText(panel, label=_("&Resultados:"))
        self.lb_resultados = wx.ListBox(
            panel, style=wx.LB_SINGLE | wx.LB_HSCROLL, name=_("Resultados"))
        nombre_accesible(self.lb_resultados, _("Resultados"))
        self.lista_vacia = ListaConVacio(
            self.lb_resultados, _(TEXTO_ESCRIBE))
        formulario.agregar_lista(vs, rotulo_resultados, self.lb_resultados)

        fila = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_ir = wx.Button(
            panel, wx.ID_OK, _("&Ir a la opción"),
            name=nombre_de_etiqueta(_("&Ir a la opción")))
        self.btn_cancelar = wx.Button(
            panel, wx.ID_CANCEL, _("&Cancelar"),
            name=nombre_de_etiqueta(_("&Cancelar")))
        tema.boton_principal(self.btn_ir)
        self.btn_ir.SetDefault()
        fila.Add(self.btn_ir, 0, wx.RIGHT, formulario.ENTRE_BOTONES)
        fila.Add(self.btn_cancelar, 0)
        vs.Add(fila, 0, wx.ALIGN_RIGHT | wx.TOP, formulario.ENTRE_BOTONES)
        exterior = wx.BoxSizer(wx.VERTICAL)
        exterior.Add(vs, 1, wx.EXPAND | wx.ALL, formulario.ENTRE_CASILLAS)
        panel.SetSizer(exterior)
        self._conectar()

    def _conectar(self):
        self.txt_buscar.Bind(wx.EVT_TEXT, self._al_escribir)
        self.txt_buscar.Bind(wx.EVT_TEXT_ENTER, self._al_enter_campo)
        self.txt_buscar.Bind(wx.EVT_KEY_DOWN, self._tecla_campo)
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla_dialogo)
        self.btn_ir.Bind(wx.EVT_BUTTON, lambda _evento: self._elegir())
        self.btn_cancelar.Bind(wx.EVT_BUTTON, lambda _evento: self._cerrar())
        entregar_intro(self.lb_resultados, self._elegir)

    @staticmethod
    def _texto_resultado(entrada) -> str:
        if entrada.destino and entrada.destino[0] == "categoria":
            return entrada.nombre
        return f"{entrada.nombre}, {entrada.categoria}"

    def _filtrar(self):
        texto = self.txt_buscar.GetValue()
        self._resultados = buscar(self._entradas, texto)
        if texto.strip():
            vacio = _(TEXTO_SIN_COINCIDENCIAS).format(texto=texto.strip())
        else:
            vacio = _(TEXTO_ESCRIBE)
        self.lista_vacia.fijar(
            [self._texto_resultado(entrada) for entrada in self._resultados],
            vacio=vacio)

    def _al_escribir(self, evento):
        self._filtrar()
        self._cancelar_temporizador()
        self._temporizador = temporizador.una_vez(
            self, 700, self._avisar_coincidencias)
        evento.Skip()

    def _avisar_coincidencias(self):
        if self.txt_buscar.GetValue().strip():
            anunciar(texto_coincidencias(len(self._resultados)),
                     a_la_vista=False)

    def _tecla_campo(self, evento):
        if (evento.GetKeyCode() == wx.WXK_DOWN
                and not evento.ControlDown() and not evento.AltDown()):
            self.lb_resultados.SetFocus()
            return
        evento.Skip()

    def _al_enter_campo(self, _evento):
        if not self._resultados:
            anunciar(_(TEXTO_NINGUNO), a_la_vista=False)
            return
        self.lb_resultados.SetSelection(0)
        self._elegir()

    def _tecla_dialogo(self, evento):
        if tecla_escape.es_escape(evento.GetKeyCode()):
            self._cerrar()
            return
        evento.Skip()

    def _elegir(self, _evento=None):
        indice = self.lista_vacia.indice()
        if indice is None:
            anunciar(_(TEXTO_NINGUNO), a_la_vista=False)
            return
        self.elegida = self._resultados[indice]
        self._cancelar_temporizador()
        self.EndModal(wx.ID_OK)

    def _cerrar(self):
        self._cancelar_temporizador()
        self.EndModal(wx.ID_CANCEL)

    def _cancelar_temporizador(self):
        if self._temporizador is not None:
            self._temporizador.Stop()
            self._temporizador = None


def _en_dialogo(dialogo, ventana) -> bool:
    while ventana is not None:
        if ventana is dialogo:
            return True
        ventana = ventana.GetParent()
    return False


def abrir(dialogo) -> None:
    """Abre el cuadro de búsqueda y lleva el foco a la opción elegida."""
    foco_previo = wx.Window.FindFocus()
    if not _en_dialogo(dialogo, foco_previo):
        foco_previo = dialogo.lista_categorias
    cuadro = CuadroBuscarOpciones(dialogo)
    try:
        respuesta = cuadro.ShowModal()
        elegida = cuadro.elegida if respuesta == wx.ID_OK else None
    finally:
        cuadro.Destroy()
    if elegida is not None:
        preferencias_ir_a.ir_a(dialogo, elegida)
    elif foco_previo:
        foco_previo.SetFocus()
