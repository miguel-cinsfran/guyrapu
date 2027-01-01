# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Marco de campos, desplegables y desplegable con escritura."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.ui.skin import desplazamiento, letra, lienzo
from guyrapu.ui.tema import _T

_USER32 = None
MARCA_SIN_BORDE = "_sin_borde"
_SE_ESCRIBE = (wx.TextCtrl, wx.SpinCtrl, wx.SpinCtrlDouble)
MARGEN_X = 10
MARGEN_Y = 7
# Medido el 30/12/2026 con una ventana real, wxPython del proyecto y
# GetWindowRect: wx devuelve el renglón del desplegable a su medida original
# (25) en el primer acomodo y deja el control en 31 de alto. Mandar otra vez
# este alto desde EVT_SIZE lo deja en 36; el renglón de 30 da ese control.
ALTO_RENGLON_DESPLEGABLE = 30


class _InfoCombo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("item", wintypes.RECT),
        ("boton", wintypes.RECT), ("estado", wintypes.DWORD),
        ("combo", wintypes.HWND), ("campo", wintypes.HWND),
        ("lista", wintypes.HWND),
    ]


def _user32():
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
    return _USER32


def _enviar(w, mensaje, wparam, lparam):
    """SendMessageW con su firma declarada, para los mensajes de los nativos."""
    user32 = _user32()
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    return int(user32.SendMessageW(w.GetHandle(), mensaje, wparam, lparam))


def _hueco_combo(w):
    """El rectángulo del campo editable dentro del desplegable con escritura."""
    user32 = _user32()
    user32.GetComboBoxInfo.argtypes = [
        wintypes.HWND, ctypes.POINTER(_InfoCombo)]
    user32.GetComboBoxInfo.restype = wintypes.BOOL
    info = _InfoCombo()
    info.cb = ctypes.sizeof(info)
    if not user32.GetComboBoxInfo(w.GetHandle(), ctypes.byref(info)):
        raise OSError("GetComboBoxInfo devolvió falso")
    rect = info.item
    return wx.Rect(rect.left, rect.top, rect.right - rect.left,
                   rect.bottom - rect.top)


def _fuente_de(w):
    fuente_actual = w.GetFont()
    puntos = fuente_actual.GetFractionalPointSize()
    return letra.fuente(20 if puntos > 12 else 16,
                        fuente_actual.GetNumericWeight() > 500)


def _solo_lectura(w) -> bool:
    """Cuadro de varias líneas que solo se lee, no se escribe."""
    return (isinstance(w, wx.TextCtrl) and w.IsMultiLine()
            and not w.IsEditable())


def _fondo_de(w):
    return _T.bg if _solo_lectura(w) else _T.field


def _poner_colores_de_campo(w) -> None:
    """Fondo y texto antes que la letra, para no dejar parches en oscuro."""
    if not w.UseBackgroundColour():
        w.SetBackgroundColour(_fondo_de(w))
    if not w.UseForegroundColour():
        w.SetForegroundColour(_T.text)


def _registrar_marco(padre) -> None:
    if hasattr(padre, "_marcos"):
        return
    padre._marcos = []

    def pintar_marcos(dc) -> None:
        gc = wx.GraphicsContext.Create(dc)
        from guyrapu.ui import filas_ajuste
        filas_ajuste.pintar(padre, gc)
        for control, dx, dy in padre._marcos:
            if not lienzo.sigue(control) or not control.IsShown():
                continue
            rect = control.GetRect()
            foco = control.HasFocus()
            if getattr(control, MARCA_SIN_BORDE, False) and not foco:
                continue
            solo_lectura = _solo_lectura(control)
            control_en_superficie = (
                getattr(control, "_fondo_grupo", None) is not None)
            lienzo.redondo(
                gc, rect.x - dx, rect.y - dy,
                rect.width + 2 * dx, rect.height + 2 * dy,
                control.FromDIP(8), _T.bg if solo_lectura else _T.field,
                _T.accent if foco else (
                    _T.edge_control
                    if not solo_lectura and (
                        isinstance(control, _SE_ESCRIBE)
                        or control_en_superficie)
                    else _T.edge),
                control.FromDIP(2 if foco else 1))
        del gc

    def al_pintar(evento=None) -> None:
        try:
            pintar_marcos(wx.PaintDC(padre))
        except RuntimeError:
            pass

    padre._pintar_marcos_skin = pintar_marcos
    padre.Bind(wx.EVT_PAINT, al_pintar)


def _enlazar_reborde(w, padre, dx, dy) -> None:
    margen_x = dx + w.FromDIP(2)
    margen_y = dy + w.FromDIP(2)

    def repintar(evento) -> None:
        evento.Skip()
        try:
            if lienzo.sigue(w) and lienzo.sigue(padre):
                padre.RefreshRect(w.GetRect().Inflate(margen_x, margen_y))
        except RuntimeError:
            pass

    for evento in (*lienzo.FOCO, wx.EVT_SIZE, wx.EVT_MOVE, wx.EVT_SHOW):
        w.Bind(evento, repintar)


def enmarcar(w, dx, dy, estilo=True, alto=None) -> bool:
    """Pasa el borde de Windows al padre, sin cambiar el padre ni el orden."""
    padre = w.GetParent()
    sizer = w.GetContainingSizer()
    if sizer is None:
        return False
    dx, dy = w.FromDIP(dx), w.FromDIP(dy)
    if estilo:
        w.SetWindowStyleFlag(
            (w.GetWindowStyleFlag() & ~wx.BORDER_MASK) | wx.BORDER_NONE)
    indice = next((k for k, item in enumerate(sizer.GetChildren())
                   if item.GetWindow() is w), None)
    if indice is None:
        return False
    item = sizer.GetItem(indice)
    minimo = w.GetMinSize()
    interno = wx.BoxSizer(wx.VERTICAL)
    fila = wx.BoxSizer(wx.HORIZONTAL)
    proporcion, banderas, borde = (
        item.GetProportion(), item.GetFlag(), item.GetBorder())
    extra = ((sizer.GetItemPosition(w), sizer.GetItemSpan(w))
             if isinstance(sizer, wx.GridBagSizer) else None)
    sizer.Detach(indice)
    fila.Add(w, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, dx)
    interno.Add(fila, 1, wx.EXPAND | wx.TOP | wx.BOTTOM, dy)
    if extra:
        sizer.Add(interno, extra[0], extra[1], banderas, borde)
    else:
        sizer.Insert(indice, interno, proporcion, banderas, borde)
    if minimo.x > 0 or minimo.y > 0 or alto is not None:
        ancho = max(-1, minimo.x - 2 * dx) if minimo.x > 0 else -1
        if alto is not None:
            alto_control = alto
        elif minimo.y > 0:
            alto_control = max(-1, minimo.y - 2 * dy)
        else:
            alto_control = -1
        w.SetMinSize((ancho, alto_control))
    _registrar_marco(padre)
    padre._marcos.append((w, dx, dy))
    w._marco_sizer = interno
    w._marco_exterior = sizer
    if not w.UseBackgroundColour():
        w.SetBackgroundColour(_fondo_de(w))
    _enlazar_reborde(w, padre, dx, dy)
    return True


def _fallo(w, pieza, exc) -> None:
    lienzo.fallo(w, pieza, exc)


def medir_campo(w) -> None:
    """Prepara un cuadro de texto y le encarga el marco a su padre."""
    if getattr(w, "_piel_propia", False):
        return
    try:
        _poner_colores_de_campo(w)
        char_antes = w.GetCharHeight()
        w.SetFont(_fuente_de(w))
        w.InvalidateBestSize()
        if w.IsMultiLine():
            minimo = w.GetMinSize()
            relleno = w.FromDIP(8)
            lineas = max(1, round((minimo.y - relleno) / max(1, char_antes)))
            w._alto_texto = max(
                lineas * w.GetCharHeight() + w.FromDIP(4),
                w.GetBestSize().height)
            alto = w._alto_texto
        else:
            visible = max(w.FromDIP(36),
                          w.GetCharHeight() + 2 * w.FromDIP(2))
            alto = visible - 2 * w.FromDIP(7)
        enmarcar(w, MARGEN_X, MARGEN_Y, alto=alto)
        if w.IsMultiLine():
            desplazamiento.vigilar(w)
    except Exception as exc:
        _fallo(w, "el cuadro de texto", exc)


def _medir_rotulo_fila(w) -> None:
    ancho = w.FromDIP(w._ancho_fila)
    dc = wx.ClientDC(w)
    dc.SetFont(w.GetFont())
    palabras = wx.Control.RemoveMnemonics(w.GetLabel()).split()
    lineas, actual = 1, ""
    for palabra in palabras:
        prueba = f"{actual} {palabra}".strip()
        if actual and dc.GetTextExtent(prueba).width > ancho:
            lineas += 1
            actual = palabra
        else:
            actual = prueba
    alto_linea = max(w.GetCharHeight(), dc.GetTextExtent("Ag").height)
    alto = lineas * alto_linea
    w.SetMinSize((ancho, alto))
    w.SetMaxSize((ancho, alto))


def medir_rotulo(w) -> None:
    """La letra nueva de un rótulo y el ancho mínimo que hace entrar su texto."""
    w.SetFont(_fuente_de(w))
    w.InvalidateBestSize()
    if w is getattr(w.GetTopLevelParent(), "lbl_tipo", None):
        return
    if getattr(w, "_ancho_fila", None) is not None:
        _medir_rotulo_fila(w)
        return
    minimo = w.GetMinSize()
    if minimo.x <= 0:
        return
    # Los rótulos que comparten un mínimo propio son columnas igualadas:
    # el ancho nuevo se decide para todos juntos.
    iguales = [h for h in w.GetParent().GetChildren()
               if isinstance(h, wx.StaticText)
               and h.GetMinSize().x == minimo.x]
    if len(iguales) == 1:
        w.SetMinSize((max(minimo.x, w.GetBestSize().x), -1))
        return
    for h in iguales:
        if h is not w:
            h.SetFont(_fuente_de(h))
            h.InvalidateBestSize()
    ancho = max(minimo.x, max(h.GetBestSize().x for h in iguales))
    for h in iguales:
        h.SetMinSize((ancho, -1))


def _ajustar_renglon_desplegable(w) -> None:
    """Pone el renglón en su alto si wx lo devolvió a la medida original."""
    alto = w.FromDIP(ALTO_RENGLON_DESPLEGABLE)
    if _enviar(w, 0x154, wintypes.WPARAM(-1).value, 0) == alto:
        return
    _enviar(w, 0x153, wintypes.WPARAM(-1).value, alto)


def _enlazar_renglon_desplegable(w) -> None:
    def al_cambiar_tamano(evento) -> None:
        evento.Skip()
        try:
            if lienzo.sigue(w):
                _ajustar_renglon_desplegable(w)
        except Exception as exc:
            _fallo(w, "el desplegable", exc)
    w.Bind(wx.EVT_SIZE, al_cambiar_tamano)


def medir_desplegable(w) -> None:
    """Letra, alto y ancho suficiente del desplegable sin escritura."""
    try:
        _poner_colores_de_campo(w)
        w.SetFont(letra.fuente(16))
        _ajustar_renglon_desplegable(w)
        _enlazar_renglon_desplegable(w)
        w.InvalidateBestSize()
        dc = wx.ClientDC(w)
        dc.SetFont(letra.fuente(16))
        largo = max([dc.GetTextExtent(texto).x
                     for texto in w.GetStrings()] or [0])
        minimo = w.GetMinSize()
        ancho = max(minimo.x, min(largo, w.FromDIP(320)) + w.FromDIP(52))
        ancho = min(ancho, getattr(w, "_ancho_minimo_tope", ancho))
        w.SetMinSize((ancho, w.FromDIP(36)))
    except Exception as exc:
        _fallo(w, "el desplegable", exc)


def dibujar_desplegable(w) -> None:
    """Dibuja el marco, el texto elegido y el triángulo del desplegable."""
    try:
        _ajustar_renglon_desplegable(w)
    except Exception as exc:
        _fallo(w, "el desplegable", exc)
        return

    def pintar(dc, gc, tamano):
        activo = w.IsEnabled()
        foco = w.HasFocus()
        borde = _T.accent if foco else (
            _T.edge_control if activo else _T.edge)
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, w.FromDIP(8),
                       _T.field, borde, w.FromDIP(2 if foco else 1))
        dc.SetFont(letra.fuente(16))
        dc.SetTextForeground(_T.text if activo else _T.off)
        limite = max(w.FromDIP(10), tamano.x - w.FromDIP(46))
        texto = wx.Control.Ellipsize(
            w.GetStringSelection(), dc, wx.ELLIPSIZE_END, limite)
        dc.DrawLabel(texto, wx.Rect(w.FromDIP(12), 0,
                                    tamano.x - w.FromDIP(44), tamano.y),
                     wx.ALIGN_CENTER_VERTICAL)
        tamano_flecha = w.FromDIP(16)
        lienzo.flecha(gc, tamano.x - w.FromDIP(28),
                      (tamano.y - tamano_flecha) // 2, tamano_flecha,
                      _T.dim if activo else _T.off)

    lienzo.lienzo(w, pintar)
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO,
                      wx.EVT_CHOICE, wx.EVT_KEY_DOWN)


def medir_combo_escritura(w) -> None:
    """Prepara el desplegable que se puede escribir."""
    try:
        _hueco_combo(w)
        _poner_colores_de_campo(w)
        w.SetFont(_fuente_de(w))
        w.InvalidateBestSize()
        _ajustar_renglon_desplegable(w)
        _enlazar_renglon_desplegable(w)
        minimo = w.GetMinSize()
        w.SetMinSize((minimo.x, max(minimo.y, w.FromDIP(36))))
    except Exception as exc:
        _fallo(w, "el desplegable con escritura", exc)


def dibujar_combo_escritura(w) -> None:
    """Dibuja el marco y el triángulo sin tapar el campo editable nativo."""
    try:
        _hueco_combo(w)
        _ajustar_renglon_desplegable(w)
    except Exception as exc:
        _fallo(w, "el desplegable con escritura", exc)
        return

    def hueco():
        return _hueco_combo(w)

    def pintar(dc, gc, tamano):
        activo = w.IsEnabled()
        foco = w.HasFocus()
        borde = _T.accent if foco else (
            _T.edge_control if activo else _T.edge)
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, w.FromDIP(8),
                       _T.field, borde, w.FromDIP(2 if foco else 1))
        campo = hueco()
        tamano_flecha = w.FromDIP(14)
        margen = max(w.FromDIP(1),
                     (tamano.x - campo.right - tamano_flecha) // 2 -
                     w.FromDIP(2))
        lienzo.flecha(gc, campo.right + margen,
                      (tamano.y - tamano_flecha) // 2, tamano_flecha,
                      _T.dim if activo else _T.off)

    lienzo.lienzo(w, pintar, hueco=hueco)
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO, wx.EVT_COMBOBOX)


def dibujar_nada(w) -> None:
    return None
