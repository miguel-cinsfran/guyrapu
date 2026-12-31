# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los comandos del menú que solo abren una ventana.

Cada ventana se importa al abrirla: importarla desde el menú la cargaría al
arrancar, se use o no.
"""

from __future__ import annotations

from guyrapu.core.idioma import _


def al_usar_voz(frame, motor, voz):
    """Guarda motor y voz como principal y lo aplica en caliente una vez."""
    from guyrapu.core import config, paths
    from guyrapu.ui import gui_aplicar_preferencias
    from guyrapu.voice import motores

    guardado = config.guardar_opciones(paths.config_ini(), [
        ("voz", "motor", motor), ("voz", "voz", voz)])
    frame._config["motor"] = motor
    frame._config["voz"] = voz
    voces = list(motores.listar_voces(motor))
    if voces:
        frame._voces_menu = voces
        frame._voz_idx = -1
    gui_aplicar_preferencias.aplicar_cambios(frame, anunciar=False)
    if not guardado:
        return (_("Las preferencias se aplicaron, pero no se pudieron guardar "
                  "en el disco. Se perderán al cerrar la aplicación."), "error")
    return _("Voz principal: {nombre}").format(nombre=voz)


def buscar(frame):
    from guyrapu.ui import buscar_ventana
    buscar_ventana.abrir(frame)


def asistente(frame):
    from guyrapu.ui import preparar_ventana
    preparar_ventana.abrir(frame)


def informe_de_problema(frame):
    from guyrapu.ui import dialogo_informe_problema
    dialogo_informe_problema.abrir(frame)


def voces(frame):
    from guyrapu.ui import voces_ventana
    voces_ventana.abrir(
        frame, al_usar=lambda motor, voz: al_usar_voz(frame, motor, voz))


def avisos_recientes(frame):
    from guyrapu.ui import avisos_ventana
    avisos_ventana.abrir(frame)
