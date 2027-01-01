# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Textos del resumen de Cuenta y de la fila de un perfil de Restream.

Puro: no habla con la red ni con wx. Recibe la cuenta, los destinos y los
perfiles ya leídos, y normaliza los destinos que le llegan a la ventana.
"""

from __future__ import annotations

from guyrapu.core.idioma import _, ngettext
from guyrapu.restream.perfiles import texto_orientacion

TONO_NORMAL = "normal"
TONO_AVISO = "aviso"
TONO_APAGADO = "apagado"


def resumen(conectada, nombre, destinos, perfiles, youtube="", errores=()):
    """El texto de la pestaña Cuenta, con los pasos que faltan."""
    if not conectada:
        lineas = [
            _("Sin cuenta de Restream conectada."),
            _("Restream transmite a varias plataformas a la vez. Conecta la "
              "cuenta para elegir los destinos y armar perfiles."),
        ]
    else:
        lineas = [_cuenta(nombre), *_nombres_de_destinos(destinos),
                  _linea_perfiles(perfiles)]
        paso = _paso(destinos, perfiles)
        if paso:
            lineas.append(paso)
        if youtube:
            lineas.append(youtube)
    lineas.extend(error for error in errores if error)
    return "\n".join(lineas)


def franja(conectada, nombre, destinos, perfiles, youtube="", errores=(),
           trabajo=None):
    """Titular, detalle y tono de la franja de estado de Restream."""
    error = next((texto for texto in errores if texto), "")
    if trabajo == "conectar":
        titular = _("Conectando con Restream…")
        detalle = _("Termina de iniciar sesión en el navegador.")
        tono = TONO_NORMAL
    elif trabajo == "desconectar":
        titular = _("Desconectando de Restream…")
        detalle = ""
        tono = TONO_NORMAL
    elif not conectada:
        titular = _("Sin cuenta de Restream")
        detalle = _("Conéctala para transmitir a varias plataformas a la vez.")
        tono = TONO_APAGADO
    else:
        titular = _("Cuenta de Restream conectada")
        detalle = _cantidades(destinos, perfiles)
        tono = TONO_NORMAL
    if error:
        return titular, error, TONO_AVISO
    return titular, detalle, tono


def _cuenta(nombre):
    if nombre:
        return _("Cuenta conectada: {nombre}.").format(nombre=nombre)
    return _("Cuenta de Restream conectada.")


def _nombres_de_destinos(destinos):
    """Los destinos activos y los desactivados, cada grupo en su línea."""
    activos = [destino.texto for destino in destinos if destino.activo]
    desactivados = [destino.texto for destino in destinos
                    if not destino.activo]
    if activos:
        lineas = [_("Destinos activos: {nombres}.").format(
            nombres=", ".join(activos))]
    else:
        lineas = [_("No hay destinos activos.")]
    if desactivados:
        lineas.append(_("Destinos desactivados: {nombres}.").format(
            nombres=", ".join(desactivados)))
    return lineas


def _linea_perfiles(perfiles):
    return ngettext("{n} perfil", "{n} perfiles", perfiles).format(
        n=perfiles) + "."


def _cantidades(destinos, perfiles):
    total = len(destinos)
    activos = sum(1 for destino in destinos
                  if getattr(destino, "activo", False))
    return _("{destinos}, {activos}. {perfiles}.").format(
        destinos=ngettext("{n} destino", "{n} destinos", total).format(n=total),
        activos=ngettext("{n} activo", "{n} activos", activos).format(
            n=activos),
        perfiles=ngettext("{n} perfil", "{n} perfiles", perfiles).format(
            n=perfiles))


def _paso(destinos, perfiles):
    if not destinos:
        return _("Todavía no hay destinos. Agrégalos en la pestaña Destinos.")
    if not perfiles:
        return _("Todavía no hay perfiles. Créalos en la pestaña Perfiles.")
    return ""


def conocidos_y_faltantes(perfil, nombres=None):
    """Los destinos conocidos del perfil y cuántos faltan por conocer."""
    nombres = nombres or {}
    canales = tuple(perfil.canales)
    conocidos = [nombres[canal] for canal in canales if canal in nombres]
    if perfil.youtube:
        conocidos.append(_("YouTube"))
    faltan = sum(1 for canal in canales if canal not in nombres)
    return conocidos, faltan


def fila_perfil(perfil, nombres=None, leidos=False):
    """La fila de la lista de perfiles con sus destinos por nombre."""
    conocidos, faltan = conocidos_y_faltantes(perfil, nombres)
    partes = [_("{nombre}, {orientacion}").format(
        nombre=perfil.nombre, orientacion=texto_orientacion(perfil.orientacion))]
    if conocidos:
        partes.append(": " + ", ".join(conocidos))
    if not perfil.canales and not perfil.youtube:
        partes.append(_(", sin destinos"))
    elif leidos and faltan == 1:
        partes.append(_(", falta un destino"))
    elif leidos and faltan > 1:
        partes.append(_(", faltan {n} destinos").format(n=faltan))
    return "".join(partes)
