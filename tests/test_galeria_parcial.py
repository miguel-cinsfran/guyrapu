# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La galería rehace solo algunas muestras y anota qué archivos usa cada una."""

import json
import tempfile
import types
import unittest
from pathlib import Path

from qa import galeria_argumentos as argumentos


class TestGaleriaParcial(unittest.TestCase):
    def test_numero_elige_la_muestra_y_le_da_su_lugar(self):
        args = argumentos._argumentos(["--numero", "musica=40",
                                       "--numero", "obs=7"])
        self.assertEqual(args.numeros, {"musica": 40, "obs": 7})
        self.assertEqual(args.solo, ["musica", "obs"])

    def test_sin_numero_no_elige_ninguna(self):
        args = argumentos._argumentos([])
        self.assertEqual(args.numeros, {})
        self.assertEqual(args.solo, [])

    def test_la_respuesta_deja_los_archivos_propios_que_cargo_la_muestra(self):
        raiz = Path(argumentos.__file__).resolve().parent.parent
        modulos = {
            "propio": types.SimpleNamespace(
                __file__=str(raiz / "guyrapu" / "ui" / "x.py")),
            "instalado": types.SimpleNamespace(
                __file__=str(raiz / ".venv" / "Lib" / "y.py")),
            "de_python": types.SimpleNamespace(__file__="C:/Python/os.py"),
            "sin_archivo": types.SimpleNamespace(),
        }
        with tempfile.TemporaryDirectory() as carpeta:
            args = types.SimpleNamespace(_carpeta=carpeta, _muestra="musica")
            respuesta = argumentos.responder(args, ["linea"], modulos)
            usos = (Path(carpeta) / "usos" / "musica.txt").read_text("utf-8")
        self.assertEqual(json.loads(respuesta), {"lineas": ["linea"]})
        self.assertEqual(usos.split(), ["guyrapu/ui/x.py"])


if __name__ == "__main__":
    unittest.main()
