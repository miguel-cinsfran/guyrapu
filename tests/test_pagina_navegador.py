# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página que el navegador muestra al volver de Restream."""

import html as html_mod
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import config, pagina_navegador, paths


class TestPaginaNavegador(unittest.TestCase):

    def test_escapa_los_tres_valores_y_no_pide_nada_de_afuera(self):
        titulo = "Título <script> & fin"
        texto = "Texto \"con\" <b>marcas</b> & más"
        idioma = 'es"><script>'
        html = pagina_navegador.pagina(
            titulo, texto, idioma).decode("utf-8")

        self.assertIn(f"<h1>{'Título &lt;script&gt; &amp; fin'}</h1>", html)
        self.assertIn(
            "Texto &quot;con&quot; &lt;b&gt;marcas&lt;/b&gt; &amp; más", html)
        self.assertIn(
            f'<html lang="{html_mod.escape(idioma)}">', html)
        self.assertIn(
            f"<title>Título &lt;script&gt; &amp; fin, {config.APP_NAME}</title>",
            html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("http", html)
        self.assertIn("prefers-color-scheme: dark", html)
        self.assertIn('<img src="data:image/png;base64,', html)
        self.assertIn('alt=""', html)

    def test_sin_la_imagen_la_pagina_sale_igual(self):
        with tempfile.TemporaryDirectory() as temporal, \
                mock.patch.object(
                    paths, "imagen_guyrapu",
                    return_value=Path(temporal) / "guyrapu.png"):
            html = pagina_navegador.pagina(
                "Cuenta de Restream conectada",
                "Puedes cerrar esta pestaña.", "es").decode("utf-8")

        self.assertIn("<h1>Cuenta de Restream conectada</h1>", html)
        self.assertIn("Puedes cerrar esta pestaña.", html)
        self.assertNotIn("<img", html)


if __name__ == "__main__":
    unittest.main()
