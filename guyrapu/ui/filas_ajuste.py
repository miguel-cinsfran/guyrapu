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

from guyrapu.ui import filas_ajuste_fila, formulario, tema
from guyrapu.ui.filas_ajuste_dibujo import (
    pintar as _pintar_filas, reserva_actual as _reserva_actual)
from guyrapu.ui.filas_ajuste_fila import (
    crear_fila, crear_fila_grupo, ventanas_de_sizer)
from guyrapu.ui.skin import lienzo, paginas

MARGEN = filas_ajuste_fila.MARGEN
MARGEN_FILA = filas_ajuste_fila.MARGEN_FILA
ANCHO_ROTULO = filas_ajuste_fila.ANCHO_ROTULO

_NO_FILAS = (wx.StaticText, wx.RadioBox, wx.CheckListBox, wx.ListBox,
             wx.ListCtrl)


class _Estado:
    def __init__(self, panel, margen, ancho_rotulo):
        self.panel = panel
        self.margen = margen
        self.ancho_rotulo = ancho_rotulo
        self.filas = []
        self.grupos = []
        self.abiertos = {}
        self.ultimo = {}
        self.reserva = None
        self.extra = None
        self.ajustando = False


def declarar(panel, margen=MARGEN, ancho_rotulo=ANCHO_ROTULO):
    panel._filas_ajuste = estado = _Estado(panel, margen, ancho_rotulo)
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


def _esta_visible(fila) -> bool:
    return any(lienzo.sigue(v) and v.IsShown()
               for v in fila.control_windows)


def _sizer_con_visibles(sizer) -> bool:
    for item in sizer.GetChildren():
        ventana = item.GetWindow()
        if ventana is not None:
            if lienzo.sigue(ventana) and ventana.IsShown():
                return True
        elif (item.GetSizer() is not None
              and _sizer_con_visibles(item.GetSizer())):
            return True
    return False


def _sincronizar(estado, fila) -> None:
    if fila.sizer is None:
        return
    visible = _esta_visible(fila)
    if fila.visible == visible:
        return
    fila.visible = visible
    fila.sizer.Show(fila.row_sizer, visible, False)
    if lienzo.sigue(estado.panel):
        estado.panel.Refresh(False)


def _al_mostrar(estado, fila, evento) -> None:
    evento.Skip()
    _sincronizar(estado, fila)
    if lienzo.sigue(estado.panel):
        estado.panel.Refresh(False)


def _anotar(sizer, fila) -> None:
    filas = getattr(sizer, "_filas_ajuste_filas", [])
    sizer._filas_ajuste_filas = filas
    filas.append(fila)


def _inscribir(estado, sizer, fila) -> None:
    sid = id(sizer)
    previo = estado.ultimo.get(sid)
    if previo is None:
        previo = "otro" if _sizer_con_visibles(sizer) else None
    grupo = estado.abiertos.get(sid)
    if previo == "fila" and grupo is not None:
        grupo.filas.append(fila)
        salto = 0
    else:
        grupo = SimpleNamespace(filas=[fila])
        estado.grupos.append(grupo)
        estado.abiertos[sid] = grupo
        salto = (formulario.HUECO_TRAS_SUPERFICIE
                 if previo not in (None, "fila") else 0)
    fila.grupo = grupo
    fila.sizer = sizer
    sizer.Add(fila.row_sizer, 0, wx.EXPAND | (wx.TOP if salto else 0), salto)
    _anotar(sizer, fila)
    estado.ultimo[sid] = "fila"
    _sincronizar(estado, fila)


def _inscribir_suelta(estado, sizer, fila) -> None:
    sid = id(sizer)
    fila.sizer = sizer
    visible = _esta_visible(fila)
    if visible:
        previo = estado.ultimo.get(sid)
        grupo = estado.abiertos.get(sid)
        superficie = (previo == "fila" and grupo is not None
                      and any(f.visible for f in grupo.filas))
        if previo == "suelta":
            alto = (formulario.ENTRE_BOTONES_SUELTOS
                    if _sizer_con_visibles(sizer) else 0)
        elif superficie or _sizer_con_visibles(sizer):
            alto = formulario.HUECO_TRAS_SUPERFICIE
        else:
            alto = 0
        estado.ultimo[sid] = "suelta"
        estado.abiertos.pop(sid, None)
    else:
        alto = 0
    sizer.Add(fila.row_sizer, 0, wx.EXPAND | (wx.TOP if alto else 0), alto)
    _anotar(sizer, fila)
    _sincronizar(estado, fila)


def ultimo_es_superficie(panel, sizer) -> bool:
    estado = _estado_de(panel)
    if estado is None or sizer is None:
        return False
    sid = id(sizer)
    if estado.ultimo.get(sid) != "fila":
        return False
    grupo = estado.abiertos.get(sid)
    return grupo is not None and any(f.visible for f in grupo.filas)


def _nueva(estado, sizer, rotulo, control, *, numerico=False, casilla=False,
           dentro=True):
    fila = crear_fila(
        estado.panel, rotulo, control, numerico=numerico, casilla=casilla,
        dentro=dentro, ancho_rotulo=estado.ancho_rotulo,
        al_mostrar=lambda f, evento: _al_mostrar(estado, f, evento))
    if fila is None:
        return None
    estado.filas.append(fila)
    if fila.dentro:
        _inscribir(estado, sizer, fila)
    else:
        _inscribir_suelta(estado, sizer, fila)
    return fila


def agregar_fila(sizer, rotulo, control, expandir=True, numerico=False,
                 dentro=False) -> bool:
    if isinstance(control, wx.Sizer):
        ventanas = ventanas_de_sizer(control)
        if not ventanas:
            return False
        panel = panel_de(control)
    elif isinstance(control, wx.Window) and _es_fila(control):
        panel = control.GetParent()
    else:
        return False
    estado = _estado_de(panel)
    if estado is None:
        return False
    _nueva(estado, sizer, rotulo, control, numerico=numerico,
           casilla=isinstance(control, wx.CheckBox), dentro=dentro)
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
        if fila.dentro:
            _inscribir(estado, sizer, fila)
        else:
            _inscribir_suelta(estado, sizer, fila)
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
    if isinstance(bloque, wx.RadioBox):
        return _agregar_grupo(estado, sizer, bloque)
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


def _agregar_grupo(estado, sizer, bloque) -> bool:
    if tema.ALTO_CONTRASTE:
        return False
    titulo = wx.Control.RemoveMnemonics(bloque.GetLabel())
    interior = formulario.agregar_seccion(sizer, estado.panel, titulo)
    fila = crear_fila_grupo(
        estado.panel, bloque,
        al_mostrar=lambda f, evento: _al_mostrar(estado, f, evento))
    setattr(bloque, paginas.MARCA_GRUPO_EN_FILA, True)
    estado.filas.append(fila)
    _inscribir(estado, interior, fila)
    return True


def agregar_seccion(columna, panel, titulo, rotulo, interior):
    marcar_ajena(panel, columna)
    alto = 24 if columna.GetChildren() else 0
    columna.Add(rotulo, 0, wx.EXPAND | wx.TOP, alto)
    columna.Add(interior, 0, wx.EXPAND | wx.TOP, 8)
    return interior


def pintar(panel, gc) -> None:
    if tema.ALTO_CONTRASTE:
        return
    estado = _estado_de(panel)
    if estado is not None:
        _pintar_filas(panel, gc, estado)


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
    margen = estado.margen if estado is not None else MARGEN
    exterior = wx.BoxSizer(wx.VERTICAL)
    marco = wx.BoxSizer(wx.HORIZONTAL)
    marco.Add(contenido, 1, wx.EXPAND)
    reserva = marco.AddSpacer(0)
    exterior.Add(marco, 1, wx.EXPAND | wx.ALL, panel.FromDIP(margen))
    panel.SetSizer(exterior)
    if estado is not None:
        estado.reserva = reserva
        _actualizar_reserva(panel)
    return exterior
