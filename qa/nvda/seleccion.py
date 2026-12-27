# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué ventanas del carril se recorren según nombres, grupos y comodines.

No importa NVDA ni wx. Cada entrada declara su grupo con `grupo`; las que no
lo declaran lo toman del principio del nombre. Los pedidos se suman sin
repetir, en el orden pedido y, dentro de un grupo o un comodín, en el de la
tabla.
"""

from __future__ import annotations

import argparse
import difflib

from fnmatch import fnmatch

from qa.nvda.recorrido import InstrumentoRoto


class AccionPedidos(argparse.Action):
    """Suma los valores pedidos al campo y guarda el orden entre opciones."""

    def __call__(self, parser, namespace, values, option_string=None):
        actuales = list(getattr(namespace, self.dest, None) or ())
        actuales.extend(values)
        setattr(namespace, self.dest, actuales)
        pedidos = list(getattr(namespace, "pedidos", None) or ())
        pedidos.extend((self.dest, valor) for valor in values)
        setattr(namespace, "pedidos", pedidos)


def agregar_argumentos(analizador):
    """Declara las opciones de selección y la lista de ventanas."""
    analizador.add_argument(
        "--ventana", action=AccionPedidos, nargs="+", metavar="NOMBRE",
        help="recorre esas ventanas de la aplicación, en el orden dado; "
             "admite comodines")
    analizador.add_argument(
        "--grupo", action=AccionPedidos, nargs="+", metavar="GRUPO",
        help="recorre las ventanas de esos grupos, en el orden de la tabla")
    analizador.add_argument(
        "--lista", action="store_true",
        help="lista las ventanas con su grupo, sin abrir NVDA ni la aplicación")


def grupo_de(entrada):
    """El grupo declarado, o el que sale del principio del nombre."""
    if entrada.get("grupo"):
        return entrada["grupo"]
    nombre = str(entrada.get("nombre") or "")
    if nombre.startswith("preferencias"):
        return "preferencias"
    return "ventanas"


def _tabla():
    from qa.nvda import ventanas_app

    return list(ventanas_app.VENTANAS)


def _pedidos(args):
    pedidos = getattr(args, "pedidos", None)
    if pedidos:
        return list(pedidos)
    salida = [("ventana", valor)
              for valor in getattr(args, "ventana", None) or ()]
    salida.extend(("grupo", valor)
                  for valor in getattr(args, "grupo", None) or ())
    return salida


def _sugerir(valor, opciones):
    opciones = list(opciones)
    cercanas = difflib.get_close_matches(valor, opciones, n=5, cutoff=0.3)
    if not cercanas:
        base = valor.replace("*", "").replace("?", "").casefold()
        if base:
            cercanas = [opcion for opcion in opciones
                        if base in opcion.casefold()][:5]
    if not cercanas:
        cercanas = difflib.get_close_matches(
            valor.replace("*", "").replace("?", ""),
            opciones, n=5, cutoff=0.0)
    return cercanas


def _error_ventana(pedido, entradas):
    parecidas = _sugerir(pedido, [e["nombre"] for e in entradas])
    mensaje = f"no hay ventana para «{pedido}»"
    if parecidas:
        mensaje += "; parecidas: " + ", ".join(parecidas)
    return mensaje


def _error_grupo(pedido, entradas):
    grupos = sorted({grupo_de(entrada) for entrada in entradas})
    parecidos = _sugerir(pedido, grupos)
    mensaje = f"no hay grupo «{pedido}»"
    if parecidos:
        mensaje += "; parecidos: " + ", ".join(parecidos)
    return mensaje


def elegir(entradas, args=None):
    """Las entradas elegidas, sin repetir, o todas si no se pidió nada."""
    if args is None:
        args = entradas
        entradas = _tabla()
    entradas = list(entradas)
    pedidos = _pedidos(args)
    if not pedidos:
        return entradas
    resultado = []
    vistas = set()
    for tipo, pedido in pedidos:
        if tipo == "ventana":
            coinciden = [entrada for entrada in entradas
                         if fnmatch(entrada["nombre"], pedido)]
            if not coinciden:
                raise InstrumentoRoto(_error_ventana(pedido, entradas))
        else:
            coinciden = [entrada for entrada in entradas
                         if grupo_de(entrada) == pedido]
            if not coinciden:
                raise InstrumentoRoto(_error_grupo(pedido, entradas))
        for entrada in coinciden:
            if entrada["nombre"] not in vistas:
                vistas.add(entrada["nombre"])
                resultado.append(entrada)
    return resultado


def seleccion(args, entradas=None):
    """Las ventanas pedidas para la corrida, en el orden dado."""
    return elegir(entradas if entradas is not None else _tabla(), args)


def lista(args, entradas=None):
    """Imprime una línea por ventana con su grupo y devuelve 0."""
    if entradas is None:
        entradas = _tabla()
    try:
        elegidas = elegir(entradas, args)
    except InstrumentoRoto as exc:
        print(f"Instrumento roto: {exc}")
        return 2
    for entrada in elegidas:
        print(f"{entrada['nombre']}: {grupo_de(entrada)}")
    return 0
