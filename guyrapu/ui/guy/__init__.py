# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Guy, el pájaro campana que vive en la rama de Guyrapu."""


def pasos(ini, paso, *vs, c="s"):
    """Pistas de valores uniformemente separados en el tiempo."""
    return [(ini + paso * i, v, c) for i, v in enumerate(vs)]
