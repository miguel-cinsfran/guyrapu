# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Panel flotante para buscar y ejecutar cualquier comando de Guyrapu."""

from __future__ import annotations

from dataclasses import replace

import wx

from guyrapu.core import busqueda_general as core
from guyrapu.core.idioma import N_, _
from guyrapu.ui import (
    buscar_dibujo as dibujo, buscar_medidas as medidas, busqueda_comandos,
    paleta, tecla_escape, temporizador, tema)
from guyrapu.ui.atajos_captura import atajo_legible
from guyrapu.ui.buscar_textos import (
    NO_DISPONIBLE, texto_con_posicion, texto_resultado, texto_resultados,
    texto_sin_nada)
from guyrapu.ui.accesibilidad import (
    anunciar, nombre_accesible)
from guyrapu.ui.lista_acciones import ListaConVacio
from guyrapu.ui.skin import letra, lienzo, pista
from guyrapu.ui.tema import _T
from guyrapu.voice import sound_player as _snd

# Traductores: título del panel para buscar en toda la aplicación.
TITULO, BUSCAR = N_("Buscar en Guyrapu"), N_("Buscar")
# Traductores: títulos de la lista cuando no hay texto escrito.
USADO_RECIENTE, PARA_EMPEZAR = N_("Usado hace poco"), N_("Para empezar")
# Traductores: ayuda bajo la frase sin resultados.
AYUDA_VACIO = N_("Prueba con otra palabra, como voz, música o grabar.")
# Traductores: indicaciones del pie.
PIE_EJECUTAR, PIE_PREFERENCIAS, PIE_QUITAR, PIE_CERRAR = (
    N_("Intro: ejecutar"), N_("Intro: abrir en Preferencias"),
    N_("Supr: eliminar de la lista"), N_("Esc: cerrar"))

_ABIERTA = None
_ESPERA_MS = 300


def resultados_legibles(resultados):
    """Copia los resultados con el atajo listo para leer y dibujar."""
    return [replace(r, atajo=atajo_legible(r.atajo)) for r in resultados]


_PASOS = {wx.WXK_UP: -1, wx.WXK_DOWN: 1,
          wx.WXK_PAGEUP: -dibujo.SALTO, wx.WXK_PAGEDOWN: dibujo.SALTO}


class VentanaBuscar(wx.Dialog):
    """Panel sin barra de título con campo, resultados y pie de teclas."""

    def __init__(self, frame):
        super().__init__(
            frame, title=_(TITULO),
            style=wx.BORDER_NONE | wx.FRAME_NO_TASKBAR,
            name="BuscarEnGuyrapu")
        self._frame = frame
        self._foco_previo = wx.Window.FindFocus()
        self._resultados, self._todos, self._recientes = [], [], []
        self._modo_reciente = self._titulo_visible = False
        self._hover = -1
        self._temporizador = self._ultimo_anunciado = None
        self._ultimo_raton = wx.GetMousePosition()
        self._cerrando = False
        self._silenciando = self._primera = True
        self._x = self._y = self._ancho = 0
        self._crear_controles()
        self._panel._borde_sistema = medidas.aplicar_forma(self)
        paleta.pintar_ventana(self)
        if not tema.ALTO_CONTRASTE:
            dibujo.vestir_panel(self._panel)
            dibujo.vestir_lista(self.lb_resultados)
        self._todos = busqueda_comandos.reunir(frame)
        self._filtrar()
        medidas.acomodar_inicial(self)

    def _crear_controles(self):
        tema._pintar(self, bg=_T.surface)
        self._panel = wx.Panel(self, style=wx.BORDER_NONE, name="PanelBuscar")
        tema._pintar(self._panel, bg=_T.surface)
        self.txt_buscar = wx.TextCtrl(self._panel, style=wx.BORDER_NONE,
                                      name=_(TITULO))
        nombre_accesible(self.txt_buscar, _(TITULO))
        self.txt_buscar.SetFont(letra.fuente(dibujo.LETRA_CAMPO))
        pista.vestir(self.txt_buscar, _(TITULO))
        tema._pintar(self.txt_buscar, bg=_T.surface, fg=_T.text)
        self.lb_resultados = wx.ListBox(
            self._panel, style=wx.LB_SINGLE | wx.BORDER_NONE,
            name=_("Resultados"))
        nombre_accesible(self.lb_resultados, _("Resultados"))
        self.lb_resultados.SetFont(letra.fuente(dibujo.LETRA_NOMBRE))
        tema._pintar(self.lb_resultados, bg=_T.surface, fg=_T.text)
        self.lista_vacia = ListaConVacio(self.lb_resultados, _(TITULO))
        self.lbl_titulo = wx.StaticText(self._panel, label="",
                                        name="TituloResultados")
        self.lbl_pie = wx.StaticText(self._panel, label="", name="PieBuscar")
        self.lbl_titulo.SetFont(letra.fuente(dibujo.TITULO_FUENTE))
        self.lbl_pie.SetFont(letra.fuente(dibujo.LETRA_PIE))
        for etiqueta in (self.lbl_titulo, self.lbl_pie):
            tema._pintar(etiqueta, bg=_T.surface, fg=_T.dim)
        for control in (self.txt_buscar, self.lb_resultados,
                        self.lbl_titulo, self.lbl_pie, self._panel):
            setattr(control, "_piel_propia", True)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.Bind(wx.EVT_ACTIVATE, self._al_ventana)
        self.Bind(wx.EVT_CLOSE, self._al_ventana)
        self.txt_buscar.Bind(wx.EVT_TEXT, self._al_escribir)
        self.txt_buscar.Bind(wx.EVT_KEY_DOWN, self._al_tecla)
        self.lb_resultados.Bind(wx.EVT_KEY_DOWN, self._al_tecla)
        self.lb_resultados.Bind(wx.EVT_CHAR, self._al_escribir_en_lista)
        self.lb_resultados.Bind(wx.EVT_LISTBOX, self._al_cambiar_lista)
        self.lb_resultados.Bind(wx.EVT_MOTION, self._al_mover_mouse)
        self.lb_resultados.Bind(wx.EVT_LEFT_DOWN, self._al_clic)
        self.lb_resultados.Bind(wx.EVT_LEAVE_WINDOW, self._al_mover_mouse)

    def _filtrar(self, elegido=None):
        texto = self.txt_buscar.GetValue()
        self._recientes = busqueda_comandos.cargar_recientes()
        if texto.strip():
            resultados = core.buscar(self._todos, texto, self._recientes)
            titulo = texto_resultados(len(resultados)) if resultados else ""
            frase, ayuda = texto_sin_nada(texto), _(AYUDA_VACIO)
            vacio = f"{frase}. {ayuda}"
            self._modo_reciente = False
        else:
            resultados = core.inicio(self._todos, self._recientes,
                                     busqueda_comandos.claves_iniciales())
            self._modo_reciente = any(
                r.clave in self._recientes for r in resultados)
            titulo = (_(USADO_RECIENTE) if self._modo_reciente
                      else _(PARA_EMPEZAR))
            frase = ayuda = ""
            vacio = titulo
        resultados = resultados_legibles(resultados)
        self._resultados = resultados
        indice = 0 if elegido is None else elegido
        if resultados:
            indice = max(0, min(len(resultados) - 1, indice))
        self._silenciando = True
        try:
            self.lista_vacia.fijar(
                [texto_resultado(r) for r in resultados],
                elegido=indice, vacio=vacio)
        finally:
            self._silenciando = False
        self._ultimo_anunciado = indice if resultados else None
        self._hover = -1
        self.lbl_titulo.SetLabel(titulo)
        self._titulo_visible = bool(titulo)
        lista = self.lb_resultados
        lista._resultados_vista = tuple(resultados)
        lista._consulta_vista = (dibujo.palabras_consulta(texto)
                                 if texto.strip() else [])
        lista._vacia_vista = not resultados
        lista._vacio_frase = frase
        lista._vacio_ayuda = ayuda
        lista._hover_vista = -1
        self._actualizar_pie()
        medidas.reubicar(self)

    def _actualizar_pie(self):
        indice = self.lista_vacia.indice()
        partes = []
        if indice is not None and 0 <= indice < len(self._resultados):
            resultado = self._resultados[indice]
            if resultado.disponible:
                clave = (PIE_PREFERENCIAS if resultado.tipo == "opcion"
                         else PIE_EJECUTAR)
                partes.append(_(clave))
            if (not self.txt_buscar.GetValue().strip()
                    and self._modo_reciente
                    and resultado.clave in self._recientes):
                partes.append(_(PIE_QUITAR))
        self.lbl_pie.SetLabel("    ".join(partes + [_(PIE_CERRAR)]))

    def _al_ventana(self, evento):
        if evento.GetEventType() == wx.wxEVT_CLOSE_WINDOW:
            evento.Veto()
            self._cerrar(restaurar=True)
            return
        evento.Skip()
        if (not evento.GetActive() and not self._cerrando
                and self.IsShown()):
            wx.CallAfter(self._cerrar, False)

    def _cerrar(self, restaurar=True):
        if self._cerrando:
            return
        self._cerrando = True
        self._frenar_resumen()
        self.Unbind(wx.EVT_ACTIVATE)
        self.Unbind(wx.EVT_CLOSE)
        self.Hide()
        global _ABIERTA
        if _ABIERTA is self:
            _ABIERTA = None
        if (restaurar and self._foco_previo is not None
                and lienzo.sigue(self._foco_previo)):
            self._foco_previo.SetFocus()
        wx.CallAfter(self.Destroy)

    def _al_tecla(self, evento):
        codigo = evento.GetKeyCode()
        if tecla_escape.es_escape(codigo):
            self._cerrar(restaurar=True)
            return
        if codigo == wx.WXK_TAB and not (evento.ControlDown()
                                         or evento.AltDown()):
            if wx.Window.FindFocus() is self.lb_resultados:
                self.txt_buscar.SetFocus()
            else:
                self._pasar_a_la_lista(0)
            return
        if codigo in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self._ejecutar_elegido()
            return
        if (codigo in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE)
                and not self.txt_buscar.GetValue()
                and self._quitar_reciente()):
            return
        if codigo in _PASOS:
            self._pasar_a_la_lista(_PASOS[codigo])
            return
        evento.Skip()

    def _pasar_a_la_lista(self, delta):
        # Con el foco en el campo, NVDA repite lo escrito en cada flecha.
        self._frenar_resumen()
        if self._resultados:
            actual = self.lista_vacia.indice() or 0
            self._seleccionar(
                max(0, min(len(self._resultados) - 1, actual + delta)),
                anunciar_cambio=False)
        self.lb_resultados.SetFocus()

    def _al_escribir_en_lista(self, evento):
        codigo = evento.GetUnicodeKey()
        if codigo == wx.WXK_BACK:
            final = self.txt_buscar.GetLastPosition()
            self.txt_buscar.SetFocus()
            self.txt_buscar.Remove(max(0, final - 1), final)
        elif codigo >= wx.WXK_SPACE and codigo != wx.WXK_DELETE:
            self.txt_buscar.SetFocus()
            self.txt_buscar.AppendText(chr(codigo))
        else:
            evento.Skip()

    def _frenar_resumen(self):
        if self._temporizador is not None:
            self._temporizador.Stop()
            self._temporizador = None

    def _seleccionar(self, indice, anunciar_cambio=True):
        if not (0 <= indice < len(self._resultados)):
            return
        self.lb_resultados.SetSelection(indice)
        if wx.Window.FindFocus() is self.lb_resultados:
            self.lb_resultados.EnsureVisible(indice)
        self._hover = -1
        self._actualizar_pie()
        self.lb_resultados.Refresh()
        if (anunciar_cambio
                and wx.Window.FindFocus() is self.txt_buscar):
            self._anunciar_resultado(indice)

    def _anunciar_resultado(self, indice):
        if 0 <= indice < len(self._resultados):
            self._ultimo_anunciado = indice
            anunciar(texto_con_posicion(
                self._resultados[indice], indice, len(self._resultados)),
                a_la_vista=False)

    def _al_cambiar_lista(self, evento):
        seleccion = self.lb_resultados.GetSelection()
        if (not self._silenciando and 0 <= seleccion < len(self._resultados)
                and seleccion != self._ultimo_anunciado):
            if wx.Window.FindFocus() is self.txt_buscar:
                self._anunciar_resultado(seleccion)
            else:
                self._ultimo_anunciado = seleccion
            self._actualizar_pie()
            self.lb_resultados.Refresh()
        evento.Skip()

    def _al_escribir(self, evento):
        self._filtrar()
        self._frenar_resumen()
        self._temporizador = temporizador.una_vez(
            self, _ESPERA_MS, self._avisar_resumen)
        evento.Skip()

    def _avisar_resumen(self):
        self._temporizador = None
        texto = self.txt_buscar.GetValue()
        if not texto.strip():
            return
        if not self._resultados:
            anunciar(texto_sin_nada(texto), a_la_vista=False)
            return
        resumen = texto_resultados(len(self._resultados))
        anunciar(f"{resumen}. {texto_resultado(self._resultados[0])}",
                 a_la_vista=False)

    def _quitar_reciente(self) -> bool:
        indice = self.lista_vacia.indice()
        if (indice is None or not self._modo_reciente
                or not (0 <= indice < len(self._resultados))):
            return False
        clave = self._resultados[indice].clave
        if clave not in self._recientes:
            return False
        busqueda_comandos.quitar(clave)
        self._filtrar(elegido=indice)
        if self._resultados:
            self._anunciar_resultado(min(indice, len(self._resultados) - 1))
        return True

    def _ejecutar_elegido(self):
        indice = self.lista_vacia.indice()
        if indice is None or not (0 <= indice < len(self._resultados)):
            return
        resultado = self._resultados[indice]
        if not resultado.disponible:
            _snd.reproducir("aviso")
            anunciar(_(NO_DISPONIBLE), a_la_vista=False)
            return
        self._cerrar(restaurar=True)
        busqueda_comandos.ejecutar(self._frame, resultado)

    def _al_mover_mouse(self, evento):
        if evento.GetEventType() == wx.wxEVT_LEAVE_WINDOW:
            indice = -1
        elif self._resultados:
            punto = self.lb_resultados.ClientToScreen(evento.GetPosition())
            if punto == self._ultimo_raton:
                evento.Skip()
                return
            self._ultimo_raton = punto
            indice = self.lb_resultados.HitTest(evento.GetPosition())
            if indice == wx.NOT_FOUND:
                indice = -1
        else:
            indice = -1
        if indice != self._hover:
            self._hover = indice
            self.lb_resultados._hover_vista = indice
            if indice >= 0 and indice != self.lista_vacia.indice():
                self._seleccionar(indice)
            self._hover = indice
            self.lb_resultados._hover_vista = indice
            self.lb_resultados.Refresh(False)
        evento.Skip()

    def _al_clic(self, evento):
        if self._resultados:
            indice = self.lb_resultados.HitTest(evento.GetPosition())
        else:
            indice = wx.NOT_FOUND
        if indice == wx.NOT_FOUND:
            evento.Skip()
            return
        if indice != self.lista_vacia.indice():
            self._seleccionar(indice)
        self._ejecutar_elegido()

    def _anunciar_apertura(self):
        titulo = self.lbl_titulo.GetLabel()
        if self._resultados:
            titulo = f"{titulo}. {texto_resultado(self._resultados[0])}"
        anunciar(titulo, urgente=False, a_la_vista=False)


def abrir(frame):
    """Abre el panel o trae al frente el que ya está a la vista."""
    global _ABIERTA
    if (_ABIERTA is not None and _ABIERTA and _ABIERTA.IsShown()
            and _ABIERTA.GetParent() is frame):
        _ABIERTA.Raise()
        _ABIERTA.txt_buscar.SetFocus()
        return _ABIERTA
    foco = wx.Window.FindFocus()
    ventana = VentanaBuscar(frame)
    ventana._foco_previo = foco
    _ABIERTA = ventana
    ventana.Show()
    ventana.Raise()
    ventana.txt_buscar.SetFocus()
    ventana._anunciar_apertura()
    return ventana


def cerrar():
    """Cierra el panel abierto, si lo hay, sin tocar el foco."""
    global _ABIERTA
    if _ABIERTA is not None and _ABIERTA:
        _ABIERTA._cerrar(restaurar=False)
    _ABIERTA = None
