# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Describir por MCP la escena de OBS con la IA propia de Guyrapu.

Una sola razón para cambiar: entregar en texto la escena que ve OBS usando
la IA que el usuario configuró en Guyrapu. Reutiliza las piezas de IA que
usa Consulta rápida, sin importar la interfaz ni guardar la conversación.
"""

from __future__ import annotations

import contextlib
from dataclasses import replace
from datetime import datetime

from guyrapu.ai import ajustes_ia
from guyrapu.ai import catalogo
from guyrapu.ai import claves
from guyrapu.ai import consulta
from guyrapu.ai import conversacion
from guyrapu.ai import envio_ia
from guyrapu.core import paths
from guyrapu.core.idioma import _, N_
from guyrapu.mcp import canal
from guyrapu.mcp import obs_lectura
from guyrapu.obs import obs_captura_ia
from guyrapu.obs.obs_panel import GestorPanelObs

SIN_PRIVACIDAD = N_(
    "Guyrapu needs the user to accept its AI privacy notice first. Use Quick "
    "AI query (Ctrl+Shift+F2) in Guyrapu once and accept the notice; this tool "
    "never shows or accepts it."
)
MARGEN_CAPTURA = 10


class ErrorDescripcion(Exception):
    """Motivo de una descripción que no se pudo entregar."""


@contextlib.contextmanager
def _gestor(fabricante):
    gestor = (fabricante or GestorPanelObs)()
    try:
        gestor.conectar()
        yield gestor
    finally:
        gestor.cerrar()


def _opcion(gestor, pedida):
    cliente = gestor._cliente
    opciones = obs_captura_ia.opciones(cliente)
    al_aire = opciones[0].fuente
    if pedida is not None and pedida != al_aire:
        lienzo = gestor._pedir("GetVideoSettings")
        return obs_captura_ia.OpcionCaptura(
            pedida, pedida, int(lienzo.get("baseWidth") or 0),
            int(lienzo.get("baseHeight") or 0))
    return opciones[0]


def _motivo(captura):
    if captura.negra is not True:
        return ""
    if captura.motivo == "sin_fuente":
        return _(obs_lectura.SIN_FUENTE)
    if captura.motivo == "sin_elegir":
        return _(obs_lectura.SIN_ELEGIR).format(fuente=captura.fuente_motivo)
    return _(obs_lectura.SIN_MOTIVO)


def _clave(ajustes):
    try:
        return claves.leer(ajustes.proveedor)
    except OSError:
        return None


def _tiempo(ajustes):
    return min(ajustes.tiempo_espera,
               int(canal.TIMEOUT_RESPUESTA - MARGEN_CAPTURA))


def describir(argumentos, _contexto=None):
    """Describe la escena con la IA de Guyrapu, o dice por qué no se pudo."""
    ajustes = ajustes_ia.leer(paths.config_ini())
    if not ajustes.privacidad_aceptada:
        raise ErrorDescripcion(_(SIN_PRIVACIDAD))
    pedida = argumentos.get("scene")
    muestra = catalogo.cargar(paths.catalogo_ia(),
                              paths.catalogo_ia_empaquetado())
    clave = _clave(ajustes)
    charla = conversacion.Conversacion()
    with _gestor(None) as gestor:
        descripcion = gestor.descripcion_escena(pedida)
        opcion = _opcion(gestor, pedida)
        captura = obs_captura_ia.capturar(gestor._cliente, opcion)
    motivo = _motivo(captura)
    if motivo:
        raise ErrorDescripcion(motivo)
    charla.agregar_captura(captura.jpeg, opcion.fuente,
                           datetime.now().strftime("%H:%M"))
    try:
        preparada = consulta.preparar(
            charla, argumentos.get("question", ""), ajustes, muestra, clave,
            descripcion)
    except (conversacion.SinCaptura, conversacion.SinTexto,
            consulta.FaltaConfiguracion) as fallo:
        raise ErrorDescripcion(consulta.texto_de_error(fallo)) from fallo
    preparada = replace(preparada, tiempo_espera=_tiempo(ajustes))
    try:
        respuesta = consulta.consultar(
            charla, preparada, clave, enviar=envio_ia.enviar)
    except Exception as fallo:
        raise ErrorDescripcion(consulta.texto_de_error(fallo)) from fallo
    return [{"text": descripcion + "\n\n" + respuesta}]
