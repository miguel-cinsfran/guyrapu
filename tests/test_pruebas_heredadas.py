# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Guarda: ninguna clase repite pruebas heredadas sin cambiar condiciones."""

import ast
import unittest
from pathlib import Path


def _es_test_case(nodo):
    for base in nodo.bases:
        if (isinstance(base, ast.Attribute)
                and isinstance(base.value, ast.Name)
                and base.value.id == "unittest"
                and base.attr == "TestCase"):
            return True
        if isinstance(base, ast.Name) and base.id == "TestCase":
            return True
    return False


def _metodos(nodo):
    return {item.name for item in nodo.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))}


def _es_clase_de_prueba(nombre, clases, vistos=frozenset()):
    if nombre not in clases or nombre in vistos:
        return False
    nodo = clases[nombre]
    if _es_test_case(nodo):
        return True
    return any(
        isinstance(base, ast.Name)
        and _es_clase_de_prueba(base.id, clases, vistos | {nombre})
        for base in nodo.bases)


def _metodos_de_prueba(nombre, clases, vistos=frozenset()):
    if nombre not in clases or nombre in vistos:
        return set()
    nodo = clases[nombre]
    hallados = {metodo for metodo in _metodos(nodo)
                if metodo.startswith("test")}
    for base in nodo.bases:
        if isinstance(base, ast.Name):
            hallados |= _metodos_de_prueba(
                base.id, clases, vistos | {nombre})
    return hallados


def _infractores(raiz):
    """Lista de (archivo, clase, madre) con pruebas heredadas sin condiciones."""
    faltan = []
    for archivo in sorted(raiz.glob("test_*.py")):
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        clases = {nodo.name: nodo for nodo in arbol.body
                  if isinstance(nodo, ast.ClassDef)}
        for nombre, nodo in clases.items():
            if not _es_clase_de_prueba(nombre, clases):
                continue
            propios = _metodos(nodo)
            if "setUp" in propios or "setUpClass" in propios:
                continue
            for base in nodo.bases:
                if not isinstance(base, ast.Name):
                    continue
                if not _es_clase_de_prueba(base.id, clases):
                    continue
                heredados = _metodos_de_prueba(base.id, clases) - propios
                if heredados:
                    faltan.append((archivo.name, nombre, base.id))
    return faltan


class TestPruebasHeredadas(unittest.TestCase):

    def test_ninguna_clase_hereda_pruebas_sin_cambiar_condiciones(self):
        raiz = Path(__file__).resolve().parent
        faltan = _infractores(raiz)
        detalle = ", ".join(
            f"{archivo}: la clase {clase} hereda pruebas de {madre} "
            f"sin definir setUp ni setUpClass"
            for archivo, clase, madre in faltan)
        self.assertEqual(faltan, [], detalle)


if __name__ == "__main__":
    unittest.main()
