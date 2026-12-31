# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Valores de fábrica de config.ini, única fuente ejecutable.

Este módulo es la definición canónica de los valores predeterminados
que gobiernan primera ejecución, migración de claves ausentes,
paquete distribuible y restablecimientos de Preferencias.
No importa wx ni config.py: es puro y se puede ejecutar sin entorno gráfico.

Orden por sección y clave se conserva en _ORDEN. Helpers pequeños
permiten consultar una clave/sección y producir el texto INI completo.

Para regenerar config.predeterminado.ini (copia legible versionada):
    uv run python -m guyrapu.core.config_predeterminada
o con ruta explícita:
    uv run python -m guyrapu.core.config_predeterminada RUTA\\config.ini
"""

from __future__ import annotations

import sys
from collections import OrderedDict
from pathlib import Path

from guyrapu.core import atajos_predeterminados
from guyrapu.core import avisos_tiktok
from guyrapu.core import paths
from guyrapu.core.config_comentarios import COMENTARIOS as _COMENTARIOS

_ORDEN: list[tuple[str, list[tuple[str, str]]]] = [
    ("voz", [
        ("motor", "sapi"),
        ("voz", ""),
        ("salida", ""),
        ("velocidad_voz", "50"),
        ("volumen", "1.0"),
        ("tono", "50"),
        ("voz_respaldo", ""),
        ("voz_secundaria", ""),
        ("motor_secundaria", ""),
        ("velocidad_secundaria", "50"),
        ("volumen_secundaria", "1.0"),
        ("voz_respaldo_secundaria", ""),
        ("elevenlabs_tope", "30000"),
        ("elevenlabs_solo_importantes", "false"),
    ]),
    ("cola", [
        ("estrategia", "limite"),
        ("tamanio_maximo", "15"),
        ("umbral_solo_nombre", "0"),
    ]),
    ("reconexion", [
        ("reconectar", "true"),
        ("espera_entre_intentos", "15"),
        ("max_intentos", "20"),
    ]),
    ("lectura", [
        ("formato_prefijo", "nombre_mensaje"),
        ("recientes", "lector"),
        ("atajos_globales", "false"),
        ("sonido_plataformas", "varios"),
        ("decir_plataforma", "false"),
        ("traducir_chat", "false"),
        ("traducir_que", "voz_lista"),
        ("traducir_idioma_original", "completo"),
        ("traducir_destino", "interfaz"),
    ]),
    ("filtros", [
        ("palabras_silenciadas", ""),
        ("usuarios_silenciados", ""),
    ]),
    ("texto", [
        ("limpiar_emojis", "true"),
        ("eliminar_urls", "true"),
        ("max_longitud_mensaje", "200"),
    ]),
    ("atajos", atajos_predeterminados.ATAJOS_PREDETERMINADOS),
    ("ui", [
        ("tamanio_fuente_chat", "12"),
        ("mostrar_total_superchats", "true"),
        ("autoplay_reproductor", "true"),
        ("reproductor_solo_audio", "true"),
        ("filtro_activo", "todos"),
        ("silenciar_sonidos", "false"),
        ("mostrar_botones_reproductor", "true"),
        ("cache_video_mb", "1024"),
        ("mostrar_metadatos", "true"),
        ("barra_de_menus_fija", "false"),
        ("confirmar_salida", "true"),
        ("sonido_inicio", "true"),
        ("idioma", "windows"),
        ("avisos_cuadro", "false"),
        ("avisos_pantalla", "true"),
        ("interaccion_pagina", "mensajes"),
        ("preparacion", "hecha"),
        ("asistente_paso", ""),
        ("asistente_uso", ""),
        ("asistente_camino", ""),
        ("buscar_recientes", ""),
    ]),
    ("guy", [
        ("mostrar", "true"),
        ("movimientos", "todo"),
        ("sonidos", "todo"),
        ("anunciar", "false"),
        ("ambiente", "false"),
        ("volumen_ambiente", "50"),
    ]),
    ("sesion", [
        ("silenciar_lectura", "false"),
        ("avisos_siguen_chat", "true"),
        ("version_atajos", "3"),
        ("version_sonidos", "1"),
        ("version_escena_global", "1"),
    ]),
    ("tiktok", [
        ("usuario", ""),
        ("agrupar_me_gusta", "true"),
        ("segundos_me_gusta", "10"),
        ("agrupar_entradas", "true"),
        ("segundos_entradas", "10"),
        ("primera_entrada_al_momento", "true"),
    ]),
    ("eventos", avisos_tiktok.EVENTOS),
    ("programados", [
        ("activo", "false"),
    ]),
    ("diagnostico", [
        ("registro_detallado", "true"),
    ]),
    ("overlay", [
        ("activo", "false"),
        ("puerto", "8730"),
        ("diseno_chat", "tarjetas"),
    ]),
    ("obs", [
        ("microfono", ""),
    ]),
    ("transmision", [
        ("destino", ""),
        ("avisar_sobrecarga", "true"),
        ("titulo_estado_obs", "false"),
        ("grabar_al_transmitir", "false"),
        ("perfil_horizontal", "YouTube"),
        ("perfil_vertical", "TikTok"),
        ("perfil_grabar", ""),
        ("clips", "30"),
        ("clips_chat", "true"),
        ("clips_chat_espera", "1"),
        ("avisar_encuadre", "false"),
        ("camara_fuente", ""),
        ("camara_invertir", "false"),
        ("guia_timbre", "normal"),
        ("camara_atajos_globales", "false"),
        ("escena_atajos_globales", "true"),
        ("seguir_ventana_activa", "false"),
        ("mantener_diseno", "false"),
        ("youtube_titulo", ""),
        ("youtube_descripcion", ""),
        ("youtube_privacidad", "unlisted"),
        ("youtube_latencia", "normal"),
        ("youtube_ninos", "false"),
        ("youtube_dvr", "true"),
        ("youtube_categoria", ""),
        ("youtube_etiquetas", ""),
        ("youtube_miniatura", ""),
        ("youtube_lista", ""),
        ("youtube_lista_titulo", ""),
    ]),
    ("estado", [
        ("estado", "true"),
        ("titulo", "true"),
        ("canal", "true"),
        ("espectadores", "true"),
        ("tiempo_directo", "true"),
        ("desfase_directo", "true"),
        ("mensajes_leidos", "true"),
        ("aportes", "true"),
        ("encuesta", "true"),
        ("batalla", "true"),
        ("meta", "true"),
        ("en_cola", "false"),
        ("voz", "false"),
        ("lectura_silenciada", "true"),
        ("overlay", "true"),
        ("video", "true"),
        ("programados", "true"),
        ("comandos", "true"),
        ("descartados", "false"),
        ("obs_transmision", "false"),
        ("obs_grabacion", "false"),
        ("obs_escena", "false"),
        ("musica", "true"),
        ("igualando", "true"),
        ("camara", "true"),
        ("cuota_youtube", "false"),
    ]),
    ("descargas", [
        ("formato", "mp4"),
        ("bitrate", "192"),
        ("carpeta", "Descargas"),
        ("enumerar", "false"),
    ]),
    ("actualizaciones", [
        ("buscar_al_iniciar", "true"),
        ("canal", "estable"),
    ]),
    ("musica", [
        ("carpeta", "Música"),
        ("aleatorio", "false"),
        ("repetir", "false"),
        ("retomar", "true"),
        ("decir", ""),
        ("decir_titulo", "true"),
        ("incluir_artista", "false"),
        ("decir_pausa", "true"),
        ("normalizar", "true"),
        ("preguntar_igualar", "true"),
        ("atenuar_voz", "false"),
        ("atenuar_medio", "true"),
        ("volumen_atenuado", "30"),
        ("volumen", "50"),
        ("cruce", "6"),
        ("salida", ""),
        ("salida_nombre", ""),
        ("atajos_globales", "false"),
        ("teclas_multimedia", "true"),
        ("mostrar_cola", "false"),
        ("mostrar_filtros", "false"),
        ("orden", "coleccion"),
        ("artista", ""),
        ("pedidos_donde", "continuacion"),
        ("pedidos_duracion", "10"),
        ("pedidos_persona", "2"),
        ("pedidos_total", "10"),
        ("pedidos_responder", "true"),
        ("pedidos_bloquear", "true"),
    ]),
    ("ia", [
        ("proveedor", "gemini"),
        ("modelo", ""),
        ("direccion", ""),
        ("pregunta", ""),
        ("largo", "media"),
        ("tiempo_espera", "60"),
        ("solo_gratis", "false"),
        ("privacidad_aceptada", "false"),
        ("decir_analizando", "true"),
    ]),
    ("mcp", [
        ("activo", "false"),
        ("solo_mirar", "false"),
        ("fuentes_en_vivo", "true"),
        ("avisos", "sonido_y_texto"),
    ]),
    ("ventanas", [
        ("principal", ""),
        ("musica", ""),
        ("obs", ""),
        ("interaccion", ""),
        ("preferencias", ""),
        ("descargas", ""),
        ("ia", ""),
        ("historial", ""),
    ]),
]

# Mapa para consultas rápidas por sección y clave (con orden preservado)
_CANONICA: OrderedDict[str, OrderedDict[str, str]] = OrderedDict(
    (sec, OrderedDict(pares)) for sec, pares in _ORDEN
)


def obtener(seccion: str, clave: str, fallback: str = "") -> str:
    """Valor de fábrica de una clave, o fallback si no existe."""
    sec = _CANONICA.get(seccion)
    if sec is None:
        return fallback
    return sec.get(clave, fallback)


def seccion(nombre: str) -> dict[str, str]:
    """Copia del diccionario de una sección (orden preservado)."""
    sec = _CANONICA.get(nombre)
    if sec is None:
        return {}
    return dict(sec)


def secciones() -> list[str]:
    """Nombres de sección en orden canónico."""
    return list(_CANONICA.keys())


def datos() -> dict[str, dict[str, str]]:
    """Copia completa de la configuración canónica (sección -> clave -> valor)."""
    return {sec: dict(vals) for sec, vals in _CANONICA.items()}


def _cabecera() -> str:
    """La primera línea del ini: el nombre de la app y que es de fábrica."""
    # Local: config importa este módulo al cargarse.
    from guyrapu.core.config import APP_NAME
    return f"# {APP_NAME}, configuración de fábrica\n"


def generar_texto() -> str:
    """Produce el contenido completo de config.predeterminado.ini."""
    partes: list[str] = []
    partes.append(
        _cabecera() +
        "# Valores predeterminados. Este archivo se genera con:\n"
        "#   uv run python -m guyrapu.core.config_predeterminada\n"
        "# No editar a mano sin regenerar la otra copia: config_predeterminada.py\n"
    )
    for sec, pares in _ORDEN:
        partes.append(f"\n[{sec}]\n")
        comentario = _COMENTARIOS.get(sec, "")
        if comentario:
            partes.append(comentario)
        for clave, valor in pares:
            if valor == "":
                partes.append(f"{clave} =\n")
            else:
                partes.append(f"{clave} = {valor}\n")
    # Asegurar salto final
    texto = "".join(partes)
    if not texto.endswith("\n"):
        texto += "\n"
    return texto


def escribir(ruta: str | Path) -> Path:
    """Escribe el texto canónico en ruta y devuelve la ruta."""
    p = Path(ruta)
    p.write_text(generar_texto(), encoding="utf-8")
    return p


if __name__ == "__main__":
    if len(sys.argv) > 1:
        escribir(Path(sys.argv[1]))
    else:
        escribir(paths.config_predeterminada_ini())
