# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se acomodan los controles de Administrar voces en dos columnas."""

from __future__ import annotations

import wx

from guyrapu.core import voces_disponibles
from guyrapu.core.idioma import _, pgettext
from guyrapu.ui import formulario, tema, voces_filas
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.desplegable import crear
from guyrapu.ui.lista_acciones import ListaConAcciones
from guyrapu.ui.preferencias_comun import (
    fila_label, mostrar_control, nombre_de_etiqueta)
from guyrapu.ui.skin import filas

ANCHO_CLIENTE = 908
ALTO_CLIENTE = 624
ANCHO_MINIMO = 924
ALTO_MINIMO = 520
ANCHO_MOTORES = 236
ENTRE_COLUMNAS = 24
HUECO_ELIMINAR = 16


class BotonReintentar(wx.Button):
    """Botón que sale del Tab mientras esté oculto."""

    def AcceptsFocusFromKeyboard(self):
        return self.IsShown() and super().AcceptsFocusFromKeyboard()


def crear_controles(ventana):
    """Crea los controles y arma las dos columnas, en el orden de Tab."""
    izquierda = _columna_izquierda(ventana)
    derecha = _columna_derecha(ventana)
    cuerpo = wx.BoxSizer(wx.HORIZONTAL)
    cuerpo.Add(izquierda, 0, wx.EXPAND | wx.RIGHT, ENTRE_COLUMNAS)
    cuerpo.Add(derecha, 1, wx.EXPAND)
    contenido = wx.BoxSizer(wx.VERTICAL)
    contenido.Add(cuerpo, 1, wx.EXPAND)
    ventana.btn_cerrar = wx.Button(
        ventana, wx.ID_CANCEL, _("&Cerrar"), name=_("Cerrar"))
    ventana.btn_cerrar.Bind(wx.EVT_BUTTON, ventana._al_cerrar)
    formulario.agregar_pie(contenido, [ventana.btn_cerrar])
    exterior = wx.BoxSizer(wx.VERTICAL)
    exterior.Add(contenido, 1, wx.EXPAND | wx.ALL, formulario.MARGEN)
    ventana.SetSizer(exterior)


def _columna_izquierda(ventana):
    fila_idioma, ventana.cho_idioma = voces_filas.fila_campo(
        ventana, _("&Idioma:"), lambda: crear(ventana, _("Idioma")))
    ventana.cho_idioma.Bind(wx.EVT_CHOICE, ventana._al_cambiar_idioma)
    ventana.rotulo_motores = fila_label(ventana, _("&Motor de voz:"))
    ventana.lista_motores = wx.ListBox(
        ventana, size=(-1, formulario.ALTO_LISTA_MOTORES),
        style=filas.estilo(), name=_("Motor de voz"))
    nombre_accesible(ventana.lista_motores, _("Motor de voz"))
    ventana.lista_motores.Bind(wx.EVT_LISTBOX, ventana._al_elegir_motor)
    ventana._motores_pieza = ListaConAcciones(
        ventana.lista_motores, (),
        voces_disponibles.texto_vacio(True, False, False))
    etiqueta_reintentar = _("Rei&ntentar")
    ventana.btn_reintentar = BotonReintentar(
        ventana, label=etiqueta_reintentar,
        name=nombre_de_etiqueta(etiqueta_reintentar))
    ventana.btn_reintentar.Bind(wx.EVT_BUTTON, ventana._al_reintentar)
    izquierda = wx.BoxSizer(wx.VERTICAL)
    izquierda.SetMinSize((ANCHO_MOTORES, -1))
    izquierda.Add(fila_idioma, 0, wx.EXPAND)
    formulario.agregar_bloque(izquierda, ventana.rotulo_motores)
    izquierda.Add(ventana.lista_motores, 1, wx.EXPAND | wx.TOP,
                  formulario.ETIQUETA_A_CONTROL)
    formulario.agregar_bloque(izquierda, ventana.btn_reintentar)
    izquierda.Show(ventana.btn_reintentar, False)
    return izquierda


def _columna_derecha(ventana):
    fila_buscar, ventana.txt_buscar = voces_filas.fila_campo(
        ventana, _("&Buscar voz:"),
        lambda: wx.TextCtrl(ventana, name=_("Buscar voz")))
    nombre_accesible(ventana.txt_buscar, _("Buscar voz"))
    ventana.txt_buscar.Bind(wx.EVT_TEXT, ventana._al_buscar)
    ventana.txt_buscar.Bind(wx.EVT_KEY_DOWN, ventana._tecla_buscar)
    ventana.rotulo_voces = fila_label(ventana, _("&Voces:"))
    ventana.lista_voces = wx.ListBox(
        ventana, size=(-1, formulario.ALTO_LISTA_VOCES),
        style=wx.LB_EXTENDED | (
            wx.LB_HSCROLL if tema.ALTO_CONTRASTE else 0),
        name=_("Voces"))
    nombre_accesible(ventana.lista_voces, _("Voces"))
    ventana.rotulo_detalles = fila_label(ventana, _("De&talles:"))
    ventana.txt_detalles = voces_filas.detalles(ventana, _("Detalles"))
    derecha = wx.BoxSizer(wx.VERTICAL)
    derecha.Add(fila_buscar, 0, wx.EXPAND)
    formulario.agregar_bloque(derecha, ventana.rotulo_voces)
    derecha.Add(ventana.lista_voces, 1, wx.EXPAND | wx.TOP,
                formulario.ETIQUETA_A_CONTROL)
    formulario.agregar_bloque(derecha, ventana.rotulo_detalles)
    derecha.Add(ventana.txt_detalles, 0, wx.EXPAND | wx.TOP,
                formulario.ETIQUETA_A_CONTROL)
    formulario.agregar_bloque(derecha, _crear_botones(ventana))
    return derecha


def _crear_botones(ventana):
    """Crea los botones de la voz en su orden y los devuelve en una fila."""
    fila = wx.BoxSizer(wx.HORIZONTAL)
    for clave, etiqueta in (
            ("usar", _("&Usar esta voz")),
            ("instalar", _("In&stalar")),
            ("actualizar", _("&Actualizar")),
            ("previa", _("Vista p&revia de voz")),
            ("eliminar", pgettext("paquete de voces", "&Eliminar"))):
        boton = wx.Button(ventana, label=etiqueta,
                          name=nombre_de_etiqueta(etiqueta))
        if clave == "usar":
            boton.Bind(wx.EVT_BUTTON, lambda _evento: ventana._usar_voz())
        else:
            boton.Bind(
                wx.EVT_BUTTON,
                lambda _evento, clave=clave: ventana._voces.ejecutar(clave))
        setattr(ventana, "btn_" + clave, boton)
    tema.boton_principal(ventana.btn_instalar)
    tema.boton_peligro(ventana.btn_eliminar)
    for clave in ("usar", "instalar", "actualizar"):
        fila.Add(getattr(ventana, "btn_" + clave), 0, wx.RIGHT,
                 formulario.ENTRE_BOTONES)
    fila.Add(ventana.btn_previa, 0, wx.RIGHT, HUECO_ELIMINAR)
    fila.Add(ventana.btn_eliminar, 0)
    return fila


def fijar_tamano(ventana):
    """Deja el cliente inicial, el mínimo y el tamaño redimensionable."""
    ventana.SetMinSize((ANCHO_MINIMO, ALTO_MINIMO))
    ventana.SetClientSize((ANCHO_CLIENTE, ALTO_CLIENTE))
    ventana.Layout()


def mostrar_reintentar(ventana, visible):
    """Muestra u oculta Reintentar; al ocultarlo con foco, va a los motores."""
    mostrar_control(ventana.btn_reintentar, visible, ventana.lista_motores)


def mostrar_detalles(ventana, visible):
    """Muestra u oculta el rótulo y el texto de Detalles; si va, pasa a Voces."""
    mostrar_control(ventana.rotulo_detalles, visible, ventana.lista_voces)
    mostrar_control(ventana.txt_detalles, visible, ventana.lista_voces)
