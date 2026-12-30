# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El archivo de los comandos del chat: leer, escribir y convertir.

Puro y sin wx. Única razón para cambiar: el formato guardado de un comando
y cómo se pasa de y a `Comando`.
"""

from __future__ import annotations

from guyrapu.core import archivos, datos_guardados
from guyrapu.core.idioma import idioma_actual
from guyrapu.interaction import destinos
from guyrapu.interaction.comandos import (
    ESPECIAL_LISTA, ESPECIALES, PERMISOS, UBICACIONES, Comando,
    asegurar_especiales, separar_alias, separar_nombres)

DEFECTOS = {
    "nombre": "",
    "alias": (),
    "respuesta": "",
    "destino": "video",
    "permiso": "todos",
    "nombres": (),
    "espera_general": 5.0,
    "espera_persona": 30.0,
    "activo": True,
    "estilo": "clasico",
    "segundos": 8,
    "ubicacion": "principio",
    "atajo": 0,
}


def _lista(valor, separar) -> tuple[str, ...]:
    if isinstance(valor, (list, tuple)):
        return tuple(str(parte).strip() for parte in valor
                     if str(parte).strip())
    return separar(datos_guardados.texto(valor))


def _especial(datos: dict) -> str:
    """El tipo especial, con el campo `lista` de los archivos anteriores."""
    especial = datos_guardados.elegido(
        datos.get("especial"), ESPECIALES, "")
    if especial:
        return especial
    return (ESPECIAL_LISTA
            if datos_guardados.si_o_no(datos.get("lista", False)) else "")


def _estilo(datos: dict) -> str:
    """El estilo elegido, que puede ser el vacío, o Clásico si falta el dato."""
    if "estilo" not in datos:
        return "clasico"
    return datos_guardados.texto_limpio(datos.get("estilo"))


def a_comando(datos: dict) -> Comando:
    """Convierte los datos guardados en un `Comando` seguro de usar."""
    datos = datos if isinstance(datos, dict) else {}
    return Comando(
        nombre=datos_guardados.texto(datos.get("nombre")),
        alias=_lista(datos.get("alias"), separar_alias),
        respuesta=datos_guardados.texto(datos.get("respuesta")),
        medio=datos_guardados.texto(datos.get("medio")),
        destino=datos_guardados.elegido(
            datos.get("destino"), destinos.TODOS, "video"),
        permiso=datos_guardados.elegido(
            datos.get("permiso"), PERMISOS, "todos"),
        nombres=_lista(datos.get("nombres"), separar_nombres),
        espera_general=datos_guardados.numero(
            datos.get("espera_general"), 5.0, float),
        espera_persona=datos_guardados.numero(
            datos.get("espera_persona"), 30.0, float),
        activo=datos_guardados.si_o_no(datos.get("activo", True)),
        estilo=_estilo(datos),
        segundos=datos_guardados.numero(datos.get("segundos"), 8, int),
        especial=_especial(datos),
        en_lista=datos_guardados.si_o_no(datos.get("en_lista", True)),
        ubicacion=datos_guardados.elegido(
            datos.get("ubicacion"), UBICACIONES, "principio"),
        atajo=datos_guardados.numero(datos.get("atajo"), 0, int),
    )


def desde_comando(comando: Comando) -> dict:
    """Los datos que se guardan de un comando, con las listas sueltas."""
    return {
        "nombre": comando.nombre,
        "alias": list(comando.alias),
        "respuesta": comando.respuesta,
        "medio": comando.medio,
        "destino": comando.destino,
        "permiso": comando.permiso,
        "nombres": list(comando.nombres),
        "espera_general": comando.espera_general,
        "espera_persona": comando.espera_persona,
        "activo": comando.activo,
        "estilo": comando.estilo,
        "segundos": comando.segundos,
        "especial": comando.especial,
        "en_lista": comando.en_lista,
        "ubicacion": comando.ubicacion,
        "atajo": comando.atajo,
    }


def normalizar(datos: dict) -> dict:
    """Los datos de un comando tal como se guardan, con los tipos forzados."""
    return desde_comando(a_comando(datos))


def cargar(ruta) -> list[dict]:
    """Carga los comandos y devuelve siempre una colección con su lista."""
    convertidos = [a_comando(comando)
                   for comando in datos_guardados.leer_lista(ruta)]
    return [desde_comando(comando) for comando in asegurar_especiales(
        convertidos, idioma_actual())]


def guardar(ruta, comandos) -> None:
    """Guarda los comandos mediante un temporal para conservar el anterior."""
    datos = [desde_comando(comando) if isinstance(comando, Comando)
             else normalizar(comando) for comando in comandos]
    archivos.escribir_json_atomico(ruta, datos, indent=2)
