# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué ofrece el cuadro Fondo de la cámara, a partir del estado ya leído.

Una sola razón para cambiar: qué filas, formas y opciones ve el usuario y
cómo se resume lo elegido. Sin wx y sin OBS.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from guyrapu.core.idioma import N_, _
from guyrapu.obs import formas_fondo, galeria_fondos

# El orden es el de la lista «Fondo:».
MODOS = (
    ("ninguno", N_("Sin cambios")),
    ("quitar", N_("Eliminar el fondo")),
    ("desenfocar", N_("Desenfocar el fondo")),
    ("imagen", N_("Imagen")),
    ("video", N_("Vídeo")),
)

# Los modos con archivo eligen su forma de eliminar como «quitar».
_MODO_FORMA = {"imagen": "quitar", "video": "quitar"}

FALTA_COMPLEMENTO = N_("falta el complemento")
SIN_FORMA_OBS = N_("este OBS no la tiene")
# La IA sin el complemento se nombra corta, como la pide el cuadro.
NOMBRE_IA = N_("IA")


@dataclass(frozen=True, slots=True)
class FormaDisponible:
    """Una forma de eliminar el fondo con su nombre para el usuario."""

    id: str
    etiqueta: str
    disponible: bool


@dataclass(frozen=True, slots=True)
class Eleccion:
    """Lo que devuelve el cuadro: el fondo y la forma elegidos."""

    modo: str = "ninguno"
    archivo: str = ""
    forma: str = ""
    intensidad: float = 50.0


def modos():
    """Los modos del cuadro, con su etiqueta traducida."""
    return [(modo, _(etiqueta)) for modo, etiqueta in MODOS]


def indice_modo(modo):
    """El índice de ese modo en la lista, o el primero si no está."""
    for indice, (clave, _etiqueta) in enumerate(MODOS):
        if clave == modo:
            return indice
    return 0


def filas_galeria(modo):
    """Las filas de la galería de ese modo: (id, «Nombre: descripción»)."""
    return [(fondo.id, _("{nombre}: {descripcion}").format(
                nombre=_(fondo.nombre), descripcion=_(fondo.descripcion)))
            for fondo in galeria_fondos.FONDOS if fondo.modo == modo]


def ruta_de_fila(modo, identificador):
    """La ruta del archivo de esa fila de la galería."""
    fondo = next((fondo for fondo in galeria_fondos.FONDOS
                  if fondo.id == identificador and fondo.modo == modo), None)
    return galeria_fondos.ruta(fondo) if fondo is not None else None


def indice_galeria(modo, ruta):
    """La fila cuya ruta es esa, o -1 si no es de la galería."""
    buscada = os.path.normcase(str(ruta or ""))
    for indice, (identificador, _texto) in enumerate(filas_galeria(modo)):
        if os.path.normcase(str(ruta_de_fila(modo, identificador))) == buscada:
            return indice
    return -1


def _modo_forma(modo):
    return _MODO_FORMA.get(modo, modo)


def formas_para(modo, tipos_disponibles, complemento_instalado):
    """Las formas que hacen ese modo, con su nombre y si están disponibles."""
    modo_forma = _modo_forma(modo)
    disponibles = set(tipos_disponibles or ())
    formas = []
    for forma in formas_fondo.FORMAS:
        tipo = forma.filtros.get(modo_forma)
        if tipo is None:
            continue
        disponible = tipo in disponibles and not (
            forma.id == "ia" and not complemento_instalado)
        formas.append(FormaDisponible(
            forma.id, _etiqueta_forma_con(forma, disponible,
                                          complemento_instalado),
            disponible))
    return formas


def _etiqueta_forma_con(forma, disponible, complemento_instalado):
    if disponible:
        return _(forma.nombre)
    if forma.id == "ia" and not complemento_instalado:
        return _("{nombre}, {motivo}").format(
            nombre=_(NOMBRE_IA), motivo=_(FALTA_COMPLEMENTO))
    return _("{nombre}, {motivo}").format(
        nombre=_(forma.nombre), motivo=_(SIN_FORMA_OBS))


def forma_disponible(identificador, tipos_disponibles, complemento_instalado,
                     modo):
    """¿Esa forma existe, hace ese modo y este OBS la ofrece?"""
    return any(forma.id == identificador and forma.disponible
               for forma in formas_para(modo, tipos_disponibles,
                                        complemento_instalado))


def ofrecer_instalar(complemento_instalado):
    """Solo se ofrece instalar si el complemento no está de ningún modo."""
    return not complemento_instalado


def _nombre_forma(identificador):
    forma = formas_fondo.forma(identificador)
    return _(forma.nombre) if forma is not None else ""


def resumen(eleccion):
    """La frase corta de lo elegido para el anuncio."""
    if eleccion.modo == "ninguno":
        return _("Sin cambios")
    if eleccion.modo == "desenfocar":
        return _("Fondo desenfocado, intensidad {intensidad}").format(
            intensidad=int(round(eleccion.intensidad)))
    if eleccion.modo == "imagen":
        return _("Imagen de fondo: {archivo}").format(
            archivo=os.path.basename(eleccion.archivo))
    if eleccion.modo == "video":
        return _("Vídeo de fondo: {archivo}").format(
            archivo=os.path.basename(eleccion.archivo))
    return _("Fondo eliminado con {forma}").format(
        forma=_nombre_forma(eleccion.forma))
