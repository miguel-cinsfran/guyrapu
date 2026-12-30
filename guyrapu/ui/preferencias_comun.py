# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Piezas de construcción que comparten todas las páginas de Preferencias."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui import formulario, tema
from guyrapu.ui.skin import letra
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)


def nombre_de_etiqueta(etiqueta) -> str:
    """El nombre accesible de un rótulo, sin la letra de acceso ni los dos puntos."""
    return wx.Control.RemoveMnemonics(etiqueta).rstrip(":")


def nombrar_selector_carpeta(selector) -> None:
    if hasattr(selector, "GetTextCtrl"):
        nombre_accesible(selector.GetTextCtrl(), _("Carpeta de destino de las descargas"))
    if hasattr(selector, "GetPickerCtrl"):
        boton_carpeta = selector.GetPickerCtrl()
        boton_carpeta.SetLabel(_("Examinar…"))
        nombre_accesible(boton_carpeta, _("Examinar…"))


def lista_con_nombre(padre, etiqueta, opciones=None):
    """Un wx.Choice con su nombre accesible igual al rótulo."""
    control = wx.Choice(padre, choices=opciones or [],
                        name=nombre_de_etiqueta(etiqueta))
    nombre_accesible(control, control.GetName())
    return control


def llenar_lista(control, textos) -> None:
    """Pone los textos de una lista sin repintarla en cada cambio."""
    control.Freeze()
    try:
        control.SetItems(list(textos))
    finally:
        control.Thaw()


class EleccionTexto(wx.Choice):
    """Lista desplegable que guarda un valor de texto en vez del índice.

    La tabla de opciones simples habla con `SetValue` y `GetValue`, igual que
    una casilla o un contador. Acá se traduce entre el valor guardado y la
    etiqueta que se lee.
    """

    def __init__(self, parent, opciones=(), normalizar=None, **kwargs):
        opciones = tuple(opciones or ())
        self._valores = tuple(valor for valor, _etiqueta in opciones)
        self._normalizar = normalizar or (lambda valor: str(valor))
        super().__init__(parent, choices=[etiqueta for _valor, etiqueta
                                          in opciones], **kwargs)

    def SetValue(self, valor) -> None:
        if not self._valores:
            self.SetSelection(wx.NOT_FOUND)
            return
        try:
            indice = self._valores.index(self._normalizar(valor))
        except ValueError:
            indice = 0
        self.SetSelection(indice)

    def GetValue(self):
        indice = self.GetSelection()
        if 0 <= indice < len(self._valores):
            return self._valores[indice]
        return self._valores[0] if self._valores else None

    def fijar_opciones(self, opciones) -> None:
        """Cambia claves y textos juntos y conserva la elección si sigue."""
        actual = self.GetValue()
        opciones = tuple(opciones or ())
        self._valores = tuple(valor for valor, _etiqueta in opciones)
        llenar_lista(self, [etiqueta for _valor, etiqueta in opciones])
        if actual is None:
            self.SetSelection(0 if self._valores else wx.NOT_FOUND)
        else:
            self.SetValue(actual)


# Ancho al que se parten las notas de cada página. Con 560 desbordaban el área
# visible (unos 490 px) y no hay desplazamiento horizontal.
ANCHO_NOTA = 450


def crear_panel(parent, name):
    # Página desplazable (solo vertical): la de Atajos mide más de 1200 px
    # y en un wx.Panel fijo dos tercios de sus botones quedaban fuera del
    # alcance del ratón. El foco (Tab) desplaza solo hasta el control.
    p = wx.ScrolledWindow(parent, name=name, style=wx.TAB_TRAVERSAL | wx.VSCROLL)
    p.SetScrollRate(0, 20)
    p.SetBackgroundColour(_T.bg)
    p.SetForegroundColour(_T.text)
    from guyrapu.ui import filas_ajuste
    filas_ajuste.declarar(p)
    return p


def fila_label(p, texto):
    lbl = wx.StaticText(p, label=texto)
    lbl.SetForegroundColour(_T.text)
    return lbl


def armar_dialogo(dialogo, panel, sizer):
    """Pone el sizer de la página en su panel y el panel en el diálogo."""
    panel.SetSizer(sizer)
    marco = wx.BoxSizer(wx.VERTICAL)
    marco.Add(panel, 1, wx.EXPAND)
    dialogo.SetSizer(marco)


def poner_titulo(panel, titulo):
    """Pone arriba de la página su título, con 16 debajo del contenido."""
    etiqueta = wx.StaticText(panel, label=titulo, name=titulo)
    etiqueta._titulo_pagina = True
    etiqueta._fuente_titulo = letra.fuente(24, True)
    sizer = panel.GetSizer()
    if sizer is None:
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)
    sizer.Insert(0, etiqueta, 0, wx.LEFT | wx.RIGHT, formulario.MARGEN)
    sizer.InsertSpacer(0, formulario.ENTRE_CASILLAS)
    return panel


def fila_botones(botones, borde=6):
    fila = wx.WrapSizer(wx.HORIZONTAL, flags=0)
    for boton in botones:
        fila.Add(boton, 0, wx.RIGHT, borde)
    return fila


def fila_horizontal(controles, borde=4):
    fila = wx.BoxSizer(wx.HORIZONTAL)
    for control in controles:
        fila.Add(control, 0, wx.ALL, borde)
    return fila


def _ventanas_de(sizer):
    for hijo in sizer.GetChildren():
        ventana = hijo.GetWindow()
        if ventana is not None:
            yield ventana
        elif hijo.GetSizer() is not None:
            yield from _ventanas_de(hijo.GetSizer())


def mostrar_fila(fila, visible, foco):
    ventanas = list(getattr(fila, "_ventanas_filas_ajuste", ()))
    if not ventanas:
        ventanas = list(_ventanas_de(fila))
    paneles = set()
    for ventana in ventanas:
        if not visible and ventana.HasFocus():
            foco.SetFocus()
        ventana.Show(visible)
        fila.Show(ventana, visible)
        paneles.add(ventana.GetParent())
    fila.Layout()
    from guyrapu.ui import filas_ajuste
    for panel in paneles:
        filas_ajuste.actualizar(panel)


def mostrar_control(control, visible, foco):
    if not visible and control.HasFocus():
        foco.SetFocus()
    control.Show(visible)
    sizer = control.GetContainingSizer()
    if sizer is not None:
        sizer.Show(control, visible, recursive=True)
    marco = getattr(control, "_marco_sizer", None)
    exterior = getattr(control, "_marco_exterior", None)
    if marco is not None and exterior is not None:
        exterior.Show(marco, visible)
    control.GetParent().Layout()


class CampoEstado(wx.TextCtrl):
    """Cuadro de solo lectura para el estado, con su primera línea en negrita."""

    def __init__(self, padre, nombre, lineas=6):
        super().__init__(
            padre, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            name=nombre)
        self.SetMinSize((-1, lineas * self.GetCharHeight() + 8))

    def mostrar(self, estado):
        texto = "\n".join((estado.titular, *estado.lineas))
        self.SetValue(texto)
        color = tema._T.red if estado.tono == "aviso" else tema._T.primary
        self.SetStyle(0, len(texto), self._atributo(None))
        self.SetStyle(0, len(estado.titular), self._atributo(color, True))

    def _atributo(self, color, negrita=False):
        atributo = wx.TextAttr()
        atributo.SetFont(self.GetFont().Bold() if negrita else self.GetFont())
        if color is not None and not tema.ALTO_CONTRASTE:
            atributo.SetTextColour(color)
        return atributo


def boton(panel, etiqueta, nombre, identificador=wx.ID_ANY):
    return wx.Button(panel, identificador, etiqueta, name=nombre)


def opciones_con_elegida(automatico, elegida, encontradas) -> list:
    """El desplegable con la elegida conservada y las halladas sin repetir."""
    opciones = [automatico]
    for fuente in (elegida, *(encontradas or ())):
        if fuente and fuente not in opciones:
            opciones.append(fuente)
    return opciones


def _ancho_categorias(libro, lista):
    textos = [libro.GetPageText(i) for i in range(libro.GetPageCount())]
    if not textos:
        return 0
    medidos = [lista.GetTextExtent(t)[0] for t in textos]
    return max(medidos) + wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X) + 28


def ajustar_ancho_categorias(libro, lista):
    """La lista muestra el nombre más largo entero, medido con el texto real."""
    try:
        ancho = _ancho_categorias(libro, lista)
        if ancho:
            lista.SetColumnWidth(0, ancho)
            lista.SetMinSize((ancho, lista.GetMinSize().height))
    except Exception as exc:
        logger.debug("ancho de las categorías: %s", exc)


def alto_minimo_de_preferencias(dialogo) -> int:
    """Alto para que entre la página elegida, sin pasar del área de trabajo."""
    panel = dialogo.FindWindowByName("PanelPreferencias")
    if panel is not None:
        panel.SetSize(dialogo.GetClientSize())
        dialogo.Layout()
        panel.Layout()
    alto = 480
    seleccion = dialogo.nb.GetSelection()
    if 0 <= seleccion < dialogo.nb.GetPageCount():
        pagina = dialogo.nb.GetPage(seleccion)
        if dialogo._libro_perezoso.construida(seleccion):
            pagina = dialogo._libro_perezoso._paneles[seleccion]
        sizer = pagina.GetSizer()
        if sizer is not None:
            visible = pagina.GetClientSize().height
            necesario = sizer.GetMinSize().height
            if necesario > visible > 0:
                alto = max(alto, dialogo.GetSize().height
                           + necesario - visible)
    return min(alto, wx.Display(dialogo).GetClientArea().height)
