# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Cámara que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.camera import tono_guia
from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("transmision", "avisar_encuadre", "avisar_encuadre", bool,
                  rotulo=N_("Avisar si el rostro queda fuera del encuadre"),
                  categoria=categorias_preferencias.CAMARA),
    ajuste.Ajuste("transmision", "camara_invertir", "camara_invertir", bool,
                  rotulo=N_("Invertir izquierda y derecha"),
                  categoria=categorias_preferencias.CAMARA),
    ajuste.Ajuste("transmision", "guia_timbre", "guia_timbre", str,
                  opciones=tono_guia.TIMBRES,
                  rotulo=N_("Sonido de la guía"),
                  categoria=categorias_preferencias.CAMARA),
    ajuste.Ajuste("transmision", "camara_atajos_globales",
                  "camara_atajos_globales", bool,
                  rotulo=N_("Usar atajos de cámara en cualquier aplicación"),
                  categoria=categorias_preferencias.CAMARA),
    ajuste.Ajuste("transmision", "escena_atajos_globales",
                  "escena_atajos_globales", bool,
                  rotulo=N_("Describir la escena y consultar a la IA en "
                            "cualquier aplicación"),
                  categoria=categorias_preferencias.CAMARA),
)
