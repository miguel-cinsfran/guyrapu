# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Zonas de la ventana Música y a cuál se pasa con F6 o Mayús+F6.

La ventana tiene las zonas en orden de arriba abajo y de izquierda a
derecha: Colecciones, Canciones, la Cola (solo si está a la vista) y la
banda de Reproducción. La cuenta de la zona siguiente no mira controles ni
guarda estado: recibe la zona actual, el paso y si la Cola se ve.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_

ZONA_COLECCIONES = "colecciones"
ZONA_CANCIONES = "canciones"
ZONA_COLA = "cola"
ZONA_REPRODUCCION = "reproduccion"
# Traductores: nombre de la zona de la banda al pasar con F6; una palabra.
NOMBRE_REPRODUCCION = N_("Reproducción")


def zonas_visibles(cola_visible):
    """Las zonas en orden de la ventana, con la Cola solo si está a la vista."""
    condiciones = (
        (ZONA_COLECCIONES, True),
        (ZONA_CANCIONES, True),
        (ZONA_COLA, bool(cola_visible)),
        (ZONA_REPRODUCCION, True),
    )
    return tuple(zona for zona, visible in condiciones if visible)


def zona_siguiente(actual, paso, cola_visible, hueco=0):
    """La zona a la que se pasa con F6 (+1) o Mayús+F6 (-1).

    `actual` es la zona que tiene el foco, o None si el control no es de
    ninguna. En ese caso `hueco` cuenta las zonas visibles que quedan antes
    que él en la ventana. Da la vuelta al terminar.
    """
    zonas = zonas_visibles(cola_visible)
    if actual in zonas:
        indice = zonas.index(actual) + paso
    else:
        indice = hueco if paso > 0 else hueco - 1
    return zonas[indice % len(zonas)]


def zonas_de(ventana):
    """Las zonas de la ventana, sus controles y el que recibe el foco."""
    return (
        (ZONA_COLECCIONES, (ventana.lb_colecciones,),
         ventana.lb_colecciones),
        (ZONA_CANCIONES, (ventana.lb_temas,), ventana.lb_temas),
        (ZONA_COLA, (ventana.lb_cola,), ventana.lb_cola),
        (ZONA_REPRODUCCION,
         (ventana.banda.btn_anterior, ventana.banda.btn_reproducir,
          ventana.banda.btn_siguiente),
         ventana.banda.btn_reproducir),
    )


def zona_actual(zonas, foco):
    """La zona del control que tiene el foco, o None si no es de ninguna."""
    for clave, controles, _destino in zonas:
        if any(control is foco for control in controles):
            return clave
    return None


def _en_orden(contenedor):
    orden = []
    for hijo in contenedor.GetChildren():
        orden.append(hijo)
        orden.extend(_en_orden(hijo))
    return orden


def hueco(zonas, foco, panel, cola_visible):
    """Cuántas zonas visibles quedan antes del control con foco."""
    orden = _en_orden(panel)
    posicion = next(
        (indice for indice, control in enumerate(orden) if control is foco),
        -1)
    visibles = zonas_visibles(cola_visible)
    return sum(
        1 for clave, controles, _destino in zonas
        if clave in visibles and orden.index(controles[0]) < posicion)


def control_de(zonas, clave):
    """El control que recibe el foco al llegar a la zona."""
    for nombre, _controles, destino in zonas:
        if nombre == clave:
            return destino
    return None
