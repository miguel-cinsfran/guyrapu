# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso del diseño del chat en el vídeo del Asistente de configuración inicial."""

from __future__ import annotations

from guyrapu.core.idioma import N_
from guyrapu.ui.diseno_de_chat import DisenoDeChat
from guyrapu.ui.preparar_paso import Paso

ID = "chat_video"
NOMBRE = N_("Chat en el vídeo")
TITULO = N_("Elige cómo se ve el chat en el vídeo")
FRASE = N_(
    "Es lo que ve el público de tu directo. Se puede cambiar cuando quieras "
    "en Preferencias.")


class PasoChatVideo(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoChatVideo"
    a_medida = True

    @classmethod
    def corresponde(cls, contexto) -> bool:
        return bool(contexto.transmitir)

    def __init__(self, contexto):
        super().__init__(contexto)
        self._diseno = DisenoDeChat()
        self._inicial = ""

    @property
    def cho_diseno_chat(self):
        return self._diseno.cho_diseno_chat

    @property
    def txt_aspecto_chat(self):
        return self._diseno.txt_aspecto_chat

    def _armar(self, vs):
        self._diseno.crear(self.panel, vs)
        self._diseno.poner(str(self.leer("overlay", "diseno_chat") or ""))
        self._inicial = self._diseno.elegido()

    def guardar(self) -> bool:
        from guyrapu.ui import preparar_pasos

        elegido = self._diseno.elegido()
        if elegido == self._inicial:
            return True
        if not preparar_pasos.guardar_cambio(
                self.frame, "overlay", "diseno_chat", str(elegido)):
            return False
        self._inicial = elegido
        return True
