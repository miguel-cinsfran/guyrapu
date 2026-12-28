# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada mensaje del chat, pura y sin wx."""

from __future__ import annotations

from guyrapu.core import plataformas
from guyrapu.core.idioma import _, ngettext
from guyrapu.core.sonidos_eventos import (
    ROL_MIEMBRO, ROL_MODERADOR, ROL_PROPIETARIO, ROL_VERIFICADO,
)
from guyrapu.core.tipos_mensaje import (
    TIPO_BATALLA, TIPO_BATALLA_FIN, TIPO_COFRE, TIPO_COMPARTIR,
    TIPO_ENCUESTA, TIPO_ENCUESTA_FIN, TIPO_ENTRADA, TIPO_ME_GUSTA,
    TIPO_META, TIPO_MIEMBRO, TIPO_SEGUIR, TIPO_STICKER, TIPO_SUPERCHAT,
    VARIANTE_REGALO, VARIANTE_SUPERFANS,
)
from guyrapu.ui.skin.filas import Fila


def _derecha(registro, con_plataforma) -> str:
    hora = (registro.hora or "")[:5]
    if not con_plataforma:
        return hora
    nombre = plataformas.nombre(registro.plataforma)
    return f"{nombre} {hora}" if nombre and hora else (nombre or hora)


def _rol(rol):
    if rol == ROL_PROPIETARIO:
        # Traductores: nota de la fila del dueño del canal.
        return "shield-check", "acento", _("Propietario")
    if rol == ROL_MODERADOR:
        # Traductores: nota de la fila de quien modera el chat.
        return "shield", "acento", _("Moderador")
    if rol == ROL_VERIFICADO:
        # Traductores: nota de la fila de una cuenta verificada.
        return "check-circle", "", _("Verificado")
    if rol == ROL_MIEMBRO:
        # Traductores: nota de la fila de un miembro del canal.
        return "star", "", _("Miembro")
    return "", "", ""


def _aviso(registro, frase, marca, derecha):
    if registro.autor:
        return Fila(registro.autor, frase, derecha, marca)
    return Fila(frase, "", derecha, marca)


def _entrada(registro, derecha):
    try:
        varios = int(registro.monto) > 1
    except (TypeError, ValueError):
        varios = False
    if varios:
        # Traductores: aviso de varias personas que entraron al directo.
        frase = _("Entraron al directo")
    else:
        # Traductores: aviso de una persona que entró al directo.
        frase = _("Entró al directo")
    return _aviso(registro, frase, "", derecha)


def _cofre(registro, derecha):
    if registro.monto == VARIANTE_SUPERFANS:
        # Traductores: aviso de una caja de superfans enviada al directo.
        frase = _("Envió una caja de superfans")
    else:
        # Traductores: aviso de un cofre enviado al directo.
        frase = _("Envió un cofre")
    return _aviso(registro, frase, "gift", derecha)


def _me_gusta(registro, derecha):
    try:
        cuantos = int(registro.monto)
    except (TypeError, ValueError):
        cuantos = 1
    # Traductores: aviso de me gusta; {n} es cuántos dio la persona.
    frase = ngettext("Dio 1 me gusta", "Dio {n} me gusta",
                     cuantos).format(n=cuantos)
    return _aviso(registro, frase, "heart", derecha)


def fila_de(registro, texto, con_plataforma):
    """Arma la fila dibujada de un registro del chat."""
    derecha = _derecha(registro, con_plataforma)
    tipo = registro.tipo
    if tipo in (TIPO_SUPERCHAT, TIPO_STICKER) and registro.monto:
        if tipo == TIPO_STICKER:
            # Traductores: detalle de un sticker con importe.
            detalle = _("Envió un sticker")
        else:
            detalle = texto
        return Fila(registro.autor, detalle, derecha, "coin", "dinero",
                    registro.monto)
    if tipo == TIPO_MIEMBRO:
        if registro.monto == VARIANTE_REGALO:
            # Traductores: nota de una suscripción de regalo.
            nota = _("Suscripción de regalo")
            return Fila(registro.autor, "", derecha, "gift", "miembro",
                        nota)
        # Traductores: nota de un miembro nuevo del canal.
        nota = _("Miembro nuevo")
        return Fila(registro.autor, "", derecha, "star", "miembro", nota)
    if tipo == TIPO_ENTRADA:
        return _entrada(registro, derecha)
    if tipo == TIPO_SEGUIR:
        # Traductores: aviso de que alguien sigue el canal.
        return _aviso(registro, _("Sigue el canal"), "user-plus", derecha)
    if tipo == TIPO_COMPARTIR:
        # Traductores: aviso de que alguien compartió el directo.
        return _aviso(registro, _("Compartió el directo"), "", derecha)
    if tipo == TIPO_COFRE:
        return _cofre(registro, derecha)
    if tipo == TIPO_ME_GUSTA:
        return _me_gusta(registro, derecha)
    if tipo in (TIPO_ENCUESTA, TIPO_ENCUESTA_FIN, TIPO_META,
                TIPO_BATALLA, TIPO_BATALLA_FIN):
        return Fila(texto, "", derecha)
    marca, tono, nota = _rol(registro.rol)
    return Fila(registro.autor, texto, derecha, marca, tono, nota)
