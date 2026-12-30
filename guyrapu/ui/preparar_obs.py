# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de OBS del Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import obs_instalador, obs_lanzador
from guyrapu.ui import formulario, texto_partido, usos_de_perfiles
from guyrapu.ui.preparar_paso import Paso
from guyrapu.ui.skin import letra

ID = "obs"
NOMBRE = N_("OBS y perfiles")
TITULO = N_("Prepara OBS para transmitir")
FRASE = N_(
    "OBS es la aplicación gratuita que envía el vídeo. Guyrapu lo maneja "
    "por ti. Un perfil guarda la forma y la calidad del vídeo.")
CON_OBS = N_("OBS está instalado. Al terminar, Guyrapu crea los perfiles.")
SIN_OBS = N_(
    "OBS no está instalado. Al terminar, Guyrapu lo descarga y lo instala. "
    "Son {megas} MB.")
ETIQUETA_HORIZONTAL = N_("Transmitir &en horizontal (YouTube)")


class PasoObs(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoObs"
    a_medida = True

    @classmethod
    def corresponde(cls, contexto) -> bool:
        return bool(contexto.transmitir)

    def __init__(self, contexto):
        super().__init__(contexto)
        if getattr(contexto, "obs_instalado", None) is None:
            contexto.obs_instalado = bool(obs_lanzador.ruta_obs())
        self._instalado = bool(contexto.obs_instalado)
        self.estado = self._texto_estado()
        self.lbl_estado = None
        self._usos = None
        self.casillas = {}
        self.chk_probar = None

    def _texto_estado(self):
        if self._instalado:
            return _(CON_OBS)
        megas = round(obs_instalador.VERSION.bytes / (1024 * 1024))
        return _(SIN_OBS).format(megas=megas)

    def _armar(self, vs):
        from guyrapu.ui import preparar_pasos

        self.lbl_estado = wx.StaticText(self.panel, name=self.estado)
        self.lbl_estado.SetFont(letra.fuente(16))
        texto_partido.partir(
            self.lbl_estado, self.estado, self.panel.FromDIP(
                preparar_pasos.ANCHO_VENTANA - preparar_pasos.ANCHO_FRANJA
                - 2 * preparar_pasos.MARGEN))
        formulario.agregar_fila(vs, None, self.lbl_estado)
        self._usos = usos_de_perfiles.UsosDePerfiles(
            self.panel,
            rotulos={"perfil_horizontal": ETIQUETA_HORIZONTAL})
        self.casillas = self._usos.casillas
        self.chk_probar = self._usos.chk_probar
        formulario.agregar_casillas(vs, self._usos.controles())

    def guardar(self) -> bool:
        eleccion = self._usos.eleccion()
        actual = getattr(self.contexto, "eleccion", None)
        if actual is not None and len(actual) > 3:
            eleccion = eleccion._replace(
                microfono=bool(actual[2]), camara=bool(actual[3]))
        self.contexto.eleccion = eleccion
        return True
