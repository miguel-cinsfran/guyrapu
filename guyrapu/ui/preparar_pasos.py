# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los pasos del Asistente de configuración inicial y la pieza común para guardar un ajuste."""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario

MARGEN = formulario.MARGEN
ANCHO_VENTANA = 760
ALTO_VENTANA = 520
ANCHO_FRANJA = 236


def alto_interior(alto_util: int, marco: int) -> int:
    """Alto interior de la ventana: el de fábrica o el que entra en la pantalla."""
    return max(1, min(ALTO_VENTANA, alto_util - marco))

TEXTO_ERROR_GUARDAR = N_(
    "No se pudo guardar la configuración. Comprueba que el archivo se pueda escribir.")
TITULO_VENTANA = N_("Asistente de configuración inicial")


@dataclass
class Contexto:
    """Lo que un paso necesita para leer y guardar ajustes."""

    frame: object
    transmitir: bool = False
    recomendada: bool = True
    omitidos: tuple[str, ...] = ()
    omitidos_ids: tuple[str, ...] = ()
    ia_instalada: tuple[str, ...] | None = None
    eleccion: tuple | None = None
    obs_instalado: bool | None = None
    visibles: tuple[str, ...] | None = None
    ir_a: object = None
    al_cambiar_cuenta: object = None


def _oculta(clase, contexto) -> bool:
    return bool(getattr(clase, "a_medida", False)
                and getattr(contexto, "recomendada", False))


def actualizar_pasos(clases, objetos, omitidos, contexto):
    """Arma los pasos visibles del camino y calcula los omitidos."""
    contexto.omitidos = tuple(
        objetos[clase.id].nombre for clase in clases
        if clase.id in objetos and clase.id in omitidos
        and not _oculta(clase, contexto))
    visibles = []
    for clase in clases:
        if _oculta(clase, contexto) or not clase.corresponde(contexto):
            continue
        paso = objetos.get(clase.id)
        if paso is None:
            paso = clase(contexto)
            objetos[clase.id] = paso
        visibles.append(paso)
    vistos = {paso.id for paso in visibles}
    ids = tuple(clase.id for clase in clases
                if clase.id in omitidos and clase.id in vistos
                and not _oculta(clase, contexto))
    contexto.omitidos_ids = ids
    contexto.omitidos = tuple(objetos[clase_id].nombre
                              for clase_id in ids)
    contexto.visibles = tuple(paso.id for paso in visibles)
    return visibles


def _avisar_error_guardar() -> None:
    from guyrapu.ui import aviso_importante

    aviso_importante.avisar(_(TEXTO_ERROR_GUARDAR), "error", error=True)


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
        _avisar_error_guardar()
        return False
    return True


def guardar_cambios(frame, cambios) -> bool:
    """Guarda varios ajustes de catálogo juntos en una sola escritura."""
    from guyrapu.core import config, paths
    from guyrapu.ui import gui_aplicar_preferencias

    entradas = []
    hay_cambio = False
    for seccion, clave, texto in cambios:
        entrada = catalogo_ajustes.ajuste(seccion, clave)
        actual = gui_aplicar_preferencias.leer_ajuste(frame, entrada)
        if actual != catalogo_ajustes.convertir(entrada, texto):
            hay_cambio = True
        entradas.append((entrada, texto))
    if not hay_cambio:
        return True
    if not config.guardar_opciones(
            paths.config_ini(),
            [(entrada.seccion, entrada.clave, texto)
             for entrada, texto in entradas]):
        _avisar_error_guardar()
        return False
    for entrada, texto in entradas:
        frame._config[entrada.en_memoria] = (
            catalogo_ajustes.memoria_desde_ini(entrada, texto))
    gui_aplicar_preferencias.aplicar_cambios(frame, anunciar=False)
    return True


from guyrapu.ui import (preparar_aspecto, preparar_chat_video,  # noqa: E402
                        preparar_cuentas, preparar_descripciones,
                        preparar_equipo, preparar_final, preparar_ia,
                        preparar_lectura, preparar_obs, preparar_uso,
                        preparar_voz)

PASOS = (preparar_uso.PasoUso, preparar_cuentas.PasoCuentas,
         preparar_voz.PasoVoz, preparar_lectura.PasoLectura,
         preparar_descripciones.PasoDescripciones,
         preparar_aspecto.PasoAspecto, preparar_chat_video.PasoChatVideo,
         preparar_obs.PasoObs, preparar_equipo.PasoEquipo,
         preparar_ia.PasoIA, preparar_final.PasoFinal)


def cortar_pruebas(objetos, excepto: str = "") -> None:
    """Corta el ejemplo y la medición de los pasos que no siguen."""
    for paso_id, paso in tuple(objetos.items()):
        if paso_id != excepto:
            cortar = getattr(paso, "cortar", None)
            if callable(cortar):
                cortar()
