# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La urgencia de `accesibilidad.anunciar` siempre es un booleano literal.

Prism pasa la urgencia a su biblioteca nativa como booleano: cualquier otro
valor (un nombre de sonido, por ejemplo) revienta la conversión y el anuncio
se pierde. La prueba de las llamadas lee el código con `ast`, sin importar
módulos de interfaz ni abrir ventanas.
"""

import ast
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.obs import obs_disposicion
from guyrapu.ui import mover_con_flechas


RAIZ = Path(__file__).resolve().parents[1]
_MODULO_ANUNCIAR = "guyrapu.ui.accesibilidad"


def _es_literal_booleano(nodo):
    return isinstance(nodo, ast.Constant) and isinstance(nodo.value, bool)


def _nombres_anunciar(arbol):
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module == _MODULO_ANUNCIAR:
            for alias in nodo.names:
                if alias.name == "anunciar":
                    nombres.add(alias.asname or "anunciar")
    return nombres


def _urgencias(arbol, nombres):
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        if (isinstance(nodo.func, ast.Name) and nodo.func.id in nombres):
            if len(nodo.args) >= 2:
                yield nodo, nodo.args[1]
            for clave in nodo.keywords:
                if clave.arg == "urgente":
                    yield nodo, clave.value
        elif (isinstance(nodo.func, ast.Attribute)
              and nodo.func.attr == "CallAfter"
              and nodo.args
              and isinstance(nodo.args[0], ast.Name)
              and nodo.args[0].id in nombres
              and len(nodo.args) >= 3):
            yield nodo, nodo.args[2]


def _archivos():
    for ruta in sorted((RAIZ / "guyrapu").rglob("*.py")):
        yield ruta
    yield RAIZ / "main.py"


class AnunciarUrgenteTest(unittest.TestCase):

    def test_la_urgencia_es_siempre_un_booleano_literal(self):
        fallas = []
        for ruta in _archivos():
            arbol = ast.parse(ruta.read_text(encoding="utf-8"),
                              filename=str(ruta))
            nombres = _nombres_anunciar(arbol)
            if not nombres:
                continue
            for llamada, urgencia in _urgencias(arbol, nombres):
                if _es_literal_booleano(urgencia):
                    continue
                relativa = ruta.relative_to(RAIZ).as_posix()
                fallas.append(f"{relativa}:{llamada.lineno}")
        self.assertEqual(fallas, [], "\n".join(fallas))


class MoverConFlechasAnuncioTest(unittest.TestCase):

    def test_la_frase_de_la_posicion_se_anuncia_sin_sonido(self):
        snap = obs_disposicion.SnapshotPanel(
            conectado=True, izquierda=0.0, arriba=0.0, ancho=100, alto=100,
            lienzo_ancho=100, lienzo_alto=100)
        esperado = obs_disposicion.describir(
            snap, ("posicion", "solape", "fuera"))
        llamadas = []
        with mock.patch.object(mover_con_flechas, "anunciar",
                               lambda *args: llamadas.append(args)):
            mover_con_flechas.MoverConFlechas.__new__(
                mover_con_flechas.MoverConFlechas)._anunciar(snap)
        self.assertEqual(llamadas, [(esperado,)])


if __name__ == "__main__":
    unittest.main()
