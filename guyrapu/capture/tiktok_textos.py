# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se le dice a la persona cuando no se puede escribir en TikTok."""

from __future__ import annotations

from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.core.idioma import N_, _

_TEXTOS = {
    Motivo.SIN_EDGE: N_(
        "No se encontró Microsoft Edge. Instálalo para escribir en TikTok."),
    Motivo.PERFIL_EN_USO: N_(
        "La ventana de Edge de Guyrapu sigue abierta. Ciérrala y vuelve a "
        "intentarlo."),
    Motivo.SIN_SESION: N_(
        "No hay ninguna sesión de TikTok. Iníciala en Preferencias, "
        "categoría TikTok."),
    Motivo.PAGINA_NO_CARGO: N_(
        "No se pudo conectar con TikTok. Comprueba la conexión a Internet y "
        "vuelve a intentarlo."),
    Motivo.NO_EN_DIRECTO: N_("La cuenta no está en directo en TikTok."),
    Motivo.LIMITADO: N_(
        "TikTok no acepta mensajes en este momento. Espera unos minutos y "
        "vuelve a intentarlo."),
    Motivo.RECHAZADO: N_("TikTok rechazó el mensaje."),
    Motivo.NO_CONFIRMO: N_(
        "TikTok no confirmó el mensaje. Comprueba si está en el chat antes "
        "de volver a enviarlo."),
}


def texto(error) -> str:
    """Qué pasó y qué hacer; un error desconocido se cuenta como de conexión."""
    if not isinstance(error, ErrorEscritura):
        return _(_TEXTOS[Motivo.PAGINA_NO_CARGO])
    if error.motivo is Motivo.RECHAZADO and error.detalle:
        # Traductores: {detalle} es la explicación que dio TikTok.
        return _("TikTok rechazó el mensaje: {detalle}").format(
            detalle=error.detalle)
    return _(_TEXTOS[error.motivo])
