# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página General del diálogo de Preferencias.

Dueña de sus casillas y de las acciones sobre el archivo de preferencias.
El diálogo la construye por composición y copia solo las casillas que lee su
tabla de opciones simples.
"""

from __future__ import annotations

import os
import subprocess

import wx

from guyrapu.core import canal_app
from guyrapu.core import config
from guyrapu.core import idioma
from guyrapu.core import instancia
from guyrapu.core import paths
from guyrapu.core import preferencias_archivo
from guyrapu.core.idioma import N_, _
from guyrapu.ui import confirmar, formulario, tema
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, armar_controles, opciones_de)
from guyrapu.ui.preferencias_comun import crear_panel


# Filas de general de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_GENERAL = (
    ControlDeclarado(
        "cho_idioma", "ui", "idioma", N_("Idi&oma:"), "desplegable",
        opciones=idioma.idiomas_disponibles),
    ControlDeclarado(
        "chk_avisos_pantalla", "ui", "avisos_pantalla",
        N_("Mostrar los avisos &en pantalla"), "casilla"),
    ControlDeclarado(
        "chk_avisos_cuadro", "ui", "avisos_cuadro",
        N_("Mostrar a&visos importantes también en un cuadro de mensaje"),
        "casilla"),
    ControlDeclarado(
        "chk_buscar_actualizaciones", "actualizaciones", "buscar_al_iniciar",
        N_("Buscar &actualizaciones al iniciar"), "casilla"),
    ControlDeclarado(
        "cho_canal_actualizaciones", "", "",
        N_("Canal de actuali&zación:"), "desplegable",
        opciones=(("estable", N_("Estable")), ("beta", N_("Beta")))),
    ControlDeclarado(
        "chk_confirmar_salida", "ui", "confirmar_salida",
        N_("Preguntar antes de &salir si hay un chat conectado o una "
           "transmisión en curso"), "casilla"),
    ControlDeclarado(
        "chk_sonido_inicio", "ui", "sonido_inicio",
        N_("Reproducir sonido de &inicio"), "casilla"),
    ControlDeclarado(
        "chk_registro_detallado", "diagnostico", "registro_detallado",
        N_("Guardar un registro &detallado para diagnosticar errores"),
        "casilla"),
)

OPCIONES_GENERAL = opciones_de(CONTROLES_GENERAL)


def ofrecer_reinicio(parent) -> bool:
    """Ofrece reiniciar para aplicar el idioma nuevo.

    Devuelve True si se eligió reiniciar ahora. El reinicio se deja para
    después del manejador de Preferencias, cuando ya no hay cuadros abiertos.
    """
    if not confirmar.preguntar(
            parent, _("El idioma nuevo se aplica al reiniciar la aplicación."),
            _("Idioma"), _("&Reiniciar ahora"), _("&Más tarde"),
            predeterminado_si=True, centrar=True):
        return False
    wx.CallAfter(_reiniciar, parent)
    return True


def _reiniciar(parent) -> None:
    """Abre otra instancia que espera a esta y cierra la aplicación."""
    proceso = subprocess.Popen(
        instancia.orden_reabrir(os.getpid()),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        close_fds=True,
    )
    if parent.Close() is False:
        # La pregunta de salir vetó el cierre: no queda nada esperando.
        proceso.terminate()


class PaginaGeneral:
    """Página General: casillas de inicio y acciones sobre el archivo."""

    def __init__(self, ventana):
        self._ventana = ventana

    def construir(self, parent):
        p = crear_panel(parent, "PagGeneral")
        vs = wx.BoxSizer(wx.VERTICAL)
        armar_controles(self, p, vs, CONTROLES_GENERAL)
        self.cho_canal_actualizaciones.SetSelection(
            1 if canal_app.canal_guardado() == "beta" else 0)
        self._botones(p, vs)
        formulario.armar_pagina(p, vs)
        return p

    def cambios_canal(self):
        """Lo que esta página guarda fuera de la tabla: (sección, clave, valor)."""
        indice = self.cho_canal_actualizaciones.GetSelection()
        canal = canal_app.CANALES[indice] if 0 <= indice < 2 else "estable"
        return [("actualizaciones", "canal", canal)]

    def _botones(self, p, vs):
        # Archivo de preferencias: la importación y el restablecimiento piden
        # reiniciar y cierran el diálogo sin guardar, para que Guardar no pise
        # el archivo nuevo con los valores viejos de los controles.
        self.btn_abrir_datos = wx.Button(
            p, label=_("Abrir carpeta de da&tos"),
            name=_("Abrir carpeta de datos"))
        self.btn_exportar_prefs = wx.Button(
            p, label=_("E&xportar preferencias…"),
            name=_("Exportar preferencias"))
        self.btn_importar_prefs = wx.Button(
            p, label=_("I&mportar preferencias…"),
            name=_("Importar preferencias"))
        self.btn_restablecer_prefs = wx.Button(
            p, label=_("Restablecer todas las &preferencias…"),
            name=_("Restablecer todas las preferencias"))
        fila = wx.BoxSizer(wx.HORIZONTAL)
        for boton in (self.btn_abrir_datos, self.btn_exportar_prefs):
            fila.Add(boton, 0, wx.RIGHT,
                     p.FromDIP(formulario.ENTRE_BOTONES))
        fila.Add(self.btn_importar_prefs, 0)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(fila, 0, wx.EXPAND)
        tema.boton_peligro(self.btn_restablecer_prefs)
        caja.Add(self.btn_restablecer_prefs, 0, wx.TOP, p.FromDIP(16))
        formulario.agregar_fila(vs, None, caja, expandir=False)
        self.btn_abrir_datos.Bind(wx.EVT_BUTTON, self._abrir_datos)
        self.btn_exportar_prefs.Bind(wx.EVT_BUTTON, self._exportar_prefs)
        self.btn_importar_prefs.Bind(wx.EVT_BUTTON, self._importar_prefs)
        self.btn_restablecer_prefs.Bind(wx.EVT_BUTTON, self._restablecer_prefs)

    def _abrir_datos(self, event):
        try:
            os.startfile(str(paths.carpeta_datos()))  # noqa: S606
        except Exception as exc:
            confirmar.avisar(self._ventana, _("No se pudo abrir la carpeta de datos:\n\n{exc}").format(exc=exc),
                             _("Carpeta de datos"), _("Aceptar"), icono=confirmar.ICON_ERROR)

    def _exportar_prefs(self, event):
        with wx.FileDialog(
                self._ventana, _("Exportar preferencias"),
                # Traductores: traduce solo «Preferencias»; no cambies «(*.ini)|*.ini».
                wildcard=_("Preferencias (*.ini)|*.ini"),
                defaultFile=f"{config.APP_NAME} preferencias.ini",
                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as cuadro:
            if cuadro.ShowModal() != wx.ID_OK:
                return
            ruta = cuadro.GetPath()
        try:
            preferencias_archivo.exportar(ruta)
        except Exception as exc:
            confirmar.avisar(self._ventana,
                             _("No se pudieron exportar las preferencias:\n\n{exc}").format(exc=exc),
                             _("Exportar preferencias"), _("Aceptar"),
                             icono=confirmar.ICON_ERROR)
            return
        anunciar(_("Preferencias exportadas"))

    def _importar_prefs(self, event):
        with wx.FileDialog(
                self._ventana, _("Importar preferencias"),
                # Traductores: traduce solo «Preferencias»; no cambies «(*.ini)|*.ini».
                wildcard=_("Preferencias (*.ini)|*.ini"),
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as cuadro:
            if cuadro.ShowModal() != wx.ID_OK:
                return
            ruta = cuadro.GetPath()
        motivo = preferencias_archivo.motivo_no_importable(ruta)
        if motivo is not None:
            confirmar.avisar(self._ventana, motivo, _("Importar preferencias"),
                             _("Aceptar"), icono=confirmar.ICON_WARNING)
            return
        try:
            preferencias_archivo.importar(ruta)
        except Exception as exc:
            confirmar.avisar(self._ventana, _("No se pudieron importar las preferencias:\n\n{exc}").format(exc=exc),
                             _("Importar preferencias"), _("Aceptar"), icono=confirmar.ICON_ERROR)
            return
        confirmar.avisar(self._ventana,
                         _("Preferencias importadas. Se aplican al reiniciar "
                           "la aplicación."),
                         _("Preferencias importadas"), _("Aceptar"), icono=confirmar.ICON_INFORMATION)
        # Como Cancelar: cierra sin guardar para no pisar el archivo nuevo.
        self._ventana.EndModal(wx.ID_CANCEL)

    def _restablecer_prefs(self, event):
        if not confirmar.preguntar(
                self._ventana,
                _("¿Restablecer todas las preferencias a los valores "
                  "de fábrica? Se guarda una copia de las actuales en "
                  "la carpeta de datos."),
                _("Restablecer las preferencias"), _("&Restablecer"),
                _("&Cancelar"), predeterminado_si=False, centrar=True,
                peligro=True):
            return
        try:
            preferencias_archivo.restablecer()
        except Exception as exc:
            confirmar.avisar(
                self._ventana,
                _("No se pudieron restablecer las preferencias:\n\n{exc}").format(exc=exc),
                _("Restablecer las preferencias"), _("&Aceptar"),
                icono=confirmar.ICON_ERROR)
            return
        confirmar.avisar(
            self._ventana,
            _("Preferencias restablecidas. Se aplican al reiniciar "
              "la aplicación."),
            _("Preferencias restablecidas"), _("&Aceptar"),
            icono=confirmar.ICON_INFORMATION)
        self._ventana.EndModal(wx.ID_CANCEL)
