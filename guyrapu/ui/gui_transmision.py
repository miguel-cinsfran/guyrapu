# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña Transmisión del Panel de OBS: preparar y manejar el directo."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _, pgettext
from guyrapu.obs import (chat_en_video, consultas_transmision,
                          obs_panel_recarga, overlay_servidor,
                          transmision_directa)
from guyrapu.obs.estado_panel import resumir
from guyrapu.restream import ganchos, transmitir
from guyrapu.ui import (
    filas_ajuste, formulario, gui_microfono, menu_transmision, tema)
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.directo_panel import DirectoPanel
from guyrapu.ui.preferencias_comun import boton
from guyrapu.voice import sound_player


ANCHO_FRASE = 460


class PaginaTransmision(wx.Panel):
    """Lo que hace la pestaña Transmisión: el directo y sus acciones."""

    def __init__(self, parent, principal, gestor, operaciones, al_terminar=None,
                 *, al_probar_equipo=None, al_probar_conexion=None):
        super().__init__(parent, name="PaginaTransmision")
        self._principal = principal
        self._gestor = gestor
        self._operaciones = operaciones
        self._al_terminar = al_terminar
        self._al_probar_equipo = al_probar_equipo
        self._al_probar_conexion = al_probar_conexion
        self._puerto_ocupado_avisado = False
        self._leer_config()
        self._escena_al_aire = ""
        self._comando = getattr(principal, "_comando_directo", None)
        if self._comando is None:
            from guyrapu.ui.comando_directo import ComandoDirecto
            self._comando = ComandoDirecto(principal)
        self._crear_controles()
        self._directo = DirectoPanel(
            self, self.btn_directo, self._comando, self._al_cambiar_directo)
        self._enlazar_eventos()

    def _leer_config(self):
        config = getattr(self._principal, "_config", None) or {}
        self._usuario_tiktok = config.get("tiktok_usuario", "") or ""
        self._destino_guardado = config.get("transmision_destino", "") or ""

    def _crear_controles(self):
        filas_ajuste.declarar(self, margen=0, ancho_rotulo=ANCHO_FRASE)
        exterior = wx.BoxSizer(wx.VERTICAL)
        caja = wx.BoxSizer(wx.VERTICAL)
        self._crear_grupo_directo(caja)
        self._crear_grupo_antes_de_transmitir(caja)
        self._crear_grupo_restream(caja)
        exterior.Add(caja, 1, wx.EXPAND | wx.TOP | wx.BOTTOM, 12)
        self.SetSizer(exterior)
        self.acciones = (self.btn_directo, self.btn_probar_equipo,
                         self.btn_probar_conexion, self.btn_restream)

    def _agregar_fila(self, caja, texto, control):
        frase = wx.StaticText(self, label=texto)
        formulario.agregar_fila(caja, frase, control)
        return frase

    def _crear_grupo_directo(self, contenido):
        interior = formulario.agregar_seccion(
            contenido, self, _("Directo"))
        etiqueta, nombre = transmision_directa.etiqueta(False)
        self.btn_directo = boton(self, etiqueta, nombre)
        self._frase_directo = self._agregar_fila(
            interior, transmision_directa.explicacion(False), self.btn_directo)
        tema.boton_principal(self.btn_directo)

    def _crear_grupo_antes_de_transmitir(self, contenido):
        interior = formulario.agregar_seccion(
            contenido, self, _("Antes de transmitir"))
        self.btn_probar_equipo = boton(
            self, _("Probar e&quipo…"), _("Probar equipo…"))
        self.btn_probar_conexion = boton(
            self, _("Probar co&nexión…"), _("Probar conexión…"))
        self._agregar_fila(
            interior,
            _("Graba unos segundos para comprobar si el perfil en uso "
              "funciona bien en este equipo."),
            self.btn_probar_equipo)
        self._agregar_fila(
            interior,
            _("Hace un directo privado en YouTube, que nadie ve, para "
              "medir la conexión."),
            self.btn_probar_conexion)

    def _crear_grupo_restream(self, contenido):
        interior = formulario.agregar_seccion(
            contenido, self, _("Varias plataformas"))
        self.btn_restream = boton(
            self, pgettext("pestaña Transmisión", "Re&stream…"),
            _("Restream…"))
        self._agregar_fila(
            interior,
            _("Transmite a varias plataformas a la vez con una cuenta de "
              "Restream."),
            self.btn_restream)

    def _enlazar_eventos(self):
        self.btn_probar_equipo.Bind(wx.EVT_BUTTON, self._probar_equipo)
        self.btn_probar_conexion.Bind(wx.EVT_BUTTON, self._probar_conexion)
        self.btn_restream.Bind(wx.EVT_BUTTON, self._abrir_restream)

    def destino_actual(self):
        perfiles = ganchos.cargar_perfiles()
        return transmitir.destino_obs(self._destino_guardado, perfiles) or ""

    def _microfono_preferido(self):
        try:
            return gui_microfono.microfono_preferido(self._principal)
        except Exception:
            return ""

    def _al_cambiar_directo(self, foco=None):
        self._leer_config()
        self._actualizar_frase_directo()
        self._aplicar_visibilidad()
        self._refrescar_estado()

    def _actualizar_frase_directo(self):
        texto = transmision_directa.explicacion(
            self._directo.transmitiendo, self._directo.deteniendo)
        if self._frase_directo.GetLabel() != texto:
            self._frase_directo.SetLabel(texto)

    def _aplicar_visibilidad(self):
        self.Layout()

    def _en_hilo(self, funcion, al_terminar=None):
        self._operaciones.en_hilo(funcion, al_terminar)

    def cargar(self, datos):
        """Pone el estado inicial que leyó la ventana."""
        self._aplicar_datos(datos)

    def enfocar_inicial(self):
        self.btn_directo.SetFocus()

    def cerrar_directo(self):
        self._directo.cerrar()

    def _refrescar_estado(self, anunciar_titular=False):
        destino = self.destino_actual()
        preferido = self._microfono_preferido()
        self._en_hilo(
            lambda: consultas_transmision.leer_estado(
                self._gestor, destino, preferido),
            lambda datos: self._estado_leido(datos, anunciar_titular))

    def _estado_leido(self, datos, anunciar_titular=False):
        self._aplicar_datos(datos)
        if anunciar_titular:
            anunciar(self._resumen(datos).titular)
        if self._al_terminar is not None:
            self._al_terminar()

    def _resumen(self, datos):
        escena = getattr(datos, "al_aire", "") or getattr(datos, "escena", "")
        return resumir(
            self.destino_actual(), datos.transmision, datos.grabacion,
            escena, datos.microfono, datos.silenciado, datos.problemas)

    def _aplicar_datos(self, datos):
        if not self._directo.deteniendo:
            self._directo.sincronizar(
                bool(datos.transmision.get("outputActive", False)))
        escena = getattr(datos, "al_aire", "") or getattr(datos, "escena", "")
        self._escena_al_aire = escena
        self._aplicar_visibilidad()
        self.sincronizar_chat(datos)

    def sincronizar_chat(self, datos):
        """Enciende o apaga el servicio según lo que OBS tenga en ese momento.

        Lo llaman todas las lecturas de estado del panel. Encender o apagar
        solo no anuncia nada y no mueve el foco.
        """
        accion = chat_en_video.decidir(
            bool(getattr(datos, "tiene_chat", False)),
            overlay_servidor.esta_encendido(),
            bool(getattr(self._gestor, "conectado", False)))
        if accion == chat_en_video.ENCENDER:
            self._encender_chat()
        elif accion == chat_en_video.APAGAR:
            self._apagar_chat()

    def _encender_chat(self):
        config = getattr(self._principal, "_config", None) or {}
        puerto = chat_en_video.puerto_del_panel(config)
        overlay_servidor.fijar_diseno(config.get("overlay_diseno_chat"))
        try:
            overlay_servidor.encender(puerto)
        except overlay_servidor.OverlayPuertoOcupadoError:
            self._avisar_puerto_ocupado(puerto)
            return
        self._guardar_chat_activo(True)
        diagnostico.crear_hilo(
            obs_panel_recarga.recargar_fuente_panel, "RecargarPanelObs").start()

    def _apagar_chat(self):
        overlay_servidor.apagar()
        self._guardar_chat_activo(False)

    def _guardar_chat_activo(self, activo):
        config = getattr(self._principal, "_config", None)
        if config is not None:
            config["overlay_activo"] = bool(activo)
        from guyrapu.ui import gui as _gui
        _gui.guardar_opcion(_gui.RUTA_CONFIG, "overlay", "activo",
                            "true" if activo else "false")

    def _avisar_puerto_ocupado(self, puerto):
        if self._puerto_ocupado_avisado:
            return
        self._puerto_ocupado_avisado = True
        sound_player.reproducir("error")
        anunciar(_("No se pudo activar el chat en el vídeo: el puerto {puerto} "
                   "está en uso. Cámbialo en Preferencias, categoría "
                   "OBS.").format(puerto=puerto))

    def _probar_equipo(self, event):
        self._al_probar_equipo()

    def _probar_conexion(self, event):
        self._al_probar_conexion()

    def _abrir_restream(self, event):
        menu_transmision.abrir_restream(self._principal)
