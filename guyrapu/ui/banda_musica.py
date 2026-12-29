# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Banda de abajo de la ventana de música, con lo que suena y sus mandos."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.music import anuncios, vista
from guyrapu.ui import banda, tema
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.skin import iconos_fila, lienzo
from guyrapu.ui.tema import _T

ANTERIOR = N_("Canción anterior")
REPRODUCIR = N_("Reproducir o pausar")
SIGUIENTE = N_("Siguiente canción")
_INTERVALO = 1000
_ANCHO_MANDOS = 144


def _mmss(ms):
    return vista.texto_duracion(ms) or "0:00"


def textos(estado, tiempo_ms):
    """Lo que muestra la banda: título, detalle y avance de 0 a 1."""
    if estado is None or estado.actual is None or estado.terminado:
        return _(anuncios.TEXTO_SIN_TEMA), "", None
    tema_actual = estado.actual
    titulo = vista.nombre_tema(tema_actual, False)
    posicion = _mmss(tiempo_ms)
    duracion = vista.texto_duracion(tema_actual.duracion_ms)
    if duracion:
        tiempo = _("{posicion} de {duracion}").format(
            posicion=posicion, duracion=duracion)
        avance = max(0.0, min(
            1.0, (tiempo_ms or 0) / tema_actual.duracion_ms))
        detalle = ", ".join(
            parte for parte in (tema_actual.artista, tiempo) if parte)
    else:
        avance = None
        detalle = posicion
    if estado.pausado:
        detalle = f"{_('En pausa')}: {detalle}" if detalle else _("En pausa")
    return titulo, detalle, avance


def _dibujar_simbolo(dc, gc, simbolo, x, y, lado, color):
    if simbolo in ("play", "pause"):
        dc.DrawBitmap(iconos_fila.icono(simbolo, color, lado), x, y, True)
        return
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(color))
    ancho = lado * 0.9
    margen = (lado - ancho) / 2
    for indice in range(2):
        x0 = x + margen + indice * ancho * 0.5
        if simbolo == "anterior":
            puntos = ((x0 + ancho * 0.5, y + lado * 0.2),
                      (x0, y + lado * 0.5),
                      (x0 + ancho * 0.5, y + lado * 0.8))
        else:
            puntos = ((x0, y + lado * 0.2),
                      (x0 + ancho * 0.5, y + lado * 0.5),
                      (x0, y + lado * 0.8))
        ruta = gc.CreatePath()
        ruta.MoveToPoint(*puntos[0])
        ruta.AddLineToPoint(*puntos[1])
        ruta.AddLineToPoint(*puntos[2])
        ruta.CloseSubpath()
        gc.FillPath(ruta)


class _BotonMando(wx.Button):
    """Mando redondo con símbolo; en alto contraste queda el botón nativo."""

    def __init__(self, padre, nombre, simbolo, centro=False):
        super().__init__(padre, label=nombre, name=nombre)
        self.simbolo = simbolo
        self._simbolo = simbolo
        self._centro = centro
        self._medido = True
        self._vestido = True
        nombre_accesible(self, nombre)
        if tema.ALTO_CONTRASTE:
            return
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        lienzo.lienzo(self, self._pintar)
        lienzo.al_cambiar(self, *lienzo.RATON, *lienzo.FOCO)

    def poner_simbolo(self, simbolo):
        if simbolo == self._simbolo:
            return
        self.simbolo = self._simbolo = simbolo
        if not tema.ALTO_CONTRASTE:
            self.Refresh(False)

    def _pintar(self, dc, gc, tamano):
        diametro = min(tamano.x, tamano.y)
        relleno = None
        if self._centro:
            relleno = _T.rail_t
        elif self.GetScreenRect().Contains(wx.GetMousePosition()):
            relleno = _T.rail_on
        if relleno is not None:
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(relleno))
            gc.DrawEllipse(0, 0, diametro, diametro)
        color = _T.rail if self._centro else _T.rail_t
        lado = self.FromDIP(20)
        _dibujar_simbolo(
            dc, gc, self._simbolo, (tamano.x - lado) // 2,
            (tamano.y - lado) // 2, lado, color)
        if self.HasFocus():
            grosor = self.FromDIP(2)
            anillo = _T.accent if self._centro else _T.rail_t
            gc.SetBrush(wx.TRANSPARENT_BRUSH)
            gc.SetPen(gc.CreatePen(
                wx.GraphicsPenInfo(anillo).Width(grosor)))
            gc.DrawEllipse(grosor / 2, grosor / 2,
                           tamano.x - grosor, tamano.y - grosor)


class BandaMusica(banda.Banda):
    """Banda de música: qué suena, por dónde va y los tres mandos."""

    ALTO_MINIMO = 88

    def __init__(self, padre, control):
        super().__init__(padre, "music-notes")
        self.SetName("BandaMusica")
        self._control = control
        self._cerrada = False
        self.btn_anterior = _BotonMando(
            self, _(ANTERIOR), "anterior")
        self.btn_reproducir = _BotonMando(
            self, _(REPRODUCIR), "play", centro=True)
        self.btn_siguiente = _BotonMando(
            self, _(SIGUIENTE), "siguiente")
        self.btn_anterior.Bind(
            wx.EVT_BUTTON, lambda _evento: self._control.anterior())
        self.btn_reproducir.Bind(
            wx.EVT_BUTTON, lambda _evento: self._control.reproducir_o_pausar())
        self.btn_siguiente.Bind(
            wx.EVT_BUTTON, lambda _evento: self._control.siguiente())
        self._timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._al_tiempo, self._timer)
        self.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        arriba = self.GetTopLevelParent()
        if arriba is not None and arriba is not self:
            arriba.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self._colocar_mandos(*self.GetClientSize())
        self.refrescar()

    def AcceptsFocusFromKeyboard(self):
        # La banda común deja fuera del Tab también lo que contiene. Así el
        # Tab entra y para en los mandos, no en el panel.
        return True

    def _reserva_derecha(self):
        return self.FromDIP(banda.ANCHO_RAMA + _ANCHO_MANDOS)

    def _colocar_textos(self, ancho, alto):
        super()._colocar_textos(ancho, alto)
        if getattr(self, "btn_anterior", None) is not None:
            self._colocar_mandos(ancho, alto)

    def _colocar_mandos(self, ancho, alto):
        botones = (self.btn_anterior, self.btn_reproducir,
                   self.btn_siguiente)
        if tema.ALTO_CONTRASTE:
            medidas = [(boton.GetBestSize().width,
                        boton.GetBestSize().height) for boton in botones]
            total = sum(ancho_boton for ancho_boton, _alto in medidas)
            total += 2 * self.FromDIP(8)
            x = max(0, ancho - self.FromDIP(banda.ANCHO_RAMA) - total)
            for boton, (ancho_boton, alto_boton) in zip(botones, medidas):
                boton.SetSize(x, max(0, (alto - alto_boton) // 2),
                              ancho_boton, alto_boton)
                x += ancho_boton + self.FromDIP(8)
            return
        diametros = (40, 48, 40)
        ancho_total = self.FromDIP(40 + 8 + 48 + 8 + 40)
        x = max(0, ancho - self.FromDIP(banda.ANCHO_RAMA) - ancho_total)
        for boton, diametro in zip(botones, diametros):
            lado = self.FromDIP(diametro)
            boton.SetMinSize((lado, lado))
            boton.SetSize(x, (alto - lado) // 2, lado, lado)
            x += lado + self.FromDIP(8)

    def _tiempo(self):
        lee = getattr(self._control, "tiempo_ms", None)
        return lee() if callable(lee) else None

    def _suena(self):
        estado = self._control.estado()
        return bool(estado is not None and estado.actual is not None
                    and not estado.terminado and not estado.pausado)

    def refrescar(self):
        estado = self._control.estado()
        titulo, detalle, avance = textos(estado, self._tiempo())
        if estado is None or estado.actual is None or estado.terminado:
            tono = banda.APAGADO
        elif estado.pausado:
            tono = banda.NORMAL
        else:
            tono = banda.VIVO
        self.poner(titulo, detalle, avance, tono)
        suena = bool(estado is not None and estado.actual is not None
                     and not estado.terminado and not estado.pausado)
        self.btn_reproducir.poner_simbolo("pause" if suena else "play")
        self._ajustar_timer()

    def _ajustar_timer(self):
        if self._cerrada:
            return
        if self._suena() and self.IsShownOnScreen():
            if not self._timer.IsRunning():
                self._timer.Start(_INTERVALO)
        elif self._timer.IsRunning():
            self._timer.Stop()

    def _al_tiempo(self, evento=None):
        if not self._suena():
            if self._timer.IsRunning():
                self._timer.Stop()
            return
        self.refrescar()

    def _al_mostrar_ocultar(self, evento):
        evento.Skip()
        self._ajustar_timer()

    def _al_destruir(self, evento):
        self.detener()
        evento.Skip()

    def detener(self):
        """Detiene el reloj de la banda."""
        self._cerrada = True
        if self._timer.IsRunning():
            self._timer.Stop()
