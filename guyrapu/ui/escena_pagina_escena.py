# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña Escena de la ventana Escena: la lista de escenas y sus fuentes."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import consultas_transmision
from guyrapu.obs import escenas_obs
from guyrapu.obs import nombres_escena
from guyrapu.obs import obs_estado
from guyrapu.ui import (
    confirmar, escena_menu_escena, escena_version_vertical, fila_obs, tema)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.escena_pagina_fuentes import PaginaFuentes
from guyrapu.ui.lista_acciones import ListaConAcciones
from guyrapu.ui.pedir_texto import pedir_texto
from guyrapu.ui.preferencias_comun import boton, nombre_de_etiqueta
from guyrapu.ui.skin import filas

# Traductores: fila sin escenas; «Agregar escena…» es el botón de la página.
VACIO = N_(
    "No hay escenas. Aquí aparecen las escenas de OBS y cuál está actual. "
    "Conecta OBS o usa Agregar escena… para crear una.")


class PaginaEscena(wx.Panel):

    def __init__(self, parent, ventana, gestor, operaciones, registro,
                 escena_elegida, al_elegir, al_conectar):
        super().__init__(parent, name="PaginaEscena")
        self._gestor = gestor
        self._operaciones = operaciones
        self._al_elegir = al_elegir
        self._al_conectar = al_conectar
        self._escenas = ()
        self._al_aire = ""
        self._crear_controles(ventana, registro, escena_elegida)
        self.acciones = (self.lst_escenas, self.btn_cambiar, self.btn_agregar)
        self._enlazar_eventos()

    def _crear_controles(self, ventana, registro, escena_elegida):
        caja = wx.BoxSizer(wx.HORIZONTAL)
        escena = wx.BoxSizer(wx.VERTICAL)
        self._crear_lista(escena)
        self._crear_botones(escena)
        caja.Add(escena, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 12)
        caja.AddSpacer(self.FromDIP(24))
        self.pagina_fuentes = PaginaFuentes(
            self, ventana, self._gestor, self._operaciones, registro,
            escena_elegida)
        caja.Add(self.pagina_fuentes, 1, wx.EXPAND)
        self.SetSizer(caja)

    def _crear_lista(self, caja):
        self.rotulo_escenas = wx.StaticText(self, label=_("&Escenas:"))
        self.lst_escenas = wx.ListBox(
            self, name=nombre_de_etiqueta(_("&Escenas:")))
        nombre_accesible(self.lst_escenas, self.lst_escenas.GetName())
        filas.poner(self.lst_escenas, self._fila_dibujada, compacta=True)
        self.lst_escenas.SetMinSize((self.FromDIP(260), 120))
        caja.Add(self.rotulo_escenas, 0)
        caja.AddSpacer(4)
        caja.Add(self.lst_escenas, 1, wx.EXPAND)

    def _crear_botones(self, caja):
        # Con OBS sin conectar, este ocupa el lugar de Cambiar escena.
        self.btn_conectar = boton(
            self, _("Conec&tar"), nombre_de_etiqueta(_("Conec&tar")))
        tema.boton_principal(self.btn_conectar)
        self.btn_cambiar = boton(
            self, _("Cambiar e&scena"),
            nombre_de_etiqueta(_("Cambiar e&scena")))
        self.btn_cambiar._etiqueta_base = _("Cambiar e&scena")
        tema.boton_principal(self.btn_cambiar)
        self.btn_agregar = boton(
            self, _("A&gregar…"),
            nombre_de_etiqueta(_("A&gregar escena…")))
        self.btn_agregar._etiqueta_base = _("A&gregar…")
        self.btn_agregar._nombre_base = nombre_de_etiqueta(
            _("A&gregar escena…"))
        fila = wx.WrapSizer(wx.HORIZONTAL, flags=0)
        fila.Add(self.btn_conectar, 0)
        fila.Add(self.btn_cambiar, 0)
        fila.AddSpacer(8)
        fila.Add(self.btn_agregar, 0)
        caja.AddSpacer(12)
        caja.Add(fila, 0, wx.EXPAND)

    def _conectar(self, _event=None):
        self._al_conectar()

    def _enlazar_eventos(self):
        self._lista = ListaConAcciones(
            self.lst_escenas,
            escena_menu_escena.acciones_de_escena(
                self._cambiar_al_aire, self._cambiar_nombre, self._duplicar,
                self._eliminar, self._guardar_imagen,
                self._crear_version_vertical, self._motivo),
            _(VACIO))
        self.lst_escenas.Bind(wx.EVT_LISTBOX, self._elegir_escena)
        self.btn_conectar.Bind(wx.EVT_BUTTON, self._conectar)
        self.btn_cambiar.Bind(wx.EVT_BUTTON, self._cambiar_al_aire)
        self.btn_agregar.Bind(wx.EVT_BUTTON, self._agregar)

    def cargar(self, escenas, escena, al_aire, filas, fuente):
        self._escenas = tuple(escenas)
        self._al_aire = al_aire
        self._poner_textos()
        self._seleccionar(escena)
        self.pagina_fuentes.cargar(filas, fuente)

    def _poner_textos(self):
        self._lista.fijar(self._textos())

    def fijar_vacio(self, vacio):
        if not self._escenas:
            self._lista.fijar([], vacio=vacio)

    def _textos(self):
        return [
            nombres_escena.texto_de_fila(nombre, cantidad,
                                         nombre == self._al_aire)
            for nombre, cantidad in self._escenas]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._escenas):
            return None
        nombre, cantidad = self._escenas[indice]
        return fila_obs.escena(nombre, cantidad, nombre == self._al_aire)

    def _seleccionar(self, escena):
        indice = next(
            (i for i, (nombre, _cantidad) in enumerate(self._escenas)
             if nombre == escena), None)
        self._lista.fijar(self._textos(), indice)

    def escena(self):
        indice = self._lista.indice()
        if indice is None:
            return ""
        return self._escenas[indice][0]

    def _nombres(self):
        return tuple(nombre for nombre, _cantidad in self._escenas)

    def _motivo(self):
        if self._operaciones.sin_conexion():
            return _("Sin conexión con OBS")
        return ""

    def _elegir_escena(self, event):
        if self._operaciones.motivo_para_no_correr():
            return
        self._al_elegir(self.escena())
        event.Skip()

    def _cambiar_al_aire(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        escena = self.escena()
        if not escena:
            return
        if escena == self._al_aire:
            anunciar(_("{escena} ya es la escena actual.").format(
                escena=escena))
            return
        self._operaciones.en_hilo(
            lambda: self._gestor.poner_escena_al_aire(escena),
            lambda resultado: self._cambiada(resultado, escena))

    def _cambiada(self, resultado, escena):
        self._al_aire = resultado or escena
        self._poner_textos()
        self._seleccionar(escena)
        self.lst_escenas.SetFocus()
        anunciar(obs_estado.frase_escena_al_aire(self._al_aire))

    def _agregar(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        nombre = self._pedir_nombre(
            _("Agregar escena"),
            nombres_escena.nombre_libre(self._nombres()))
        if not nombre:
            self.lst_escenas.SetFocus()
            return
        self._operaciones.en_hilo(
            lambda: self._crear_y_leer(nombre),
            lambda datos: self._agregada(nombre, datos))

    def _crear_y_leer(self, nombre):
        escenas_obs.crear(self._gestor._pedir, nombre)
        return self._leer_escenas(nombre)

    def _agregada(self, nombre, datos):
        self._mostrar_leidas(datos)
        anunciar(_("Escena {nombre} agregada.").format(nombre=nombre))

    def _mostrar_leidas(self, datos):
        escenas, escena, al_aire, leida = datos
        self.cargar(escenas, escena, al_aire, leida.filas, leida.fuente)
        self.lst_escenas.SetFocus()

    def _leer_escenas(self, escena):
        escenas = self._gestor.escenas()
        al_aire = self._gestor.escena_al_aire()
        inventario = escenas_obs.inventario(self._gestor, escenas)
        leida = consultas_transmision.leer_escena(self._gestor, escena)
        return inventario, escena, al_aire, leida

    def _pedir_nombre(self, titulo, inicial, excepto="", accion=None):
        ocupados = self._nombres()

        def validar(texto):
            problema = nombres_escena.validar_nombre(
                texto, ocupados, excepto)
            if problema == nombres_escena.NOMBRE_REPETIDO:
                return _("Ya hay una escena con ese nombre.")
            if problema == nombres_escena.NOMBRE_VACIO:
                return _("Escribe un nombre.")
            return ""

        nombre = pedir_texto(
            self, titulo, _("&Nombre de la escena:"), inicial,
            accion=accion or _("&Crear"), validar=validar)
        return nombre.strip() if nombre is not None else None

    def _cambiar_nombre(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        antes = self.escena()
        if not antes:
            return
        nombre = self._pedir_nombre(
            _("Cambiar nombre"), antes, excepto=antes,
            accion=_("Cambiar &nombre"))
        if not nombre or nombre == antes:
            self.lst_escenas.SetFocus()
            return
        self._operaciones.en_hilo(
            lambda: self._renombrar_y_leer(antes, nombre),
            lambda datos: self._renombrada(antes, nombre, datos))

    def _renombrar_y_leer(self, antes, nombre):
        escenas_obs.renombrar(self._gestor._pedir, antes, nombre)
        return self._leer_escenas(nombre)

    def _renombrada(self, antes, nombre, datos):
        self._mostrar_leidas(datos)
        anunciar(_("Escena {antes} cambiada a {nombre}.").format(
            antes=antes, nombre=nombre))

    def _crear_version_vertical(self, _event=None):
        escena_version_vertical.crear(self)

    def _duplicar(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        origen = self.escena()
        if not origen:
            return
        nombre = nombres_escena.nombre_de_copia(origen, self._nombres())
        self._operaciones.en_hilo(
            lambda: self._duplicar_y_leer(origen, nombre),
            lambda datos: self._agregada(nombre, datos))

    def _duplicar_y_leer(self, origen, nombre):
        escenas_obs.duplicar(self._gestor._pedir, origen, nombre)
        return self._leer_escenas(nombre)

    def _eliminar(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        escena = self.escena()
        if not escena:
            return
        if len(self._escenas) <= 1:
            anunciar(_("No se puede eliminar la única escena."))
            return
        if not self._confirmar_eliminar(escena):
            self.lst_escenas.SetFocus()
            return
        siguiente = self._siguiente(escena)
        self._operaciones.en_hilo(
            lambda: self._eliminar_y_leer(escena, siguiente),
            lambda datos: self._eliminada(escena, datos))

    def _siguiente(self, escena):
        nombres = self._nombres()
        indice = nombres.index(escena)
        if indice + 1 < len(nombres):
            return nombres[indice + 1]
        return nombres[indice - 1] if indice else ""

    def _confirmar_eliminar(self, escena):
        return confirmar.preguntar(
            self, _("¿Eliminar la escena {escena}?").format(escena=escena),
            _("Eliminar escena"), _("&Eliminar"), _("&Cancelar"),
            predeterminado_si=False, peligro=True)

    def _eliminar_y_leer(self, escena, siguiente):
        escenas_obs.eliminar(self._gestor._pedir, escena)
        return self._leer_escenas(siguiente)

    def _eliminada(self, escena, datos):
        self._mostrar_leidas(datos)
        anunciar(_("Escena {escena} eliminada.").format(escena=escena))

    def _guardar_imagen(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        # Traductores: traduce solo «Imagen PNG»; no cambies «(*.png)|*.png».
        with wx.FileDialog(self, _("Guardar imagen de la escena"),
                           wildcard=_("Imagen PNG (*.png)|*.png"),
                           defaultFile="captura-escena.png",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dialogo:
            if dialogo.ShowModal() != wx.ID_OK:
                return
            ruta = dialogo.GetPath()
        escena = self.escena()
        self._operaciones.en_hilo(
            lambda: consultas_transmision.capturar(
                self._gestor, escena, "", ruta),
            lambda _resultado: anunciar(_("Imagen guardada")))
