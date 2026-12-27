# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El botón de Windows que muestra y anima a Guy."""
import ctypes
import random
import time

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import tema
from guyrapu.ui.guy import escena, figura, movimiento, pintor
from guyrapu.ui.guy.vida import NINGUNO, SIN_CONEXION, TODO, Vida

INTERVALO = 33
INTERVALO_LENTO = 66
PARPADEO_MS = 160
PARPADEO_MIN = 3.0
PARPADEO_MAX = 6.0
UMBRAL_LENTO_MS = 25.0
MUESTRAS_LENTO = 10
SPI_GETCLIENTAREAANIMATION = 0x1042
DURACION_CIELO_MS = 1600
COLOR_FOCO = "#EAF5F3"


def _animaciones_activas():
    try:
        valor = ctypes.c_int(1)
        if ctypes.windll.user32.SystemParametersInfoW(
                SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(valor), 0):
            return bool(valor.value)
    except Exception:
        return True
    return True


class BotonGuy(wx.Button):
    """Botón accesible con el dibujo de Guy y sus gestos."""

    def __init__(self, padre, fondo, anunciar, sonar=None, movimiento=TODO):
        # Traductores: nombre propio de la mascota.
        super().__init__(padre, label="", name=_("Guy"))
        self._anunciar = anunciar
        self._sonar = sonar
        self._movimiento = movimiento
        self._azar = random.Random()
        self._vida = Vida(situacion=SIN_CONEXION, movimiento=movimiento,
                          azar=self._azar, ahora=time.monotonic())
        self._texto = None
        self._gesto = None
        self._inicio = 0.0
        self._intervalo = INTERVALO
        self._muestras = []
        self._parpadeando = False
        self._fin_parpadeo = None
        self._proximo_parpadeo = None
        self._proxima_espera = None
        self._desde = None
        self._inicio_cielo = 0.0
        self._escenas = {}
        self.SetInitialSize(wx.Size(self.FromDIP(236), self.FromDIP(212)))
        self.SetMinSize(wx.Size(self.FromDIP(236), self.FromDIP(120)))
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
        if texto != self._texto:
            self._texto = texto
            # Traductores: nombre accesible del botón; {estado} es el estado.
            nombre = _("Guy: {estado}").format(estado=texto)
            self.SetName(nombre)
            self.SetLabel(nombre)
        anterior = self._vida.situacion
        ahora = time.monotonic()
        gesto = self._vida.cambiar_situacion(situacion, ahora)
        if gesto is not None:
            self._empezar_gesto(gesto)
        if situacion != anterior:
            self._empezar_cielo(anterior, ahora)
            self.Refresh()

    def poner_movimiento(self, valor):
        self._movimiento = valor
        self._vida.movimiento = valor
        if valor != TODO:
            self._detener_relojes()
        elif self._en_pantalla():
            self._programar_ocio()
        self.Refresh()

    def festejar(self):
        gesto = self._vida.festejar(time.monotonic())
        if gesto is not None:
            self._empezar_gesto(gesto)
        return gesto

    def _al_activar(self, evento=None):
        gesto, texto, familia = self._vida.tocar(
            time.monotonic(), self._sonar is not None)
        if gesto is not None:
            self._empezar_gesto(gesto)
        if texto is not None:
            self._anunciar(texto)
        if familia is not None and self._sonar is not None:
            self._sonar(familia)

    def _empezar_gesto(self, gesto):
        if gesto is None or self._movimiento == NINGUNO:
            return
        if not _animaciones_activas():
            return
        self._gesto = gesto
        self._inicio = time.monotonic()
        self._reloj_animacion.Stop()
        self._reloj_animacion.Start(self._intervalo)
        self.Refresh()

    def _empezar_cielo(self, anterior, ahora):
        if self._movimiento != TODO or not _animaciones_activas():
            self._desde = None
            self._inicio_cielo = 0.0
            if self._gesto is None:
                self._reloj_animacion.Stop()
            return
        self._desde = anterior
        self._inicio_cielo = ahora
        self._reloj_animacion.Stop()
        self._reloj_animacion.Start(self._intervalo)

    def _al_cuadro(self, evento):
        if self._gesto is None and self._desde is None:
            self._reloj_animacion.Stop()
            return
        ahora = time.monotonic()
        if self._gesto is not None:
            ms = (ahora - self._inicio) * 1000
            if ms >= movimiento.GESTOS[self._gesto][0]:
                self._gesto = None
        if self._desde is not None:
            if (ahora - self._inicio_cielo) * 1000 >= DURACION_CIELO_MS:
                self._desde = None
                self._inicio_cielo = 0.0
        if self._gesto is None and self._desde is None:
            self._reloj_animacion.Stop()
        self.Refresh()

    def _al_cambiar_foco(self, evento):
        self.Refresh()
        evento.Skip()

    def _en_pantalla(self):
        if not self.IsShownOnScreen():
            return False
        superior = self.GetTopLevelParent()
        return not (superior is not None and superior.IsIconized())

    def _al_cambiar_visibilidad(self, evento):
        if evento.IsShown() and self._en_pantalla():
            self._programar_ocio()
        else:
            self._detener_relojes()
        evento.Skip()

    def _al_iconizar(self, evento):
        if evento.IsIconized():
            self._detener_relojes()
        else:
            self._programar_ocio()
        evento.Skip()

    def _detener_relojes(self):
        self._reloj_animacion.Stop()
        self._reloj_ocio.Stop()
        self._gesto = None
        self._parpadeando = False
        self._fin_parpadeo = None
        self._proximo_parpadeo = None
        self._proxima_espera = None
        self._desde = None
        self._inicio_cielo = 0.0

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
        vencen = [valor for valor in (
            self._proximo_parpadeo, self._proxima_espera,
            self._fin_parpadeo) if valor is not None]
        prox = min(vencen)
        self._reloj_ocio.StartOnce(max(1, int((prox - ahora) * 1000)))

    def _al_ocio(self, evento):
        if (self._movimiento != TODO or not self._en_pantalla()
                or not _animaciones_activas()):
            self._reloj_ocio.Stop()
            return
        ahora = time.monotonic()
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
            gesto, segundos = self._vida.esperar(ahora)
            self._proxima_espera = ahora + segundos
            if gesto is not None:
                self._empezar_gesto(gesto)
        self._programar_ocio()

    def _pose_actual(self):
        base = self._vida.base()
        if self._gesto is not None:
            ms = (time.monotonic() - self._inicio) * 1000
            return movimiento.pose(self._gesto, ms, base)
        if self._parpadeando:
            base = dict(base)
            base["ojo"] = 0
            base["ojo2"] = 0
        return movimiento.pose(None, 0, base)

    def _cielo_actual(self):
        if self._desde is None:
            return self._vida.situacion, None, 1.0
        ms = (time.monotonic() - self._inicio_cielo) * 1000
        bruto = min(1.0, max(0.0, ms / DURACION_CIELO_MS))
        return (self._vida.situacion, self._desde,
                bruto * bruto * (3 - 2 * bruto))

    def _preparar_gc(self, gc, ancho, alto):
        e = ancho / figura.ANCHO
        gc.Scale(e, e)
        gc.Translate(-figura.IZQUIERDA,
                     alto / e - figura.ARRIBA - figura.ALTO)

    def _pintar_escena(self, ancho, alto, situacion, desde, t, gran, fase):
        cielo = escena.entre(desde or situacion, situacion, t)[0]
        mapa = wx.Bitmap(ancho, alto, 32)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.Brush(cielo))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        self._preparar_gc(gc, ancho, alto)
        pintor.pintar(gc, figura.fondo(situacion, desde, t, gran, fase))
        gc.Flush()
        del gc
        dc.SelectObject(wx.NullBitmap)
        return mapa

    def _mapa_escena(self, ancho, alto, pose):
        situacion, desde, t = self._cielo_actual()
        gran = pose.get("gran", 0.0)
        if desde is None and gran <= 0:
            clave = (situacion, ancho, alto)
            mapa = self._escenas.get(clave)
            if mapa is None:
                mapa = self._pintar_escena(
                    ancho, alto, situacion, None, 1.0, 0.0, 0.0)
                # Sin esto, cada ancho por el que pasa la ventana deja su mapa.
                self._escenas = {k: v for k, v in self._escenas.items()
                                 if k[1:] == (ancho, alto)}
                self._escenas[clave] = mapa
            return mapa
        return self._pintar_escena(
            ancho, alto, situacion, desde, t, gran, pose.get("fase", 0.0))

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
        pintor.pintar(gc, figura.guy(pose))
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
                self._reloj_animacion.Stop()
                self._reloj_animacion.Start(self._intervalo)
