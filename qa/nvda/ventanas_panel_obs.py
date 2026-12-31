# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El Panel de OBS en el carril: la pestaña con que abre y Transmisión."""

from __future__ import annotations

from qa import ventanas_obs

_PANEL = {
    "menu": "OBS > Panel de OBS…",
    "titulo": ventanas_obs.TITULO_VENTANA,
}

ESTADO = {
    **_PANEL,
    "nombre": "obs",
    "primero": "Estado",
    "primero_lista": "Estado",
    # El texto del estado depende de cómo esté OBS en cada PC.
    "valor_variable": ["Estado"],
}

TRANSMISION = {
    **_PANEL,
    "nombre": "obs_transmision",
    "primero": ventanas_obs.ORDEN_TRANSMISION[0],
    "pagina": ventanas_obs.PESTANAS_OBS[ventanas_obs.PESTANA_TRANSMISION],
    "paginas": ventanas_obs.PESTANAS_OBS,
}
