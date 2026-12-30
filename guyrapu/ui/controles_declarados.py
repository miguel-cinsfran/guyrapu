# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Armadores de los tipos de control que admite una página declarada."""

from __future__ import annotations

import re

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.preferencias_comun import (
    EleccionTexto, fila_label, nombre_de_etiqueta)
from guyrapu.ui.tema import _T, _tc


# El rango del contador va en el rótulo entre paréntesis; el nombre accesible
# lo deja afuera para que el lector no repita los dos números antes del valor.
_RANGO_EN_EL_ROTULO = re.compile(r"\s*\([^)]*\{minimo\}[^)]*\{maximo\}[^)]*\)")


class GrupoOpcionesTexto(wx.RadioBox):
    """Grupo de opciones que guarda un valor de texto en vez del índice."""

    def __init__(self, parent, opciones, por_defecto=None, **kwargs):
        self._valores = tuple(valor for valor, _etiqueta in opciones)
        self._por_defecto = por_defecto
        super().__init__(
            parent,
            choices=[etiqueta for _valor, etiqueta in opciones],
            **kwargs)

    def SetValue(self, valor) -> None:
        try:
            indice = self._valores.index(str(valor))
        except ValueError:
            indice = self._indice_por_defecto()
        self.SetSelection(indice)

    def GetValue(self) -> str:
        indice = self.GetSelection()
        if 0 <= indice < len(self._valores):
            return self._valores[indice]
        if self._por_defecto in self._valores:
            return self._por_defecto
        return self._valores[0] if self._valores else ""

    def _indice_por_defecto(self) -> int:
        if self._por_defecto in self._valores:
            return self._valores.index(self._por_defecto)
        return 0


def _opciones(opciones):
    if callable(opciones):
        return tuple(opciones())
    return tuple((valor, _(texto)) for valor, texto in opciones)


def _nombre(fila, plantilla):
    if fila.nombre:
        return _(fila.nombre)
    return nombre_de_etiqueta(plantilla)


def _valor_de_fabrica(fila):
    entrada = catalogo_ajustes.ajuste(fila.seccion, fila.clave)
    return catalogo_ajustes.fabrica(entrada)


def armar_casilla(panel, sizer, fila):
    plantilla = _(fila.rotulo)
    control = wx.CheckBox(
        panel, label=plantilla, name=_nombre(fila, plantilla))
    control.SetValue(bool(_valor_de_fabrica(fila)))
    formulario.agregar_fila(sizer, None, control, expandir=False)
    return control, None


def armar_contador(panel, sizer, fila):
    plantilla = _(fila.rotulo)
    minimo, maximo = catalogo_ajustes.rango(fila.seccion, fila.clave)
    if fila.nombre:
        nombre = _(fila.nombre)
    else:
        nombre = nombre_de_etiqueta(_RANGO_EN_EL_ROTULO.sub("", plantilla))
    rotulo = fila_label(
        panel, plantilla.format(minimo=minimo, maximo=maximo))
    control = ContadorAccesible(panel, min=minimo, max=maximo, name=nombre)
    control.SetValue(_valor_de_fabrica(fila))
    formulario.agregar_fila(sizer, rotulo, control, numerico=True)
    return control, None


def armar_desplegable(panel, sizer, fila):
    plantilla = _(fila.rotulo)
    opciones = _opciones(fila.opciones)
    nombre = _nombre(fila, plantilla)
    rotulo = fila_label(panel, plantilla)
    if fila.seccion and fila.clave:
        control = EleccionTexto(panel, opciones, name=nombre)
        control.SetValue(_valor_de_fabrica(fila))
    else:
        control = wx.Choice(
            panel,
            choices=[etiqueta for _valor, etiqueta in opciones],
            name=nombre)
    _tc(control)
    formulario.agregar_fila(sizer, rotulo, control)
    return control, None


def armar_deslizador(panel, sizer, fila):
    plantilla = _(fila.rotulo)
    minimo, maximo = catalogo_ajustes.rango(fila.seccion, fila.clave)
    inicial = int(_valor_de_fabrica(fila))
    rotulo = fila_label(panel, plantilla)
    control = deslizador_accesible(
        panel, minimo=minimo, maximo=maximo, inicial=inicial, paso=1,
        nombre=_nombre(fila, plantilla))
    formulario.agregar_fila(sizer, rotulo, control, expandir=False)
    return control, None


def armar_grupo(panel, sizer, fila):
    plantilla = _(fila.rotulo)
    opciones = _opciones(fila.opciones)
    fabrica = _valor_de_fabrica(fila)
    control = GrupoOpcionesTexto(
        panel, opciones, por_defecto=fabrica, label=plantilla,
        majorDimension=1, style=wx.RA_SPECIFY_COLS,
        name=_nombre(fila, plantilla))
    control.SetForegroundColour(_T.text)
    control.SetBackgroundColour(_T.bg)
    control.SetValue(fabrica)
    formulario.agregar_bloque(sizer, control)
    return control, None


def armar_titulo(panel, sizer, fila):
    return None, formulario.agregar_seccion(
        sizer, panel, _(fila.rotulo))


ARMADORES = {
    "casilla": armar_casilla,
    "contador": armar_contador,
    "desplegable": armar_desplegable,
    "deslizador": armar_deslizador,
    "grupo": armar_grupo,
    "titulo": armar_titulo,
}
