# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las piezas compartidas de Preferencias.

Abren ventanas. `fila_botones` junta en una fila partible los botones de
una misma sección, en el orden dado. `EleccionTexto` guarda el valor y no el
índice.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.ui import preferencias_comun
from guyrapu.ui import preferencias_ia
from guyrapu.ui import preferencias_ia_clave
from guyrapu.ui import preferencias_voz
from guyrapu.ui.preferencias_comun import (
    EleccionTexto, fila_botones, letra_de_acceso, opciones_con_elegida)
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir)


class TestFilaBotones(unittest.TestCase):
    # Con ventana: los botones necesitan un padre real.

    def setUp(self):
        self.app = app_de_prueba()

    def _botones(self, cantidad=3):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        return [wx.Button(panel, label="B%d" % i)
                for i in range(cantidad)]

    def test_devuelve_una_fila_partible_con_los_botones_en_orden(self):
        botones = self._botones()
        fila = fila_botones(botones)
        self.assertIsInstance(fila, wx.WrapSizer)
        en_fila = [elemento.GetWindow()
                   for elemento in fila.GetChildren()]
        self.assertEqual(en_fila, botones)

    def test_el_borde_por_defecto_es_seis(self):
        botones = self._botones()
        fila = fila_botones(botones)
        bordes = [elemento.GetBorder()
                  for elemento in fila.GetChildren()]
        self.assertEqual(bordes, [6] * len(botones))

    def test_el_borde_se_puede_pedir(self):
        botones = self._botones(2)
        fila = fila_botones(botones, borde=10)
        bordes = [elemento.GetBorder()
                  for elemento in fila.GetChildren()]
        self.assertEqual(bordes, [10] * len(botones))


class TestOpcionesConElegida(unittest.TestCase):
    # Sin ventana: mezcla pura de nombres.

    def test_automatico_solo(self):
        self.assertEqual(opciones_con_elegida("Elegir", "", []), ["Elegir"])

    def test_elegida_y_encontradas_sin_repetir(self):
        self.assertEqual(
            opciones_con_elegida("Elegir", "Vieja", ["Nueva", "Vieja", ""]),
            ["Elegir", "Vieja", "Nueva"])

    def test_elegida_vacia_no_suma(self):
        self.assertEqual(
            opciones_con_elegida("Elegir", "", ["Una"]),
            ["Elegir", "Una"])


class TestLetraDeAcceso(unittest.TestCase):
    # Sin ventana: lectura pura de una etiqueta.

    def test_sin_marca_no_da_letra(self):
        self.assertIsNone(letra_de_acceso("Guardar"))

    def test_marca_al_final_no_da_letra(self):
        self.assertIsNone(letra_de_acceso("Guardar &"))

    def test_doble_marca_no_da_letra(self):
        self.assertIsNone(letra_de_acceso("&&Guardar"))
        self.assertIsNone(letra_de_acceso("Tom && Ana"))

    def test_doble_marca_antes_de_la_letra_se_salta(self):
        self.assertEqual(letra_de_acceso("A&&&B"), "B")
        self.assertEqual(letra_de_acceso("&&&Mayúscula"), "M")

    def test_devuelve_la_letra_tal_como_esta_escrita(self):
        self.assertEqual(letra_de_acceso("&Mayúscula"), "M")
        self.assertEqual(letra_de_acceso("e&Liminar"), "L")


class TestEleccionTexto(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _control(self, opciones=(), normalizar=None):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        return EleccionTexto(marco, opciones, normalizar=normalizar,
                             name="Prueba")

    def test_nace_sin_opciones_y_no_elige_nada(self):
        control = self._control()
        self.assertIsNone(control.GetValue())
        control.SetValue("cualquiera")
        self.assertEqual(control.GetCount(), 0)
        self.assertIsNone(control.GetValue())

    def test_al_fijar_opciones_por_primera_vez_queda_la_primera(self):
        control = self._control()
        control.fijar_opciones([("a", "A"), ("b", "B")])
        self.assertEqual(control.GetValue(), "a")
        self.assertEqual(control.GetStringSelection(), "A")

    def test_normaliza_a_texto_de_fabrica(self):
        control = self._control((("1", "Uno"), ("2", "Dos")))
        control.SetValue(2)
        self.assertEqual(control.GetValue(), "2")

    def test_normalizador_propio_guarda_valores_que_no_son_texto(self):
        control = self._control(normalizar=lambda valor: valor)
        control.fijar_opciones([((1280, 720), "720p"),
                                ((1920, 1080), "1080p")])
        control.SetValue((1920, 1080))
        self.assertEqual(control.GetValue(), (1920, 1080))

    def test_el_ancho_inicial_es_el_de_sus_etiquetas(self):
        etiquetas = ["Uno", "Dos", "Una etiqueta bastante más larga"]
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        esperado = wx.Choice(marco, choices=etiquetas, name="Esperado")
        control = EleccionTexto(
            marco, [(etiqueta.lower(), etiqueta) for etiqueta in etiquetas],
            name="Prueba")
        self.assertEqual(control.GetSize(), esperado.GetSize())


class TestListasSeLlenanUnaVez(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    @contextlib.contextmanager
    def _contar(self):
        from guyrapu.ui import desplegable
        llamadas = []
        original = desplegable.llenar

        def contar(control, textos):
            llamadas.append(control)
            original(control, textos)

        with mock.patch.object(desplegable, "llenar",
                               side_effect=contar), \
                mock.patch.object(preferencias_comun, "llenar_lista",
                                  side_effect=contar):
            yield llamadas

    def test_voces_llena_cada_lista_una_vez(self):
        for motor in ("sapi", "elevenlabs"):
            with self.subTest(motor=motor):
                with self._contar() as llamadas, \
                        mock.patch.object(motores, "listar_voces",
                                          return_value=["Voz A"]), \
                        mock.patch.object(preferencias_voz.credenciales,
                                          "cargar", return_value={}), \
                        mock.patch.object(
                            preferencias_voz.diagnostico, "crear_hilo",
                            return_value=mock.Mock()):
                    dialogo = armar_preferencias(
                        {"motor": motor}, "Voces")
                self.addCleanup(destruir, dialogo)
                pagina = dialogo.pagina_voz
                for control in (pagina.cho_voz,
                                pagina._voz_secundaria.cho_voz,
                                pagina._voz_secundaria.cho_respaldo):
                    with self.subTest(motor=motor,
                                      control=control.GetName()):
                        self.assertEqual(
                            llamadas.count(control), 1,
                            f"{motor}: {control.GetName()} se llenó "
                            f"{llamadas.count(control)} veces")

    def test_ia_llena_la_lista_de_modelos_una_vez(self):
        with self._contar() as llamadas, \
                mock.patch.object(motores, "listar_voces",
                                  return_value=["Voz A"]), \
                mock.patch.object(preferencias_ia_clave.claves, "leer",
                                  return_value=""), \
                mock.patch.object(
                    preferencias_ia.catalogo, "cargar",
                    return_value={"version": catalogo.VERSION,
                                  "fecha": None, "proveedores": {}}):
            dialogo = armar_preferencias(
                {}, "Inteligencia artificial")
        self.addCleanup(destruir, dialogo)
        self.assertEqual(
            llamadas.count(dialogo.pagina_ia.cho_ia_modelo), 1)


if __name__ == "__main__":
    unittest.main()
