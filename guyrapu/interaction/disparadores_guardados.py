# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El archivo de los disparadores: leer, escribir y convertir.

Puro y sin wx. Única razón para cambiar: el formato guardado de un
disparador y cómo se pasa de y a `Disparador`.
"""

from __future__ import annotations

from guyrapu.core import archivos, datos_guardados
from guyrapu.interaction import destinos
from guyrapu.interaction.comandos import PERMISOS, separar_nombres
from guyrapu.interaction.disparadores import (
    CUANDOS, EVENTOS_DEL_DIRECTO, Disparador)


def _lista(valor, separar) -> tuple[str, ...]:
    if isinstance(valor, (list, tuple)):
        return tuple(str(parte).strip() for parte in valor
                     if str(parte).strip())
    return separar(datos_guardados.texto(valor))


def _opcional(valor):
    if valor is None or valor == "":
        return None
    return datos_guardados.numero(valor, None, float)


def _estilo(datos: dict) -> str:
    """El estilo elegido, que puede ser el vacío, o Clásico si falta el dato."""
    if "estilo" not in datos:
        return "clasico"
    return datos_guardados.texto_limpio(datos.get("estilo"))


def a_disparador(datos: dict) -> Disparador:
    """Convierte los datos guardados en un `Disparador` seguro de usar."""
    datos = datos if isinstance(datos, dict) else {}
    return Disparador(
        nombre=datos_guardados.texto(datos.get("nombre")),
        cuando=datos_guardados.elegido(datos.get("cuando"), CUANDOS, "evento"),
        evento=datos_guardados.elegido(
            datos.get("evento"), EVENTOS_DEL_DIRECTO, ""),
        minimo=_opcional(datos.get("minimo")),
        regalo=datos_guardados.texto(datos.get("regalo")),
        medio=datos_guardados.texto(datos.get("medio")),
        destino=datos_guardados.elegido(
            datos.get("destino"), destinos.TODOS, "video"),
        tarjeta=datos_guardados.texto(datos.get("tarjeta")),
        estilo=_estilo(datos),
        segundos=datos_guardados.numero(datos.get("segundos"), 8, int),
        permiso=datos_guardados.elegido(
            datos.get("permiso"), PERMISOS, "todos"),
        nombres=_lista(datos.get("nombres"), separar_nombres),
        espera_general=datos_guardados.numero(
            datos.get("espera_general"), 5.0, float),
        espera_persona=datos_guardados.numero(
            datos.get("espera_persona"), 30.0, float),
        activo=datos_guardados.si_o_no(datos.get("activo", True)),
        avisar=datos_guardados.si_o_no(datos.get("avisar", False)),
    )


def desde_disparador(disparador: Disparador) -> dict:
    """Los datos que se guardan de un disparador, con las listas sueltas."""
    return {
        "nombre": disparador.nombre,
        "cuando": disparador.cuando,
        "evento": disparador.evento,
        "minimo": disparador.minimo,
        "regalo": disparador.regalo,
        "medio": disparador.medio,
        "destino": disparador.destino,
        "tarjeta": disparador.tarjeta,
        "estilo": disparador.estilo,
        "segundos": disparador.segundos,
        "permiso": disparador.permiso,
        "nombres": list(disparador.nombres),
        "espera_general": disparador.espera_general,
        "espera_persona": disparador.espera_persona,
        "activo": disparador.activo,
        "avisar": disparador.avisar,
    }


def normalizar(datos: dict) -> dict:
    """Los datos tal como se guardan, con los tipos forzados."""
    return desde_disparador(a_disparador(datos))


def cargar(ruta) -> list[dict]:
    """Carga los disparadores y devuelve una lista aunque esté roto."""
    return [normalizar(disparador)
            for disparador in datos_guardados.leer_lista(ruta)]


def guardar(ruta, disparadores) -> None:
    """Guarda los disparadores con un temporal para conservar los anteriores."""
    datos = [desde_disparador(disparador)
             if isinstance(disparador, Disparador)
             else normalizar(disparador) for disparador in disparadores]
    archivos.escribir_json_atomico(ruta, datos, indent=2)
