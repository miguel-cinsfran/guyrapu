# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué dice la lista del chat cuando no tiene mensajes.

Única razón para cambiar: el texto de la fila de vacío y su reconocimiento.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _

# Traductores: única fila del chat sin mensajes; dice qué aparece y cómo se llena.
VACIO_CHAT = N_(
    "No hay mensajes en el chat. Aquí aparecen los mensajes y avisos del directo "
    "a medida que llegan. Conecta un directo para verlos.")

# Traductores: fila del chat sin mensajes con una conexión activa; dice qué aparece.
VACIO_CHAT_CONECTADO = N_(
    "No hay mensajes en el chat. Aquí aparecen los mensajes y avisos del directo "
    "a medida que llegan.")


def es_linea_vacia(texto) -> bool:
    """Reconoce la fila de vacío para no contarla ni leerla como mensaje."""
    return texto in (_(VACIO_CHAT), _(VACIO_CHAT_CONECTADO))


def filas_de_chat(lista) -> list[str]:
    """Solo las filas de la lista que son mensajes, sin la línea de vacío."""
    return [texto for texto in (lista.GetString(i)
                                for i in range(lista.GetCount()))
            if not es_linea_vacia(texto)]


def poner_linea_vacia(lista, conectado: bool = False) -> None:
    """Deja la línea de vacío elegida cuando el chat no tiene mensajes.

    Si la lista ya muestra una línea de vacío, solo reemplaza su texto para
    no mover la selección al conectar o desconectar.
    """
    texto = _(VACIO_CHAT_CONECTADO if conectado else VACIO_CHAT)

    def explica():
        return lista.GetCount() == 1 and es_linea_vacia(lista.GetString(0))

    lista.explica_vacio = explica
    if lista.GetCount() == 0:
        lista.Append(texto)
        lista.SetSelection(0)
    elif lista.GetCount() == 1:
        actual = lista.GetString(0)
        if es_linea_vacia(actual) and actual != texto:
            lista.SetString(0, texto)


def sacar_linea_vacia(lista) -> None:
    """Quita la línea de vacío antes de que entre el primer mensaje."""
    if lista.GetCount() == 1 and es_linea_vacia(lista.GetString(0)):
        lista.Delete(0)
