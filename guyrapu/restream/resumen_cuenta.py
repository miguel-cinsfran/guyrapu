# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Textos del resumen de Cuenta y de la fila de un perfil de Restream.

Puro: no habla con la red ni con wx. Recibe la cuenta, los destinos y los
perfiles ya leídos, y normaliza los destinos que le llegan a la ventana.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.restream.perfiles import texto_orientacion

TONO_NORMAL = "normal"
TONO_AVISO = "aviso"
TONO_APAGADO = "apagado"

# Traductores: la lista Estado de la cuenta sin cuenta conectada.
TEXTO_SIN_CUENTA = N_(
    "Conecta tu cuenta. Así puedes elegir los destinos y armar perfiles.")
_NINGUNO_DESTINOS = N_("Ninguno. Agrégalos en la pestaña Destinos.")
_NINGUNO_PERFILES = N_("Ninguno. Créalos en la pestaña Perfiles.")


@dataclass(frozen=True)
class FilaCuenta:
    """Un dato de la cuenta: lo que se lee y lo que se dibuja."""

    nombre: str
    valor: str
    texto: str
    atencion: bool = False


def filas(conectada, nombre, destinos, perfiles, youtube="", errores=()):
    """Una fila por dato de la cuenta; los avisos van al final."""
    resultado = []
    if conectada:
        resultado.append(_fila(_("Cuenta"), nombre or _("Conectada")))
        activos = [destino for destino in destinos if destino.activo]
        apagados = [destino for destino in destinos if not destino.activo]
        resultado.extend(_fila_de_destino(destino)
                         for destino in activos + apagados)
        if not destinos:
            resultado.append(_fila(_("Destinos"), _(_NINGUNO_DESTINOS)))
        resultado.append(_fila(
            _("Perfiles"), str(perfiles) if perfiles else _(_NINGUNO_PERFILES)))
        if youtube:
            resultado.append(_fila(_("YouTube"), youtube))
    resultado.extend(_fila(_("Aviso"), error, atencion=True)
                     for error in errores if error)
    return tuple(resultado)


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


def _fila(nombre, valor, atencion=False):
    return FilaCuenta(nombre, valor, f"{nombre}: {valor}", atencion)


def _fila_de_destino(destino):
    if destino.activo:
        valor, texto = _("Activo"), _("{destino}, activo")
    else:
        valor, texto = _("Desactivado"), _("{destino}, desactivado")
    return FilaCuenta(destino.texto, valor,
                      texto.format(destino=destino.texto))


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
