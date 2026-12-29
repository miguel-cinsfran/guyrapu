# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se dice en voz alta el importe de un mensaje pagado."""

import shutil
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from guyrapu.core import idioma
from guyrapu.core.monto_hablado import hablado
from scripts import traducciones

MONEDAS = (
    (("PYG", "₲", "Gs", "Gs."), "guaraní", "guaraníes",
     "guarani", "guaranies"),
    (("US$", "USD"), "dólar", "dólares", "dollar", "dollars"),
    (("€", "EUR"), "euro", "euros", "euro", "euros"),
    (("R$", "BRL"), "real", "reales", "real", "reais"),
    (("ARS",), "peso argentino", "pesos argentinos",
     "Argentine peso", "Argentine pesos"),
    (("CLP",), "peso chileno", "pesos chilenos",
     "Chilean peso", "Chilean pesos"),
    (("COP",), "peso colombiano", "pesos colombianos",
     "Colombian peso", "Colombian pesos"),
    (("UYU",), "peso uruguayo", "pesos uruguayos",
     "Uruguayan peso", "Uruguayan pesos"),
    (("MX$", "MXN"), "peso mexicano", "pesos mexicanos",
     "Mexican peso", "Mexican pesos"),
    (("DOP", "RD$"), "peso dominicano", "pesos dominicanos",
     "Dominican peso", "Dominican pesos"),
    (("PEN",), "sol", "soles", "sol", "soles"),
    (("BOB",), "boliviano", "bolivianos", "boliviano", "bolivianos"),
    (("£", "GBP"), "libra", "libras", "pound", "pounds"),
)


@contextmanager
def _en_ingles():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        destino = traducciones.ruta_po(carpeta, "en")
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(traducciones.ruta_po(
            traducciones.CARPETA_IDIOMAS, "en"), destino)
        traducciones.compilar(carpeta_idiomas=carpeta)
        idioma.instalar("en", carpeta)
        try:
            yield
        finally:
            idioma._reiniciar()


class MontoHabladoTests(unittest.TestCase):

    def tearDown(self):
        idioma._reiniciar()

    def test_p1_numero_primero_y_nombre_de_la_moneda_despues(self):
        self.assertEqual(hablado("PYG 20,000"), "20000 guaraníes")
        for alias, _singular, plural, _en_singular, _en_plural in MONEDAS:
            for uno in alias:
                with self.subTest(alias=uno):
                    self.assertEqual(hablado(f"{uno} 20"),
                                     f"20 {plural}")
        with _en_ingles():
            for alias, _singular, _plural, _en_singular, en_plural in MONEDAS:
                for uno in alias:
                    with self.subTest(alias=uno, idioma="en"):
                        self.assertEqual(hablado(f"{uno} 20"),
                                         f"20 {en_plural}")

    def test_p2_sin_separador_de_miles_y_centavos_con_coma_o_punto(self):
        self.assertEqual(hablado("PYG 20,000"), "20000 guaraníes")
        self.assertEqual(hablado("US$ 1,234.56"), "1234,56 dólares")
        self.assertEqual(hablado("US$ 5.00"), "5 dólares")
        self.assertEqual(hablado("€15.5"), "15,50 euros")
        with _en_ingles():
            self.assertEqual(hablado("US$ 1,234.56"), "1234.56 dollars")
            self.assertEqual(hablado("US$ 5.00"), "5 dollars")
            self.assertEqual(hablado("PYG 20,000"), "20000 guaranies")

    def test_p3_con_valor_uno_usa_el_singular(self):
        self.assertEqual(hablado("US$ 1.00"), "1 dólar")
        for alias, singular, _plural, _en_singular, _en_plural in MONEDAS:
            for uno in alias:
                with self.subTest(alias=uno):
                    self.assertEqual(hablado(f"{uno} 1"),
                                     f"1 {singular}")
        with _en_ingles():
            self.assertEqual(hablado("US$ 1.00"), "1 dollar")

    def test_p4_moneda_desconocida_o_ilegible_queda_igual(self):
        for monto in ("$10.00", "250 diamantes", "gracias", "",
                      "¥500", "CA$1,000"):
            with self.subTest(monto=monto):
                self.assertEqual(hablado(monto), monto)



if __name__ == "__main__":
    unittest.main()
