# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las ventanas del chat que recorre el carril y el chat con que se abren.

Su única razón para cambiar es qué ventanas del chat recorre el carril y con
qué mensajes. Los dobles de conexión son los de ventanas_principal.
"""

from __future__ import annotations

HORA_MENSAJE = "20:15:00"
MENSAJES = (
    ("Ana", "Hola desde YouTube", HORA_MENSAJE, "youtube"),
    ("Beto", "Buen directo", HORA_MENSAJE, "youtube"),
    ("Cris", "Hola desde TikTok", HORA_MENSAJE, "tiktok"),
    ("Ana", "Otra vez por aquí", HORA_MENSAJE, "youtube"),
)
ESTADO = "chat_con_mensajes"
SOLTAR = "chat_sin_conexion"
ESPERA_PRINCIPAL = (
    "Enlace del directo o vídeo (hay una conexión activa)")


def _chat_con_mensajes(ventana):
    from qa.nvda import ventanas_principal as principal

    principal._sesion_falsa(True)
    principal.instalar_dobles()
    principal._limpiar(ventana)
    principal._poner_directo(ventana)
    url = f"https://www.tiktok.com/@{principal.CUENTA_TIKTOK}/live"
    if not ventana.conectar_chat_adicional(url):
        raise RuntimeError("no se conectó el chat adicional de TikTok")
    for autor, texto, hora, plataforma in MENSAJES:
        ventana.agregar_mensaje_chat(autor, texto, hora,
                                     plataforma=plataforma)
    ventana.chat_vivo.volcar_ya()
    ventana._actualizar_estado_online()


def _chat_sin_conexion(ventana):
    from qa.nvda import ventanas_principal as principal

    # El resumen de participación es del chat inventado: sin vaciarlo antes,
    # al desconectar se guardaría un archivo en la carpeta de datos.
    ventana.chat_vivo.participacion.limpiar()
    principal._sin_conexion(ventana)


ESTADOS = {
    ESTADO: _chat_con_mensajes,
    SOLTAR: _chat_sin_conexion,
}


def _entrada(nombre, menu, titulo, primero):
    return {
        "nombre": nombre,
        "menu": menu,
        "titulo": titulo,
        "primero": primero,
        "preparar": [{"clase": "estado", "nombre": ESTADO}],
        "deshacer": [{"clase": "estado", "nombre": SOLTAR}],
        "acciones": [{
            "gesto": "escape",
            "espera": ESPERA_PRINCIPAL,
            "cierra": True,
        }],
    }


VENTANAS = (
    _entrada("chat_buscar", "Chat > Buscar en el chat…",
             "Buscar en el chat", "Buscar en el chat"),
    _entrada("chat_participacion", "Chat > Participación en el chat…",
             "Participación en el chat", "Ana (YouTube): 2 mensajes"),
)
