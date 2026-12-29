# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de los cuadros para pedir un texto y elegir de una lista.

Cada muestra se arma sin abrir el cuadro de forma modal.
"""

from __future__ import annotations

from unittest import mock

MUESTRAS = []


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


def _pedir_nombre(datos):
    from guyrapu.ui import pedir_texto

    return pedir_texto.DialogoPedirTexto(
        None, "Agregar fuente", "&Nombre de la fuente:", "Cámara",
        accion="&Agregar")


def _pedir_nombre_con_error(datos):
    from guyrapu.ui import pedir_texto

    cuadro = pedir_texto.DialogoPedirTexto(
        None, "Agregar fuente", "&Nombre de la fuente:", "",
        accion="&Agregar",
        validar=lambda texto: "" if texto.strip() else "Escribe un nombre.")
    with mock.patch.object(pedir_texto, "anunciar"):
        cuadro._al_aceptar(None)
    return cuadro


def _elegir_camara(datos):
    from guyrapu.ui import elegir_de_lista

    return elegir_de_lista.DialogoElegirLista(
        None, "Elegir cámara", "&Cámaras de Windows:",
        ["Cámara integrada", "Cámara USB"], 1, accion="&Elegir")


_registrar("pedir_nombre", "DialogoPedirTexto", "con_datos",
           _pedir_nombre)
_registrar("pedir_nombre_con_error", "DialogoPedirTexto", "con_error",
           _pedir_nombre_con_error)
_registrar("elegir_camara", "DialogoElegirLista", "con_datos",
           _elegir_camara)
