# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Música que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core import musica_decir
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("musica", "aleatorio", "musica_aleatorio", bool,
                  rotulo=N_("Orden aleatorio"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "repetir", "musica_repetir", str,
                  opciones=("no", "todo", "tema"),
                  rotulo=N_("Repetir"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "retomar", "musica_retomar", bool,
                  rotulo=N_("Recordar última lista al abrir"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "cruce", "musica_cruce", int, 0, 12,
                  rotulo=N_("Fundido entre canciones, en segundos"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "decir", "musica_decir", str,
                  opciones=musica_decir.MODOS,
                  rotulo=N_("Anunciar al cambiar de canción"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "decir_pausa", "musica_decir_pausa", bool,
                  rotulo=N_("Anunciar pausa, reanudación y vuelta al comienzo"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "volumen", "musica_volumen", int, 0, 100,
                  rotulo=N_("Volumen de la música"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "normalizar", "musica_normalizar", bool,
                  rotulo=N_("Igualar volumen de las canciones"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "preguntar_igualar", "musica_preguntar_igualar", bool,
                  rotulo=N_("Preguntar al abrir Música si igualar el volumen"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "atenuar_voz", "musica_atenuar_voz", bool,
                  rotulo=N_("Bajar música mientras habla la voz"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "atenuar_medio", "musica_atenuar_medio", bool,
                  rotulo=N_("Bajar música mientras suena un medio"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "volumen_atenuado", "musica_volumen_atenuado", int, 0, 100,
                  rotulo=N_("Volumen de la música al bajarla"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "atajos_globales", "musica_atajos_globales", bool,
                  rotulo=N_("Usar atajos de música en cualquier aplicación"),
                  categoria=categorias_preferencias.MUSICA),
    ajuste.Ajuste("musica", "teclas_multimedia", "musica_teclas_multimedia", bool,
                  rotulo=N_("Usar teclas multimedia del teclado"),
                  categoria=categorias_preferencias.MUSICA),
)
