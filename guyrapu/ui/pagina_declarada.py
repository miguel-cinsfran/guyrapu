# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Armador común de los controles declarados de una página de Preferencias.

Una página declara sus controles en una tabla de filas inmutables y este
módulo los crea, en su orden, con las mismas piezas que ya usan las páginas
escritas a mano.
"""

from __future__ import annotations

from typing import NamedTuple

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import _
from guyrapu.ui import formulario
from guyrapu.ui.controles_declarados import ARMADORES
from guyrapu.ui.preferencias_comun import (
    crear_panel, mostrar_fila)


class ControlDeclarado(NamedTuple):
    """La declaración de un control: dónde vive y cómo se arma."""

    atributo: str
    seccion: str
    clave: str
    rotulo: str
    tipo: str
    nombre: str | None = None
    opciones: object | None = None
    depende: str | None = None
    nota: str | None = None


def opciones_de(tabla):
    """Las filas (atributo, sección, clave) de la tabla para la config."""
    return tuple(
        (fila.atributo, fila.seccion, fila.clave)
        for fila in tabla if fila.seccion and fila.clave)


def _agregar_nota(panel, sizer, texto):
    nota = wx.StaticText(panel, label=_(texto))
    formulario.agregar_nota(sizer, nota)


def _enlazar_dependencias(pagina, declaracion, dependientes, config):
    por_atributo = {
        fila.atributo: fila for fila in declaracion if fila.atributo}
    mapa = {}
    for atributo, filas in dependientes.items():
        casilla = getattr(pagina, atributo)
        fila = por_atributo.get(atributo)
        if config is not None and fila is not None:
            entrada = catalogo_ajustes.ajuste(fila.seccion, fila.clave)
            valor = config.get(
                entrada.en_memoria, catalogo_ajustes.fabrica(entrada))
            if entrada.tipo is bool:
                valor = bool(valor)
            casilla.SetValue(valor)
        mapa[atributo] = (casilla, tuple(filas))

        def cambiar(evento, nombre=atributo, pagina=pagina):
            evento.Skip()
            aplicar_dependencias(pagina, nombre)

        casilla.Bind(wx.EVT_CHECKBOX, cambiar)
    setattr(pagina, "_dependencias", mapa)
    aplicar_dependencias(pagina)


def aplicar_dependencias(pagina, atributo=None):
    """Muestra u oculta las filas que dependen de cada casilla."""
    dependencias = getattr(pagina, "_dependencias", {})
    for nombre, (casilla, filas) in dependencias.items():
        if atributo is not None and nombre != atributo:
            continue
        visible = bool(casilla.GetValue())
        for fila in filas:
            mostrar_fila(fila, visible, casilla)


def armar_controles(pagina, panel, sizer, declaracion, config=None) -> None:
    """Crea los controles de la tabla, en su orden, y los deja en la página."""
    actual = sizer
    dependientes = {}
    for fila in declaracion:
        armador = ARMADORES.get(fila.tipo)
        if armador is None:
            raise ValueError(
                f"Tipo de control desconocido para {fila.atributo}: {fila.tipo}")
        envoltorio = None
        destino = actual
        if fila.depende:
            envoltorio = wx.BoxSizer(wx.VERTICAL)
            destino = envoltorio
        if fila.tipo == "titulo":
            destino = sizer
        control, siguiente = armador(panel, destino, fila)
        if control is not None and fila.atributo:
            setattr(pagina, fila.atributo, control)
        if envoltorio is not None:
            formulario.agregar_bloque(actual, envoltorio, junto=True)
            dependientes.setdefault(fila.depende, []).append(envoltorio)
        if siguiente is not None:
            actual = siguiente
        if fila.nota:
            _agregar_nota(panel, actual, fila.nota)
    if dependientes:
        _enlazar_dependencias(pagina, declaracion, dependientes, config)


class PaginaDeclarada:
    """Base de las páginas cuyos controles salen enteros de su tabla."""

    PANEL = ""
    CONTROLES = ()

    def __init__(self, config=None):
        self._config = config

    def construir(self, parent):
        p = crear_panel(parent, self.PANEL)
        vs = wx.BoxSizer(wx.VERTICAL)
        armar_controles(self, p, vs, self.CONTROLES, self._config)
        formulario.armar_pagina(p, vs)
        return p
