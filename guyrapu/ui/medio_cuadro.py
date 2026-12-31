# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que edita el nombre y la descripción de un medio.

Recoge los datos y valida: no guarda ni copia el archivo. La colección y el
disco los maneja la página de medios.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.interaction import medios, medios_guardados
from guyrapu.ui import formulario, medio_descripcion_ia, texto_a_medida
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, pedir)
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.preferencias_comun import fila_label, nombre_de_etiqueta

TITULO_AGREGAR = N_("Agregar medio")
TITULO_EDITAR = N_("Editar medio")
ETIQUETA_VOLUMEN = N_("&Volumen:")
AVISO_LARGO = N_("Dura más de 15 segundos: al activarlo se detiene a los 15 segundos.")
TEXTO_SOLO_IMAGEN = N_("Solo se propone la descripción de una imagen o un GIF")
# Traductores: anuncio de la descripción que propone la IA; {texto} es la frase.
TEXTO_PROPUESTA = N_("Descripción propuesta: {texto}")


class DialogoMedio(CuadroEdicion):
    """Nombre, descripción, tipo y duración de un medio."""

    ajusta_con_fit = True

    def __init__(self, padre, datos, editar=False, ruta=None):
        self._datos = medios_guardados.normalizar(datos or {})
        self._ruta = ruta
        self.aviso = None
        self.sp_volumen = None
        super().__init__(
            padre,
            _(TITULO_EDITAR if editar else TITULO_AGREGAR),
            "DialogoMedio", nombre_panel="PanelMedio")
        texto_a_medida.a_medida(self.txt_tipo, 1, 1)
        self.Fit()
        self.Layout()
        self.Centre()

    def _crear_controles(self):
        panel = self.panel
        vs = self.vertical
        rotulo = fila_label(panel, _("&Nombre:"))
        self.txt_nombre = campo(panel, _("&Nombre:"))
        formulario.agregar_fila(vs, rotulo, self.txt_nombre)
        rotulo = fila_label(panel, _("&Descripción:"))
        self.txt_descripcion = campo(panel, _("&Descripción:"))
        formulario.agregar_fila(vs, rotulo, self.txt_descripcion)
        self.btn_describir = None
        if self._datos["tipo"] == "imagen":
            self.btn_describir = wx.Button(
                panel, label=_("Describir &imagen"),
                name=nombre_de_etiqueta(_("Describir &imagen")))
            formulario.agregar_fila(
                vs, None, self.btn_describir, expandir=False)
        rotulo = fila_label(panel, _("&Tipo y duración:"))
        self.txt_tipo = campo(
            panel, _("&Tipo y duración:"),
            estilo=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL)
        formulario.agregar_fila(vs, rotulo, self.txt_tipo)
        larga = (medios.suena(self._datos["tipo"])
                 and self._datos["duracion"] > 15)
        if medios.suena(self._datos["tipo"]):
            rotulo = fila_label(panel, _(ETIQUETA_VOLUMEN))
            self.sp_volumen = deslizador_accesible(
                panel, minimo=0, maximo=200, paso=1,
                inicial=self._datos["volumen"],
                nombre=nombre_de_etiqueta(_(ETIQUETA_VOLUMEN)))
            formulario.agregar_fila(vs, rotulo, self.sp_volumen)
        if larga:
            self.aviso = wx.StaticText(panel, label=_(AVISO_LARGO))
            self.aviso.Wrap(
                formulario.ANCHO_MINIMO - 2 * formulario.MARGEN)
            formulario.agregar_nota(vs, self.aviso)

    def _enlazar_eventos(self):
        super()._enlazar_eventos()
        if self.btn_describir is not None:
            self.btn_describir.Bind(wx.EVT_BUTTON, self._describir)

    def _cargar(self):
        self.txt_nombre.SetValue(self._datos["nombre"])
        self.txt_descripcion.SetValue(self._datos["descripcion"])
        self.txt_tipo.SetValue(self._texto_tipo())

    def _describir(self, _evento):
        if self._datos["tipo"] != "imagen":
            anunciar(_(TEXTO_SOLO_IMAGEN))
            return
        medio_descripcion_ia.pedir(self, self._ruta, self._descripcion_propuesta)

    def _descripcion_propuesta(self, texto):
        self.txt_descripcion.SetValue(texto)
        self.txt_descripcion.SetFocus()
        anunciar(_(TEXTO_PROPUESTA).format(texto=texto))

    def _texto_tipo(self) -> str:
        tipo = medios.etiqueta_tipo(self._datos["tipo"])
        tipo = tipo[:1].upper() + tipo[1:]
        if self._datos["tipo"] == "imagen" or not self._datos["duracion"]:
            return tipo
        # Traductores: tipo y duración de un medio; {tipo} y {duracion}
        # son sus textos en palabras.
        return _("{tipo}, {duracion}").format(
            tipo=tipo,
            duracion=medios.duracion_en_palabras(self._datos["duracion"]))

    def datos(self) -> dict:
        """El medio con el nombre, la descripción y el volumen escritos."""
        datos = {
            **self._datos,
            "nombre": self.txt_nombre.GetValue(),
            "descripcion": self.txt_descripcion.GetValue(),
        }
        if self.sp_volumen is not None:
            datos["volumen"] = self.sp_volumen.GetValue()
        return datos


def abrir(padre, datos, editar=False, ruta=None):
    """Abre el cuadro y devuelve los datos del medio, o None."""
    return pedir(DialogoMedio(padre, datos, editar, ruta))
