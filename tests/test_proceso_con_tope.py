# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del corte por tiempo, con procesos de verdad."""

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from qa import proceso_con_tope

NIETO = "import time; time.sleep(120)"
HIJO = """
import pathlib, subprocess, sys, time
nieto = subprocess.Popen([sys.executable, "-I", "-c", sys.argv[2]])
destino = pathlib.Path(sys.argv[1])
destino.with_suffix(".tmp").write_text(str(nieto.pid))
destino.with_suffix(".tmp").replace(destino)
time.sleep(120)
"""


def _vive(pid) -> bool:
    lista = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
        text=True, errors="replace", check=False,
        creationflags=subprocess.CREATE_NO_WINDOW)
    return str(pid) in lista.stdout


@unittest.skipUnless(os.name == "nt", "el corte del árbol es de Windows")
class TestProcesoConTope(unittest.TestCase):

    def test_devuelve_la_salida_y_el_codigo(self):
        fin = proceso_con_tope.correr(
            [sys.executable, "-X", "utf8", "-c",
             "import sys; print('sí'); sys.stderr.write('no'); sys.exit(3)"],
            60)
        self.assertEqual((fin.returncode, fin.stdout.strip(), fin.stderr),
                         (3, "sí", "no"))

    def test_al_pasarse_del_tope_no_queda_vivo_ningun_descendiente(self):
        with tempfile.TemporaryDirectory() as carpeta:
            anotado = Path(carpeta) / "nieto.pid"
            esperar = subprocess.Popen.communicate

            def hasta_que_haya_nieto(proceso, entrada=None, timeout=None):
                if str(anotado) not in proceso.args:
                    return esperar(proceso, entrada, timeout)
                limite = time.monotonic() + 60
                while not anotado.exists() and time.monotonic() < limite:
                    time.sleep(0.05)
                raise subprocess.TimeoutExpired(proceso.args, timeout)

            with mock.patch.object(subprocess.Popen, "communicate",
                                   hasta_que_haya_nieto), \
                    self.assertRaises(subprocess.TimeoutExpired):
                proceso_con_tope.correr(
                    [sys.executable, "-c", HIJO, str(anotado), NIETO], 1)
            self.assertFalse(_vive(int(anotado.read_text())))


if __name__ == "__main__":
    unittest.main()
