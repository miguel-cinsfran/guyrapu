# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los comandos del menú que solo abren una ventana.

Cada ventana se importa al abrirla: importarla desde el menú la cargaría al
arrancar, se use o no.
"""

from __future__ import annotations


def asistente(frame):
    from guyrapu.ui import preparar_ventana
    preparar_ventana.abrir(frame)


def informe_de_problema(frame):
    from guyrapu.ui import dialogo_informe_problema
    dialogo_informe_problema.abrir(frame)


def voces(frame):
    from guyrapu.ui import voces_ventana
    voces_ventana.abrir(frame)


def avisos_recientes(frame):
    from guyrapu.ui import avisos_ventana
    avisos_ventana.abrir(frame)
