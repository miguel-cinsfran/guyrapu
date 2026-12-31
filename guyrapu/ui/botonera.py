# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila de botones de una lista con acciones.

No es una superficie: la recorren las ventanas que arman con ella.
"""

from __future__ import annotations

import wx

from guyrapu.core import nombre_msaa
from guyrapu.core.idioma import _
from guyrapu.ui import tema
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preferencias_comun import (
    letra_de_acceso, nombre_de_etiqueta)

ANCHO_MINIMO = 96
HUECO = 8
HUECO_ELIMINAR = 24


def armar(panel, acciones=(), lista=None, *, botones=None):
    """Arma la fila de botones de una lista con acciones.

    Con `botones` se colocan los que ya creó una página, como Perfiles de OBS.
    """
    fila = wx.WrapSizer(wx.HORIZONTAL, flags=0)
    if botones is None:
        botones = []
        for accion in acciones:
            boton = wx.Button(panel, label=accion.etiqueta,
                              name=nombre_de_etiqueta(accion.etiqueta))
            boton.Bind(wx.EVT_BUTTON,
                       lambda _evento, clave=accion.clave:
                       lista.ejecutar(clave))
            botones.append(boton)
    ancho = max([ANCHO_MINIMO]
                + [boton.GetBestSize().GetWidth() for boton in botones])
    grupo = (tuple(botones), tuple(boton.GetLabel() for boton in botones))
    for boton in botones:
        boton.SetMinSize((ancho, -1))
        setattr(boton, "_grupo_ancho", grupo)
        fila.Add(boton, 0, wx.RIGHT | wx.BOTTOM, HUECO)
    return fila


def boton_de_accion(panel, lista, etiqueta, nombre, clave):
    """Crea el botón de una acción; eliminar lleva el papel destructivo."""
    boton = wx.Button(panel, label=etiqueta,
                      name=nombre_de_etiqueta(nombre))
    nombre_accesible(boton, boton.GetName())
    boton.Bind(wx.EVT_BUTTON,
               lambda _evento: lista.ejecutar(clave))
    if clave == "eliminar":
        tema.boton_peligro(boton)
    return boton


def _crear_boton(panel, accion, lista):
    boton = boton_de_accion(
        panel, lista, accion.etiqueta,
        nombre_de_etiqueta(accion.etiqueta), accion.clave)
    boton._etiqueta_base = accion.etiqueta
    return boton


def _poner_aceleradores(panel, lista, acciones):
    entradas = []
    codigos = {}
    reservados = []
    for accion in acciones:
        letra = letra_de_acceso(accion.etiqueta)
        if letra is None:
            continue
        # Sin guardar la referencia, wx da el número por libre y lo reutiliza.
        reservados.append(wx.NewIdRef())
        codigo = reservados[-1].GetId()
        panel.Bind(
            wx.EVT_MENU,
            lambda _evento, clave=accion.clave: lista.ejecutar(clave),
            id=codigo)
        entradas.append(wx.AcceleratorEntry(
            wx.ACCEL_ALT, ord(letra.upper()), codigo))
        codigos[accion.clave] = codigo
    if not entradas:
        return
    tabla = wx.AcceleratorTable(entradas)
    panel.SetAcceleratorTable(tabla)
    panel._tabla_aceleradores = tabla
    panel._aceleradores = codigos
    panel._ids_aceleradores = reservados


def _etiqueta_mas(acciones):
    usadas = set()
    for accion in acciones:
        letra = letra_de_acceso(accion.etiqueta)
        if letra is not None:
            usadas.add(letra.lower())
    etiqueta = _("Más accio&nes")
    letra = letra_de_acceso(etiqueta)
    if letra is None or letra.lower() not in usadas:
        return etiqueta
    texto = etiqueta.replace("&", "")
    for indice in range(len(texto) - 1, -1, -1):
        caracter = texto[indice]
        if (caracter.isascii() and caracter.isalpha()
                and caracter.lower() not in usadas):
            return f"{texto[:indice]}&{texto[indice:]}"
    return etiqueta


def _crear_boton_mas(panel, lista, acciones, etiqueta=None):
    if etiqueta is None:
        etiqueta = _("Más accio&nes")
    boton = wx.Button(panel, label=etiqueta,
                      name=nombre_de_etiqueta(etiqueta))
    boton._abre_menu = True
    claves = tuple(accion.clave for accion in acciones)
    boton.Bind(wx.EVT_BUTTON,
               lambda _evento: lista.abrir_mas(boton, claves))
    nombre_msaa.poner_rol(
        boton.GetHandle(), nombre_msaa.ROLE_SYSTEM_BUTTONMENU)
    _poner_aceleradores(panel, lista, acciones)
    return boton


def _armar_fila(botones):
    if botones:
        tema.boton_principal(botones[0][1])
    for clave, boton in botones:
        if clave == "eliminar":
            tema.boton_peligro(boton)
        ancho = boton.GetBestSize().width
        if getattr(boton, "_abre_menu", False):
            ancho += boton.FromDIP(16)
        boton.SetMinSize((max(ANCHO_MINIMO, ancho), -1))
    fila = wx.WrapSizer(wx.HORIZONTAL, flags=wx.REMOVE_LEADING_SPACES)
    for indice, (clave, boton) in enumerate(botones):
        ultimo = indice == len(botones) - 1
        if clave == "eliminar" and ultimo and indice:
            # Con un borde más ancho en el botón anterior, el aire de más
            # aparecía también debajo de la fila.
            fila.AddSpacer(HUECO_ELIMINAR - HUECO)
        banderas = wx.BOTTOM if ultimo else wx.RIGHT | wx.BOTTOM
        fila.Add(boton, 0, banderas, HUECO)
    fila.botones = {clave or "mas": boton for clave, boton in botones}
    return fila


def armar_pagina(panel, acciones, lista, visibles):
    """Arma la fila de una página: los botones visibles, Más acciones y Eliminar."""
    por_clave = {accion.clave: accion for accion in acciones}
    claves = [clave for clave in visibles
              if clave != "eliminar" and clave in por_clave]
    botones = [(clave, _crear_boton(panel, por_clave[clave], lista))
               for clave in claves]
    en_menu = [accion for accion in acciones
               if accion.clave not in claves
               and accion.clave != "eliminar"]
    if en_menu:
        visibles = [por_clave[clave] for clave in claves]
        if "eliminar" in por_clave:
            visibles.append(por_clave["eliminar"])
        etiqueta = _etiqueta_mas(visibles)
        botones.append((None, _crear_boton_mas(panel, lista, en_menu, etiqueta)))
    if "eliminar" in por_clave:
        botones.append(("eliminar", _crear_boton(
            panel, por_clave["eliminar"], lista)))
    return _armar_fila(botones)
