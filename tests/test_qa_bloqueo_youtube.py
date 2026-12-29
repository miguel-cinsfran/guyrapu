# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El banco reconoce que YouTube frenó la conexión, y solo por lo nuevo."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_QA = str(Path(__file__).resolve().parent.parent / "qa")
if _QA not in sys.path:
    sys.path.insert(0, _QA)

import bloqueo_youtube  # noqa: E402
import escenarios_reproductor_directo as directo  # noqa: E402
import escenarios_reproductor_en_marcha as en_marcha  # noqa: E402

BLOQUEO = "info vídeo: ERROR: Sign in to confirm you’re not a bot.\n"


class TestBloqueoYoutube(unittest.TestCase):

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.registro = Path(carpeta.name) / "guyrapu.log"
        parche = mock.patch.object(bloqueo_youtube.paths, "log_principal",
                                   return_value=self.registro)
        parche.start()
        self.addCleanup(parche.stop)

    def _sumar(self, texto):
        with open(self.registro, "a", encoding="utf-8") as f:
            f.write(texto)

    def test_reconoce_el_bloqueo_escrito_despues_de_la_marca(self):
        self._sumar("arranque\n")
        desde = bloqueo_youtube.marca()
        self.assertEqual(bloqueo_youtube.motivo(desde), "")
        self._sumar(BLOQUEO)
        self.assertIn(bloqueo_youtube.FRASE, bloqueo_youtube.motivo(desde))

    def test_uno_viejo_no_cuenta(self):
        self._sumar(BLOQUEO)
        desde = bloqueo_youtube.marca()
        self._sumar("Reproduciendo\n")
        self.assertEqual(bloqueo_youtube.motivo(desde), "")

    def test_sin_registro_o_renovado(self):
        self.assertEqual(bloqueo_youtube.marca(), 0)
        self.assertEqual(bloqueo_youtube.motivo(0), "")
        self._sumar(BLOQUEO)
        self.assertIn(bloqueo_youtube.FRASE, bloqueo_youtube.motivo(10_000))

    def _fallo_de(self, modulo, correr):
        """Lo que informa la escena si YouTube bloquea durante la espera."""
        res, app = mock.Mock(), mock.Mock(anuncios=[])

        def esperar(*_args, **_kwargs):
            self._sumar(BLOQUEO)
            return False

        app.esperar_dicho.side_effect = esperar
        with mock.patch.object(modulo, "conectar_de_verdad",
                               return_value=True):
            correr(app, mock.Mock(url_youtube="x", url_vod="x"), res)
        return res.fallo.call_args.args[0]

    def test_las_escenas_lo_informan(self):
        for modulo, correr in (
                (directo, directo.escenario_reproductor_directo),
                (en_marcha, en_marcha._grabado_reproduce),
                (en_marcha, en_marcha._directo_reproduce)):
            with self.subTest(correr.__name__):
                self.registro.unlink(missing_ok=True)
                self.assertIn(bloqueo_youtube.FRASE,
                              self._fallo_de(modulo, correr))


if __name__ == "__main__":
    unittest.main()
