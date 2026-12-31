# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que se lee y se oye de los resultados de Buscar en Guyrapu."""

from __future__ import annotations

from guyrapu.core.idioma import N_, _

# Traductores: estado de un comando que no se puede usar ahora.
NO_DISPONIBLE = N_("No disponible ahora")


def texto_resultado(resultado) -> str:
    partes = [resultado.nombre, resultado.lugar]
    estado = resultado.estado if resultado.disponible else _(NO_DISPONIBLE)
    if estado:
        partes.append(estado)
    if resultado.atajo:
        partes.append(resultado.atajo)
    return ", ".join(partes)


# Traductores: posición en la lista; {fila} es el resultado y {n} de {total}.
POSICION = N_("{fila}, {n} de {total}")


def texto_con_posicion(resultado, indice, total) -> str:
    return _(POSICION).format(
        fila=texto_resultado(resultado), n=indice + 1, total=total)


def texto_resultados(cantidad: int) -> str:
    cantidad = max(0, int(cantidad))
    return (_("1 resultado") if cantidad == 1
            else _("{n} resultados").format(n=cantidad))


def texto_sin_nada(texto: str) -> str:
    return _("No hay nada con «{texto}»").format(
        texto=str(texto or "").strip())
