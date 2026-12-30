# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los pasos del Asistente de configuración inicial y la pieza común para guardar un ajuste."""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _

MARGEN = 24
ANCHO_VENTANA = 760
ALTO_VENTANA = 520
ANCHO_FRANJA = 236

TEXTO_ERROR_GUARDAR = N_(
    "No se pudo guardar la configuración. Comprueba que el archivo se pueda escribir.")
TITULO_VENTANA = N_("Asistente de configuración inicial")


@dataclass
class Contexto:
    """Lo que un paso necesita para leer y guardar ajustes."""

    frame: object
    transmitir: bool = False
    omitidos: tuple[str, ...] = ()
    ia_instalada: tuple[str, ...] | None = None
    eleccion: tuple | None = None
    obs_instalado: bool | None = None


def guardar_cambio(frame, seccion: str, clave: str, texto: str) -> bool:
    """Guarda un ajuste de catálogo solo si cambió y lo aplica en caliente."""
    from guyrapu.ui import gui_aplicar_preferencias

    entrada = catalogo_ajustes.ajuste(seccion, clave)
    actual = gui_aplicar_preferencias.leer_ajuste(frame, entrada)
    deseado = catalogo_ajustes.convertir(entrada, texto)
    if actual == deseado:
        return True
    try:
        gui_aplicar_preferencias.aplicar_ajuste(frame, entrada, texto)
    except ValueError:
        from guyrapu.ui import aviso_importante
        aviso_importante.avisar(_(TEXTO_ERROR_GUARDAR), "error", error=True)
        return False
    return True


from guyrapu.ui import (preparar_aspecto, preparar_chat_video,  # noqa: E402
                        preparar_cuentas, preparar_equipo, preparar_final,
                        preparar_ia, preparar_lectura, preparar_obs,
                        preparar_uso, preparar_voz)

PASOS = (preparar_uso.PasoUso, preparar_cuentas.PasoCuentas,
         preparar_voz.PasoVoz, preparar_lectura.PasoLectura,
         preparar_aspecto.PasoAspecto, preparar_chat_video.PasoChatVideo,
         preparar_obs.PasoObs, preparar_equipo.PasoEquipo,
         preparar_ia.PasoIA, preparar_final.PasoFinal)
