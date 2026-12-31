# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se escribe el lugar de una ventana y dónde cabe en las pantallas.

Módulo puro, sin wx: una sola razón para cambiar, el texto
`x,y,ancho,alto,maximizada` y la cuenta que lo encaja en un área útil.
La posición va en píxeles de pantalla y el tamaño en píxeles independientes
de la escala; la escala de la pantalla destino lo devuelve a píxeles reales.
"""

from __future__ import annotations

from dataclasses import dataclass

SECCION = "ventanas"
CLAVES = (
    "principal", "musica", "obs", "interaccion", "preferencias",
    "descargas", "ia", "historial",
)


@dataclass(frozen=True)
class Lugar:
    x: int
    y: int
    ancho: int
    alto: int
    maximizada: bool


@dataclass(frozen=True)
class Pantalla:
    x: int
    y: int
    ancho: int
    alto: int
    escala: float = 1.0


def escribir(lugar: Lugar) -> str:
    """El lugar como `x,y,ancho,alto,maximizada`."""
    return "{},{},{},{},{}".format(
        lugar.x, lugar.y, lugar.ancho, lugar.alto,
        "true" if lugar.maximizada else "false")


def leer(texto: str | None) -> Lugar | None:
    """El lugar guardado en el texto, o None si está vacío o roto."""
    if not texto:
        return None
    partes = [parte.strip() for parte in texto.split(",")]
    if len(partes) != 5:
        return None
    try:
        x, y, ancho, alto = (int(parte) for parte in partes[:4])
    except ValueError:
        return None
    if ancho <= 0 or alto <= 0:
        return None
    valor = partes[4].lower()
    if valor in ("true", "1"):
        maximizada = True
    elif valor in ("false", "0"):
        maximizada = False
    else:
        return None
    return Lugar(x, y, ancho, alto, maximizada)


def _medidas(lugar: Lugar, pantalla: Pantalla) -> tuple[int, int]:
    escala = pantalla.escala if pantalla.escala > 0 else 1.0
    return (max(1, round(lugar.ancho * escala)),
            max(1, round(lugar.alto * escala)))


def _contiene_titulo(lugar: Lugar, pantalla: Pantalla,
                     alto_titulo: int) -> bool:
    ancho, _alto = _medidas(lugar, pantalla)
    centro_x = lugar.x + ancho // 2
    centro_y = lugar.y + max(1, alto_titulo) // 2
    return (pantalla.x <= centro_x < pantalla.x + pantalla.ancho
            and pantalla.y <= centro_y < pantalla.y + pantalla.alto)


def _encajar(lugar: Lugar, pantalla: Pantalla) -> tuple[int, int, int, int]:
    ancho, alto = _medidas(lugar, pantalla)
    ancho = min(ancho, pantalla.ancho)
    alto = min(alto, pantalla.alto)
    x = min(max(lugar.x, pantalla.x),
            pantalla.x + pantalla.ancho - ancho)
    y = min(max(lugar.y, pantalla.y),
            pantalla.y + pantalla.alto - alto)
    return x, y, ancho, alto


def acomodar(lugar: Lugar, pantallas: list[Pantalla],
             alto_titulo: int = 0) -> tuple[int, int, int, int] | None:
    """El rectángulo `(x, y, ancho, alto)` donde cae, o None si ninguna
    pantalla contiene el centro de su barra de título."""
    for pantalla in pantallas:
        if _contiene_titulo(lugar, pantalla, alto_titulo):
            return _encajar(lugar, pantalla)
    return None
