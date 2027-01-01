# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Diálogo de historial de directos y vídeos vistos (accesible).

Dos pestañas —YouTube y TikTok— con lo que se ha ido viendo. Enter (o el botón
Conectar) vuelve a ese directo/vídeo; Suprimir (o Eliminar) borra la entrada. La
reconexión la hace la ventana principal vía el callback `on_conectar(url)`.
"""

from __future__ import annotations

from guyrapu.core import diagnostico
import wx

from guyrapu.core import historial
from guyrapu.core.idioma import N_, _
from guyrapu.ui.accesibilidad import (
    anunciar, enlazar_anuncio_de_pestana, nombre_accesible)
from guyrapu.ui import (
    ayuda_manual, boton_motivo, fila_historial, formulario, paleta,
    recordar_lugar, tema)
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.skin import filas, letra, vacio
from guyrapu.ui.tema import _T, _pintar

logger = diagnostico.obtener_logger(__name__)

_PLATAFORMAS = [("YouTube", "youtube"), ("TikTok", "tiktok")]

# Traductores: fila sin entradas en una pestaña; {plataforma} es YouTube o TikTok.
VACIO = N_(
    "No hay entradas de {plataforma}. Aquí aparecen los directos y vídeos de "
    "{plataforma} que hayas visto. Conecta un directo o abre un vídeo para verlos "
    "aquí.")


class HistorialDialog(wx.Dialog):

    def __init__(self, parent, ruta, on_conectar):
        super().__init__(
            parent, title=_("Historial de directos"), size=(760, 540),
            style=(wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
                   | wx.MAXIMIZE_BOX),
            name="DialogoHistorial")
        area = wx.Display().GetClientArea()
        self.SetMinSize((min(760, area.width), min(540, area.height)))
        self._ruta = ruta
        self._on_conectar = on_conectar
        self._lista = historial.cargar(ruta)
        self._ancho_nota = None
        self._build_ui()
        self.Bind(wx.EVT_SIZE, self._al_redimensionar)
        ayuda_manual.enlazar(self, "descargas")
        self._ajustar_nota()
        paleta.pintar_ventana(self)
        self._ancho_nota = None
        self._ajustar_nota()
        recordar_lugar.poner(self, "historial", self.Centre)
        wx.CallAfter(self._listas["youtube"].SetFocus)

    def _build_ui(self):
        panel = wx.Panel(self, name="PanelHistorial")
        vs = wx.BoxSizer(wx.VERTICAL)

        self._nota_texto = _(
            "Un directo de YouTube terminado no se vuelve a abrir. Uno de "
            "TikTok, solo si la cuenta está en directo.")
        self._nota = wx.StaticText(
            panel, name="NotaHistorial", label=self._nota_texto)
        _pintar(self._nota, fg=_T.dim)
        vs.Add(self._nota, 0,
               wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, formulario.MARGEN)

        self.nb = wx.Notebook(panel, name="PestanasHistorial")
        self._listas: dict[str, wx.ListBox] = {}
        self._piezas: dict[str, ListaConAcciones] = {}
        for titulo, plat in _PLATAFORMAS:
            self._listas[plat] = self._crear_pagina(titulo, plat)
        enlazar_anuncio_de_pestana(self.nb)
        vs.Add(self.nb, 1, wx.EXPAND | wx.ALL, formulario.BORDE_NOTEBOOK)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_conectar = wx.Button(panel, label=_("&Conectar"), name="ConectarHistorial")
        self.btn_quitar   = wx.Button(panel, label=_("E&liminar"), name="QuitarHistorial")
        self.btn_cerrar   = wx.Button(panel, wx.ID_CANCEL, _("C&errar"), name="CerrarHistorial")
        row.Add(self.btn_quitar, 0, wx.RIGHT, 6)
        row.AddStretchSpacer(1)
        row.Add(self.btn_conectar, 0)
        row.AddSpacer(formulario.ENTRE_BOTONES)
        row.Add(self.btn_cerrar, 0)
        vs.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM,
               formulario.MARGEN)

        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        self.SetSizer(marco)
        tema.boton_principal(self.btn_conectar)
        tema.boton_peligro(self.btn_quitar)
        self.btn_conectar.Bind(wx.EVT_BUTTON, lambda e: self._conectar())
        self.btn_quitar.Bind(wx.EVT_BUTTON, lambda e: self._quitar())

        self._poblar()

    def _al_redimensionar(self, evento):
        evento.Skip()
        self._ajustar_nota()

    def _ajustar_nota(self):
        self._nota.SetFont(letra.fuente(16))
        ancho = (self.GetClientSize().width
                 - 2 * self.FromDIP(formulario.MARGEN) - self.FromDIP(2))
        if ancho <= 0 or ancho == self._ancho_nota:
            return
        self._ancho_nota = ancho
        dc = wx.ClientDC(self._nota)
        dc.SetFont(self._nota.GetFont())
        self._nota.SetLabel(
            "\n".join(vacio.envolver(dc, self._nota_texto, ancho)))

    def _crear_pagina(self, titulo, plat):
        """La pestaña de una plataforma y su lista, ya enlazada."""
        pag = wx.Panel(self.nb, name=f"PagHistorial_{plat}")
        pvs = wx.BoxSizer(wx.VERTICAL)
        # Traductores: nombre accesible de la lista, con el de la plataforma.
        nombre = _("Historial de {plataforma}").format(plataforma=titulo)
        lb = wx.ListBox(pag, style=filas.estilo(), name=nombre)
        nombre_accesible(lb, nombre)
        filas.poner(lb, lambda indice, plat=plat: self._fila_historial(
            plat, indice), negrita=True)
        vacio = _(VACIO).format(plataforma=titulo)
        self._piezas[plat] = ListaConAcciones(lb, (
            Accion("conectar", _("&Conectar"), lambda: self._conectar(),
                   tecla="intro"),
            Accion("eliminar", _("E&liminar"), lambda: self._quitar(),
                   tecla="suprimir"),
        ), vacio)
        pvs.Add(lb, 1, wx.EXPAND | wx.TOP | wx.BOTTOM, 8)
        pag.SetSizer(pvs)
        self.nb.AddPage(pag, titulo)
        return lb

    # ── Datos ──────────────────────────────────────────────────────────────

    def _plat_actual(self) -> str:
        return _PLATAFORMAS[max(0, self.nb.GetSelection())][1]

    def _fila_historial(self, plat, indice):
        entradas = getattr(self, "_entradas", {}).get(plat, [])
        if not 0 <= indice < len(entradas):
            return None
        return fila_historial.entrada(entradas[indice])

    def _poblar(self, elegido=None):
        actual = self._plat_actual()
        self._entradas = {
            plat: historial.de_plataforma(self._lista, plat)
            for _titulo, plat in _PLATAFORMAS}
        for _titulo, plat in _PLATAFORMAS:
            entradas = self._entradas[plat]
            indice = None
            if plat == actual and elegido is not None:
                indice = min(elegido, len(entradas) - 1)
            self._piezas[plat].fijar(
                [historial.etiqueta(e) for e in entradas], indice)
        motivo = ("" if any(self._entradas.values())
                  else _(historial.MOTIVO_VACIO))
        boton_motivo.poner(self.btn_conectar, _("&Conectar"), motivo)
        boton_motivo.poner(self.btn_quitar, _("E&liminar"), motivo)

    def _motivo_sin_seleccion(self) -> str:
        if not any(self._entradas.values()):
            return f"{_(historial.MOTIVO_VACIO)}."
        return _("Sin selección")

    def _seleccionada(self):
        plat = self._plat_actual()
        i = self._piezas[plat].indice()
        if i is None:
            return None
        return self._entradas[plat][i]

    # ── Acciones ───────────────────────────────────────────────────────────

    def _conectar(self):
        e = self._seleccionada()
        if not e:
            anunciar(self._motivo_sin_seleccion())
            return
        url = e.get("url") or ""
        if not url:
            # Traductores: aviso al conectar con una entrada del historial que
            # no tiene enlace guardado.
            anunciar(_("Esta entrada no tiene enlace."))
            return
        self.EndModal(wx.ID_OK)
        if self._on_conectar:
            self._on_conectar(url)

    def _quitar(self):
        e = self._seleccionada()
        if not e:
            anunciar(self._motivo_sin_seleccion())
            return
        indice = self._piezas[self._plat_actual()].indice()
        self._lista = [x for x in self._lista if x is not e]
        historial.guardar(self._ruta, self._lista)
        anunciar(_("Entrada eliminada del historial"))
        self._poblar(indice)


def abrir_historial(parent, ruta, on_conectar) -> None:
    dlg = HistorialDialog(parent, ruta, on_conectar)
    try:
        dlg.ShowModal()
    finally:
        dlg.Destroy()
