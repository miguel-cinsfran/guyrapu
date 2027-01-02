# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se eligen el formato y la calidad de una descarga."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.downloads.opciones_formato import (
    BITRATES, FORMATOS, RESOLUCIONES, clase_de_calidad,
    etiquetas_de_calidad)
from guyrapu.ui import formulario
from guyrapu.ui.desplegable import crear, llenar


def _memoria_valida(valor, validos, defecto):
    """El valor si está entre los válidos, o el defecto."""
    return valor if valor in validos else defecto


class SelectorFormato:
    """Formato y calidad de una descarga, con su memoria entre cambios."""

    def __init__(self, padre, opciones_guardadas):
        opciones = opciones_guardadas or {}
        self._mem_resolucion = _memoria_valida(
            opciones.get("resolucion", 0), RESOLUCIONES, 0)
        self._mem_bitrate = _memoria_valida(
            opciones.get("bitrate", 192), BITRATES, 192)
        self._formato_visto = opciones.get("formato") or "mp4"
        self._etiqueta_formato = wx.StaticText(
            padre, label=_("&Formato:"), name="EtiquetaFormato")
        etiquetas = [_(etiqueta) for etiqueta, _sin_uso in FORMATOS]
        valores = [valor for _sin_uso, valor in FORMATOS]
        self.cho_formato = crear(padre, _("Formato"), etiquetas)
        actual = opciones.get("formato", "mp4")
        try:    self.cho_formato.SetSelection(valores.index(actual))
        except ValueError: self.cho_formato.SetSelection(0)
        self.cho_formato.Bind(wx.EVT_CHOICE, self._on_formato)
        self._etiqueta_calidad = wx.StaticText(
            padre, label=_("Cali&dad:"), name="EtiquetaCalidad")
        self.cho_calidad = crear(padre, _("Calidad"))
        self._on_formato()   # llena la calidad

    def renglon(self, derecha=()):
        """Arma el renglón Formato y Calidad, con los botones dados a la derecha."""
        fila = wx.BoxSizer(wx.HORIZONTAL)
        formulario.agregar_par_en_renglon(fila, self._etiqueta_formato, self.cho_formato,
                    expandir=False)
        formulario.agregar_par_en_renglon(fila, self._etiqueta_calidad, self.cho_calidad,
                    expandir=False)
        fila.AddStretchSpacer(1)
        for boton in derecha:
            fila.Add(boton, 0, wx.LEFT, formulario.ENTRE_BOTONES)
        return fila

    def _guardar_calidad_previa(self) -> None:
        if getattr(self, "_formato_visto", None) is None:
            return
        clase = clase_de_calidad(self._formato_visto)
        sel = self.cho_calidad.GetSelection()
        if clase == "resolucion" and 0 <= sel < len(RESOLUCIONES):
            self._mem_resolucion = RESOLUCIONES[sel]
        elif clase == "bitrate" and 0 <= sel < len(BITRATES):
            self._mem_bitrate = BITRATES[sel]

    def _on_formato(self, _event=None):
        self._guardar_calidad_previa()
        idx = self.cho_formato.GetSelection()
        if idx < 0 or idx >= len(FORMATOS):
            return
        valor = FORMATOS[idx][1]
        self._formato_visto = valor
        self.cho_calidad.Clear()
        llenar(self.cho_calidad, etiquetas_de_calidad(valor))
        clase = clase_de_calidad(valor)
        if clase == "resolucion":
            try:    sel = RESOLUCIONES.index(self._mem_resolucion)
            except ValueError: sel = 0
        elif clase == "bitrate":
            try:    sel = BITRATES.index(self._mem_bitrate)
            except ValueError: sel = 0
        else:
            sel = 0
        self.cho_calidad.SetSelection(sel)

    def opciones(self) -> dict:
        """Las opciones elegidas: formato, tasa de bits y resolución."""
        idx = self.cho_formato.GetSelection()
        formato = FORMATOS[idx][1] if 0 <= idx < len(FORMATOS) else "mp4"
        self._formato_visto = formato
        self._guardar_calidad_previa()
        return {"formato": formato, "bitrate": self._mem_bitrate,
                "resolucion": self._mem_resolucion}
