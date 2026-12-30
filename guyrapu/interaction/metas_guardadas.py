# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El archivo de las metas: leer, escribir y convertir.

Puro y sin wx. Única razón para cambiar: el formato guardado de una meta y
cómo se pasa de y a `Meta`.
"""

from __future__ import annotations

from guyrapu.core import archivos, datos_guardados
from guyrapu.interaction.metas import QUE_CUENTA, Meta


def _entero(valor, defecto) -> int:
    numero = datos_guardados.numero(valor, defecto, int)
    return numero if numero > 0 else defecto


def a_meta(datos: dict) -> Meta:
    """Convierte los datos guardados en una `Meta` segura de usar."""
    datos = datos if isinstance(datos, dict) else {}
    return Meta(
        nombre=datos_guardados.texto(datos.get("nombre")),
        que_cuenta=datos_guardados.elegido(
            datos.get("que_cuenta"), QUE_CUENTA, "me_gusta"),
        objetivo=_entero(datos.get("objetivo"), 1),
        estilo=datos_guardados.texto(datos.get("estilo")),
        festejo=datos_guardados.texto(datos.get("festejo")),
        activa=datos_guardados.si_o_no(datos.get("activa", True)),
        en_video=datos_guardados.si_o_no(datos.get("en_video", False)),
        avisar=datos_guardados.si_o_no(datos.get("avisar", True)),
    )


def desde_meta(meta: Meta) -> dict:
    """Los datos que se guardan de una meta."""
    return {
        "nombre": meta.nombre,
        "que_cuenta": meta.que_cuenta,
        "objetivo": meta.objetivo,
        "estilo": meta.estilo,
        "festejo": meta.festejo,
        "activa": meta.activa,
        "en_video": meta.en_video,
        "avisar": meta.avisar,
    }


def cargar(ruta) -> list[dict]:
    """Carga las metas y devuelve una lista aunque esté roto."""
    return [desde_meta(a_meta(meta))
            for meta in datos_guardados.leer_lista(ruta)]


def guardar(ruta, metas) -> None:
    """Guarda las metas con un temporal para conservar las anteriores."""
    datos = [desde_meta(meta) if isinstance(meta, Meta)
             else desde_meta(a_meta(meta)) for meta in metas]
    archivos.escribir_json_atomico(ruta, datos, indent=2)
