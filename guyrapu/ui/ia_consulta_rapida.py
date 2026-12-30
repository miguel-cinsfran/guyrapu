# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Preguntar a la IA por la escena o el vídeo, sin abrir ventanas.

Ctrl+Mayús+F2 captura la escena actual de OBS, o el fotograma que muestra
el reproductor si OBS no está abierto, lo envía con la instrucción de
Preferencias y anuncia la respuesta. Al terminar, la conversación queda
guardada en la instancia: la ventana Preguntar a la IA la toma con
`tomar_conversacion` y arranca con ella.
"""

from __future__ import annotations

import weakref
from datetime import datetime

import wx

from guyrapu.ai import consulta
from guyrapu.ai import consulta_lista
from guyrapu.ai import conversacion
from guyrapu.ai import envio_ia
from guyrapu.ai import ventana_ia
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _, N_
from guyrapu.obs import obs_activacion
from guyrapu.obs import obs_captura_ia
from guyrapu.obs import obs_cliente
from guyrapu.obs.obs_panel import GestorPanelObs
from guyrapu.player import fotograma_video
from guyrapu.ui import ensayo_captura
from guyrapu.ui import gui_envio_chat
from guyrapu.ui import ia_privacidad
from guyrapu.ui.ia_captura_video import (
    ETIQUETA_FOTOGRAMA, TEXTO_FOTOGRAMA_FALLIDO, TEXTO_SIN_VIDEO)
from guyrapu.ui.ia_avisos_espera import AvisosDeEspera
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.voice.sound_player import reproducir

logger = diagnostico.obtener_logger(__name__)

# Traductores: aviso cuando ya hay una consulta rápida en curso; se anuncia sin abrir nada.
TEXTO_EN_CURSO = N_("Consulta rápida en curso.")
# Traductores: nombre de la captura guardada que se manda a la IA.
ETIQUETA_ULTIMA = N_("Última prueba")
# Traductores: empieza la respuesta cuando la IA describe la captura guardada.
PREFIJO_ULTIMA = N_("Última prueba, ya fuera del vídeo: ")


class ConsultaRapida:
    """Una consulta rápida por ventana principal, con su estado.

    Guarda la conversación que deja para la ventana Preguntar a la IA.
    Al marco lo usa como padre y, sin OBS, para llegar al reproductor.
    """

    def __init__(self, frame):
        try:
            self._marco = weakref.ref(frame)
        except TypeError:
            self._marco = lambda: frame
        self._en_curso = False
        self._prefijo = ""
        self._guardada = None
        self._avisos = AvisosDeEspera(frame)

    @property
    def _frame(self):
        try:
            marco = self._marco()
        except Exception as fallo:
            logger.warning("ConsultaRapida: sin marco: %s", fallo)
            return None
        if marco is None:
            return None
        try:
            borrandose = marco.IsBeingDeleted()
        except Exception as fallo:
            logger.warning("ConsultaRapida: sin estado del marco: %s", fallo)
            borrandose = False
        return None if borrandose else marco

    def consultar(self) -> None:
        marco = self._frame
        if marco is None:
            return
        if self._en_curso:
            anunciar(_(TEXTO_EN_CURSO))
            return
        self._prefijo = ""
        if not obs_activacion.obs_esta_en_ejecucion():
            reproductor = fotograma_video.reproductor_de(marco)
            if not fotograma_video.muestra_video(reproductor):
                anunciar(_(TEXTO_SIN_VIDEO))
                reproducir("ia_error")
                return
            self._en_curso = True
            diagnostico.crear_hilo(
                self._capturar_video_en_hilo, "ConsultaRapidaFotograma",
                args=(reproductor,)).start()
            return
        texto = gui_envio_chat.capa_de_video(marco).cola.texto_visible()
        if not texto and getattr(marco, "_ensayo", False):
            ultima = ensayo_captura.ultima(marco)
            if ultima is not None:
                self._prefijo = _(PREFIJO_ULTIMA)
                self._en_curso = True
                diagnostico.crear_hilo(
                    self._ultima_en_hilo, "ConsultaRapidaUltima",
                    args=(ultima,)).start()
                return
        self._en_curso = True
        diagnostico.crear_hilo(
            self._capturar_en_hilo, "ConsultaRapidaCapturar",
            args=(texto,)).start()

    def tomar_conversacion(self):
        tomada = self._guardada
        self._guardada = None
        return tomada

    def _capturar_en_hilo(self, texto) -> None:
        cliente = obs_cliente.ClienteObs(obs_cliente.leer_ajustes())
        try:
            cliente.conectar()
            opcion = obs_captura_ia.opciones(cliente)[0]
            captura = obs_captura_ia.capturar(cliente, opcion)
        except obs_captura_ia.CapturaFallida as fallo:
            wx.CallAfter(self._vuelta_fallo, str(fallo))
            return
        except Exception as fallo:
            wx.CallAfter(self._vuelta_fallo,
                         obs_cliente.mensaje_de_fallo_obs(fallo))
            return
        finally:
            try:
                cliente.cerrar()
            except Exception as fallo:
                logger.warning("ConsultaRapida: no se pudo cerrar OBS: %s",
                               fallo)
        wx.CallAfter(self._vuelta_captura, opcion, captura,
                     self._descripcion_para(texto))

    def _descripcion_para(self, texto) -> str:
        return conversacion.descripcion_con_video(
            self._descripcion_escena(), texto)

    def _ultima_en_hilo(self, ultima) -> None:
        etiqueta = _(ETIQUETA_ULTIMA)
        opcion = obs_captura_ia.OpcionCaptura(etiqueta, etiqueta,
                                              ultima.ancho, ultima.alto)
        captura = obs_captura_ia.Captura(ultima.jpeg, ultima.ancho,
                                         ultima.alto, False)
        wx.CallAfter(self._vuelta_captura, opcion, captura,
                     self._descripcion_para(ultima.texto))

    def _capturar_video_en_hilo(self, reproductor) -> None:
        try:
            (jpeg, ancho, alto) = fotograma_video.capturar(reproductor)
        except Exception as fallo:
            logger.warning("ConsultaRapida: sin fotograma: %s", fallo)
            wx.CallAfter(self._vuelta_fallo, _(TEXTO_FOTOGRAMA_FALLIDO))
            return
        etiqueta = _(ETIQUETA_FOTOGRAMA)
        opcion = obs_captura_ia.OpcionCaptura(etiqueta, etiqueta, ancho, alto)
        captura = obs_captura_ia.Captura(jpeg, ancho, alto, None)
        wx.CallAfter(self._vuelta_captura, opcion, captura, "")

    def _descripcion_escena(self) -> str:
        gestor = GestorPanelObs()
        try:
            gestor.conectar()
            return gestor.descripcion_escena()
        except Exception as fallo:
            logger.warning("ConsultaRapida: sin descripción: %s", fallo)
            return ""
        finally:
            try:
                gestor.cerrar()
            except Exception as fallo:
                logger.warning("ConsultaRapida: no se pudo cerrar: %s",
                               fallo)

    def _vuelta_fallo(self, mensaje) -> None:
        if not self._frame:
            return
        self._en_curso = False
        anunciar(mensaje)
        reproducir("ia_error")

    def _avisar_negra(self, opcion, captura) -> None:
        from guyrapu.ui import ia_agregar_captura
        self._en_curso = False
        anunciar(ia_agregar_captura.texto_negra(
            opcion.etiqueta, captura.motivo, captura.fuente_motivo))
        reproducir("ia_imagen_negra")

    def _avisar_cancelada(self) -> None:
        self._en_curso = False
        anunciar(_(ventana_ia.TEXTO_CANCELADA))
        reproducir("ia_error")

    def _vuelta_captura(self, opcion, captura, descripcion) -> None:
        marco = self._frame
        if not marco:
            return
        if captura.negra is True:
            self._avisar_negra(opcion, captura)
            return
        charla = conversacion.Conversacion()
        charla.agregar_captura(captura.jpeg, opcion.fuente,
                               ventana_ia.hora_de(datetime.now()))
        try:
            lista = consulta_lista.armar(charla, "", descripcion)
        except (conversacion.SinCaptura, conversacion.SinTexto,
                consulta.FaltaConfiguracion) as fallo:
            self._en_curso = False
            anunciar(consulta.texto_de_error(fallo))
            reproducir("ia_error")
            return
        if not ia_privacidad.confirmar(
                marco, lista.ajustes, lista.nombre_proveedor):
            self._avisar_cancelada()
            return
        reproducir("ia_enviada")
        self._avisos.empezar(lista.ajustes.decir_analizando)
        diagnostico.crear_hilo(self._enviar_en_hilo, "ConsultaRapidaEnviar",
                               args=(charla, lista.preparada, lista.clave,
                                     descripcion)).start()

    def _enviar_en_hilo(self, charla, preparada, clave,
                        descripcion) -> None:
        try:
            respuesta = envio_ia.enviar(preparada.pedido, clave,
                                        preparada.tiempo_espera)
        except Exception as fallo:
            wx.CallAfter(self._vuelta_fallo_envio, fallo)
            return
        wx.CallAfter(self._vuelta_envio, charla, preparada, clave,
                     descripcion, respuesta)

    def _vuelta_envio(self, charla, preparada, clave, descripcion,
                      respuesta) -> None:
        if not self._frame:
            logger.warning("ConsultaRapida: sin ventana para la respuesta")
            return
        self._avisos.frenar()
        self._en_curso = False
        if self._prefijo:
            respuesta.texto = self._prefijo + respuesta.texto
            self._prefijo = ""
        try:
            texto = consulta.consultar(charla, preparada, clave,
                                       enviar=lambda *args: respuesta)
        except Exception as fallo:
            self._avisar_fallo(fallo)
            return
        self._guardada = (charla, descripcion)
        reproducir("ia_respuesta")
        anunciar(texto)

    def _vuelta_fallo_envio(self, fallo) -> None:
        if not self._frame:
            return
        self._avisos.frenar()
        self._en_curso = False
        self._avisar_fallo(fallo)

    def _avisar_fallo(self, fallo) -> None:
        try:
            detalle = fallo.detalle
        except AttributeError:
            detalle = str(fallo)
        logger.warning("ConsultaRapida: falló la consulta: %s", detalle)
        reproducir("ia_error")
        anunciar(consulta.texto_de_error(fallo))


_INSTANCIAS: dict = {}


def _instancia_para(frame):
    instancia = _INSTANCIAS.get(id(frame))
    if instancia is not None and instancia._frame is frame:
        return instancia
    instancia = ConsultaRapida(frame)
    _INSTANCIAS[id(frame)] = instancia
    return instancia


def consultar(frame) -> None:
    """Pregunta por la escena actual sin abrir ninguna ventana."""
    _instancia_para(frame).consultar()


def tomar_conversacion(frame):
    """La conversación guardada y su descripción, olvidadas al tomarlas."""
    instancia = _INSTANCIAS.get(id(frame))
    if instancia is None or instancia._frame is not frame:
        return None
    return instancia.tomar_conversacion()
