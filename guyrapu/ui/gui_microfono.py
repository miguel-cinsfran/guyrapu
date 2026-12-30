# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro para elegir el micrófono de OBS sin abrir OBS.

Lo abre el menú OBS con `abrir_microfono_obs`: consulta las
fuentes en un hilo y, con los datos, muestra el cuadro en la interfaz.
Cambiar de fuente y aplicar también consultan en hilos, cada vez con un
cliente nuevo que se cierra al terminar. El cuadro sigue abierto después
de aplicar, para probar otro dispositivo.
"""

from __future__ import annotations

import threading

import wx

from guyrapu.core import diagnostico
from guyrapu.core.config import guardar_opcion
from guyrapu.core.idioma import _
from guyrapu.obs import obs_audio
from guyrapu.obs import obs_cliente
from guyrapu.obs import obs_entradas_audio
from guyrapu.obs import obs_microfono_nuevo
from guyrapu.obs import permiso_windows
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui import (
    ayuda_manual, boton_motivo, confirmar, formulario, paleta, tecla_escape)
from guyrapu.ui.desplegable import crear, llenar
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.ui.preferencias_comun import fila_label
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)


def _conectar():
    """Cliente conectado al websocket de OBS; quien lo pide lo cierra."""
    cliente = obs_cliente.ClienteObs(obs_cliente.leer_ajustes())
    cliente.conectar()
    return cliente


def _cerrar(cliente) -> None:
    if cliente is None:
        return
    try:
        cliente.cerrar()
    except Exception as exc:
        logger.debug("No se pudo cerrar la conexión con OBS: %s", exc)


def _devolver_foco(frame, al_cerrar) -> None:
    try:
        if al_cerrar is not None:
            al_cerrar()
        else:
            frame.SetFocus()
    except Exception as exc:
        logger.debug("No se pudo devolver el foco: %s", exc)


class ControlSilencio:
    """Casilla que muestra y alterna el silencio de la fuente de audio elegida."""

    def __init__(self, gestor, casilla, operaciones, fuente, al_cambiar):
        self._gestor = gestor
        self._casilla = casilla
        self._operaciones = operaciones
        self._fuente = fuente
        self._al_cambiar = al_cambiar
        self.silenciado = False
        casilla.Bind(wx.EVT_CHECKBOX, self.alternar)

    def fijar(self, silenciado):
        self.silenciado = bool(silenciado)
        self._casilla.SetValue(self.silenciado)

    def alternar(self, event=None):
        if not self._operaciones.puede_correr():
            self._casilla.SetValue(self.silenciado)
            return
        fuente = self._fuente()
        if not fuente:
            self._casilla.SetValue(self.silenciado)
            anunciar(_("Elige una fuente de audio."))
            return
        querer = self._casilla.GetValue()
        self._operaciones.en_hilo(
            lambda: self._aplicar(fuente, querer), self._alternado)

    def _aplicar(self, fuente, querer):
        actual = bool(self._gestor.silenciada(fuente))
        if actual == bool(querer):
            return fuente, actual
        return fuente, bool(self._gestor.alternar_silencio(fuente))

    def _alternado(self, resultado):
        fuente, estado = resultado
        self.silenciado = bool(estado)
        self._casilla.SetValue(self.silenciado)
        # Traductores: {fuente} es la fuente de audio y {estado} su estado.
        anunciar(_("{fuente}: {estado}.").format(
            fuente=fuente,
            estado=_("silenciada") if self.silenciado else _("activa")))
        self._al_cambiar()


def microfono_preferido(frame) -> str:
    """El micrófono guardado en la configuración, o "" si el marco no la tiene."""
    config = getattr(frame, "_config", None) or {}
    return config.get("obs_microfono", "") or ""


def _leer_microfono(cliente, preferido, elegida="") -> tuple | None:
    fuentes = obs_entradas_audio.microfonos(cliente)
    if not fuentes:
        return None
    if not elegida:
        pares = [(nombre, obs_entradas_audio.TIPO_MICROFONO)
                 for nombre in fuentes]
        elegida = obs_audio.elegir_microfono(
            pares, preferido, obs_entradas_audio.microfono_especial(cliente))
    pares, actual = obs_entradas_audio.dispositivos(cliente, elegida)
    return fuentes, elegida, pares, actual


def _mostrar_dialogo(frame, al_cerrar, fuentes, elegida, pares, actual) -> None:
    dialogo = MicrofonoObsDialog(frame, fuentes, elegida, pares, actual)
    try:
        dialogo.ShowModal()
    finally:
        dialogo.Destroy()
    _devolver_foco(frame, al_cerrar)


def _guardar_fuente(frame, fuente) -> None:
    # RUTA_CONFIG vive en gui y solo vale tras iniciar: se lee tarde.
    from guyrapu.ui.gui import RUTA_CONFIG
    guardar_opcion(RUTA_CONFIG, "obs", "microfono", fuente)
    frame._config["obs_microfono"] = fuente


def _fallo_agregar(espera, exc) -> None:
    espera.terminar("error")
    anunciar(obs_cliente.mensaje_de_fallo_obs(exc))


def _agregar_microfono_listo(frame, al_cerrar, espera, fuente, datos) -> None:
    espera.terminar("listo")
    _guardar_fuente(frame, fuente)
    anunciar(_("Micrófono agregado a OBS."))
    _mostrar_dialogo(frame, al_cerrar, *datos)


def _agregar_microfono_en_obs(frame, al_cerrar, preferido, espera) -> None:
    cliente = None
    try:
        cliente = _conectar()
        fuente = obs_microfono_nuevo.agregar(cliente)
        datos = _leer_microfono(cliente, preferido, fuente)
    except Exception as exc:
        wx.CallAfter(_fallo_agregar, espera, exc)
    else:
        wx.CallAfter(_agregar_microfono_listo, frame, al_cerrar, espera,
                     fuente, datos)
    finally:
        _cerrar(cliente)


def _preguntar_agregar(frame, al_cerrar, preferido) -> None:
    if not confirmar.preguntar(
            frame,
            _("OBS no tiene ningún micrófono. ¿Quieres agregar el "
              "predeterminado de Windows? Se va a oír en todas tus escenas."),
            _("Agregar micrófono"), _("&Agregar"), _("&No"),
            predeterminado_si=True):
        _devolver_foco(frame, al_cerrar)
        return
    espera = EsperaSonora(frame)
    espera.empezar()
    diagnostico.crear_hilo(
        lambda: _agregar_microfono_en_obs(
            frame, al_cerrar, preferido, espera),
        "AgregarMicrofono").start()


def abrir_microfono_obs(frame, al_cerrar=None) -> None:
    """Lee los micrófonos en un hilo y abre el cuadro con lo que elija."""
    preferido = microfono_preferido(frame)

    def consultar():
        cliente = None
        try:
            cliente = _conectar()
            datos = _leer_microfono(cliente, preferido)
        except Exception as exc:
            wx.CallAfter(anunciar, obs_cliente.mensaje_de_fallo_obs(exc))
        else:
            if datos is None:
                wx.CallAfter(_preguntar_agregar, frame, al_cerrar, preferido)
            else:
                wx.CallAfter(_mostrar_dialogo, frame, al_cerrar, *datos)
        finally:
            _cerrar(cliente)

    diagnostico.crear_hilo(consultar, "MicrofonoObs").start()


class MicrofonoObsDialog(wx.Dialog):
    """Fuente de OBS y su dispositivo, para transmitir con ese micrófono."""

    _recargando = ""
    _aplicando = False

    def __init__(self, padre, fuentes, fuente, pares, actual):
        super().__init__(padre, title=_("Micrófono de OBS"),
                         name="DialogoMicrofonoObs")
        self._padre = padre
        self._valores = []
        self._parada = threading.Event()
        panel = wx.Panel(self)
        vs = wx.BoxSizer(wx.VERTICAL)
        self.rotulo_fuente = fila_label(panel, _("&Fuente de OBS:"))
        self.cho_fuente = crear(panel, _("Fuente de OBS"), list(fuentes))
        self.cho_fuente.SetMinSize((320, -1))
        if fuente:
            self.cho_fuente.SetStringSelection(fuente)
        formulario.agregar_fila(vs, self.rotulo_fuente, self.cho_fuente)
        self.rotulo_dispositivo = fila_label(panel, _("&Dispositivo:"))
        self.cho_dispositivo = crear(panel, _("Dispositivo"))
        self.cho_dispositivo.SetMinSize((320, -1))
        formulario.agregar_fila(
            vs, self.rotulo_dispositivo, self.cho_dispositivo)
        self._cargar_dispositivos(pares, actual)
        self.btn_aplicar = wx.Button(
            panel, wx.ID_ANY, _("&Aplicar"), name=_("Aplicar"))
        self.btn_aplicar.SetDefault()
        self.btn_cerrar = wx.Button(
            panel, wx.ID_CANCEL, _("&Cerrar"), name=_("Cerrar"))
        formulario.agregar_pie(vs, [self.btn_aplicar, self.btn_cerrar])
        formulario.ajustar_tamano(self, panel, vs)
        self.cho_fuente.Bind(wx.EVT_CHOICE, self._al_cambiar_fuente)
        self.btn_aplicar.Bind(wx.EVT_BUTTON, self._al_aplicar)
        self.btn_cerrar.Bind(wx.EVT_BUTTON, self._al_cerrar)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        paleta.pintar_ventana(self)
        self.cho_dispositivo.SetFocus()

    def _cargar_dispositivos(self, pares, actual) -> None:
        self._valores = [valor for _nombre, valor in pares]
        llenar(self.cho_dispositivo, [nombre for nombre, _valor in pares])
        buscado = actual or "default"
        if buscado in self._valores:
            self.cho_dispositivo.SetSelection(self._valores.index(buscado))

    def _motivo_en_curso(self) -> str:
        if self._aplicando:
            # Traductores: motivo del botón «Aplicar» mientras OBS aplica el cambio.
            return _("Aplicando el cambio")
        if self._recargando:
            # Traductores: motivo del botón «Aplicar» mientras se cargan los dispositivos.
            return _("Cargando los dispositivos")
        return ""

    def _actualizar_boton_aplicar(self) -> None:
        boton_motivo.poner(
            self.btn_aplicar, _("&Aplicar"), self._motivo_en_curso())

    def _espera_de_microfono(self):
        if not hasattr(self, "_espera"):
            self._espera = EsperaSonora(self)
        return self._espera

    def _cambiar_recargando(self, fuente) -> None:
        self._recargando = fuente
        if fuente:
            self._espera_de_microfono().empezar()
        self._actualizar_boton_aplicar()

    def _cambiar_aplicando(self, aplicando) -> None:
        self._aplicando = aplicando
        if aplicando:
            self._espera_de_microfono().empezar()
        self._actualizar_boton_aplicar()

    def _al_cambiar_fuente(self, event) -> None:
        # La fuente viaja como argumento: los hilos no leen controles.
        fuente = self.cho_fuente.GetStringSelection()
        self._cambiar_recargando(fuente)

        def recargar():
            cliente = None
            try:
                cliente = _conectar()
                pares, actual = obs_entradas_audio.dispositivos(
                    cliente, fuente)
            except Exception as exc:
                wx.CallAfter(
                    self._fallo_recarga, fuente,
                    obs_cliente.mensaje_de_fallo_obs(exc))
            else:
                wx.CallAfter(self._recarga_lista, fuente, pares, actual)
            finally:
                _cerrar(cliente)

        diagnostico.crear_hilo(recargar, "MicrofonoDispositivos").start()
        event.Skip()

    def _recarga_lista(self, fuente, pares, actual) -> None:
        if not self or fuente != self._recargando:
            return
        self._cargar_dispositivos(pares, actual)
        self._cambiar_recargando("")
        self._espera_de_microfono().terminar("listo")

    def _fallo_recarga(self, fuente, mensaje) -> None:
        if not self or fuente != self._recargando:
            return
        self._cambiar_recargando("")
        self._espera_de_microfono().terminar("error")
        anunciar(mensaje)

    def _al_aplicar(self, event) -> None:
        motivo = self._motivo_en_curso()
        if motivo:
            anunciar(motivo + ".")
            return
        # Fuente, valor y nombre viajan como argumentos: los hilos no leen
        # controles de wx, eso solo es seguro desde el hilo principal.
        fuente = self.cho_fuente.GetStringSelection()
        indice = self.cho_dispositivo.GetSelection()
        if indice == wx.NOT_FOUND or not 0 <= indice < len(self._valores):
            anunciar(_("Elige un dispositivo."))
            return
        valor = self._valores[indice]
        nombre = self.cho_dispositivo.GetStringSelection()
        parada = self._parada
        self._cambiar_aplicando(True)

        def aplicar():
            cliente = None
            try:
                cliente = _conectar()
                obs_entradas_audio.cambiar_dispositivo(cliente, fuente, valor)
                if obs_entradas_audio.silenciada(cliente, fuente):
                    senal = "silenciada"
                else:
                    senal = obs_entradas_audio.senal_microfono(
                        fuente, parada=parada)
            except Exception as exc:
                if not parada.is_set():
                    wx.CallAfter(
                        self._fallo_aplicacion,
                        obs_cliente.mensaje_de_fallo_obs(exc))
            else:
                if not parada.is_set():
                    wx.CallAfter(
                        self._aplicacion_lista, fuente, nombre, senal)
            finally:
                _cerrar(cliente)

        diagnostico.crear_hilo(aplicar, "MicrofonoAplicar").start()

    def _aplicacion_lista(self, fuente, nombre, senal) -> None:
        if not self:
            return
        self._cambiar_aplicando(False)
        _guardar_fuente(self._padre, fuente)
        # Traductores: {dispositivo} es el nombre del dispositivo elegido.
        anunciar(_("Micrófono cambiado: {dispositivo}.").format(
            dispositivo=nombre))
        if senal is False:
            _snd.reproducir("microfono_sin_senal")
            anunciar(permiso_windows.frase("microfono")
                     or _(obs_audio.TEXTO_SIN_SENAL))
            self._espera_de_microfono().terminar(None)
            return
        if senal == "silenciada":
            # Traductores: el micrófono quedó elegido pero OBS lo silencia.
            anunciar(_("El micrófono está silenciado en OBS."))
        elif senal is True:
            anunciar(_("El micrófono recibe sonido."))
        self._espera_de_microfono().terminar("listo")

    def _fallo_aplicacion(self, mensaje) -> None:
        if not self:
            return
        self._cambiar_aplicando(False)
        self._espera_de_microfono().terminar("error")
        anunciar(mensaje)

    def _al_cerrar(self, _event) -> None:
        self._parada.set()
        self._espera_de_microfono().detener()
        self.EndModal(wx.ID_CANCEL)

    def _al_tecla(self, event) -> None:
        if ayuda_manual.atender_f1(self, event, "microfono"):
            return
        if tecla_escape.es_escape(event.GetKeyCode()):
            self._al_cerrar(event)
            return
        event.Skip()
