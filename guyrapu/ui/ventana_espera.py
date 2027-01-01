# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana común para una operación larga, con su sonido de espera.

Su única razón para cambiar es cómo se ve y se oye una espera: el estado en
un campo de texto que se puede leer, Cancelar mientras trabaja y el sonido
«espera» cada dos segundos. Corre el trabajo en su hilo y, desde ahí, se
llama a la ventana solo a través de `wx.CallAfter`.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import formulario, paleta, texto_a_medida
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.skin import linea_espera

_PROPIEDADES_TEXTO = wx.TE_MULTILINE | wx.TE_READONLY


class VentanaEspera(wx.Dialog):
    """El avance de una operación larga, con Cancelar si se puede cortar."""

    def __init__(self, padre, titulo, texto_inicial, parada=None,
                 al_usar=None):
        super().__init__(padre, title=titulo, name="VentanaEspera")
        self._parada = parada
        self._al_usar = al_usar
        self._terminada = False
        self._destruida = False
        self._uso_pedido = False
        self._btn = None
        self._btn_usar = None
        self._crear_controles(titulo, texto_inicial)
        paleta.pintar_ventana(self)
        texto_a_medida.a_medida(self.txt_estado, 2, 8)
        self.txt_estado._piso_alto = self.txt_estado.GetMinSize().height
        self.txt_estado._al_cambiar_alto = self._al_cambiar_alto_estado
        self._acomodar_alto()
        self._espera = EsperaSonora(self)
        self.Bind(wx.EVT_CLOSE, self._al_cerrar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        self._espera.empezar()

    def _crear_controles(self, titulo, texto_inicial):
        self._panel = wx.Panel(self, name="PanelEspera")
        self.txt_estado = wx.TextCtrl(
            self._panel, style=_PROPIEDADES_TEXTO, name=titulo)
        nombre_accesible(self.txt_estado, titulo)
        self.txt_estado.SetValue(texto_inicial)
        self._linea = linea_espera.LineaEspera(self._panel)
        if self._al_usar is not None:
            self._btn_usar = self._crear_boton_usar()
            self._btn_usar.Hide()
        if self._parada is not None:
            self._btn = self._crear_boton(_("&Cancelar"))
        self._armar()
        self.Centre()
        self.txt_estado.SetFocus()

    def _al_cambiar_alto_estado(self, _alto):
        self._acomodar_alto(solo_crecer=True)

    def _acomodar_alto(self, solo_crecer=False):
        sizer = self.GetSizer()
        if sizer is None:
            return
        ancho_min, alto_min = sizer.CalcMin()
        borde = self.GetSize().height - self.GetClientSize().height
        alto = min(alto_min, formulario.ALTO_MAXIMO - max(0, borde))
        actual = self.GetClientSize()
        if solo_crecer:
            if alto <= actual.height:
                return
            ancho = actual.width
        else:
            ancho = max(formulario.ANCHO_MINIMO, ancho_min)
        if (ancho, alto) != (actual.width, actual.height):
            self.SetClientSize((ancho, alto))
        self._panel.Layout()
        self.Layout()

    def _armar(self):
        for sizer in (self._panel.GetSizer(), self.GetSizer()):
            if sizer is not None:
                sizer.Clear(delete_windows=False)
        caja = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(caja, None, self.txt_estado)
        formulario.agregar_bloque(caja, self._linea)
        botones = [boton for boton in (self._btn_usar, self._btn)
                   if boton is not None and boton.IsShown()]
        if botones:
            formulario.agregar_pie(caja, botones)
        formulario.ajustar_tamano(self, self._panel, caja)

    def _crear_boton(self, etiqueta):
        control = wx.Button(self._panel, wx.ID_CANCEL, etiqueta,
                            name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(control, control.GetName())
        control.Bind(wx.EVT_BUTTON, self._al_boton)
        return control

    def _crear_boton_usar(self):
        etiqueta = _("&Usar esta voz")
        control = wx.Button(self._panel, wx.ID_OK, etiqueta,
                            name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(control, control.GetName())
        control.Bind(wx.EVT_BUTTON, self._al_usar_uso)
        return control

    def correr(self, trabajo, nombre):
        def ejecutar():
            try:
                trabajo()
            except Exception:
                try:
                    wx.CallAfter(self._fallo_inesperado)
                except RuntimeError:
                    pass
                raise
        try:
            diagnostico.crear_hilo(ejecutar, nombre).start()
            self.ShowModal()
        finally:
            self._destruida = True
            self.Destroy()
        if self._uso_pedido and self._al_usar is not None:
            self._al_usar()

    def _fallo_inesperado(self):
        if self._terminada or self._destruida or not self:
            return
        try:
            self.terminar(_(
                "Ocurrió un error inesperado y no se pudo terminar. Vuelve "
                "a intentarlo."), error=True)
        except RuntimeError:
            pass

    def estado(self, texto):
        self.txt_estado.SetValue(texto)
        anunciar(texto)

    def _al_boton(self, _evento):
        if self._terminada:
            self.EndModal(wx.ID_CANCEL)
        else:
            self._cancelar()

    def _cancelar(self):
        if self._parada is None or self._parada.is_set():
            return
        self._parada.set()
        self._espera.detener()
        frase = _("Cancelando…")
        self.txt_estado.SetValue(frase)
        anunciar(frase)

    def terminar(self, texto, error=False, listo=None):
        self._terminada = True
        self._espera.terminar("error" if error else "listo")
        self._linea.terminar(error=error)
        self.txt_estado.SetValue(texto)
        anunciar(texto)
        if listo is None:
            listo = not error
        self._poner_cerrar(usar=listo and self._al_usar is not None)

    def _al_usar_uso(self, _evento):
        self._uso_pedido = True
        self.EndModal(wx.ID_OK)

    def _poner_cerrar(self, usar=False):
        creado = self._btn is None
        if creado:
            self._btn = self._crear_boton(_("&Cerrar"))
        else:
            self._btn.SetLabel(_("&Cerrar"))
            nombre_accesible(self._btn, nombre_de_etiqueta(_("&Cerrar")))
            self._btn.Enable()
        mostrar = False
        if self._btn_usar is not None:
            if usar != self._btn_usar.IsShown():
                self._btn_usar.Show(usar)
                mostrar = True
            if usar:
                self._btn_usar.SetDefault()
        if creado or mostrar:
            self._armar()
            self._panel.Layout()
            self.Layout()
        (self._btn_usar if usar else self._btn).SetFocus()

    def _al_cerrar(self, evento):
        self._destruida = True
        self._espera.detener()
        evento.Skip()

    def _al_destruir(self, evento):
        self._destruida = True
        self._espera.detener()
        evento.Skip()
