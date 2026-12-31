# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro Fondo de la cámara: qué se pone detrás de la persona.

No habla con OBS: recibe el estado ya leído y devuelve lo elegido para que
la pestaña Escena lo aplique. La instalación del complemento se delega a un
llamador que trae su ventana de espera.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import fondo_opciones, formas_fondo
from guyrapu.ui import (deslizador, formulario, paleta, tecla_escape,
                        texto_a_medida)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.lista_acciones import ListaConVacio
from guyrapu.ui.preferencias_comun import (
    boton, fila_label, lista_con_nombre, mostrar_control, nombre_de_etiqueta)

# Los dos campos son de solo lectura, y en Windows esos salen del Tab si van
# en una sola línea: se hacen multilínea, sin barras, con el alto de dos
# líneas. Así la ruta del archivo se parte y se ve entera.
_PROPIEDADES_TEXTO = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL

VACIO_GALERIA = N_(
    "No hay fondos de este tipo. Usa Examinar para elegir un archivo propio.")


class FondoCamaraDialog(wx.Dialog):
    """Pide el fondo de una cámara y devuelve lo elegido."""

    def __init__(self, padre, camara, estado, comprobacion,
                 tipos_disponibles, complemento_instalado, al_instalar=None):
        super().__init__(
            padre,
            title=_("Fondo de la cámara: {camara}").format(camara=camara),
            name="DialogoFondoCamara")
        self._camara = camara
        self._estado = estado
        self._tipos = tuple(tipos_disponibles or ())
        self._complemento = bool(complemento_instalado)
        self._al_instalar = al_instalar
        self._elegido = None
        self._formas = []
        self._crear_controles(comprobacion)
        paleta.pintar_ventana(self)
        texto_a_medida.a_medida(self.txt_archivo, 1, 2)
        texto_a_medida.a_medida(self.txt_comprobacion, 1, 2)
        self.Layout()
        self.Fit()
        self.Centre()
        self.cho_fondo.SetFocus()

    def _crear_controles(self, comprobacion):
        self._panel = wx.Panel(self)
        self._contenido = wx.BoxSizer(wx.VERTICAL)
        self._crear_fondo(self._contenido)
        self._crear_desenfoque(self._contenido)
        self._crear_galeria(self._contenido)
        self._crear_archivo(self._contenido)
        self._crear_forma(self._contenido)
        self._crear_instalar(self._contenido)
        self._crear_comprobacion(self._contenido, comprobacion)
        self._crear_botones(self._contenido)
        self._cargar_estado()
        self._actualizar_visibilidad()
        formulario.ajustar_tamano(self, self._panel, self._contenido)
        self._enlazar_eventos()

    def _crear_fondo(self, caja):
        etiqueta = _("&Fondo:")
        self.rotulo_fondo = fila_label(self._panel, etiqueta)
        self.cho_fondo = lista_con_nombre(
            self._panel, etiqueta,
            [texto for _modo, texto in fondo_opciones.modos()])
        formulario.agregar_fila(caja, self.rotulo_fondo, self.cho_fondo)

    def _crear_desenfoque(self, caja):
        etiqueta = _("&Desenfoque:")
        self.rotulo_desenfoque = fila_label(self._panel, etiqueta)
        self.des_desenfoque = deslizador.deslizador_accesible(
            self._panel, 0, 100, 50, 5, nombre_de_etiqueta(etiqueta))
        self._fila_desenfoque = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_desenfoque, self.rotulo_desenfoque,
            self.des_desenfoque)
        formulario.agregar_bloque(caja, self._fila_desenfoque)

    def _crear_galeria(self, caja):
        etiqueta = _("&Galería:")
        self.rotulo_galeria = fila_label(self._panel, etiqueta)
        self.lst_galeria = wx.ListBox(
            self._panel, name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.lst_galeria, self.lst_galeria.GetName())
        self.lista_galeria = ListaConVacio(
            self.lst_galeria, _(VACIO_GALERIA))
        self._fila_galeria = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_lista(
            self._fila_galeria, self.rotulo_galeria, self.lst_galeria)
        formulario.agregar_bloque(caja, self._fila_galeria)

    def _crear_archivo(self, caja):
        etiqueta = _("&Archivo:")
        self.rotulo_archivo = fila_label(self._panel, etiqueta)
        self.txt_archivo = wx.TextCtrl(
            self._panel, style=_PROPIEDADES_TEXTO,
            name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.txt_archivo, self.txt_archivo.GetName())
        etiqueta_examinar = _("E&xaminar…")
        self.btn_examinar = boton(
            self._panel, etiqueta_examinar,
            nombre_de_etiqueta(etiqueta_examinar))
        campo = wx.BoxSizer(wx.HORIZONTAL)
        campo.Add(self.txt_archivo, 1, wx.EXPAND | wx.ALIGN_TOP)
        campo.Add(self.btn_examinar, 0,
                  wx.LEFT | wx.ALIGN_TOP, formulario.ENTRE_COLUMNAS)
        self._fila_archivo = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_archivo, self.rotulo_archivo, campo)
        formulario.agregar_bloque(caja, self._fila_archivo)

    def _crear_forma(self, caja):
        etiqueta = _("F&orma de eliminar el fondo:")
        self.rotulo_forma = fila_label(self._panel, etiqueta)
        self.cho_forma = lista_con_nombre(self._panel, etiqueta)
        self._fila_forma = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_forma, self.rotulo_forma, self.cho_forma)
        formulario.agregar_bloque(caja, self._fila_forma)

    def _crear_instalar(self, caja):
        etiqueta = _("&Instalar complemento de IA…")
        self.btn_instalar = boton(
            self._panel, etiqueta, nombre_de_etiqueta(etiqueta))
        self._fila_instalar = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_instalar, None, self.btn_instalar, expandir=False)
        formulario.agregar_bloque(caja, self._fila_instalar)

    def _crear_comprobacion(self, caja, comprobacion):
        etiqueta = _("Co&mprobación:")
        self.rotulo_comprobacion = fila_label(self._panel, etiqueta)
        self.txt_comprobacion = wx.TextCtrl(
            self._panel, style=_PROPIEDADES_TEXTO,
            name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(
            self.txt_comprobacion, self.txt_comprobacion.GetName())
        self.txt_comprobacion.SetValue(comprobacion)
        formulario.agregar_fila(
            caja, self.rotulo_comprobacion, self.txt_comprobacion)

    def _crear_botones(self, caja):
        self.btn_aceptar = boton(
            self._panel, _("Acep&tar"), _("Aceptar"), wx.ID_OK)
        self.btn_aceptar.SetDefault()
        self.btn_cancelar = boton(
            self._panel, _("&Cancelar"), _("Cancelar"), wx.ID_CANCEL)
        formulario.agregar_pie(caja, [self.btn_aceptar, self.btn_cancelar])

    def _cargar_estado(self):
        self.cho_fondo.SetSelection(
            fondo_opciones.indice_modo(self._estado.modo))
        self.des_desenfoque.SetValue(
            max(0, min(100, int(round(self._estado.intensidad)))))
        self.txt_archivo.SetValue(self._estado.archivo)

    def _enlazar_eventos(self):
        self.btn_aceptar.Bind(wx.EVT_BUTTON, self._al_aceptar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self._al_cancelar)
        self.btn_examinar.Bind(wx.EVT_BUTTON, self._al_examinar)
        self.btn_instalar.Bind(wx.EVT_BUTTON, self._al_instalar)
        self.cho_fondo.Bind(wx.EVT_CHOICE, self._al_cambiar_modo)
        self.lst_galeria.Bind(wx.EVT_LISTBOX, self._al_elegir_galeria)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)

    def modo(self):
        indice = self.cho_fondo.GetSelection()
        return fondo_opciones.modos()[indice][0] if indice >= 0 else "ninguno"

    def eleccion_elegida(self):
        return self._elegido

    def _al_cambiar_modo(self, _event):
        self._actualizar_visibilidad()

    def _rellenar_galeria(self):
        modo = self.modo()
        if modo not in ("imagen", "video"):
            return
        filas = fondo_opciones.filas_galeria(modo)
        indice = fondo_opciones.indice_galeria(
            modo, self.txt_archivo.GetValue())
        self.lista_galeria.fijar(
            [texto for _id, texto in filas],
            indice if 0 <= indice < len(filas) else None)
        if indice < 0:
            self.lst_galeria.SetSelection(wx.NOT_FOUND)

    def _al_elegir_galeria(self, _event):
        indice = self.lst_galeria.GetSelection()
        filas = fondo_opciones.filas_galeria(self.modo())
        if 0 <= indice < len(filas):
            ruta = fondo_opciones.ruta_de_fila(self.modo(), filas[indice][0])
            self.txt_archivo.SetValue(str(ruta))
            self.Layout()
            self.Fit()

    def _al_examinar(self, _event):
        modo = self.modo()
        extensiones = formas_fondo.EXTENSIONES.get(modo, ())
        comodin = " ".join(f"*.{extension}" for extension in extensiones)
        estilo = wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
        with wx.FileDialog(
                self, _("Elegir archivo de fondo"),
                wildcard=_("Archivos") + "|" + comodin,
                style=estilo) as dialogo:
            if dialogo.ShowModal() == wx.ID_OK:
                self.txt_archivo.SetValue(dialogo.GetPath())
                self.Layout()
                self.Fit()

    def _al_instalar(self, _event):
        if self._al_instalar is None:
            return
        if self._al_instalar(self):
            self._complemento = True
            self._fila_instalar.Show(self.btn_instalar, False)
            self._actualizar_visibilidad()

    def _actualizar_visibilidad(self):
        modo = self.modo()
        con_archivo = modo in ("imagen", "video")
        if con_archivo:
            self._rellenar_galeria()
        self._mostrar(self._fila_desenfoque, self.rotulo_desenfoque,
                      self.des_desenfoque, modo == "desenfocar")
        self._mostrar(self._fila_galeria, self.rotulo_galeria,
                      self.lst_galeria, con_archivo)
        self._mostrar(self._fila_archivo, self.rotulo_archivo,
                      self.txt_archivo, con_archivo)
        self._mostrar_forma(modo)
        self._mostrar(self._fila_instalar, None, self.btn_instalar,
                      not self._complemento)
        self.Layout()
        self.Fit()

    def _mostrar(self, fila, rotulo, control, visible):
        if rotulo is not None:
            mostrar_control(rotulo, visible, self.cho_fondo)
        mostrar_control(control, visible, self.cho_fondo)
        if rotulo is not None:
            fila.Show(rotulo, visible)
        fila.Show(control, visible)
        self._contenido.Show(fila, visible)

    def _mostrar_forma(self, modo):
        self._formas = (fondo_opciones.formas_para(
            modo, self._tipos, self._complemento)
            if modo != "ninguno" else [])
        textos = [forma.etiqueta for forma in self._formas]
        self.cho_forma.Set(textos)
        if self._formas:
            self._elegir_forma_actual()
        visible = modo != "ninguno"
        mostrar_control(self.rotulo_forma, visible, self.cho_fondo)
        mostrar_control(self.cho_forma, visible, self.cho_fondo)
        self._fila_forma.Show(self.rotulo_forma, visible)
        self._fila_forma.Show(self.cho_forma, visible)
        self._contenido.Show(self._fila_forma, visible)

    def _elegir_forma_actual(self):
        ids = [forma.id for forma in self._formas]
        if self._estado.forma in ids:
            self.cho_forma.SetSelection(ids.index(self._estado.forma))
        else:
            self.cho_forma.SetSelection(0)

    def _forma_elegida(self):
        indice = self.cho_forma.GetSelection()
        if 0 <= indice < len(self._formas):
            return self._formas[indice]
        return None

    def _al_aceptar(self, _event):
        modo = self.modo()
        if modo in ("imagen", "video") and not self.txt_archivo.GetValue():
            anunciar(_("Elige un archivo para el fondo."))
            self.lst_galeria.SetFocus()
            return
        forma = ""
        if modo != "ninguno":
            elegida = self._forma_elegida()
            if elegida is None or not elegida.disponible:
                anunciar(_("Esa forma de eliminar el fondo no está "
                           "disponible en este OBS."))
                return
            forma = elegida.id
        intensidad = (float(self.des_desenfoque.GetValue())
                      if modo == "desenfocar" else 50.0)
        self._elegido = fondo_opciones.Eleccion(
            modo=modo, archivo=self.txt_archivo.GetValue(), forma=forma,
            intensidad=intensidad)
        self.EndModal(wx.ID_OK)

    def _al_cancelar(self, _event):
        self.EndModal(wx.ID_CANCEL)

    def _al_tecla(self, event):
        tecla_escape.cancelar_si_escape(self, event)


def pedir_fondo(padre, camara, estado, comprobacion, tipos_disponibles,
                complemento_instalado, al_instalar=None):
    """Abre el cuadro y devuelve lo elegido, o None si se cancela."""
    dialogo = FondoCamaraDialog(
        padre, camara, estado, comprobacion, tipos_disponibles,
        complemento_instalado, al_instalar=al_instalar)
    try:
        if dialogo.ShowModal() == wx.ID_OK:
            return dialogo.eleccion_elegida()
        return None
    finally:
        dialogo.Destroy()
