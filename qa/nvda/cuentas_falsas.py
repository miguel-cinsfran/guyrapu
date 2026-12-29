# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las cuentas de YouTube y TikTok de mentira que usa el carril de NVDA."""

from __future__ import annotations

from concurrent.futures import Future

CUENTA_TIKTOK = "cuenta_de_prueba"
CHAT_ID = "chat-de-prueba"


class ClienteFalso:
    def __init__(self, credenciales=None):
        self._credenciales = credenciales

    def enviar_mensaje_live(self, lcid, texto):
        return None

    def token_actualizado(self):
        return None

    def detalles_directo(self, video_id):
        return {"espectadores": 0, "comienzo": ""}

    def datos_chat_directo(self, video_id):
        return {"hay_video": True, "hay_directo": True,
                "live_chat_id": CHAT_ID, "canal_id": ""}

    def leer_comentarios(self, video_id, page_token="", orden=""):
        return [], ""

    def id_canal_propio(self):
        return ""

    def banear_usuario(self, lcid, canal_id, segundos):
        return None


class EscritorFalso:
    def preparar(self):
        return None

    def enviar(self, usuario, texto):
        futuro = Future()
        futuro.set_result("mensaje-de-prueba")
        return futuro

    def cerrar(self):
        return None


class EdgeFalso:
    def __init__(self, perfil=None, origen=None):
        self._perfil = perfil
        self._origen = origen

    def abrir(self):
        return None

    def cerrar(self):
        return None

    def tiene_sesion(self):
        return True

    def usuario(self):
        return CUENTA_TIKTOK

    def identificador(self):
        return "1001"

    def evaluar(self, guion, *args):
        return {}


ESCRITOR_FALSO = EscritorFalso()
