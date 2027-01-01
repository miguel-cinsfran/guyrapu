# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de los sonidos y el aspecto del Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preparar_paso import Paso
from guyrapu.ui.tema_de_sonido import TemaDeSonido

ID = "aspecto"
NOMBRE = N_("Sonidos y aspecto")
TITULO = N_("Elige cómo suena y cómo se ve")
FRASE = N_("Se puede cambiar cuando quieras en Preferencias.")
ETIQUETA_TEMA = N_("T&ema de sonido:")
ETIQUETA_INICIO = N_("Reproducir sonido de &inicio")
ETIQUETA_MOSTRAR = N_("&Mostrar a Guy, el pájaro")
ETIQUETA_GUY = N_("G&uy suena por su cuenta de vez en cuando")
ETIQUETA_FUENTE = N_("Tamaño de &letra del chat ({minimo} a {maximo}):")

CONTROLES_ASPECTO = (
    ControlDeclarado("chk_sonido_inicio", "ui", "sonido_inicio",
                     ETIQUETA_INICIO, "casilla"),
    ControlDeclarado("chk_guy_mostrar", "guy", "mostrar",
                     ETIQUETA_MOSTRAR, "casilla"),
    ControlDeclarado("chk_guy", "guy", "sonidos",
                     ETIQUETA_GUY, "casilla"),
    ControlDeclarado("sp_fuente", "ui", "tamanio_fuente_chat",
                     ETIQUETA_FUENTE, "contador"),
)


class PasoAspecto(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoAspecto"
    a_medida = True

    def __init__(self, contexto):
        super().__init__(contexto)
        self._tema = TemaDeSonido()
        self.chk_sonido_inicio = None
        self.chk_guy_mostrar = None
        self.chk_guy = None
        self.sp_fuente = None
        self._guy_actual = ""
        self._guy_inicial = False
        self._guy_tocado = False

    @property
    def cho_tema(self):
        return self._tema.cho_tema

    def _armar(self, vs):
        self._guy_tocado = False
        self._tema.crear(self.panel, vs, etiqueta=ETIQUETA_TEMA)
        armar_controles(self, self.panel, vs, CONTROLES_ASPECTO)
        self.chk_sonido_inicio.SetValue(
            bool(self.leer("ui", "sonido_inicio")))
        self.chk_guy_mostrar.SetValue(bool(self.leer("guy", "mostrar")))
        self.sp_fuente.SetValue(int(self.leer("ui", "tamanio_fuente_chat")))
        self._guy_actual = str(self.leer("guy", "sonidos") or "")
        self._guy_inicial = self._guy_actual == "todo"
        self.chk_guy.SetValue(self._guy_inicial)
        self.chk_guy.Bind(wx.EVT_CHECKBOX, self._al_tocar_guy)

    def _al_tocar_guy(self, evento=None):
        self._guy_tocado = True

    def _guardar_controles(self) -> bool:
        from guyrapu.ui import preparar_pasos

        for fila in CONTROLES_ASPECTO:
            if fila.atributo == "chk_guy":
                continue
            control = getattr(self, fila.atributo)
            if fila.tipo == "casilla":
                texto = "true" if control.GetValue() else "false"
            else:
                texto = str(control.GetValue())
            if not preparar_pasos.guardar_cambio(
                    self.frame, fila.seccion, fila.clave, texto):
                return False
        return True

    def guardar(self) -> bool:
        from guyrapu.ui import preparar_pasos

        if self._tema.cambio():
            if not self._tema.guardar():
                return False
            self._tema.recargar()
        if not self._guardar_controles():
            return False
        if (self._guy_tocado
                or self.chk_guy.GetValue() != self._guy_inicial):
            deseado = "todo" if self.chk_guy.GetValue() else "al_tocar"
            if deseado != self._guy_actual:
                if not preparar_pasos.guardar_cambio(
                        self.frame, "guy", "sonidos", deseado):
                    return False
        return True
