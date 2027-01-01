# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña Destinos: los canales de la cuenta de Restream.

Muestra los destinos con su plataforma y si están activos. Las acciones de
la fila viven en su menú contextual, como en la pestaña Escena del Panel de
OBS: activar, cambiar el título, abrir o copiar el enlace y eliminar. Los
botones son los que no dependen de la fila: agregar un destino y actualizar.
"""

from __future__ import annotations

import webbrowser
from types import SimpleNamespace

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import (
    boton_motivo, confirmar, fila_del_mouse, fila_restream, formulario,
    menu_de_fila, restream_menus, tema)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.lista_acciones import ListaConVacio
from guyrapu.ui.preferencias_comun import mostrar_control
from guyrapu.ui.skin import filas

# Traductores: fila sin cuenta de Restream; «Conectar cuenta» es el botón.
SIN_CUENTA = N_(
    "No hay cuenta de Restream. Aquí aparecen los canales conectados a tu "
    "cuenta. Usa Conectar cuenta para verlos.")
# Traductores: fila sin destinos; «Agregar destino…» es el botón de la página.
VACIO = N_(
    "No hay destinos. Aquí aparecen los canales de tu cuenta de Restream. "
    "Usa Agregar destino… para agregar uno.")
# Traductores: motivo del botón de conectar mientras Restream espera.
_MOTIVO_ESPERANDO = N_("Esperando a Restream")

# Página donde Restream agrega los canales de la cuenta.
URL_DESTINOS = "https://app.restream.io/channels"
abrir_navegador = webbrowser.open


def texto_de_destino(canal) -> str:
    if canal.activo:
        return canal.texto
    return _("{destino}, desactivado").format(destino=canal.texto)


class PaginaDestinos(wx.Panel):

    def __init__(self, parent, al_agregar, al_eliminar, al_actualizar,
                 al_activar=None, al_cambiar_titulo=None,
                 al_agregar_manual=None, al_abrir=None, al_copiar=None,
                 esta_conectada=None, al_conectar=None):
        super().__init__(parent, name="PaginaDestinosRestream")
        self._al_agregar = al_agregar
        self._al_eliminar = al_eliminar
        self._al_actualizar = al_actualizar
        self._al_activar = al_activar or (lambda: None)
        self._al_cambiar_titulo = al_cambiar_titulo or (lambda: None)
        self._al_agregar_manual = al_agregar_manual or (lambda: None)
        self._al_abrir = al_abrir or (lambda: None)
        self._al_copiar = al_copiar or (lambda: None)
        self._esta_conectada = esta_conectada
        self._al_conectar = al_conectar or (lambda: None)
        self._trabajo_en_curso = False
        self.destinos = []
        self.leidos = False
        self._crear_ui()
        self.actualizar_cuenta()

    def _crear_ui(self):
        vs = wx.BoxSizer(wx.VERTICAL)
        self._crear_lista(vs)
        self._crear_botones(vs)
        self.SetSizer(vs)

    def _crear_lista(self, vs):
        self.lista = wx.ListBox(
            self, style=filas.estilo(), name=_("Destinos"))
        nombre_accesible(self.lista, _("Destinos"))
        filas.poner(self.lista, self._fila_dibujada, negrita=True)
        self.lista_vacia = ListaConVacio(self.lista, self._texto_vacio())
        self.lista_vacia.fijar([])
        self.lista.Bind(wx.EVT_KEY_DOWN, self._al_tecla)
        self.lista.Bind(wx.EVT_CONTEXT_MENU, self._menu_contextual)
        self.lista.Bind(wx.EVT_LISTBOX, self._al_elegir_destino)
        vs.Add(self.lista, 1, wx.EXPAND | wx.TOP, 8)

    def _crear_botones(self, vs):
        self.btn_agregar = wx.Button(
            self, label=_("&Agregar destino…"), name=_("Agregar destino"))
        self.btn_actualizar = wx.Button(
            self, label=_("A&ctualizar"), name=_("Actualizar"))
        self.btn_conectar = wx.Button(
            self, label=_("Co&nectar cuenta"), name=_("Conectar cuenta"))
        for boton in (self.btn_agregar, self.btn_actualizar,
                      self.btn_conectar):
            nombre_accesible(boton, boton.GetName())
        tema.boton_principal(self.btn_agregar)
        tema.boton_principal(self.btn_conectar)
        self.btn_agregar.Bind(wx.EVT_BUTTON, self._abrir_menu_agregar)
        self.btn_actualizar.Bind(
            wx.EVT_BUTTON, lambda evento: self._al_actualizar())
        self.btn_conectar.Bind(wx.EVT_BUTTON, self._al_pulsar_conectar)
        vs.AddSpacer(12)
        vs.Add(formulario.fila_de_botones(
            (self.btn_agregar, self.btn_actualizar, self.btn_conectar)),
            0, wx.BOTTOM, 10)

    def actualizar_cuenta(self):
        conectada = self._conectada()
        mostrar_control(self.btn_conectar, not conectada, self.lista)
        mostrar_control(self.btn_agregar, conectada, self.lista)
        mostrar_control(self.btn_actualizar, conectada, self.lista)
        if not conectada:
            self.destinos = []
        if not self.destinos:
            self.lista_vacia.fijar([], vacio=self._texto_vacio())

    def fijar_trabajo_en_curso(self, trabajo_en_curso):
        self._trabajo_en_curso = bool(trabajo_en_curso)
        motivo = _(_MOTIVO_ESPERANDO) if trabajo_en_curso else ""
        boton_motivo.poner(
            self.btn_conectar, _("Co&nectar cuenta"), motivo)

    def _al_pulsar_conectar(self, _evento):
        if self._trabajo_en_curso:
            anunciar(f"{_(_MOTIVO_ESPERANDO)}.")
            return
        self._al_conectar()

    def mostrar(self, destinos, elegido=None):
        self.destinos = list(destinos)
        self.leidos = True
        seleccion = self.lista.GetSelection()
        if elegido is not None:
            seleccion = next(
                (indice for indice, canal in enumerate(self.destinos)
                 if canal.id == elegido), seleccion)
        if not 0 <= seleccion < len(self.destinos):
            seleccion = None
        self.lista_vacia.fijar(
            [texto_de_destino(canal) for canal in self.destinos], seleccion,
            vacio=self._texto_vacio())

    def seleccionado(self):
        indice = self.lista.GetSelection()
        if 0 <= indice < len(self.destinos):
            return self.destinos[indice]
        return None

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self.destinos):
            return None
        return fila_restream.destino(self.destinos[indice])

    def _al_elegir_destino(self, evento):
        evento.Skip()

    def _texto_vacio(self):
        if not self._conectada():
            return _(SIN_CUENTA)
        return _(VACIO)

    def _conectada(self):
        if self._esta_conectada is None:
            return True
        try:
            return bool(self._esta_conectada())
        except Exception:
            return False

    def _activar(self):
        self._al_activar()

    def _cambiar_titulo(self):
        self._al_cambiar_titulo()

    def _agregar_manual(self):
        self._al_agregar_manual()

    def _abrir_enlace(self):
        self._al_abrir()

    def _copiar_enlace(self):
        self._al_copiar()

    def pregunta(self, destino):
        return _("¿Eliminar {destino} de la cuenta de Restream? Los perfiles "
                 "de Restream que lo usan dejan de transmitir ahí.").format(
                     destino=destino)

    def confirmar(self, destino):
        return confirmar.preguntar(
            self, self.pregunta(destino), _("Eliminar destino"),
            _("&Eliminar"), _("&Cancelar"), predeterminado_si=False,
            peligro=True)

    def _agregar(self):
        abrir_navegador(URL_DESTINOS)
        self._al_agregar()

    def _abrir_menu_agregar(self, evento):
        menu = restream_menus.menu_agregar(self._agregar,
                                           self._agregar_manual)
        menu_de_fila.abrir_en_boton(self.btn_agregar, menu)
        menu.Destroy()

    def _menu_contextual(self, evento):
        fila_del_mouse.preparar(self.lista, evento)
        destino = self.seleccionado()
        if destino is None:
            anunciar(_("Sin selección"))
            return
        acciones = SimpleNamespace(
            activar=lambda _marcado: self._activar(),
            cambiar_titulo=self._cambiar_titulo,
            abrir=self._abrir_enlace,
            copiar=self._copiar_enlace,
            eliminar=self._al_eliminar)
        menu = restream_menus.menu_destino(destino, acciones)
        menu_de_fila.abrir_en_lista(self.lista, menu, evento)
        menu.Destroy()

    def _al_tecla(self, evento):
        tecla = evento.GetKeyCode()
        if tecla == wx.WXK_SPACE:
            self._activar()
        elif tecla == wx.WXK_DELETE:
            self._al_eliminar()
        elif tecla == wx.WXK_F5:
            self._al_actualizar()
        elif (tecla == wx.WXK_WINDOWS_MENU
              or (tecla == wx.WXK_F10 and evento.ShiftDown())):
            self._menu_contextual(evento)
        else:
            evento.Skip()
