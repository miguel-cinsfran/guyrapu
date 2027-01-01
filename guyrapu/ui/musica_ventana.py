# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana única de música: Colecciones, Cola y acciones con foco.

Las Colecciones eligen lo que muestra la lista de temas: «Biblioteca» es
la carpeta y debajo va una fila por lista propia. La Cola se muestra y se
oculta con un botón y es lo único que suena. Cada tecla actúa sobre la
lista que tiene el foco y cada operación la hace `ControlMusica`, que es
quien anuncia.
"""

from __future__ import annotations

from types import SimpleNamespace

import wx

from guyrapu.capture import redaccion
from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.music import anuncios, vista
from guyrapu.ui import (ayuda_manual, botonera, formulario, menu_lista,
                        musica_filtros, musica_regiones, musica_teclas,
                        tecla_escape, temporizador)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.banda_musica import BandaMusica
from guyrapu.ui.busqueda_teclado import instalar_busqueda_tipo
from guyrapu.ui.lista_ctrl import ListaCtrlComoListBox
from guyrapu.ui import paleta
from guyrapu.ui.skin import letra, listas
from guyrapu.ui.musica_colecciones import (
    MOTIVO_CARGANDO, TEXTO_CARGANDO, ColeccionesVentanaMusica)
from guyrapu.ui.musica_ventana_acciones import AccionesVentanaMusica
from guyrapu.ui.musica_ventana_igualando import IgualandoVentanaMusica

logger = diagnostico.obtener_logger(__name__)
# Traductores: título de la ventana de música; una sola palabra.
TITULO = N_("Música")


class VentanaMusica(ColeccionesVentanaMusica, AccionesVentanaMusica,
                     IgualandoVentanaMusica, wx.Dialog):

    def __init__(self, parent, control, abrir_listas=False):
        super().__init__(None, title=_(TITULO), size=(960, 700),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.MINIMIZE_BOX
                         | wx.RESIZE_BORDER | wx.MAXIMIZE_BOX,
                         name="VentanaMusica")
        area = wx.Display().GetClientArea()
        self.SetSize(min(self.FromDIP(960), area.width),
                     min(self.FromDIP(700), area.height))
        self._control = control
        self._abrir_listas = bool(abrir_listas)
        self._biblioteca = None
        self._fuente = None
        self._nombres_listas = []
        self._temas_fuente = ()
        self._temas_filtrados = ()
        self._generacion = 0
        self._examinando = False
        self._cargando = False
        self._primera_carga = True
        self._temporizador = None
        self._combos = control.combos_atajo() or {}
        self._crear_controles()
        self._fijar_alto_de_listas()
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla_atajo)
        self._inicio()
        paleta.pintar_ventana(self)
        self._ajustar_minimo()

    def _crear_controles(self):
        self._panel = panel = wx.Panel(self, name="PanelMusica")
        # Traductores: nombre accesible de la lista de colecciones; una palabra.
        self.lb_colecciones = self._lista(panel, _("Colecciones"), 190,
                                          colecciones=True)
        self.lb_colecciones.SetMinSize((220, 190))
        self._armar_colecciones()
        self.txt_buscar = self._campo(panel, _("Buscar en la música"))
        self.filtros = musica_filtros.FiltrosMusica(
            panel, *self._control.filtros_guardados(),
            al_cambiar=self._aplicar_filtro,
            programar_aviso=self._programar_aviso_coincidencias,
            recordar=self._control.recordar_filtros, avisar=anunciar)
        # Traductores: nombre accesible de la lista de canciones; una palabra.
        self.lb_temas = self._lista(panel, _("Canciones"), 190)
        self._armar_canciones()
        self.btn_cola = self._boton(
            panel, _("Mostrar c&ola"), _("Mostrar cola"))
        self.lb_cola = self._lista(panel, _("Cola de reproducción"), 160)
        self._armar_cola()
        self._crear_igualando(panel)
        self._crear_pie(panel)
        self.banda = BandaMusica(panel, self._control)
        self._disponer(panel)
        self._conectar()
        self._reload_colecciones()
        self._poner_cola(self._cola_guardada_visible())

    def _fijar_alto_de_listas(self):
        """Deja cuatro filas en Canciones y dos en la cola."""
        for lista, filas in ((self.lb_colecciones, 2), (self.lb_temas, 4), (self.lb_cola, 2)):
            lista.SetFont(letra.fuente(16))
            alto = filas * listas.alto_fila(lista) + 2 * lista.FromDIP(4)
            ancho = lista.GetMinSize().width
            lista.SetMinSize((ancho, alto))

    def _disponer(self, panel):
        arriba = wx.BoxSizer(wx.HORIZONTAL)
        izquierda = wx.BoxSizer(wx.VERTICAL)
        izquierda.Add(wx.StaticText(panel, label=_("Coleccione&s:")),
                      0, wx.BOTTOM, 8)
        izquierda.Add(self.lb_colecciones, 1, wx.EXPAND)
        derecha = wx.BoxSizer(wx.VERTICAL)
        fila_buscar = wx.BoxSizer(wx.HORIZONTAL)
        formulario.agregar_en_renglon(
            fila_buscar, wx.StaticText(panel, label=_("&Buscar:")),
            self.txt_buscar)
        fila_buscar.Add(self.filtros.btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT,
                        formulario.ENTRE_PARES_EN_RENGLON)
        derecha.Add(fila_buscar, 0, wx.EXPAND | wx.BOTTOM, 8)
        derecha.Add(self.filtros.sizer, 0, wx.EXPAND | wx.BOTTOM, 8)
        derecha.Add(wx.StaticText(panel, label=_("C&anciones:")), 0, wx.BOTTOM, 8)
        derecha.Add(self.lb_temas, 1, wx.EXPAND)
        arriba.Add(izquierda, 0, wx.EXPAND | wx.RIGHT, 8)
        arriba.Add(derecha, 1, wx.EXPAND)
        vs = wx.FlexGridSizer(cols=1, vgap=0, hgap=0)
        vs.Add(formulario.con_margen_lateral(arriba), 0,
               wx.EXPAND | wx.TOP, 12)
        vs.Add(formulario.con_margen_lateral(self.btn_cola, expandir=False),
               0, wx.TOP, 12)
        vs.Add(formulario.con_margen_lateral(self.lb_cola), 0,
               wx.EXPAND | wx.TOP, 12)
        vs.Add(formulario.con_margen_lateral(self._fila_igualando(panel)), 0,
               wx.EXPAND | wx.TOP, 12)
        vs.Add(formulario.con_margen_lateral(self._fila_pie(panel)), 0,
               wx.EXPAND | wx.TOP | wx.BOTTOM, 12)
        vs.Add(self.banda, 0, wx.EXPAND)
        vs.AddGrowableCol(0, 1)
        vs.AddGrowableRow(0, 3)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        self.SetSizer(marco)

    @staticmethod
    def _campo(panel, nombre):
        campo = wx.TextCtrl(panel, name=nombre)
        nombre_accesible(campo, nombre)
        return campo

    @staticmethod
    def _lista(panel, nombre, alto, colecciones=False):
        if colecciones:
            lista = wx.ListBox(
                panel, style=wx.LB_SINGLE | wx.LB_HSCROLL, name=nombre)
        else:
            lista = ListaCtrlComoListBox(panel, varias=True, name=nombre)
        nombre_accesible(lista, nombre)
        instalar_busqueda_tipo(
            lista,
            lambda: [lista.GetString(i) for i in range(lista.GetCount())])
        lista.SetMinSize((-1, alto))
        return lista

    @staticmethod
    def _boton(panel, etiqueta, nombre):
        boton = wx.Button(panel, wx.ID_ANY, etiqueta, name=nombre)
        return boton

    def _crear_pie(self, panel):
        """Los botones al pie, en orden de Tab."""
        # Traductores: abre el diálogo del enlace; segunda, su nombre accesible.
        self.btn_enlace = self._boton(panel, _("Abrir &enlace…"), _("Abrir enlace"))
        # Traductores: crea una lista nueva; segunda, su nombre accesible.
        self.btn_nueva = self._boton(panel, _("Nueva l&ista…"), _("Nueva lista"))
        self.btn_mas = self._armar_mas_acciones(panel)
        # Traductores: cierra la ventana; segunda, su nombre accesible.
        self.btn_cerrar = wx.Button(panel, wx.ID_CANCEL, _("&Cerrar"),
                                    name=_("Cerrar"))

    def _armar_mas_acciones(self, panel):
        acciones = self._acciones_del_menu()
        lista = SimpleNamespace(ejecutar=self._ejecutar_mas,
                                abrir_mas=self._abrir_mas)
        boton = botonera._crear_boton_mas(panel, lista, acciones)
        ancho = max(botonera.ANCHO_MINIMO,
                    boton.GetBestSize().width + boton.FromDIP(16))
        boton.SetMinSize((ancho, -1))
        return boton

    def _ejecutar_mas(self, clave):
        for accion in self._acciones_del_menu():
            if accion.clave == clave:
                accion.manejador()
                return

    def _abrir_mas(self, boton, claves):
        acciones = tuple(accion for accion in self._acciones_del_menu()
                         if accion.clave in claves)
        elegida = False

        def ejecutar(clave):
            nonlocal elegida
            elegida = True
            self._ejecutar_mas(clave)

        menu = menu_lista.construir_menu(
            acciones, {accion.clave: True for accion in acciones}, ejecutar)
        posicion = wx.Point(0, boton.GetSize().height)
        try:
            boton.PopupMenu(menu, posicion)
        finally:
            menu.Destroy()
        if not elegida:
            boton.SetFocus()

    def _conectar(self):
        self.txt_buscar.Bind(wx.EVT_TEXT, self._al_filtrar)
        self.txt_buscar.Bind(wx.EVT_KEY_DOWN, self._tecla_buscar)
        self.lb_colecciones.Bind(wx.EVT_LISTBOX, self._cambiar_coleccion)
        self.btn_cola.Bind(wx.EVT_BUTTON, lambda e: self._alternar_cola())
        self.btn_enlace.Bind(wx.EVT_BUTTON, lambda e: self._abrir_enlace())
        self.btn_nueva.Bind(wx.EVT_BUTTON, lambda e: self._nueva_lista())
        self.btn_cerrar.Bind(wx.EVT_BUTTON, lambda e: self._cerrar())

    def _ajustar_minimo(self):
        self._panel.Layout()
        self.banda.ajustar_textos()
        area = wx.Display().GetClientArea()
        self.SetMinSize((min(self.FromDIP(860), area.width),
                         min(self.FromDIP(700), area.height)))
        fila = listas.alto_fila(self.lb_temas)
        while (self.lb_temas.GetMinSize().height > fila
               and self._panel.GetSizer().CalcMin().height
               > self.GetClientSize().height):
            ancho, alto = self.lb_temas.GetMinSize()
            self.lb_temas.SetMinSize((ancho, alto - fila))
        self._panel.Layout()

    def _cola_guardada_visible(self):
        lee = getattr(self._control, "cola_visible", None)
        return bool(lee()) if callable(lee) else False

    def _poner_cola(self, visible):
        self.btn_cola.SetLabel(
            _("Ocultar c&ola") if visible else _("Mostrar c&ola"))
        nombre_accesible(
            self.btn_cola, _("Ocultar cola") if visible else _("Mostrar cola"))
        self.lb_cola.Show(visible)
        sizer = self._panel.GetSizer()
        if visible:
            sizer.AddGrowableRow(2, 1)
        elif sizer.IsRowGrowable(2):
            sizer.RemoveGrowableRow(2)

    def _alternar_cola(self):
        visible = not self.lb_cola.IsShown()
        self._poner_cola(visible)
        self._panel.Layout()
        try:
            self._control.recordar_cola_visible(visible)
        except Exception as exc:
            logger.debug("No se pudo recordar la Cola visible: %s", exc)
        if visible:
            self.lb_cola.SetFocus()
            anunciar(vista.texto_cola_visible(
                len(self._control.cola_actual() or ())))
        else:
            self.btn_cola.SetFocus()
            anunciar(_(vista.TEXTO_COLA_OCULTA))

    def _aplicar_filtro(self):
        if self._cargando or (self._fuente is None
                              and self._biblioteca is None):
            return
        texto = self.txt_buscar.GetValue()
        biblioteca = self._biblioteca if self._fuente is None else None
        self._temas_filtrados = vista.filtrar_fuente(
            self._temas_fuente, texto, biblioteca)
        self._temas_filtrados = self.filtros.aplicar(self._temas_filtrados)
        filas = vista.filas_temas(self._temas_filtrados)
        if not filas:
            self._canciones.fijar([])
            return
        anterior = self._canciones.indice()
        indice = vista.indice_seleccion_tras_refrescar(anterior, len(filas))
        self._canciones.poner_al_dia(
            [tema.origen for tema in self._temas_filtrados], filas,
            indice if indice >= 0 else None)

    def _cambiar_estado(self, texto):
        self._cargando = texto == _(TEXTO_CARGANDO)
        if texto == _(TEXTO_CARGANDO):
            self._temas_filtrados = ()
        self._canciones.fijar([], vacio=texto)
        self._rotular_carpeta()

    def _estado_listo(self):
        self._cargando = False
        self._rotular_carpeta()

    @property
    def cargando_carpeta(self):
        return self._cargando

    def _rotular_carpeta(self):
        motivo = _(MOTIVO_CARGANDO) if self._cargando else ""
        self.etiqueta_carpeta = redaccion.etiqueta_con_motivo(
            _("Cambiar car&peta…"), motivo)

    def _con_tema(self):
        if self._cargando:
            return None, -1
        indice = self._canciones.indice()
        if indice is None or indice >= len(self._temas_filtrados):
            return None, -1
        return self._temas_filtrados[indice], indice

    def _al_filtrar(self, evento):
        self._aplicar_filtro()
        self._cancelar_temporizador()
        self._temporizador = temporizador.una_vez(self, 700, self._avisar_coincidencias)
        evento.Skip()

    def _avisar_coincidencias(self, siempre=False):
        if self and (siempre or self.txt_buscar.GetValue().strip()):
            anunciar(vista.texto_coincidencias(len(self._temas_filtrados)))

    def _programar_aviso_coincidencias(self):
        self._cancelar_temporizador()
        self._temporizador = temporizador.una_vez(self, 700, self._avisar_coincidencias, True)

    def _cancelar_temporizador(self):
        if self._temporizador is not None:
            try:
                self._temporizador.Stop()
            except Exception as exc:
                logger.debug("No se pudo parar el aviso de coincidencias: %s",
                             exc)
            self._temporizador = None

    def _tecla_buscar(self, evento):
        codigo = evento.GetKeyCode()
        if tecla_escape.es_escape(codigo):
            if self.txt_buscar.GetValue():
                self.txt_buscar.ChangeValue("")
                self._aplicar_filtro()
                self._cancelar_temporizador()
                anunciar(_(anuncios.TEXTO_BUSQUEDA_BORRADA))
            else:
                self._cerrar()
            return
        if codigo == wx.WXK_DOWN:
            self.lb_temas.SetFocus()
            if self._canciones.indice() is None and self._temas_filtrados:
                self.lb_temas.SetSelection(0)
            return
        evento.Skip()

    def _tecla_atajo(self, evento):
        if ayuda_manual.atender_f1(self, evento, "musica"):
            return
        if self._tecla_region(evento):
            return
        if musica_teclas.manejar_atajo_de_tecla(
                self._control, self._combos, evento):
            self.refrescar_cola()
            return
        evento.Skip()

    def _tecla_region(self, evento):
        if evento.GetKeyCode() != wx.WXK_F6:
            return False
        mods = evento.GetModifiers()
        if mods & (wx.MOD_CONTROL | wx.MOD_ALT):
            return False
        self._mover_region(-1 if mods & wx.MOD_SHIFT else 1)
        return True

    def _mover_region(self, paso):
        zonas = musica_regiones.zonas_de(self)
        foco = wx.Window.FindFocus()
        visible = self.lb_cola.IsShown()
        actual = musica_regiones.zona_actual(zonas, foco)
        hueco = musica_regiones.hueco(zonas, foco, self._panel, visible)
        destino = musica_regiones.zona_siguiente(actual, paso, visible, hueco)
        musica_regiones.control_de(zonas, destino).SetFocus()
        if destino == musica_regiones.ZONA_REPRODUCCION:
            anunciar(_(musica_regiones.NOMBRE_REPRODUCCION))

    def _limpiar(self):
        self._cancelar_temporizador()
        super()._parar_igualando()
        self.banda.detener()
        getattr(self._control, "olvidar_ventana", lambda: None)()


def abrir_ventana(control, abrir_listas=False):
    from guyrapu.ui import ventana_independiente
    parent = getattr(control, "_frame", None)
    ventana = VentanaMusica(parent, control, abrir_listas=abrir_listas)
    control.registrar_ventana(ventana)
    ventana_independiente.mostrar("musica", ventana, principal=parent)
