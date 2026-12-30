# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila de voz de la columna: silenciar, pausar y ajustar el volumen."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import riel_foco, tema
from guyrapu.ui.atajos_captura import atajo_legible
from guyrapu.ui.boton_mando import BotonMando
from guyrapu.ui.skin import riel as piel_riel
from guyrapu.ui.tema import _T, _pintar

_ACCIONES = ("silenciar_lectura", "pausa", "volumen_menos", "volumen_mas")


def estado(frame):
    """Silenciada y pausada, como las lee el estado del riel."""
    try:
        pausada = bool(frame._worker.esta_pausado())
    except Exception:
        pausada = False
    silenciada = bool((getattr(frame, "_config", None) or {}).get(
        "silenciar_lectura", False))
    return silenciada, pausada


def texto_atajo(frame, accion):
    """La tecla en uso de la acción, de la misma fuente que el menú."""
    atajos = getattr(frame, "_atajos", None) or {}
    atajo = atajos.get(accion)
    texto = getattr(atajo, "texto", atajo)
    return atajo_legible(texto) if texto else ""


def globo(nombre, tecla):
    """El texto del globo: el nombre accesible y su tecla, si tiene."""
    return f"{nombre} ({tecla})" if tecla else nombre


def _textos(silenciada, pausada):
    return (
        (_("Activar lectura") if silenciada else _("Silenciar lectura"),
         "speaker-slash" if silenciada else "speaker-high", silenciada),
        (_("Reanudar lectura") if pausada else _("Pausar lectura"),
         "play" if pausada else "pause", pausada),
        (_("Bajar volumen de la voz"), "minus", False),
        (_("Subir volumen de la voz"), "plus", False),
    )


class _BotonVoz(riel_foco.Enfocable, BotonMando):
    pass


class FilaVoz:
    """Los cuatro mandos de la voz bajo el renglón de la voz."""

    def __init__(self, frame, padre, al_cambiar):
        self._frame = frame
        self._al_cambiar = al_cambiar
        self._d = padre.FromDIP
        panel = riel_foco.PanelSinFoco(padre, name="PanelVoz")
        setattr(panel, piel_riel.MARCA, True)
        _pintar(panel, bg=_T.rail)
        self.panel = panel
        self.botones = []
        self._acciones = (
            frame._toggle_silenciar_lectura,
            lambda: frame._on_pausa(None),
            lambda: frame._ajustar_volume(-5),
            lambda: frame._ajustar_volume(+5),
        )
        for indice, (nombre, corto) in enumerate((
                (_("Silenciar lectura"), _("Silenciar")),
                (_("Pausar lectura"), _("Pausar")),
                (_("Bajar volumen de la voz"), "−"),
                (_("Subir volumen de la voz"), "+"))):
            simbolo = ("speaker-high", "pause", "minus", "plus")[indice]
            etiqueta = corto if tema.ALTO_CONTRASTE else nombre
            boton = _BotonVoz(panel, nombre, simbolo, etiqueta=etiqueta)
            boton.Bind(
                wx.EVT_BUTTON,
                lambda _evento, a=self._acciones[indice]: self._activar(a))
            self.botones.append(boton)
        self._tira = None
        self._acomodar(False)
        self.poner_al_dia(*estado(frame))
        self.panel.SetMinSize((padre.GetMinSize().width, self.alto))

    def _activar(self, accion):
        accion()
        if self._al_cambiar is not None:
            self._al_cambiar()

    def _sizer_normal(self, tira):
        if tira:
            fila = wx.BoxSizer(wx.VERTICAL)
            fila.AddSpacer(self._d(12))
            fila.Add(self.botones[0], 0, wx.LEFT, self._d(10))
            fila.AddSpacer(self._d(8))
            fila.Add(self.botones[1], 0, wx.LEFT, self._d(10))
            return fila
        fila = wx.BoxSizer(wx.HORIZONTAL)
        for indice, boton in enumerate(self.botones):
            # 12 más los 8 que rodean al símbolo dejan el dibujo alineado con
            # el texto de arriba, que empieza en 20.
            margen = self._d(12) if indice == 0 else self._d(8)
            fila.Add(boton, 0, wx.LEFT, margen)
        return fila

    def _sizer_alto_contraste(self, tira):
        if tira:
            fila = wx.BoxSizer(wx.HORIZONTAL)
            fila.Add(self.botones[0], 0, wx.LEFT, self._d(20))
            fila.Add(self.botones[1], 0, wx.LEFT, self._d(8))
            return fila
        vertical = wx.BoxSizer(wx.VERTICAL)
        primera = wx.BoxSizer(wx.HORIZONTAL)
        primera.Add(self.botones[0], 0, wx.LEFT, self._d(20))
        primera.Add(self.botones[1], 0, wx.LEFT, self._d(8))
        segunda = wx.BoxSizer(wx.HORIZONTAL)
        segunda.Add(self.botones[2], 0, wx.LEFT, self._d(20))
        segunda.Add(self.botones[3], 0, wx.LEFT, self._d(8))
        vertical.Add(primera, 0)
        vertical.AddSpacer(self._d(8))
        vertical.Add(segunda, 0)
        return vertical

    def _acomodar(self, tira):
        self._tira = tira
        for indice, boton in enumerate(self.botones):
            boton.Show(not tira or indice < 2)
            if not tema.ALTO_CONTRASTE:
                boton.SetMinSize((self._d(36), self._d(36)))
            viejo = boton.GetContainingSizer()
            if viejo is not None:
                viejo.Detach(boton)
        sizer = (self._sizer_alto_contraste(tira)
                 if tema.ALTO_CONTRASTE else self._sizer_normal(tira))
        self.panel.SetSizer(sizer, True)
        self.alto = sizer.GetMinSize().height
        self.panel.Layout()

    def mostrar_tira(self, tira):
        if tira != self._tira:
            self._acomodar(tira)

    def aplicar_medidas(self, tira, ancho):
        if tira != self._tira:
            self._acomodar(tira)
        self.panel.SetMinSize((ancho, self.alto))

    def poner_al_dia(self, silenciada, pausada):
        textos = _textos(silenciada, pausada)
        for indice, boton in enumerate(self.botones):
            nombre, simbolo, encendido = textos[indice]
            boton.poner_encendido(encendido)
            boton.poner_simbolo(simbolo)
            tecla = texto_atajo(self._frame, _ACCIONES[indice])
            boton.poner_nombre(nombre, globo(nombre, tecla))


def armar(frame, padre, al_cambiar):
    """Arma la fila de voz y la devuelve."""
    return FilaVoz(frame, padre, al_cambiar)
