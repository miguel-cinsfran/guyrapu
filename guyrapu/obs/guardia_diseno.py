# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo la escena al aire se apartó del diseño que tenía aplicado.

Una sola razón para cambiar: qué cuenta como que una fuente del diseño se
movió, cambió de tamaño, de recorte o de orden. Función pura: recibe las
colocaciones calculadas, los elementos de OBS y qué fuentes manejan su
recorte desde otro lado.
"""

from __future__ import annotations

_TOLERANCIA = 1.0
_TOLERANTES = frozenset(("positionX", "positionY",
                         "boundsWidth", "boundsHeight"))
_RECORTES = frozenset(("cropLeft", "cropRight", "cropTop", "cropBottom"))
_EXCLUIDAS = frozenset(("nombre", "estado", "ancho", "alto"))


def apartadas(colocaciones, elementos, sin_recorte=()):
    """Dice si hay que volver a aplicar el diseño de la escena al aire.

    Compara cada fuente del diseño con su `sceneItemTransform` y el orden
    relativo entre ellas por `sceneItemIndex`. Una fuente del diseño que
    falta en la escena devuelve que no hay que aplicar: no se toca nada.
    """
    recortes_ajenos = set(sin_recorte or ())
    por_nombre = {elemento.get("sourceName"): elemento
                  for elemento in elementos}
    indices = []
    for colocacion in colocaciones:
        nombre = colocacion["nombre"]
        elemento = por_nombre.get(nombre)
        if elemento is None:
            return False
        if _cambiada(colocacion, elemento.get("sceneItemTransform") or {},
                     nombre in recortes_ajenos):
            return True
        indices.append(elemento.get("sceneItemIndex", 0))
    return any(anterior <= siguiente
               for anterior, siguiente in zip(indices, indices[1:]))


def _cambiada(colocacion, transformacion, sin_recorte):
    for clave, esperado in colocacion.items():
        if clave in _EXCLUIDAS:
            continue
        if sin_recorte and clave in _RECORTES:
            continue
        actual = transformacion.get(clave)
        if actual is None:
            return True
        if clave in _TOLERANTES:
            if abs(_numero(actual) - _numero(esperado)) > _TOLERANCIA:
                return True
        elif actual != esperado:
            return True
    return False


def _numero(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0
