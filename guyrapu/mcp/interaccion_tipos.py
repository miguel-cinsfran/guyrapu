# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué tipos de Interacción ve una aplicación de IA y qué campos tiene cada uno.

Puro y sin wx. Única razón para cambiar: qué campos de Interacción se
ofrecen por MCP, cómo se leen, guardan y validan, y cómo se llaman.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from guyrapu.capture import programados
from guyrapu.core import paths
from guyrapu.core.idioma import N_, _
from guyrapu.interaction import (comandos, comandos_guardados, destinos,
                                 disparadores, disparadores_guardados,
                                 encuestas, encuestas_guardadas,
                                 medios_guardados, metas, metas_guardadas)
from guyrapu.interaction.texto import normalizar
from guyrapu.obs import estilos_aviso

MOTIVO_ESPECIAL = N_(
    "La lista de comandos no se puede eliminar ni duplicar")
LISTED_ESPECIAL = N_(
    "The special command {nombre} cannot change listed: its window hides "
    "that option.")
TIPO_INVALIDO = N_("The field {campo} must be {esperado}.")
VALOR_FUERA = N_("The field {campo} must be one of: {valores}.")
MEDIO_DESCONOCIDO = N_(
    "There is no media named {valor}. The media are: {valores}.")
ESTILO_DESCONOCIDO = N_(
    "There is no style named {valor}. The styles are: {valores}.")
_TIPO_ESPERADO = {
    "string": "a string",
    "integer": "an integer",
    "number": "a number",
    "boolean": "a boolean",
    "list": "a list of strings",
}

_DURACIONES_ENCUESTA = (30, 60, 120, 180, 300, 600, 900, 1800)
_PERMISOS = tuple(zip(
    ("all", "moderators", "list", "shortcut_only"), comandos.PERMISOS))
_UBICACIONES = tuple(zip(
    ("beginning", "anywhere"), comandos.UBICACIONES))
_DESTINOS = tuple({
    "video": destinos.VIDEO, "chat": destinos.CHAT,
    "both": destinos.AMBOS}.items())
_EVENTOS = tuple((clave, clave) for clave in disparadores.EVENTOS_DE_ALERTA)
_CUENTA = tuple((clave, clave) for clave in metas.QUE_CUENTA)
_DURACIONES = tuple((segundos, segundos)
                    for segundos in _DURACIONES_ENCUESTA)


@dataclass(frozen=True)
class Campo:
    """Un campo que la IA lee y, si se pide, guarda."""

    nombre: str
    clave: str
    tipo: str = "string"
    minimo: int | float | None = None
    maximo: int | float | None = None
    valores: tuple[tuple[object, object], ...] = ()
    opcional: bool = False
    catalogo: str = ""


@dataclass(frozen=True)
class Tipo:
    """Un tipo de Interacción y todo lo que hace falta para tocarlo."""

    clave: str
    nombre_clave: str
    modulo: object
    ruta: Callable
    normalizar: Callable
    validar: Callable
    normalizar_nombre: Callable
    defectos: dict
    campos: tuple[Campo, ...]
    omitidos: dict
    aviso_agregado: str
    aviso_cambiado: str
    aviso_eliminado: str
    campo_activo: str = ""
    recargar_programador: bool = False
    restringir: Callable | None = None
    no_eliminar: Callable | None = None
    extras: Callable | None = None

    @property
    def por_nombre(self):
        return {campo.nombre: campo for campo in self.campos}


def _c(nombre, clave, tipo="string", **extra):
    return Campo(nombre, clave, tipo, **extra)


_COMANDO = (
    _c("aliases", "alias", "list"),
    _c("reply", "respuesta"),
    _c("media", "medio", catalogo="media"),
    _c("destination", "destino", valores=_DESTINOS),
    _c("permission", "permiso", valores=_PERMISOS),
    _c("people", "nombres", "list"),
    _c("position", "ubicacion", valores=_UBICACIONES),
    _c("wait_seconds", "espera_general", "integer", minimo=0, maximo=3600),
    _c("wait_per_person_seconds", "espera_persona", "integer",
       minimo=0, maximo=3600),
    _c("style", "estilo", catalogo="estilo"),
    _c("seconds", "segundos", "integer", minimo=3, maximo=60),
    _c("active", "activo", "boolean"),
    _c("listed", "en_lista", "boolean"),
)

_ALERTA = (
    _c("event", "evento", valores=_EVENTOS),
    _c("minimum", "minimo", "number", minimo=0, opcional=True),
    _c("gift", "regalo"),
    _c("card", "tarjeta"),
    _c("media", "medio", catalogo="media"),
    _c("destination", "destino", valores=_DESTINOS),
    _c("permission", "permiso", valores=_PERMISOS[:3]),
    _c("people", "nombres", "list"),
    _c("wait_seconds", "espera_general", "integer", minimo=0, maximo=3600),
    _c("wait_per_person_seconds", "espera_persona", "integer",
       minimo=0, maximo=3600),
    _c("style", "estilo", catalogo="estilo"),
    _c("seconds", "segundos", "integer", minimo=3, maximo=60),
    _c("active", "activo", "boolean"),
    _c("announce", "avisar", "boolean"),
)

_MENSAJE = (
    _c("text", "texto"),
    _c("media", "medio", catalogo="media"),
    _c("destination", "destino", valores=_DESTINOS),
    _c("minutes_min", "minutos_min", "integer", minimo=5, maximo=240),
    _c("minutes_max", "minutos_max", "integer", minimo=5, maximo=240),
    _c("messages_between", "mensajes_entre", "integer",
       minimo=0, maximo=100),
    _c("style", "estilo", catalogo="estilo"),
    _c("seconds", "segundos_pantalla", "integer", minimo=3, maximo=60),
    _c("active", "activo", "boolean"),
)

_ENCUESTA = (
    _c("options", "opciones", "list", minimo=2, maximo=9),
    _c("seconds", "segundos", "integer", valores=_DURACIONES),
    _c("destination", "destino", valores=_DESTINOS),
    _c("style", "estilo", catalogo="estilo"),
    _c("announce", "avisar", "boolean"),
)

_META = (
    _c("counts", "que_cuenta", valores=_CUENTA),
    _c("target", "objetivo", "integer", minimo=1, maximo=1000000),
    _c("style", "estilo", catalogo="estilo"),
    _c("celebration", "festejo"),
    _c("active", "activa", "boolean"),
    _c("on_video", "en_video", "boolean"),
    _c("announce", "avisar", "boolean"),
)


def _validar_comandos(candidato, otros):
    return comandos.validar(
        comandos_guardados.a_comando(candidato),
        [comandos_guardados.a_comando(otro) for otro in otros])


def _validar_alertas(candidato, otros):
    return disparadores.validar(
        disparadores_guardados.a_disparador(candidato),
        [disparadores_guardados.a_disparador(otro) for otro in otros])


def _validar_mensajes(candidato, otros):
    error = programados.validar_nombre(
        candidato["nombre"], [otro["nombre"] for otro in otros])
    if error:
        return error
    error, _aviso = programados.validar_mensaje(
        candidato["texto"], candidato["medio"], candidato["destino"],
        candidato["minutos_min"], candidato["minutos_max"])
    return error


def _validar_encuestas(candidato, _otros):
    return encuestas.validar_encuesta(
        candidato["pregunta"], candidato["opciones"])


def _validar_metas(candidato, otros):
    meta = metas.Meta(
        nombre=candidato["nombre"],
        que_cuenta=candidato["que_cuenta"],
        objetivo=candidato["objetivo"],
        estilo=candidato["estilo"],
        festejo=candidato["festejo"],
        activa=candidato["activa"],
        en_video=candidato["en_video"],
        avisar=candidato["avisar"])
    return metas.validar(
        meta, [metas_guardadas.a_meta(otro) for otro in otros])


def _norm_mensaje(datos):
    return programados._normalizar_mensaje(datos)


def _norm_meta(datos):
    return metas_guardadas.desde_meta(metas_guardadas.a_meta(datos))


def _norm_nombre_comando(texto):
    limpio = str(texto or "").strip().removeprefix("!").strip()
    return normalizar(limpio)


def _norm_nombre_mensaje(texto):
    return str(texto or "").strip().casefold()


def _norm_nombre_encuesta(texto):
    return str(texto or "").strip()


def _norm_general(texto):
    return normalizar(str(texto or ""))


def _restringir_comando(datos, campo):
    if campo == "listed" and datos.get("especial"):
        return _(LISTED_ESPECIAL).format(
            nombre=datos.get("nombre", ""))
    return ""


def _proteger_comando(datos):
    if datos.get("especial"):
        return _(MOTIVO_ESPECIAL)
    return ""


def _extras_comando(datos):
    atajo = int(datos.get("atajo", 0) or 0)
    return {"shortcut": _("Ctrl+Alt+Mayús+{n}").format(n=atajo)
            if atajo else ""}


def medios():
    """Los nombres de los medios guardados."""
    return [
        str(medio.get("nombre", ""))
        for medio in medios_guardados.cargar(paths.medios())
        if str(medio.get("nombre", "")).strip()]


def estilos():
    """Los estilos de fábrica y del usuario, con su clave y su nombre."""
    usuario = estilos_aviso.cargar_estilos(paths.estilos_avisos())
    return [
        {"key": estilo["clave"], "name": _(estilo["nombre"])}
        for estilo in estilos_aviso.todos(usuario)]


def clave_de_estilo(texto):
    """La clave de un estilo por clave o nombre, o None si no existe."""
    buscado = str(texto or "").strip()
    if not buscado:
        return ""
    usuario = estilos_aviso.cargar_estilos(paths.estilos_avisos())
    for estilo in estilos_aviso.todos(usuario):
        if buscado in (estilo["clave"], estilo["nombre"],
                       _(estilo["nombre"])):
            return estilo["clave"]
    return None


def _tipo_correcto(campo, valor):
    if campo.tipo == "string":
        return isinstance(valor, str)
    if campo.tipo == "boolean":
        return isinstance(valor, bool)
    if campo.tipo == "integer":
        return isinstance(valor, int) and not isinstance(valor, bool)
    if campo.tipo == "number":
        return (isinstance(valor, (int, float))
                and not isinstance(valor, bool) and math.isfinite(valor))
    if campo.tipo == "list":
        return (isinstance(valor, list)
                and all(isinstance(parte, str) for parte in valor))
    return False


def _valor_medio(valor):
    if valor == "":
        return "", ""
    disponibles = medios()
    if valor in disponibles:
        return valor, ""
    return None, _(MEDIO_DESCONOCIDO).format(
        valor=valor, valores=", ".join(disponibles) or "none")


def _valor_estilo(valor):
    clave = clave_de_estilo(valor)
    if clave is not None:
        return clave, ""
    claves = [estilo["key"] for estilo in estilos()]
    return None, _(ESTILO_DESCONOCIDO).format(
        valor=valor, valores=", ".join(claves) or "none")


def valor_de(campo, valor):
    """El valor guardado de un campo, o el texto del error si no sirve."""
    if campo.opcional and (valor is None or valor == ""):
        return None, ""
    if not _tipo_correcto(campo, valor):
        return None, _(TIPO_INVALIDO).format(
            campo=campo.nombre,
            esperado=_TIPO_ESPERADO.get(campo.tipo, campo.tipo))
    if campo.tipo == "list":
        valor = [parte.strip() for parte in valor if parte.strip()]
    if campo.catalogo == "media":
        return _valor_medio(valor)
    if campo.catalogo == "estilo":
        return _valor_estilo(valor)
    if campo.valores:
        for ingles, guardado in campo.valores:
            if valor == ingles and type(valor) is type(ingles):
                return guardado, ""
        return None, _(VALOR_FUERA).format(
            campo=campo.nombre,
            valores=", ".join(str(ingles)
                              for ingles, _guardado in campo.valores))
    return valor, ""


TIPOS = (
    Tipo(
        "command", "nombre", comandos_guardados, paths.comandos,
        comandos_guardados.normalizar, _validar_comandos,
        _norm_nombre_comando, {"estilo": ""}, _COMANDO,
        {"especial": "marca el comando de lista o el de música",
         "atajo": "tecla del usuario, solo se muestra en la lista"},
        N_("{aplicacion} agregó el comando {nombre}."),
        N_("{aplicacion} cambió el comando {nombre}."),
        N_("{aplicacion} eliminó el comando {nombre}."),
        restringir=_restringir_comando, no_eliminar=_proteger_comando,
        extras=_extras_comando),
    Tipo(
        "alert", "nombre", disparadores_guardados, paths.disparadores,
        disparadores_guardados.normalizar, _validar_alertas,
        _norm_general,
        {"evento": disparadores.EVENTOS_DE_ALERTA[0], "estilo": ""},
        _ALERTA, {"cuando": "el cuadro siempre guarda un evento del directo"},
        N_("{aplicacion} agregó la alerta {nombre}."),
        N_("{aplicacion} cambió la alerta {nombre}."),
        N_("{aplicacion} eliminó la alerta {nombre}.")),
    Tipo(
        "message", "nombre", programados, paths.mensajes_programados,
        _norm_mensaje, _validar_mensajes, _norm_nombre_mensaje,
        {"estilo": ""}, _MENSAJE,
        {"proximo": "hora del próximo envío en la sesión actual"},
        N_("{aplicacion} agregó el mensaje automático {nombre}."),
        N_("{aplicacion} cambió el mensaje automático {nombre}."),
        N_("{aplicacion} eliminó el mensaje automático {nombre}."),
        campo_activo="activo", recargar_programador=True),
    Tipo(
        "poll", "pregunta", encuestas_guardadas, paths.encuestas,
        encuestas_guardadas.normalizar, _validar_encuestas,
        _norm_nombre_encuesta, {"estilo": ""}, _ENCUESTA,
        {"nombre": "se copia de la pregunta al normalizar"},
        N_("{aplicacion} agregó la encuesta {nombre}."),
        N_("{aplicacion} cambió la encuesta {nombre}."),
        N_("{aplicacion} eliminó la encuesta {nombre}.")),
    Tipo(
        "goal", "nombre", metas_guardadas, paths.metas, _norm_meta,
        _validar_metas, _norm_general, {}, _META, {},
        N_("{aplicacion} agregó la meta {nombre}."),
        N_("{aplicacion} cambió la meta {nombre}."),
        N_("{aplicacion} eliminó la meta {nombre}.")),
)
