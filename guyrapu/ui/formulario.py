# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pieza común de los cuadros de formulario.

No es una ventana: arma las filas, las secciones, las casillas y el pie con
una sola medida por hueco. Los cuadros no repiten números de espaciado.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_
from guyrapu.ui import tema

SECCION_CUANDO = N_("Activación")
SECCION_ALCANCE = N_("Permiso y espera")

MARGEN = 16
ETIQUETA_A_CONTROL = 4
ETIQUETA_A_CONTROL_EN_RENGLON = 8
CONTROL_A_ETIQUETA = 12
ANTES_DE_TITULO = 20
ENTRE_COLUMNAS = 16
ENTRE_PARES_EN_RENGLON = 16
ENTRE_CASILLAS = 8
ENTRE_BOTONES = 8
HUECO_TRAS_SUPERFICIE = CONTROL_A_ETIQUETA
ENTRE_BOTONES_SUELTOS = ENTRE_BOTONES
ANTES_DEL_PIE = 16

ANCHO_MINIMO = 440
ANCHO_COLUMNA = 300
ANCHO_NUMERICO = 96
ANCHO_MINIMO_CONTROL = 120
ANCHO_MINIMO_BOTON = 96
ALTO_LISTA_MOTORES = 75
ALTO_LISTA_VOCES = 150

ALTO_MAXIMO = 728


def armar_pagina(panel, contenido):
    """Pone el contenido con el margen común y se lo da a la página."""
    from guyrapu.ui import filas_ajuste
    if filas_ajuste.activa(panel):
        filas_ajuste.armar_pagina(panel, contenido)
        return
    exterior = wx.BoxSizer(wx.VERTICAL)
    exterior.Add(contenido, 1, wx.EXPAND | wx.ALL, MARGEN)
    panel.SetSizer(exterior)


def agregar_fila(sizer, rotulo, control, *, expandir=True, numerico=False,
                 dentro=False):
    """Agrega el rótulo y su control, ya creados en ese orden, con el ritmo común."""
    from guyrapu.ui import filas_ajuste
    panel = filas_ajuste.panel_de(control)
    if panel is not None and filas_ajuste.activa(panel):
        if filas_ajuste.agregar_fila(
                sizer, rotulo, control, expandir=expandir,
                numerico=numerico, dentro=dentro):
            return
        filas_ajuste.marcar_ajena(panel, sizer)
    alto = CONTROL_A_ETIQUETA if sizer.GetChildren() else 0
    if rotulo is not None:
        sizer.Add(rotulo, 0, wx.TOP, alto)
    if numerico:
        control.SetMinSize((ANCHO_NUMERICO, -1))
        banderas = wx.TOP
    elif expandir:
        banderas = wx.EXPAND | wx.TOP
    else:
        banderas = wx.TOP
    borde = alto if rotulo is None else ETIQUETA_A_CONTROL
    sizer.Add(control, 0, banderas, borde)


def agregar_en_renglon(sizer, rotulo, control, *, expandir=True):
    """Agrega el rótulo y su control en un renglón, centrados en alto."""
    centrado = wx.ALIGN_CENTER_VERTICAL
    if sizer.GetChildren():
        sizer.Add(rotulo, 0, centrado | wx.LEFT, ENTRE_PARES_EN_RENGLON)
    else:
        sizer.Add(rotulo, 0, centrado)
    sizer.Add(control, 1 if expandir else 0, centrado | wx.LEFT,
              ETIQUETA_A_CONTROL_EN_RENGLON)


def agregar_par(sizer, primero, segundo):
    """Dos campos lado a lado, cada rótulo arriba de su control."""
    de_sistema = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    puntos = de_sistema.GetFractionalPointSize()
    campos = (primero, segundo)
    for rotulo, _control, _numerico in campos:
        tema.agrandar_letra(rotulo, puntos)
    anchos = [rotulo.GetBestSize().width
              for rotulo, _control, _numerico in campos]
    for rotulo, control, numerico in campos:
        if numerico:
            anchos.append(ANCHO_NUMERICO)
        elif isinstance(control, (wx.Choice, wx.TextCtrl)):
            anchos.append(ANCHO_MINIMO_CONTROL)
    ancho = max(anchos)
    par = wx.BoxSizer(wx.HORIZONTAL)
    for indice, (rotulo, control, numerico) in enumerate(campos):
        rotulo.SetMinSize((ancho, -1))
        columna = wx.BoxSizer(wx.VERTICAL)
        columna.Add(rotulo, 0, wx.EXPAND)
        if numerico:
            control.SetMinSize((ANCHO_NUMERICO, -1))
            columna.Add(control, 0, wx.TOP, ETIQUETA_A_CONTROL)
        else:
            if isinstance(control, (wx.Choice, wx.TextCtrl)):
                control.SetMinSize((ANCHO_MINIMO_CONTROL, -1))
            columna.Add(control, 0, wx.EXPAND | wx.TOP, ETIQUETA_A_CONTROL)
        columna.SetMinSize((ancho, -1))
        if indice:
            par.AddSpacer(ENTRE_COLUMNAS)
        par.Add(columna, 1, wx.EXPAND)
    alto = CONTROL_A_ETIQUETA if sizer.GetChildren() else 0
    sizer.Add(par, 0, wx.EXPAND | wx.TOP, alto)


def agregar_lista(sizer, rotulo, lista):
    """Agrega el rótulo y la lista, que toma el alto libre, con el ritmo común."""
    from guyrapu.ui import filas_ajuste
    if filas_ajuste.activa(lista.GetParent()):
        filas_ajuste.marcar_ajena(lista.GetParent(), sizer)
    alto = CONTROL_A_ETIQUETA if sizer.GetChildren() else 0
    sizer.Add(rotulo, 0, wx.TOP, alto)
    sizer.Add(lista, 1, wx.EXPAND | wx.TOP, ETIQUETA_A_CONTROL)


def agregar_bloque(sizer, bloque, *, junto=False, hueco=None):
    """Agrega un sizer o una ventana a lo ancho, con el hueco común arriba."""
    from guyrapu.ui import filas_ajuste
    panel = filas_ajuste.panel_de(bloque)
    if panel is not None and filas_ajuste.activa(panel):
        if filas_ajuste.agregar_bloque(sizer, bloque):
            return
        filas_ajuste.marcar_ajena(panel, sizer)
    if hueco is None:
        hueco = ETIQUETA_A_CONTROL if junto else CONTROL_A_ETIQUETA
    alto = hueco if sizer.GetChildren() else 0
    sizer.Add(bloque, 0, wx.EXPAND | wx.TOP, alto)


def agregar_nota(sizer, nota):
    """Agrega el texto que acompaña al control de arriba, a lo ancho."""
    from guyrapu.ui import filas_ajuste
    panel = nota.GetParent()
    hueco = ETIQUETA_A_CONTROL
    if filas_ajuste.activa(panel):
        if filas_ajuste.ultimo_es_superficie(panel, sizer):
            hueco = HUECO_TRAS_SUPERFICIE
        if nota.IsShown():
            filas_ajuste.marcar_ajena(panel, sizer)
    tema._pintar(nota, fg=tema._T.dim)
    sizer.Add(nota, 0, wx.EXPAND | wx.TOP, hueco)


_MARCA_TITULO = "_titulo_seccion"


def es_titulo_de_seccion(control) -> bool:
    """Si el control es un título creado por `agregar_seccion`."""
    return bool(getattr(control, _MARCA_TITULO, False))


def agregar_seccion(columna, panel, titulo):
    """Agrega el título de la sección y devuelve el sizer de sus controles."""
    from guyrapu.ui import filas_ajuste
    if not titulo and filas_ajuste.activa(panel):
        filas_ajuste.marcar_ajena(panel, columna)
        interior = wx.BoxSizer(wx.VERTICAL)
        columna.Add(interior, 0, wx.EXPAND)
        return interior
    rotulo = wx.StaticText(panel, label=titulo, name=titulo)
    setattr(rotulo, _MARCA_TITULO, True)
    tema._titulo(rotulo)
    interior = wx.BoxSizer(wx.VERTICAL)
    if filas_ajuste.activa(panel):
        return filas_ajuste.agregar_seccion(
            columna, panel, titulo, rotulo, interior)
    alto = ANTES_DE_TITULO if columna.GetChildren() else 0
    columna.Add(rotulo, 0, wx.EXPAND | wx.TOP, alto)
    columna.Add(interior, 0, wx.EXPAND | wx.TOP, ETIQUETA_A_CONTROL)
    return interior


def agregar_casillas(sizer, casillas):
    """Casillas seguidas, en dos columnas y con el hueco común."""
    casillas = tuple(casillas)
    from guyrapu.ui import filas_ajuste
    if casillas:
        panel = casillas[0].GetParent()
        if filas_ajuste.activa(panel):
            if filas_ajuste.agregar_casillas(sizer, casillas):
                return
            filas_ajuste.marcar_ajena(panel, sizer)
    columnas = 1 if len(casillas) == 1 else 2
    grilla = wx.GridSizer(0, columnas, ENTRE_CASILLAS, ENTRE_CASILLAS)
    for casilla in casillas:
        grilla.Add(casilla, 0, wx.EXPAND)
    alto = CONTROL_A_ETIQUETA if sizer.GetChildren() else 0
    sizer.Add(grilla, 0, wx.EXPAND | wx.TOP, alto)


def agregar_pie(contenido, botones, aparte=None):
    """Botones abajo a la derecha, de igual ancho, y uno aparte a la izquierda."""
    from guyrapu.ui import filas_ajuste
    todos = ([aparte] if aparte is not None else []) + list(botones)
    if todos:
        panel = todos[0].GetParent()
        if filas_ajuste.activa(panel):
            filas_ajuste.marcar_ajena(panel, contenido)
    ancho = max([ANCHO_MINIMO_BOTON]
                + [boton.GetBestSize().GetWidth() for boton in todos])
    grupo = (tuple(botones), tuple(boton.GetLabel() for boton in botones))
    fila = wx.BoxSizer(wx.HORIZONTAL)
    for indice, boton in enumerate(botones):
        boton.SetMinSize((ancho, -1))
        setattr(boton, "_grupo_ancho", grupo)
        derecha = ENTRE_BOTONES if indice < len(botones) - 1 else 0
        fila.Add(boton, 0, wx.RIGHT, derecha)
    if aparte is None:
        contenido.Add(fila, 0, wx.ALIGN_RIGHT | wx.TOP, ANTES_DEL_PIE)
        return
    aparte.SetMinSize((ancho, -1))
    exterior = wx.BoxSizer(wx.HORIZONTAL)
    exterior.Add(aparte, 0)
    exterior.AddStretchSpacer(1)
    exterior.Add(fila, 0)
    contenido.Add(exterior, 0, wx.EXPAND | wx.TOP, ANTES_DEL_PIE)


def columnas(contenido, izquierda, derecha):
    """Dos columnas del mismo ancho para las secciones lado a lado."""
    lado_a_lado = wx.BoxSizer(wx.HORIZONTAL)
    izquierda.SetMinSize((ANCHO_COLUMNA, -1))
    derecha.SetMinSize((ANCHO_COLUMNA, -1))
    lado_a_lado.Add(izquierda, 1, wx.EXPAND | wx.RIGHT, ENTRE_COLUMNAS)
    lado_a_lado.Add(derecha, 1, wx.EXPAND)
    contenido.Add(lado_a_lado, 1, wx.EXPAND)


def ajustar_tamano(cuadro, panel, contenido):
    """Pone el margen, el ancho mínimo y el tope de alto del cuadro."""
    exterior = wx.BoxSizer(wx.VERTICAL)
    exterior.Add(contenido, 1, wx.EXPAND | wx.ALL, MARGEN)
    panel.SetSizer(exterior)
    marco = wx.BoxSizer(wx.VERTICAL)
    marco.Add(panel, 1, wx.EXPAND)
    cuadro.SetSizer(marco)
    ancho, alto = marco.GetMinSize()
    ancho = max(ANCHO_MINIMO, ancho)
    cuadro.SetMinSize((ancho, -1))
    cuadro.SetMaxSize((-1, ALTO_MAXIMO))
    borde = cuadro.GetSize().height - cuadro.GetClientSize().height
    cuadro.SetClientSize((ancho, min(alto, ALTO_MAXIMO - borde)))


def ajustar_alto(cuadro, panel, contenido):
    """Vuelve a calcular el alto del cuadro con lo que se ve en este momento."""
    marco = cuadro.GetSizer()
    if marco is None or panel.GetSizer() is None:
        return
    contenido.Layout()
    panel.Layout()
    cuadro.Layout()
    borde = cuadro.GetSize().height - cuadro.GetClientSize().height
    alto = min(marco.CalcMin().height, ALTO_MAXIMO - borde)
    ancho_cliente = cuadro.GetClientSize().width
    posicion = cuadro.GetPosition()
    cuadro.SetClientSize((ancho_cliente, alto))
    cuadro.Layout()
    area = wx.Display(cuadro).GetClientArea()
    x, y = posicion
    sobra = y + cuadro.GetSize().height - (area.y + area.height)
    if sobra > 0:
        cuadro.SetPosition((x, max(area.y, y - sobra)))


def mostrar_todas_las_filas(lista) -> None:
    """Le da a una lista con columnas el alto de su encabezado y sus filas.

    El ancho mínimo queda en 1: con -1, wx toma el de las columnas y la
    página ensancha la ventana.
    """
    if not lista.GetItemCount():
        return
    renglon = lista.GetItemRect(0)
    lista.SetMinSize((1, renglon.y + lista.GetItemCount() * renglon.height))
