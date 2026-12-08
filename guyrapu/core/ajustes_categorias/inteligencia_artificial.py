# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Inteligencia artificial que se pueden leer y
cambiar.

La app relee `[ia]` del ini en cada consulta, así que basta con que el cambio
quede escrito en config.ini. Las opciones de largo salen de `conversacion`, la
misma fuente de la que `ajustes_ia.LARGOS` se deriva: importar `ajustes_ia`
acá cerraría un import circular con config. Una prueba vigila que no se
separen.
"""

from __future__ import annotations

from guyrapu.ai import conversacion
from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("ia", "proveedor", "ia_proveedor", str,
                  rotulo=N_("Proveedor"),
                  categoria=categorias_preferencias.INTELIGENCIA_ARTIFICIAL,
                  fuente=ajuste.FUENTE_PROVEEDORES_IA),
    ajuste.Ajuste("ia", "modelo", "ia_modelo", str,
                  rotulo=N_("Modelo"),
                  categoria=categorias_preferencias.INTELIGENCIA_ARTIFICIAL,
                  fuente=ajuste.FUENTE_MODELOS_IA),
    ajuste.Ajuste("ia", "largo", "ia_largo", str,
                  opciones=(conversacion.CORTA, conversacion.MEDIA,
                            conversacion.LARGA),
                  rotulo=N_("Extensión de la respuesta"),
                  categoria=categorias_preferencias.INTELIGENCIA_ARTIFICIAL),
    ajuste.Ajuste("ia", "tiempo_espera", "ia_tiempo_espera", int, 10, 300,
                  rotulo=N_("Tiempo de espera en segundos"),
                  categoria=categorias_preferencias.INTELIGENCIA_ARTIFICIAL),
    ajuste.Ajuste("ia", "solo_gratis", "ia_solo_gratis", bool,
                  rotulo=N_("Solo gratuitos"),
                  categoria=categorias_preferencias.INTELIGENCIA_ARTIFICIAL),
    ajuste.Ajuste("ia", "decir_analizando", "ia_decir_analizando", bool,
                  rotulo=N_("Anunciar «Analizando» mientras espera"),
                  categoria=categorias_preferencias.INTELIGENCIA_ARTIFICIAL),
)
