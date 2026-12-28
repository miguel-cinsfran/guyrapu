# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Une a Guy con la ventana principal: eventos, datos, voz y ambiente."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import time

import wx

from guyrapu.core import ambiente_regla, config_guy, diagnostico, sucesos_guy
from guyrapu.ui.guy import momento
from guyrapu.ui.guy.vida import TODO
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)


@dataclass
class OpcionesGuy:
    """Valores de fábrica; Preferencias las cambiará en caliente."""

    sonidos_solos: bool = True
    sonidos_al_tocar: bool = True
    ambiente: bool = False
    volumen_ambiente: float = 0.5
    mostrar: bool = True
    movimiento: str = TODO
    anunciar: bool = False


def _modo(config, clave):
    valor = config.get(clave, TODO)
    return valor if valor in config_guy.MODOS else TODO


def opciones_desde_config(config) -> OpcionesGuy:
    """Traduce las claves guy_ de la configuración a las opciones de Guy."""
    sonidos = _modo(config, "guy_sonidos")
    try:
        volumen = max(0, min(100, int(
            config.get("guy_volumen_ambiente", 50))))
    except (TypeError, ValueError):
        volumen = 50
    return OpcionesGuy(
        sonidos_solos=sonidos == "todo",
        sonidos_al_tocar=sonidos in ("todo", "al_tocar"),
        ambiente=bool(config.get("guy_ambiente", False)),
        volumen_ambiente=volumen / 100.0,
        mostrar=bool(config.get("guy_mostrar", True)),
        movimiento=_modo(config, "guy_movimientos"),
        anunciar=bool(config.get("guy_anunciar", False)),
    )


def _ambiente_real():
    # Trae numpy, que no se carga al arrancar.
    from guyrapu.voice import ambiente
    return ambiente.Ambiente()


class GuyEnLaApp:
    """Recibe los sonidos del directo en cualquier hilo y los lleva a la interfaz."""

    def __init__(self, frame, guy, opciones=None, crear_ambiente=None,
                 reloj=None, hora=None):
        self._frame = frame
        self.guy = guy
        self.opciones = opciones or OpcionesGuy()
        self._crear_ambiente = crear_ambiente or _ambiente_real
        self._reloj = reloj or time.monotonic
        self._hora = hora or (lambda: datetime.now().time())
        self._cuenta = sucesos_guy.Cuenta()
        self._ambiente = None
        self._ambiente_estado = None
        self._atenuado = False
        self._cerrado = False
        _snd.escuchar(self._al_sonido)

    def _vivo(self):
        if self._cerrado or self._frame is None:
            return False
        return getattr(self._frame, "_alive", True) is not False

    def _al_sonido(self, evento):
        if not self._vivo():
            return
        sono = _snd.puede_sonar()
        try:
            wx.CallAfter(self._procesar_sonido, evento, sono)
        except Exception as error:
            logger.debug("Guy: no se pudo pasar el evento a la interfaz: %s",
                         error)

    def _procesar_sonido(self, evento, sono):
        if not self._vivo():
            return
        ahora = self._reloj()
        if evento == "conectado":
            self._cuenta.reiniciar(ahora)
        elif evento in sucesos_guy.CIERRAN:
            self._cuenta.cerrar(ahora)
        suceso = sucesos_guy.suceso_de(evento)
        if suceso is not None:
            self.guy.reaccionar(suceso, ahora)
        if sono:
            self.guy.ritmo.sono_la_app(ahora)

    def registrar_mensaje(self, registro):
        if not self._vivo():
            return
        self._cuenta.anotar(registro, self._reloj())

    def datos(self):
        return self._cuenta.datos(self._reloj())

    def hablando(self):
        worker = getattr(self._frame, "_worker", None)
        hablar = getattr(worker, "hablando", None)
        if not callable(hablar):
            return False
        try:
            return bool(hablar())
        except Exception as error:
            logger.debug("Guy: no se pudo saber si habla la voz: %s", error)
            return True

    def cambiar_opciones(self, **cambios):
        for nombre, valor in cambios.items():
            if hasattr(self.opciones, nombre):
                setattr(self.opciones, nombre, valor)
        if self._vivo():
            self._actualizar_ambiente()

    def cerrar(self):
        if self._cerrado:
            return
        self._cerrado = True
        _snd.escuchar(None)
        actual, self._ambiente = self._ambiente, None
        self._ambiente_estado = None
        self._atenuado = False
        if actual is not None:
            try:
                actual.cerrar()
            except Exception as error:
                logger.debug("Guy: no se pudo cerrar el ambiente: %s", error)

    def _condiciones_de_fondo(self):
        if not self.opciones.mostrar:
            return False
        if not self._en_primer_plano():
            return False
        transmitiendo, grabando = self._obs_activo()
        if transmitiendo or grabando:
            return False
        if not _snd.puede_sonar():
            return False
        if self._musica_sonando() or self._video_sonando():
            return False
        return not self.hablando()

    def puede_sonar_solo(self):
        return bool(self.opciones.sonidos_solos) and self._condiciones_de_fondo()

    def puede_anunciar_solo(self):
        return (bool(self.opciones.anunciar)
                and self._condiciones_de_fondo())

    def _en_primer_plano(self):
        frame = self._frame
        try:
            if frame is None or not frame.IsShown() or frame.IsIconized():
                return False
            activa = getattr(frame, "IsActive", None)
            if callable(activa) and not activa():
                return False
            for ventana in wx.GetTopLevelWindows():
                if ventana is frame:
                    continue
                if ventana.IsShown():
                    return False
            return True
        except Exception as error:
            logger.debug("Guy: no se pudo saber si la ventana está al frente: %s",
                         error)
            return False

    def _obs_activo(self):
        try:
            from guyrapu.ui import riel as _riel
            transmitiendo = bool(_riel._transmitiendo(self._frame))
            vigilante = getattr(self._frame, "_obs_vigilante", None)
            estado = vigilante.estado() if vigilante is not None else None
            if estado is None:
                return transmitiendo, False
            transmision = getattr(estado, "transmision", None) or {}
            grabacion = getattr(estado, "grabacion", None) or {}
            transmitiendo = transmitiendo or bool(
                transmision.get("outputActive"))
            grabando = bool(grabacion.get("outputActive"))
            return bool(transmitiendo), grabando
        except Exception as error:
            logger.debug("Guy: no se pudo leer OBS; se calla todo: %s", error)
            return True, True

    def _musica_sonando(self):
        try:
            control = getattr(self._frame, "_musica", None)
            estado = control.estado() if control is not None else None
            if estado is None:
                return False
            return bool(estado.actual is not None
                        and not estado.pausado and not estado.terminado)
        except Exception as error:
            logger.debug("Guy: no se pudo leer la música: %s", error)
            return True

    def _video_sonando(self):
        try:
            panel = getattr(self._frame, "_rep_panel", None)
            if panel is None:
                return False
            if bool(getattr(panel, "_intencion_reproducir", False)):
                return True
            metodo = getattr(panel, "_estado_vlc_actual", None)
            if callable(metodo):
                return (metodo() or "").lower() == "playing"
            return False
        except Exception as error:
            logger.debug("Guy: no se pudo leer el reproductor: %s", error)
            return True

    def _debe_ambiente(self):
        if not self.opciones.ambiente:
            return False
        transmitiendo, grabando = self._obs_activo()
        return ambiente_regla.debe_sonar(
            encendido=True,
            transmitiendo=transmitiendo,
            grabando=grabando,
            sonidos_silenciados=not _snd.puede_sonar(),
            musica_sonando=self._musica_sonando(),
            video_sonando=self._video_sonando(),
            segundo_plano=not self._en_primer_plano(),
        )

    def _actualizar_ambiente(self):
        if not self._debe_ambiente():
            if (self._ambiente is not None
                    and self._ambiente_estado is not None
                    and self._ambiente_estado[0]):
                self._ambiente.callar()
            self._ambiente_estado = (False, None, None)
            return
        momento_actual = momento.momento(self._hora())
        volumen = max(0.0, min(1.0, float(self.opciones.volumen_ambiente)))
        if self._ambiente is None:
            self._ambiente = self._crear_ambiente()
        estado = (True, momento_actual, volumen)
        if estado != self._ambiente_estado:
            self._ambiente.poner(momento_actual, volumen)
            self._ambiente_estado = estado
        hablando = self.hablando()
        if hablando != self._atenuado:
            self._ambiente.atenuar(hablando)
            self._atenuado = hablando

    def poner_al_dia(self):
        if not self._vivo():
            return
        ahora = self._reloj()
        if (getattr(self._frame, "_conectado", True)
                and self._cuenta.revisar_silencio(ahora)):
            self.guy.reaccionar("callado", ahora)
        self._actualizar_ambiente()
