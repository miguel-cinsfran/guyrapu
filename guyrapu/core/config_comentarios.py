# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Comentarios que acompañan a cada sección de config.ini de fábrica."""

from __future__ import annotations

from guyrapu.core import plataformas

# Comentarios útiles por sección (breves y prácticos)
COMENTARIOS: dict[str, str] = {
    "voz": (
        "# Motor de voz: sapi, onecore o elevenlabs. Voz vacía es la\n"
        "# primera del sistema; se guarda por nombre. La salida es el nombre\n"
        "# de la salida de audio de la voz para Phonon y Piper; vacía usa la\n"
        "# predeterminada. La voz principal y la secundaria se cambian en\n"
        "# Preferencias > Voces. Con ElevenLabs,\n"
        "# voz_respaldo es la voz de Windows que suena si falla o se pasa\n"
        "# el límite de caracteres (elevenlabs_tope, 0 sin límite), y\n"
        "# elevenlabs_solo_importantes reserva la nube para Super Chats,\n"
        "# stickers, miembros, cofres, el dueño del canal y los moderadores.\n"
    ),
    "cola": "# Cola de lectura: con límite descarta los más antiguos si se llena.\n",
    "reconexion": "# Reconexión automática si se corta el chat.\n",
    "lectura": (
        "# Qué parte del mensaje se lee: nombre y mensaje, solo uno, etc.\n"
        "# recientes elige quién lee los mensajes recientes: el lector de\n"
        "# pantalla (lector) o la voz de la app (voz).\n"
        "# Leer los mensajes recientes en cualquier programa con Ctrl+Mayús y un número.\n"
    ),
    "filtros": "# Listas en minúsculas, separadas por comas. Vacías no filtran.\n",
    "texto": "# Limpieza del texto antes de leer y longitud máxima en caracteres.\n",
    "atajos": (
        "# Atajos por familia: Ctrl reproductor, Alt chat, Ctrl+Shift ventanas y "
        "Alt+Shift directo.\n"
        "# F voz y Ctrl+Alt música. F9-F12 se guardan pero no se editan. "
        "Alt+F4 y F6 no se guardan.\n"
    ),
    "ui": (
        "# Interfaz: fuente del chat y opciones visibles.\n"
        "# confirmar_salida pregunta antes de salir con chat o\n"
        "# transmisión en curso; sonido_inicio suena al arrancar.\n"
        "# idioma: windows o un código (es, en); se aplica al reiniciar.\n"
        "# avisos_cuadro muestra también en un cuadro los resultados importantes.\n"
        "# barra_de_menus_fija deja la barra de menús siempre a la vista;\n"
        "# si no, aparece con Alt o F10.\n"
    ),
    "sesion": "# Silenciar lectura al arrancar.\n",
    plataformas.TIKTOK: "# Usuario de TikTok. Los avisos de cada evento van en [eventos].\n",
    "eventos": "# Modo de cada evento; se cambia en Preferencias > Eventos del directo.\n",
    "diagnostico": "# Registro detallado para diagnosticar errores (requiere reiniciar).\n",
    "overlay": "# Chat en el vídeo para transmitir por navegador (overlay web).\n",
    "obs": "# Integración con OBS: nombre de la fuente de micrófono.\n",
    "transmision": (
        "# Transmisión: destino del directo y datos del directo de\n"
        "# YouTube (se piden al transmitir y se recuerdan). La\n"
        "# descripción guarda los saltos de línea como \\n.\n"
        "# La cámara de la escena actual se busca sola; camara_fuente\n"
        "# la fija por nombre. camara_invertir invierte izquierda y\n"
        "# derecha además del espejo que informa OBS. Con\n"
        "# camara_atajos_globales, los atajos de cámara valen en\n"
        "# cualquier aplicación. Con escena_atajos_globales, describir\n"
        "# la escena y la consulta rápida a la IA valen en cualquier\n"
        "# aplicación.\n"
        "# clips: 0 desactivados, 30 o 60 segundos de búfer.\n"
        "# clips_chat: permitir !clip en el chat; clips_chat_espera: minutos\n"
        "# entre clips pedidos desde el chat.\n"
        "# perfil_horizontal y perfil_vertical: perfiles de OBS con los que\n"
        "# se transmite según la orientación; vacío no cambia el que tenga OBS.\n"
        "# perfil_grabar: perfil de OBS con el que se graba; vacío usa el actual.\n"
    ),
    "estado": (
        "# Componentes que anuncia F2. true se dice, false se omite.\n"
        "# Se elige en Preferencias > Estado. El orden en que se dice es fijo.\n"
    ),
    "descargas": (
        "# Gestor de descargas con yt-dlp. Formato: mp4 | webm | mp3 | m4a.\n"
        "# Bitrate solo para audio. Carpeta portable junto al ejecutable.\n"
    ),
    "actualizaciones": (
        "# Buscar actualizaciones de la app al iniciar y qué versiones mirar:\n"
        "# estable (solo estables) o beta (estables y betas).\n"
    ),
    "musica": (
        "# Música local: carpeta de la biblioteca, orden y opciones de\n"
        "# reproducción. La salida es el identificador de un dispositivo\n"
        "# de audio de libVLC; vacía usa el predeterminado del sistema.\n"
        "# pedidos_donde: final, continuacion o ahora, para el comando de música.\n"
        "# pedidos_duracion en minutos; pedidos_persona y pedidos_total son cupos.\n"
    ),
    "ia": (
        "# Preguntar a la IA sobre la imagen. La clave de cada proveedor no\n"
        "# va acá: se guarda en el Administrador de credenciales de Windows.\n"
        "# Pregunta vacía usa la de fábrica. Dirección solo para «Otro\n"
        "# compatible con OpenAI». Tiempo de espera en segundos.\n"
    ),
}
