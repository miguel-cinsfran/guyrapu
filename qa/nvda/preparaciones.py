# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los pasos que saben cumplirse antes de recorrer una ventana y su vuelta.

Cada clase de paso tiene su función y las claves que exige. Sumar una clase
es sumar su función y su entrada en `CLASES`. La validación señala la entrada
y el paso antes de tocar nada, y la vuelta atrás corre aunque la preparación
quede a medias.
"""

from __future__ import annotations

from contextlib import contextmanager

from qa.nvda.recorrido import InstrumentoRoto


def _llamar(banco, paso):
    banco.pedir("llamar", metodo=paso["metodo"],
                args=list(paso.get("args") or ()),
                kwargs=dict(paso.get("kwargs") or {}))


def _pulsar(banco, paso):
    banco.pedir("pulsar", nombre=paso["nombre"])


def _elegir(banco, paso):
    banco.pedir("elegir", nombre=paso["nombre"], indice=paso["indice"])


def _estado(banco, paso):
    banco.pedir("llamar", metodo="carril_estado", args=[paso["nombre"]])


CLASES = {
    "llamar": {"funcion": _llamar, "claves": ("metodo",)},
    "pulsar": {"funcion": _pulsar, "claves": ("nombre",)},
    "elegir": {"funcion": _elegir, "claves": ("nombre", "indice")},
    "estado": {"funcion": _estado, "claves": ("nombre",)},
}


def validar(entrada):
    """Falla con la entrada y el paso si la preparación está mal escrita."""
    nombre = entrada.get("nombre") or entrada.get("titulo") or "?"
    for lista in ("preparar", "deshacer"):
        pasos = entrada.get(lista)
        if pasos is None:
            continue
        if not isinstance(pasos, (list, tuple)):
            raise InstrumentoRoto(
                f"preparación mal escrita en «{nombre}», {lista}: "
                "tiene que ser una lista de pasos")
        for indice, paso in enumerate(pasos, 1):
            _validar_paso(nombre, lista, indice, paso)


def _validar_paso(nombre, lista, indice, paso):
    def mal(motivo):
        raise InstrumentoRoto(
            f"preparación mal escrita en «{nombre}», {lista} paso "
            f"{indice}: {motivo}")

    if not isinstance(paso, dict):
        mal("no es un objeto con «clase»")
    clase = paso.get("clase")
    if not isinstance(clase, str) or clase not in CLASES:
        mal(f"clase de paso desconocida: {clase!r}")
    for clave in CLASES[clase]["claves"]:
        if clave not in paso:
            mal(f"falta la clave «{clave}»")
    if clase == "llamar":
        metodo = paso["metodo"]
        if (not isinstance(metodo, str) or not metodo
                or metodo.startswith("_")):
            mal("el método tiene que ser público y tener nombre")
        if "args" in paso and not isinstance(paso["args"], (list, tuple)):
            mal("«args» tiene que ser una lista")
        if "kwargs" in paso and not isinstance(paso["kwargs"], dict):
            mal("«kwargs» tiene que ser un diccionario")
    elif clase == "pulsar":
        if not isinstance(paso["nombre"], str) or not paso["nombre"]:
            mal("«nombre» tiene que ser el nombre de un botón")
    elif clase == "elegir":
        if (not isinstance(paso["indice"], int)
                or isinstance(paso["indice"], bool)):
            mal("«indice» tiene que ser un número entero")
        if not isinstance(paso["nombre"], str) or not paso["nombre"]:
            mal("«nombre» tiene que ser el nombre de una lista")
    elif clase == "estado":
        from qa.nvda import ventanas_principal

        estado = paso["nombre"]
        if (not isinstance(estado, str)
                or estado not in ventanas_principal.ESTADOS):
            mal(f"estado desconocido: {estado!r}")


def aplicar(banco, nombre, lista, pasos):
    """Cumple los pasos en orden; un fallo nombra la entrada y el paso."""
    for indice, paso in enumerate(pasos or (), 1):
        clase = paso.get("clase") if isinstance(paso, dict) else None
        try:
            funcion = CLASES[clase]["funcion"]
            funcion(banco, paso)
        except InstrumentoRoto:
            raise
        except Exception as exc:
            raise InstrumentoRoto(
                f"falla la {lista} de «{nombre}» en el paso {indice}: {exc}"
            ) from exc


@contextmanager
def preparada(banco, entrada):
    """Prepara la entrada, deja recorrerla y siempre cumple su vuelta atrás."""
    nombre = entrada["nombre"]
    validar(entrada)
    fallo = False
    try:
        aplicar(banco, nombre, "preparación",
                entrada.get("preparar") or ())
        yield
    except BaseException:
        fallo = True
        raise
    finally:
        try:
            aplicar(banco, nombre, "vuelta atrás",
                    entrada.get("deshacer") or ())
        except Exception as exc:
            if not fallo:
                raise
            print(f"no se pudo deshacer la preparación de «{nombre}»: "
                  f"{exc}", flush=True)


def revisar(args, elegir):
    """Valida las ventanas elegidas antes de cerrar el NVDA de la PC."""
    if not getattr(args, "app", False):
        return False
    try:
        for entrada in elegir(args):
            validar(entrada)
    except InstrumentoRoto as exc:
        print(f"Instrumento roto: {exc}", flush=True)
        return True
    return False
