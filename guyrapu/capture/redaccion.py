# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Reglas puras para redactar mensajes y comentarios."""

from guyrapu.core import plataformas
from guyrapu.core.idioma import N_, _

MAXIMO_CHAT = plataformas.obtener(plataformas.YOUTUBE).maximo_chat

# Traductores: motivo de botón desactivado para escribir en el chat.
TEXTO_CHAT_SIN_SESION = N_(
    "Inicia sesión en Preferencias, categoría YouTube, para "
    "escribir en el chat")
# Traductores: motivo de botón desactivado para escribir en el chat.
TEXTO_CHAT_SIN_CREDENCIALES = N_(
    "Falta la clave de API para saber si este directo permite escribir. "
    "Escríbela en Preferencias, categoría YouTube.")
# Traductores: fila de la lista de comentarios sin vídeo conectado.
TEXTO_SIN_VIDEO_COMENTARIOS = N_(
    "No hay comentarios. Aquí aparecen los que el público deja debajo de "
    "un vídeo de YouTube. Conecta un vídeo o un directo para verlos.")
# Traductores: fila de la lista de comentarios mientras carga la primera página.
TEXTO_CARGANDO_COMENTARIOS = N_("Cargando comentarios…")


def causa_sin_chat(hay_credenciales, consulta_fallo, hay_video,
                    hay_directo, live_chat_id) -> str:
    if not hay_credenciales:
        return "sin_credenciales"
    if consulta_fallo:
        return "fallo_consulta"
    if not hay_video:
        return "sin_video"
    if not hay_directo:
        return "no_es_directo"
    if not live_chat_id:
        return "chat_desactivado"
    return ""


def motivo_chat(conectado, es_tiktok, es_directo, hay_librerias, hay_sesion,
                hay_live_chat, causa="") -> str:
    if not conectado:
        # Traductores: motivo de botón desactivado para escribir en el chat.
        return _("Conéctate a un directo para escribir en el chat")
    if es_tiktok:
        if not hay_sesion:
            # Traductores: motivo de botón desactivado para escribir en el chat.
            return _("Inicia sesión en Preferencias, categoría TikTok, para "
                     "escribir en el chat")
        return ""
    if not es_directo:
        # Traductores: motivo de botón desactivado para escribir en el chat.
        return _("Este vídeo no tiene chat")
    if not hay_librerias:
        # Traductores: motivo de botón desactivado para escribir en el chat.
        return _("Faltan las bibliotecas de la API para escribir en el chat")
    if not hay_sesion:
        return _(TEXTO_CHAT_SIN_SESION)
    if not hay_live_chat:
        if causa == "sin_credenciales":
            return _(TEXTO_CHAT_SIN_CREDENCIALES)
        if causa == "sin_video":
            # Traductores: motivo de botón desactivado para escribir en el chat.
            return _("No se encontró este vídeo")
        if causa == "no_es_directo":
            # Traductores: motivo de botón desactivado para escribir en el chat.
            return _("Este vídeo no es un directo")
        if causa == "chat_desactivado":
            # Traductores: motivo de botón desactivado para escribir en el chat.
            return _("Este directo tiene el chat desactivado")
        # Traductores: motivo de botón desactivado para escribir en el chat.
        return _("No se pudo acceder al chat de este directo")
    return ""


def motivo_comentario(hay_video, hay_sesion, comentarios_cerrados=False) -> str:
    if not hay_video:
        # Traductores: motivo de botón desactivado para comentar.
        return _("Conéctate a un vídeo para poder comentar")
    if comentarios_cerrados:
        # Traductores: motivo de botón desactivado para comentar.
        return _("Este vídeo tiene los comentarios desactivados")
    if not hay_sesion:
        # Traductores: motivo de botón desactivado para comentar.
        return _("Inicia sesión en Preferencias, categoría YouTube, para "
                 "comentar")
    return ""


def motivo_lectura_comentarios(hay_librerias, hay_api_key, hay_video) -> str:
    if not hay_librerias:
        # Traductores: motivo de botón desactivado para leer comentarios.
        return _("Faltan las bibliotecas de la API. Instálalas con: pip install "
                 "google-api-python-client google-auth-oauthlib")
    if not hay_api_key:
        # Traductores: motivo de botón desactivado para leer comentarios.
        return _("Falta la clave de API para leer comentarios. Escríbela en "
                 "Preferencias, categoría YouTube.")
    if not hay_video:
        # Traductores: motivo de botón desactivado para leer comentarios.
        return _("Conéctate a un vídeo para poder leer los comentarios")
    return ""


def texto_lista_comentarios(hay_video, cargando) -> str:
    """El texto de la fila vacía de Comentarios según su estado."""
    if not hay_video:
        return _(TEXTO_SIN_VIDEO_COMENTARIOS)
    if cargando:
        return _(TEXTO_CARGANDO_COMENTARIOS)
    return _("No hay comentarios para mostrar.")


def motivo_responder(hay_sesion, hay_librerias) -> str:
    if hay_sesion and hay_librerias:
        return ""
    return _("Sin sesión de YouTube")


def cifras_comentario(c) -> str:
    """Los me gusta y las respuestas del comentario, solo los que haya."""
    extra = []
    if c.likes:
        extra.append(_("{n} me gusta").format(n=c.likes))
    if c.respuestas:
        extra.append(_("{n} respuestas").format(n=c.respuestas))
    return ", ".join(extra)


def fila_comentario(c) -> str:
    """La fila de la lista: autor, me gusta, respuestas y texto."""
    if c.es_respuesta:
        return _("    Respuesta de {autor}: {texto}").format(autor=c.autor, texto=c.texto)
    cifras = cifras_comentario(c)
    sufijo = _(" [{sufijo}]").format(sufijo=cifras) if cifras else ""
    return _("{autor}{sufijo}: {texto}").format(autor=c.autor, sufijo=sufijo, texto=c.texto)


def motivo_cargar_mas(cargando, hay_siguiente, motivo_lectura,
                      comentarios_cerrados=False) -> str:
    # Traductores: motivo del botón «Cargar más» mientras se cargan comentarios.
    if cargando:
        return _("Cargando comentarios")
    if motivo_lectura:
        return motivo_lectura.rstrip(".")
    if comentarios_cerrados:
        return _("Este vídeo tiene los comentarios desactivados")
    if not hay_siguiente:
        # Traductores: motivo del botón «Cargar más» cuando no quedan páginas.
        return _("No hay más comentarios")
    return ""


def motivo_recargar(cargando, motivo_lectura) -> str:
    # Traductores: motivo del botón «Recargar» mientras se cargan comentarios.
    if cargando:
        return _("Cargando comentarios")
    return motivo_lectura.rstrip(".")


def validar(texto, maximo, red="") -> str:
    texto_limpio = limpiar(texto)
    if not texto_limpio:
        # Traductores: error que se anuncia al validar el texto a enviar.
        return _("Escribe un mensaje antes de enviar")
    if len(texto_limpio) > maximo:
        if red:
            # Traductores: error que se anuncia al validar el texto a enviar. {largo} es cuántos caracteres tiene, {maximo} el máximo y {red} la red que lo impone.
            return _("El mensaje tiene {largo} caracteres y el máximo es "
                     "{maximo} en {red}").format(
                         largo=len(texto_limpio), maximo=maximo, red=red)
        # Traductores: error que se anuncia al validar el texto a enviar. {largo} es cuántos caracteres tiene y {maximo} el máximo.
        return _("El mensaje tiene {largo} caracteres y el máximo es {maximo}").format(largo=len(texto_limpio), maximo=maximo)
    return ""


def limpiar(texto) -> str:
    return texto.strip()


def etiqueta_con_motivo(base, motivo) -> str:
    if not motivo:
        return base
    return f"{base} ({motivo[0].lower()}{motivo[1:]})"


def preparar_mencion(autor, texto="") -> str:
    """Texto del cuadro con la mención delante, sin repetirla."""
    nombre = (autor or "").strip().lstrip("@")
    if not nombre:
        return texto
    mencion = f"@{nombre} "
    if texto.startswith(mencion):
        return texto
    if texto == mencion.rstrip():
        return mencion
    return mencion + texto


def como_frase(texto) -> str:
    """El texto cerrado con punto, para leer otra frase detrás con su pausa."""
    texto = str(texto).rstrip()
    return texto if not texto or texto[-1] in ".!?…" else texto + "."
