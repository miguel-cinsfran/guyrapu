# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Estados de una descarga: su texto, su sonido y sus grupos.

Puro y sin wx. Es la única tabla de qué estados tiene una descarga y qué se
dice y suena con cada uno; quien los muestra traduce `texto` al usarlo.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core.idioma import N_

DESCARGANDO = "descargando"
EN_COLA = "en_cola"
COMPLETADO = "completado"
PARCIAL = "parcial"
CANCELADO = "cancelado"
ERROR = "error"
# Aviso de postproceso: no es un estado del ítem, pero llega por el mismo
# camino que el estado y tiene su sonido y su texto propios.
PROCESANDO = "procesando"


@dataclass(frozen=True)
class EstadoDescarga:
    """Una fila de la tabla de estados de una descarga."""

    clave: str
    texto: str
    sonido: str | None = None
    activa: bool = False
    con_errores: bool = False

    @property
    def terminada(self) -> bool:
        return not self.activa


ESTADOS: tuple[EstadoDescarga, ...] = (
    EstadoDescarga(DESCARGANDO, N_("descargando"), "descarga_iniciada",
                   activa=True),
    EstadoDescarga(EN_COLA, N_("en cola"), activa=True),
    EstadoDescarga(COMPLETADO, N_("completado"), "descarga_completada"),
    EstadoDescarga(PARCIAL, N_("con errores"), "descarga_parcial",
                   con_errores=True),
    EstadoDescarga(CANCELADO, N_("cancelado"), "descarga_cancelada"),
    EstadoDescarga(ERROR, N_("error"), "descarga_fallida",
                   con_errores=True),
)

POR_CLAVE = {estado.clave: estado for estado in ESTADOS}

ACTIVAS = tuple(estado.clave for estado in ESTADOS if estado.activa)
FINALES = tuple(estado.clave for estado in ESTADOS if estado.terminada)
CON_ERRORES = tuple(estado.clave for estado in ESTADOS if estado.con_errores)

TEXTO_PROCESANDO = N_("procesando")
SONIDO_PROCESANDO = "descarga_procesando"


def estado_de(clave: str) -> EstadoDescarga | None:
    """La fila de ese estado, o None si la clave no es conocida."""
    return POR_CLAVE.get(clave)


def texto_de(clave: str) -> str:
    """El texto sin traducir de la clave, o la clave tal cual si no es conocida."""
    estado = POR_CLAVE.get(clave)
    return estado.texto if estado is not None else clave
