# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La conversación de Preguntar a la IA y el recuadro del mensaje elegido."""

from __future__ import annotations

import wx

from guyrapu.ai import ventana_ia
from guyrapu.core.idioma import _
from guyrapu.ui import fila_ia, formulario
from guyrapu.ui import ia_guardar_conversacion as guardar_conv
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.skin import filas, letra, lienzo, vacio
from guyrapu.ui.tema import _T

MARGEN_INTERNO = 20
SEPARACION_TITULO = 8
RADIO = 8
ANCHO_BARRA = 8
SEPARACION_BARRA = 8
LINEAS_RUEDA = 3
ALTO_MINIMO_BARRA = 24


def _limitar(valor, maximo):
    return max(0, min(valor, maximo))


class RecuadroLectura(wx.Panel):
    """El mensaje elegido entero, al lado de la lista; no recibe el foco."""

    def __init__(self, parent):
        super().__init__(parent, name="LecturaIA")
        self.titulo = ""
        self.texto = ""
        self.lineas = []
        self.desplazamiento = 0
        self.maximo = 0
        self._alto_linea = 1
        self._alto_titulo = 1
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

    def mostrar(self, titulo, texto):
        """Muestra un mensaje y vuelve el desplazamiento arriba."""
        self.titulo = titulo
        self.texto = texto
        self.desplazamiento = 0
        self._medir()
        self.Refresh(False)

    def _medir(self, dc=None):
        tamano = self.GetClientSize()
        d = self.FromDIP
        margen = d(MARGEN_INTERNO)
        visible = max(1, tamano.y - 2 * margen)
        ancho_interno = max(1, tamano.x - 2 * margen)
        if dc is None:
            dc = wx.ClientDC(self)
        dc.SetFont(letra.fuente(17, True))
        alto_titulo = dc.GetCharHeight()
        dc.SetFont(letra.fuente(17))
        alto_linea = dc.GetCharHeight()
        cuerpo = max(1, visible - alto_titulo - d(SEPARACION_TITULO))
        lineas = vacio.envolver(dc, self.texto, ancho_interno)
        if len(lineas) * alto_linea > cuerpo:
            ancho_texto = max(
                1, ancho_interno - d(ANCHO_BARRA + SEPARACION_BARRA))
            lineas = vacio.envolver(dc, self.texto, ancho_texto)
        self.lineas = lineas
        self._alto_titulo = alto_titulo
        self._alto_linea = alto_linea
        self._cuerpo = cuerpo
        self.maximo = max(0, len(lineas) * alto_linea - cuerpo)
        self.desplazamiento = _limitar(self.desplazamiento, self.maximo)
        self._medido = (tamano.x, tamano.y)
        self._barra = self._geometria_barra(tamano)

    def _geometria_barra(self, tamano):
        if self.maximo <= 0:
            return None
        d = self.FromDIP
        ancho = d(ANCHO_BARRA)
        x = tamano.x - d(MARGEN_INTERNO) - ancho
        y = d(MARGEN_INTERNO) + self._alto_titulo + d(SEPARACION_TITULO)
        alto = self._cuerpo
        total = len(self.lineas) * self._alto_linea
        thumb = max(d(ALTO_MINIMO_BARRA),
                    round(alto * self._cuerpo / max(1, total)))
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
                       _T.surface, _T.edge, d(1))
        margen = d(MARGEN_INTERNO)
        dc.SetFont(letra.fuente(17, True))
        dc.SetTextForeground(_T.text)
        dc.DrawText(self.titulo, margen, margen)
        cuerpo_y = margen + self._alto_titulo + d(SEPARACION_TITULO)
        ancho_clip = max(1, tamano.x - 2 * margen)
        alto_clip = max(0, tamano.y - margen - cuerpo_y)
        dc.SetClippingRegion(margen, cuerpo_y, ancho_clip, alto_clip)
        dc.SetFont(letra.fuente(17))
        for indice, linea in enumerate(self.lineas):
            y = cuerpo_y + indice * self._alto_linea - self.desplazamiento
            if y + self._alto_linea < cuerpo_y or y > cuerpo_y + alto_clip:
                continue
            dc.DrawText(linea, margen, y)
        dc.DestroyClippingRegion()
        self._pintar_barra(gc)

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
    """Pone en el recuadro el mensaje elegido, o lo oculta si no hay."""
    if charla is None:
        charla = ventana._charla
    indice = ventana._lista_acciones.indice()
    if indice is None or indice >= len(charla.partes):
        _repartir(ventana, False)
        return
    tipo, texto = charla.partes[indice]
    fila = fila_ia.fila(tipo, texto)
    ventana.lectura.mostrar(fila.principal, texto)
    _repartir(ventana, True)


def rehacer(ventana):
    """Recarga la lista de la conversación y el recuadro."""
    charla = ventana._charla
    filas_lista = list(charla.filas)
    ventana._lista_acciones.fijar(
        filas_lista, elegido=len(filas_lista) - 1 if filas_lista else None)
    actualizar(ventana, charla)
