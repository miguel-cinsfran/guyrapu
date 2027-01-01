# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Banda de estado común: círculo con icono, textos y barra de avance."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import formulario, tema
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.guy import laminas
from guyrapu.ui.skin import iconos_riel, letra, lienzo
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

NORMAL = "normal"
VIVO = "vivo"
AVISO = "aviso"
APAGADO = "apagado"

_COLOR_VIVO = "#5CCFC0"
_COLOR_AVISO = "#FF8F85"
# El texto termina donde empieza la rama: su fondo la cortaría.
ANCHO_RAMA = 190
MARGEN = formulario.MARGEN


class Banda(wx.Panel):
    """Banda de estado que no recibe el foco ni tiene reloj propio."""

    ALTO_MINIMO = 76
    CON_RAMA = False

    def __init__(self, padre, icono):
        super().__init__(padre, name="")
        self._icono_nombre = icono
        self._tono = NORMAL
        self._avance = None
        self._clave = None
        self._titular_completo = ""
        self._detalle_completo = ""
        self._rama_mapa = None
        self._rama_cargada = False
        if not tema.ALTO_CONTRASTE:
            self.SetBackgroundColour(_T.rail)
        self._titular = wx.StaticText(
            self, style=wx.ST_NO_AUTORESIZE, name="")
        self._detalle = wx.StaticText(
            self, style=wx.ST_NO_AUTORESIZE, name="")
        self._titular.SetFont(letra.fuente(20, True))
        self._detalle.SetFont(letra.fuente(15))
        if not tema.ALTO_CONTRASTE:
            for texto in (self._titular, self._detalle):
                texto.SetBackgroundColour(_T.rail)
            self._titular.SetForegroundColour(_T.rail_t)
            self._detalle.SetForegroundColour(_T.rail_dim)
        self._crear_textos()
        self.Bind(wx.EVT_SIZE, self._al_redimensionar)
        lienzo.lienzo(self, self._pintar)
        self.poner("", "")

    def AcceptsFocus(self):
        # `SetCanFocus(False)` no alcanza en un wx.Panel: sigue en el Tab.
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def AcceptsFocusRecursively(self):
        return False

    def _crear_textos(self):
        dc = wx.ClientDC(self)
        dc.SetFont(self._titular.GetFont())
        alto_titular = dc.GetCharHeight()
        dc.SetFont(self._detalle.GetFont())
        alto_detalle = dc.GetCharHeight()
        self._alto_lineas = (alto_titular, alto_detalle)
        # El alto cuenta los dos renglones: sin detalle, la página no salta.
        alto = max(self.FromDIP(self.ALTO_MINIMO),
                   alto_titular + self.FromDIP(4) + alto_detalle
                   + self.FromDIP(24))
        self._alto = alto
        self.SetMinSize((self.FromDIP(1), alto))

    def poner(self, titulo, detalle="", avance=None, tono=NORMAL):
        """Cambia lo que muestra la banda; solo repinta si algo cambió."""
        clave = (titulo, detalle, avance, tono)
        if clave == self._clave:
            return
        self._clave = clave
        self._tono = tono
        self._avance = avance
        self._titular_completo = titulo or ""
        self._detalle_completo = detalle or ""
        self.ajustar_textos()
        self.Refresh(False)

    def _reserva_derecha(self):
        return self.FromDIP(ANCHO_RAMA if self.CON_RAMA else MARGEN)

    def ancho_de_textos(self):
        """Lo que queda para el titular y el detalle entre el icono y la derecha."""
        return max(1, self.GetClientSize().width - self.FromDIP(80)
                   - self._reserva_derecha())

    def _hueco_derecha_titular(self):
        return 0

    def _colocar_extra_titular(self, x, y, alto_titular, ancho_titular):
        """Lugar para un accesorio a la derecha del titular."""

    def ajustar_textos(self):
        ancho = self.GetClientSize().width
        ancho_texto = self.ancho_de_textos()
        ancho_titular = max(
            1, ancho_texto - self._hueco_derecha_titular())
        dc = wx.ClientDC(self)
        for control, texto, ancho_linea in (
                (self._titular, self._titular_completo, ancho_titular),
                (self._detalle, self._detalle_completo, ancho_texto)):
            dc.SetFont(control.GetFont())
            corto = wx.Control.Ellipsize(
                texto, dc, wx.ELLIPSIZE_END, ancho_linea)
            control.SetLabel(corto)
            nombre_accesible(control, texto)
        self._colocar_textos(ancho, self.GetClientSize().height)

    def _colocar_textos(self, ancho, alto):
        x = self.FromDIP(80)
        ancho_texto = self.ancho_de_textos()
        ancho_titular = max(
            1, ancho_texto - self._hueco_derecha_titular())
        alto_titular, alto_detalle = self._alto_lineas
        separacion = self.FromDIP(4)
        if self._detalle_completo:
            total = alto_titular + separacion + alto_detalle
            y = max(0, (alto - total) // 2)
            self._titular.SetSize(x, y, ancho_titular, alto_titular)
            self._detalle.Show(True)
            self._detalle.SetSize(
                x, y + alto_titular + separacion, ancho_texto, alto_detalle)
        else:
            y = max(0, (alto - alto_titular) // 2)
            self._titular.SetSize(x, y, ancho_titular, alto_titular)
            self._detalle.Show(False)
        self._colocar_extra_titular(x, y, alto_titular, ancho_titular)

    def _al_redimensionar(self, evento):
        evento.Skip()
        self.ajustar_textos()
        self.Refresh(False)

    def _color(self, valor):
        return wx.Colour(valor) if isinstance(valor, str) else valor

    def _debe_dibujar_rama(self, ancho):
        return self.CON_RAMA

    def _rama(self):
        if not self._rama_cargada:
            self._rama_cargada = True
            try:
                _x, _y, ancho, _alto = laminas.zona("alta_rosa_dia")
                self._rama_mapa = laminas.mapa(
                    "alta_rosa_dia", self.FromDIP(ANCHO_RAMA) / ancho)
            except Exception as error:
                logger.debug("No se pudo dibujar la rama de la banda: %s", error)
                self._rama_mapa = None
        return self._rama_mapa

    def _pintar(self, dc, gc, tamano):
        if tema.ALTO_CONTRASTE:
            self._pintar_barra(gc, tamano, True)
            return
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.rail))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
        rama = self._rama() if self._debe_dibujar_rama(tamano.x) else None
        if rama is not None:
            dc.DrawBitmap(rama, tamano.x - rama.GetWidth(),
                          -self.FromDIP(34), True)
        self._pintar_circulo(dc, gc, tamano)
        self._pintar_barra(gc, tamano, False)

    def _pintar_circulo(self, dc, gc, tamano):
        diametro = self.FromDIP(44)
        x = self.FromDIP(MARGEN)
        y = (tamano.y - diametro) // 2
        lado = self.FromDIP(24)
        ix = x + (diametro - lado) // 2
        iy = y + (diametro - lado) // 2
        if self._tono == VIVO:
            relleno, color_icono, nombre = _COLOR_VIVO, _T.rail, self._icono_nombre
        elif self._tono == AVISO:
            relleno, color_icono, nombre = _COLOR_AVISO, _T.rail, "warning"
        elif self._tono == APAGADO:
            relleno, color_icono, nombre = None, _T.rail_dim, self._icono_nombre
        else:
            relleno, color_icono, nombre = _T.rail_on, _T.rail_t, self._icono_nombre
        if relleno is None:
            gc.SetBrush(wx.TRANSPARENT_BRUSH)
            gc.SetPen(gc.CreatePen(
                wx.GraphicsPenInfo(_T.rail_dim).Width(self.FromDIP(2))))
            borde = self.FromDIP(1)
            gc.DrawEllipse(x + borde, y + borde,
                           diametro - 2 * borde, diametro - 2 * borde)
        else:
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(self._color(relleno)))
            gc.DrawEllipse(x, y, diametro, diametro)
        bitmap = iconos_riel.icono(nombre, color_icono, lado)
        dc.DrawBitmap(bitmap, ix, iy, True)
        if self._tono == APAGADO:
            gc.SetPen(gc.CreatePen(
                wx.GraphicsPenInfo(_T.rail_dim).Width(self.FromDIP(2))))
            gc.StrokeLine(ix, iy, ix + lado, iy + lado)

    def _pintar_barra(self, gc, tamano, sistema):
        if self._avance is None:
            return
        alto = self.FromDIP(4)
        y = tamano.y - alto
        if sistema:
            pista = wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)
            relleno = wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT)
        else:
            pista = _T.rail_on
            relleno = self._color(_COLOR_VIVO)
        try:
            valor = max(0.0, min(1.0, float(self._avance)))
        except (TypeError, ValueError):
            valor = 0.0
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(pista))
        gc.DrawRectangle(0, y, tamano.x, alto)
        ancho = round(tamano.x * valor)
        if ancho > 0:
            gc.SetBrush(wx.Brush(relleno))
            gc.DrawRectangle(0, y, ancho, alto)
