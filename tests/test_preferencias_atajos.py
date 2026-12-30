# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pseudotraducción de la página Atajos de Preferencias.

Abre ventanas.
Comprueba que ningún texto visible propio de la página queda sin pasar
por gettext.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import config
from guyrapu.voice import motores
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo)


# Textos que arma otro módulo y esta página solo muestra, con valores de
# fábrica. La nota (`atajos_captura.NOTA_PAGINA`), los títulos de grupo de
# `guyrapu/core/atajos.py` (ATAJOS_GRUPOS) y las etiquetas de los botones
# (`etiqueta_de_accion` y `etiqueta_boton` de `atajos_captura`) ya salen
# marcadas porque esta página las traduce. La comparación es exacta en los
# dos sentidos: falla si aparece un texto nuevo sin envolver y si un
# pendiente ya no está en el recorrido.
PENDIENTES_ATAJOS = ()


# Wrap parte la nota en varias líneas: se comparan los espacios normalizados.
def _normalizar(texto): return " ".join(texto.split())


class TestAtajosSinTextosSinEnvolver(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias(configuracion or {}, "Atajos")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _pagina(self, dialogo):
        return pagina_por_titulo(dialogo, "Atajos")

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            dialogo = self._dialogo()
            sin_marcar = textos_sin_marcar(self._pagina(dialogo))

        self.assertEqual(sorted(map(_normalizar, sin_marcar)),
                         sorted(map(_normalizar, PENDIENTES_ATAJOS)))

    def test_p5_la_nota_empieza_por_que_hacer_y_tiene_tres_parrafos(self):
        pagina = self._pagina(self._dialogo())
        notas = [h for h in pagina.GetChildren()
                 if h.GetName() == "NotaAtajos"]
        self.assertEqual(len(notas), 1)
        parrafos = (
            "Pulsa un botón y luego la combinación que quieras. La "
            "aplicación comprueba que sirva para esa familia y que no "
            "coincida con otra.",
            "Cada familia tiene su modificador. Ctrl es para el reproductor, "
            "Alt para el chat y Ctrl+Mayús para abrir ventanas. Alt+Mayús "
            "es para el directo y OBS, y Ctrl+Alt para la música. "
            "Ctrl+Alt+Mayús es para lo que se muestra en el vídeo, y las "
            "teclas F para la voz.",
            "F6, Mayús+F6, F9 a F12 y Alt+F4 son fijas, y se muestran para "
            "que no se puedan reemplazar.",
        )
        vistos = [" ".join(parrafo.split())
                  for parrafo in notas[0].GetLabel().split("\n\n")]
        self.assertEqual(vistos, list(parrafos))

    def test_la_nota_deja_el_hueco_comun_de_cuatro_pixeles(self):
        pagina = self._pagina(self._dialogo())
        marco = next(it.GetSizer() for it in pagina.GetSizer().GetChildren()
                     if it.GetSizer() is not None)
        contenido = next(it.GetSizer() for it in marco.GetChildren()
                         if it.GetSizer() is not None)
        item = next(it for it in contenido.GetChildren()
                    if it.GetWindow() is not None
                    and it.GetWindow().GetName() == "NotaAtajos")
        self.assertEqual(item.GetBorder(), 4)

    def test_el_boton_restablecer_va_a_su_ancho_natural(self):
        pagina = self._pagina(self._dialogo())
        boton = [h for h in pagina.GetChildren()
                 if h.GetName() == "RestablecerAtajos"][0]
        pagina.Layout()
        self.assertEqual(boton.GetSize().width, boton.GetBestSize().width)


if __name__ == "__main__":
    unittest.main()
