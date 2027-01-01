# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada lista de Interacción, pura y sin wx."""

from __future__ import annotations

from guyrapu.capture import programados
from guyrapu.core import plataformas
from guyrapu.core.idioma import _
from guyrapu.interaction import (
    descripcion_comando, descripcion_disparador, descripcion_meta,
    encuestas_guardadas, medios)
from guyrapu.interaction.comandos import Comando
from guyrapu.interaction.disparadores import Disparador
from guyrapu.interaction.metas import Meta
from guyrapu.obs import estilos_aviso
from guyrapu.ui.skin.filas import Fila


def _mayuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:] if texto else ""


def _detalle(partes) -> str:
    return _mayuscula(", ".join(parte for parte in partes if parte))


def _pausado(pausado: bool) -> str:
    return _("Pausado") if pausado else ""


def _miles(numero) -> str:
    try:
        return f"{int(numero):,}".replace(",", ".")
    except (TypeError, ValueError):
        return str(numero)


def unir(textos) -> str:
    """Lista con comas y «y» final, en formatos completos traducibles."""
    if not textos:
        return ""
    if len(textos) == 1:
        return textos[0]
    if len(textos) == 2:
        return _("{a} y {b}").format(a=textos[0], b=textos[1])
    return _("{primeros} y {ultimo}").format(
        primeros=", ".join(textos[:-1]), ultimo=textos[-1])


def tipos_predeterminados(estilo: dict, resueltos: dict) -> str:
    """Los tipos de aviso que tienen ese estilo por predeterminado."""
    usan = [_(nombre).lower()
            for tipo, nombre in estilos_aviso.TIPOS
            if resueltos.get(tipo) == estilo["clave"]]
    faltan = [_(nombre).lower()
              for tipo, nombre in estilos_aviso.TIPOS
              if resueltos.get(tipo) != estilo["clave"]]
    if not faltan:
        return _("todos los tipos")
    if len(faltan) <= 2:
        # Traductores: {faltan} son los tipos de aviso que no usan ese estilo.
        return _("todos los tipos menos {faltan}").format(
            faltan=unir(faltan))
    return unir(usan)


def comando(comando: Comando) -> Fila:
    """Nombre, debajo dónde sale y quién lo usa, atajo a la derecha y pausa."""
    partes = []
    if comando.ubicacion == "cualquiera":
        partes.append(_("en cualquier parte del mensaje"))
    partes.append(descripcion_comando.destino(comando.destino))
    if comando.medio:
        partes.append(_("con el medio {medio}").format(medio=comando.medio))
    partes.append(descripcion_comando.quien(comando))
    return Fila(
        descripcion_comando.nombre(comando, comando.nombre),
        _detalle(partes),
        descripcion_comando.atajo(comando) if comando.atajo else "",
        "", "", _pausado(not comando.activo))


def disparador(disparador: Disparador) -> Fila:
    """Nombre, debajo cuándo y dónde sale, y la nota si está en pausa."""
    return Fila(
        disparador.nombre,
        _detalle([descripcion_disparador.cuando(disparador),
                  descripcion_comando.destino(disparador.destino)]),
        "", "", "", _pausado(not disparador.activo))


def mensaje(mensaje: dict) -> Fila:
    """Nombre, debajo el texto en un renglón, intervalo a la derecha y pausa."""
    texto = str(mensaje.get("texto", ""))
    nombre = (str(mensaje.get("nombre", "")).strip()
              or programados.nombre_del_texto(texto))
    return Fila(
        nombre, _mayuscula(" ".join(texto.split())),
        programados.intervalo(mensaje), "", "",
        _pausado(not mensaje.get("activo", False)))


def encuesta(encuesta: dict) -> Fila:
    """Pregunta, debajo sus opciones y la duración a la derecha."""
    datos = encuestas_guardadas.normalizar(encuesta)
    return Fila(
        datos["pregunta"], _detalle(datos["opciones"]),
        encuestas_guardadas.duracion(datos["segundos"]))


def pregunta(pregunta) -> Fila:
    """Autor, debajo el texto de la pregunta y la plataforma a la derecha."""
    plataforma = (plataformas.nombre(pregunta.plataforma)
                  or pregunta.plataforma)
    return Fila(pregunta.autor, _mayuscula(str(pregunta.texto or "")),
                plataforma)


def meta(meta: Meta) -> Fila:
    """Nombre, debajo qué cuenta, objetivo a la derecha y la nota de pausa."""
    return Fila(
        meta.nombre, _mayuscula(descripcion_meta.que_cuenta(meta)),
        _miles(meta.objetivo), "", "", _pausado(not meta.activa))


def medio(medio: dict) -> Fila:
    """Nombre, debajo el tipo y la duración a la derecha si la tiene."""
    datos = medio if isinstance(medio, dict) else {}
    nombre = str(datos.get("nombre", "")).strip()
    tipo = medios.etiqueta_tipo(datos.get("tipo"))
    duracion = datos.get("duracion") or 0
    derecha = ("" if datos.get("tipo") == "imagen" or not duracion
               else medios.duracion_en_palabras(duracion))
    return Fila(nombre, _mayuscula(tipo), derecha)


def estilo(estilo: dict, de_fabrica: bool, resueltos: dict) -> Fila:
    """Nombre, debajo de qué es predeterminado y la nota si es de fábrica."""
    tipos = tipos_predeterminados(estilo, resueltos)
    if tipos:
        # Traductores: detalle de la fila de un estilo. {tipos} son los tipos de aviso que lo usan por defecto.
        detalle = _mayuscula(_("predeterminado de {tipos}").format(
            tipos=tipos))
    else:
        detalle = ""
    # Traductores: nota de la fila de un estilo de fábrica.
    nota = _("De fábrica") if de_fabrica else ""
    return Fila(_(estilo["nombre"]), detalle, "", "", "", nota)
