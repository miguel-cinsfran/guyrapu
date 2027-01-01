# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Descargas del diálogo de Preferencias.

Dueña de sus controles y de su guardado propio. El diálogo la construye
por composición, como la de Música.
"""

from __future__ import annotations

import wx

from guyrapu.core import config as cfg
from guyrapu.core.idioma import _
from guyrapu.downloads.opciones_formato import (
    LIMITE_MAX, PLANTILLAS, SIMULTANEAS_MAX, SIMULTANEAS_MIN)
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import ContadorAccesible, nombre_accesible
from guyrapu.ui.desplegable import crear
from guyrapu.ui.preferencias_comun import (crear_panel, fila_label,
                                           nombrar_selector_carpeta)
from guyrapu.ui.tema import _T, _tc


class PaginaDescargasPreferencias:
    """Página Descargas: carpeta, numeración, subcarpeta, nombre y topes."""

    def __init__(self):
        self.dir_descargas = None
        self.chk_descargas_numerar = None
        self.chk_descargas_carpeta_lista = None
        self.chk_descargas_preguntar = None
        self.chk_descargas_anunciar_progreso = None
        self.cho_descargas_plantilla = None
        self.sp_descargas_simultaneas = None
        self.sp_descargas_limite = None
        self.cho_descargas_canal = None
        self._plantillas_claves = [clave for _etiqueta, clave, _plantilla in PLANTILLAS]
        self._canales_claves = ["estable", "diario"]

    def construir(self, parent):
        p = crear_panel(parent, "PagDescargas")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._descargas_carpeta(p, vs)
        self._descargas_casillas(p, vs)
        self._descargas_progreso(p, vs)
        self._descargas_nombre(p, vs)
        self._descargas_topes(p, vs)
        self._descargas_canal(p, vs)
        self._cargar()
        formulario.armar_pagina(p, vs)
        return p

    def _descargas_carpeta(self, p, vs):
        rotulo = fila_label(p, _("Carpeta de &descargas:"))
        self.dir_descargas = wx.DirPickerCtrl(
            p, path=cfg.obtener_opciones_descarga().get("carpeta") or "",
            name=_("Carpeta de descargas"),
            message=_("Elige la carpeta de descargas"))
        nombrar_selector_carpeta(self.dir_descargas)
        if hasattr(self.dir_descargas, "GetTextCtrl"):
            nombre_accesible(self.dir_descargas.GetTextCtrl(),
                              _("Carpeta de descargas"))
        formulario.agregar_fila(vs, rotulo, self.dir_descargas,
                                apilada=True)

    def _descargas_nombre(self, p, vs):
        rotulo = fila_label(p, _("Nombre de los &archivos:"))
        etiquetas = [_(etiqueta) for etiqueta, _clave, _plantilla in PLANTILLAS]
        self.cho_descargas_plantilla = crear(
            p, _("Nombre de los archivos"), etiquetas)
        _tc(self.cho_descargas_plantilla)
        formulario.agregar_fila(vs, rotulo, self.cho_descargas_plantilla)

    def _descargas_casillas(self, p, vs):
        self.chk_descargas_numerar = wx.CheckBox(
            p, label=_("&Numerar archivos de listas"),
            name="DescargasNumerar")
        self.chk_descargas_numerar.SetForegroundColour(_T.text)
        self.chk_descargas_carpeta_lista = wx.CheckBox(
            p, label=_("Carpeta propia para cada &lista"),
            name="DescargasCarpetaLista")
        self.chk_descargas_carpeta_lista.SetForegroundColour(_T.text)
        self.chk_descargas_preguntar = wx.CheckBox(
            p, label=_("Pr&eguntar si se abre la carpeta al terminar la cola"),
            name="DescargasPreguntarAlTerminar")
        self.chk_descargas_preguntar.SetForegroundColour(_T.text)
        formulario.agregar_casillas(vs, (
            self.chk_descargas_numerar, self.chk_descargas_carpeta_lista,
            self.chk_descargas_preguntar))

    def _descargas_progreso(self, p, vs):
        self.chk_descargas_anunciar_progreso = wx.CheckBox(
            p, label=_("Anunciar &progreso de las descargas"),
            name="DescargasAnunciarProgreso")
        self.chk_descargas_anunciar_progreso.SetForegroundColour(_T.text)
        formulario.agregar_casillas(vs, (self.chk_descargas_anunciar_progreso,))

    def _descargas_topes(self, p, vs):
        rotulo = fila_label(p, _("Descargas &simultáneas:"))
        self.sp_descargas_simultaneas = ContadorAccesible(
            p, min=SIMULTANEAS_MIN, max=SIMULTANEAS_MAX,
            name=_("Descargas simultáneas"))
        formulario.agregar_fila(vs, rotulo, self.sp_descargas_simultaneas,
                                numerico=True)
        rotulo = fila_label(
            p, _("Límite de &velocidad en MB/s, 0 sin límite:"))
        self.sp_descargas_limite = ContadorAccesible(
            p, min=0, max=LIMITE_MAX,
            name=_("Límite de velocidad en MB/s"))
        formulario.agregar_fila(vs, rotulo, self.sp_descargas_limite,
                                numerico=True)

    def _descargas_canal(self, p, vs):
        rotulo = fila_label(p, _("Canal de actualización de &yt-dlp:"))
        self.cho_descargas_canal = crear(
            p, _("Canal de actualización de yt-dlp"),
            [_("Estable"), _("Diario")])
        _tc(self.cho_descargas_canal)
        formulario.agregar_fila(vs, rotulo, self.cho_descargas_canal)

    def _cargar(self):
        """Vuelca las opciones guardadas en los controles."""
        opciones = cfg.obtener_opciones_descarga()
        self.dir_descargas.SetPath(str(opciones.get("carpeta") or ""))
        self.chk_descargas_numerar.SetValue(bool(opciones.get("enumerar", False)))
        self.chk_descargas_carpeta_lista.SetValue(bool(opciones.get("carpeta_lista", False)))
        self.chk_descargas_preguntar.SetValue(
            bool(opciones.get("preguntar_al_terminar", False)))
        self.chk_descargas_anunciar_progreso.SetValue(
            bool(opciones.get("anunciar_progreso", False)))
        self.cho_descargas_plantilla.SetSelection(self._indice_guardado(
            self._plantillas_claves, opciones.get("plantilla")))
        self.sp_descargas_simultaneas.SetValue(int(opciones.get("simultaneas", 2)))
        self.sp_descargas_limite.SetValue(int(opciones.get("limite", 0)))
        self._elegir_canal_guardado(opciones)

    @staticmethod
    def _indice_guardado(claves, clave):
        """Índice de la clave guardada, o el de la primera opción."""
        return claves.index(clave) if clave in claves else claves.index(claves[0])

    def _elegir_canal_guardado(self, opciones):
        self.cho_descargas_canal.SetSelection(self._indice_guardado(
            self._canales_claves, opciones.get("canal_ytdlp")))

    def guardar(self):
        """Guarda la página sin tocar formato, bitrate ni resolución."""
        opciones = cfg.obtener_opciones_descarga()
        opciones["carpeta"] = self.dir_descargas.GetPath()
        opciones["enumerar"] = bool(self.chk_descargas_numerar.GetValue())
        opciones["carpeta_lista"] = bool(self.chk_descargas_carpeta_lista.GetValue())
        opciones["preguntar_al_terminar"] = bool(self.chk_descargas_preguntar.GetValue())
        opciones["anunciar_progreso"] = bool(
            self.chk_descargas_anunciar_progreso.GetValue())
        indice = self.cho_descargas_plantilla.GetSelection()
        if 0 <= indice < len(self._plantillas_claves):
            opciones["plantilla"] = self._plantillas_claves[indice]
        else:
            opciones["plantilla"] = "titulo_id"
        opciones["simultaneas"] = int(self.sp_descargas_simultaneas.GetValue())
        opciones["limite"] = int(self.sp_descargas_limite.GetValue())
        opciones["canal_ytdlp"] = self._canal_elegido()
        cfg.guardar_opciones_descarga(opciones)

    def _canal_elegido(self):
        canal = self.cho_descargas_canal.GetSelection()
        if 0 <= canal < len(self._canales_claves):
            return self._canales_claves[canal]
        return "estable"
