# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los movimientos de Guy: pistas por parámetro, que se suman al reposo y vuelven a él.

Cada pista es [(ms, valor, curva)]. Curvas: s suave, a acelera, f frena, r pasa de largo y vuelve.
"""
import math

from guyrapu.ui.guy import pasos  # noqa: F401  (lo exponen las tablas)
from guyrapu.ui.guy.ave import REPOSO
from guyrapu.ui.guy.gestos_alas import GESTOS as GESTOS_ALAS
from guyrapu.ui.guy.gestos_cabeza import GESTOS as GESTOS_CABEZA
from guyrapu.ui.guy.gestos_cuerpo import GESTOS as GESTOS_CUERPO
from guyrapu.ui.guy.gestos_epicos import GESTOS as GESTOS_EPICOS
from guyrapu.ui.guy.gestos_monte import GESTOS as GESTOS_MONTE
from guyrapu.ui.guy.gestos_sueno import GESTOS as GESTOS_SUENO
from guyrapu.ui.guy.gestos_viaje import MUDARSE
from guyrapu.ui.guy.visitas import GESTOS as GESTOS_VISITAS


def _curva(t, c):
    if c == "a":
        return t * t
    if c == "f":
        return 1 - (1 - t) ** 2
    if c == "r":
        u = t - 1
        return 1 + 2.4 * u ** 3 + 1.4 * u ** 2
    return t * t * (3 - 2 * t)


def _en(pista, ms, base):
    t0, v0 = 0, base
    for q in pista:
        t1, v1, c = q if len(q) == 3 else (*q, "s")
        if ms < t1:
            return v0 + (v1 - v0) * _curva((ms - t0) / max(1, t1 - t0), c)
        t0, v0 = t1, v1
    return v0


GESTOS = {**GESTOS_ALAS, **GESTOS_CABEZA, **GESTOS_CUERPO, **GESTOS_SUENO,
          **GESTOS_EPICOS, **GESTOS_MONTE, **GESTOS_VISITAS,
          "mudarse": MUDARSE}
ADORMILADO = dict(ojo=.45, ojo2=.45, cabeceo=-10, plumas=.6, agacha=.4,
                  cuello=-.4, porte=.3, ceja=0)
DORMIDO = dict(ojo=0, ojo2=0, cabeceo=-16, plumas=1.3, agacha=.9, cuello=-.9,
               cara=-150, sueno=1, porte=0, ceja=0)
DEL_SUENO = ("adormecerse", "dormirse", "dormitar", "despertar")


def pose(gesto, ms, base=()):
    """La postura de base más lo que el gesto se aparta del reposo; sin gesto, solo la base."""
    p = dict(REPOSO)
    p.update(() if gesto in DEL_SUENO else base)
    for k, v in (GESTOS[gesto][1] if gesto else {}).items():
        p[k] += _en(v, ms, REPOSO[k]) - REPOSO[k]
    if p["auriculares"] > 1:
        p["auriculares"] = 1
    p["plumas"] += .10 * math.sin(ms / 640)
    p["cola"] += 1.6 * math.sin(ms / 900)
    p["fase"] = ms / 1500
    return p
