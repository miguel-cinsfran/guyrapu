# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Avisa a la lectura de que cambiaron las voces de Windows.

Sube por los padres hasta la ventana que tiene el worker de voz y, si el
motor activo es Windows SAPI 5, le pide que recargue su lista de voces.
"""

from __future__ import annotations

from guyrapu.ui import gui_aplicar_preferencias
from guyrapu.voice import proveedores
from guyrapu.voice.proveedores import prism


def _ventana_con_worker(padre):
    ventana = padre
    while ventana is not None:
        if getattr(ventana, "_worker", None) is not None:
            return ventana
        obtener = getattr(ventana, "GetParent", None)
        ventana = obtener() if obtener is not None else None
    return None


def avisar(padre):
    """Recarga el motor SAPI de la ventana si alguna voz cambió."""
    ventana = _ventana_con_worker(padre)
    if ventana is None:
        return
    # Con otro motor elegido que cayó a Windows, recargar vaciaría la lista.
    elegido = ventana._config.get("motor") or proveedores.PREDETERMINADO
    if elegido == ventana._worker.motor_activo() == prism.PROVEEDOR_SAPI.id:
        gui_aplicar_preferencias.recargar_motor(ventana)
