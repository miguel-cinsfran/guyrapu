# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Armador común de los controles declarados de una página de Preferencias.

Una página declara sus controles en una tabla de filas inmutables y este
módulo los crea, en su orden, con las mismas piezas que ya usan las páginas
escritas a mano.
"""

from __future__ import annotations

import re
from typing import NamedTuple

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.preferencias_comun import fila_label, nombre_de_etiqueta


class ControlDeclarado(NamedTuple):
    """La declaración de un control: dónde vive y cómo se arma."""

    atributo: str
    seccion: str
    clave: str
    rotulo: str
    tipo: str


# El rango del contador va en el rótulo entre paréntesis; el nombre accesible
# lo deja afuera para que el lector no repita los dos números antes del valor.
_RANGO_EN_EL_ROTULO = re.compile(r"\s*\([^)]*\{minimo\}[^)]*\{maximo\}[^)]*\)")


def armar_controles(pagina, panel, sizer, declaracion) -> None:
    """Crea los controles de la tabla, en su orden, y los deja en la página."""
    for fila in declaracion:
        plantilla = _(fila.rotulo)
        if fila.tipo == "contador":
            minimo, maximo = catalogo_ajustes.rango(fila.seccion, fila.clave)
            nombre = nombre_de_etiqueta(
                _RANGO_EN_EL_ROTULO.sub("", plantilla))
            rotulo = fila_label(
                panel, plantilla.format(minimo=minimo, maximo=maximo))
            control = ContadorAccesible(
                panel, min=minimo, max=maximo, name=nombre)
            formulario.agregar_fila(sizer, rotulo, control, numerico=True)
        elif fila.tipo == "casilla":
            control = wx.CheckBox(
                panel, label=plantilla, name=nombre_de_etiqueta(plantilla))
            formulario.agregar_fila(sizer, None, control, expandir=False)
        else:
            raise ValueError(
                f"Tipo de control desconocido para {fila.atributo}: {fila.tipo}")
        setattr(pagina, fila.atributo, control)
