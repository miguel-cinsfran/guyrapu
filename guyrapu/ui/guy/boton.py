# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El botón de Windows que muestra y anima a Guy."""
import random
import time
from datetime import datetime

import wx

from guyrapu.core import ventana_tapada
from guyrapu.core.idioma import _
from guyrapu.ui import menu_habilitado, tema
from guyrapu.ui.guy import (
    dibujo, enlace, estados, lapacho, momento, movimiento, reacciones, textos)
from guyrapu.ui.guy.cielo import Cielo, _animaciones_activas
from guyrapu.ui.guy.medidor import INTERVALO_LENTO, Medidor
from guyrapu.ui.guy.ritmo import Ritmo, Sonido
from guyrapu.ui.guy.vida import (
    FAMILIA_DE_SONIDO, LARGOS, NINGUNO, SIN_CONEXION, TODO, Vida,
    demora_del_sonido, gesto_que_entra)

INTERVALO = 42
PARPADEO_MS = 160
PARPADEO_MIN = 3.0
PARPADEO_MAX = 6.0


class BotonGuy(wx.Button):
    """Botón accesible con el dibujo de Guy y sus gestos."""
    _en_pantalla = ventana_tapada.en_pantalla

    def __init__(self, padre, fondo, anunciar, sonar=None, movimiento=TODO,
                 reloj=lambda: datetime.now().time(),
                 puede_sonar_solo=None, puede_anunciar_solo=None, datos=None,
                 hablando=None):
        # Traductores: nombre propio de la mascota.
        super().__init__(padre, label="", name=_("Guy"))
        self._anunciar = anunciar
        self._sonar = sonar
        self._movimiento = movimiento
        self._reloj = reloj
        self._puede_sonar_solo = puede_sonar_solo
        self._puede_anunciar_solo = puede_anunciar_solo
        self._datos = datos
        self._hablando = hablando
        self._azar = random.Random()
        self.ritmo = Ritmo(self._azar, time.monotonic())
        self._sonido = Sonido(demora_del_sonido, sonar, self._permite_sonar,
                              self.ritmo)
        self._reacciones = reacciones.Reacciones()
        self._inicio_voz = None
        self._animando_voz = False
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
        self._medidor = Medidor()
        self._parpadeando = False
        self._fin_parpadeo = None
        self._proximo_parpadeo = None
        self._proxima_espera = None
        self.SetInitialSize(wx.Size(self.FromDIP(236), self.FromDIP(330)))
        self.SetMinSize(wx.Size(self.FromDIP(236), self.FromDIP(160)))
        self.Bind(wx.EVT_BUTTON, self._al_activar)
        self._reloj_animacion = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._al_cuadro, self._reloj_animacion)
        self._reloj_ocio = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._al_ocio, self._reloj_ocio)
        self._dibujo = dibujo.Dibujo()
        self._enlazar_padres()
        if not tema.ALTO_CONTRASTE:
            self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
            self.Bind(wx.EVT_PAINT, self._al_pintar)
        self._programar_ocio()

    def _enlazar_padres(self):
        self.Bind(wx.EVT_SET_FOCUS, self._al_cambiar_foco)
        self.Bind(wx.EVT_KILL_FOCUS, self._al_cambiar_foco)
        self.Bind(wx.EVT_SHOW, self._al_cambiar_visibilidad)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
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
        animar = (self.IsEnabled() and self._movimiento == TODO
                  and _animaciones_activas())
        if self._cielo.empezar(par, ahora, animar) and animar:
            self._reloj_animacion.Start(self._intervalo)
        elif self._gesto is None:
            self._reloj_animacion.Stop()

    def poner_movimiento(self, valor, mostrar=True):
        menu_habilitado.habilitar(self, mostrar)
        self._movimiento = valor
        self._vida.movimiento = valor
        if valor != TODO or not mostrar:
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
        if not self.IsEnabled():
            return
        ahora = time.monotonic()
        self._actualizar_momento(ahora)
        vista = self._pose_actual(ahora)
        datos = self._datos() if self._datos is not None else None
        gesto, texto, familia = self._vida.tocar(
            ahora, self._sonar is not None, self._gesto, datos)
        self.ritmo.tocar(ahora)
        self._proxima_espera = self.ritmo.proximo_gesto
        if gesto is not None:
            self._empezar_gesto(gesto, ahora)
        self._enlazar(vista, ahora)
        if texto is not None:
            self._anunciar(texto)
        if familia is not None and self._sonar is not None:
            self._sonido.pedir(gesto if self._gesto == gesto else None,
                               familia, ahora, False)

    def reaccionar(self, suceso, ahora=None):
        ahora = time.monotonic() if ahora is None else ahora
        if (not self.IsEnabled() or self._movimiento != TODO
                or not _animaciones_activas() or not self._en_pantalla()):
            return None
        gesto = self._reacciones.reaccionar(suceso, ahora, self._gesto)
        if gesto is not None:
            vista = self._pose_actual(ahora)
            self._empezar_gesto(gesto, ahora)
            self._enlazar(vista, ahora)
        return gesto

    def _empezar_gesto(self, gesto, ahora=None):
        ahora = time.monotonic() if ahora is None else ahora
        self._sonido.cancelar()
        cortado = self._gesto == "mudarse"
        if cortado:
            self._cerrar_mudanza(ahora)
        if (not self.IsEnabled() or gesto is None
                or self._movimiento == NINGUNO or not _animaciones_activas()):
            if cortado:
                self._gesto = None
            return
        self._gesto = gesto_que_entra(gesto, *self.GetClientSize())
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
        vista = None
        self._sonido.revisar(ahora)
        en_cielo = self._cielo.sigue(ahora)
        hablando = self._voz(ahora)
        if self._gesto is not None:
            ms = (ahora - self._inicio) * 1000
            if ms + 1e-6 >= movimiento.GESTOS[self._gesto][0]:
                vista = self._pose_actual(ahora)
                if self._gesto == "mudarse":
                    self._cerrar_mudanza(ahora)
                self._gesto = None
                self._enlazar(vista, ahora)
        activo = (self._gesto is not None or en_cielo or hablando
                  or self._sonido.hay())
        if hablando != self._animando_voz:
            self._animando_voz = hablando
            if hablando or activo:
                self._reloj_animacion.Start(
                    INTERVALO if hablando else self._intervalo)
            self._programar_ocio()
        if not activo and not self._enlace.activo(ahora):
            self._reloj_animacion.Stop()
        elif vista is None and ventana_tapada.mirar(self, ahora):
            return
        self.Refresh()

    def _al_cambiar_foco(self, evento):
        self.Refresh()
        evento.Skip()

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
        self._sonido.cancelar()
        self._inicio_voz = None
        self._animando_voz = False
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
        if (not self.IsEnabled() or self._movimiento != TODO
                or not self._en_pantalla() or not _animaciones_activas()):
            self._reloj_ocio.Stop()
            return
        ahora = time.monotonic()
        if self._proximo_parpadeo is None:
            self._proximo_parpadeo = ahora + self._azar.uniform(
                PARPADEO_MIN, PARPADEO_MAX)
        if self._proxima_espera is None:
            self._proxima_espera = self.ritmo.proximo_gesto
        candidatos = [self._proximo_parpadeo, self._proxima_espera, self._fin_parpadeo]
        if self._hablando is not None and not self._animando_voz:
            candidatos.append(ahora + .2)
        prox = min(valor for valor in candidatos if valor is not None)
        self._reloj_ocio.StartOnce(max(1, int((prox - ahora) * 1000)))

    def _al_ocio(self, evento):
        if (not self.IsEnabled() or self._movimiento != TODO
                or not self._en_pantalla() or not _animaciones_activas()):
            self._reloj_ocio.Stop()
            return
        ahora = time.monotonic()
        self._actualizar_momento(ahora)
        if self._voz(ahora) and not self._animando_voz:
            self._animando_voz = True
            self._reloj_animacion.Start(INTERVALO)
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
            sonar = self._sonar is not None and self._permite_sonar(ahora)
            gesto, segundos = self._vida.esperar(ahora, sonar=sonar)
            self._proxima_espera = ahora + segundos
            self.ritmo.proximo_gesto = self._proxima_espera
            if gesto is not None:
                self._empezar_gesto(gesto, ahora)
                if sonar:
                    self._sonido.pedir(
                        self._gesto, FAMILIA_DE_SONIDO[gesto], ahora, True)
                if (self._puede_anunciar_solo is not None
                        and self._puede_anunciar_solo()
                        and gesto in textos.TEXTOS):
                    self._anunciar(textos.texto_de_gesto(
                        self._gesto, self._azar, self._vida.momento))
                self._enlazar(vista, ahora)
        self._programar_ocio()

    def _permite_sonar(self, ahora):
        return (self._puede_sonar_solo is not None
                and bool(self._puede_sonar_solo())
                and self.ritmo.toca_sonar(ahora))

    def _voz(self, ahora):
        habla = (self.IsEnabled() and self._hablando is not None
                 and self._movimiento == TODO and _animaciones_activas()
                 and bool(self._hablando()))
        if habla and self._inicio_voz is None:
            self._inicio_voz = ahora
        elif not habla:
            self._inicio_voz = None
        return habla

    def _pose_actual(self, ahora=None, aplicar=True):
        ahora = time.monotonic() if ahora is None else ahora
        pose = self._enlace.actual(
            self._vida.base(), self._gesto, self._inicio, self._parpadeando,
            ahora, aplicar)
        if (self._voz(ahora) and (self._gesto is None
                or "pico" not in movimiento.GESTOS[self._gesto][1])):
            ms = max(0.0, (ahora - self._inicio_voz) * 1000)
            pose["pico"] = pose.get("pico", 0) + estados.boca(ms)
        return pose

    def _enlazar(self, vista, ahora):
        if (self._movimiento == NINGUNO or not _animaciones_activas()
                or not self.IsEnabled()):
            self._enlace.parar()
            if self._gesto is None:
                self._reloj_animacion.Stop()
            return
        if self._enlace.cambiar(vista, self._pose_actual(ahora, False), ahora):
            self._reloj_animacion.Start(self._intervalo)

    def _dibujar_mapa(self, ancho, alto):
        pose = self._pose_actual()
        par, desde, t = self._cielo.ver(time.monotonic())
        return self._dibujo.dibujar_mapa(
            ancho, alto, pose, par, desde, t, self._color, self._otro,
            self.HasFocus(), self.FromDIP(2), self.FromDIP(8),
            self.IsEnabled())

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
            if self._medidor.medir((time.perf_counter() - inicio) * 1000):
                self._intervalo = INTERVALO_LENTO
                self._reloj_animacion.Start(self._intervalo)
