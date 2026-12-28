# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ambiente del monte en bucle, de día o de noche, con fundidos suaves.

La interfaz llama a `poner`, `callar`, `atenuar` y `cerrar`, y todas
vuelven enseguida: cargar las grabaciones y abrir el dispositivo es del
hilo propio. `llenar` solo mezcla numpy y no abre archivos, no escribe en
el registro ni espera un cerrojo.
"""

from __future__ import annotations

import sys
import threading
import wave

import numpy as np

from guyrapu.core import diagnostico, paths
from guyrapu.voice import reproductor_pcm

logger = diagnostico.obtener_logger(__name__)

_SEG_FUNDIDO = 2.0
_SEG_CRUCE = 2.0
_SEG_VOZ = 0.3
_FACTOR_VOZ = 1.0 / 3.0


def _inicializar_com():
    """Inicializa COM en el hilo propio para que WASAPI abra el flujo."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        return ctypes.windll.ole32.CoInitializeEx(None, 0) in (0, 1)
    except Exception as exc:
        logger.debug("No se pudo inicializar COM en el hilo del ambiente: %s",
                     exc)
        return False


def _cerrar_com():
    try:
        import ctypes
        ctypes.windll.ole32.CoUninitialize()
    except Exception as exc:
        logger.debug("No se pudo cerrar COM en el hilo del ambiente: %s", exc)


def _leer_wav(ruta):
    with wave.open(str(ruta), "rb") as wav:
        canales = wav.getnchannels()
        ancho = wav.getsampwidth()
        tasa = wav.getframerate()
        crudo = wav.readframes(wav.getnframes())
    if ancho != 2:
        raise ValueError(f"{ruta.name}: se esperaba PCM de 16 bits")
    datos = np.frombuffer(crudo, dtype="<i2")
    datos = datos.reshape(-1, canales).astype(np.float32) / 32768.0
    return datos, tasa, canales


def _cargar_grabaciones():
    carpeta = paths.carpeta_sonidos() / "ambiente"
    dia, tasa_dia, canales_dia = _leer_wav(carpeta / "monte_dia.wav")
    noche, tasa_noche, canales_noche = _leer_wav(carpeta / "monte_noche.wav")
    if (tasa_dia != tasa_noche or canales_dia != canales_noche
            or len(dia) != len(noche)):
        raise ValueError("Las grabaciones del ambiente no coinciden en formato")
    return {"dia": dia, "noche": noche}, tasa_dia, canales_dia


def _muestras_bucle(buf, inicio, cuadros):
    largo = len(buf)
    if inicio + cuadros <= largo:
        return buf[inicio:inicio + cuadros]
    indices = (inicio + np.arange(cuadros)) % largo
    return buf[indices]


def _valor_rampa(valor, destino, paso, restante, cuadros):
    if restante <= 0:
        return np.full(cuadros, valor, np.float64), valor, 0
    tomar = min(cuadros, restante)
    valores = np.empty(cuadros, np.float64)
    valores[:tomar] = valor + paso * np.arange(1, tomar + 1, dtype=np.float64)
    if tomar == restante:
        valores[tomar - 1] = destino
        nuevo = destino
    else:
        nuevo = float(valores[tomar - 1])
    if tomar < cuadros:
        valores[tomar:] = nuevo
    return valores, nuevo, restante - tomar


def _rampa(valor, destino, paso, restante, objetivo, duracion, cuadros):
    if objetivo != destino:
        destino = objetivo
        if valor == objetivo:
            paso, restante = 0.0, 0
        else:
            restante = max(1, int(duracion))
            paso = (objetivo - valor) / restante
    valores, valor, restante = _valor_rampa(
        valor, destino, paso, restante, cuadros)
    return valores, valor, destino, paso, restante


class Ambiente:
    """Reproduce el monte en un hilo propio, si la regla lo deja sonar."""

    def __init__(self, abrir=None):
        self._abrir = abrir or reproductor_pcm.abrir_continua
        self._candado = threading.Lock()
        self._hilo = None
        self._stream = None
        self._audios = None
        self._tasa = 0
        self._indice = 0
        self._activo = False
        self._apagando = False
        self._momento = "dia"
        self._nivel = 0.0
        self._atenuar = False
        self._parar = threading.Event()
        self._fundido_listo = threading.Event()
        self._pedido_intento = None
        self._aviso_fallado = None
        self._reiniciar_rampas(0)

    def poner(self, momento, nivel):
        """Pide el momento del día y el volumen; arranca si hace falta."""
        momento = "noche" if momento == "noche" else "dia"
        nivel = max(0.0, min(1.0, float(nivel)))
        with self._candado:
            self._momento = momento
            self._nivel = nivel
            self._activo = True
            self._apagando = False
            self._fundido_listo.clear()
            self._parar.clear()
            if self._hilo is None or not self._hilo.is_alive():
                self._hilo = threading.Thread(
                    target=self._hilo_audio, name="ambiente-monte",
                    daemon=True)
                self._hilo.start()

    def atenuar(self, si):
        """Baja la ganancia mientras habla la voz."""
        self._atenuar = bool(si)

    def callar(self):
        """Funde hasta callar y suelta el dispositivo al terminar."""
        with self._candado:
            self._activo = False
            if self._hilo is None or not self._hilo.is_alive():
                self._apagando = False
                self._fundido_listo.clear()
                return
            if not self._apagando:
                self._fundido_listo.clear()
            self._apagando = True

    def cerrar(self):
        """Cierra al salir de la app sin esperar más de 300 milisegundos."""
        with self._candado:
            self._activo = False
            self._apagando = True
            self._parar.set()
            hilo = self._hilo
        if hilo is not None and hilo is not threading.current_thread():
            hilo.join(0.3)
        with self._candado:
            vivo = self._hilo is not None and self._hilo.is_alive()
            stream, self._stream = self._stream, None
            if not vivo:
                self._hilo = None
                self._audios = None
        if stream is not None:
            self._cerrar_stream(stream)

    def _reiniciar_rampas(self, tasa):
        self._tasa = tasa
        self._indice = 0
        momento = 1.0 if self._momento == "noche" else 0.0
        self._w_valor = momento
        self._w_destino = momento
        self._w_paso = 0.0
        self._w_restante = 0
        self._g_valor = 0.0
        self._g_destino = None
        self._g_paso = 0.0
        self._g_restante = 0
        self._v_valor = 1.0
        self._v_destino = None
        self._v_paso = 0.0
        self._v_restante = 0

    def _hilo_audio(self):
        try:
            while True:
                exito = self._intentar()
                with self._candado:
                    if (exito and self._activo and not self._apagando
                            and not self._parar.is_set()):
                        continue
                    if self._hilo is threading.current_thread():
                        self._hilo = None
                    return
        except Exception as exc:
            self._registrar_fallo(exc)
            with self._candado:
                if self._hilo is threading.current_thread():
                    self._hilo = None

    def _intentar(self):
        com = _inicializar_com()
        stream = None
        try:
            stream = self._preparar()
            if stream is None:
                return False
            try:
                self._esperar_fin(stream)
            except Exception as exc:
                self._registrar_fallo(exc)
                return False
            return True
        finally:
            self._soltar_stream(stream)
            if com:
                _cerrar_com()

    def _preparar(self):
        with self._candado:
            self._pedido_intento = (self._momento, self._nivel)
        try:
            audios, tasa, canales = _cargar_grabaciones()
            self._audios = audios
            self._reiniciar_rampas(tasa)
            stream = self._abrir(tasa, canales, self._llenar)
            if stream is None:
                raise RuntimeError("la salida de audio no devolvió un flujo")
        except Exception as exc:
            self._registrar_fallo(exc)
            self._audios = None
            return None
        with self._candado:
            self._stream = stream
            self._aviso_fallado = None
        return stream

    def _esperar_fin(self, stream):
        while not self._parar.is_set():
            if self._fundido_listo.wait(0.02):
                with self._candado:
                    if (self._activo and not self._apagando
                            and not self._parar.is_set()):
                        self._fundido_listo.clear()
                        continue
                    return
            if not getattr(stream, "active", True):
                raise RuntimeError("se perdió la salida de audio")

    def _soltar_stream(self, stream):
        with self._candado:
            guardado, self._stream = self._stream, None
            self._audios = None
        self._cerrar_stream(stream if stream is not None else guardado)

    def _cerrar_stream(self, stream):
        if stream is None:
            return
        try:
            stream.stop()
        except Exception as exc:
            logger.debug("No se pudo detener el ambiente: %s", exc)
        try:
            stream.close()
        except Exception as exc:
            logger.debug("No se pudo cerrar el ambiente: %s", exc)

    def _registrar_fallo(self, exc):
        pedido = self._pedido_intento
        if pedido is not None and self._aviso_fallado == pedido:
            logger.debug("El ambiente del monte sigue en silencio: %s", exc)
        else:
            logger.warning("El ambiente del monte queda en silencio: %s", exc)
            self._aviso_fallado = pedido

    def _llenar(self, salida, cuadros):
        audios = self._audios
        if audios is None:
            salida.fill(0)
            return
        tasa = self._tasa
        objetivo_w = 1.0 if self._momento == "noche" else 0.0
        (w_vals, self._w_valor, self._w_destino,
         self._w_paso, self._w_restante) = _rampa(
            self._w_valor, self._w_destino, self._w_paso,
            self._w_restante, objetivo_w, _SEG_CRUCE * tasa, cuadros)
        if self._apagando:
            objetivo_g = 0.0
        else:
            objetivo_g = self._nivel if self._activo else 0.0
        (g_vals, self._g_valor, self._g_destino,
         self._g_paso, self._g_restante) = _rampa(
            self._g_valor, self._g_destino, self._g_paso,
            self._g_restante, objetivo_g, _SEG_FUNDIDO * tasa, cuadros)
        objetivo_v = _FACTOR_VOZ if self._atenuar else 1.0
        (v_vals, self._v_valor, self._v_destino,
         self._v_paso, self._v_restante) = _rampa(
            self._v_valor, self._v_destino, self._v_paso,
            self._v_restante, objetivo_v, _SEG_VOZ * tasa, cuadros)
        inicio = self._indice
        dia = _muestras_bucle(audios["dia"], inicio, cuadros)
        noche = _muestras_bucle(audios["noche"], inicio, cuadros)
        angulo = w_vals * (np.pi / 2.0)
        mezcla = (dia * np.cos(angulo)[:, None]
                  + noche * np.sin(angulo)[:, None])
        salida[:] = (mezcla * (g_vals * v_vals)[:, None]).astype(
            np.float32, copy=False)
        self._indice = (inicio + cuadros) % len(audios["dia"])
        if self._apagando and self._g_restante == 0 and self._g_valor == 0.0:
            self._fundido_listo.set()
