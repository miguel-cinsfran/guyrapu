# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué estilo de aviso usa un tipo que sigue al diseño del chat.

Sin wx, sin red y sin OBS. Su única razón para cambiar es completar los
predeterminados que nadie marcó a partir del diseño del chat guardado.
"""

from __future__ import annotations

from guyrapu.core import config, paths, rutas_escena
from guyrapu.obs import disenos_chat, disenos_chat_propios, estilos_aviso


def resolver(marcados, diseno, propios=()) -> dict:
    """Completa con el estilo del diseño los tipos que no tienen uno marcado."""
    de_fabrica = disenos_chat.por_clave(diseno, propios).estilo_avisos
    marcados = marcados or {}
    return {tipo: marcados.get(tipo) or de_fabrica
            for tipo, _nombre in estilos_aviso.TIPOS}


def predeterminados() -> dict:
    """Los predeterminados de cada tipo, ya resueltos con el diseño guardado."""
    marcados = estilos_aviso.cargar_por_tipo(paths.estilos_avisos())
    diseno = config.cargar_configuracion()["overlay_diseno_chat"]
    propios = disenos_chat_propios.cargar(rutas_escena.disenos_chat_propios())
    return resolver(marcados, diseno, propios)
