# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada lista de Restream, pura y sin wx."""

from __future__ import annotations

from guyrapu.core.idioma import _
from guyrapu.restream import eventos as eventos_restream
from guyrapu.restream import resumen_cuenta
from guyrapu.restream.perfiles import texto_orientacion
from guyrapu.ui.skin.filas import Fila


def destino(canal) -> Fila:
    """Nombre del canal, debajo la plataforma y la nota si está desactivado."""
    return Fila(
        canal.nombre, canal.plataforma, "", "", "",
        "" if canal.activo else _("Desactivado"))


def evento(evento, tipo=eventos_restream.TIPO_PROXIMOS, zona=None) -> Fila:
    """Título, debajo el momento del tipo y, si pasó, la fecha a la derecha."""
    if tipo == eventos_restream.TIPO_PROXIMOS:
        if evento.programado is None:
            detalle = _("Sin programar")
        else:
            detalle = _("Programado para {fecha}").format(
                fecha=eventos_restream.fecha_hora(evento.programado, zona))
        return Fila(evento.titulo, detalle)
    if tipo == eventos_restream.TIPO_EN_DIRECTO:
        hora = eventos_restream.hora(
            evento.empezado or evento.programado, zona)
        detalle = (_("En directo desde {hora}").format(hora=hora)
                   if hora else _("En directo"))
        return Fila(evento.titulo, detalle, "", "", "acento")
    inicio = evento.empezado or evento.programado or evento.terminado
    return Fila(
        evento.titulo,
        _("Duró {duracion}").format(
            duracion=eventos_restream.duracion(evento)),
        eventos_restream.fecha_hora(inicio, zona))


def perfil(perfil, nombres=None, leidos=False) -> Fila:
    """Nombre, debajo sus destinos, a la derecha la orientación y la falta."""
    conocidos, faltan = resumen_cuenta.conocidos_y_faltantes(perfil, nombres)
    if conocidos:
        detalle = ", ".join(conocidos)
    elif not perfil.canales and not perfil.youtube:
        detalle = _("Sin destinos")
    else:
        detalle = ""
    if leidos and faltan == 1:
        nota = _("Falta un destino")
    elif leidos and faltan > 1:
        nota = _("Faltan {n} destinos").format(n=faltan)
    else:
        nota = ""
    return Fila(
        perfil.nombre, detalle, texto_orientacion(perfil.orientacion),
        "", "", nota)
