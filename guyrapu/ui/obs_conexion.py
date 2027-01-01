# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestra en el Panel de OBS el estado de la conexión."""

from __future__ import annotations

import wx

from guyrapu.capture import redaccion
from guyrapu.obs import estado_panel
from guyrapu.ui import boton_motivo
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta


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
            fijar_vacio(vacio)
        for control in pagina.acciones:
            if control is ventana._pagina_general.btn_actualizar:
                continue
            base = getattr(control, "_etiqueta_base", None)
            if base is None:
                continue
            control._motivo = motivo
            if isinstance(control, wx.Button):
                boton_motivo.poner(control, base, motivo)
                etiqueta = control.GetLabel()
            else:
                etiqueta = redaccion.etiqueta_con_motivo(base, motivo)
                control.SetLabel(etiqueta)
                # La casilla no crece: con el motivo a la vista se cortaría.
                control._rotulo_visible = base if motivo else ""
                control.SetToolTip(motivo)
                control.Refresh(False)
            nombre = nombre_de_etiqueta(etiqueta)
            if not motivo and getattr(control, "_nombre_base", None):
                nombre = control._nombre_base
            control.SetName(nombre)
    if conexion == estado_panel.CONEXION_CONECTADO:
        ventana._pagina_general.fijar_conexion(True)
        return
    ventana._franja.mostrar(None, None, conexion)
    if conexion == estado_panel.CONEXION_CONECTANDO:
        ventana._pagina_general.mostrar_aviso(vacio)
    else:
        ventana._pagina_general.fijar_conexion(False)
