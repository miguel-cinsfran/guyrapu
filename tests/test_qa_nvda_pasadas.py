# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del orden de pasadas de las ventanas en una sesión de NVDA.

El recorrido de cada ventana se sustituye por un doble: acá no se abre la app
ni se toca NVDA, solo se mira qué ventanas se piden en cada pasada y qué queda
en el informe y en la carpeta de candidatas.
"""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from qa.nvda import app, pasadas, transcripcion


class TestPasadas(unittest.TestCase):

    def _correr(self, args, efectos, lineas_iniciales=()):
        vistos = []
        self.compartidas = []

        def pasada(_cliente, args_pasada, lineas, revisar=None, resultado=None,
                   perdonar=True, compartir=True):
            self.compartidas.append(compartir)
            vistos.append(list(args_pasada.ventana))
            efecto = efectos[len(vistos) - 1]
            resultado.setdefault("recorridas", set()).update(
                efecto.get("recorridas", ()))
            resultado.setdefault("diferentes", set()).update(
                efecto.get("diferentes", ()))
            resultado.setdefault("lecturas", {}).update(
                efecto.get("lecturas", {}))
            lineas.extend(efecto.get("lineas", ()))
            if "candidata" in efecto:
                transcripcion.escribir(
                    args_pasada.ventana[0], efecto["candidata"],
                    transcripcion.CANDIDATAS)

        with tempfile.TemporaryDirectory() as base:
            with (
                mock.patch.object(pasadas.app, "recorrer_pasada",
                                  side_effect=pasada),
                mock.patch.object(pasadas.app, "seleccion",
                                  side_effect=lambda args: [
                                      {"nombre": nombre}
                                      for nombre in args.ventana]),
                mock.patch.object(transcripcion, "CANDIDATAS", Path(base)),
            ):
                try:
                    lineas = pasadas.recorrer(
                        mock.Mock(), args, lineas_iniciales)
                except app.TranscripcionCambiada as capturado:
                    lineas = capturado.lineas
                candidatas = {ruta.stem: ruta.read_text(encoding="utf-8")
                              for ruta in Path(base).glob("*.txt")}
        return vistos, lineas, candidatas

    def _args(self, **extra):
        datos = dict(ventana=["a"], pasadas=2, confirmar=False, aprobar=False)
        datos.update(extra)
        return SimpleNamespace(**datos)

    def test_una_ventana_no_recorrida_se_vuelve_a_pedir_en_la_segunda(self):
        vistos, lineas, _ = self._correr(
            self._args(ventana=["a", "b"]),
            [{"recorridas": ("a",), "lineas": ["--- a: A ---"]},
             {"recorridas": ("b",), "lineas": ["--- b: B ---"]}])
        self.assertEqual(vistos, [["a", "b"], ["b"]])
        self.assertIn("--- a: A ---", lineas)
        self.assertIn("--- b: B ---", lineas)

    def test_una_ventana_que_nunca_se_recorre_corta_la_corrida(self):
        with self.assertRaises(pasadas.VentanasSinRecorrer) as capturado:
            self._correr(
                self._args(ventana=["a", "b"], pasadas=2),
                [{"recorridas": ("a",), "lineas": ["--- a: A ---"]},
                 {"recorridas": ("a",),
                  "lineas": ["sin recorrer b: motivo"]}])
        self.assertIn("sin recorrer «b»", str(capturado.exception))
        self.assertIn("--- a: A ---", capturado.exception.lineas)
        self.assertIn("sin recorrer b: motivo", capturado.exception.lineas)

    def test_todas_recorridas_en_la_primera_no_hay_segunda_pasada(self):
        vistos, _lineas, _ = self._correr(
            self._args(ventana=["a", "b"]),
            [{"recorridas": ("a", "b")}])
        self.assertEqual(vistos, [["a", "b"]])

    def test_una_lectura_distinta_se_relee_y_conserva_su_candidata(self):
        vistos, lineas, candidatas = self._correr(
            self._args(pasadas=1, confirmar=True),
            [{"recorridas": ("a",), "diferentes": ("a",),
              "lecturas": {"a": "primera\n"}, "candidata": "primera\n",
              "lineas": ["transcripción distinta en «a»:"]},
             {"recorridas": ("a",), "lecturas": {"a": "primera\n"}}])
        self.assertEqual(vistos, [["a"], ["a"]])
        self.assertEqual(candidatas, {"a": "primera\n"})
        self.assertFalse(any("dos lecturas distintas" in linea
                             for linea in lineas))

    def test_la_relectura_no_comparte_ventana_entre_paginas(self):
        self._correr(
            self._args(ventana=["a", "b"], confirmar=True),
            [{"recorridas": ("a", "b"), "diferentes": ("a", "b"),
              "lecturas": {"a": "1", "b": "1"}},
             {"recorridas": ("a", "b"),
              "lecturas": {"a": "1", "b": "1"}}])
        self.assertEqual(self.compartidas, [True, False])

    def test_dos_lecturas_distintas_quitan_la_candidata_y_lo_dicen(self):
        vistos, lineas, candidatas = self._correr(
            self._args(pasadas=1, confirmar=True),
            [{"recorridas": ("a",), "diferentes": ("a",),
              "lecturas": {"a": "primera\n"}, "candidata": "primera\n"},
             {"recorridas": ("a",), "lecturas": {"a": "segunda\n"}}])
        self.assertEqual(vistos, [["a"], ["a"]])
        self.assertEqual(candidatas, {})
        self.assertTrue(any("dos lecturas distintas en «a»" in linea
                            for linea in lineas))
        self.assertTrue(any("-primera" in linea for linea in lineas))
        self.assertTrue(any("+segunda" in linea for linea in lineas))

    def test_sin_confirmar_no_se_relee_la_ventana_distinta(self):
        vistos, _lineas, candidatas = self._correr(
            self._args(pasadas=1, confirmar=False),
            [{"recorridas": ("a",), "diferentes": ("a",),
              "lecturas": {"a": "primera\n"}, "candidata": "primera\n"}])
        self.assertEqual(vistos, [["a"]])
        self.assertEqual(candidatas, {"a": "primera\n"})


if __name__ == "__main__":
    unittest.main()
