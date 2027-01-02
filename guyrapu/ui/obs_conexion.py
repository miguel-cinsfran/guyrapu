# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestra en el Panel de OBS el estado de la conexión."""

from __future__ import annotations

import wx

from guyrapu.capture import redaccion
from guyrapu.obs import estado_panel
from guyrapu.ui import boton_motivo
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preferencias_comun import mostrar_control, nombre_de_etiqueta


def _vacio_de(ventana, pagina, conexion):
    """Las listas de Escena dicen cómo conectar; las demás, lo de General."""
    if pagina is ventana._pagina_escena:
        return estado_panel.texto_lista(conexion, estado_panel.LUGAR_ESCENAS)
    if pagina is ventana._pagina_fuentes:
        return estado_panel.texto_lista(conexion, estado_panel.LUGAR_FUENTES)
    return estado_panel.texto_lista(conexion)


def _mostrar_conectar(pagina, conexion):
    """Sin conexión, Conectar ocupa el lugar de Cambiar escena."""
    conectar, cambiar = pagina.btn_conectar, pagina.btn_cambiar
    if conexion == estado_panel.CONEXION_SIN_CONEXION:
        mostrar_control(conectar, True, cambiar)
        mostrar_control(cambiar, False, conectar)
    else:
        mostrar_control(cambiar, True, conectar)
        mostrar_control(conectar, False, cambiar)


def _poner_boton(boton, base, motivo):
    """Rotula el botón sin que se achique: gana el mayor de ambos anchos."""
    ancho = getattr(boton, "_ancho_fijo", 0)
    boton_motivo.poner(boton, base, motivo)
    if ancho:
        minimo = boton.GetMinSize()
        ancho = max(ancho, minimo.width)
        boton.SetMinSize((ancho, minimo.y))
        boton.SetMaxSize((ancho, -1))


def aplicar_conexion(ventana, conexion):
    """Pone en la franja, las listas, General y los botones el estado actual."""
    vacio = estado_panel.texto_lista(conexion)
    motivo = ""
    if conexion == estado_panel.CONEXION_SIN_CONEXION:
        motivo = estado_panel.titular_conexion(conexion)
    paginas = (ventana._pagina_transmision, ventana._pagina_escena,
               ventana._pagina_audio, ventana._pagina_grabacion,
               ventana._pagina_perfiles, ventana._pagina_fuentes,
               ventana._pagina_general)
    for pagina in paginas:
        fijar_vacio = getattr(pagina, "fijar_vacio", None)
        if fijar_vacio is not None:
            fijar_vacio(_vacio_de(ventana, pagina, conexion))
        for control in pagina.acciones:
            if control is ventana._pagina_general.btn_actualizar:
                continue
            base = getattr(control, "_etiqueta_base", None)
            if base is None:
                continue
            control._motivo = motivo
            if isinstance(control, wx.Button):
                _poner_boton(control, base, motivo)
                etiqueta = control.GetLabel()
            else:
                etiqueta = redaccion.etiqueta_con_motivo(base, motivo)
                control.SetLabel(etiqueta)
                # La casilla no crece: con el motivo a la vista se cortaría.
                control._rotulo_visible = base if motivo else ""
                control.SetToolTip(motivo)
                control.Refresh(False)
            nombre_base = getattr(control, "_nombre_base", None)
            if nombre_base:
                # Dos botones dicen «Agregar…» a la vista: SetName no le llega
                # a NVDA, que leería el rótulo y no qué agrega cada uno.
                nombre_accesible(control, nombre_de_etiqueta(
                    redaccion.etiqueta_con_motivo(nombre_base, motivo)))
            else:
                control.SetName(nombre_de_etiqueta(etiqueta))
    _mostrar_conectar(ventana._pagina_escena, conexion)
    if conexion == estado_panel.CONEXION_CONECTADO:
        ventana._pagina_general.fijar_conexion(True)
        return
    ventana._franja.mostrar(None, None, conexion)
    if conexion == estado_panel.CONEXION_CONECTANDO:
        ventana._pagina_general.mostrar_aviso(vacio)
    else:
        ventana._pagina_general.fijar_conexion(False)
