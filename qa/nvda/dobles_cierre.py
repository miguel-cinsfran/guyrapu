# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dobles del cierre de la aplicación para el carril de NVDA.

El aviso de directo sin finalizar se abre al salir. Mientras dura su entrada,
el cierre no apaga la aplicación, la revisión de directos huérfanos no sale a
YouTube y el pendiente inventado vive en la carpeta aislada de la prueba.
"""

from __future__ import annotations

ESTADO = "directo_sin_finalizar_pendiente"
SOLTAR = "directo_sin_finalizar_limpio"
ID_PENDIENTE = "directo-inventado-carril"
_SIN_ATRIBUTO = object()
_CAMBIOS = []
_MARCOS = []
_RUTAS = []


def _reemplazar(modulo, nombre, valor):
    _CAMBIOS.append((modulo, nombre, getattr(modulo, nombre)))
    setattr(modulo, nombre, valor)


def poner(ventana=None):
    """Anota el pendiente inventado y deja el cierre sin efecto."""
    from guyrapu.core import paths
    from guyrapu.ui import gui_cierre, gui_directo_huerfano
    from guyrapu.youtube import fin_pendiente

    ruta = paths.fin_pendiente()
    _RUTAS.append(ruta)
    fin_pendiente.anotar(ruta, ID_PENDIENTE)
    _reemplazar(gui_cierre, "apagar", lambda _frame=None: None)
    _reemplazar(gui_directo_huerfano, "_consultar", lambda _frame=None: None)
    if ventana is not None:
        anterior = getattr(ventana, "_cerrar_sin_preguntar", _SIN_ATRIBUTO)
        _MARCOS.append((ventana, anterior))
        ventana._cerrar_sin_preguntar = True


def devolver(_ventana=None):
    """Quita el pendiente y repone el cierre y la revisión reales."""
    from guyrapu.youtube import fin_pendiente

    while _MARCOS:
        ventana, anterior = _MARCOS.pop()
        if anterior is _SIN_ATRIBUTO:
            delattr(ventana, "_cerrar_sin_preguntar")
        else:
            ventana._cerrar_sin_preguntar = anterior
    while _CAMBIOS:
        modulo, nombre, anterior = _CAMBIOS.pop()
        setattr(modulo, nombre, anterior)
    while _RUTAS:
        ruta = _RUTAS.pop()
        fin_pendiente.quitar(ruta, ID_PENDIENTE)


ESTADOS = {
    ESTADO: poner,
    SOLTAR: devolver,
}
