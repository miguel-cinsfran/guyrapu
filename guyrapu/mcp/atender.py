# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Decide y ejecuta un pedido de la IA ya recibido.

Una sola razón para cambiar: qué se rechaza y cómo se ejecuta cada
herramienta. La validación es la misma para todas: nombre, solo mirar,
esquema y, al final, la atención de esa herramienta.
"""

from __future__ import annotations

import time

from guyrapu.core.idioma import N_
from guyrapu.mcp import ajustes_mcp
from guyrapu.mcp import familias_mcp
from guyrapu.mcp import guia
from guyrapu.mcp import herramientas
from guyrapu.mcp import informe_problema
from guyrapu.mcp import obs_diseno
from guyrapu.mcp import obs_disposiciones
from guyrapu.mcp import obs_lectura
from guyrapu.mcp import obs_descripcion_ia
from guyrapu.mcp import obs_escena
from guyrapu.mcp import obs_perfil
from guyrapu.mcp import registro

SOLO_MIRAR = N_(
    "Guyrapu lets the AI only look, not change anything: the user chooses "
    "that in Preferences."
)
VENCIDO = N_(
    "Guyrapu did not answer in time; nothing was done. You can try again."
)
EN_CURSO = N_(
    "Guyrapu is still working on it, maybe because it is asking the user "
    "something. Read the status with status_get before repeating it."
)
HERRAMIENTA_DESCONOCIDA = N_(
    "Unknown tool: {nombre}. Ask for the list of tools again."
)
ARGUMENTO_DESCONOCIDO = N_(
    "Unknown argument: {clave}. The arguments are: {argumentos}."
)
SIN_ARGUMENTOS = N_(
    "Unknown argument: {clave}. This tool does not take arguments."
)
SIN_SECCION = N_(
    "There is no section named {seccion}. The sections are:\n{listas}"
)


class Rechazo(Exception):
    """Un rechazo que conserva el texto completo, aunque tenga varias líneas."""


def _primera_linea(error):
    lineas = str(error).splitlines()
    return lineas[0] if lineas else repr(error)


def _rechazo(herramienta, motivo, cliente=None):
    registro.escribir(herramienta, motivo, cliente)
    return {"ok": False, "parts": [{"text": motivo}]}


def _validar(esquema, argumentos):
    """El motivo por el que los argumentos no sirven, o None si sirven."""
    if not isinstance(argumentos, dict):
        return N_("The arguments must be an object.")
    propiedades = esquema.get("properties", {})
    for clave in argumentos:
        if clave not in propiedades:
            if not propiedades:
                return SIN_ARGUMENTOS.format(clave=clave)
            return ARGUMENTO_DESCONOCIDO.format(
                clave=clave, argumentos=", ".join(propiedades))
    for clave, regla in propiedades.items():
        if clave not in argumentos:
            continue
        valor = argumentos[clave]
        tipo = regla.get("type")
        if tipo == "string" and not isinstance(valor, str):
            return N_("The argument {clave} must be a string.").format(clave=clave)
        if tipo == "integer" and (
                isinstance(valor, bool) or not isinstance(valor, int)):
            return N_("The argument {clave} must be an integer.").format(clave=clave)
        if tipo == "boolean" and not isinstance(valor, bool):
            return N_("The argument {clave} must be a boolean.").format(clave=clave)
        if "minimum" in regla and valor < regla["minimum"]:
            return N_(
                "The argument {clave} must be at least {minimo}."
            ).format(clave=clave, minimo=regla["minimum"])
        if "maximum" in regla and valor > regla["maximum"]:
            return N_(
                "The argument {clave} must be at most {maximo}."
            ).format(clave=clave, maximo=regla["maximum"])
        if "enum" in regla and valor not in regla["enum"]:
            return N_(
                "The argument {clave} must be one of {valores}."
            ).format(clave=clave,
                     valores=", ".join(str(item) for item in regla["enum"]))
    return None


def _status_get(argumentos, contexto):
    solo = "yes" if contexto["solo_mirar"] else "no"
    texto = N_(
        "Version: {version}\n"
        "Interface language: {idioma}\n"
        "AI may only look: {solo}"
    ).format(
        version=contexto["version"],
        idioma=contexto["idioma"],
        solo=solo,
    )
    try:
        lineas = contexto["estado_sesion"]()
    except Exception:
        lineas = None
    if lineas:
        texto += "\nSession:\n" + "\n".join(lineas)
    return [{"text": texto}]


def _guide_get(argumentos, contexto):
    texto = guia.leer(contexto["idioma"])
    seccion = argumentos.get("section")
    if seccion is None:
        return [{"text": "\n".join(guia.secciones(texto))}]
    cuerpo = guia.cuerpo(texto, seccion)
    if cuerpo is None:
        listado = "\n".join(guia.secciones(texto))
        raise Rechazo(SIN_SECCION.format(
            seccion=seccion, listas=listado))
    return [{"text": guia.pagina(cuerpo, argumentos.get("from", 1))}]


def _scene_list(argumentos, contexto):
    return obs_lectura.escenas(argumentos)


def _scene_get(argumentos, contexto):
    return obs_lectura.escena(argumentos)


def _scene_image_get(argumentos, contexto):
    return obs_lectura.imagen(argumentos)


def _scene_description_get(argumentos, contexto):
    return obs_descripcion_ia.describir(argumentos, contexto)


def _scene_source_set(argumentos, contexto):
    return obs_escena.cambiar(argumentos, contexto)


def _scene_undo(argumentos, contexto):
    return obs_escena.deshacer(argumentos, contexto)


def _scene_layout_list(argumentos, contexto):
    return obs_diseno.listar(argumentos)


def _scene_layout_set(argumentos, contexto):
    return obs_diseno.aplicar(argumentos, contexto)


def _scene_arrangement_set(argumentos, contexto):
    return obs_disposiciones.guardar(argumentos, contexto)


def _scene_arrangement_remove(argumentos, contexto):
    return obs_disposiciones.borrar(argumentos, contexto)


def _obs_profile_get(argumentos, contexto):
    return obs_lectura.perfil(argumentos)


def _obs_profile_set(argumentos, contexto):
    return obs_perfil.cambiar(
        argumentos, avisar=contexto.get("avisar"),
        aplicacion=contexto.get("client"))


def _problem_report_get(argumentos, contexto):
    return [{"text": informe_problema.leer(argumentos, contexto)}]


def _settings_list(argumentos, contexto):
    return ajustes_mcp.listar(argumentos, contexto)


def _settings_set(argumentos, contexto):
    return ajustes_mcp.cambiar(argumentos, contexto)


ATENDER = {
    "status_get": _status_get,
    "guide_get": _guide_get,
    "scene_list": _scene_list,
    "scene_get": _scene_get,
    "scene_image_get": _scene_image_get,
    "scene_description_get": _scene_description_get,
    "scene_source_set": _scene_source_set,
    "scene_undo": _scene_undo,
    "scene_layout_list": _scene_layout_list,
    "scene_layout_set": _scene_layout_set,
    "scene_arrangement_set": _scene_arrangement_set,
    "scene_arrangement_remove": _scene_arrangement_remove,
    "obs_profile_get": _obs_profile_get,
    "obs_profile_set": _obs_profile_set,
    "problem_report_get": _problem_report_get,
    "settings_list": _settings_list,
    "settings_set": _settings_set,
    **{nombre: manejador
       for familia in familias_mcp.FAMILIAS
       for nombre, manejador in familia.MANEJADORES.items()},
}


def atender(pedido, contexto, *, solo_mirar, plazo=None,
            registro_herramientas=None):
    """Devuelve `{"ok": bool, "parts": [...]}` y anota el pedido."""
    entradas = herramientas.REGISTRO if registro_herramientas is None \
        else registro_herramientas
    nombre = pedido.get("tool")
    argumentos = pedido.get("arguments") or {}
    cliente = pedido.get("client")
    if plazo is not None and time.monotonic() > plazo:
        return _rechazo(nombre, VENCIDO, cliente)
    entrada = next(
        (candidata for candidata in entradas
         if candidata["name"] == nombre), None)
    if entrada is None:
        return _rechazo(
            nombre, HERRAMIENTA_DESCONOCIDA.format(nombre=nombre),
            cliente)
    try:
        solo = bool(solo_mirar())
    except Exception as error:
        return _rechazo(nombre, _primera_linea(error), cliente)
    if not entrada["lectura"] and solo:
        return _rechazo(nombre, SOLO_MIRAR, cliente)
    problema = _validar(entrada["input_schema"], argumentos)
    if problema is not None:
        return _rechazo(nombre, problema, cliente)
    manejador = ATENDER.get(nombre)
    if manejador is None:
        return _rechazo(
            nombre, HERRAMIENTA_DESCONOCIDA.format(nombre=nombre),
            cliente)
    try:
        partes = manejador(argumentos, {
            **contexto, "solo_mirar": solo, "client": cliente})
    except Rechazo as error:
        return _rechazo(nombre, str(error), cliente)
    except Exception as error:
        return _rechazo(nombre, _primera_linea(error), cliente)
    registro.escribir(nombre, cliente=cliente)
    return {"ok": True, "parts": partes}
