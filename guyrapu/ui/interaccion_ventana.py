# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana Interacción: mensajes, comandos, encuestas, preguntas,
disparadores, medios, estilos y palabras bloqueadas.

Una sola ventana con una lista de páginas, como Preferencias. La página se
elige por su identificador y se recuerda al cerrar.
"""

from __future__ import annotations

from functools import partial

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.interaction import conversion_disparadores
from guyrapu.ui import (ayuda_manual, ensayo_ventana, formulario, paleta,
                        recordar_lugar, tecla_escape)
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.comandos_ventana import PanelComandos
from guyrapu.ui.disparadores_ventana import PanelDisparadores
from guyrapu.ui.encuestas_ventana import PanelEncuestas
from guyrapu.ui.estilos_ventana import PanelEstilos
from guyrapu.ui.libro_perezoso import LibroPerezoso
from guyrapu.ui.medios_ventana import PanelMedios
from guyrapu.ui.metas_ventana import PanelMetas
from guyrapu.ui.mensajes_automaticos_ventana import PanelMensajesAutomaticos
from guyrapu.ui.palabras_bloqueadas_ventana import PanelPalabrasBloqueadas
from guyrapu.ui.preferencias_comun import ajustar_ancho_categorias
from guyrapu.ui.preguntas_ventana import PanelPreguntas
from guyrapu.ui.skin.columna import PieDeColumna

PAGINAS = (
    ("comandos", N_("Comandos")),
    ("disparadores", N_("Alertas")),
    ("mensajes", N_("Mensajes automáticos")),
    ("encuestas", N_("Encuestas")),
    ("preguntas", N_("Preguntas")),
    ("metas", N_("Metas")),
    ("medios", N_("Medios")),
    ("estilos", N_("Estilos")),
    ("palabras", N_("Palabras bloqueadas")),
)

ICONOS_PAGINAS = {
    "comandos": "terminal-window",
    "disparadores": "bell-ringing",
    "mensajes": "chat-centered-dots",
    "encuestas": "chart-bar",
    "preguntas": "question",
    "metas": "target",
    "medios": "image",
    "estilos": "palette",
    "palabras": "prohibit",
}


def _indice_de(pagina):
    return next((indice for indice, (clave, _etiqueta) in enumerate(PAGINAS)
                 if clave == pagina), None)


class VentanaInteraccion(wx.Dialog):
    """Las páginas de interacción con una lista para elegirlas."""

    def __init__(self, padre, pagina=None, perezosa=False):
        conversion_disparadores.convertir_en_disco()
        super().__init__(
            padre, title=_("Interacción"), name=_("Interacción"),
            size=(936, 640),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        vs = wx.BoxSizer(wx.VERTICAL)
        self.libro = wx.Listbook(self, name=_("Interacción"))
        self.lista_paginas = self.libro.GetListView()
        nombre_accesible(self.lista_paginas, _("Páginas de interacción"))
        self.libro._iconos_categorias = {
            _(etiqueta): ICONOS_PAGINAS[clave]
            for clave, etiqueta in PAGINAS}
        self._paginas = {}
        inicial = self._pagina_inicial(padre, pagina)
        self._libro_perezoso = LibroPerezoso(
            self.libro, self._entradas(padre), perezosa, inicial)
        ajustar_ancho_categorias(self.libro, self.lista_paginas)
        vs.Add(self.libro, 1, wx.EXPAND)
        self.btn_probar = wx.Button(
            self, label=_("Probar sin direc&to"), name=_("Probar sin directo"))
        self.btn_probar.Bind(wx.EVT_BUTTON, self._al_probar)
        self.btn_ayuda = wx.Button(
            self, label=_("A&yuda"), name=_("Ayuda"))
        self.btn_ayuda.Bind(wx.EVT_BUTTON, self._al_ayuda)
        self.btn_cerrar = wx.Button(
            self, wx.ID_CANCEL, _("&Cerrar"), name=_("Cerrar"))
        self.btn_cerrar.Bind(wx.EVT_BUTTON, self._al_cerrar)
        pie = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_pie(
            pie, [self.btn_cerrar],
            aparte=[self.btn_probar, self.btn_ayuda], igualar=False)
        abajo = wx.BoxSizer(wx.HORIZONTAL)
        abajo.Add(PieDeColumna(self, self.lista_paginas), 0, wx.EXPAND)
        abajo.AddSpacer(self.FromDIP(formulario.MARGEN))
        abajo.Add(pie, 1, wx.EXPAND | wx.RIGHT | wx.BOTTOM,
                  formulario.MARGEN)
        vs.Add(abajo, 0, wx.EXPAND)
        self.SetSizer(vs)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.Bind(wx.EVT_CLOSE, self._al_cerrar)
        paleta.pintar_ventana(self)
        recordar_lugar.poner(self, "interaccion", self.Centre)
        self._paginas[self.pagina_actual()].lista.SetFocus()

    def _entradas(self, padre):
        fabricas = {
            "mensajes": partial(
                PanelMensajesAutomaticos, principal=padre),
            "comandos": PanelComandos,
            "encuestas": PanelEncuestas,
            "preguntas": partial(PanelPreguntas, frame=padre),
            "disparadores": PanelDisparadores,
            "metas": PanelMetas,
            "medios": PanelMedios,
            "estilos": PanelEstilos,
            "palabras": PanelPalabrasBloqueadas,
        }
        return [(_(etiqueta), self._envolver(clave, fabricas[clave]))
                for clave, etiqueta in PAGINAS]

    def _envolver(self, clave, fabrica):
        def armar(contenedor):
            panel = fabrica(contenedor)
            self._paginas[clave] = panel
            return panel
        return armar

    def _pagina_inicial(self, padre, pagina):
        indice = _indice_de(pagina)
        if indice is None:
            indice = _indice_de(padre._config.get("interaccion_pagina"))
        return indice if indice is not None else 0

    def pagina_actual(self) -> str:
        """El identificador de la página a la vista."""
        return PAGINAS[self.libro.GetSelection()][0]

    def recargar(self, claves):
        """Vuelve a leer del disco las páginas ya construidas de la lista."""
        for clave in claves:
            pagina = self._paginas.get(clave)
            if pagina is not None:
                pagina.recargar()

    def _al_tecla(self, evento):
        if ayuda_manual.atender_f1(self, evento, self.pagina_actual()):
            return
        medios = self._paginas.get("medios")
        if (tecla_escape.es_escape(evento.GetKeyCode())
                and medios is not None and medios.detener_escucha()):
            return
        tecla_escape.cancelar_si_escape(self, evento)

    def _al_probar(self, _evento):
        ensayo_ventana.abrir(self.GetParent())

    def _al_ayuda(self, _evento):
        ayuda_manual.abrir(self, self.pagina_actual())

    def _al_cerrar(self, _evento):
        medios = self._paginas.get("medios")
        if medios is not None:
            medios.soltar()
        self.EndModal(wx.ID_CANCEL)
