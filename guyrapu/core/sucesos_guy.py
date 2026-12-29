# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que Guy entiende del directo y lo que cuenta de la sesión, sin wx."""

from __future__ import annotations

from guyrapu.core.config import TIPO_COFRE, TIPO_STICKER, TIPO_SUPERCHAT, TIPO_TEXTO

SUCESOS = {
    "conectado": "conectado",
    "al_aire": "al_aire",
    "meta_cumplida": "meta",
    "meta": "meta",
    "regalo_chico": "regalo",
    "regalo_mediano": "regalo",
    "regalo_grande": "regalo",
    "superchat": "regalo",
    "seguir": "seguidor",
    "nuevo_miembro": "miembro",
    "chat_cortado": "corte",
    "restream_sin_senal": "corte",
    "chat_reconectado": "vuelta",
    "restream_senal_vuelve": "vuelta",
    "fin_directo": "fin",
    "directo_finalizado": "fin",
}

CIERRAN = frozenset(("desconectado", "fin_directo",
                     "directo_finalizado"))
MINUTOS_DE_SILENCIO = 5
SEGUNDOS_DE_SILENCIO = MINUTOS_DE_SILENCIO * 60
_REGALOS = (TIPO_SUPERCHAT, TIPO_STICKER, TIPO_COFRE)


def suceso_de(evento):
    """El suceso de Guy para el evento de sonido, o None si no le toca."""
    return SUCESOS.get(evento)


def _persona(registro):
    return (getattr(registro, "plataforma", ""),
            getattr(registro, "autor", "")
            or getattr(registro, "identificador", ""))


class Cuenta:
    """Mensajes, personas y regalos de la sesión, con el último mensaje."""

    def __init__(self):
        self.conectado = False
        self.inicio = None
        self.fin = None
        self.ultimo_mensaje = None
        self.avisado_silencio = False
        self.mensajes = 0
        self.regalos = 0
        self._personas = set()

    def reiniciar(self, ahora):
        """La sesión empieza de cero al conectar el chat."""
        self.conectado = True
        self.inicio = ahora
        self.fin = None
        self.ultimo_mensaje = ahora
        self.avisado_silencio = False
        self.mensajes = 0
        self.regalos = 0
        self._personas.clear()

    def cerrar(self, ahora):
        """Cierra la sesión y congela los minutos en el momento del cierre."""
        if self.fin is not None:
            return
        self.conectado = False
        self.avisado_silencio = True
        if self.inicio is not None:
            self.fin = ahora

    def anotar(self, registro, ahora):
        if getattr(registro, "tipo", "") == TIPO_TEXTO:
            self.mensajes += 1
            self._personas.add(_persona(registro))
            self.ultimo_mensaje = ahora
            self.avisado_silencio = False
        elif getattr(registro, "tipo", "") in _REGALOS:
            self.regalos += 1

    def revisar_silencio(self, ahora):
        """Dice si toca avisar del chat callado; avisa una sola vez."""
        if (not self.conectado or self.ultimo_mensaje is None
                or self.avisado_silencio):
            return False
        if ahora - self.ultimo_mensaje < SEGUNDOS_DE_SILENCIO:
            return False
        self.avisado_silencio = True
        return True

    def datos(self, ahora):
        minutos = 0
        if self.inicio is not None:
            referencia = self.fin if self.fin is not None else ahora
            minutos = max(0, int((referencia - self.inicio) // 60))
        return {
            "mensajes": self.mensajes,
            "personas": len(self._personas),
            "regalos": self.regalos,
            "minutos": minutos,
        }
