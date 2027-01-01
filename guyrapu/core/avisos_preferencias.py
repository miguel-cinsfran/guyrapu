# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Avisos que deja el guardado de Preferencias.

La ventana principal los dice al recuperar el foco; acá solo se deciden.
"""

from __future__ import annotations

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _

REINICIO = N_(
    "El cambio del registro detallado se aplica al reiniciar la aplicación.")
PUERTO = N_(
    "El puerto del chat en el vídeo se aplica al desactivarlo y volver a "
    "activarlo desde el panel de transmisión.")
PUERTO_FABRICA = catalogo_ajustes.fabrica(
    catalogo_ajustes.ajuste("overlay", "puerto"))


def cambios_avisados(antes: dict, config: dict) -> list[tuple[str, str]]:
    """Los pares (sección, clave) que cambiaron entre `antes` y `config`.

    Puro: compara los valores de antes y después de volcar los controles.
    """
    cambiados = []
    if config.get("registro_detallado", True) != bool(
            antes.get("registro_detallado", True)):
        cambiados.append(("diagnostico", "registro_detallado"))
    puerto_anterior = int(antes.get("overlay_puerto", PUERTO_FABRICA))
    if config.get("overlay_puerto", PUERTO_FABRICA) != puerto_anterior:
        cambiados.append(("overlay", "puerto"))
    return cambiados


def aviso_de_ajuste(seccion: str, clave: str, config: dict):
    """El aviso sin traducir que deja cambiar un ajuste con esta config, o None.

    Puro: sin wx. Decide lo mismo para Guardar de Preferencias y para la
    aplicación de IA.
    """
    if (seccion, clave) == ("diagnostico", "registro_detallado"):
        return REINICIO
    # El servidor del panel ya escucha en el puerto viejo; no se reinicia
    # solo, así que se avisa dónde se aplica.
    if (seccion, clave) == ("overlay", "puerto") and \
            config.get("overlay_activo", False):
        return PUERTO
    return None


def avisos_al_guardar(fallo_guardado: bool, motor_no_disponible: bool,
                      cambiados, config: dict) -> list[str]:
    """Los avisos que la ventana principal dice después de guardar.

    `cambiados` es la lista de `(seccion, clave)` que cambiaron; cada uno
    aporta su aviso, si corresponde, según `aviso_de_ajuste`.
    """
    # Los avisos se juntan acá y los dice la ventana principal una sola vez,
    # ya con el foco de vuelta en ella: anunciarlos antes de cerrar hacía que
    # el cambio de foco los cortara entre sí.
    guardado = _("Preferencias guardadas.")
    fallo = _("Las preferencias se aplicaron, pero no se pudieron guardar "
              "en el disco. Se perderán al cerrar la aplicación.")
    avisos = [guardado if not fallo_guardado else fallo]
    if motor_no_disponible:
        avisos.append(_("El motor elegido no está disponible, se conserva el anterior."))
    for seccion, clave in cambiados:
        aviso = aviso_de_ajuste(seccion, clave, config)
        if aviso is not None:
            avisos.append(_(aviso))
    return avisos
