# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña Cuenta: el estado de la cuenta de Restream y sus destinos.

Deja conectar, volver a autorizar o desconectar con lo que la ventana le
inyecta. El trabajo de red lo hace la ventana, en un hilo aparte.
"""

from __future__ import annotations

from functools import partial

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.restream import resumen_cuenta
from guyrapu.ui import boton_motivo, confirmar, formulario, tema
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.preferencias_comun import mostrar_control
from guyrapu.ui.skin import filas


# Traductores: motivo de los botones de la cuenta mientras Restream espera.
_MOTIVO_ESPERANDO = N_("Esperando a Restream")


class PaginaCuenta(wx.Panel):

    def __init__(self, parent, al_conectar, al_reautorizar, al_desconectar):
        super().__init__(parent, name="PaginaCuentaRestream")
        self._al_conectar = al_conectar
        self._al_reautorizar = al_reautorizar
        self._al_desconectar = al_desconectar
        self._trabajo_en_curso = False
        self._filas = ()
        self._crear_ui()

    def _crear_ui(self):
        exterior = wx.BoxSizer(wx.VERTICAL)
        caja = wx.BoxSizer(wx.VERTICAL)
        rotulo = wx.StaticText(self, label=_("&Estado de la cuenta:"))
        self.lista = wx.ListBox(
            self, style=filas.estilo(), name=_("Estado de la cuenta"))
        nombre_accesible(self.lista, _("Estado de la cuenta"))
        filas.poner(self.lista, self._fila_dibujada, negrita=True,
                    compacta=True, columna=220)
        self._lista_acciones = ListaConAcciones(
            self.lista,
            (Accion("copiar", _("&Copiar"), self._copiar, tecla="ctrl+c"),),
            _(resumen_cuenta.TEXTO_SIN_CUENTA))
        caja.Add(rotulo, 0)
        caja.AddSpacer(4)
        caja.Add(self.lista, 1, wx.EXPAND)
        caja.AddSpacer(12)
        self._crear_botones(caja)
        exterior.Add(caja, 1, wx.EXPAND | wx.TOP | wx.BOTTOM, 12)
        self.SetSizer(exterior)

    def _crear_botones(self, caja):
        self.btn_conectar = wx.Button(
            self, label=_("Co&nectar cuenta"), name=_("Conectar cuenta"))
        self.btn_reautorizar = wx.Button(
            self, label=_("&Volver a autorizar"),
            name=_("Volver a autorizar"))
        self.btn_desconectar = wx.Button(
            self, label=_("&Desconectar"), name=_("Desconectar"))
        for boton in (self.btn_conectar, self.btn_reautorizar,
                      self.btn_desconectar):
            nombre_accesible(boton, boton.GetName())
        for boton, accion in ((self.btn_conectar, self._al_conectar),
                              (self.btn_reautorizar, self._al_reautorizar),
                              (self.btn_desconectar, self._desconectar)):
            boton.Bind(wx.EVT_BUTTON, partial(self._al_pulsar, accion))
        caja.Add(formulario.fila_de_botones(
            (self.btn_conectar, self.btn_reautorizar, self.btn_desconectar)),
            0, wx.EXPAND)

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._filas):
            return None
        fila = self._filas[indice]
        return filas.Fila(fila.nombre, fila.valor, "",
                          "warning" if fila.atencion else "")

    def _copiar(self):
        indice = self._lista_acciones.indice()
        if indice is None or not 0 <= indice < len(self._filas):
            return
        from guyrapu.ui import gui
        from guyrapu.voice import sound_player
        gui.copiar_al_portapapeles(self._filas[indice].texto)
        sound_player.reproducir("copiar")
        anunciar(_("Línea copiada"))

    def mostrar(self, conectada, nombre, destinos, perfiles, youtube="",
                errores=()):
        self._filas = resumen_cuenta.filas(
            conectada, nombre, destinos, perfiles, youtube, errores)
        if self._filas:
            self._lista_acciones.poner_al_dia(
                [fila.nombre for fila in self._filas],
                [fila.texto for fila in self._filas])
        else:
            self._lista_acciones.fijar(
                [], vacio=_(resumen_cuenta.TEXTO_SIN_CUENTA))
        if conectada:
            tema.boton_secundario(self.btn_conectar)
        else:
            tema.boton_principal(self.btn_conectar)
        mostrar_control(self.btn_conectar, not conectada, self)
        mostrar_control(self.btn_reautorizar, conectada, self)
        mostrar_control(self.btn_desconectar, conectada, self)
        self.Layout()

    def fijar_trabajo_en_curso(self, trabajo_en_curso):
        self._trabajo_en_curso = trabajo_en_curso
        motivo = _(_MOTIVO_ESPERANDO) if trabajo_en_curso else ""
        boton_motivo.poner(self.btn_conectar, _("Co&nectar cuenta"), motivo)
        boton_motivo.poner(
            self.btn_reautorizar, _("&Volver a autorizar"), motivo)
        boton_motivo.poner(self.btn_desconectar, _("&Desconectar"), motivo)

    def _al_pulsar(self, accion, _evento):
        if self._trabajo_en_curso:
            anunciar(f"{_(_MOTIVO_ESPERANDO)}.")
            return
        accion()

    def _desconectar(self):
        if not confirmar.preguntar(
                self,
                _("¿Desconectar la cuenta de Restream? Para volver a usarla "
                  "hay que iniciar sesión otra vez en el navegador."),
                _("Desconectar cuenta"), _("&Desconectar"), _("&Cancelar"),
                predeterminado_si=False):
            return
        self._al_desconectar()
