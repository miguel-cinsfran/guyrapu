# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué datos tiene una entrada del catálogo de ajustes de config.ini.

La forma del ajuste y el origen de sus opciones viven acá, aparte de las
entradas por categoría. Cambia solo cuando cambia lo que se sabe de un ajuste.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Ajuste:
    """Lo que se conoce de un ajuste de config.ini."""

    seccion: str
    clave: str
    en_memoria: str
    tipo: type
    minimo: int | float | None = None
    maximo: int | float | None = None
    opciones: tuple[str, ...] | None = None
    rotulo: str = ""
    categoria: str = ""
    escala: int | None = None
    fuente: str | None = None


# De dónde salen las opciones que no se fijan en el catálogo. Instalar una
# voz cambia la lista, así que las resuelve la interfaz al pedirlas.
FUENTE_MOTORES_PRINCIPAL = "motores_principales"
FUENTE_MOTORES_SECUNDARIA = "motores_secundaria"
FUENTE_VOCES_PRINCIPAL = "voces_principales"
FUENTE_VOCES_SECUNDARIA = "voces_secundaria"
FUENTE_PROVEEDORES_IA = "proveedores_ia"
FUENTE_MODELOS_IA = "modelos_ia"
FUENTE_DISENOS_CHAT = "disenos_chat"
