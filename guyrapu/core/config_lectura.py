# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Leer las opciones de lectura y de interfaz de config.ini.

Una sola responsabilidad: las opciones de cada sección validadas contra un
único origen de verdad, sin tener que duplicar la carga de config.ini.
`config` las reexporta para que la carga y las pruebas sigan iguales. Incluye
los segundos de agrupación de los me gusta, que viven en [tiktok], y las
opciones visibles de [ui].
"""

from __future__ import annotations

from guyrapu.core import avisos_tiktok, config_guy, plataformas, rutas_escena
from guyrapu.core.catalogo_ajustes import entero
from guyrapu.core.ini_tipado import leer_entero, leer_texto, leer_booleano
from guyrapu.obs import disenos_chat, disenos_chat_propios


def _formato(p) -> str:
    formato = leer_texto(p, "lectura", "formato_prefijo").lower()
    if formato not in (
            "nombre_mensaje", "mensaje_nombre", "solo_mensaje", "solo_nombre"):
        formato = "nombre_mensaje"
    return formato


def _recientes(p) -> str:
    recientes = leer_texto(p, "lectura", "recientes").lower()
    if recientes not in ("lector", "voz"):
        recientes = "lector"
    return recientes


def _sonido_plataformas(p) -> str:
    sonido = leer_texto(p, "lectura", "sonido_plataformas").lower()
    if sonido not in ("varios", "siempre", "nunca"):
        sonido = "varios"
    return sonido


def _con_traduccion(p, opciones) -> dict:
    """Suma las claves de la traducción del chat a las opciones de lectura."""
    opciones.update({
        "traducir_chat": leer_booleano(p, "lectura", "traducir_chat"),
        "traducir_que": leer_texto(p, "lectura", "traducir_que"),
        "traducir_idioma_original": leer_texto(
            p, "lectura", "traducir_idioma_original"),
        "traducir_destino": leer_texto(p, "lectura", "traducir_destino"),
    })
    return opciones


def opciones_lectura(p) -> dict:
    """La sección [lectura] como claves en memoria, en el mismo orden."""
    return _con_traduccion(p, {
        "formato_prefijo": _formato(p),
        "lectura_recientes": _recientes(p),
        "lectura_atajos_globales": leer_booleano(p, "lectura", "atajos_globales"),
        "sonido_plataformas": _sonido_plataformas(p),
        "decir_plataforma": leer_booleano(p, "lectura", "decir_plataforma"),
    })


def opciones_tiktok(p) -> dict:
    """La sección [tiktok] como claves en memoria, en el mismo orden."""
    return {
        "tiktok_usuario": leer_texto(p, "tiktok", "usuario"),
        "tiktok_agrupar_me_gusta": leer_booleano(
            p, "tiktok", "agrupar_me_gusta"),
        "tiktok_segundos_me_gusta": leer_entero(
            p, "tiktok", "segundos_me_gusta", lo=1, hi=120),
        "tiktok_agrupar_entradas": leer_booleano(
            p, "tiktok", "agrupar_entradas"),
        "tiktok_segundos_entradas": leer_entero(
            p, "tiktok", "segundos_entradas", lo=1, hi=120),
        "tiktok_primera_entrada_al_momento": leer_booleano(
            p, plataformas.TIKTOK, "primera_entrada_al_momento"),
    }


def _diseno_chat(p) -> str:
    diseno = leer_texto(p, "overlay", "diseno_chat").lower()
    propios = disenos_chat_propios.cargar(rutas_escena.disenos_chat_propios())
    return disenos_chat.clave_valida(diseno, propios)


def opciones_overlay(p) -> dict:
    """La sección [overlay] como claves en memoria."""
    return {
        "overlay_activo": leer_booleano(p, "overlay", "activo"),
        "overlay_puerto": entero(p, "overlay", "puerto"),
        "overlay_diseno_chat": _diseno_chat(p),
    }


def _filtro_activo(p) -> str:
    """El filtro guardado, con el de fábrica si no es válido."""
    filtro = leer_texto(p, "ui", "filtro_activo").lower()
    if filtro not in avisos_tiktok.CLAVES_FILTRO:
        filtro = "todos"
    return filtro


def opciones_ui(p) -> dict:
    """Las claves de [ui] que se cargan en memoria."""
    return {
        "tamanio_fuente_chat": leer_entero(p, "ui", "tamanio_fuente_chat", lo=8, hi=24),
        "cache_video_mb": leer_entero(p, "ui", "cache_video_mb", lo=0, hi=20000),
        "idioma": leer_texto(p, "ui", "idioma"),
        "filtro_activo": _filtro_activo(p),
        "mostrar_total_superchats": leer_booleano(p, "ui", "mostrar_total_superchats"),
        "autoplay_reproductor": leer_booleano(p, "ui", "autoplay_reproductor"),
        "reproductor_solo_audio": leer_booleano(p, "ui", "reproductor_solo_audio"),
        "mostrar_botones_reproductor": leer_booleano(p, "ui", "mostrar_botones_reproductor"),
        "interaccion_pagina": leer_texto(p, "ui", "interaccion_pagina"),
        **config_guy.opciones_guy(p),
    }


def opciones_ui_booleans(p) -> dict:
    """Las casillas de [ui] que se cargan en memoria."""
    return {
        "mostrar_metadatos": leer_booleano(p, "ui", "mostrar_metadatos"),
        "barra_de_menus_fija": leer_booleano(p, "ui", "barra_de_menus_fija"),
        "confirmar_salida": leer_booleano(p, "ui", "confirmar_salida"),
        "sonido_inicio": leer_booleano(p, "ui", "sonido_inicio"),
        "silenciar_sonidos": leer_booleano(p, "ui", "silenciar_sonidos"),
        "avisos_cuadro": leer_booleano(p, "ui", "avisos_cuadro"),
        "avisos_pantalla": leer_booleano(p, "ui", "avisos_pantalla"),
    }
