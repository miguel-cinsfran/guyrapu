# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El riel de la ventana principal: Guy, estado y accesos directos."""

from __future__ import annotations

import wx

from guyrapu.capture import deteccion
from guyrapu.core.idioma import _
from guyrapu.ui import (
    barra_escondida, guy_en_la_app, menu_de_columna, riel_estado, riel_foco,
    riel_secciones, riel_voz, tema)
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.guy.boton import BotonGuy
from guyrapu.ui.skin import iconos_vivos, letra
from guyrapu.ui.skin import riel as piel_riel
from guyrapu.ui.tema import _T, _pintar
from guyrapu.voice import sound_player as _snd

ANCHO = 236
ANCHO_TIRA = 56
CORTE_OCULTO = 880
ALTO_GUY_MIN = 160
ALTO_GUY_MAX = 330


class _BotonGuy(riel_foco.Enfocable, BotonGuy):
    pass


class _BotonRiel(riel_foco.Enfocable, wx.Button):
    pass


def _transmitiendo(frame):
    if getattr(frame, "_obs_transmitiendo", False):
        return True
    if getattr(frame, "_supervisor", None):
        return True
    try:
        vigilante = getattr(frame, "_obs_vigilante", None)
        estado = vigilante.estado() if vigilante is not None else None
        if estado is None:
            return False
        return bool((getattr(estado, "transmision", None) or {}).get(
            "outputActive"))
    except Exception:
        return False


def _hay_chat(frame):
    sesion = getattr(frame, "sesion", None)
    if sesion is None:
        return False
    return bool(getattr(sesion, "live_chat_id", "")
                or getattr(sesion, "tipo_video", "") == deteccion.LIVE)


class Riel:
    """Los dos paneles del riel y su puesta al día."""

    def __init__(self, frame, panel, hs, vs):
        self._frame = frame
        self._panel = panel
        self._d = panel.FromDIP
        self._en_tira = False
        self._situacion = None
        self._texto = None
        self._guy_texto = None
        self._voz_texto = None
        self._voz_mostrado = None
        self._guy_app = None
        self._alto_boton = riel_secciones.ALTO_BOTON
        self._crear_contenedor()
        self.fila_voz = riel_voz.armar(
            frame, self.contenedor, self.poner_al_dia)
        self._crear_guy()
        self._crear_secciones()
        riel_sizer = wx.BoxSizer(wx.VERTICAL)
        riel_sizer.Add(self.panel_guy, 0, wx.EXPAND)
        riel_sizer.Add(self.fila_voz.panel, 0, wx.EXPAND | wx.BOTTOM,
                       self._d(12))
        riel_sizer.Add(self.panel_secciones, 1, wx.EXPAND)
        self.contenedor.SetSizer(riel_sizer)
        hs.Add(self.contenedor, 0, wx.EXPAND)
        hs.Add(vs, 1, wx.EXPAND)
        self._vivos = iconos_vivos.Columna(
            frame, self.panel_secciones, self.botones)
        self.foco = riel_foco.GrupoFoco(
            [self.guy, self.fila_voz.botones, *self.botones])
        self.foco.vincular(self.contenedor)
        panel.Bind(wx.EVT_SIZE, self._al_redimensionar)

    def _crear_contenedor(self):
        panel = riel_foco.PanelSinFoco(self._panel, name="PanelRiel")
        setattr(panel, piel_riel.MARCA, True)
        _pintar(panel, bg=_T.rail)
        panel.SetMinSize((self._d(ANCHO), -1))
        self.contenedor = panel
        self._accesible = riel_secciones.AccesibleSecciones()
        panel.SetAccessible(self._accesible)

    def _crear_guy(self):
        panel = riel_foco.PanelSinFoco(self.contenedor, name="PanelGuy")
        setattr(panel, piel_riel.MARCA, True)
        _pintar(panel, bg=_T.rail)
        panel.SetMinSize((self._d(ANCHO), -1))
        self.panel_guy = panel
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.guy = _BotonGuy(
            panel, fondo=_T.rail,
            anunciar=lambda texto: anunciar(texto, a_la_vista=False),
            sonar=self._sonar_al_tocar,
            puede_sonar_solo=self._puede_sonar_solo,
            puede_anunciar_solo=self._puede_anunciar_solo,
            datos=self._datos_guy, hablando=self._hablando)
        opciones = guy_en_la_app.opciones_desde_config(
            self._frame._config)
        self._guy_app = guy_en_la_app.GuyEnLaApp(
            self._frame, self.guy, opciones=opciones)
        self._aplicar_opciones_guy()
        sizer.Add(self.guy, 1, wx.EXPAND)
        sizer.AddSpacer(self._d(12))
        self.estado = wx.StaticText(panel, label="", name="EstadoGuy")
        self.estado.SetFont(letra.fuente(20, True))
        _pintar(self.estado, bg=_T.rail, fg=_T.rail_t)
        self.voz = wx.StaticText(panel, label="", name="VozGuy")
        self.voz.SetFont(letra.fuente(15))
        _pintar(self.voz, bg=_T.rail, fg=_T.rail_dim)
        ancho_texto = self._d(ANCHO) - 2 * self._d(20)
        for etiqueta in (self.estado, self.voz):
            etiqueta.SetMinSize((ancho_texto, -1))
        self._textos = wx.BoxSizer(wx.VERTICAL)
        self._textos.Add(self.estado, 0, wx.EXPAND | wx.LEFT | wx.RIGHT,
                         self._d(20))
        self._textos.AddSpacer(self._d(4))
        self._textos.Add(self.voz, 0, wx.EXPAND | wx.LEFT | wx.RIGHT,
                         self._d(20))
        sizer.Add(self._textos, 0, wx.EXPAND)
        sizer.AddSpacer(self._d(8))
        panel.SetSizer(sizer)

    def registrar_mensaje(self, registro):
        if self._guy_app is not None:
            self._guy_app.registrar_mensaje(registro)

    def _sonar_al_tocar(self, familia):
        if self._guy_app is not None and not self._guy_app.opciones.sonidos_al_tocar:
            return
        _snd.reproducir("guy_" + familia)

    def _puede_sonar_solo(self):
        return self._guy_app is not None and self._guy_app.puede_sonar_solo()

    def _puede_anunciar_solo(self):
        return (self._guy_app is not None
                and self._guy_app.puede_anunciar_solo())

    def aplicar_opciones(self, opciones):
        """Aplica las opciones de Guy en caliente, sin reconstruir el botón."""
        if self._guy_app is not None:
            self._guy_app.cambiar_opciones(**vars(opciones))
            self._aplicar_opciones_guy()

    def _aplicar_opciones_guy(self):
        opciones = self._guy_app.opciones
        tenia_foco = self.guy.HasFocus()
        self.guy.poner_movimiento(opciones.movimiento, opciones.mostrar)
        if not opciones.mostrar and tenia_foco:
            self._frame.txt_url.SetFocus()
        self._sincronizar_menu()

    def _sincronizar_menu(self):
        menu = getattr(self, "boton_menu", None)
        if menu is None:
            return
        barra = barra_escondida.para(self._frame)
        visible = bool(barra is not None and barra.se_esconde)
        if menu.IsShown() == visible:
            return
        if not visible and menu.HasFocus():
            self.botones[-2].SetFocus()
        menu.Show(visible)
        self._decidir_alto_botones()
        self.panel_secciones.Layout()
        self._panel.Layout()
        self.ajustar_alto()

    def _datos_guy(self):
        return self._guy_app.datos() if self._guy_app is not None else None

    def _hablando(self):
        return self._guy_app.hablando() if self._guy_app is not None else False

    def _crear_secciones(self):
        panel = riel_foco.PanelSinFoco(self.contenedor, name="PanelSecciones")
        setattr(panel, piel_riel.MARCA, True)
        _pintar(panel, bg=_T.rail)
        panel.SetMinSize((self._d(ANCHO), -1))
        self.panel_secciones = panel
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.botones = []
        for rotulo, icono, accion in riel_secciones.secciones(self._frame):
            boton = self._nuevo_boton(panel, rotulo, icono, accion)
            sizer.Add(boton, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, self._d(8))
            self.botones.append(boton)
        sizer.AddStretchSpacer(1)
        pref = self._nuevo_boton(
            panel, _("Preferencias"), "gear",
            lambda: self._frame._on_preferencias(None))
        sizer.Add(pref, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, self._d(8))
        self.botones.append(pref)
        menu = self._nuevo_boton(
            panel, _("Menú"), "list",
            lambda: menu_de_columna.abrir(
                self._frame, barra_escondida.para(self._frame).manija,
                self.boton_menu))
        menu.Show(barra_escondida.para(self._frame).se_esconde)
        sizer.Add(menu, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, self._d(8))
        sizer.AddSpacer(self._d(12))
        self.boton_menu = menu
        self.botones.append(menu)
        panel.SetSizer(sizer)
        panel.SetMinSize((self._d(ANCHO), sizer.GetMinSize().height))

    def _decidir_alto_botones(self, alto_panel=None, forzar=False):
        if alto_panel is None:
            alto_panel = self._panel.GetClientSize().height
        if alto_panel <= 0:
            return
        cantidad = sum(1 for boton in self.botones if boton.IsShown())
        d = self._d
        if self._en_tira:
            fijos = self.fila_voz.alto + 2 * d(12)
        else:
            fijos = (self._alto_textos() + self.fila_voz.alto
                     + d(ALTO_GUY_MIN) + 2 * d(12))
        alto = riel_secciones.alto_que_toca(alto_panel, cantidad, fijos)
        if not forzar and alto == self._alto_boton:
            return
        self._alto_boton = alto
        for boton in self.botones:
            ancho = max(1, self.ancho_visible() - 2 * d(8)) if self._en_tira else -1
            boton.SetMinSize((ancho, d(alto)))
        self.panel_secciones.SetMinSize(
            (self._d(ANCHO),
             self.panel_secciones.GetSizer().GetMinSize().height))

    def _nuevo_boton(self, panel, rotulo, icono, accion):
        boton = _BotonRiel(panel, label=rotulo, name=rotulo)
        boton._icono_riel = icono
        boton._riel_estrecho = False
        boton.SetMinSize((-1, self._d(42)))
        boton.Bind(wx.EVT_BUTTON, lambda event, a=accion: a())
        return boton

    def _alto_textos(self):
        return (self._d(12) + self._textos.GetMinSize().height
                + self._d(8))

    def anclar_foco(self):
        boton = self.foco.vigente()
        if boton is not None:
            boton.SetFocus()

    def ajustar_alto(self):
        alto_panel = self._panel.GetClientSize().height
        if alto_panel <= 0:
            return
        self._decidir_alto_botones(alto_panel)
        if self._en_tira:
            return
        secciones = self.panel_secciones.GetSizer().GetMinSize().height
        textos = (self._alto_textos() + self.fila_voz.alto
                  + self._d(12))
        restante = alto_panel - secciones - textos
        alto_guy = max(self._d(ALTO_GUY_MIN),
                       min(self._d(ALTO_GUY_MAX), restante))
        if tema.ALTO_CONTRASTE:
            alto_guy = self.botones[0].GetEffectiveMinSize().height
        nuevo = wx.Size(self._d(ANCHO), alto_guy + self._alto_textos())
        if self.panel_guy.GetMinSize() != nuevo:
            self.panel_guy.SetMinSize(nuevo)
            self.guy.SetMinSize((self._d(ANCHO), alto_guy))
            self._panel.Layout()

    def _ancho_tira(self):
        if not tema.ALTO_CONTRASTE:
            return self._d(ANCHO_TIRA)
        margen = 2 * self._d(8)
        return max([self._d(ANCHO_TIRA)]
                   + [b.GetBestSize().width + margen for b in self.botones])

    def ancho_visible(self):
        return self._ancho_tira() if self._en_tira else self._d(ANCHO)

    def _mostrar_tira(self, tira):
        visible = not tira
        self.panel_guy.Show(visible)
        self.guy.Show(visible)
        self.estado.Show(visible)
        self.voz.Show(visible)
        self.fila_voz.mostrar_tira(tira)
        self.panel_secciones.Show(True)

    def _aplicar_medidas(self, tira):
        ancho = self.ancho_visible()
        ancho_boton = max(1, ancho - 2 * self._d(8))
        for boton in self.botones:
            boton._riel_estrecho = tira
            if tira:
                boton.SetToolTip(boton.GetName())
            else:
                boton.UnsetToolTip()
            boton.Refresh(False)
        self._decidir_alto_botones(forzar=True)
        alto = self.panel_secciones.GetSizer().GetMinSize().height
        self.panel_secciones.SetMinSize((ancho, alto))
        self.fila_voz.aplicar_medidas(tira, ancho)
        if not tira:
            self.panel_guy.SetMinSize((ancho,
                                       self.panel_guy.GetMinSize().height))
        self.contenedor.SetMinSize((ancho, -1))

    def ajustar_ancho(self, ancho):
        tira = ancho < self._d(CORTE_OCULTO)
        if tira == self._en_tira:
            return
        foco = wx.Window.FindFocus()
        a_riel = tira and (foco is self.guy or (
            foco in self.fila_voz.botones[2:]))
        self._en_tira = tira
        self._mostrar_tira(tira)
        self._aplicar_medidas(tira)
        self._panel.Layout()
        if not tira:
            self.ajustar_alto()
        elif a_riel:
            self.foco.vigente().SetFocus()

    def _al_redimensionar(self, evento):
        evento.Skip()
        self._sincronizar_menu()
        self.ajustar_alto()

    def poner_al_dia(self):
        frame = self._frame
        try:
            pausada = bool(frame._worker.esta_pausado())
        except Exception:
            pausada = False
        try:
            velocidad = frame._worker.get_rate()
        except Exception:
            velocidad = None
        silenciada = bool((getattr(frame, "_config", None) or {}).get(
            "silenciar_lectura", False))
        situacion, texto = riel_estado.estado(
            bool(getattr(frame, "_conectado", False)),
            _hay_chat(frame), pausada, silenciada,
            _transmitiendo(frame))
        self._poner_estado(situacion, texto)
        self._poner_voz(riel_estado.texto_voz(
            getattr(frame, "_voz_nombre", "") or "—", velocidad))
        self.fila_voz.poner_al_dia(silenciada, pausada)
        self._vivos.actualizar(
            riel_estado.activos(frame, _transmitiendo(frame)))
        if self._guy_app is not None:
            self._guy_app.poner_al_dia()

    def cerrar(self):
        self._vivos.cerrar()
        if self._guy_app is not None:
            self._guy_app.cerrar()

    def _poner_estado(self, situacion, texto):
        if situacion != self._situacion or texto != self._texto:
            self._situacion = situacion
            self._texto = texto
            self.estado.SetLabel(texto)
            self._guy_texto = riel_estado.nombre_estado(texto)
            self.guy.poner_estado(self._guy_texto, situacion)

    def _poner_voz(self, texto):
        if texto == self._voz_texto:
            return
        self._voz_texto = texto
        dc = wx.ClientDC(self.voz)
        dc.SetFont(self.voz.GetFont())
        ancho = self._d(ANCHO) - 2 * self._d(20)
        mostrado = riel_estado.ajustar_texto(
            texto, lambda t: dc.GetTextExtent(t)[0], ancho)
        if mostrado != self._voz_mostrado:
            self._voz_mostrado = mostrado
            self.voz.SetLabel(mostrado)


def armar(frame, panel, hs, vs):
    """Arma el riel y devuelve su controlador."""
    return Riel(frame, panel, hs, vs)
