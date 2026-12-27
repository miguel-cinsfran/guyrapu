# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde guarda Guyrapu el perfil de Edge para escribir en TikTok.

Una sola razón para cambiar: la ubicación del perfil propio que usa la
sesión y la escritura de mensajes. Vive aparte de `paths` para que ese
módulo, ya en su tope de líneas, no crezca.
"""

from __future__ import annotations

from guyrapu.core import paths


def perfil():
    """La carpeta del perfil de Edge que guarda la sesión de TikTok."""
    return paths.carpeta_datos() / "tiktok-edge"
