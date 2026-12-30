# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Colecciones de Interacción que apuntan a un medio por su nombre.

Puro y sin wx. Única razón para cambiar: qué página de la ventana usa el
nombre de un medio y en qué campo lo guarda.
"""

from __future__ import annotations

import importlib

from guyrapu.core import datos_guardados, diagnostico, paths

logger = diagnostico.obtener_logger(__name__)

# Página de la ventana, módulo que carga y guarda, función de paths, campo.
COLECCIONES = (
    ("comandos", "guyrapu.interaction.comandos_guardados", "comandos",
     "medio"),
    ("disparadores", "guyrapu.interaction.disparadores_guardados",
     "disparadores", "medio"),
    ("mensajes", "guyrapu.capture.programados", "mensajes_programados",
     "medio"),
    ("metas", "guyrapu.interaction.metas_guardadas", "metas", "festejo"),
)


def _modulo(nombre):
    return importlib.import_module(nombre)


def contar(nombre) -> int:
    nombre = datos_guardados.texto_limpio(nombre)
    if not nombre:
        return 0
    total = 0
    for pagina, nombre_modulo, ruta, campo in COLECCIONES:
        try:
            elementos = _modulo(nombre_modulo).cargar(
                getattr(paths, ruta)())
        except Exception as exc:
            logger.exception("No se pudo leer los usos de %s: %s",
                             pagina, exc)
            continue
        total += sum(
            1 for elemento in elementos
            if datos_guardados.texto_limpio(elemento.get(campo)) == nombre)
    return total


def renombrar(anterior, nuevo) -> list[str]:
    anterior = datos_guardados.texto_limpio(anterior)
    nuevo = datos_guardados.texto_limpio(nuevo)
    if not anterior or anterior == nuevo:
        return []
    cambiadas = []
    for pagina, nombre_modulo, ruta, campo in COLECCIONES:
        try:
            modulo = _modulo(nombre_modulo)
            ruta_archivo = getattr(paths, ruta)()
            elementos = modulo.cargar(ruta_archivo)
            cambio = False
            for elemento in elementos:
                if (datos_guardados.texto_limpio(elemento.get(campo))
                        == anterior):
                    elemento[campo] = nuevo
                    cambio = True
            if not cambio:
                continue
            modulo.guardar(ruta_archivo, elementos)
            cambiadas.append(pagina)
        except Exception as exc:
            logger.exception("No se pudieron actualizar los usos de %s: %s",
                             pagina, exc)
    return cambiadas
