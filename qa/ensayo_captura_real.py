# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Comprueba con el OBS real de esta PC la captura de la última prueba.

Abre Prueba sin directo, muestra una tarjeta, espera a que la capa la
confirme y comprueba que `ensayo_captura.ultima` guardó los bytes y el
tamaño del lienzo. Se corre a mano, porque abre OBS:

    python qa/ensayo_captura_real.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import wx  # noqa: E402

from guyrapu.obs import obs_activacion, obs_cliente, obs_lanzador  # noqa: E402
from guyrapu.ui import ensayo_captura, ensayo_ventana  # noqa: E402
from guyrapu.ui import gui_envio_chat  # noqa: E402

LADO = 1280
ESPERA_OBS = 5.0
TOPE = 20.0
TEXTO = "Tarjeta de la sonda"


def _datos(respuesta):
    return (respuesta or {}).get("responseData", respuesta or {}) or {}


def _paso(bucle) -> None:
    while bucle.Pending():
        bucle.Dispatch()
    bucle.ProcessIdle()
    time.sleep(0.02)


def _esperar(bucle, condicion, segundos) -> bool:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if condicion():
            return True
        _paso(bucle)
    return condicion()


def _esperado_del_lienzo(cliente) -> tuple:
    lienzo = _datos(cliente.pedir("GetVideoSettings"))
    ancho = int(lienzo.get("baseWidth") or 0)
    alto = int(lienzo.get("baseHeight") or 0)
    if not ancho or not alto:
        return (0, 0)
    if ancho >= alto:
        salida_ancho = min(LADO, ancho)
        return (salida_ancho, round(alto * salida_ancho / ancho))
    salida_alto = min(LADO, alto)
    return (round(ancho * salida_alto / alto), salida_alto)


def _comprobar(nombre, bien, fallos) -> None:
    if bien:
        print(f"Bien: {nombre}.")
    else:
        print(f"Falla: {nombre}.")
        fallos.append(nombre)


def _marco():
    marco = wx.Frame(None, title="Última prueba de la sonda")
    marco.Hide()
    marco._conectado = False
    marco._ensayo = False
    marco._capa_video = None
    marco.chat_vivo = mock.Mock()
    marco._reiniciar_datos_sesion = mock.Mock()
    marco._encuesta_en_vivo = mock.Mock()
    marco._preguntas_en_vivo = mock.Mock()
    return marco


def _limpiar(marco) -> None:
    capa = getattr(marco, "_capa_video", None)
    if capa is None:
        return
    for que, accion in (
            ("detener el temporizador", capa._timer.Stop),
            ("cerrar el animador", capa._animador.cerrar),
            ("quitar todo de OBS", capa._escena.quitar_todo),
            ("cerrar la conexión con OBS", capa._cliente.cerrar)):
        try:
            accion()
        except Exception as error:
            print(f"Aviso: no se pudo {que}: {error}")


def _probar(marco, cliente, fallos) -> None:
    abierto = obs_activacion.obs_esta_en_ejecucion()
    _comprobar("OBS está abierto", abierto, fallos)
    if not abierto:
        return
    ensayo_ventana.abrir(marco)
    ventana = getattr(marco, "_ventana_ensayo", None)
    _comprobar("la prueba sin directo queda abierta", ventana is not None, fallos)
    if ventana is None:
        return
    bucle = wx.GUIEventLoop()
    try:
        with wx.EventLoopActivator(bucle):
            capa = gui_envio_chat.capa_de_video(marco)
            capa.agregar({"texto": TEXTO, "nombre": "Sonda",
                          "estilo": "clasico", "segundos_pantalla": 6})
            _comprobar(
                "la tarjeta se confirma en el vídeo",
                _esperar(bucle,
                         lambda: capa.cola.texto_visible() == TEXTO, TOPE),
                fallos)
            _comprobar(
                "la captura de la última prueba queda guardada",
                _esperar(bucle,
                         lambda: ensayo_captura.ultima(marco) is not None,
                         TOPE),
                fallos)
            ultima = ensayo_captura.ultima(marco)
            if ultima is None:
                return
            _comprobar("la captura tiene bytes",
                       isinstance(ultima.jpeg, bytes) and bool(ultima.jpeg),
                       fallos)
            esperado = _esperado_del_lienzo(cliente)
            _comprobar("la captura mide el lienzo esperado",
                       (ultima.ancho, ultima.alto) == esperado, fallos)
            print(f"Datos: {ultima.ancho}x{ultima.alto}, "
                  f"{len(ultima.jpeg)} bytes, texto {ultima.texto!r}.")
    finally:
        try:
            ventana._cerrar()
        except Exception as error:
            print(f"Aviso: no se pudo cerrar la prueba: {error}")
        _limpiar(marco)


def principal():
    _app = wx.App(False)
    marco = _marco()
    estaba_abierto = obs_activacion.obs_esta_en_ejecucion()
    cliente = obs_cliente.ClienteObs(obs_cliente.leer_ajustes())
    fallos = []
    try:
        obs_lanzador.asegurar_obs(cliente.conectar)
        if not estaba_abierto:
            time.sleep(ESPERA_OBS)
        if not cliente.conectado:
            cliente.conectar()
        _probar(marco, cliente, fallos)
    except Exception as error:
        print(f"Falla: {error}")
        fallos.append(str(error))
    finally:
        try:
            cliente.cerrar()
        except Exception as error:
            print(f"Aviso: no se pudo cerrar la conexión con OBS: {error}")
        try:
            marco.Destroy()
        except Exception as error:
            print(f"Aviso: no se pudo cerrar el marco de prueba: {error}")
        if not estaba_abierto:
            obs_lanzador.cerrar_obs()
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(principal())
