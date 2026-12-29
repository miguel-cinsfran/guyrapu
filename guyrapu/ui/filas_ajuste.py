# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se ve una fila de ajuste y la superficie de su grupo.

Sus filas son opciones con el rótulo a la izquierda y el control a la derecha,
agrupadas en superficies que se pintan sobre el panel. No crea controles ni
depende de Preferencias.
"""

from __future__ import annotations

from types import SimpleNamespace

import wx

from guyrapu.ui import tema
from guyrapu.ui.skin import lienzo
from guyrapu.ui.tema import _T

MARGEN = 16
MARGEN_FILA = 10
ALTO_MINIMO = 36
ANCHO_ROTULO = 300
ANCHO_CONTADOR = 96

_NO_FILAS = (wx.StaticText, wx.RadioBox, wx.CheckListBox, wx.ListBox,
             wx.ListCtrl)


class _Estado:
    def __init__(self, panel):
        self.panel = panel
        self.filas = []
        self.grupos = []
        self.abiertos = {}
        self.ultimo = {}
        self.reserva = None
        self.extra = None
        self.ajustando = False


def declarar(panel):
    panel._filas_ajuste = estado = _Estado(panel)
    if not tema.ALTO_CONTRASTE:
        from guyrapu.ui.skin import campos
        campos._registrar_marco(panel)
    panel.Bind(wx.EVT_SIZE, lambda evento: _al_redimensionar(panel, evento))
    return estado


def activa(panel) -> bool:
    return (isinstance(panel, wx.Window)
            and isinstance(getattr(panel, "_filas_ajuste", None), _Estado))


def _estado_de(panel):
    estado = getattr(panel, "_filas_ajuste", None)
    return estado if isinstance(estado, _Estado) else None


def panel_de(bloque):
    if isinstance(bloque, wx.Window):
        return bloque.GetParent()
    if not isinstance(bloque, wx.Sizer):
        return None
    ventana = bloque.GetContainingWindow()
    if ventana is not None:
        return ventana
    for item in bloque.GetChildren():
        if item.GetWindow() is not None:
            return item.GetWindow().GetParent()
        encontrado = panel_de(item.GetSizer())
        if encontrado is not None:
            return encontrado
    return None


def marcar_ajena(panel, sizer) -> None:
    estado = _estado_de(panel)
    if estado is None or sizer is None:
        return
    estado.ultimo[id(sizer)] = "otro"
    estado.abiertos.pop(id(sizer), None)


def _es_fila(control) -> bool:
    return (not isinstance(control, _NO_FILAS)
            and not (isinstance(control, wx.TextCtrl) and control.IsMultiLine()))


def _fondo_fila(ventana) -> None:
    if not tema.ALTO_CONTRASTE:
        setattr(ventana, "_fondo_grupo", _T.field)
        tema._pintar(ventana, bg=_T.field)


def _crear_fila(estado, rotulo, control, *, numerico=False, casilla=False):
    panel = estado.panel
    d = panel.FromDIP
    fila_sizer = wx.BoxSizer(wx.VERTICAL)
    linea = wx.BoxSizer(wx.HORIZONTAL)
    linea.Add(0, d(ALTO_MINIMO), 0)
    linea.AddSpacer(d(MARGEN))
    ventanas = [control]
    if casilla:
        tipo = "casilla"
        linea.Add(control, 1, wx.ALIGN_CENTER_VERTICAL)
    else:
        tipo = "boton" if isinstance(control, wx.Button) and rotulo is None else "campo"
        if rotulo is not None:
            setattr(rotulo, "_ancho_fila", ANCHO_ROTULO)
            _fondo_fila(rotulo)
            linea.Add(rotulo, 0, wx.ALIGN_CENTER_VERTICAL)
            ventanas.insert(0, rotulo)
        else:
            linea.AddSpacer(d(ANCHO_ROTULO + MARGEN))
        fijo = (isinstance(control, (wx.Button, wx.SpinCtrl, wx.SpinCtrlDouble))
                or numerico) and not isinstance(control, wx.Slider)
        if fijo and not isinstance(control, wx.Button):
            minimo = control.GetMinSize()
            control.SetMinSize((d(ANCHO_CONTADOR), minimo.height))
        linea.Add(control, 0 if fijo else 1,
                  wx.ALIGN_CENTER_VERTICAL | (
                      wx.LEFT if rotulo is not None else 0),
                  d(MARGEN) if rotulo is not None else 0)
    _fondo_fila(control)
    linea.AddSpacer(d(MARGEN))
    fila_sizer.Add(linea, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, d(MARGEN_FILA))
    fila = SimpleNamespace(control=control, kind=tipo, windows=tuple(ventanas),
                           row_sizer=fila_sizer, sizer=None, grupo=None,
                           visible=None)
    control.Bind(
        wx.EVT_SHOW, lambda evento, f=fila: _al_mostrar(estado, f, evento))
    return fila


def _sincronizar(estado, fila) -> None:
    if fila.sizer is None or not lienzo.sigue(fila.control):
        return
    visible = bool(fila.control.IsShown())
    if fila.visible == visible:
        return
    fila.visible = visible
    fila.sizer.Show(fila.row_sizer, visible)
    if lienzo.sigue(estado.panel):
        estado.panel.Refresh(False)


def _al_mostrar(estado, fila, evento) -> None:
    evento.Skip()
    _sincronizar(estado, fila)


def _inscribir(estado, sizer, fila) -> None:
    sid = id(sizer)
    previo = estado.ultimo.get(sid)
    if previo is None:
        previo = "otro" if sizer.GetChildren() else None
    grupo = estado.abiertos.get(sid)
    if previo == "fila" and grupo is not None:
        grupo.filas.append(fila)
        salto = 0
    else:
        grupo = SimpleNamespace(filas=[fila])
        estado.grupos.append(grupo)
        estado.abiertos[sid] = grupo
        salto = 12 if previo == "otro" else 0
    fila.grupo = grupo
    fila.sizer = sizer
    sizer.Add(fila.row_sizer, 0, wx.EXPAND | (wx.TOP if salto else 0), salto)
    filas = getattr(sizer, "_filas_ajuste_filas", [])
    sizer._filas_ajuste_filas = filas
    filas.append(fila)
    estado.ultimo[sid] = "fila"
    _sincronizar(estado, fila)


def _nueva(estado, sizer, rotulo, control, *, numerico=False, casilla=False):
    fila = _crear_fila(estado, rotulo, control, numerico=numerico,
                       casilla=casilla)
    estado.filas.append(fila)
    _inscribir(estado, sizer, fila)
    return fila


def agregar_fila(sizer, rotulo, control, expandir=True, numerico=False) -> bool:
    if not isinstance(control, wx.Window) or not _es_fila(control):
        return False
    estado = _estado_de(control.GetParent())
    if estado is None:
        return False
    _nueva(estado, sizer, rotulo, control, numerico=numerico,
           casilla=isinstance(control, wx.CheckBox))
    return True


def agregar_casillas(sizer, casillas) -> bool:
    if not casillas or not all(isinstance(c, wx.CheckBox) for c in casillas):
        return False
    estado = _estado_de(casillas[0].GetParent())
    if estado is None:
        return False
    for casilla in casillas:
        _nueva(estado, sizer, None, casilla, casilla=True)
    return True


def _quitar_grupo(estado, fila) -> None:
    grupo = fila.grupo
    if grupo is None:
        return
    grupo.filas.remove(fila)
    if not grupo.filas:
        estado.grupos = [g for g in estado.grupos if g is not grupo]
        estado.abiertos = {
            clave: abierto for clave, abierto in estado.abiertos.items()
            if abierto is not grupo}
    fila.grupo = None


def _mover_filas(estado, sizer, bloque, filas) -> None:
    ventanas = []
    bloque._filas_ajuste_filas = []
    for fila in filas:
        bloque.Detach(fila.row_sizer)
        _quitar_grupo(estado, fila)
        fila.sizer = None
        fila.visible = None
        _inscribir(estado, sizer, fila)
        ventanas.extend(fila.windows)
    bloque._ventanas_filas_ajuste = tuple(ventanas)


def _convertir_sizer(estado, sizer, bloque) -> bool:
    ventanas = []
    for item in bloque.GetChildren():
        if item.GetWindow() is not None:
            ventanas.append(item.GetWindow())
        elif item.GetSizer() is not None:
            return False
    rotulos = [w for w in ventanas if isinstance(w, wx.StaticText)]
    if len(ventanas) == 1 and isinstance(ventanas[0], wx.CheckBox):
        rotulo, control, casilla = None, ventanas[0], True
    elif len(ventanas) == 2 and len(rotulos) == 1:
        rotulo = rotulos[0]
        control = next(w for w in ventanas if w is not rotulo)
        casilla = False
    else:
        return False
    bloque.Clear(False)
    fila = _nueva(
        estado, sizer, rotulo, control, casilla=casilla,
        numerico=not casilla and isinstance(
            control, (wx.SpinCtrl, wx.SpinCtrlDouble)))
    bloque._ventanas_filas_ajuste = fila.windows
    return True


def _es_bloque_de_titulo(bloque) -> bool:
    hijos = bloque.GetChildren()
    ventana = hijos[0].GetWindow() if hijos else None
    return bool(isinstance(ventana, wx.StaticText)
                and getattr(ventana, "_titulo_seccion", False))


def agregar_bloque(sizer, bloque) -> bool:
    panel = panel_de(bloque)
    estado = _estado_de(panel)
    if estado is None:
        return False
    if isinstance(bloque, wx.CheckBox):
        _nueva(estado, sizer, None, bloque, casilla=True)
        return True
    if not isinstance(bloque, wx.Sizer):
        return False
    filas = getattr(bloque, "_filas_ajuste_filas", None)
    if filas:
        _mover_filas(estado, sizer, bloque, filas)
        return True
    if _es_bloque_de_titulo(bloque):
        marcar_ajena(panel, sizer)
        salto = 24 if sizer.GetChildren() else 0
        sizer.Add(bloque, 0, wx.EXPAND | (wx.TOP if salto else 0), salto)
        return True
    return _convertir_sizer(estado, sizer, bloque)


def agregar_seccion(columna, panel, titulo, rotulo, interior):
    marcar_ajena(panel, columna)
    alto = 24 if columna.GetChildren() else 0
    columna.Add(rotulo, 0, wx.EXPAND | wx.TOP, alto)
    columna.Add(interior, 0, wx.EXPAND | wx.TOP, 8)
    return interior


def _rect_fila(fila):
    rects = [v.GetRect() for v in fila.windows
             if lienzo.sigue(v) and v.IsShown()]
    rects = [r for r in rects if r.width > 0 and r.height > 0]
    if not rects:
        return None
    return wx.Rect(
        min(r.x for r in rects), min(r.y for r in rects),
        max(r.x + r.width for r in rects) - min(r.x for r in rects),
        max(r.y + r.height for r in rects) - min(r.y for r in rects))


def _pintar_grupo(panel, gc, visibles, izquierda, derecha) -> None:
    d = panel.FromDIP
    cajas = []
    for fila, rect in visibles:
        extra = (max(d(ALTO_MINIMO), rect.height) - rect.height) // 2
        cajas.append((fila, rect.y - d(MARGEN_FILA) - extra,
                      rect.y + rect.height + d(MARGEN_FILA) + extra))
    if not cajas:
        return
    arriba, abajo = cajas[0][1], cajas[-1][2]
    lienzo.redondo(gc, izquierda, arriba, derecha - izquierda,
                   abajo - arriba, d(8), _T.field, _T.edge, d(1))
    gc.SetPen(wx.Pen(_T.edge, d(1)))
    for indice in range(1, len(cajas)):
        anterior, fila = cajas[indice - 1][0], cajas[indice][0]
        if (fila.kind == "boton" or (
                isinstance(anterior.control, wx.Slider)
                and isinstance(fila.control, wx.Slider))):
            continue
        y = (cajas[indice - 1][2] + cajas[indice][1]) / 2
        gc.StrokeLine(izquierda + d(MARGEN), y,
                      derecha - d(MARGEN), y)


def _reserva_actual(panel) -> int:
    nativa = panel.GetSize().width - panel.GetClientSize().width
    return max(0, wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X) - nativa)


def pintar(panel, gc) -> None:
    if tema.ALTO_CONTRASTE:
        return
    estado = _estado_de(panel)
    if estado is None:
        return
    d = panel.FromDIP
    izquierda = d(MARGEN)
    derecha = panel.GetClientSize().width - d(MARGEN) - _reserva_actual(panel)
    if derecha <= izquierda:
        return
    for grupo in estado.grupos:
        visibles = []
        for fila in grupo.filas:
            rect = _rect_fila(fila)
            if rect is not None:
                visibles.append((fila, rect))
        if visibles:
            _pintar_grupo(panel, gc, visibles, izquierda, derecha)


def _actualizar_reserva(panel) -> bool:
    estado = _estado_de(panel)
    if estado is None or estado.reserva is None:
        return False
    extra = _reserva_actual(panel)
    if extra == estado.extra:
        return False
    estado.extra = extra
    estado.reserva.AssignSpacer((extra, 0))
    return True


def _al_redimensionar(panel, evento) -> None:
    evento.Skip()
    estado = _estado_de(panel)
    if estado is None or estado.ajustando:
        return
    estado.ajustando = True
    if _actualizar_reserva(panel):
        panel.Layout()
    estado.ajustando = False


def actualizar(panel) -> None:
    estado = _estado_de(panel)
    if estado is None:
        return
    for fila in estado.filas:
        _sincronizar(estado, fila)
    _actualizar_reserva(panel)
    panel.Layout()


def armar_pagina(panel, contenido):
    estado = _estado_de(panel)
    exterior = wx.BoxSizer(wx.VERTICAL)
    marco = wx.BoxSizer(wx.HORIZONTAL)
    marco.Add(contenido, 1, wx.EXPAND)
    reserva = marco.AddSpacer(0)
    exterior.Add(marco, 1, wx.EXPAND | wx.ALL, panel.FromDIP(MARGEN))
    panel.SetSizer(exterior)
    estado.reserva = reserva
    _actualizar_reserva(panel)
    return exterior
