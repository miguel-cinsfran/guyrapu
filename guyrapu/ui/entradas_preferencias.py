# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las páginas del diálogo de Preferencias, en el orden de la lista."""

from __future__ import annotations

from functools import partial

from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import _
from guyrapu.ui.preferencias_comun import crear_panel, fila_label
from guyrapu.ui.preferencias_api import PaginaApi
from guyrapu.ui.preferencias_atajos import PaginaAtajos
from guyrapu.ui.preferencias_camara import PaginaCamara
from guyrapu.ui.preferencias_cola import PaginaCola
from guyrapu.ui.preferencias_conexion import PaginaConexion
from guyrapu.ui.preferencias_descargas import PaginaDescargasPreferencias
from guyrapu.ui.preferencias_estado import PaginaEstado
from guyrapu.ui.preferencias_eventos import PaginaEventos
from guyrapu.ui.preferencias_filtros import PaginaFiltros
from guyrapu.ui.preferencias_general import PaginaGeneral
from guyrapu.ui.preferencias_guy import PaginaGuy
from guyrapu.ui.preferencias_ia import PaginaIA
from guyrapu.ui.preferencias_interfaz import PaginaInterfaz
from guyrapu.ui.preferencias_lectura import PaginaLectura
from guyrapu.ui.preferencias_mcp import PaginaMCP
from guyrapu.ui.preferencias_musica import PaginaMusica
from guyrapu.ui.preferencias_reproductor import PaginaReproductor
from guyrapu.ui.preferencias_sonidos import PaginaSonidos
from guyrapu.ui.preferencias_tiktok import PaginaTikTok
from guyrapu.ui.preferencias_transmision import PaginaTransmision
from guyrapu.ui.preferencias_voz import PaginaVoz


def _externa(dialogo, atributo, clase, argumentos=()):
    return partial(dialogo._pagina_de, atributo, clase, argumentos)


def entradas(dialogo):
    externa = partial(_externa, dialogo)
    lista = (
        (_(categorias_preferencias.GENERAL),
         externa("pagina_general", PaginaGeneral, (dialogo,))),
        (_(categorias_preferencias.INTERFAZ),
         externa("pagina_interfaz", PaginaInterfaz)),
        (_(categorias_preferencias.GUY),
         externa("pagina_guy", PaginaGuy, (dialogo._config,))),
        (_(categorias_preferencias.SONIDOS), externa("pagina_sonidos", PaginaSonidos)),
        (_(categorias_preferencias.ATAJOS),
         externa("pagina_atajos", PaginaAtajos, (dialogo, dialogo._config))),
        (_(categorias_preferencias.VOCES),
         externa("pagina_voz", PaginaVoz, (dialogo, dialogo._config))),
        (_(categorias_preferencias.LECTURA),
         externa("pagina_lectura", PaginaLectura,
                 (dialogo._config, fila_label, crear_panel))),
        (_(categorias_preferencias.COLA_DE_LECTURA),
         externa("pagina_cola", PaginaCola, (dialogo._config,))),
        (_(categorias_preferencias.EVENTOS_DEL_DIRECTO),
         externa("pagina_eventos", PaginaEventos,
                 (dialogo._config, fila_label, crear_panel))),
        (_(categorias_preferencias.FILTROS),
         externa("pagina_filtros", PaginaFiltros, (dialogo._config,))),
        (_(categorias_preferencias.ESTADO),
         externa("pagina_estado", PaginaEstado, (dialogo._config,))),
        (_(categorias_preferencias.CONEXION),
         externa("pagina_conexion", PaginaConexion)),
        (_(categorias_preferencias.YOUTUBE),
         externa("pagina_api", PaginaApi, (dialogo,))),
        (_(categorias_preferencias.TIKTOK),
         externa("pagina_tiktok", PaginaTikTok, (dialogo,))),
        (_(categorias_preferencias.INTELIGENCIA_ARTIFICIAL),
         externa("pagina_ia", PaginaIA, (dialogo, dialogo._ruta))),
        (_(categorias_preferencias.APLICACIONES_DE_IA),
         externa("pagina_mcp", PaginaMCP, (dialogo._config,))),
        (_(categorias_preferencias.OBS),
         externa("pagina_transmision", PaginaTransmision,
                 (dialogo, dialogo._config))),
        (_(categorias_preferencias.CAMARA),
         externa("pagina_camara", PaginaCamara, (dialogo, dialogo._config))),
        (_(categorias_preferencias.REPRODUCTOR),
         externa("pagina_reproductor", PaginaReproductor)),
        (_(categorias_preferencias.MUSICA),
         externa("pagina_musica", PaginaMusica, (dialogo, dialogo._config))),
        (_(categorias_preferencias.DESCARGAS),
         externa("pagina_descargas", PaginaDescargasPreferencias)),
    )
    return tuple((titulo, dialogo._envolver(titulo, fabrica))
                 for titulo, fabrica in lista)
