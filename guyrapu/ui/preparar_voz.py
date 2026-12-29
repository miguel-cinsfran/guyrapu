# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de la voz del Asistente de configuración inicial."""

from __future__ import annotations

import unicodedata

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _, idioma_actual
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.prueba_voz import PruebaVoz

ID = "voz"
NOMBRE = N_("Voz")
TITULO = N_("Elige la voz que lee el chat")
FRASE = N_("Guyrapu lee el chat con su propia voz, aparte de tu lector de pantalla.")
SIN_VOCES = N_("No hay voces disponibles para el motor de voz en uso.")
ADMINISTRAR = N_("Administrar &voces…")

_IDIOMAS_VOZ = {
    "es": ("spanish", "espanol", "castellano", "españa", "spain",
           "mexico", "argentina", "es-", "es_"),
    "en": ("english", "ingles", "inglaterra", "united states",
           "estados unidos", "united kingdom", "reino unido", "en-", "en_"),
    "pt": ("portuguese", "portugues", "brasil", "brazil", "portugal",
           "pt-", "pt_"),
    "fr": ("french", "frances", "francais", "fr-", "fr_"),
    "de": ("german", "aleman", "deutsch", "de-", "de_"),
    "it": ("italian", "italiano", "it-", "it_"),
}


def _sin_tildes(texto: str) -> str:
    normal = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in normal if not unicodedata.combining(c)).lower()


def _idioma_de_voz(nombre: str) -> str:
    """El idioma que se puede reconocer en el nombre de una voz, o vacío."""
    bajo = _sin_tildes(nombre)
    for codigo, pistas in _IDIOMAS_VOZ.items():
        if any(pista in bajo for pista in pistas):
            return codigo
    return ""


def _base(codigo: str) -> str:
    return str(codigo or "").replace("_", "-").split("-", 1)[0].lower()


class PasoVoz:
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE

    @classmethod
    def corresponde(cls, contexto) -> bool:
        return True

    def __init__(self, contexto):
        self._contexto = contexto
        self.nombre = _(self.nombre)
        self.titulo = _(self.titulo)
        self.frase = _(self.frase)
        self.panel = None
        self.cho_voz = None
        self.sp_velocidad = None
        self.btn_escuchar = None
        self.btn_admin = None
        self._voces = []
        self._motor = ""
        self._prueba = None

    @property
    def _frame(self):
        return self._contexto.frame

    def _motor_en_uso(self) -> str:
        from guyrapu.voice import proveedores

        return self._frame._config.get("motor") or proveedores.PREDETERMINADO

    def _indice_inicial(self, voces):
        from guyrapu.ui import gui_aplicar_preferencias
        from guyrapu.voice import escala_voz

        entrada = catalogo_ajustes.ajuste("voz", "voz")
        guardada = gui_aplicar_preferencias.leer_ajuste(self._frame, entrada)
        indice = escala_voz.resolver_voz(guardada, voces)
        if indice is not None:
            return indice
        interfaz = _base(idioma_actual())
        for posicion, nombre in enumerate(voces):
            if _idioma_de_voz(nombre) == interfaz:
                return posicion
        return 0

    def _velocidad_inicial(self) -> int:
        from guyrapu.ui import gui_aplicar_preferencias
        from guyrapu.voice import escala_voz

        entrada = catalogo_ajustes.ajuste("voz", "velocidad_voz")
        valor = gui_aplicar_preferencias.leer_ajuste(self._frame, entrada)
        return escala_voz.ajustar_velocidad(int(valor), 0)

    def construir(self, padre):
        from guyrapu.voice import motores

        self.panel = wx.Panel(padre, name="PasoVoz")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._motor = self._motor_en_uso()
        if motores.motivo_no_disponible(self._motor):
            self._voces = []
        else:
            self._voces = list(motores.listar_voces(self._motor))
        if not self._voces:
            self._construir_sin_voces(vs)
        else:
            self._construir_con_voces(vs)
        self.panel.SetSizer(vs)
        self.panel.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        return self.panel

    def _construir_sin_voces(self, vs):
        aviso = wx.StaticText(self.panel, label=_(SIN_VOCES),
                              name=_(SIN_VOCES))
        formulario.agregar_fila(vs, None, aviso)
        etiqueta = _(ADMINISTRAR)
        self.btn_admin = wx.Button(
            self.panel, label=etiqueta, name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.btn_admin, self.btn_admin.GetName())
        self.btn_admin.Bind(wx.EVT_BUTTON, self._al_administrar)
        formulario.agregar_fila(vs, None, self.btn_admin, expandir=False)

    def _construir_con_voces(self, vs):
        rotulo = wx.StaticText(self.panel, label=_("Voz"), name=_("Voz"))
        self.cho_voz = wx.Choice(self.panel, choices=self._voces,
                                 name=_("Voz"))
        nombre_accesible(self.cho_voz, self.cho_voz.GetName())
        self.cho_voz.SetSelection(self._indice_inicial(self._voces))
        formulario.agregar_fila(vs, rotulo, self.cho_voz)

        rotulo = wx.StaticText(self.panel, label=_("Velocidad"),
                               name=_("Velocidad"))
        self.sp_velocidad = deslizador_accesible(
            self.panel, minimo=0, maximo=100, paso=5,
            nombre=_("Velocidad"), inicial=self._velocidad_inicial())
        formulario.agregar_fila(vs, rotulo, self.sp_velocidad,
                                expandir=False)

        etiqueta = _("&Escuchar")
        self.btn_escuchar = wx.Button(
            self.panel, label=etiqueta, name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.btn_escuchar, self.btn_escuchar.GetName())
        self.btn_escuchar.Bind(wx.EVT_BUTTON, self._al_escuchar)
        formulario.agregar_fila(vs, None, self.btn_escuchar, expandir=False)
        self._prueba = PruebaVoz()

    def _al_administrar(self, evento=None):
        from guyrapu.ui import voces_ventana

        padre = wx.GetTopLevelParent(self.panel)
        voces_ventana.abrir(padre or self.panel)

    def _al_escuchar(self, evento=None):
        if self.cho_voz is None or self._prueba is None:
            return
        from guyrapu.ui import gui_aplicar_preferencias

        posicion = self.cho_voz.GetSelection()
        if posicion < 0:
            posicion = 0
        volumen = int(gui_aplicar_preferencias.leer_ajuste(
            self._frame, catalogo_ajustes.ajuste("voz", "volumen")))
        tono = int(gui_aplicar_preferencias.leer_ajuste(
            self._frame, catalogo_ajustes.ajuste("voz", "tono")))
        self._prueba.probar_motor(
            self._motor, posicion, self.sp_velocidad.GetValue(),
            volumen, tono)

    def primer_control(self):
        return self.cho_voz if self.cho_voz is not None else self.btn_admin

    def guardar(self) -> bool:
        if not self._voces:
            return True
        from guyrapu.ui import preparar_pasos
        from guyrapu.voice import escala_voz

        voz = self.cho_voz.GetStringSelection()
        if not preparar_pasos.guardar_cambio(
                self._frame, "voz", "voz", voz):
            return False
        velocidad = str(escala_voz.ajustar_velocidad(
            self.sp_velocidad.GetValue(), 0))
        return preparar_pasos.guardar_cambio(
            self._frame, "voz", "velocidad_voz", velocidad)

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self.panel and self._prueba is not None:
            self._prueba.cerrar()
        evento.Skip()
