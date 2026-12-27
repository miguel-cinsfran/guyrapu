# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prueba del catálogo inglés: compila, carga y revisa el .po del repositorio."""

import ast
import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from babel.messages import catalog, pofile

from scripts import traducciones
from guyrapu.core import idioma

RAIZ = Path(__file__).resolve().parent.parent


class TestCatalogoIngles(unittest.TestCase):
    """El .po inglés compila, traduce textos conocidos y pasa revisar-po."""

    def tearDown(self):
        idioma._reiniciar()

    def test_catalogo_ingles_compila_traduce_y_pasa_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = traducciones.ruta_po(Path(tmp), "en")
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(traducciones.ruta_po(
                traducciones.CARPETA_IDIOMAS, "en"), destino)
            compilados = traducciones.compilar(carpeta_idiomas=Path(tmp))
            self.assertEqual(len(compilados), 1)
            idioma.instalar("en", Path(tmp))
            self.assertEqual(idioma._("&Conectar"), "&Connect")
            self.assertEqual(idioma._("Preferencias"), "Preferences")
            self.assertEqual(
                idioma.ngettext("{n} hora", "{n} horas", 1), "{n} hour")
            self.assertEqual(
                idioma.ngettext("{n} hora", "{n} horas", 5), "{n} hours")
        po = traducciones.ruta_po(traducciones.CARPETA_IDIOMAS, "en")
        proceso = subprocess.run(
            [sys.executable, "scripts/traducciones.py", "revisar", "en"],
            capture_output=True, text=True, cwd=RAIZ, check=False)
        self.assertEqual(
            proceso.returncode, 0, proceso.stdout + proceso.stderr)


# El INI de fábrica se escribe siempre en español.
SIN_TRADUCIR = {"core/sonidos_fabrica.py"}


def _y_sin_traducir(codigo):
    """Las líneas con un « y » suelto que no pasa por gettext."""
    arbol = ast.parse(codigo)
    traducidos = {id(argumento) for nodo in ast.walk(arbol)
                  if isinstance(nodo, ast.Call)
                  and getattr(nodo.func, "id", "") in ("_", "N_")
                  for argumento in nodo.args}
    return [nodo.lineno for nodo in ast.walk(arbol)
            if isinstance(nodo, ast.Constant) and nodo.value == " y "
            and id(nodo) not in traducidos]


class TestUnionTraducida(unittest.TestCase):

    def test_la_y_que_une_cantidades_siempre_se_traduce(self):
        paquete = RAIZ / "guyrapu"
        faltan = []
        for ruta in sorted(paquete.rglob("*.py")):
            relativa = ruta.relative_to(paquete).as_posix()
            if relativa not in SIN_TRADUCIR:
                faltan += [f"{relativa}:{linea}" for linea in
                           _y_sin_traducir(ruta.read_text(encoding="utf-8"))]
        self.assertEqual(faltan, [])

    def test_ve_la_suelta_y_acepta_la_traducida(self):
        self.assertEqual(_y_sin_traducir('" y ".join(x)'), [1])
        self.assertEqual(_y_sin_traducir('_(" y ").join(x)'), [])


def _escribir_po(ruta, entradas):
    """Escribe un .po temporal con (msgid, msgstr) para probar `revisar`."""
    catalogo = catalog.Catalog(locale="en", domain="guyrapu")
    for original, traducido in entradas:
        catalogo.add(original, traducido, locations=[("app.py", 1)])
    with ruta.open("wb") as salida:
        pofile.write_po(salida, catalogo)


class TestRevisar(unittest.TestCase):
    """La orden `revisar` detecta huecos cambiados en un .po cualquiera."""

    def _revisar(self, entradas):
        with tempfile.TemporaryDirectory() as tmp:
            po = Path(tmp) / "guyrapu.po"
            _escribir_po(po, entradas)
            salida = io.StringIO()
            with contextlib.redirect_stdout(salida):
                codigo = traducciones.revisar(po)
            return codigo, salida.getvalue()

    def test_po_bueno_sale_0(self):
        codigo, _salida = self._revisar(
            [("Hola {nombre}", "Hello {nombre}")])
        self.assertEqual(codigo, 0)

    def test_hueco_cambiado_sale_1_y_nombra_la_entrada(self):
        codigo, salida = self._revisar(
            [("Ver {total}", "See {otro}")])
        self.assertEqual(codigo, 1)
        self.assertIn("Ver {total}", salida)


if __name__ == "__main__":
    unittest.main()
