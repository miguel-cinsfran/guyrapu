# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los últimos avisos de Guyrapu, solo en memoria, del más nuevo al más viejo.

No escribe en disco ni sobrevive al cierre: guarda texto, hora y si era un
error para que se puedan volver a leer o copiar.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

MAX_AVISOS = 50
FORMATO_HORA = "%H:%M:%S"


@dataclass(frozen=True, slots=True)
class Aviso:
    texto: str
    hora: str
    error: bool = False


_avisos: list[Aviso] = []


def registrar(texto: str, error: bool = False, ahora=None) -> Aviso:
    """Guarda un aviso al principio, con su hora.

    Si repite el último, actualiza la hora en vez de duplicarlo. Si la lista
    pasa de cincuenta, descarta el más viejo.
    """
    texto = str(texto)
    momento = datetime.now() if ahora is None else ahora
    hora = momento.strftime(FORMATO_HORA)
    if _avisos and _avisos[0].texto == texto:
        aviso = Aviso(texto, hora, bool(error) or _avisos[0].error)
        _avisos[0] = aviso
        return aviso
    aviso = Aviso(texto, hora, bool(error))
    _avisos.insert(0, aviso)
    del _avisos[MAX_AVISOS:]
    return aviso


def recientes() -> list[Aviso]:
    """Los avisos guardados, del más nuevo al más viejo."""
    return list(_avisos)


def limpiar() -> None:
    """Vacía la lista; se usa al abrir la aplicación y en las pruebas."""
    _avisos.clear()
