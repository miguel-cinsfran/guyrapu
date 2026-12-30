# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dobles que dejan sin contestar los servicios que usan los botones del carril.

Cada servicio espera su propio evento hasta que se lo suelta o vencen 60
segundos, y entonces termina con un error que la aplicación ya maneja. Las
claves son las que pide el botón y viven solo en el doble: no se escriben en
ningún campo ni archivo.
"""

from __future__ import annotations

import threading

ESTADO = "esperas_sin_contestar"
SOLTAR = "esperas_reales"
CLAVE = "clave-de-prueba"
TOPE_S = 60.0

_CREDENCIALES_VACIAS = {
    "api_key": "",
    "oauth_client_id": "",
    "oauth_client_secret": "",
    "token": None,
    "elevenlabs_clave": "",
    "restream_token": None,
}
_PENDIENTES = []
_ESPERAS = []
_MOTORES = []
_SIN_MOTOR = object()


class _SinContestar:
    """Un servicio que no contesta hasta que se lo suelta o vence el tope."""

    def __init__(self, error):
        self._evento = threading.Event()
        self._error = error

    def esperar(self):
        self._evento.wait(TOPE_S)
        raise self._error()

    def soltar(self):
        self._evento.set()


def _error_ia():
    from guyrapu.ai import protocolos

    return protocolos.ErrorIA(
        protocolos.TIEMPO_AGOTADO,
        "el servicio de prueba no contestó en el carril de NVDA")


def _error_servicio():
    return OSError(
        "el servicio de prueba no contestó en el carril de NVDA")


def _en_ui(funcion, *args):
    import wx

    wx.CallAfter(funcion, *args)


def _reemplazar(modulo, nombre, valor):
    _PENDIENTES.append((modulo, nombre, getattr(modulo, nombre)))
    setattr(modulo, nombre, valor)


def _elegir_elevenlabs(ventana):
    # El motor se cambia solo en memoria mientras dura la entrada: el archivo
    # no se toca y las demás ventanas lo ven como estaba.
    config = getattr(ventana, "_config", None)
    if not isinstance(config, dict):
        return
    _MOTORES.append((config, config.get("motor", _SIN_MOTOR)))
    config["motor"] = "elevenlabs"


def _doble_comprobar_eleven(espera):
    def comprobar(_clave, _al_ok, al_fallo):
        def consultar():
            try:
                espera.esperar()
            except Exception as exc:
                _en_ui(al_fallo, str(exc))

        threading.Thread(target=consultar, name="ComprobarClaveEleven",
                         daemon=True).start()

    return comprobar


def _poner_credenciales(credenciales):
    _reemplazar(credenciales, "cargar", lambda: dict(_CREDENCIALES_VACIAS))
    _reemplazar(credenciales, "guardar", lambda _datos: False)
    _reemplazar(credenciales, "guardar_campo",
                lambda _clave, _valor: False)
    _reemplazar(credenciales, "usa_cliente_de_la_app",
                lambda _datos=None: False)
    _reemplazar(
        credenciales, "efectivas",
        lambda _datos=None: {
            **_CREDENCIALES_VACIAS,
            "oauth_client_id": CLAVE,
            "oauth_client_secret": CLAVE,
        })


def poner(_ventana=None):
    """Deja los servicios de Preferencias esperando una respuesta que no llega."""
    from guyrapu.ai import catalogo, envio_ia, opciones_ia
    from guyrapu.ui import (clave_elevenlabs, preferencias_ia_clave,
                            preferencias_voz_eleven)
    from guyrapu.youtube import credenciales, youtube_api

    espera_ia = _SinContestar(_error_ia)
    espera_catalogo = _SinContestar(_error_ia)
    espera_eleven = _SinContestar(_error_servicio)
    espera_login = _SinContestar(_error_servicio)
    _ESPERAS.extend((espera_ia, espera_catalogo, espera_eleven, espera_login))

    _reemplazar(envio_ia, "enviar",
                lambda *_args, **_kwargs: espera_ia.esperar())
    _reemplazar(catalogo, "descargar",
                lambda *_args, **_kwargs: espera_catalogo.esperar())
    _reemplazar(preferencias_ia_clave.SeccionClaveIA, "clave_para_probar",
                lambda _seccion: CLAVE)
    # Sin un modelo, «Comprobar clave» falla antes de llegar al servicio. El
    # modelo de prueba vale solo para el pedido; no se escribe en el campo.
    _modelo = opciones_ia.modelo_elegido
    _reemplazar(opciones_ia, "modelo_elegido",
                lambda id_lista, otro: (
                    _modelo(id_lista, otro) or "modelo-de-prueba"))
    _elegir_elevenlabs(_ventana)
    _reemplazar(clave_elevenlabs, "comprobar",
                _doble_comprobar_eleven(espera_eleven))
    _reemplazar(preferencias_voz_eleven.BloqueElevenLabs, "clave",
                lambda _bloque: CLAVE)
    # Con la clave del doble la página comprobaría sola al abrirse; el
    # botón es el que tiene que arrancar la espera.
    _reemplazar(preferencias_voz_eleven.BloqueElevenLabs, "preparar_voces",
                lambda _bloque, *_args, **_kwargs: None)
    _reemplazar(youtube_api, "google_disponible", lambda: True)
    _reemplazar(youtube_api, "iniciar_sesion",
                lambda *_args, **_kwargs: espera_login.esperar())
    _poner_credenciales(credenciales)


def devolver(_ventana=None):
    """Suelta los servicios que esperan y devuelve las funciones reales."""
    while _ESPERAS:
        _ESPERAS.pop().soltar()
    while _MOTORES:
        config, anterior = _MOTORES.pop()
        if anterior is _SIN_MOTOR:
            config.pop("motor", None)
        else:
            config["motor"] = anterior
    while _PENDIENTES:
        modulo, nombre, anterior = _PENDIENTES.pop()
        setattr(modulo, nombre, anterior)


ESTADOS = {
    ESTADO: poner,
    SOLTAR: devolver,
}
