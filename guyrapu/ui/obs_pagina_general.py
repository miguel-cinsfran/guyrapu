# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña General del panel de OBS: el estado completo de OBS."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.obs import estado_panel
from guyrapu.ui import boton_motivo, tema
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.preferencias_comun import boton, nombre_de_etiqueta
from guyrapu.ui.skin import filas

TEXTO_SIN_CONEXION = estado_panel.TEXTO_SIN_CONEXION


class PaginaGeneral(wx.Panel):

    def __init__(self, parent, al_actualizar, al_mostrar, al_cerrar,
                 al_probar_equipo, al_probar_conexion):
        super().__init__(parent, name="PaginaGeneral")
        self._al_actualizar = al_actualizar
        self._al_mostrar = al_mostrar
        self._al_cerrar = al_cerrar
        self._al_probar_equipo = al_probar_equipo
        self._al_probar_conexion = al_probar_conexion
        self._filas = ()
        self._texto_vacio = _(estado_panel.TEXTO_SIN_CONEXION)
        self._crear_controles()
        self._enlazar_eventos()
        self.acciones = (self.lista, self.btn_actualizar,
                         self.btn_mostrar, self.btn_cerrar,
                         self.btn_probar_equipo, self.btn_probar_conexion)

    def _crear_controles(self):
        exterior = wx.BoxSizer(wx.VERTICAL)
        caja = wx.BoxSizer(wx.VERTICAL)
        rotulo = wx.StaticText(self, label=_("&Estado:"))
        self.lista = wx.ListBox(
            self, style=filas.estilo(), name=_("Estado"))
        nombre_accesible(self.lista, _("Estado"))
        filas.poner(self.lista, self._fila_dibujada, negrita=True,
                    compacta=True)
        self._crear_lista_acciones()
        caja.Add(rotulo, 0)
        caja.AddSpacer(4)
        caja.Add(self.lista, 1, wx.EXPAND)
        caja.AddSpacer(8)
        self._crear_botones()
        caja.Add(self._fila_botones(), 0, wx.EXPAND)
        exterior.Add(caja, 1, wx.EXPAND | wx.ALL, 12)
        self.SetSizer(exterior)

    def _crear_lista_acciones(self):
        self._lista_acciones = ListaConAcciones(
            self.lista,
            (Accion("copiar", _("&Copiar"), self._copiar, tecla="ctrl+c"),),
            self._texto_vacio)

    def _crear_botones(self):
        self.btn_actualizar = boton(
            self, _("Ac&tualizar estado"), nombre_de_etiqueta(
                _("Ac&tualizar estado")))
        self.btn_actualizar._etiqueta_base = _("Ac&tualizar estado")
        self.btn_mostrar = boton(
            self, _("Mostrar &OBS"), nombre_de_etiqueta(_("Mostrar &OBS")))
        self.btn_cerrar = boton(
            self, _("&Cerrar OBS"), nombre_de_etiqueta(_("&Cerrar OBS")))
        self.btn_probar_equipo = boton(
            self, _("Probar e&quipo…"), _("Probar equipo…"))
        self.btn_probar_conexion = boton(self, _("Probar co&nexión…"), _("Probar conexión…"))

    def _fila_botones(self):
        fila = wx.BoxSizer(wx.HORIZONTAL)
        controles = (self.btn_actualizar, self.btn_mostrar,
                     self.btn_cerrar, self.btn_probar_equipo,
                     self.btn_probar_conexion)
        for indice, control in enumerate(controles):
            if indice:
                fila.AddSpacer(24 if indice == 3 else 8)
            fila.Add(control, 0)
        return fila

    def _enlazar_eventos(self):
        self.btn_actualizar.Bind(wx.EVT_BUTTON, self._actualizar)
        self.btn_mostrar.Bind(wx.EVT_BUTTON, self._mostrar)
        self.btn_cerrar.Bind(wx.EVT_BUTTON, self._cerrar_obs)
        self.btn_probar_equipo.Bind(wx.EVT_BUTTON, self._probar_equipo)
        self.btn_probar_conexion.Bind(wx.EVT_BUTTON,
                                      self._probar_conexion)

    def _probar_conexion(self, event):
        self._al_probar_conexion()

    def _actualizar(self, event):
        self._al_actualizar()

    def _mostrar(self, event):
        self._al_mostrar()

    def _cerrar_obs(self, event):
        self._al_cerrar()

    def _probar_equipo(self, event):
        self._al_probar_equipo()

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._filas):
            return None
        fila = self._filas[indice]
        return filas.Fila(
            fila.nombre, fila.valor, "",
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

    def fijar_conexion(self, conectada):
        base = (_("Ac&tualizar estado") if conectada
                else _("Conec&tar"))
        self.btn_actualizar._etiqueta_base = base
        boton_motivo.poner(self.btn_actualizar, base, "")
        self.btn_actualizar.SetName(nombre_de_etiqueta(base))
        if conectada:
            tema.boton_secundario(self.btn_actualizar)
        else:
            tema.boton_principal(self.btn_actualizar)

    def mostrar_aviso(self, texto):
        """Deja la lista vacía con ese texto."""
        texto = texto or _(estado_panel.TEXTO_SIN_CONEXION)
        self._filas = ()
        self._texto_vacio = texto
        self._lista_acciones.fijar([], vacio=texto)

    def mostrar(self, entrantes):
        entrantes = tuple(entrantes or ())
        if not entrantes:
            self.mostrar_aviso(None)
            return
        self._filas = entrantes
        self._texto_vacio = ""
        self._lista_acciones.poner_al_dia(
            [fila.nombre for fila in self._filas],
            [fila.texto for fila in self._filas])

    def texto(self):
        if not self._filas:
            return self._texto_vacio
        return "\n".join(fila.texto for fila in self._filas)
