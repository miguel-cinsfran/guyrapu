# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría General que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("ui", "idioma", "idioma", str,
                  rotulo=N_("Idioma"),
                  categoria=categorias_preferencias.GENERAL),
    ajuste.Ajuste("ui", "avisos_pantalla", "avisos_pantalla", bool,
                  rotulo=N_("Mostrar los avisos en pantalla"),
                  categoria=categorias_preferencias.GENERAL),
    ajuste.Ajuste("ui", "avisos_cuadro", "avisos_cuadro", bool,
                  rotulo=N_("Mostrar avisos importantes también en un cuadro de mensaje"),
                  categoria=categorias_preferencias.GENERAL),
    ajuste.Ajuste("actualizaciones", "buscar_al_iniciar",
                  "buscar_actualizaciones_al_iniciar", bool,
                  rotulo=N_("Buscar actualizaciones al iniciar"),
                  categoria=categorias_preferencias.GENERAL),
    ajuste.Ajuste("ui", "confirmar_salida", "confirmar_salida", bool,
                  rotulo=N_("Preguntar antes de salir si hay un chat conectado o "
                            "una transmisión en curso"),
                  categoria=categorias_preferencias.GENERAL),
    ajuste.Ajuste("ui", "sonido_inicio", "sonido_inicio", bool,
                  rotulo=N_("Reproducir sonido de inicio"),
                  categoria=categorias_preferencias.GENERAL),
    ajuste.Ajuste("diagnostico", "registro_detallado", "registro_detallado", bool,
                  rotulo=N_("Guardar un registro detallado para diagnosticar errores"),
                  categoria=categorias_preferencias.GENERAL),
)
