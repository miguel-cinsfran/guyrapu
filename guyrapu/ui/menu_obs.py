# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Menú OBS de la barra principal.

Qué comandos de OBS tiene la barra y cómo se mantiene al día su estado.
"""

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.obs import obs_entradas_audio, obs_lanzador
from guyrapu.ui import (
    camara_atajos, comando_cerrar_obs, diseno_atajo, encuadre_camara,
    escena_atajos, menu_iconos)
from guyrapu.ui.accesibilidad import anunciar

logger = diagnostico.obtener_logger(__name__)


def mostrar_obs() -> None:
    """Trae al frente la ventana principal de OBS, si está abierto."""
    from guyrapu.obs import obs_ventana
    texto = obs_ventana.mostrar()
    if texto:
        anunciar(texto)


def cerrar_obs() -> None:
    """Cierra OBS sin forzarlo, desde el menú y el panel."""
    comando_cerrar_obs.cerrar(anunciar)


def abrir_obs(frame) -> None:
    """Abre el panel de OBS en su pestaña General."""
    from guyrapu.ui import obs_ventana

    obs_ventana.abrir_obs(
        frame, frame, pestana=obs_ventana.PESTANA_GENERAL)


def _agregar_encuadre(frame, m):
    """La sección de la cámara: mostrarla, anunciar el encuadre y avisarlo."""
    frame.mi_camara_visible = m.Append(
        wx.ID_ANY,
        _("Mo&strar u ocultar la cámara") + frame._accel("camara_visible"))
    frame.mi_anunciar_encuadre = m.Append(
        wx.ID_ANY, _("Anunciar en&cuadre de cámara") + frame._accel("anunciar_encuadre"))
    frame.mi_avisos_encuadre = m.AppendCheckItem(
        wx.ID_ANY,
        _("A&visar si el rostro queda fuera del encuadre")
        + frame._accel("avisos_encuadre"))
    frame.mi_avisos_encuadre.Check(bool(frame._config.get("avisar_encuadre", False)))
    frame._bind_menu(frame.mi_anunciar_encuadre,
                     encuadre_camara.anunciar_encuadre, frame)
    frame._bind_menu(frame.mi_avisos_encuadre,
                     encuadre_camara.alternar_avisos, frame)
    frame._bind_menu(frame.mi_camara_visible,
                     camara_atajos.alternar_camara, frame)
    encuadre_camara.sincronizar(frame)


def _agregar_comandos(m, frame):
    """Arma los comandos del menú OBS en su orden."""
    frame.mi_obs_instalar = None
    if not obs_lanzador.ruta_obs():
        frame.mi_obs_instalar = m.Append(
            wx.ID_ANY, _("Insta&lar OBS…"))
    frame.mi_obs_panel = m.Append(
        wx.ID_ANY, _("Panel de &OBS…") + frame._accel("abrir_obs"))
    frame.mi_mostrar_obs = m.Append(
        wx.ID_ANY, _("Mos&trar OBS") + frame._accel("mostrar_obs"))
    frame.mi_obs_cerrar = m.Append(wx.ID_ANY, _("C&errar OBS"))
    m.AppendSeparator()
    frame.mi_obs_grabar = m.Append(
        wx.ID_ANY,
        _("Iniciar o detener g&rabación") + frame._accel("obs_grabar"))
    menu_iconos.poner(frame.mi_obs_grabar, "record-fill")
    frame.mi_obs_pausar_grabacion = m.Append(
        wx.ID_ANY,
        _("Pa&usar o reanudar grabación") + frame._accel("obs_pausar_grabacion"))
    frame.mi_obs_guardar_clip = m.Append(
        wx.ID_ANY, _("Guardar cl&ip") + frame._accel("guardar_clip"))
    m.AppendSeparator()
    frame.mi_obs_volver_diseno = m.Append(
        wx.ID_ANY,
        _("Volver a aplicar el &diseño")
        + frame._accel("diseno_volver_a_aplicar"))
    mi_escena = m.Append(
        wx.ID_ANY, _("Descri&bir escena de OBS") + frame._accel("describir_escena"))
    frame._bind_menu(mi_escena, frame._describir_escena)
    frame.mi_obs_micro = m.AppendCheckItem(
        wx.ID_ANY, _("Silenciar &micrófono de OBS") + frame._accel("obs_micro"))
    m.AppendSeparator()
    _agregar_encuadre(frame, m)
    m.AppendSeparator()
    frame.mi_avisos_sobrecarga = m.AppendCheckItem(
        wx.ID_ANY,
        _("&Avisar si OBS se sobrecarga") + frame._accel("avisos_sobrecarga"))
    frame.mi_avisos_sobrecarga.Check(
        bool(frame._config.get("avisar_sobrecarga", True)))


def construir(frame, mb):
    m = wx.Menu()
    _agregar_comandos(m, frame)
    mb.Append(m, _("&OBS"))
    _enlazar(frame, m)
    if getattr(frame, "_camara_atajos", None) is None:
        frame._camara_atajos = camara_atajos.CamaraAtajos(frame)
    if getattr(frame, "_escena_atajos", None) is None:
        frame._escena_atajos = escena_atajos.EscenaAtajos(frame)


def _enlazar(frame, m):
    """Conecta el menú OBS ya armado con sus manejadores."""
    from guyrapu.ui import comandos_clips
    from guyrapu.ui import comandos_grabacion
    from guyrapu.ui import instalar_obs
    frame.Bind(wx.EVT_MENU, frame._on_obs_micro, frame.mi_obs_micro)
    frame.Bind(wx.EVT_MENU_OPEN, lambda e: _al_abrir_obs(frame, m, e))
    if frame.mi_obs_instalar is not None:
        frame._bind_menu(frame.mi_obs_instalar, instalar_obs.abrir, frame)
    frame._bind_menu(frame.mi_obs_panel, abrir_obs, frame)
    frame._bind_menu(frame.mi_obs_volver_diseno,
                     diseno_atajo.volver_a_aplicar, frame)
    frame._bind_menu(frame.mi_mostrar_obs, mostrar_obs)
    frame._bind_menu(frame.mi_obs_cerrar, cerrar_obs)
    frame._bind_menu(frame.mi_obs_grabar,
                     comandos_grabacion.alternar_grabacion, frame)
    frame._bind_menu(frame.mi_obs_pausar_grabacion,
                     comandos_grabacion.alternar_pausa_grabacion, frame)
    frame._bind_menu(frame.mi_obs_guardar_clip,
                     comandos_clips.guardar_clip, frame)
    frame._bind_menu(frame.mi_avisos_sobrecarga,
                     frame._alternar_aviso_sobrecarga)


def _quitar_instalar(frame, menu):
    """Quita Instalar OBS del menú cuando OBS ya quedó instalado."""
    item = getattr(frame, "mi_obs_instalar", None)
    if item is None or not obs_lanzador.ruta_obs():
        return
    try:
        menu.Remove(item)
    except Exception as error:
        logger.debug("no se pudo quitar Instalar OBS del menú: %s", error)
        return
    frame.mi_obs_instalar = None


def _al_abrir_obs(frame, menu, evento):
    evento.Skip()
    if evento.GetMenu() is not menu:
        return
    _quitar_instalar(frame, menu)
    if getattr(frame, "_consultando_micro", False):
        return
    frame._consultando_micro = True
    preferido = frame._config.get("obs_microfono", "")
    def _consultar():
        try:
            estado = obs_entradas_audio.estado_microfono(preferido)
        finally:
            frame._consultando_micro = False
        if estado is not None:
            wx.CallAfter(frame.mi_obs_micro.Check, estado)
    diagnostico.crear_hilo(_consultar, "MicrofonoEstado").start()
