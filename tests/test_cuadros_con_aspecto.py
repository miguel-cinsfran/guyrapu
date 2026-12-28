# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Todo cuadro de diálogo recibe el aspecto de la app mientras se arma."""
import ast
import unittest
from pathlib import Path

_UI = Path(__file__).resolve().parent.parent / "guyrapu" / "ui"
# Una base que no se abre sola: la pintan las clases que la heredan.
_BASES = {"DialogoDestinoBase"}


def _sin_aspecto(texto):
    """Los `wx.Dialog` que no llaman a `pintar_ventana`, o solo desde `Show`.

    Pintado en `Show`, el cuadro ya tiene su tamaño y la letra nueva no entra.
    """
    for clase in ast.walk(ast.parse(texto)):
        if not isinstance(clase, ast.ClassDef):
            continue
        if "wx.Dialog" not in [ast.unparse(base) for base in clase.bases]:
            continue
        pintan = {m.name for m in clase.body if isinstance(m, ast.FunctionDef)
                  and "pintar_ventana(" in ast.unparse(m)}
        if not pintan - {"Show"} and clase.name not in _BASES:
            yield clase.name


class TestCuadrosConAspecto(unittest.TestCase):

    def test_ninguno_queda_con_el_aspecto_de_windows(self):
        faltan = {}
        for ruta in _UI.rglob("*.py"):
            nombres = list(_sin_aspecto(ruta.read_text(encoding="utf-8")))
            if nombres:
                faltan[ruta.name] = nombres
        self.assertEqual(faltan, {})


if __name__ == "__main__":
    unittest.main()
