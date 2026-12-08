# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se sabe de cada ajuste de config.ini, en una sola declaración.

Una entrada por fila de `_OPCIONES_SIMPLES` de Preferencias, más los ajustes
de páginas hechas a mano que se pueden cambiar desde fuera, hoy los de Voces:
sección, clave del ini, nombre en la config en memoria, tipo, el rótulo con
que lo llama la interfaz, la categoría de Preferencias donde vive y, cuando
corresponde, el rango del control, los valores permitidos, la escala en que
se muestra un decimal o la fuente de la que salen las opciones al pedirlas.
El valor de fábrica no se copia acá: sale de `config_predeterminada`,
convertido al tipo de la entrada.

Puro: sin wx, para que lo lean la interfaz, la aplicación de IA y las pruebas
sin entorno gráfico.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core import categorias_preferencias
from guyrapu.core import config_mcp
from guyrapu.core import config_predeterminada
from guyrapu.core import musica_decir
from guyrapu.core import plataformas
from guyrapu.core.idioma import N_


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
    rotulo: str = ""
    categoria: str = ""
    escala: int | None = None
    fuente: str | None = None


# De dónde salen las opciones que no se fijan en el catálogo. Instalar una
# voz cambia la lista, así que las resuelve la interfaz al pedirlas.
FUENTE_MOTORES_PRINCIPAL = "motores_principales"
FUENTE_MOTORES_SECUNDARIA = "motores_secundaria"
FUENTE_VOCES_PRINCIPAL = "voces_principales"
FUENTE_VOCES_SECUNDARIA = "voces_secundaria"


# Mismo orden que `_OPCIONES_SIMPLES` de `gui_preferencias`.
AJUSTES: tuple[Ajuste, ...] = (
    Ajuste("ui", "tamanio_fuente_chat", "tamanio_fuente_chat", int, 8, 24,
           rotulo=N_("Tamaño de letra del chat"),
           categoria=categorias_preferencias.INTERFAZ),
    Ajuste("ui", "mostrar_total_superchats", "mostrar_total_superchats", bool,
           rotulo=N_("Mostrar total de Super Chats en la barra de estado"),
           categoria=categorias_preferencias.INTERFAZ),
    Ajuste("ui", "mostrar_metadatos", "mostrar_metadatos", bool,
           rotulo=N_("Mostrar pestaña de información del vídeo"),
           categoria=categorias_preferencias.INTERFAZ),
    Ajuste("ui", "autoplay_reproductor", "autoplay_reproductor", bool,
           rotulo=N_("Reproducir audio automáticamente al conectar"),
           categoria=categorias_preferencias.REPRODUCTOR),
    Ajuste("ui", "reproductor_solo_audio", "reproductor_solo_audio", bool,
           rotulo=N_("Reproducir solo el audio, sin imagen"),
           categoria=categorias_preferencias.REPRODUCTOR),
    Ajuste("ui", "mostrar_botones_reproductor", "mostrar_botones_reproductor", bool,
           rotulo=N_("Mostrar botones del reproductor"),
           categoria=categorias_preferencias.REPRODUCTOR),
    Ajuste("ui", "cache_video_mb", "cache_video_mb", int, 0, 20000,
           rotulo=N_("Tamaño máximo de la caché de vídeo, en megabytes"),
           categoria=categorias_preferencias.REPRODUCTOR),
    Ajuste("ui", "idioma", "idioma", str,
           rotulo=N_("Idioma"),
           categoria=categorias_preferencias.GENERAL),
    Ajuste("ui", "avisos_cuadro", "avisos_cuadro", bool,
           rotulo=N_("Mostrar avisos importantes también en un cuadro de mensaje"),
           categoria=categorias_preferencias.GENERAL),
    Ajuste("texto", "limpiar_emojis", "limpiar_emojis", bool,
           rotulo=N_("Omitir emojis en la lista y al leer"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("texto", "eliminar_urls", "eliminar_urls", bool,
           rotulo=N_("Omitir enlaces al leer"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("texto", "max_longitud_mensaje", "max_longitud_mensaje", int, 20, 1000,
           rotulo=N_("Longitud máxima del mensaje (caracteres)"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("lectura", "recientes", "lectura_recientes", str,
           opciones=("lector", "voz"),
           rotulo=N_("Leer los mensajes recientes con"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("lectura", "atajos_globales", "lectura_atajos_globales", bool,
           rotulo=N_("Usar atajos del chat en cualquier aplicación"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("lectura", "traducir_chat", "traducir_chat", bool,
           rotulo=N_("Traducir chat"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("lectura", "traducir_que", "traducir_que", str,
           rotulo=N_("Traducir"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("lectura", "traducir_idioma_original", "traducir_idioma_original", str,
           rotulo=N_("Idioma original"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste("lectura", "traducir_destino", "traducir_destino", str,
           rotulo=N_("Traducir al"),
           categoria=categorias_preferencias.LECTURA),
    Ajuste(plataformas.TIKTOK, "agrupar_entradas", "tiktok_agrupar_entradas", bool,
           rotulo=N_("Agrupar entradas"),
           categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    Ajuste(plataformas.TIKTOK, "segundos_entradas",
           "tiktok_segundos_entradas", int, 1, 120,
           rotulo=N_("Agrupar entradas durante (segundos)"),
           categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    Ajuste(plataformas.TIKTOK, "primera_entrada_al_momento",
           "tiktok_primera_entrada_al_momento", bool,
           rotulo=N_("Avisar al momento la primera entrada"),
           categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    Ajuste(plataformas.TIKTOK, "agrupar_me_gusta", "tiktok_agrupar_me_gusta", bool,
           rotulo=N_("Agrupar me gusta"),
           categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    Ajuste(plataformas.TIKTOK, "segundos_me_gusta",
           "tiktok_segundos_me_gusta", int, 1, 120,
           rotulo=N_("Agrupar me gusta durante (segundos)"),
           categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    Ajuste("lectura", "sonido_plataformas", "sonido_plataformas", str,
           opciones=("varios", "siempre", "nunca"),
           rotulo=N_("Sonido propio de cada plataforma"),
           categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    Ajuste("lectura", "decir_plataforma", "decir_plataforma", bool,
           rotulo=N_("Anunciar qué plataforma tiene cada mensaje cuando hay varios chats"),
           categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    Ajuste("cola", "tamanio_maximo", "tamanio_maximo", int, 1, 500,
           rotulo=N_("Tamaño máximo de la cola"),
           categoria=categorias_preferencias.COLA_DE_LECTURA),
    Ajuste("cola", "umbral_solo_nombre", "umbral_solo_nombre", int, 0, 500,
           rotulo=N_("Leer solo el nombre desde esta cantidad de mensajes en cola"),
           categoria=categorias_preferencias.COLA_DE_LECTURA),
    Ajuste("reconexion", "reconectar", "reconectar", bool,
           rotulo=N_("Reconectar automáticamente"),
           categoria=categorias_preferencias.CONEXION),
    Ajuste("reconexion", "espera_entre_intentos", "espera_entre_intentos", int, 1, 300,
           rotulo=N_("Espera máxima entre intentos, en segundos"),
           categoria=categorias_preferencias.CONEXION),
    Ajuste("reconexion", "max_intentos", "max_intentos", int, 0, 100,
           rotulo=N_("Número máximo de intentos"),
           categoria=categorias_preferencias.CONEXION),
    Ajuste("actualizaciones", "buscar_al_iniciar",
           "buscar_actualizaciones_al_iniciar", bool,
           rotulo=N_("Buscar actualizaciones al iniciar"),
           categoria=categorias_preferencias.GENERAL),
    Ajuste("ui", "confirmar_salida", "confirmar_salida", bool,
           rotulo=N_("Preguntar antes de salir si hay un chat conectado o "
                     "una transmisión en curso"),
           categoria=categorias_preferencias.GENERAL),
    Ajuste("ui", "sonido_inicio", "sonido_inicio", bool,
           rotulo=N_("Reproducir sonido de inicio"),
           categoria=categorias_preferencias.GENERAL),
    Ajuste("diagnostico", "registro_detallado", "registro_detallado", bool,
           rotulo=N_("Guardar un registro detallado para diagnosticar errores"),
           categoria=categorias_preferencias.GENERAL),
    Ajuste("overlay", "puerto", "overlay_puerto", int, 1024, 65535,
           rotulo=N_("Puerto del chat en el vídeo"),
           categoria=categorias_preferencias.OBS),
    Ajuste("transmision", "avisar_sobrecarga", "avisar_sobrecarga", bool,
           rotulo=N_("Avisar si OBS se sobrecarga"),
           categoria=categorias_preferencias.OBS),
    Ajuste("transmision", "titulo_estado_obs", "titulo_estado_obs", bool,
           rotulo=N_("Mostrar en el título de la ventana si se transmite o se graba"),
           categoria=categorias_preferencias.OBS),
    Ajuste("musica", "aleatorio", "musica_aleatorio", bool,
           rotulo=N_("Orden aleatorio"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "repetir", "musica_repetir", str,
           opciones=("no", "todo", "tema"),
           rotulo=N_("Repetir"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "retomar", "musica_retomar", bool,
           rotulo=N_("Recordar última lista al abrir"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "cruce", "musica_cruce", int, 0, 12,
           rotulo=N_("Fundido entre canciones, en segundos"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "decir", "musica_decir", str, opciones=musica_decir.MODOS,
           rotulo=N_("Anunciar al cambiar de canción"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "decir_pausa", "musica_decir_pausa", bool,
           rotulo=N_("Anunciar pausa, reanudación y vuelta al comienzo"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "volumen", "musica_volumen", int, 0, 100,
           rotulo=N_("Volumen de la música"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "normalizar", "musica_normalizar", bool,
           rotulo=N_("Igualar volumen de las canciones"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "preguntar_igualar", "musica_preguntar_igualar", bool,
           rotulo=N_("Preguntar al abrir Música si igualar el volumen"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "atenuar_voz", "musica_atenuar_voz", bool,
           rotulo=N_("Bajar música mientras habla la voz"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "atenuar_medio", "musica_atenuar_medio", bool,
           rotulo=N_("Bajar música mientras suena un medio"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "volumen_atenuado", "musica_volumen_atenuado", int, 0, 100,
           rotulo=N_("Volumen de la música al bajarla"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "atajos_globales", "musica_atajos_globales", bool,
           rotulo=N_("Usar atajos de música en cualquier aplicación"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("musica", "teclas_multimedia", "musica_teclas_multimedia", bool,
           rotulo=N_("Usar teclas multimedia del teclado"),
           categoria=categorias_preferencias.MUSICA),
    Ajuste("mcp", "activo", "mcp_activo", bool,
           rotulo=N_("Permitir que una aplicación de IA de este equipo use Guyrapu"),
           categoria=categorias_preferencias.APLICACIONES_DE_IA),
    Ajuste("mcp", "solo_mirar", "mcp_solo_mirar", bool,
           rotulo=N_("Solo mirar: la aplicación de IA no puede cambiar nada"),
           categoria=categorias_preferencias.APLICACIONES_DE_IA),
    Ajuste("mcp", "fuentes_en_vivo", "mcp_fuentes_en_vivo", bool,
           rotulo=N_("Agregar fuentes y cambiar lo que capturan mientras "
                     "transmites"),
           categoria=categorias_preferencias.APLICACIONES_DE_IA),
    Ajuste("mcp", "avisos", "mcp_avisos", str,
           opciones=config_mcp.MODOS,
           rotulo=N_("Avisar los cambios de la aplicación de IA"),
           categoria=categorias_preferencias.APLICACIONES_DE_IA),
    Ajuste("voz", "motor", "motor", str,
           rotulo=N_("Motor de voz"),
           categoria=categorias_preferencias.VOCES,
           fuente=FUENTE_MOTORES_PRINCIPAL),
    Ajuste("voz", "voz", "voz", str,
           rotulo=N_("Voz principal"),
           categoria=categorias_preferencias.VOCES,
           fuente=FUENTE_VOCES_PRINCIPAL),
    Ajuste("voz", "velocidad_voz", "velocidad_voz", int, 0, 100,
           rotulo=N_("Velocidad de la voz"),
           categoria=categorias_preferencias.VOCES),
    Ajuste("voz", "volumen", "volumen", int, 0, 100,
           rotulo=N_("Volumen de la voz"),
           categoria=categorias_preferencias.VOCES, escala=100),
    Ajuste("voz", "tono", "tono", int, 0, 100,
           rotulo=N_("Tono de la voz"),
           categoria=categorias_preferencias.VOCES),
    Ajuste("voz", "motor_secundaria", "motor_secundaria", str,
           rotulo=N_("Motor de la voz secundaria"),
           categoria=categorias_preferencias.VOCES,
           fuente=FUENTE_MOTORES_SECUNDARIA),
    Ajuste("voz", "voz_secundaria", "voz_secundaria", str,
           rotulo=N_("Voz secundaria"),
           categoria=categorias_preferencias.VOCES,
           fuente=FUENTE_VOCES_SECUNDARIA),
    Ajuste("voz", "velocidad_secundaria", "velocidad_secundaria", int, 0, 100,
           rotulo=N_("Velocidad de la voz secundaria"),
           categoria=categorias_preferencias.VOCES),
    Ajuste("voz", "volumen_secundaria", "volumen_secundaria", int, 0, 100,
           rotulo=N_("Volumen de la voz secundaria"),
           categoria=categorias_preferencias.VOCES, escala=100),
    Ajuste("voz", "elevenlabs_tope", "elevenlabs_tope", int, 0, 1000000,
           rotulo=N_("Límite de caracteres de ElevenLabs"),
           categoria=categorias_preferencias.VOCES),
    Ajuste("voz", "elevenlabs_solo_importantes",
           "elevenlabs_solo_importantes", bool,
           rotulo=N_("Solo lo importante con ElevenLabs"),
           categoria=categorias_preferencias.VOCES),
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
    """Valor de fábrica de la entrada, en la escala que se muestra."""
    texto = config_predeterminada.obtener(entrada.seccion, entrada.clave)
    return mostrado_desde_memoria(entrada, _convertir(entrada, texto))


def memoria_desde_ini(entrada: Ajuste, texto: str):
    """El valor en memoria que guarda un texto del ini para la entrada."""
    if entrada.escala is None:
        return convertir(entrada, texto)
    if not isinstance(texto, str):
        raise ValueError("el valor debe ser texto")
    valor = float(texto.strip())
    if not 0 <= valor <= 1:
        raise ValueError("valor fuera del rango de la escala")
    return round(valor, 2)


def mostrado_desde_memoria(entrada: Ajuste, valor):
    """El valor en la escala en que lo muestra Preferencias."""
    if entrada.escala is None:
        return valor
    return int(round(valor * entrada.escala))


def fila(atributo: str, seccion: str, clave: str) -> tuple:
    """La fila de una tabla de Preferencias, con los datos de la entrada."""
    entrada = ajuste(seccion, clave)
    return (atributo, entrada.seccion, entrada.clave, entrada.en_memoria,
            entrada.tipo, fabrica(entrada))


def convertir(entrada: Ajuste, texto: str):
    """El valor del tipo de la entrada, dentro de su rango y sus opciones.

    Levanta ValueError si el texto no sirve. Es la misma validación para lo
    que llega de Preferencias y de una aplicación de IA.
    """
    if not isinstance(texto, str):
        raise ValueError("el valor debe ser texto")
    crudo = texto.strip()
    if entrada.tipo is bool:
        if crudo.lower() == "true":
            return True
        if crudo.lower() == "false":
            return False
        raise ValueError("se esperaba true o false")
    if entrada.tipo is int:
        valor = int(crudo)
    elif entrada.tipo is float:
        valor = float(crudo)
    else:
        if entrada.opciones is not None and crudo not in entrada.opciones:
            raise ValueError("valor fuera de las opciones")
        return crudo
    if entrada.minimo is not None and valor < entrada.minimo:
        raise ValueError("valor por debajo del mínimo")
    if entrada.maximo is not None and valor > entrada.maximo:
        raise ValueError("valor por encima del máximo")
    return valor


def texto_ini(entrada: Ajuste, valor) -> str:
    """El valor como se escribe en config.ini, con el tipo de la entrada."""
    if entrada.tipo is bool:
        return "true" if valor else "false"
    if entrada.escala is not None:
        return f"{int(valor) / entrada.escala:.2f}"
    return str(valor)


def _convertir(entrada: Ajuste, texto: str):
    if entrada.escala is not None:
        return float(texto)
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
