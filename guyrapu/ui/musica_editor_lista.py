# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Editor de listas de música: el nombre, la lista y la carpeta.

Editar y crear comparten un solo cuadro. La lista que se edita va en
«Canciones de la lista», en su orden y sin casillas; la carpeta va en
«Todas las canciones», con una casilla marcada en las que ya están. Qué
canciones tiene la lista y en qué orden lo resuelve `ListaEnEdicion`, sin
wx, para poder comprobarlo solo.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.music import anuncios, listas, vista
from guyrapu.music.edicion_lista import ListaEnEdicion
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui import formulario, musica_menus, paleta, tecla_escape
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones

MAX_NOMBRE = 60
TITULO_NUEVA = N_("Nueva lista")
TITULO_EDITAR = N_("Editar lista")
TEXTO_NOMBRE_LARGO = N_("El nombre no puede tener más de 60 caracteres")
# Traductores: fila de «Canciones de la lista» sin temas.
TEXTO_LISTA_VACIA = N_(
    "La lista no tiene canciones. Aquí aparecen las canciones que guardes en "
    "ella. Marca las casillas de Todas las canciones para agregarlas.")
# Traductores: fila de «Todas las canciones» sin temas en la carpeta de música.
TEXTO_TODAS_VACIO = N_(
    "No hay canciones en la carpeta de música. Aquí aparecen los temas que "
    "puedes marcar para agregarlos a la lista. Elige una carpeta en "
    "Preferencias, categoría Música.")
# Traductores: fila sin coincidencias; {texto} es lo escrito en Buscar canciones.
TEXTO_TODAS_SIN_COINCIDENCIAS = N_(
    "Ninguna canción coincide con «{texto}». Aquí aparecen los temas de la "
    "carpeta que puedes agregar a la lista. Prueba con otro texto en Buscar "
    "canciones.")
ACCION_CANCELAR = "cancelar"

_TECLAS_EDITADA = {
    musica_menus.ACCION_REPRODUCIR: "intro",
    musica_menus.ACCION_QUITAR: "suprimir",
    musica_menus.ACCION_SUBIR: "alt+flecha_arriba",
    musica_menus.ACCION_BAJAR: "alt+flecha_abajo",
}


def validar_nombre(nombre):
    """El nombre limpio; levanta `ErrorListas` con el motivo si no sirve."""
    limpio = listas.validar_nombre(nombre)
    if len(limpio) > MAX_NOMBRE:
        raise listas.ErrorListas(_(TEXTO_NOMBRE_LARGO))
    return limpio


def accion_tecla(codigo, en_lista):
    """Qué hacer con la tecla, según su código y el foco.

    `en_lista` es "lista", "todas" o None. Escape cancela; las listas
    resuelven sus teclas en la pieza común. Fuera de las listas, Enter
    sigue su camino hacia Guardar.
    """
    if tecla_escape.es_escape(codigo):
        return ACCION_CANCELAR
    return None


class DialogoEditorLista(wx.Dialog):
    """El nombre de una lista, sus canciones y la carpeta con casillas."""

    def __init__(self, parent, nombre="", temas_carpeta=(), temas_lista=(),
                 reproducir=None):
        super().__init__(
            parent, title=_(TITULO_EDITAR if nombre else TITULO_NUEVA),
            name="EditorLista")
        self._reproducir = reproducir
        self._temas_carpeta = ListaEnEdicion(temas_carpeta).temas
        self._lista = ListaEnEdicion(temas_lista)
        self._visibles_todas = []
        self._actualizando_todas = False
        self._nombre = None
        self._crear_controles()
        if nombre:
            self.txt_nombre.SetValue(nombre)
        self._cargar_lista()
        self._aplicar_filtro()
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        self.lb_todas.Bind(wx.EVT_LIST_ITEM_CHECKED, self._al_marcar)
        self.lb_todas.Bind(wx.EVT_LIST_ITEM_UNCHECKED, self._al_desmarcar)
        self.Centre()
        paleta.pintar_ventana(self)
        (self.lb_lista if nombre else self.txt_nombre).SetFocus()

    def _crear_controles(self):
        self._panel = panel = wx.Panel(self, name="PanelEditorLista")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._agregar_nombre(panel, vs)
        self._agregar_lista(panel, vs)
        self._agregar_buscar(panel, vs)
        self._agregar_todas(panel, vs)
        formulario.agregar_pie(vs, self._crear_botones(panel))
        formulario.ajustar_tamano(self, panel, vs)
        self.txt_buscar.Bind(wx.EVT_TEXT, lambda _evento: self._aplicar_filtro())

    def _agregar_nombre(self, panel, vs):
        rotulo = wx.StaticText(panel, label=_("&Nombre:"))
        self.txt_nombre = self._campo(
            panel, _("Nombre de la lista"), MAX_NOMBRE)
        formulario.agregar_fila(vs, rotulo, self.txt_nombre)

    def _agregar_lista(self, panel, vs):
        rotulo = wx.StaticText(panel, label=_("&Canciones de la lista:"))
        self.lb_lista = self._lista_ctrl(
            panel, _("Canciones de la lista"), 120)
        self._lista_acciones = ListaConAcciones(
            self.lb_lista, self._acciones_lista(), _(TEXTO_LISTA_VACIA))
        formulario.agregar_fila(vs, rotulo, self.lb_lista)

    def _acciones_lista(self):
        """Las entradas del menú de la lista propia, con su tecla."""
        manejadores = {
            musica_menus.ACCION_REPRODUCIR:
                lambda: self._reproducir_en("lista"),
            musica_menus.ACCION_QUITAR: self._quitar_actual,
            musica_menus.ACCION_SUBIR: lambda: self._mover_actual(-1),
            musica_menus.ACCION_BAJAR: lambda: self._mover_actual(1),
        }
        return tuple(
            Accion(clave, _(etiqueta), manejadores[clave],
                   tecla=_TECLAS_EDITADA[clave])
            for etiqueta, clave in musica_menus.entradas_lista_editada())

    def _agregar_buscar(self, panel, vs):
        rotulo = wx.StaticText(panel, label=_("&Buscar:"))
        self.txt_buscar = self._campo(panel, _("Buscar canciones"))
        formulario.agregar_fila(vs, rotulo, self.txt_buscar)

    def _agregar_todas(self, panel, vs):
        rotulo = wx.StaticText(panel, label=_("&Todas las canciones:"))
        self.lb_todas = self._lista_ctrl(
            panel, _("Todas las canciones"), 180)
        self.lb_todas.EnableCheckBoxes(True)
        self._todas_acciones = ListaConAcciones(
            self.lb_todas, self._acciones_todas(), _(TEXTO_TODAS_VACIO))
        formulario.agregar_fila(vs, rotulo, self.lb_todas)

    def _acciones_todas(self):
        """Las entradas del menú de «Todas las canciones», con su tecla."""
        etiquetas = {clave: _(etiqueta)
                     for etiqueta, clave in musica_menus.entradas_todas()}
        return (
            Accion(musica_menus.ACCION_REPRODUCIR,
                   etiquetas[musica_menus.ACCION_REPRODUCIR],
                   lambda: self._reproducir_en("todas"), tecla="intro"),
            Accion(musica_menus.ACCION_AGREGAR_A_LISTA,
                   etiquetas[musica_menus.ACCION_AGREGAR_A_LISTA],
                   lambda: self._cambiar_elegida(True),
                   motivo_indices=lambda indices: self._motivo(indices, True),
                   de_la_fila=True),
            Accion(musica_menus.ACCION_QUITAR_DE_LISTA,
                   etiquetas[musica_menus.ACCION_QUITAR_DE_LISTA],
                   lambda: self._cambiar_elegida(False), tecla="suprimir",
                   motivo_indices=lambda indices: self._motivo(indices, False),
                   de_la_fila=True),
            Accion(musica_menus.ACCION_AGREGAR_TODAS_A_LISTA,
                   etiquetas[musica_menus.ACCION_AGREGAR_TODAS_A_LISTA],
                   self._agregar_todas_a_la_lista, necesita_elemento=False,
                   motivo=self._motivo_agregar_todas),
        )

    def _lista_ctrl(self, panel, nombre, alto):
        lista = wx.ListCtrl(
            panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL, name=nombre)
        nombre_accesible(lista, nombre)
        lista.InsertColumn(0, _("Canción"), width=420)
        lista.SetMinSize((460, alto))
        return lista

    def _campo(self, panel, nombre, largo=None):
        campo = wx.TextCtrl(panel, name=nombre)
        if largo is not None:
            campo.SetMaxLength(largo)
        nombre_accesible(campo, nombre)
        return campo

    def _crear_botones(self, panel):
        self.btn_guardar = wx.Button(panel, wx.ID_OK, _("&Guardar"),
                                       name=_("Guardar"))
        self.btn_cancelar = wx.Button(panel, wx.ID_CANCEL, _("Cance&lar"),
                                       name=_("Cancelar"))
        self.btn_guardar.SetDefault()
        self.btn_guardar.Bind(wx.EVT_BUTTON, self._guardar)
        self.btn_cancelar.Bind(
            wx.EVT_BUTTON, lambda _evento: self.EndModal(wx.ID_CANCEL))
        return [self.btn_guardar, self.btn_cancelar]

    def _cargar_lista(self):
        self._lista_acciones.fijar(
            [vista.fila_tema(tema) for tema in self._lista.temas])

    def _aplicar_filtro(self):
        texto = self.txt_buscar.GetValue()
        self._visibles_todas = list(vista.filtrar_lista(
            self._temas_carpeta, texto))
        vacio = (_(TEXTO_TODAS_SIN_COINCIDENCIAS).format(texto=texto)
                 if texto else _(TEXTO_TODAS_VACIO))
        self._actualizando_todas = True
        try:
            self._todas_acciones.fijar(
                [vista.fila_tema(tema) for tema in self._visibles_todas],
                vacio=vacio,
                marcadas=[indice for indice, tema
                          in enumerate(self._visibles_todas)
                          if self._lista.contiene(tema)])
        finally:
            self._actualizando_todas = False

    def _tema_todas(self, indice):
        if 0 <= indice < len(self._visibles_todas):
            return self._visibles_todas[indice]
        return None

    def _al_marcar(self, evento):
        if self._actualizando_todas:
            return
        tema = self._tema_todas(evento.GetIndex())
        if tema is not None and self._lista.agregar(tema):
            self._cargar_lista()
            self._anunciar_agregado(tema)

    def _al_desmarcar(self, evento):
        if self._actualizando_todas:
            return
        tema = self._tema_todas(evento.GetIndex())
        if tema is not None and self._lista.quitar(tema) is not None:
            self._cargar_lista()
            self._anunciar_quitado(tema)

    def _anunciar_agregado(self, tema):
        total = len(self._lista.temas)
        # Traductores: {nombre} es la canción y {n} cuántas hay en total.
        texto = ngettext(
            "Agregada a la lista: {nombre}. {n} canción en total",
            "Agregada a la lista: {nombre}. {n} canciones en total", total)
        anunciar(texto.format(
            nombre=anuncios.nombre_tema(tema, False), n=total))

    def _anunciar_quitado(self, tema):
        total = len(self._lista.temas)
        # Traductores: {nombre} es la canción y {n} cuántas quedan.
        texto = ngettext(
            "Eliminada de la lista: {nombre}. Queda {n} canción",
            "Eliminada de la lista: {nombre}. Quedan {n} canciones", total)
        anunciar(texto.format(
            nombre=anuncios.nombre_tema(tema, False), n=total))

    def _cambiar_elegida(self, marcada):
        indice = self._todas_acciones.indice()
        if indice is not None:
            self.lb_todas.CheckItem(indice, marcada)

    def _motivo(self, indices, en_lista):
        tema = self._tema_todas(indices[0]) if indices else None
        if tema is None or self._lista.contiene(tema) != en_lista:
            return ""
        return _("Ya está en la lista") if en_lista else _("No está en la lista")

    def _motivo_agregar_todas(self):
        if self._visibles_todas and all(
                self._lista.contiene(tema) for tema in self._visibles_todas):
            return _("Ya están todas en la lista")
        return ""

    def _agregar_todas_a_la_lista(self):
        if self._todas_acciones.vacia():
            self._todas_acciones.sin_elemento()
            return
        agregadas = self._lista.agregar_varias(self._visibles_todas)
        self._cargar_lista()
        for tema in self._visibles_todas:
            self._marcar_en_todas(tema, True)
        total = len(self._lista.temas)
        # Traductores: {n} es cuántas se agregaron y {total} las que hay.
        cuantas = ngettext(
            "{n} canción agregada a la lista",
            "{n} canciones agregadas a la lista", agregadas)
        en_total = ngettext(
            "{total} canción en total", "{total} canciones en total", total)
        anunciar(cuantas.format(n=agregadas) + ". "
                 + en_total.format(total=total))

    def _en_que_lista(self):
        foco = wx.Window.FindFocus()
        if foco is self.lb_lista:
            return "lista"
        if foco is self.lb_todas:
            return "todas"
        return None

    def _tema_de(self, en_lista):
        if en_lista == "lista":
            indice = self._lista_acciones.indice()
            if indice is not None:
                return self._lista.temas[indice]
        elif en_lista == "todas":
            indice = self._todas_acciones.indice()
            if indice is not None:
                return self._tema_todas(indice)
        return None

    def _reproducir_en(self, en_lista):
        if self._reproducir is None:
            return
        tema = self._tema_de(en_lista)
        if tema is not None:
            self._reproducir(tema)

    def _quitar_actual(self):
        indice = self._lista_acciones.indice()
        if indice is None:
            return
        tema = self._lista.quitar_en(indice)
        if tema is None:
            return
        self._cargar_lista()
        self._marcar_en_todas(tema, False)
        self._enfocar_tras_quitar(indice)
        self._anunciar_quitado(tema)

    def _marcar_en_todas(self, tema, marcada):
        for indice, candidato in enumerate(self._visibles_todas):
            if candidato.origen == tema.origen:
                self._actualizando_todas = True
                try:
                    self.lb_todas.CheckItem(indice, marcada)
                finally:
                    self._actualizando_todas = False
                return

    def _enfocar_tras_quitar(self, indice):
        self.lb_lista.SetFocus()
        total = self.lb_lista.GetItemCount()
        if total:
            nuevo = min(indice, total - 1)
            self.lb_lista.Focus(nuevo)
            self.lb_lista.Select(nuevo)

    def _mover_actual(self, paso):
        indice = self._lista_acciones.indice()
        if indice is None:
            return
        nuevo = self._lista.mover(indice, paso)
        self._cargar_lista()
        self.lb_lista.SetFocus()
        self.lb_lista.Focus(nuevo)
        self.lb_lista.Select(nuevo)
        total = len(self._lista.temas)
        anunciar(anuncios.aviso_tema_movido(nuevo + 1, total).texto)

    def _guardar(self, _evento=None):
        try:
            self._nombre = validar_nombre(self.txt_nombre.GetValue())
        except listas.ErrorListas as exc:
            anunciar(str(exc))
            self.txt_nombre.SetFocus()
            self.txt_nombre.SelectAll()
            return
        self.EndModal(wx.ID_OK)

    def datos(self):
        """El nombre limpio y las canciones, en el orden de la lista."""
        if self._nombre is None:
            self._nombre = validar_nombre(self.txt_nombre.GetValue())
        return self._nombre, self._lista.temas

    def _tecla(self, evento):
        accion = accion_tecla(evento.GetKeyCode(), self._en_que_lista())
        if accion == ACCION_CANCELAR:
            self.EndModal(wx.ID_CANCEL)
            return
        evento.Skip()


def pedir_lista(parent, nombre="", temas_carpeta=(), temas_lista=(),
                reproducir=None):
    """Abre el editor y devuelve (nombre, temas), o None si se cancela."""
    with DialogoEditorLista(
            parent, nombre, temas_carpeta, temas_lista,
            reproducir=reproducir) as dialogo:
        if dialogo.ShowModal() != wx.ID_OK:
            return None
        return dialogo.datos()
