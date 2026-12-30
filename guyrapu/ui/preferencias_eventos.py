# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Eventos del directo del diálogo de Preferencias.

Por composición, igual que `PaginaLectura`: recibe en el constructor lo que
necesita del diálogo (el dict de config y dos helpers como funciones) y
expone `construir(parent)`, que devuelve el panel. La página guarda en su
`guardar` el aviso elegido de cada evento; los demás controles salen de su
tabla. Los controles conservan nombre, rótulo, `name=` y orden; el diálogo
los reexporta como atributos propios para las pruebas y la tabla.
"""

from __future__ import annotations

import wx

from guyrapu.core.avisos_tiktok import EVENTOS, MODOS_EVENTO
from guyrapu.core import plataformas
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.lista_acciones import ListaConAcciones
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, armar_controles, opciones_de)
from guyrapu.ui.preferencias_comun import EleccionTexto, nombre_de_etiqueta
from guyrapu.ui.tema import _T, _pintar, _tc


_EVENTOS = {
    "superchat": N_("&Super Chats y regalos:"),
    "miembro": N_("Mem&bresías:"),
    "entrada": N_("&Entradas al directo:"),
    "me_gusta": N_("Me g&usta:"),
    "seguir": N_("Seguidores nue&vos:"),
    "compartir": N_("&Directo compartido:"),
    "cofre": N_("Co&fres:"),
    "encuesta": N_("Encues&tas:"),
    "meta": N_("&Metas:"),
    "batalla": N_("Batal&las:"),
    "comando": N_("Comandos del c&hat:"),
}

# Traductores: fila de la lista de eventos sin eventos que mostrar.
VACIO = N_(
    "No hay eventos. Aquí aparecen los avisos del directo con su modo. "
    "La app los carga al abrir Preferencias.")


# Filas de eventos de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_EVENTOS = (
    ControlDeclarado("", "", "", N_("Agrupación"), "titulo"),
    ControlDeclarado("chk_agrupar_entradas", "tiktok", "agrupar_entradas",
                     N_("Agrupar ent&radas"), "casilla"),
    ControlDeclarado(
        "sp_segundos_entradas", "tiktok", "segundos_entradas",
        N_("Agrupar entradas durante (segund&os):"), "contador",
        nombre=N_("Agrupar entradas durante, en segundos")),
    ControlDeclarado(
        "chk_primera_entrada_al_momento", plataformas.TIKTOK,
        "primera_entrada_al_momento",
        N_("Av&isar al momento la primera entrada"), "casilla"),
    ControlDeclarado("chk_agrupar_me_gusta", "tiktok", "agrupar_me_gusta",
                     N_("Agru&par me gusta"), "casilla"),
    ControlDeclarado(
        "sp_segundos_me_gusta", "tiktok", "segundos_me_gusta",
        N_("&Agrupar me gusta durante (segundos):"), "contador",
        nombre=N_("Agrupar me gusta durante, en segundos")),
    ControlDeclarado("", "", "", N_("Varias plataformas"), "titulo"),
    ControlDeclarado(
        "cho_sonido_plataformas", "lectura", "sonido_plataformas",
        N_("So&nido propio de cada plataforma:"), "desplegable",
        opciones=(("varios", N_("Solo con varios chats")),
                  ("siempre", N_("Siempre")),
                  ("nunca", N_("Nunca")))),
    ControlDeclarado(
        "chk_decir_plataforma", "lectura", "decir_plataforma",
        N_("Anunciar &qué plataforma tiene cada mensaje cuando hay varios "
           "chats"), "casilla"),
)

# Los controles que siguen en la tabla de opciones simples. Los avisos de los
# eventos salen de la lista y los guarda `guardar`.
OPCIONES_EVENTOS = opciones_de(CONTROLES_EVENTOS)


class PaginaEventos:
    """Página Eventos del directo: la lista de eventos y su aviso."""

    def __init__(self, config, fila_label, make_panel):
        self._config = config
        self._fila_label = fila_label
        self._make_panel = make_panel
        self._avisos = {}
        self._rotulos_modo = dict(MODOS_EVENTO)
        self._valores_modo = tuple(valor for valor, _rotulo in MODOS_EVENTO)

    def construir(self, parent):
        p = self._make_panel(parent, "PagEventos")
        contenido = wx.BoxSizer(wx.VERTICAL)
        self._cargar_avisos()
        self._crear_lista(p, contenido)
        self._crear_aviso(p, contenido)
        self._refrescar_filas()
        armar_controles(self, p, contenido, CONTROLES_EVENTOS)
        formulario.armar_pagina(p, contenido)
        self._ajustar_columnas()
        return p

    def _cargar_avisos(self):
        for clave, fabrica in EVENTOS:
            valor = self._config.get("evento_" + clave, fabrica)
            if valor not in self._valores_modo:
                valor = self._valores_modo[0]
            self._avisos[clave] = valor

    def _crear_lista(self, p, contenido):
        self.lista_eventos = wx.ListCtrl(
            p, style=wx.LC_REPORT | wx.LC_SINGLE_SEL, name=_("Eventos"))
        _pintar(self.lista_eventos, _T.field, _T.text)
        # Traductores: nombre accesible de la lista de eventos del directo.
        nombre_accesible(self.lista_eventos, _("Eventos"))
        # Traductores: columna con el nombre de cada evento del directo.
        self.lista_eventos.InsertColumn(0, _("Evento"))
        # Traductores: columna con el aviso elegido para cada evento.
        self.lista_eventos.InsertColumn(1, _("Aviso"))
        self.lista_eventos.Bind(wx.EVT_SIZE, self._al_tamanio_lista)
        self.lista_eventos.Bind(wx.EVT_LIST_ITEM_SELECTED,
                                self._al_elegir_evento)
        self._pieza = ListaConAcciones(
            self.lista_eventos, (), _(VACIO))
        contenido.Add(self.lista_eventos, 1, wx.EXPAND)

    def _crear_aviso(self, p, contenido):
        rotulo = self._fila_label(p, _("A&viso:"))
        self.cho_aviso = EleccionTexto(
            p, [(valor, _(rotulo)) for valor, rotulo in MODOS_EVENTO],
            name=_("Aviso"))
        _tc(self.cho_aviso)
        self.cho_aviso.Bind(wx.EVT_CHOICE, self._al_cambiar_aviso)
        self._fila_eleccion(contenido, rotulo, self.cho_aviso)

    def _refrescar_filas(self):
        filas = [
            (nombre_de_etiqueta(_(_EVENTOS[clave])),
             _(self._rotulos_modo[self._avisos[clave]]))
            for clave, _fabrica in EVENTOS]
        self._pieza.fijar(filas)
        self.cho_aviso.SetValue(self._avisos[EVENTOS[0][0]])
        self._fijar_alto_minimo()

    def _fijar_alto_minimo(self):
        """Deja la lista con la cabecera y cuatro filas de alto como mínimo."""
        if not self.lista_eventos.GetItemCount():
            return
        renglon = self.lista_eventos.GetItemRect(0)
        self.lista_eventos.SetMinSize(
            (-1, renglon.y + 4 * renglon.height))

    def _fila_eleccion(self, sizer, rotulo, control):
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.Add(rotulo, 0, wx.ALIGN_CENTER_VERTICAL)
        fila.Add(control, 1, wx.EXPAND | wx.LEFT,
                 formulario.ETIQUETA_A_CONTROL)
        formulario.agregar_bloque(sizer, fila)

    def _al_tamanio_lista(self, evento):
        self._ajustar_columnas()
        evento.Skip()

    def _ajustar_columnas(self):
        ancho = self.lista_eventos.GetClientSize().width
        if ancho <= 0:
            return
        textos = [self.lista_eventos.GetItemText(i, 0)
                  for i in range(self.lista_eventos.GetItemCount())]
        medido = max((self.lista_eventos.GetTextExtent(texto)[0]
                      for texto in textos), default=0)
        primera = min(medido + 2 * formulario.ENTRE_CASILLAS, ancho)
        self.lista_eventos.SetColumnWidth(0, primera)
        self.lista_eventos.SetColumnWidth(1, ancho - primera)

    def _al_elegir_evento(self, evento):
        indice = evento.GetIndex()
        if 0 <= indice < len(EVENTOS):
            clave = EVENTOS[indice][0]
            self.cho_aviso.SetValue(self._avisos[clave])
        evento.Skip()

    def _al_cambiar_aviso(self, evento):
        indice = self._pieza.indice()
        if indice is not None:
            clave = EVENTOS[indice][0]
            valor = self.cho_aviso.GetValue()
            self._avisos[clave] = valor
            self.lista_eventos.SetItem(
                indice, 1, _(self._rotulos_modo[valor]))
        evento.Skip()

    def guardar(self, fijar, memoria):
        for clave, _fabrica in EVENTOS:
            valor = self._avisos[clave]
            fijar("eventos", clave, valor)
            memoria["evento_" + clave] = valor
