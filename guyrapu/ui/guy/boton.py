# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El botón de Windows que muestra y anima a Guy."""
import random
import time
from datetime import datetime

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import tema
from guyrapu.ui.guy import (
    enlace, escena, figura, lapacho, momento, movimiento, pintor)
from guyrapu.ui.guy.cielo import Cielo, _animaciones_activas
from guyrapu.ui.guy.vida import LARGOS, NINGUNO, SIN_CONEXION, TODO, Vida

INTERVALO = 33
INTERVALO_LENTO = 66
PARPADEO_MS = 160
PARPADEO_MIN = 3.0
PARPADEO_MAX = 6.0
UMBRAL_LENTO_MS = 25.0
MUESTRAS_LENTO = 10
COLOR_FOCO = "#EAF5F3"


class BotonGuy(wx.Button):
    """Botón accesible con el dibujo de Guy y sus gestos."""

    def __init__(self, padre, fondo, anunciar, sonar=None, movimiento=TODO,
                 reloj=lambda: datetime.now().time()):
        # Traductores: nombre propio de la mascota.
        super().__init__(padre, label="", name=_("Guy"))
        self._anunciar = anunciar
        self._sonar = sonar
        self._movimiento = movimiento
        self._reloj = reloj
        self._azar = random.Random()
        self._vida = Vida(situacion=SIN_CONEXION, movimiento=movimiento,
                          azar=self._azar, ahora=time.monotonic())
        self._vida.cambiar_momento(momento.momento(self._reloj()))
        self._cielo = Cielo((self._vida.momento, SIN_CONEXION))
        self._texto = None
        self._gesto = None
        self._inicio = 0.0
        self._color = "rosa"
        self._otro = None
        self._enlace = enlace.Enlace()
        self._intervalo = INTERVALO
        self._muestras = []
        self._parpadeando = False
        self._fin_parpadeo = None
        self._proximo_parpadeo = None
        self._proxima_espera = None
        self._escenas = {}
        self.SetInitialSize(wx.Size(self.FromDIP(236), self.FromDIP(330)))
        self.SetMinSize(wx.Size(self.FromDIP(236), self.FromDIP(160)))
        self.Bind(wx.EVT_BUTTON, self._al_activar)
        self.Bind(wx.EVT_SET_FOCUS, self._al_cambiar_foco)
        self.Bind(wx.EVT_KILL_FOCUS, self._al_cambiar_foco)
        self.Bind(wx.EVT_SHOW, self._al_cambiar_visibilidad)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        self._reloj_animacion = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._al_cuadro, self._reloj_animacion)
        self._reloj_ocio = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._al_ocio, self._reloj_ocio)
        self._enlazar_padres()
        if not tema.ALTO_CONTRASTE:
            self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
            self.Bind(wx.EVT_PAINT, self._al_pintar)
        self._programar_ocio()

    def _enlazar_padres(self):
        padre = self.GetParent()
        while padre is not None:
            padre.Bind(wx.EVT_SHOW, self._al_cambiar_visibilidad)
            padre.Bind(wx.EVT_ICONIZE, self._al_iconizar)
            padre = padre.GetParent()

    def poner_estado(self, texto, situacion):
        ahora = time.monotonic()
        anterior = self._vida.situacion
        cambio = situacion != anterior
        vista = self._pose_actual(ahora) if cambio else None
        if texto != self._texto:
            self._texto = texto
            # Traductores: nombre accesible del botón; {estado} es el estado.
            nombre = _("Guy: {estado}").format(estado=texto)
            self.SetName(nombre)
            self.SetLabel(nombre)
        gesto = self._vida.cambiar_situacion(situacion, ahora, self._gesto)
        cambio_momento = self._actualizar_momento(ahora)
        if not cambio and not cambio_momento:
            return
        if not cambio_momento:
            self._mudar_cielo((self._vida.momento, self._vida.situacion), ahora)
        if gesto is not None and self._gesto not in LARGOS:
            self._empezar_gesto(gesto, ahora)
        if cambio:
            self._enlazar(vista, ahora)
        self.Refresh()

    def _actualizar_momento(self, ahora):
        nuevo = momento.momento(self._reloj())
        if nuevo == self._vida.momento:
            return False
        self._vida.cambiar_momento(nuevo)
        self._mudar_cielo((nuevo, self._vida.situacion), ahora)
        self.Refresh()
        return True

    def _mudar_cielo(self, par, ahora):
        animar = self._movimiento == TODO and _animaciones_activas()
        if self._cielo.empezar(par, ahora, animar) and animar:
            self._reloj_animacion.Start(self._intervalo)
        elif self._gesto is None:
            self._reloj_animacion.Stop()

    def poner_movimiento(self, valor):
        self._movimiento = valor
        self._vida.movimiento = valor
        if valor != TODO:
            self._detener_relojes()
        elif self._en_pantalla():
            self._programar_ocio()
        self.Refresh()

    def festejar(self):
        ahora = time.monotonic()
        vista = self._pose_actual(ahora)
        gesto = self._vida.festejar(ahora, self._gesto)
        if gesto is not None:
            self._empezar_gesto(gesto, ahora)
            self._enlazar(vista, ahora)
        return gesto

    def _al_activar(self, evento=None):
        ahora = time.monotonic()
        self._actualizar_momento(ahora)
        vista = self._pose_actual(ahora)
        gesto, texto, familia = self._vida.tocar(
            ahora, self._sonar is not None, self._gesto)
        if gesto is not None:
            self._empezar_gesto(gesto, ahora)
        self._enlazar(vista, ahora)
        if texto is not None:
            self._anunciar(texto)
        if familia is not None and self._sonar is not None:
            self._sonar(familia)

    def _empezar_gesto(self, gesto, ahora=None):
        ahora = time.monotonic() if ahora is None else ahora
        cortado = self._gesto == "mudarse"
        if cortado:
            self._cerrar_mudanza(ahora)
        if (gesto is None or self._movimiento == NINGUNO
                or not _animaciones_activas()):
            if cortado:
                self._gesto = None
            return
        self._gesto = gesto
        self._inicio = ahora
        if gesto == "mudarse":
            self._otro = lapacho.otro_color(self._color, self._azar)
        self._reloj_animacion.Start(self._intervalo)
        self.Refresh()

    def _cerrar_mudanza(self, ahora=None):
        if self._gesto != "mudarse" or self._otro is None:
            return
        ahora = time.monotonic() if ahora is None else ahora
        if self._pose_actual(ahora, False).get("mudanza", 0) > .5:
            self._color = self._otro
        self._otro = None

    def _al_cuadro(self, evento):
        ahora = time.monotonic()
        en_cielo = self._cielo.sigue(ahora)
        if (self._gesto is None and not en_cielo
                and not self._enlace.activo(ahora)):
            self._reloj_animacion.Stop()
            return
        if self._gesto is not None:
            ms = (ahora - self._inicio) * 1000
            if ms + 1e-6 >= movimiento.GESTOS[self._gesto][0]:
                vista = self._pose_actual(ahora)
                if self._gesto == "mudarse":
                    self._cerrar_mudanza(ahora)
                self._gesto = None
                self._enlazar(vista, ahora)
        if self._gesto is None and not en_cielo:
            if not self._enlace.activo(ahora):
                self._reloj_animacion.Stop()
        self.Refresh()

    def _al_cambiar_foco(self, evento):
        self.Refresh()
        evento.Skip()

    def _en_pantalla(self):
        superior = self.GetTopLevelParent()
        return (self.IsShownOnScreen()
                and not (superior is not None and superior.IsIconized()))

    def _al_cambiar_visibilidad(self, evento):
        if evento.IsShown() and self._en_pantalla():
            self._actualizar_momento(time.monotonic())
            self._programar_ocio()
        else:
            self._detener_relojes()
        evento.Skip()

    def _al_iconizar(self, evento):
        if evento.IsIconized():
            self._detener_relojes()
        else:
            self._actualizar_momento(time.monotonic())
            self._programar_ocio()
        evento.Skip()

    def _detener_relojes(self):
        self._cerrar_mudanza()
        self._enlace.parar()
        self._reloj_animacion.Stop()
        self._reloj_ocio.Stop()
        self._gesto = None
        self._parpadeando = False
        self._fin_parpadeo = None
        self._proximo_parpadeo = None
        self._proxima_espera = None
        self._cielo.fijar(self._cielo.par)

    def _al_destruir(self, evento):
        self._detener_relojes()
        evento.Skip()

    def Destroy(self):
        self._detener_relojes()
        return super().Destroy()

    def _programar_ocio(self):
        if (self._movimiento != TODO or not self._en_pantalla()
                or not _animaciones_activas()):
            self._reloj_ocio.Stop()
            return
        ahora = time.monotonic()
        if self._proximo_parpadeo is None:
            self._proximo_parpadeo = ahora + self._azar.uniform(
                PARPADEO_MIN, PARPADEO_MAX)
        if self._proxima_espera is None:
            self._proxima_espera = ahora + self._azar.uniform(20, 30)
        prox = min(valor for valor in (
            self._proximo_parpadeo, self._proxima_espera,
            self._fin_parpadeo) if valor is not None)
        self._reloj_ocio.StartOnce(max(1, int((prox - ahora) * 1000)))

    def _al_ocio(self, evento):
        if (self._movimiento != TODO or not self._en_pantalla()
                or not _animaciones_activas()):
            self._reloj_ocio.Stop()
            return
        ahora = time.monotonic()
        self._actualizar_momento(ahora)
        if self._fin_parpadeo is not None and ahora >= self._fin_parpadeo:
            self._parpadeando = False
            self._fin_parpadeo = None
            self._proximo_parpadeo = ahora + self._azar.uniform(
                PARPADEO_MIN, PARPADEO_MAX)
            self.Refresh()
        if (self._proximo_parpadeo is not None
                and self._proximo_parpadeo <= ahora):
            if not self._parpadeando and self._gesto is None:
                self._parpadeando = True
                self._fin_parpadeo = ahora + PARPADEO_MS / 1000
                self._proximo_parpadeo = None
                self.Refresh()
            else:
                self._proximo_parpadeo = ahora + self._azar.uniform(
                    PARPADEO_MIN, PARPADEO_MAX)
        if self._proxima_espera <= ahora:
            vista = self._pose_actual(ahora)
            gesto, segundos = self._vida.esperar(ahora)
            self._proxima_espera = ahora + segundos
            if gesto is not None:
                self._empezar_gesto(gesto, ahora)
                self._enlazar(vista, ahora)
        self._programar_ocio()

    def _pose_actual(self, ahora=None, aplicar=True):
        ahora = time.monotonic() if ahora is None else ahora
        return self._enlace.actual(
            self._vida.base(), self._gesto, self._inicio, self._parpadeando,
            ahora, aplicar)

    def _enlazar(self, vista, ahora):
        if self._movimiento == NINGUNO or not _animaciones_activas():
            self._enlace.parar()
            if self._gesto is None:
                self._reloj_animacion.Stop()
            return
        if self._enlace.cambiar(vista, self._pose_actual(ahora, False), ahora):
            self._reloj_animacion.Start(self._intervalo)

    def _preparar_gc(self, gc, ancho, alto):
        e = ancho / figura.ANCHO
        gc.Scale(e, e)
        gc.Translate(-figura.IZQUIERDA,
                     alto / e - figura.ARRIBA - figura.ALTO)

    def _pintar_escena(self, ancho, alto, par, desde, t, gran, fase,
                       color=None, otro=None, mudanza=0.0):
        color = self._color if color is None else color
        cielo = escena.entre(desde or par, par, t)[0]
        mapa = wx.Bitmap(ancho, alto, 32)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.Brush(cielo))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        self._preparar_gc(gc, ancho, alto)
        pintor.pintar(gc, figura.fondo(
            par, desde, t, gran, fase, color, otro, mudanza))
        gc.Flush()
        del gc
        dc.SelectObject(wx.NullBitmap)
        return mapa

    def _mapa_escena(self, ancho, alto, pose):
        par, desde, t = self._cielo.ver(time.monotonic())
        gran = pose.get("gran", 0.0)
        mudanza = pose.get("mudanza", 0.0)
        if desde is None and gran <= 0 and not (0 < mudanza <= 1):
            clave = (par, self._color, ancho, alto)
            mapa = self._escenas.get(clave)
            if mapa is None:
                mapa = self._pintar_escena(
                    ancho, alto, par, None, 1.0, 0.0, 0.0,
                    self._color, None, 0.0)
                # Sin esto, cada ancho por el que pasa la ventana deja su mapa.
                self._escenas = {k: v for k, v in self._escenas.items()
                                 if k[2:] == (ancho, alto)}
                self._escenas[clave] = mapa
            return mapa
        return self._pintar_escena(
            ancho, alto, par, desde, t, gran, pose.get("fase", 0.0),
            self._color, self._otro, mudanza)

    def _dibujar_anillo(self, dc, ancho, alto):
        borde = wx.GraphicsContext.Create(dc)
        grosor = self.FromDIP(2)
        borde.SetPen(borde.CreatePen(
            wx.GraphicsPenInfo(COLOR_FOCO).Width(grosor)))
        borde.SetBrush(wx.TRANSPARENT_BRUSH)
        borde.DrawRoundedRectangle(
            grosor / 2, grosor / 2, ancho - grosor, alto - grosor,
            self.FromDIP(8))
        borde.Flush()
        del borde

    def _dibujar_mapa(self, ancho, alto):
        pose = self._pose_actual()
        escena_mapa = self._mapa_escena(ancho, alto, pose)
        mapa = wx.Bitmap(ancho, alto, 32)
        dc = wx.MemoryDC(mapa)
        dc.DrawBitmap(escena_mapa, 0, 0)
        gc = wx.GraphicsContext.Create(dc)
        self._preparar_gc(gc, ancho, alto)
        pintor.pintar(gc, figura.guy(pose, self._color, self._otro))
        gc.Flush()
        del gc
        if self.HasFocus():
            self._dibujar_anillo(dc, ancho, alto)
        dc.SelectObject(wx.NullBitmap)
        return mapa

    def _al_pintar(self, evento):
        if tema.ALTO_CONTRASTE:
            evento.Skip()
            return
        ancho, alto = self.GetClientSize()
        if ancho <= 0 or alto <= 0:
            return
        inicio = time.perf_counter()
        mapa = self._dibujar_mapa(ancho, alto)
        dc = wx.PaintDC(self)
        dc.DrawBitmap(mapa, 0, 0)
        if self._gesto is not None:
            self._medir_cuadro((time.perf_counter() - inicio) * 1000)

    def _medir_cuadro(self, ms):
        self._muestras.append(ms)
        del self._muestras[:-MUESTRAS_LENTO]
        if (len(self._muestras) == MUESTRAS_LENTO
                and sum(self._muestras) / MUESTRAS_LENTO > UMBRAL_LENTO_MS
                and self._intervalo != INTERVALO_LENTO):
            self._intervalo = INTERVALO_LENTO
            if self._gesto is not None:
                self._reloj_animacion.Start(self._intervalo)
