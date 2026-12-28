# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lista de grabaciones y clips de la app, como panel de la pestaña Grabación.

Su única razón para cambiar: la lista de grabaciones y clips. Las teclas y el
menú contextual los pone `ListaConAcciones`; el foco sigue el patrón de
`HistorialDialog`, y abrir un archivo o su carpeta, el de las acciones de
descargas.
"""

from __future__ import annotations

import os
import subprocess

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.obs import grabaciones
from guyrapu.ui import fila_grabacion
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.gui import copiar_al_portapapeles
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.skin import filas
from guyrapu.voice import sound_player

logger = diagnostico.obtener_logger(__name__)

# Traductores: fila de la lista sin grabaciones ni clips guardados.
_NO_HAY = N_(
    "No hay grabaciones ni clips. Aquí aparecen los archivos que graba OBS. "
    "Inicia una grabación o guarda un clip para verlos aquí.")
_ABRIR = N_("&Abrir")
_ABRIR_CARPETA = N_("Abrir ca&rpeta")
_COPIAR_RUTA = N_("&Copiar ruta")
_ELIMINAR = N_("E&liminar de la lista")


class PanelGrabaciones(wx.Panel):
    """Lista las grabaciones y los clips de la app, del más nuevo al más viejo."""

    def __init__(self, parent):
        super().__init__(parent, name="PanelGrabaciones")
        self._entradas = []
        self._acciones = (
            Accion("abrir", _(_ABRIR), lambda: self._abrir(),
                   tecla="intro"),
            Accion("abrir_carpeta", _(_ABRIR_CARPETA),
                   lambda: self._abrir_carpeta()),
            Accion("copiar_ruta", _(_COPIAR_RUTA),
                   lambda: self._copiar_ruta()),
            Accion("eliminar", _(_ELIMINAR), lambda: self._eliminar(),
                   tecla="suprimir"),
        )
        self._crear_controles()
        self.poblar()

    def _crear_controles(self):
        vertical = wx.BoxSizer(wx.VERTICAL)
        self._lista = wx.ListBox(self, style=filas.estilo(),
                                 name=_("Grabaciones y clips"))
        nombre_accesible(self._lista, _("Grabaciones y clips"))
        filas.poner(self._lista, self._fila, negrita=True)
        self._lista_acciones = ListaConAcciones(
            self._lista, self._acciones, _(_NO_HAY))
        vertical.Add(self._lista, 1, wx.EXPAND | wx.ALL, 6)
        self.SetSizer(vertical)

    def poblar(self, indice=0):
        """Relee las grabaciones y deja la selección en `indice`."""
        self._entradas = grabaciones.existentes()
        textos = [grabaciones.texto_fila(entrada)
                  for entrada in self._entradas]
        if textos:
            indice = min(max(indice, 0), len(textos) - 1)
        self._lista_acciones.fijar(textos, indice)

    def _fila(self, indice):
        if not 0 <= indice < len(self._entradas):
            return None
        return fila_grabacion.entrada(self._entradas[indice])

    def _seleccionada(self):
        indice = self._lista_acciones.indice()
        if indice is None:
            return None
        return self._entradas[indice]

    def _falta(self, texto):
        try:
            sound_player.reproducir("error")
        except Exception as error:
            logger.debug("sin sonido: %s", error)
        anunciar(texto)

    def _abrir(self):
        entrada = self._seleccionada()
        try:
            if not os.path.exists(entrada.get("ruta") or ""):
                raise OSError("falta")
            os.startfile(entrada["ruta"])
        except Exception as error:
            logger.debug("abrir grabación: %s", error)
            self._falta(_("El archivo ya no está disponible."))

    def _abrir_carpeta(self):
        entrada = self._seleccionada()
        ruta = entrada.get("ruta") or ""
        try:
            if ruta and os.path.exists(ruta):
                subprocess.Popen(["explorer", "/select,", ruta])
                return
            carpeta = os.path.dirname(ruta)
            if carpeta and os.path.exists(carpeta):
                os.startfile(carpeta)
                return
        except Exception as error:
            logger.debug("abrir carpeta de la grabación: %s", error)
        self._falta(_("La carpeta ya no está disponible."))

    def _copiar_ruta(self):
        entrada = self._seleccionada()
        copiar_al_portapapeles(entrada.get("ruta") or "")
        try:
            sound_player.reproducir("copiar")
        except Exception as error:
            logger.debug("sin sonido: %s", error)
        anunciar(_("Ruta copiada"))

    def _eliminar(self):
        entrada = self._seleccionada()
        indice = self._lista_acciones.indice()
        grabaciones.quitar(entrada.get("anotada") or entrada.get("ruta") or "")
        anunciar(_("Eliminada de la lista"))
        self.poblar(indice)
        self._lista.SetFocus()
