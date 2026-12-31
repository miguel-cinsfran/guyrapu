# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de la voz del Asistente de configuración inicial."""

from __future__ import annotations

import unicodedata

import wx

from guyrapu.core.idioma import N_, _, idioma_actual
from guyrapu.ui import aviso_motor, formulario, preparar_voz_natural
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.desplegable import crear, llenar
from guyrapu.ui.preparar_paso import Paso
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


class PasoVoz(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoVoz"

    def __init__(self, contexto):
        super().__init__(contexto)
        self.cho_voz = None
        self.sp_velocidad = None
        self.btn_escuchar = None
        self.btn_admin = None
        self._voces = []
        self._motor = ""
        self._prueba = None
        self._oferta = None
        self._destruir_atado = False

    def _motor_en_uso(self) -> str:
        from guyrapu.voice import proveedores

        return (self.frame._config.get("motor")
                or proveedores.PREDETERMINADO)

    def _indice_inicial(self, voces):
        from guyrapu.voice import escala_voz

        guardada = self.leer("voz", "voz")
        indice = escala_voz.resolver_voz(guardada, voces)
        if indice is not None:
            return indice
        interfaz = _base(idioma_actual())
        for posicion, nombre in enumerate(voces):
            if _idioma_de_voz(nombre) == interfaz:
                return posicion
        return 0

    def _velocidad_inicial(self) -> int:
        from guyrapu.voice import escala_voz

        valor = self.leer("voz", "velocidad_voz")
        return escala_voz.ajustar_velocidad(int(valor), 0)

    def _armar(self, vs):
        from guyrapu.voice import motores

        if not self._motor:
            self._motor = self._motor_en_uso()
        self._oferta = preparar_voz_natural.Oferta(
            self.panel, self._motor, self._aplicar_voz_natural)
        if motores.motivo_no_disponible(self._motor):
            self._voces = []
        else:
            self._voces = list(motores.listar_voces(self._motor))
        if not self._voces:
            self._construir_sin_voces(vs)
        else:
            self._construir_con_voces(vs)
        if not self._destruir_atado:
            self.panel.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
            self._destruir_atado = True

    def _construir_sin_voces(self, vs):
        texto = aviso_motor.texto(self._motor) or _(SIN_VOCES)
        aviso = wx.StaticText(self.panel, label=texto, name=texto)
        aviso.Wrap(self.panel.FromDIP(formulario.ANCHO_MINIMO))
        formulario.agregar_fila(vs, None, aviso)
        self._oferta.colocar(vs)
        self.btn_admin = self.boton(
            _(ADMINISTRAR), self._al_administrar)
        formulario.agregar_fila(vs, None, self.btn_admin, expandir=False)

    def _construir_con_voces(self, vs):
        rotulo = wx.StaticText(self.panel, label=_("Voz"), name=_("Voz"))
        self.cho_voz = crear(self.panel, _("Voz"), self._voces,
                             self._indice_inicial(self._voces))
        formulario.agregar_fila(vs, rotulo, self.cho_voz)

        rotulo = wx.StaticText(self.panel, label=_("Velocidad"),
                               name=_("Velocidad"))
        self.sp_velocidad = deslizador_accesible(
            self.panel, minimo=0, maximo=100, paso=5,
            nombre=_("Velocidad"), inicial=self._velocidad_inicial())
        formulario.agregar_fila(vs, rotulo, self.sp_velocidad,
                                expandir=False)

        self.btn_escuchar = self.boton(
            _("&Escuchar"), self._al_escuchar)
        formulario.agregar_fila(vs, None, self.btn_escuchar, expandir=False)
        self._oferta.colocar(vs)
        self._prueba = PruebaVoz()

    def _aplicar_voz_natural(self, motor, voz):
        from guyrapu.voice import motores

        self._motor = motor
        if motores.motivo_no_disponible(motor):
            self._voces = []
        else:
            self._voces = list(motores.listar_voces(motor))
        if self.cho_voz is None:
            self._rearmar_panel(voz)
            return
        if self._voces:
            llenar(self.cho_voz, self._voces)
            self._elegir_voz(voz)
        self.panel.Layout()
        self._enfocar_voz()

    def _rearmar_panel(self, voz):
        self.panel.Freeze()
        try:
            estado = getattr(self.panel, "_filas_ajuste", None)
            if estado is not None:
                # No se vuelve a declarar: sumaría otro EVT_SIZE al panel.
                estado.filas.clear()
                estado.grupos.clear()
                estado.abiertos.clear()
                estado.ultimo.clear()
                estado.reserva = None
                estado.extra = None
            for hijo in list(self.panel.GetChildren()):
                hijo.Destroy()
            self.panel.SetSizer(None)
            self.cho_voz = None
            self.sp_velocidad = None
            self.btn_escuchar = None
            self.btn_admin = None
            self._prueba = None
            vs = wx.BoxSizer(wx.VERTICAL)
            self._armar(vs)
            formulario.armar_pagina(self.panel, vs)
        finally:
            self.panel.Thaw()
        self.panel.Layout()
        self._elegir_voz(voz)
        self._enfocar_voz()

    def _elegir_voz(self, voz):
        from guyrapu.voice import escala_voz

        if self.cho_voz is None or not self._voces:
            return
        indice = escala_voz.resolver_voz(voz, self._voces)
        if indice is None:
            indice = self._indice_inicial(self._voces)
        self.cho_voz.SetSelection(indice)

    def _enfocar_voz(self):
        if self.cho_voz is not None:
            self.cho_voz.SetFocus()

    def _al_administrar(self, evento=None):
        from guyrapu.ui import voces_ventana

        padre = wx.GetTopLevelParent(self.panel)
        voces_ventana.abrir(padre or self.panel, al_usar=self._al_usar_voz)

    def _al_usar_voz(self, motor, voz):
        self._aplicar_voz_natural(motor, voz)
        return _("Voz elegida: {nombre}").format(nombre=voz)

    def _al_escuchar(self, evento=None):
        if self.cho_voz is None or self._prueba is None:
            return

        posicion = self.cho_voz.GetSelection()
        if posicion < 0:
            posicion = 0
        volumen = int(self.leer("voz", "volumen"))
        tono = int(self.leer("voz", "tono"))
        self._prueba.probar_motor(
            self._motor, posicion, self.sp_velocidad.GetValue(),
            volumen, tono)

    def guardar(self) -> bool:
        if not self._voces:
            return True
        from guyrapu.ui import preparar_pasos
        from guyrapu.voice import escala_voz

        if not preparar_pasos.guardar_cambio(
                self.frame, "voz", "motor", self._motor):
            return False
        voz = self.cho_voz.GetStringSelection()
        if not preparar_pasos.guardar_cambio(
                self.frame, "voz", "voz", voz):
            return False
        velocidad = str(escala_voz.ajustar_velocidad(
            self.sp_velocidad.GetValue(), 0))
        return preparar_pasos.guardar_cambio(
            self.frame, "voz", "velocidad_voz", velocidad)

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self.panel and self._prueba is not None:
            self._prueba.cerrar()
        evento.Skip()
