# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de cámara y micrófono del Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.obs import dispositivo_windows, permiso_windows
from guyrapu.ui import (formulario, prueba_microfono_windows,
                        texto_a_medida, usos_de_perfiles)
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preparar_paso import Paso
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta

logger = diagnostico.obtener_logger(__name__)

ID = "equipo"
NOMBRE = N_("Cámara y micrófono")
TITULO = N_("Elige qué se ve y se oye de ti")
FRASE = N_(
    "Guyrapu los agrega a OBS al terminar. Se cambian cuando quieras en el "
    "Panel de OBS.")
MICROFONO = N_("Usar el &micrófono")
MICROFONO_NOMBRE = N_("Usar el &micrófono: {nombre}")
CAMARA = N_("Agregar la &cámara")


class PasoEquipo(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoEquipo"
    a_medida = True

    @classmethod
    def corresponde(cls, contexto) -> bool:
        if not getattr(contexto, "transmitir", False):
            return False
        instalado = getattr(contexto, "obs_instalado", None)
        if instalado is None:
            from guyrapu.obs import obs_lanzador

            contexto.obs_instalado = bool(obs_lanzador.ruta_obs())
            instalado = bool(contexto.obs_instalado)
        if instalado:
            return True
        from guyrapu.ui import preparar_obs

        omitidos = tuple(getattr(contexto, "omitidos", ()))
        return _(preparar_obs.NOMBRE) not in omitidos

    def __init__(self, contexto):
        super().__init__(contexto)
        self.chk_microfono = None
        self.chk_camara = None
        self.btn_probar_microfono = None
        self._prueba_microfono = None
        self.aviso = None
        self._frases_aviso = tuple(
            frase for frase in (
                permiso_windows.frase("microfono"),
                permiso_windows.frase("camara")) if frase)
        self.estado = " ".join(self._frases_aviso)

    def _armar(self, vs):
        self.chk_microfono = self._casilla(MICROFONO, True)
        self.chk_camara = self._casilla(CAMARA, False)
        formulario.agregar_casillas(
            vs, (self.chk_microfono, self.chk_camara))
        self._armar_aviso(vs)
        self.btn_probar_microfono = self.boton(
            _(prueba_microfono_windows.BASE_BOTON),
            self._al_probar_microfono)
        formulario.agregar_fila(
            vs, None, self.btn_probar_microfono, expandir=False)
        self._prueba_microfono = prueba_microfono_windows.PruebaMicrofono(
            self.panel, vs, self.btn_probar_microfono)
        self.panel.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        self._pedir_nombre_microfono()

    def _al_probar_microfono(self, evento=None):
        if self._prueba_microfono is not None:
            self._prueba_microfono.empezar()

    def refrescar(self) -> None:
        if self.aviso is not None:
            texto_a_medida.a_medida(self.aviso, 1, 6)

    def cortar(self) -> None:
        if self._prueba_microfono is not None:
            self._prueba_microfono.cortar()

    def _casilla(self, rotulo, marcada):
        texto = _(rotulo)
        casilla = wx.CheckBox(
            self.panel, label=texto, name=nombre_de_etiqueta(texto))
        nombre_accesible(casilla, casilla.GetName())
        casilla.SetValue(marcada)
        return casilla

    def _armar_aviso(self, vs):
        if not self._frases_aviso:
            return
        self.aviso = wx.TextCtrl(
            self.panel, value="\n".join(self._frases_aviso),
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL,
            name=self.estado)
        nombre_accesible(self.aviso, self.estado)
        formulario.agregar_bloque(vs, self.aviso)
        texto_a_medida.a_medida(self.aviso, 1, 6)

    def _pedir_nombre_microfono(self):
        diagnostico.crear_hilo(
            self._leer_nombre_microfono, "NombreMicrofono").start()

    def _leer_nombre_microfono(self):
        nombre = dispositivo_windows.microfono_predeterminado()
        if not nombre:
            return
        try:
            wx.CallAfter(self._poner_nombre_microfono, nombre)
        except RuntimeError as exc:
            logger.debug("No se pudo pasar el nombre del micrófono: %s", exc)

    def _poner_nombre_microfono(self, nombre):
        casilla = self.chk_microfono
        if not nombre or casilla is None or self.panel is None:
            return
        try:
            if not casilla:
                return
            marcada = casilla.GetValue()
            texto = _(MICROFONO_NOMBRE).format(
                nombre=nombre.replace("&", "&&"))
            casilla.SetLabel(texto)
            nombre_accesible(casilla, nombre_de_etiqueta(texto))
            casilla.SetValue(marcada)
        except RuntimeError:
            return

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self.panel:
            self.cortar()
            self.panel = None
            self.chk_microfono = None
            self.chk_camara = None
            self.btn_probar_microfono = None
            self._prueba_microfono = None
            self.aviso = None
        evento.Skip()

    def guardar(self) -> bool:
        microfono = bool(self.chk_microfono.GetValue())
        camara = bool(self.chk_camara.GetValue())
        actual = getattr(self.contexto, "eleccion", None)
        usos = list(actual[0]) if actual is not None else []
        probar = bool(actual[1]) if actual is not None and len(actual) > 1 \
            else False
        self.contexto.eleccion = usos_de_perfiles.Eleccion(
            usos, probar, microfono, camara)
        return True
