# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La captura de la última pieza confirmada en la prueba sin directo.

Guarda los bytes, el ancho, el alto y el texto de la pieza. La captura corre
en un hilo, con el mismo camino de OBS que la consulta rápida. Si OBS no
responde no guarda nada ni avisa: la prueba ya avisa por su lado.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core import diagnostico
from guyrapu.obs import obs_activacion, obs_captura_ia, obs_cliente


logger = diagnostico.obtener_logger(__name__)

_ULTIMAS = {}


@dataclass(frozen=True)
class Ultima:
    """La captura de la última prueba y el texto de su pieza."""

    jpeg: bytes
    ancho: int
    alto: int
    texto: str


def empezar(frame, capa):
    """Empieza a recordar lo que la capa confirme mientras dure la prueba."""
    clave = id(frame)
    _ULTIMAS[clave] = None
    capa.avisar_confirmadas(lambda texto: _recordar(clave, texto))


def ultima(frame):
    """La última captura guardada de la prueba, o None."""
    return _ULTIMAS.get(id(frame))


def descartar(frame, capa):
    """Olvida la última captura y deja de escuchar a la capa."""
    _ULTIMAS.pop(id(frame), None)
    capa.avisar_confirmadas(None)


def _recordar(clave, texto):
    if clave not in _ULTIMAS:
        return
    diagnostico.crear_hilo(
        _capturar_en_hilo, "UltimaPrueba", args=(clave, texto)).start()


def _capturar_en_hilo(clave, texto):
    if clave not in _ULTIMAS:
        return
    if not obs_activacion.obs_esta_en_ejecucion():
        return
    cliente = obs_cliente.ClienteObs(obs_cliente.leer_ajustes())
    try:
        cliente.conectar()
        opcion = obs_captura_ia.opciones(cliente)[0]
        captura = obs_captura_ia.capturar(cliente, opcion)
    except Exception as fallo:
        logger.debug("ensayo_captura: no se pudo capturar: %s", fallo)
        return
    finally:
        try:
            cliente.cerrar()
        except Exception as fallo:
            logger.debug("ensayo_captura: no se pudo cerrar OBS: %s", fallo)
    if clave in _ULTIMAS:
        _ULTIMAS[clave] = Ultima(captura.jpeg, captura.ancho,
                                 captura.alto, texto)
