# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras del Asistente de configuración inicial en una pantalla chica.

Cada muestra usa un área útil de 910 por 472 píxeles, la de una pantalla de
1366 por 768 al 150 %. El área se simula antes de armar la ventana para que
el alto y la barra de cada paso salgan como en esa pantalla.
"""

from __future__ import annotations

from qa import galeria_pantalla

ANCHO = 910
ALTO = 472
MUESTRAS = []


def _con_area_chica(datos):
    """Simula la pantalla chica mientras dure la muestra."""
    datos.pila.enter_context(galeria_pantalla.simular(ANCHO, ALTO))


def _preparar(datos, paso_id):
    """Arma el asistente en el paso pedido con el área útil chica."""
    import galeria_muestras_varios

    _con_area_chica(datos)
    return galeria_muestras_varios._preparar_paso(datos, paso_id)


def _registrar(nombre, variante, armar):
    MUESTRAS.append((nombre, "VentanaPreparar", variante, armar))


def _voz(datos):
    """Paso de la voz con la pantalla chica."""
    return _preparar(datos, "voz")


def _obs(datos):
    """Paso de OBS y perfiles con la pantalla chica."""
    return _preparar(datos, "obs")


def _equipo(datos):
    """Paso de cámara y micrófono con la pantalla chica."""
    return _preparar(datos, "equipo")


def _final(datos):
    """Resumen final con la pantalla chica."""
    return _preparar(datos, "final")


_registrar("preparar_voz_chica", "paso_voz_chica", _voz)
_registrar("preparar_obs_chica", "paso_obs_chica", _obs)
_registrar("preparar_equipo_chica", "paso_equipo_chica", _equipo)
_registrar("preparar_final_chica", "paso_final_chica", _final)
