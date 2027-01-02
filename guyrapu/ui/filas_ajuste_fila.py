# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Medidas y armado de una fila de ajuste, con controles simples o compuestos."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from types import SimpleNamespace

import wx

from guyrapu.ui import filas_ajuste_aire, formulario, tema
from guyrapu.ui.skin import lienzo
from guyrapu.ui.tema import _T

MARGEN = 16
MARGEN_FILA = filas_ajuste_aire.MARGEN_FILA
ALTO_MINIMO = 36
ANCHO_ROTULO = 300
ANCHO_CONTADOR = 96
HUECO_OPCIONES = 8
ALTO_OPCION = 30
ANCHO_MAXIMO_DESPLEGABLE = 240
_CB_SETDROPPEDWIDTH = 0x0160
_USER32 = None


def _enviar(w, mensaje, wparam):
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
        _USER32.SendMessageW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
        _USER32.SendMessageW.restype = ctypes.c_ssize_t
    return int(_USER32.SendMessageW(w.GetHandle(), mensaje, wparam, 0))


def _ancho_lista(w):
    dc = wx.ClientDC(w)
    dc.SetFont(w.GetFont())
    largo = max([dc.GetTextExtent(texto).x
                 for texto in w.GetStrings()] or [0])
    barra = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X)
    actual = max(0, w.GetSize().width)
    ancho = max(actual, largo + barra)
    pantalla = wx.Display(w).GetClientArea()
    posicion = w.ClientToScreen(wx.Point(0, w.GetSize().height))
    disponible = pantalla.x + pantalla.width - posicion.x
    return max(actual, min(ancho, disponible))


def _fijar_ancho_lista(evento):
    control = evento.GetEventObject()
    _enviar(control, _CB_SETDROPPEDWIDTH, _ancho_lista(control))
    evento.Skip()


def _limitar_desplegable(control):
    tope = control.FromDIP(ANCHO_MAXIMO_DESPLEGABLE)
    # Lo respeta `campos`, que vuelve a medir el control al vestirlo.
    control._ancho_minimo_tope = tope
    minimo = control.GetMinSize()
    if minimo.width > tope:
        control.SetMinSize((tope, minimo.height))
    # wx no avisa cuando un wx.Choice se abre: se mide con lo que siempre pasa
    # antes, que es recibir el foco, un clic o una tecla.
    for evento in (wx.EVT_SET_FOCUS, wx.EVT_LEFT_DOWN, wx.EVT_KEY_DOWN):
        control.Bind(evento, _fijar_ancho_lista)


def fondo_fila(ventana) -> None:
    if not tema.ALTO_CONTRASTE:
        setattr(ventana, "_fondo_grupo", _T.field)
        tema._pintar(ventana, bg=_T.field)


def ventanas_de_sizer(sizer):
    ventanas, vistos, pendientes = [], set(), [sizer]
    while pendientes:
        actual = pendientes.pop(0)
        for item in actual.GetChildren():
            ventana = item.GetWindow()
            if ventana is not None:
                if id(ventana) not in vistos:
                    vistos.add(id(ventana))
                    ventanas.append(ventana)
            elif item.GetSizer() is not None:
                pendientes.append(item.GetSizer())
    return tuple(ventanas)


def _es_boton(control, ventanas, rotulo) -> bool:
    if rotulo is not None:
        return False
    if isinstance(control, wx.Button):
        return True
    return (isinstance(control, wx.Sizer) and bool(ventanas)
            and all(isinstance(v, wx.Button) for v in ventanas))


def _agregar_rotulo(linea, rotulo, d, en_superficie, ancho_rotulo):
    setattr(rotulo, "_ancho_fila", ancho_rotulo)
    if en_superficie:
        fondo_fila(rotulo)
    linea.Add(rotulo, 0, wx.ALIGN_CENTER_VERTICAL)


def _preparar_desplegables(control):
    ventanas = (ventanas_de_sizer(control)
                if isinstance(control, wx.Sizer) else (control,))
    for ventana in ventanas:
        if isinstance(ventana, wx.Choice):
            _limitar_desplegable(ventana)


def _con_ayuda(control) -> bool:
    return (isinstance(control, wx.Sizer)
            and getattr(control, "_con_ayuda", None) is not None)


def _piezas(control, ayuda):
    """Los renglones de un control con explicación: sus piezas y la explicación."""
    if not isinstance(control, wx.Sizer):
        return [control, ayuda]
    piezas = []
    for item in control.GetChildren():
        pieza = item.GetWindow()
        if pieza is None:
            pieza = item.GetSizer()
        if pieza is not None:
            piezas.append(pieza)
    for pieza in piezas:
        control.Detach(pieza)
    return piezas + [ayuda]


def _agregar_con_ayuda(linea, rotulo, columna, d, en_superficie, ancho_rotulo):
    """Rótulo y control en una rejilla: el rótulo queda a la altura del primer renglón."""
    control, ayuda = columna._con_ayuda
    _preparar_desplegables(control)
    columna.Detach(control)
    columna.Detach(ayuda)
    rejilla = wx.FlexGridSizer(0, 2, 0, d(MARGEN))
    rejilla.AddGrowableCol(1)
    _agregar_rotulo(rejilla, rotulo, d, en_superficie, ancho_rotulo)
    for indice, pieza in enumerate(_piezas(control, ayuda)):
        if indice:
            rejilla.AddSpacer(0)
        bandera = 0 if isinstance(pieza, wx.Button) else wx.EXPAND
        borde = d(formulario.ETIQUETA_A_CONTROL) if indice else 0
        rejilla.Add(pieza, 0, bandera | (wx.TOP if indice else 0), borde)
    linea.Add(rejilla, 1, wx.EXPAND)


def _agregar_control(linea, control, rotulo, fijo, d):
    _preparar_desplegables(control)
    if isinstance(control, wx.Sizer):
        banderas = wx.LEFT if rotulo is not None else 0
        linea.Add(control, 1, wx.EXPAND | banderas,
                  d(MARGEN) if rotulo is not None else 0)
        return
    linea.Add(control, 0 if fijo else 1,
              wx.ALIGN_CENTER_VERTICAL | (
                  wx.LEFT if rotulo is not None else 0),
              d(MARGEN) if rotulo is not None else 0)


def _envolver_en_superficie(fila_sizer, linea, controles, d):
    for ventana in controles:
        fondo_fila(ventana)
    linea.AddSpacer(d(MARGEN))
    arriba = fila_sizer.AddSpacer(d(MARGEN_FILA))
    fila_sizer.Add(linea, 0, wx.EXPAND)
    return arriba, fila_sizer.AddSpacer(d(MARGEN_FILA))


def _control_ventanas(control):
    if isinstance(control, wx.Sizer):
        return ventanas_de_sizer(control) or None
    return (control,)


def _enlazar_fila(fila, controles, al_mostrar):
    for ventana in controles:
        ventana.Bind(
            wx.EVT_SHOW, lambda evento, f=fila: al_mostrar(f, evento))


def _crear_fila_apilada(panel, rotulo, control, controles, dentro,
                        al_mostrar):
    d = panel.FromDIP
    en_superficie = dentro or not _es_boton(control, controles, rotulo)
    fila_sizer = wx.BoxSizer(wx.VERTICAL)
    columna = wx.BoxSizer(wx.VERTICAL)
    ventanas = list(controles)
    if rotulo is not None:
        if en_superficie:
            fondo_fila(rotulo)
        columna.Add(rotulo, 0, wx.EXPAND)
        ventanas.insert(0, rotulo)
    _preparar_desplegables(control)
    if en_superficie:
        for ventana in controles:
            fondo_fila(ventana)
    if rotulo is not None:
        columna.Add(control, 1, wx.EXPAND | wx.TOP,
                    d(formulario.ETIQUETA_A_CONTROL))
    else:
        columna.Add(control, 1, wx.EXPAND)
    if en_superficie:
        marco = wx.BoxSizer(wx.HORIZONTAL)
        marco.AddSpacer(d(MARGEN))
        marco.Add(columna, 1, wx.EXPAND)
        marco.AddSpacer(d(MARGEN))
        sep_arriba = fila_sizer.AddSpacer(d(MARGEN_FILA))
        fila_sizer.Add(marco, 0, wx.EXPAND)
        sep_abajo = fila_sizer.AddSpacer(d(MARGEN_FILA))
    else:
        sep_arriba = sep_abajo = None
        fila_sizer.Add(columna, 0, wx.EXPAND)
    fila = SimpleNamespace(
        control=control, kind="campo", windows=tuple(ventanas),
        control_windows=controles, row_sizer=fila_sizer, sizer=None,
        grupo=None, visible=True, dentro=en_superficie,
        sep_arriba=sep_arriba, sep_abajo=sep_abajo,
        aire=(MARGEN_FILA, MARGEN_FILA))
    _enlazar_fila(fila, controles, al_mostrar)
    return fila


def _agregar_sin_ayuda(linea, control, rotulo, numerico, en_superficie,
                       ancho_rotulo, d):
    """Rótulo y control en la línea, sin explicación debajo."""
    if rotulo is not None:
        _agregar_rotulo(linea, rotulo, d, en_superficie, ancho_rotulo)
    elif en_superficie and not getattr(control, "_sin_sangria", False):
        linea.AddSpacer(d(ancho_rotulo + MARGEN))
    fijo = (isinstance(
        control, (wx.Button, wx.SpinCtrl, wx.SpinCtrlDouble))
            or numerico) and not isinstance(control, wx.Slider)
    if fijo and isinstance(control, (wx.SpinCtrl, wx.SpinCtrlDouble)):
        minimo = control.GetMinSize()
        control.SetMinSize((d(ANCHO_CONTADOR), minimo.height))
    _agregar_control(linea, control, rotulo, fijo, d)


def crear_fila(panel, rotulo, control, *, numerico=False, casilla=False,
               dentro=True, ancho_rotulo=ANCHO_ROTULO, al_mostrar=None,
               apilada=False):
    d = panel.FromDIP
    controles = _control_ventanas(control)
    if not controles:
        return None
    if apilada and not casilla:
        return _crear_fila_apilada(
            panel, rotulo, control, controles, dentro, al_mostrar)
    es_boton = _es_boton(control, controles, rotulo)
    en_superficie = dentro or not es_boton
    fila_sizer = wx.BoxSizer(wx.VERTICAL)
    linea = wx.BoxSizer(wx.HORIZONTAL)
    if en_superficie:
        linea.Add(0, d(ALTO_MINIMO), 0)
        linea.AddSpacer(d(MARGEN))
    tipo = "casilla" if casilla else ("boton" if es_boton else "campo")
    ventanas = list(controles)
    if casilla:
        linea.Add(control, 1, wx.ALIGN_CENTER_VERTICAL)
    elif rotulo is not None and _con_ayuda(control):
        ventanas.insert(0, rotulo)
        _agregar_con_ayuda(linea, rotulo, control, d, en_superficie,
                           ancho_rotulo)
    else:
        if rotulo is not None:
            ventanas.insert(0, rotulo)
        _agregar_sin_ayuda(linea, control, rotulo, numerico, en_superficie,
                           ancho_rotulo, d)
    if en_superficie:
        sep_arriba, sep_abajo = _envolver_en_superficie(
            fila_sizer, linea, controles, d)
    else:
        sep_arriba = sep_abajo = None
        fila_sizer.Add(linea, 0, wx.EXPAND)
    fila = SimpleNamespace(
        control=control, kind=tipo, windows=tuple(ventanas),
        control_windows=controles, row_sizer=fila_sizer, sizer=None,
        grupo=None, visible=True, dentro=en_superficie,
        sep_arriba=sep_arriba, sep_abajo=sep_abajo,
        aire=(MARGEN_FILA, MARGEN_FILA))
    _enlazar_fila(fila, controles, al_mostrar)
    return fila


def esta_visible(fila) -> bool:
    return any(lienzo.sigue(v) and v.IsShown()
               for v in fila.control_windows)


def aplicar_aire(panel, grupo) -> bool:
    """Reparte el aire de las casillas del grupo según sus vecinas visibles."""
    if not lienzo.sigue(panel):
        return False
    d = panel.FromDIP
    pares = [(fila.kind, fila.visible) for fila in grupo.filas]
    cambio = False
    for fila, deseado in zip(grupo.filas,
                             filas_ajuste_aire.repartir(pares)):
        if (not fila.visible or fila.kind != "casilla"
                or fila.sep_arriba is None):
            continue
        if fila.aire == deseado:
            continue
        fila.aire = deseado
        fila.sep_arriba.AssignSpacer((0, d(deseado[0])))
        fila.sep_abajo.AssignSpacer((0, d(deseado[1])))
        cambio = True
    return cambio


def sincronizar(estado, fila) -> None:
    """Muestra u oculta la fila y vuelve a repartir el aire de su grupo."""
    if fila.sizer is None:
        return
    visible = esta_visible(fila)
    cambio = fila.visible != visible
    if cambio:
        fila.visible = visible
        fila.sizer.Show(fila.row_sizer, visible, False)
    if fila.grupo is not None:
        cambio = aplicar_aire(estado.panel, fila.grupo) or cambio
    if cambio and lienzo.sigue(estado.panel):
        estado.panel.Refresh(False)


def reubicar_grupo(control) -> None:
    """Pone las opciones en la esquina del RadioBox y ajusta su alto mínimo."""
    if not lienzo.sigue(control):
        return
    d = control.FromDIP
    hueco = d(HUECO_OPCIONES)
    opciones = [h for h in control.GetChildren()
                if isinstance(h, wx.RadioButton)]
    if not opciones:
        return
    y = 0
    for opcion in opciones:
        opcion.SetPosition((0, y))
        alto = max(opcion.GetMinSize().height, opcion.GetSize().height,
                   d(ALTO_OPCION))
        y += alto + hueco
    minimo = y - hueco
    if control.GetMinSize().height != minimo:
        control.SetMinSize((-1, minimo))


def crear_fila_grupo(panel, control, al_mostrar=None):
    """Arma la fila de un RadioBox como la de cualquier control en superficie."""
    d = panel.FromDIP
    reubicar_grupo(control)
    control.Bind(
        wx.EVT_SIZE,
        lambda evento: (evento.Skip(),
                        wx.CallAfter(reubicar_grupo, control)))
    wx.CallAfter(reubicar_grupo, control)
    fila_sizer = wx.BoxSizer(wx.VERTICAL)
    linea = wx.BoxSizer(wx.HORIZONTAL)
    linea.AddSpacer(d(MARGEN))
    linea.Add(control, 1, wx.EXPAND)
    linea.AddSpacer(d(MARGEN))
    fila_sizer.Add(linea, 0, wx.EXPAND | wx.TOP | wx.BOTTOM,
                   d(MARGEN_FILA))
    fondo_fila(control)
    fila = SimpleNamespace(
        control=control, kind="grupo", windows=(control,),
        control_windows=(control,), row_sizer=fila_sizer, sizer=None,
        grupo=None, visible=True, dentro=True)
    if al_mostrar is not None:
        control.Bind(wx.EVT_SHOW, lambda evento: al_mostrar(fila, evento))
    return fila
