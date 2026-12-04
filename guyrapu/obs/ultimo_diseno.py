# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El último diseño aplicado a cada escena, recordado entre sesiones.

Una sola razón para cambiar: cómo se recuerda y se devuelve el diseño que
se aplicó por última vez en una escena de OBS. No habla con OBS ni con wx:
guarda un JSON por escena y reutiliza la conversión de `disenos_guardados`.
"""

from __future__ import annotations

import time

from guyrapu.core import archivos, diagnostico, rutas_escena
from guyrapu.obs import disenos_guardados

logger = diagnostico.obtener_logger(__name__)


def recordar(escena, nombre, diseno):
    """Guarda el diseño aplicado como el último de esa escena."""
    datos = _leer()
    entrada = disenos_guardados.a_dict(nombre, diseno)
    entrada["aplicado"] = time.time()
    datos[escena] = entrada
    archivos.escribir_json_atomico(
        rutas_escena.disenos_aplicados(), datos, ensure_ascii=False)


def olvidar(escena):
    """Deja de recordar el diseño aplicado en esa escena."""
    datos = _leer()
    if datos.pop(escena, None) is not None:
        archivos.escribir_json_atomico(
            rutas_escena.disenos_aplicados(), datos, ensure_ascii=False)


def marca(escena):
    """El momento en que se aplicó el diseño de la escena, o None."""
    entrada = _leer().get(escena)
    if not isinstance(entrada, dict):
        return None
    return entrada.get("aplicado")


def ultimo(escena):
    """El par (nombre, diseño) recordado para la escena, o None."""
    entrada = _leer().get(escena)
    if entrada is None:
        return None
    try:
        return entrada["nombre"].strip(), disenos_guardados.desde_dict(entrada)
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        logger.warning("Se descartó el diseño recordado de %s: %s", escena, error)
        return None


def _leer():
    datos = archivos.leer_json(rutas_escena.disenos_aplicados(), {})
    if not isinstance(datos, dict):
        logger.warning("El archivo de diseños aplicados no es un objeto")
        return {}
    return datos
