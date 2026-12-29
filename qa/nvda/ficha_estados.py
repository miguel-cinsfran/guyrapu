# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los nombres de los estados que Windows entrega como una máscara de bits."""

from __future__ import annotations

_ESTADOS_MSAA = (
    (0x1, "UNAVAILABLE"), (0x2, "SELECTED"), (0x4, "FOCUSED"),
    (0x10, "CHECKED"), (0x20, "MIXED"), (0x40, "READONLY"),
    (0x80, "HOTTRACKED"), (0x100, "DEFAULT"), (0x200, "EXPANDED"),
    (0x400, "COLLAPSED"), (0x800, "BUSY"), (0x1000, "FLOATING"),
    (0x2000, "MARQUEED"), (0x4000, "ANIMATED"), (0x8000, "INVISIBLE"),
    (0x10000, "OFFSCREEN"), (0x20000, "SIZEABLE"),
    (0x40000, "MOVEABLE"), (0x80000, "SELFVOICING"),
    (0x100000, "FOCUSABLE"), (0x200000, "SELECTABLE"),
    (0x400000, "LINKED"), (0x800000, "TRAVERSED"),
    (0x1000000, "MULTISELECTABLE"), (0x2000000, "EXTSELECTABLE"),
    (0x4000000, "ALERT_LOW"), (0x8000000, "ALERT_MEDIUM"),
    (0x10000000, "ALERT_HIGH"), (0x20000000, "PROTECTED"),
    (0x40000000, "HASPOPUP"),
)


def estados_de(mascara) -> list[str]:
    """Los nombres MSAA de la máscara, ordenados y sin FOCUSED."""
    if not isinstance(mascara, int):
        return []
    return sorted(
        nombre for bit, nombre in _ESTADOS_MSAA
        if mascara & bit and nombre != "FOCUSED")
