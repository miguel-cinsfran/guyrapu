# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se sabe de cada ajuste de config.ini, en una sola declaración.

Una entrada por fila de `_OPCIONES_SIMPLES` de Preferencias: sección, clave
del ini, nombre en la config en memoria, tipo y, cuando corresponde, el rango
del control o los valores permitidos. El valor de fábrica no se copia acá:
sale de `config_predeterminada`, convertido al tipo de la entrada.

Puro: sin wx, para que lo lean la interfaz, la aplicación de IA y las pruebas
sin entorno gráfico.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core import config_predeterminada
from guyrapu.core import musica_decir
from guyrapu.core import plataformas


@dataclass(frozen=True)
class Ajuste:
    """Lo que se conoce de un ajuste de config.ini."""

    seccion: str
    clave: str
    en_memoria: str
    tipo: type
    minimo: int | float | None = None
    maximo: int | float | None = None
    opciones: tuple[str, ...] | None = None


# Mismo orden que `_OPCIONES_SIMPLES` de `gui_preferencias`.
AJUSTES: tuple[Ajuste, ...] = (
    Ajuste("ui", "tamanio_fuente_chat", "tamanio_fuente_chat", int, 8, 24),
    Ajuste("ui", "mostrar_total_superchats", "mostrar_total_superchats", bool),
    Ajuste("ui", "mostrar_metadatos", "mostrar_metadatos", bool),
    Ajuste("ui", "autoplay_reproductor", "autoplay_reproductor", bool),
    Ajuste("ui", "reproductor_solo_audio", "reproductor_solo_audio", bool),
    Ajuste("ui", "mostrar_botones_reproductor", "mostrar_botones_reproductor", bool),
    Ajuste("ui", "cache_video_mb", "cache_video_mb", int, 0, 20000),
    Ajuste("ui", "idioma", "idioma", str),
    Ajuste("ui", "avisos_cuadro", "avisos_cuadro", bool),
    Ajuste("texto", "limpiar_emojis", "limpiar_emojis", bool),
    Ajuste("texto", "eliminar_urls", "eliminar_urls", bool),
    Ajuste("texto", "max_longitud_mensaje", "max_longitud_mensaje", int, 20, 1000),
    Ajuste("lectura", "recientes", "lectura_recientes", str,
           opciones=("lector", "voz")),
    Ajuste("lectura", "atajos_globales", "lectura_atajos_globales", bool),
    Ajuste("lectura", "traducir_chat", "traducir_chat", bool),
    Ajuste("lectura", "traducir_que", "traducir_que", str),
    Ajuste("lectura", "traducir_idioma_original", "traducir_idioma_original", str),
    Ajuste("lectura", "traducir_destino", "traducir_destino", str),
    Ajuste(plataformas.TIKTOK, "agrupar_entradas", "tiktok_agrupar_entradas", bool),
    Ajuste(plataformas.TIKTOK, "segundos_entradas",
           "tiktok_segundos_entradas", int, 1, 120),
    Ajuste(plataformas.TIKTOK, "primera_entrada_al_momento",
           "tiktok_primera_entrada_al_momento", bool),
    Ajuste(plataformas.TIKTOK, "agrupar_me_gusta", "tiktok_agrupar_me_gusta", bool),
    Ajuste(plataformas.TIKTOK, "segundos_me_gusta",
           "tiktok_segundos_me_gusta", int, 1, 120),
    Ajuste("lectura", "sonido_plataformas", "sonido_plataformas", str,
           opciones=("varios", "siempre", "nunca")),
    Ajuste("lectura", "decir_plataforma", "decir_plataforma", bool),
    Ajuste("cola", "tamanio_maximo", "tamanio_maximo", int, 1, 500),
    Ajuste("cola", "umbral_solo_nombre", "umbral_solo_nombre", int, 0, 500),
    Ajuste("reconexion", "reconectar", "reconectar", bool),
    Ajuste("reconexion", "espera_entre_intentos", "espera_entre_intentos", int, 1, 300),
    Ajuste("reconexion", "max_intentos", "max_intentos", int, 0, 100),
    Ajuste("actualizaciones", "buscar_al_iniciar",
           "buscar_actualizaciones_al_iniciar", bool),
    Ajuste("ui", "confirmar_salida", "confirmar_salida", bool),
    Ajuste("ui", "sonido_inicio", "sonido_inicio", bool),
    Ajuste("diagnostico", "registro_detallado", "registro_detallado", bool),
    Ajuste("overlay", "puerto", "overlay_puerto", int, 1024, 65535),
    Ajuste("transmision", "avisar_sobrecarga", "avisar_sobrecarga", bool),
    Ajuste("transmision", "titulo_estado_obs", "titulo_estado_obs", bool),
    Ajuste("musica", "aleatorio", "musica_aleatorio", bool),
    Ajuste("musica", "repetir", "musica_repetir", str,
           opciones=("no", "todo", "tema")),
    Ajuste("musica", "retomar", "musica_retomar", bool),
    Ajuste("musica", "cruce", "musica_cruce", int, 0, 12),
    Ajuste("musica", "decir", "musica_decir", str, opciones=musica_decir.MODOS),
    Ajuste("musica", "decir_pausa", "musica_decir_pausa", bool),
    Ajuste("musica", "volumen", "musica_volumen", int, 0, 100),
    Ajuste("musica", "normalizar", "musica_normalizar", bool),
    Ajuste("musica", "preguntar_igualar", "musica_preguntar_igualar", bool),
    Ajuste("musica", "atenuar_voz", "musica_atenuar_voz", bool),
    Ajuste("musica", "atenuar_medio", "musica_atenuar_medio", bool),
    Ajuste("musica", "volumen_atenuado", "musica_volumen_atenuado", int, 0, 100),
    Ajuste("musica", "atajos_globales", "musica_atajos_globales", bool),
    Ajuste("musica", "teclas_multimedia", "musica_teclas_multimedia", bool),
    Ajuste("mcp", "activo", "mcp_activo", bool),
    Ajuste("mcp", "solo_mirar", "mcp_solo_mirar", bool),
)


def ajuste(seccion: str, clave: str) -> Ajuste:
    """La entrada de una sección y clave, o KeyError si no existe."""
    for entrada in AJUSTES:
        if entrada.seccion == seccion and entrada.clave == clave:
            return entrada
    raise KeyError((seccion, clave))


def rango(seccion: str, clave: str) -> tuple[int | float | None, int | float | None]:
    """El mínimo y el máximo de una entrada, para pasarlos al lector."""
    entrada = ajuste(seccion, clave)
    return entrada.minimo, entrada.maximo


def entero(p, seccion: str, clave: str):
    """Lee un entero acotado al rango declarado de la entrada."""
    from guyrapu.core.ini_tipado import leer_entero
    minimo, maximo = rango(seccion, clave)
    return leer_entero(p, seccion, clave, minimo, maximo)


def fabrica(entrada: Ajuste):
    """Valor de fábrica de la entrada, convertido a su tipo."""
    texto = config_predeterminada.obtener(entrada.seccion, entrada.clave)
    return _convertir(entrada, texto)


def fila(atributo: str, seccion: str, clave: str) -> tuple:
    """La fila de una tabla de Preferencias, con los datos de la entrada."""
    entrada = ajuste(seccion, clave)
    return (atributo, entrada.seccion, entrada.clave, entrada.en_memoria,
            entrada.tipo, fabrica(entrada))


def _convertir(entrada: Ajuste, texto: str):
    if entrada.tipo is bool:
        return texto.strip().lower() in ("true", "yes", "1", "on")
    if entrada.tipo is int:
        return int(texto)
    if entrada.tipo is float:
        return float(texto)
    # Las conversiones especiales se toman de quien ya las define, no se copian.
    if entrada.clave == "repetir":
        from guyrapu.core.config import normalizar_repetir
        return normalizar_repetir(texto)
    if entrada.clave == "decir":
        return musica_decir.normalizar(texto)
    return texto
