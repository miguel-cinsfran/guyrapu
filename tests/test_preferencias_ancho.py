# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El diálogo de Preferencias conserva su ancho al recorrer las categorías.

Abre ventanas en español y en inglés, con una voz, una salida y un modelo
de nombre largo, y recorre las veintiuna páginas.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.ai import protocolos
from guyrapu.core import config, diagnostico
from guyrapu.ui import gui_preferencias, preferencias_ia, preferencias_ia_clave
from guyrapu.ui import preferencias_transmision
from guyrapu.voice import motores
from guyrapu.voice import reproductor_pcm
from tests.letras_acceso import ingles
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class _HiloQueNoCorre:
    def start(self):
        pass


def _catalogo_largo(modelo):
    base = "https://generativelanguage.googleapis.com/v1beta"
    return {
        "version": catalogo.VERSION,
        "fecha": "2026-12-29",
        "proveedores": {
            "google": {
                "nombre": "Google",
                "modelos": [{
                    "id": modelo,
                    "nombre": modelo,
                    "protocolo": protocolos.GEMINI,
                    "base": base,
                }],
            },
        },
    }


class TestAnchoDePreferencias(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        self.voz = "V" + "o" * 79
        self.salida = "S" + "a" * 79
        self.modelo = "M" + "o" * 79
        texto = config._CONFIG_FALLBACK.replace(
            "modelo =\n", f"modelo = {self.modelo}\n", 1)
        (self.ruta / "config.ini").write_text(texto, encoding="utf-8")
        self.configuracion = {
            "motor": "sapi",
            "voz": self.voz,
            "voz_secundaria": self.voz,
            "voz_respaldo": self.voz,
            "voz_respaldo_secundaria": self.voz,
            "salida_voz": self.salida,
            "musica_salida": self.salida,
            "musica_salida_nombre": self.salida,
        }

    def _recorrer(self, idioma):
        with redirigir_rutas(self.ruta):
            parches = [
                mock.patch.object(
                    motores, "listar_voces", return_value=[self.voz]),
                mock.patch.object(
                    reproductor_pcm, "listar_salidas",
                    return_value=[self.salida]),
                mock.patch.object(
                    preferencias_ia_clave.claves, "leer", return_value=""),
                mock.patch.object(
                    preferencias_ia.catalogo, "cargar",
                    return_value=_catalogo_largo(self.modelo)),
                mock.patch.object(
                    diagnostico, "crear_hilo",
                    side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
                mock.patch.object(
                    preferencias_transmision, "_crear_hilo",
                    side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
            ]
            for parche in parches:
                parche.start()
            try:
                with idioma():
                    dialogo = gui_preferencias.PreferenciasDialog(
                        None, self.configuracion, perezosa=True)
                    try:
                        dialogo.ShowWithoutActivating()
                        dialogo.Layout()
                        wx.Yield()
                        ancho_inicial, alto_inicial = dialogo.GetSize()
                        for indice in range(dialogo.nb.GetPageCount()):
                            dialogo.nb.SetSelection(indice)
                            dialogo.nb.GetParent().Layout()
                            wx.Yield()
                            titulo = dialogo.nb.GetPageText(indice)
                            panel = dialogo._libro_perezoso._paneles[indice]
                            necesario = panel.GetSizer().GetMinSize().width
                            ancho, alto = dialogo.GetSize()
                            self.assertEqual(
                                alto, alto_inicial,
                                f"La página {titulo} cambió el alto")
                            if ancho != ancho_inicial:
                                self.fail(
                                    f"La página {titulo} lo cambió: pidió "
                                    f"{necesario} px y el ancho pasó de "
                                    f"{ancho_inicial} a {ancho}")
                    finally:
                        destruir(dialogo)
            finally:
                for parche in reversed(parches):
                    parche.stop()

    def test_conserva_el_ancho_al_recorrer_las_veintiuna_paginas(self):
        self._recorrer(contextlib.nullcontext)

    def test_en_ingles_conserva_el_ancho_al_recorrer_las_veintiuna_paginas(self):
        self._recorrer(ingles)


if __name__ == "__main__":
    unittest.main()
