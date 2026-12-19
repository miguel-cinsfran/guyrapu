# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría OBS que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_
from guyrapu.obs import disenos_chat

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("overlay", "puerto", "overlay_puerto", int, 1024, 65535,
                  rotulo=N_("Puerto del chat en el vídeo"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("overlay", "diseno_chat", "overlay_diseno_chat", str,
                  opciones=disenos_chat.CLAVES,
                  rotulo=N_("Diseño del chat en el vídeo"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "avisar_sobrecarga", "avisar_sobrecarga", bool,
                  rotulo=N_("Avisar si OBS se sobrecarga"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "titulo_estado_obs", "titulo_estado_obs", bool,
                  rotulo=N_("Mostrar en el título de la ventana si se transmite o se graba"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "clips_chat", "clips_chat", bool,
                  rotulo=N_("Permitir clips pedidos desde el chat"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "clips_chat_espera", "clips_chat_espera", int,
                  1, 60,
                  rotulo=N_("Espera entre clips del chat (minutos)"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "seguir_ventana_activa",
                  "seguir_ventana_activa", bool,
                  rotulo=N_("Captura de ventana que sigue la ventana activa"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "mantener_diseno", "mantener_diseno", bool,
                  rotulo=N_("Mantener diseño de la escena al aire"),
                  categoria=categorias_preferencias.OBS),
)
