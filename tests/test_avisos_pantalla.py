# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lógica pura de los avisos en pantalla: duración, tope, renovación y espera."""

import unittest

from guyrapu.core import avisos_pantalla
from guyrapu.core import catalogo_ajustes
from guyrapu.core import config
from guyrapu.core import config_lectura
from guyrapu.core import config_predeterminada


class TestDuracion(unittest.TestCase):

    def test_cuatro_segundos_mas_sesenta_milisegundos_por_letra(self):
        self.assertAlmostEqual(avisos_pantalla.duracion_de("x" * 20), 5.2)
        self.assertAlmostEqual(avisos_pantalla.duracion_de("x" * 100), 10.0)

    def test_cinco_de_minimo_y_doce_de_maximo(self):
        self.assertEqual(avisos_pantalla.duracion_de("x"), 5.0)
        self.assertEqual(avisos_pantalla.duracion_de(""), 5.0)
        self.assertEqual(avisos_pantalla.duracion_de("x" * 200), 12.0)


class TestPartir(unittest.TestCase):

    def test_parte_por_palabras_y_por_letras_si_no_entra(self):
        self.assertEqual(
            avisos_pantalla.partir("uno dos tres", len, 7),
            ["uno dos", "tres"])
        self.assertEqual(
            avisos_pantalla.partir("abcdefgh", len, 3),
            ["abc", "def", "gh"])


class TestBandeja(unittest.TestCase):

    def setUp(self):
        self.bandeja = avisos_pantalla.Bandeja()

    def _textos(self, ahora):
        return [aviso.texto for aviso in self.bandeja.avisos(ahora)]

    def test_guardan_hasta_tres_y_el_mas_nuevo_va_al_final(self):
        for indice, texto in enumerate(("uno", "dos", "tres", "cuatro")):
            self.bandeja.agregar(texto, False, indice)
        self.assertEqual(self._textos(3), ["dos", "tres", "cuatro"])

    def test_repetir_el_mismo_texto_lo_renueva_sin_duplicarlo(self):
        self.bandeja.agregar("uno", False, 0)
        self.bandeja.agregar("dos", False, 4)
        self.bandeja.agregar("uno", False, 4.5)
        self.assertEqual(self._textos(4.5), ["uno", "dos"])
        self.assertEqual(self._textos(8.9), ["uno", "dos"])
        self.assertEqual(self._textos(9.0), ["uno"])
        self.assertEqual(self._textos(9.5), [])

    def test_expira_al_cumplir_su_duracion(self):
        self.bandeja.agregar("Hola", False, 0)
        self.assertEqual(self._textos(4.99), ["Hola"])
        self.assertEqual(self._textos(5.0), [])

    def test_el_mouse_encima_lo_retiene_y_al_salir_sigue(self):
        identificador = self.bandeja.agregar("Hola", False, 0)
        self.bandeja.pausar(identificador, 4)
        self.assertEqual(self._textos(100), ["Hola"])
        self.bandeja.reanudar(identificador, 100)
        self.assertEqual(self._textos(100.99), ["Hola"])
        self.assertEqual(self._textos(101), [])

    def test_cerrar_lo_quita(self):
        identificador = self.bandeja.agregar("Hola", False, 0)
        self.bandeja.cerrar(identificador)
        self.assertEqual(self._textos(0), [])

    def test_con_la_app_detras_no_corre_el_tiempo(self):
        self.bandeja.agregar("Hola", False, 0)
        self.bandeja.cambiar_modo(avisos_pantalla.FONDO, 2)
        self.assertEqual(self._textos(90), ["Hola"])
        self.bandeja.cambiar_modo(avisos_pantalla.ACTIVO, 90)
        self.assertEqual(self._textos(92.9), ["Hola"])
        self.assertEqual(self._textos(93), [])

    def test_un_aviso_que_llega_detras_toma_su_tiempo_al_volver(self):
        self.bandeja.cambiar_modo(avisos_pantalla.FONDO, 0)
        self.bandeja.agregar("Hola", False, 10)
        self.assertEqual(self._textos(200), ["Hola"])
        self.bandeja.cambiar_modo(avisos_pantalla.ACTIVO, 200)
        self.assertEqual(self._textos(204.9), ["Hola"])
        self.assertEqual(self._textos(205), [])

    def test_minimizada_guarda_los_tres_ultimos_un_minuto_como_mucho(self):
        self.bandeja.cambiar_modo(avisos_pantalla.MINIMIZADA, 0)
        for indice, texto in enumerate(("uno", "dos", "tres", "cuatro")):
            self.bandeja.agregar(texto, False, float(indice))
        self.assertEqual(self._textos(4), ["dos", "tres", "cuatro"])
        self.assertEqual(self._textos(60.5), ["dos", "tres", "cuatro"])
        self.bandeja.cambiar_modo(avisos_pantalla.ACTIVO, 60.5)
        self.assertEqual(self._textos(65.4), ["dos", "tres", "cuatro"])
        self.assertEqual(self._textos(65.5), [])

    def test_minimizada_descarta_lo_que_paso_de_un_minuto(self):
        self.bandeja.cambiar_modo(avisos_pantalla.MINIMIZADA, 0)
        for indice, texto in enumerate(("uno", "dos", "tres", "cuatro")):
            self.bandeja.agregar(texto, False, float(indice))
        self.assertEqual(self._textos(61), ["tres", "cuatro"])

    def test_aviso_con_error_conserva_la_marca_al_renovarse(self):
        self.bandeja.agregar("Falló", True, 0)
        self.bandeja.agregar("Falló", False, 1)
        aviso = self.bandeja.avisos(1)[0]
        self.assertTrue(aviso.error)

    def test_despejar_quita_todo(self):
        self.bandeja.agregar("Hola", False, 0)
        self.bandeja.despejar()
        self.assertEqual(self._textos(0), [])

    def test_proximo_cambio_dice_cuando_vence(self):
        self.assertIsNone(self.bandeja.proximo_cambio(0))
        self.bandeja.agregar("Hola", False, 0)
        self.bandeja.agregar("Adiós", False, 1)
        self.assertAlmostEqual(self.bandeja.proximo_cambio(2), 3.0)

    def test_proximo_cambio_se_apaga_con_el_mouse_encima(self):
        identificador = self.bandeja.agregar("Hola", False, 0)
        self.bandeja.pausar(identificador, 2)
        self.assertIsNone(self.bandeja.proximo_cambio(2))
        self.bandeja.reanudar(identificador, 10)
        self.assertAlmostEqual(self.bandeja.proximo_cambio(10), 3.0)

    def test_proximo_cambio_se_apaga_con_la_app_detras(self):
        self.bandeja.agregar("Hola", False, 0)
        self.bandeja.cambiar_modo(avisos_pantalla.FONDO, 1)
        self.assertIsNone(self.bandeja.proximo_cambio(1))
        self.bandeja.cambiar_modo(avisos_pantalla.ACTIVO, 20)
        self.assertAlmostEqual(self.bandeja.proximo_cambio(20), 4.0)

    def test_proximo_cambio_minimizada_da_el_vencimiento_del_guardado(self):
        self.bandeja.cambiar_modo(avisos_pantalla.MINIMIZADA, 0)
        self.bandeja.agregar("uno", False, 4)
        self.bandeja.agregar("dos", False, 10)
        self.assertAlmostEqual(self.bandeja.proximo_cambio(14), 50.0)


class TestPreferencia(unittest.TestCase):

    def test_encendida_de_fabrica(self):
        self.assertEqual(
            config_predeterminada.obtener("ui", "avisos_pantalla"), "true")

    def test_se_lee_true_y_false(self):
        for texto, esperado in (("true", True), ("false", False)):
            with self.subTest(texto=texto):
                parser = config._mk_parser()
                parser.read_string("[ui]\navisos_pantalla = " + texto + "\n",
                                   source="config.ini")
                self.assertIs(
                    config_lectura.opciones_ui_booleans(parser)[
                        "avisos_pantalla"], esperado)

    def test_en_el_catalogo_justo_antes_de_avisos_cuadro(self):
        claves = [(entrada.seccion, entrada.clave)
                  for entrada in catalogo_ajustes.AJUSTES]
        indice = claves.index(("ui", "avisos_cuadro"))
        self.assertEqual(claves[indice - 1], ("ui", "avisos_pantalla"))
        entrada = catalogo_ajustes.ajuste("ui", "avisos_cuadro")
        self.assertEqual(
            entrada.rotulo,
            "Mostrar avisos importantes también en un cuadro de mensaje")


if __name__ == "__main__":
    unittest.main()
