# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La conversación de Preguntar a la IA y el recuadro del mensaje elegido."""

from __future__ import annotations

from typing import NamedTuple

import wx

from guyrapu.ai import ventana_ia
from guyrapu.core.idioma import _
from guyrapu.ui import fila_ia, formulario, ia_intercambio
from guyrapu.ui import ia_guardar_conversacion as guardar_conv
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.skin import filas, letra, lienzo, vacio
from guyrapu.ui.tema import _T

MARGEN_INTERNO = 20
SEPARACION_TITULO = 8
SEPARACION_BLOQUES = 16
RADIO = 8
ANCHO_BARRA = 8
SEPARACION_BARRA = 8
LINEAS_RUEDA = 3
ALTO_MINIMO_BARRA = 24
TAMANO_TEXTO = 17
# La burbuja de la pregunta no pasa de esta parte del ancho del recuadro.
PROPORCION_BURBUJA = 0.8
BURBUJA_MARGEN_X = 12
BURBUJA_MARGEN_Y = 8


class _Pieza(NamedTuple):
    """Un bloque ya medido: una burbuja, o un título con su texto debajo."""

    burbuja: bool
    titulo: str
    lineas: list
    x: int
    ancho: int
    y: int
    alto: int


def _limitar(valor, maximo):
    return max(0, min(valor, maximo))


class RecuadroLectura(wx.Panel):
    """El intercambio elegido entero, al lado de la lista; no recibe el foco."""

    def __init__(self, parent):
        super().__init__(parent, name="LecturaIA")
        self.intercambio = ia_intercambio.Intercambio()
        self.piezas = []
        self.desplazamiento = 0
        self.maximo = 0
        self._alto_linea = 1
        self._alto_titulo = 1
        self._alto_total = 0
        self._cuerpo = 1
        self._medido = None
        self._barra = None
        self._arrastrando = False
        self._agarre = 0
        self._rearmado = False
        self.Bind(wx.EVT_SIZE, self._al_tamano)
        self.Bind(wx.EVT_MOUSEWHEEL, self._al_rueda)
        self.Bind(wx.EVT_LEFT_DOWN, self._al_pulsar)
        self.Bind(wx.EVT_LEFT_UP, self._al_soltar)
        self.Bind(wx.EVT_MOTION, self._al_arrastrar)
        self.Bind(wx.EVT_MOUSE_CAPTURE_LOST, self._al_perder_raton)
        lienzo.lienzo(self, self._pintar)

    def AcceptsFocus(self):
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def AcceptsFocusRecursively(self):
        return False

    def mostrar(self, intercambio):
        """Muestra el intercambio y vuelve el desplazamiento arriba."""
        self.intercambio = intercambio
        self.desplazamiento = 0
        self._medir()
        self.Refresh(False)

    def _medir(self, dc=None):
        tamano = self.GetClientSize()
        d = self.FromDIP
        margen = d(MARGEN_INTERNO)
        visible = max(1, tamano.y - 2 * margen)
        ancho = max(1, tamano.x - 2 * margen)
        if dc is None:
            dc = wx.ClientDC(self)
        self._cuerpo = visible
        self.piezas, self._alto_total = self._disponer(dc, ancho)
        if self._alto_total > visible:
            self.piezas, self._alto_total = self._disponer(
                dc, max(1, ancho - d(ANCHO_BARRA + SEPARACION_BARRA)))
        self.maximo = max(0, self._alto_total - visible)
        self.desplazamiento = _limitar(self.desplazamiento, self.maximo)
        self._medido = (tamano.x, tamano.y)
        self._barra = self._geometria_barra(tamano)

    def _bloques(self):
        """Las partes del intercambio que se muestran, en su orden."""
        intercambio = self.intercambio
        bloques = []
        if intercambio.captura is not None:
            bloques.append((False, _("Captura"), intercambio.captura))
        if intercambio.pregunta is not None:
            bloques.append((True, "", intercambio.pregunta))
        if intercambio.respuesta is not None:
            bloques.append((False, _("Respuesta"), intercambio.respuesta))
        return bloques

    def _disponer(self, dc, ancho):
        """Las piezas con su posición dentro del cuerpo, y el alto del conjunto."""
        d = self.FromDIP
        dc.SetFont(letra.fuente(TAMANO_TEXTO, True))
        self._alto_titulo = dc.GetCharHeight()
        dc.SetFont(letra.fuente(TAMANO_TEXTO))
        self._alto_linea = dc.GetCharHeight()
        piezas = []
        y = 0
        for burbuja, titulo, texto in self._bloques():
            pieza = self._pieza(dc, burbuja, titulo, texto, ancho, y)
            piezas.append(pieza)
            y = pieza.y + pieza.alto + d(SEPARACION_BLOQUES)
        return piezas, (y - d(SEPARACION_BLOQUES)) if piezas else 0

    def _pieza(self, dc, burbuja, titulo, texto, ancho, y):
        d = self.FromDIP
        if burbuja:
            tope = max(1, int(ancho * PROPORCION_BURBUJA))
            margen_x = d(BURBUJA_MARGEN_X)
            lineas = vacio.envolver(dc, texto, max(1, tope - 2 * margen_x))
            mayor = max((dc.GetTextExtent(linea).x for linea in lineas),
                        default=0)
            ancho_burbuja = min(tope, mayor + 2 * margen_x)
            alto = len(lineas) * self._alto_linea + 2 * d(BURBUJA_MARGEN_Y)
            return _Pieza(True, "", lineas, ancho - ancho_burbuja,
                          ancho_burbuja, y, alto)
        lineas = vacio.envolver(dc, texto, ancho)
        alto = (self._alto_titulo + d(SEPARACION_TITULO)
                + len(lineas) * self._alto_linea)
        return _Pieza(False, titulo, lineas, 0, ancho, y, alto)

    def _geometria_barra(self, tamano):
        if self.maximo <= 0:
            return None
        d = self.FromDIP
        ancho = d(ANCHO_BARRA)
        x = tamano.x - d(MARGEN_INTERNO) - ancho
        y = d(MARGEN_INTERNO)
        alto = self._cuerpo
        thumb = max(d(ALTO_MINIMO_BARRA),
                    round(alto * alto / max(1, self._alto_total)))
        thumb = min(alto, thumb)
        recorrido = max(0, alto - thumb)
        y_thumb = y + round(recorrido * self.desplazamiento / self.maximo)
        return x, y, ancho, alto, y_thumb, thumb

    def _al_tamano(self, evento):
        evento.Skip()
        if self._rearmado:
            return
        self._rearmado = True
        wx.CallAfter(self._rearmar)

    def _rearmar(self):
        self._rearmado = False
        if not lienzo.sigue(self):
            return
        tamano = self.GetClientSize()
        if (tamano.x, tamano.y) == self._medido:
            return
        self._medir()
        self.Refresh(False)

    def _pintar(self, dc, gc, tamano):
        d = self.FromDIP
        if self._medido != (tamano.x, tamano.y):
            self._medir(dc)
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, d(RADIO),
                       _T.field, _T.edge, d(1))
        margen = d(MARGEN_INTERNO)
        ancho_clip = max(1, tamano.x - 2 * margen)
        alto_clip = max(0, tamano.y - 2 * margen)
        dc.SetClippingRegion(margen, margen, ancho_clip, alto_clip)
        gc.Clip(margen, margen, ancho_clip, alto_clip)
        for pieza in self.piezas:
            self._pintar_pieza(dc, gc, pieza, margen)
        gc.ResetClip()
        dc.DestroyClippingRegion()
        self._pintar_barra(gc)

    def _pintar_pieza(self, dc, gc, pieza, margen):
        d = self.FromDIP
        arriba = margen + pieza.y - self.desplazamiento
        if arriba + pieza.alto < margen or arriba > margen + self._cuerpo:
            return
        x = margen + pieza.x
        dc.SetTextForeground(_T.text)
        if pieza.burbuja:
            lienzo.redondo(gc, x, arriba, pieza.ancho, pieza.alto, d(RADIO),
                           _T.soft)
            dc.SetFont(letra.fuente(TAMANO_TEXTO))
            for indice, linea in enumerate(pieza.lineas):
                dc.DrawText(linea, x + d(BURBUJA_MARGEN_X),
                            arriba + d(BURBUJA_MARGEN_Y)
                            + indice * self._alto_linea)
            return
        dc.SetFont(letra.fuente(TAMANO_TEXTO, True))
        dc.DrawText(pieza.titulo, margen, arriba)
        cuerpo_y = arriba + self._alto_titulo + d(SEPARACION_TITULO)
        dc.SetFont(letra.fuente(TAMANO_TEXTO))
        for indice, linea in enumerate(pieza.lineas):
            dc.DrawText(linea, margen, cuerpo_y + indice * self._alto_linea)

    def _pintar_barra(self, gc):
        if self._barra is None:
            return
        x, y, ancho, alto, y_thumb, thumb = self._barra
        lienzo.redondo(gc, x, y, ancho, alto, ancho / 2, _T.edge)
        lienzo.redondo(gc, x, y_thumb, ancho, thumb, ancho / 2,
                       _T.edge_control)

    def _al_rueda(self, evento):
        giro = evento.GetWheelRotation()
        delta = evento.GetWheelDelta() or 120
        if not self.maximo:
            return
        paso = self._alto_linea * LINEAS_RUEDA
        self._mover_a(self.desplazamiento
                      - int(round(giro * paso / delta)))

    def _mover_a(self, valor):
        nuevo = _limitar(valor, self.maximo)
        if nuevo == self.desplazamiento:
            return
        self.desplazamiento = nuevo
        self._barra = self._geometria_barra(self.GetClientSize())
        self.Refresh(False)

    def _al_pulsar(self, evento):
        if self._barra is None:
            return
        x, y, ancho, alto, y_thumb, thumb = self._barra
        d = self.FromDIP
        mx, my = evento.GetX(), evento.GetY()
        if not (x - d(4) <= mx <= x + ancho + d(4) and y <= my <= y + alto):
            return
        if y_thumb <= my <= y_thumb + thumb:
            self._agarre = my - y_thumb
        else:
            self._agarre = thumb // 2
            self._desde_raton(my)
        if not self.HasCapture():
            self.CaptureMouse()
        self._arrastrando = True

    def _al_arrastrar(self, evento):
        if self._arrastrando and evento.LeftIsDown():
            self._desde_raton(evento.GetY())

    def _desde_raton(self, y):
        if self._barra is None:
            return
        _x, barra_y, _ancho, alto, _y_thumb, thumb = self._barra
        recorrido = max(1, alto - thumb)
        pos = _limitar(y - self._agarre - barra_y, recorrido)
        self._mover_a(round(pos * self.maximo / recorrido))

    def _al_soltar(self, evento):
        if not self._arrastrando:
            return
        self._arrastrando = False
        if self.HasCapture():
            self.ReleaseMouse()

    def _al_perder_raton(self, evento):
        self._arrastrando = False


def _fila_dibujada(charla):
    def fila(indice):
        if 0 <= indice < len(charla.partes):
            return fila_ia.fila(*charla.partes[indice])
        return None
    return fila


def _repartir(ventana, visible):
    if ventana.lectura.IsShown() == visible:
        return
    fila = ventana.fila_conversacion
    item_lista = fila.GetItem(ventana.columna_conversacion)
    item_lectura = fila.GetItem(ventana.lectura)
    item_lista.SetProportion(0 if visible else 1)
    item_lectura.SetProportion(1 if visible else 0)
    ventana.lectura.Show(visible)
    fila.Layout()
    ventana.Layout()


def crear(ventana, vs, charla):
    """Crea el rótulo, la lista y el recuadro de la conversación."""
    rotulo = wx.StaticText(ventana, label=_("Con&versación:"))
    lista = wx.ListBox(ventana, style=filas.estilo(),
                       name=_("Conversación"))
    nombre_accesible(lista, _("Conversación"))
    lista.SetMinSize((ventana.FromDIP(300), -1))
    lectura = RecuadroLectura(ventana)
    lectura.Hide()
    columna = wx.BoxSizer(wx.VERTICAL)
    columna.Add(lista, 1, wx.EXPAND)
    fila = wx.BoxSizer(wx.HORIZONTAL)
    fila.Add(columna, 1, wx.EXPAND)
    fila.Add(lectura, 0, wx.EXPAND | wx.LEFT, ventana.FromDIP(16))
    ventana.fila_conversacion = fila
    ventana.columna_conversacion = columna
    acciones = ListaConAcciones(lista, (
        Accion("ver", _("Ver mensaje completo…"),
               lambda: ventana._mostrar_mensaje(), tecla="intro"),
        Accion("copiar", _("Copiar mensaje"),
               lambda: ventana._copiar_mensaje(), tecla="ctrl+c"),
        Accion("guardar", _("Guardar conversación…"),
               lambda: guardar_conv.guardar(ventana, charla),
               tecla="ctrl+s", necesita_elemento=False,
               motivo=lambda: guardar_conv.motivo_vacio(charla)),
    ), _(ventana_ia.FILA_GUIA))
    filas.poner(lista, _fila_dibujada(charla), negrita=True)
    lista.Bind(wx.EVT_LISTBOX,
               lambda _evento: actualizar(ventana, charla))
    formulario.agregar_fila(vs, rotulo, fila)
    vs.GetChildren()[-1].SetProportion(1)
    return rotulo, lista, acciones, lectura


def actualizar(ventana, charla=None):
    """Pone en el recuadro el intercambio del mensaje elegido, o lo oculta."""
    if charla is None:
        charla = ventana._charla
    indice = ventana._lista_acciones.indice()
    if indice is None or indice >= len(charla.partes):
        _repartir(ventana, False)
        return
    ventana.lectura.mostrar(ia_intercambio.de_eleccion(charla.partes, indice))
    _repartir(ventana, True)


def rehacer(ventana):
    """Recarga la lista de la conversación y el recuadro."""
    charla = ventana._charla
    filas_lista = list(charla.filas)
    ventana._lista_acciones.fijar(
        filas_lista, elegido=len(filas_lista) - 1 if filas_lista else None)
    actualizar(ventana, charla)
