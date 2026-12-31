# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las ventanas del menú Ayuda que recorre el carril y con qué datos se abren.

Su única razón para cambiar es qué ventanas del menú Ayuda recorre el carril
y con qué datos inventados. Los dobles de conexión son los de
ventanas_principal.
"""

from __future__ import annotations

from guyrapu.core.paquete_release import PaqueteElegido
from guyrapu.voice import proveedores

VOCES = ("Voz de prueba", "Otra voz")
CONFIGURACION = {
    "motor": proveedores.PREDETERMINADO,
    "voz": VOCES[0],
    "velocidad_voz": 50,
    "volumen": 1.0,
    "tono": 50,
    "formato_prefijo": "nombre_mensaje",
    "limpiar_emojis": True,
    "eliminar_urls": True,
    "guy_sonidos": "todo",
    "sonido_inicio": True,
    "guy_mostrar": True,
    "tamanio_fuente_chat": 12,
    "preparacion": "hecha",
}
VERSION_NUEVA = "99.0.0"
NOVEDADES = (
    "Corrige la lectura del chat de YouTube.",
    "Mejora la voz y sus pausas.",
    "Suma atajos para la cola.",
)
NOTAS = "\n".join(f"- {punto}" for punto in NOVEDADES)
PAQUETE = PaqueteElegido(
    version=VERSION_NUEVA,
    notas=NOTAS,
    url_zip="https://ejemplo.com/guyrapu-99.0.0.zip",
    url_firma="https://ejemplo.com/guyrapu-99.0.0.zip.sha256",
    tamanio=None,
)
ESTADO_PREPARAR = "ayuda_preparar"
SOLTAR_PREPARAR = "ayuda_preparar_suelta"
ESTADO_ACTUALIZACION = "ayuda_actualizacion"
SOLTAR_ACTUALIZACION = "ayuda_actualizacion_suelta"
ESPERA_PRINCIPAL = "Enlace del directo o vídeo"

_PENDIENTES = {
    ESTADO_PREPARAR: [],
    ESTADO_ACTUALIZACION: [],
}


def _reemplazar(clave, modulo, nombre, valor):
    anterior = getattr(modulo, nombre)
    _PENDIENTES[clave].append((modulo, nombre, anterior))
    setattr(modulo, nombre, valor)


def _restaurar(clave):
    cambios = _PENDIENTES[clave]
    while cambios:
        modulo, nombre, anterior = cambios.pop()
        setattr(modulo, nombre, anterior)


def _aplicar_preparar(_ventana):
    from guyrapu.capture import tiktok_sesion
    from guyrapu.obs import obs_lanzador
    from guyrapu.ui import gui_aplicar_preferencias
    from guyrapu.voice import motores
    from guyrapu.youtube import credenciales
    from qa.nvda import dobles_aplicaciones_ia

    dobles_aplicaciones_ia.poner()
    _reemplazar(ESTADO_PREPARAR, motores, "listar_voces",
                lambda *args, **kwargs: list(VOCES))
    _reemplazar(ESTADO_PREPARAR, obs_lanzador, "ruta_obs", lambda: "")
    _reemplazar(
        ESTADO_PREPARAR, gui_aplicar_preferencias, "leer_ajuste",
        lambda _frame, entrada: CONFIGURACION.get(entrada.en_memoria, ""))
    _reemplazar(ESTADO_PREPARAR, credenciales, "hay_sesion",
                lambda: False)
    _reemplazar(ESTADO_PREPARAR, tiktok_sesion, "hay_sesion",
                lambda: False)


def _soltar_preparar(_ventana):
    from qa.nvda import dobles_aplicaciones_ia

    _restaurar(ESTADO_PREPARAR)
    dobles_aplicaciones_ia.devolver()


def _descarga_bloqueada(*args, **kwargs):
    from guyrapu.core.actualizacion import ResultadoDescarga

    return ResultadoDescarga(False, "no se descarga en el carril de NVDA")


def _con_paquete(original):
    def abrir(frame, paquete=None, al_arrancar=False):
        return original(
            frame,
            paquete=PAQUETE if paquete is None else paquete,
            al_arrancar=al_arrancar)
    return abrir


def _aplicar_actualizacion(_ventana):
    from guyrapu.core import actualizacion
    from guyrapu.ui import gui_actualizar_app

    original = gui_actualizar_app.abrir_ventana_actualizacion
    _reemplazar(ESTADO_ACTUALIZACION, gui_actualizar_app,
                "abrir_ventana_actualizacion", _con_paquete(original))
    _reemplazar(ESTADO_ACTUALIZACION, actualizacion, "descargar_paquete",
                _descarga_bloqueada)


def _soltar_actualizacion(_ventana):
    _restaurar(ESTADO_ACTUALIZACION)


ESTADOS = {
    ESTADO_PREPARAR: _aplicar_preparar,
    SOLTAR_PREPARAR: _soltar_preparar,
    ESTADO_ACTUALIZACION: _aplicar_actualizacion,
    SOLTAR_ACTUALIZACION: _soltar_actualizacion,
}


def _entrada(nombre, menu, titulo, primero, estado, soltar, acciones,
             **extra):
    return {
        "nombre": nombre,
        "menu": menu,
        "titulo": titulo,
        "primero": primero,
        "preparar": [{"clase": "estado", "nombre": estado}],
        "deshacer": [{"clase": "estado", "nombre": soltar}],
        "acciones": list(acciones),
        **extra,
    }


VENTANAS = (
    _entrada(
        "preparar", "Ayuda > Asistente de configuración inicial…",
        "Asistente de configuración inicial", "Leer chat",
        ESTADO_PREPARAR, SOLTAR_PREPARAR, (
            {"control": "Siguiente", "espera": "Paso 2 de 8"},
            {"control": "Siguiente", "espera": "Paso 3 de 8"},
            {"control": "Siguiente", "espera": "Paso 4 de 8"},
            {"control": "Siguiente", "espera": "Paso 5 de 8"},
            {"control": "Siguiente", "espera": "Paso 6 de 8"},
            {"control": "Siguiente", "espera": "Paso 7 de 8"},
            {"control": "Omitir", "espera": "Paso 8 de 8"},
            {"gesto": "escape", "espera": ESPERA_PRINCIPAL,
             "cierra": True},
        ),
        ajustes=[{"seccion": "ui", "clave": "asistente_camino",
                  "valor": "paso"}]),
    _entrada(
        "actualizacion", "Ayuda > Buscar actualizaciones…",
        "Buscar actualizaciones", "Abrir página",
        ESTADO_ACTUALIZACION, SOLTAR_ACTUALIZACION, (
            {"gesto": "escape", "espera": ESPERA_PRINCIPAL,
             "cierra": True},
        ),
        valor_variable=["Estado"]),
)
