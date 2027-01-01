# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestra de dos mensajes del chat con la letra elegida.

Es una pieza que solo sabe dibujar un ejemplo del chat igual que la lista:
las filas salen de `skin.filas.pintar` y la letra es la misma que se pone en
la lista del chat. No recibe foco ni se anuncia.
"""

from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace
from weakref import ref

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _
from guyrapu.ui import filas_ajuste, filas_ajuste_fila, formulario, tema
from guyrapu.ui.skin import filas, letra, lienzo
from guyrapu.ui.skin.filas import Fila

MAXIMO = 24
POR_DEFECTO = 12
MARGEN = formulario.CONTROL_A_ETIQUETA
RADIO = 8

# Cada mensaje trae el nombre antes de «: »; así se ve como una fila del chat.
# Traductores: mensaje de ejemplo de la muestra del tamaño de letra del chat.
MENSAJE_ANA = N_("Ana: ¡Buenas! Se te oye perfecto")
# Traductores: mensaje de ejemplo de la muestra del tamaño de letra del chat.
MENSAJE_LUIS = N_("Luis: ¿Hoy hay sorteo?")
MENSAJES = (MENSAJE_ANA, MENSAJE_LUIS)


def _fuente_de_puntos(puntos):
    fuente = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    fuente.SetFractionalPointSize(float(puntos))
    return fuente


def _alto_de_fila(ventana, puntos):
    dc = wx.ClientDC(ventana)
    dc.SetFont(letra.fuente_en_puntos(puntos))
    return 2 * dc.GetCharHeight() + ventana.FromDIP(8)


def _fila_de(texto):
    autor, separador, mensaje = texto.partition(": ")
    if not separador:
        autor, mensaje = "", texto
    return Fila(autor, mensaje)


@contextmanager
def _colores_de_sistema():
    if not tema.ALTO_CONTRASTE:
        yield
        return
    texto = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
    anteriores = tema._T.text, tema._T.dim
    tema._T.text = tema._T.dim = texto
    try:
        yield
    finally:
        tema._T.text, tema._T.dim = anteriores


class MuestraChat(wx.Panel):
    """Ejemplo del chat dibujado en doble búfer, sin foco ni nombre accesible."""

    def __init__(self, padre):
        super().__init__(padre, name="")
        self._puntos = POR_DEFECTO
        self._margen = self.FromDIP(MARGEN)
        self._contador = None
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.SetFont(_fuente_de_puntos(POR_DEFECTO))
        lienzo.lienzo(self, self._pintar)
        self._fijar_alto()

    @property
    def puntos(self):
        return self._puntos

    def AcceptsFocus(self):
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def AcceptsFocusRecursively(self):
        return False

    def _fijar_alto(self):
        alto_fila = _alto_de_fila(self, self._puntos)
        self.SetMinSize((-1, 2 * self._margen + 2 * alto_fila))
        self.Refresh(False)

    def poner(self, puntos):
        try:
            valor = int(puntos)
        except (TypeError, ValueError):
            return False
        minimo, maximo = catalogo_ajustes.rango("ui", "tamanio_fuente_chat")
        if valor < minimo or valor > maximo:
            return False
        if valor == self._puntos:
            return True
        self._puntos = valor
        self.SetFont(_fuente_de_puntos(valor))
        self._fijar_alto()
        panel = self.GetParent()
        if panel is not None:
            filas_ajuste.actualizar(panel)
            if isinstance(panel, wx.ScrolledWindow):
                panel.FitInside()
        return True

    def seguir(self, contador):
        """Sigue al contador por flechas, teclado y `SetValue`."""
        self._contador = ref(contador)
        self._leer_contador()
        contador.Bind(wx.EVT_SPINCTRL, self._al_cambiar)
        contador.Bind(wx.EVT_TEXT, self._al_cambiar)
        ref_control, ref_muestra = ref(contador), ref(self)

        def set_value(valor):
            control = ref_control()
            if control is None:
                return None
            resultado = wx.SpinCtrl.SetValue(control, valor)
            muestra = ref_muestra()
            if muestra is not None:
                muestra._leer_contador()
            return resultado

        contador.SetValue = set_value
        return self

    def _al_cambiar(self, evento):
        evento.Skip()
        self._leer_contador()

    def _leer_contador(self):
        contador = self._contador() if self._contador is not None else None
        if contador is None:
            return
        texto = contador.GetTextValue().strip()
        if not texto:
            return
        try:
            valor = int(texto)
        except ValueError:
            return
        self.poner(valor)

    def _colores(self):
        if tema.ALTO_CONTRASTE:
            return (wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW),
                    wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT))
        return tema._T.field, tema._T.edge

    def _pintar(self, dc, gc, tamano):
        fondo, borde = self._colores()
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(fondo))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
        d = self.FromDIP
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, d(RADIO), None,
                       borde, d(1))
        ancho = tamano.x - 2 * self._margen
        alto = tamano.y - 2 * self._margen
        if ancho <= 0 or alto <= 0:
            return
        self._pintar_filas(dc, fondo, ancho, alto, d)

    def _pintar_filas(self, dc, fondo, ancho, alto, d):
        bitmap = wx.Bitmap(ancho, alto, 24)
        memoria = wx.MemoryDC(bitmap)
        memoria.SetBackground(wx.Brush(fondo))
        memoria.Clear()
        memoria.SetBackgroundMode(wx.TRANSPARENT)
        memoria.SetFont(letra.fuente_en_puntos(self._puntos))
        alto_fila = 2 * memoria.GetCharHeight() + d(8)
        gc = wx.GraphicsContext.Create(memoria)
        with _colores_de_sistema():
            y = 0
            for texto in MENSAJES:
                if y + alto_fila > alto:
                    break
                rect = wx.Rect(0, y, ancho, alto_fila)
                fila = _fila_de(_(texto))
                filas.pintar(self, memoria, gc, wx.Size(ancho, alto), rect,
                             False, fila, None)
                y += alto_fila
        del gc
        dc.Blit(self._margen, self._margen, ancho, alto, memoria, 0, 0)
        memoria.SelectObject(wx.NullBitmap)


def colocar(panel, contador):
    """Crea la muestra debajo del contador, en su misma superficie."""
    padre = contador.GetParent()
    rotulo = wx.StaticText(padre, label=_("Vista previa:"))
    filas_ajuste_fila.fondo_fila(rotulo)
    tema._pintar(rotulo, fg=tema._T.dim)
    muestra = MuestraChat(padre)
    estado = getattr(panel, "_filas_ajuste", None)
    fila = next(f for f in estado.filas if f.control is contador)
    sizer = fila.sizer
    d = panel.FromDIP
    margen = d(filas_ajuste.MARGEN)
    bloque = wx.BoxSizer(wx.VERTICAL)
    bloque.AddSpacer(d(formulario.ETIQUETA_A_CONTROL_EN_RENGLON))
    bloque.Add(rotulo, 0, wx.LEFT | wx.RIGHT, margen)
    bloque.AddSpacer(d(formulario.ETIQUETA_A_CONTROL))
    bloque.Add(muestra, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, margen)
    bloque.AddSpacer(d(formulario.CONTROL_A_ETIQUETA))
    indice = next(i for i, item in enumerate(sizer.GetChildren())
                  if item.GetSizer() is fila.row_sizer) + 1
    sizer.Insert(indice, bloque, 0, wx.EXPAND)
    nueva = SimpleNamespace(
        control=muestra, kind="muestra", windows=(muestra,),
        control_windows=(muestra,), row_sizer=bloque, sizer=sizer,
        grupo=fila.grupo, visible=True, dentro=True)
    estado.filas.insert(estado.filas.index(fila) + 1, nueva)
    grupo = fila.grupo
    grupo.filas.insert(grupo.filas.index(fila) + 1, nueva)
    muestra.seguir(contador)
    return muestra
