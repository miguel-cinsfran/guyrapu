# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Opciones de estilos y medios guardados que comparten los cuadros."""

import tempfile
import unittest
from unittest import mock

from guyrapu.core import paths
from guyrapu.interaction import (medios_guardados, opciones_guardadas)
from guyrapu.obs import estilos_aviso
from tests.rutas_temporales import redirigir_rutas


class BaseOpciones(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        estilos_aviso.guardar_estilos(paths.estilos_avisos(), [
            {"clave": "mio", "nombre": "Mío"}])
        medios_guardados.guardar(paths.medios(), [
            {"nombre": "aplauso.gif", "tipo": "imagen",
             "archivo": "aplauso.gif"},
            {"nombre": "risa.wav", "tipo": "sonido",
             "archivo": "risa.wav"}])


class TestEstilos(BaseOpciones):

    def test_las_opciones_empiezan_por_el_predeterminado_del_uso(self):
        estilos_aviso.guardar_por_tipo(
            paths.estilos_avisos(), {"comando": "banda"})
        opciones = opciones_guardadas.OpcionesGuardadas("comando")
        self.assertEqual(
            opciones.opciones_estilo(),
            ["Predeterminado (Banda)", "Guyrapu", "Clásico", "Banda",
             "Tarjeta", "Alto contraste", "Mío"])

    def test_indice_y_clave_van_y_vuelven(self):
        opciones = opciones_guardadas.OpcionesGuardadas("comando")
        self.assertEqual(opciones.clave_de_estilo(0), "")
        self.assertEqual(opciones.clave_de_estilo(3), "banda")
        self.assertEqual(opciones.indice_de_estilo("banda"), 3)
        self.assertEqual(opciones.indice_de_estilo("no_existe"), 0)


class TestMedios(BaseOpciones):

    def test_nombres_indices_y_el_nombre_de_cada_indice(self):
        opciones = opciones_guardadas.OpcionesGuardadas("meta")
        self.assertEqual(opciones.nombres_medios(),
                         ["aplauso.gif", "risa.wav"])
        self.assertEqual(opciones.indice_de_medio("aplauso.gif"), 1)
        self.assertEqual(opciones.indice_de_medio("risa.wav"), 2)
        self.assertEqual(opciones.indice_de_medio("no_existe"), 0)
        self.assertEqual(opciones.nombre_de_medio(0), "")
        self.assertEqual(opciones.nombre_de_medio(1), "aplauso.gif")
        self.assertEqual(opciones.nombre_de_medio(2), "risa.wav")
        self.assertEqual(opciones.nombre_de_medio(3), "")


class TestCargaUnaVez(BaseOpciones):

    def test_estilos_y_medios_se_cargan_una_sola_vez(self):
        with mock.patch.object(
                estilos_aviso, "cargar_estilos",
                wraps=estilos_aviso.cargar_estilos) as cargar_estilos, \
             mock.patch.object(
                estilos_aviso, "cargar_por_tipo",
                wraps=estilos_aviso.cargar_por_tipo) as cargar_por_tipo, \
             mock.patch.object(
                medios_guardados, "cargar",
                wraps=medios_guardados.cargar) as cargar_medios:
            opciones = opciones_guardadas.OpcionesGuardadas("comando")
            for _vuelta in range(2):
                opciones.opciones_estilo()
                opciones.indice_de_estilo("banda")
                opciones.clave_de_estilo(2)
                opciones.nombres_medios()
                opciones.indice_de_medio("risa.wav")
                opciones.nombre_de_medio(1)
        cargar_estilos.assert_called_once()
        cargar_por_tipo.assert_called_once()
        cargar_medios.assert_called_once()


if __name__ == "__main__":
    unittest.main()
