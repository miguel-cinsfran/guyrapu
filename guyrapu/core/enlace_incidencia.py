# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se arma el enlace al formulario de incidencias de GitHub.

Una sola razón para cambiar: qué campos lleva el formulario y cómo se
codifican en la URL. Sin wx.
"""

from __future__ import annotations

from urllib.parse import urlencode

from guyrapu.core import config
from guyrapu.core.idioma import N_, _

# Medido el 04/12/2026: GitHub corta las URL de más de unos 8 KB.
TOPE = 8000
PLANTILLA = "problema.yml"
LARGO_TITULO = 80

DESCRIPCION = N_("Descripción del problema:")
ESPERABAS = N_("Resultado esperado:")


def _titulo(que_paso):
    """La primera línea de la descripción, sin pasar del largo del título."""
    return (que_paso.splitlines() or [""])[0][:LARGO_TITULO]


def _campos(que_paso, esperabas, informe=None):
    campos = [
        ("template", PLANTILLA),
        ("title", _titulo(que_paso)),
        ("que-paso", que_paso),
        ("que-esperabas", esperabas),
    ]
    if informe is not None:
        campos.append(("informe", informe))
    return campos


def enlace(que_paso, esperabas, informe, tope=TOPE):
    """La URL del formulario y si lleva el informe adentro."""
    base = config.URL_REPOSITORIO + "/issues/new"
    url = base + "?" + urlencode(_campos(que_paso, esperabas, informe))
    if len(url) <= tope:
        return url, True
    return base + "?" + urlencode(_campos(que_paso, esperabas)), False


def texto_completo(que_paso, esperabas, informe):
    """Lo que se copia o se guarda: lo escrito y el informe."""
    return "\n".join((_(DESCRIPCION), que_paso, "",
                      _(ESPERABAS), esperabas, "", informe))
