# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de lo que se lee de cada mensaje en el Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core import ejemplo_lectura
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preparar_paso import Paso
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.prueba_voz import PruebaVoz
from guyrapu.voice import escala_voz, proveedores

ID = "lectura"
NOMBRE = N_("Lectura")
TITULO = N_("Elige qué se lee")
FRASE = N_("Se puede cambiar cuando quieras en Preferencias, Lectura.")
ETIQUETA_NOMBRE = N_("A&nunciar nombre de quien escribe")
ETIQUETA_EMOJIS = N_("Omitir &emojis en la lista y al leer")
ETIQUETA_ENLACES = N_("Omitir en&laces al leer")
ETIQUETA_ATAJOS = N_("Usar atajos del chat en cual&quier aplicación")
ETIQUETA_EJEMPLO = N_("Escuchar un eje&mplo")

CONTROLES_LECTURA = (
    ControlDeclarado("chk_emojis", "texto", "limpiar_emojis",
                     ETIQUETA_EMOJIS, "casilla"),
    ControlDeclarado("chk_enlaces", "texto", "eliminar_urls",
                     ETIQUETA_ENLACES, "casilla"),
    ControlDeclarado("chk_atajos", "lectura", "atajos_globales",
                     ETIQUETA_ATAJOS, "casilla"),
)


class PasoLectura(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoLectura"
    a_medida = True

    def __init__(self, contexto):
        super().__init__(contexto)
        self.chk_nombre = None
        self.chk_emojis = None
        self.chk_enlaces = None
        self.chk_atajos = None
        self.btn_ejemplo = None
        self._prueba = None
        self._formato_actual = ""
        self._formato_inicial = False
        self._formato_tocado = False

    def _casilla(self, etiqueta: str) -> wx.CheckBox:
        texto = _(etiqueta)
        casilla = wx.CheckBox(self.panel, label=texto,
                              name=nombre_de_etiqueta(texto))
        nombre_accesible(casilla, casilla.GetName())
        return casilla

    def _armar(self, vs):
        self._formato_tocado = False

        self._formato_actual = str(
            self.leer("lectura", "formato_prefijo") or "")
        self._formato_inicial = self._formato_actual in (
            "nombre_mensaje", "mensaje_nombre", "solo_nombre")
        self.chk_nombre = self._casilla(ETIQUETA_NOMBRE)
        self.chk_nombre.SetValue(self._formato_inicial)
        self.chk_nombre.Bind(wx.EVT_CHECKBOX, self._al_tocar_formato)
        formulario.agregar_casillas(vs, (self.chk_nombre,))

        armar_controles(self, self.panel, vs, CONTROLES_LECTURA)
        for fila in CONTROLES_LECTURA:
            getattr(self, fila.atributo).SetValue(
                bool(self.leer(fila.seccion, fila.clave)))
        self.btn_ejemplo = self.boton(
            _(ETIQUETA_EJEMPLO), self._al_escuchar_ejemplo)
        formulario.agregar_fila(vs, None, self.btn_ejemplo, expandir=False)
        self._prueba = PruebaVoz()
        self.panel.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        self.refrescar()

    def _al_tocar_formato(self, evento=None):
        self._formato_tocado = True

    def refrescar(self) -> None:
        self.chk_atajos.Show(bool(self.contexto.transmitir))

    def _al_escuchar_ejemplo(self, evento=None):
        if self._prueba is None:
            return
        texto = ejemplo_lectura.texto(
            bool(self.chk_nombre.GetValue()),
            bool(self.chk_emojis.GetValue()),
            bool(self.chk_enlaces.GetValue()),
            int(self.leer("texto", "max_longitud_mensaje") or 200))
        motor = str(self.leer("voz", "motor") or "") or proveedores.PREDETERMINADO
        voz = str(self.leer("voz", "voz") or "")
        velocidad = escala_voz.ajustar_velocidad(
            int(self.leer("voz", "velocidad_voz") or 50), 0)
        volumen = int(self.leer("voz", "volumen") or 100)
        tono = int(self.leer("voz", "tono") or 50)
        self._prueba.probar_ejemplo(
            motor, voz, velocidad, volumen, tono, texto)

    def cortar(self) -> None:
        if self._prueba is not None:
            self._prueba.cerrar()

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self.panel:
            self.cortar()
        evento.Skip()

    def guardar(self) -> bool:
        from guyrapu.ui import preparar_pasos

        if self._formato_actual in ("nombre_mensaje", "solo_mensaje"):
            deseado = ("nombre_mensaje" if self.chk_nombre.GetValue()
                       else "solo_mensaje")
            if deseado != self._formato_actual:
                if not preparar_pasos.guardar_cambio(
                        self.frame, "lectura", "formato_prefijo",
                        deseado):
                    return False
        elif (self._formato_tocado
              or self.chk_nombre.GetValue() != self._formato_inicial):
            deseado = ("nombre_mensaje" if self.chk_nombre.GetValue()
                       else "solo_mensaje")
            if not preparar_pasos.guardar_cambio(
                    self.frame, "lectura", "formato_prefijo", deseado):
                return False

        for fila in CONTROLES_LECTURA:
            casilla = getattr(self, fila.atributo)
            if not casilla.IsShown():
                continue
            if not preparar_pasos.guardar_cambio(
                    self.frame, fila.seccion, fila.clave,
                    "true" if casilla.GetValue() else "false"):
                return False
        return True
