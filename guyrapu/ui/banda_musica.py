# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Banda de abajo de la ventana de música, con lo que suena y sus mandos."""

from __future__ import annotations

import wx

from guyrapu.core import config as cfg
from guyrapu.core.idioma import N_, _
from guyrapu.music import anuncios, vista
from guyrapu.music.transporte import VOLUMEN_INICIAL, nuevo_volumen
from guyrapu.ui import banda, banda_volumen, boton_mando, riel_foco, tema, temporizador
from guyrapu.ui.riel_voz import globo

ANTERIOR = N_("Canción anterior")
REPRODUCIR = N_("Reproducir o pausar")
SIGUIENTE = N_("Siguiente canción")
_ETIQUETA_ALEATORIO = N_("Orden aleatorio")
_ETIQUETA_REPETIR = N_("Repetir")
_ALEATORIO_ON = N_("Orden aleatorio: activado")
_ALEATORIO_OFF = N_("Orden aleatorio: desactivado")
_INTERVALO = 1000
_DIAMETROS = (36, 40, 48, 40, 36)
_SEPARACION = 8
_SEPARACION_VOLUMEN = 16
_MARGEN_DERECHO = 20
_TITULO_MIN_RAMA = 280
_ANCHO_BLOQUE = (sum(_DIAMETROS) + 4 * _SEPARACION
                 + _SEPARACION_VOLUMEN + banda_volumen.ANCHO)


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


def _nombre_aleatorio(activo):
    return _(_ALEATORIO_ON) if activo else _(_ALEATORIO_OFF)


def _simbolo_repetir(modo):
    return "repeat-once" if modo == "tema" else "repeat"


def _nombre_repetir(modo):
    return anuncios.aviso_repetir(modo).texto


class _BotonBanda(riel_foco.Enfocable, boton_mando.BotonMando):
    pass


class BandaMusica(banda.Banda):
    """Banda de música: qué suena, por dónde va y sus mandos."""

    ALTO_MINIMO = 88
    CON_RAMA = True

    def __init__(self, padre, control):
        super().__init__(padre, "music-notes")
        self.SetName("BandaMusica")
        self._control = control
        self._cerrada = False
        self._crear_mandos()
        self._timer = temporizador.repetido(self, self._al_tiempo)
        self.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        arriba = self.GetTopLevelParent()
        if arriba is not None and arriba is not self:
            arriba.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self._colocar_mandos(*self.GetClientSize())
        self.refrescar()

    def _crear_mandos(self):
        config = self._config_musica()
        aleatorio = bool(config.get("musica_aleatorio", False))
        repetir = cfg.normalizar_repetir(config.get("musica_repetir", "no"))
        etiquetas = tema.ALTO_CONTRASTE
        self.btn_aleatorio = _BotonBanda(
            self, _nombre_aleatorio(aleatorio), "shuffle",
            encendido=aleatorio, indicador=True,
            etiqueta=_(_ETIQUETA_ALEATORIO) if etiquetas else None)
        self.btn_anterior = _BotonBanda(
            self, _(ANTERIOR), "anterior",
            etiqueta=_(ANTERIOR) if etiquetas else None)
        self.btn_reproducir = _BotonBanda(
            self, _(REPRODUCIR), "play", encendido=True,
            etiqueta=_(REPRODUCIR) if etiquetas else None)
        self.btn_siguiente = _BotonBanda(
            self, _(SIGUIENTE), "siguiente",
            etiqueta=_(SIGUIENTE) if etiquetas else None)
        self.btn_repetir = _BotonBanda(
            self, _nombre_repetir(repetir), _simbolo_repetir(repetir),
            encendido=repetir != "no", indicador=True,
            etiqueta=_(_ETIQUETA_REPETIR) if etiquetas else None)
        self._grupo = riel_foco.GrupoFoco(self._botones())
        self._grupo._vigente = self.btn_reproducir
        self._grupo.vincular(self)
        for boton, metodo in zip(self._botones(), (
                "alternar_aleatorio", "anterior", "reproducir_o_pausar",
                "siguiente", "ciclar_repetir")):
            boton.Bind(wx.EVT_BUTTON,
                       lambda _evento, b=boton, m=metodo: self._pulsar(b, m))
        self.volumen = banda_volumen.BandaVolumen(self, self._al_volumen)

    def _botones(self):
        return (self.btn_aleatorio, self.btn_anterior, self.btn_reproducir,
                self.btn_siguiente, self.btn_repetir)

    def _config_musica(self):
        return getattr(self._control, "_config", None) or {}

    def _pulsar(self, boton, metodo):
        self._grupo.marcar(boton)
        getattr(self._control, metodo)()

    def _al_volumen(self, valor):
        self._control.fijar_volumen(valor)
        config = self._config_musica()
        self.volumen.poner_estado(
            self._silenciada(),
            config.get("musica_volumen", valor))

    def _tecla(self, accion):
        lee = getattr(self._control, "texto_atajo", None)
        return lee(accion) if callable(lee) else ""

    def _silenciada(self):
        lee = getattr(self._control, "silenciada", None)
        return bool(lee()) if callable(lee) else False

    def AcceptsFocusFromKeyboard(self):
        # La banda común deja fuera del Tab también lo que contiene. Así el
        # Tab entra y para en los mandos, no en el panel.
        return True

    def _reserva_derecha(self):
        if not hasattr(self, "btn_aleatorio"):
            return 0
        if tema.ALTO_CONTRASTE:
            return (self._ancho_bloque_contraste()
                    + self.FromDIP(_MARGEN_DERECHO))
        ancho = self.GetClientSize().width
        margen = (banda.ANCHO_RAMA if self._debe_dibujar_rama(ancho)
                  else _MARGEN_DERECHO)
        return self._ancho_bloque_normal() + self.FromDIP(margen)

    def _ancho_bloque_normal(self):
        return self.FromDIP(_ANCHO_BLOQUE)

    def _debe_dibujar_rama(self, ancho):
        if not self.CON_RAMA or tema.ALTO_CONTRASTE or not hasattr(self, "btn_aleatorio"):
            return False
        espacio = (ancho - self.FromDIP(80) - self._ancho_bloque_normal()
                   - self.FromDIP(banda.ANCHO_RAMA))
        return espacio >= self.FromDIP(_TITULO_MIN_RAMA)

    def _colocar_textos(self, ancho, alto):
        super()._colocar_textos(ancho, alto)
        if getattr(self, "volumen", None) is not None:
            self._colocar_mandos(ancho, alto)

    def _colocar_mandos(self, ancho, alto):
        if tema.ALTO_CONTRASTE:
            self._colocar_mandos_contraste(ancho, alto)
        else:
            self._colocar_mandos_normales(ancho, alto)

    def _colocar_mandos_normales(self, ancho, alto):
        x = max(0, ancho - self._reserva_derecha())
        for boton, diametro in zip(self._botones(), _DIAMETROS):
            lado = self.FromDIP(diametro)
            boton.SetMinSize((lado, lado))
            boton.SetSize(x, (alto - lado) // 2, lado, lado)
            x += lado + self.FromDIP(_SEPARACION)
        x -= self.FromDIP(_SEPARACION)
        self._colocar_volumen(
            x + self.FromDIP(_SEPARACION_VOLUMEN),
            (alto - self.FromDIP(banda_volumen.ALTO)) // 2)

    def _colocar_volumen(self, x, y):
        self.volumen.SetSize(
            x, y, self.FromDIP(banda_volumen.ANCHO),
            self.FromDIP(banda_volumen.ALTO))

    def _filas_contraste(self):
        botones = self._botones()
        fila1, fila2 = botones[:3], botones[3:]
        separacion = self.FromDIP(_SEPARACION)
        ancho1 = (sum(b.GetBestSize().width for b in fila1)
                  + separacion * (len(fila1) - 1))
        ancho2 = (sum(b.GetBestSize().width for b in fila2)
                  + separacion * (len(fila2) - 1)
                  + self.FromDIP(_SEPARACION_VOLUMEN)
                  + self.FromDIP(banda_volumen.ANCHO))
        return fila1, fila2, ancho1, ancho2

    def _ancho_bloque_contraste(self):
        if not hasattr(self, "btn_aleatorio"):
            return 0
        _f1, _f2, ancho1, ancho2 = self._filas_contraste()
        return max(ancho1, ancho2)

    def _colocar_fila_contraste(self, fila, x, y, alto_boton):
        separacion = self.FromDIP(_SEPARACION)
        for indice, boton in enumerate(fila):
            if indice:
                x += separacion
            ancho = boton.GetBestSize().width
            boton.SetMinSize((ancho, alto_boton))
            boton.SetSize(x, y, ancho, alto_boton)
            x += ancho
        return x

    def _colocar_mandos_contraste(self, ancho, alto):
        fila1, fila2, ancho1, ancho2 = self._filas_contraste()
        margen = self.FromDIP(_MARGEN_DERECHO)
        x0 = max(0, ancho - margen - max(ancho1, ancho2))
        alto_boton = max(b.GetBestSize().height for b in self._botones())
        alto_volumen = self.FromDIP(banda_volumen.ALTO)
        alto_fila2 = max(alto_boton, alto_volumen)
        separacion = self.FromDIP(_SEPARACION)
        total = alto_boton + separacion + alto_fila2
        y1 = max(0, (alto - total) // 2)
        self._colocar_fila_contraste(fila1, x0, y1, alto_boton)
        y2 = y1 + alto_boton + separacion
        x = self._colocar_fila_contraste(
            fila2, x0, y2 + (alto_fila2 - alto_boton) // 2, alto_boton)
        self._colocar_volumen(
            x + self.FromDIP(_SEPARACION_VOLUMEN),
            y2 + (alto_fila2 - alto_volumen) // 2)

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
        self._refrescar_mandos()
        self._ajustar_timer()

    def _poner_nombre(self, boton, nombre, accion):
        boton.poner_nombre(nombre, globo(nombre, self._tecla(accion)))

    def _refrescar_mandos(self):
        config = self._config_musica()
        aleatorio = bool(config.get("musica_aleatorio", False))
        repetir = cfg.normalizar_repetir(config.get("musica_repetir", "no"))
        self.btn_aleatorio.poner_encendido(aleatorio)
        self._poner_nombre(
            self.btn_aleatorio, _nombre_aleatorio(aleatorio),
            "musica_aleatorio")
        self._poner_nombre(self.btn_anterior, _(ANTERIOR), "musica_anterior")
        self._poner_nombre(
            self.btn_reproducir, _(REPRODUCIR), "musica_play")
        self._poner_nombre(
            self.btn_siguiente, _(SIGUIENTE), "musica_siguiente")
        self.btn_repetir.poner_encendido(repetir != "no")
        self.btn_repetir.poner_simbolo(_simbolo_repetir(repetir))
        self._poner_nombre(
            self.btn_repetir, _nombre_repetir(repetir), "musica_repetir")
        self.volumen.poner_estado(
            self._silenciada(),
            nuevo_volumen(config.get("musica_volumen", VOLUMEN_INICIAL), 0))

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
        self._cerrada = True
        evento.Skip()

    def detener(self):
        """Detiene el reloj de la banda."""
        self._cerrada = True
        if self._timer.IsRunning():
            self._timer.Stop()
