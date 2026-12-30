# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Atajos del chat que valen en cualquier programa.

`Ctrl+Mayús+1` a `Ctrl+Mayús+0` leen con el lector los diez últimos mensajes
de la lista del chat: 1 el último, 0 el décimo desde el final. `Ctrl+Mayús`
con las dos teclas a la derecha del cero pasan al filtro anterior o
siguiente. De fábrica valen solo dentro de la app; la casilla de
Preferencias, Lectura, los hace valer en cualquier programa, como los
atajos de música. No lee atributos privados de nadie: la lista se recorre
con `GetCount` y `GetString`.
"""

from __future__ import annotations

from guyrapu.core import atajos as _atajos_fijos
from guyrapu.core.idioma import N_
from guyrapu.ui import grupo_de_atajos
from guyrapu.ui.atajos_globales import combinacion_ctrl_mayus
from guyrapu.ui.chat_vacio import filas_de_chat
from guyrapu.ui.lista_chat import texto_reciente


# Acciones fijas de recientes, en orden: el índice da el id desde BASE_IDS.
ORDEN = (
    "chat_reciente_1",
    "chat_reciente_2",
    "chat_reciente_3",
    "chat_reciente_4",
    "chat_reciente_5",
    "chat_reciente_6",
    "chat_reciente_7",
    "chat_reciente_8",
    "chat_reciente_9",
    "chat_reciente_10",
)

# Filtro anterior y siguiente, en el orden del menú. Van después de los
# recientes para que sus ids no cambien.
ORDEN_FILTRO = (
    "chat_filtro_anterior",
    "chat_filtro_siguiente",
)
ORDEN_GLOBALES = ORDEN + ORDEN_FILTRO

# Base de los ids propios para `RegisterHotKey`, lejos de los de música.
BASE_IDS = 0xB100

TEXTO_ACTIVOS = N_("Mensajes recientes del chat en cualquier aplicación")
TEXTO_SOLO = N_("Mensajes recientes del chat solo en {app}")


class LecturaRecientes(grupo_de_atajos.GrupoDeAtajos):
    """Lee un mensaje reciente por su posición y maneja sus atajos globales.

    `ventana` es el frame, `lista` es `lb_chat` y `config` el dict de
    configuración. `cola` es la cola de la voz; con la preferencia en «voz»
    el mensaje se adelanta ahí en vez de anunciarse. Nunca lanza: registrar
    o soltar puede fallar (otro programa tiene la combinación, la ventana
    se cerró) y se informa con el anuncio de fallo, no con excepciones.
    """

    def __init__(self, ventana, lista, config, cola=None, acciones=None) -> None:
        self._lista = lista
        self._cola = cola
        self._acciones_chat = acciones
        acciones_atajos = {accion: (lambda n=n: self.leer(n))
                           for n, accion in enumerate(ORDEN, start=1)}
        acciones_atajos["chat_filtro_anterior"] = (
            lambda: self.cambiar_filtro(-1))
        acciones_atajos["chat_filtro_siguiente"] = (
            lambda: self.cambiar_filtro(1))
        super().__init__(
            ventana, acciones_atajos, ORDEN_GLOBALES, BASE_IDS,
            combinacion_ctrl_mayus, self._textos, config,
            clave="lectura_atajos_globales",
            texto_activos=TEXTO_ACTIVOS, texto_solo=TEXTO_SOLO)

    def leer(self, n: int) -> None:
        """Anuncia el mensaje `n` desde el final de la lista del chat."""
        from guyrapu.ui import gui as _gui
        texto = texto_reciente(filas_de_chat(self._lista), n)
        if (self.config.get("lectura_recientes") == "voz"
                and self._cola is not None):
            self._cola.adelantar({"texto_tts": texto, "autor": ""})
        else:
            _gui.anunciar(texto, a_la_vista=False)

    def cambiar_filtro(self, paso: int) -> None:
        """Pasa el filtro del chat al anterior o al siguiente."""
        if self._acciones_chat is not None:
            self._acciones_chat.cambiar_filtro(paso)

    def _textos(self) -> dict:
        """Los atajos efectivos del chat, acción → texto guardado."""
        return {accion: _atajos_fijos.ATAJOS_FIJOS_DEFAULTS[accion]
                for accion in ORDEN_GLOBALES}
