# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de qué se muestra en la escena según la ventana en primer plano."""

import unittest

from guyrapu.core.ventana_al_frente import VentanaAlFrente
from guyrapu.obs import seguir_ventana
from guyrapu.obs.seguir_ventana import (
    CLASES_DE_ESCRITORIO, CLASES_DE_PASO, PROGRAMAS_DE_PASO, elegir,
    lugar_heredado)

PID_PROPIO = 999
MONITOR = (0, 0, 1920, 1080)
AREA_TRABAJO = (0, 0, 1920, 1040)


def _ventana(**cambios):
    datos = dict(
        identificador=10,
        titulo="Juego",
        clase="Juego",
        programa="juego.exe",
        pid=1234,
        rectangulo=(100, 100, 500, 400),
        monitor=MONITOR,
        area_trabajo=AREA_TRABAJO,
    )
    datos.update(cambios)
    return VentanaAlFrente(**datos)


def _recorte_inferior(cantidad):
    return (0, 0, 0, cantidad)


class TestVentanaNormal(unittest.TestCase):

    def test_una_ventana_normal_se_captura_sola(self):
        eleccion = elegir(_ventana(), True, PID_PROPIO)
        self.assertEqual(eleccion, ("ventana", "Juego:Juego:juego.exe"))

    def test_la_cadena_de_obs_escapa_dos_puntos_y_numeral(self):
        ventana = _ventana(titulo="a:b#c", clase="Clase", programa="prog.exe")
        self.assertEqual(seguir_ventana.cadena_de_obs(ventana),
                         "a#3Ab#22c:Clase:prog.exe")

    def test_el_escritorio_es_pantalla_recortada_sin_la_barra(self):
        for clase in CLASES_DE_ESCRITORIO:
            eleccion = elegir(_ventana(clase=clase, rectangulo=MONITOR),
                              True, PID_PROPIO)
            self.assertEqual(eleccion, ("pantalla", _recorte_inferior(40)))


class TestPantallaCompleta(unittest.TestCase):

    def test_una_ventana_que_cubre_su_monitor_es_pantalla_sin_recorte(self):
        eleccion = elegir(_ventana(rectangulo=MONITOR), True, PID_PROPIO)
        self.assertEqual(eleccion, ("pantalla", (0, 0, 0, 0)))


class TestPaso(unittest.TestCase):

    def test_cada_clase_de_paso_no_cambia_nada(self):
        for clase in CLASES_DE_PASO:
            self.assertIsNone(
                elegir(_ventana(clase=clase.upper()), True, PID_PROPIO),
                clase)

    def test_cada_programa_de_paso_no_cambia_nada(self):
        for programa in PROGRAMAS_DE_PASO:
            self.assertIsNone(
                elegir(_ventana(programa=programa.upper()), True, PID_PROPIO),
                programa)

    def test_el_programa_de_obs_no_cambia_nada(self):
        self.assertIsNone(
            elegir(_ventana(programa="obs64.exe"), True, PID_PROPIO))

    def test_la_ventana_propia_no_cambia_nada(self):
        self.assertIsNone(elegir(_ventana(pid=PID_PROPIO), True, PID_PROPIO))

    def test_una_ventana_menor_de_trescientas_por_doscientas_no_cambia_nada(self):
        self.assertIsNone(
            elegir(_ventana(rectangulo=(0, 0, 200, 150)), True, PID_PROPIO))

    def test_la_comparacion_no_distingue_mayusculas(self):
        self.assertIsNone(
            elegir(_ventana(clase="shell_traywnd"), True, PID_PROPIO))
        self.assertIsNone(
            elegir(_ventana(programa="OBS64.EXE"), True, PID_PROPIO))


class TestLugarHeredado(unittest.TestCase):

    def test_con_cuadro_copia_posicion_alineacion_giro_y_cuadro(self):
        transformacion = {
            "positionX": 120.5, "positionY": 64.0, "alignment": 5,
            "rotation": 90, "boundsType": "OBS_BOUNDS_STRETCH",
            "boundsWidth": 800, "boundsHeight": 600,
            "boundsAlignment": 9, "cropLeft": 12, "scaleX": 2}

        self.assertEqual(lugar_heredado(transformacion), {
            "positionX": 120.5, "positionY": 64.0, "alignment": 5,
            "rotation": 90, "boundsType": "OBS_BOUNDS_STRETCH",
            "boundsWidth": 800, "boundsHeight": 600,
            "boundsAlignment": 9})

    def test_sin_cuadro_usa_el_tamano_visible_sin_deformar(self):
        transformacion = {
            "positionX": 10, "positionY": 20, "alignment": 5,
            "rotation": 45, "boundsType": "OBS_BOUNDS_NONE",
            "width": 640, "height": 480, "cropRight": 30}

        self.assertEqual(lugar_heredado(transformacion), {
            "positionX": 10, "positionY": 20, "alignment": 5,
            "rotation": 45, "boundsType": "OBS_BOUNDS_SCALE_INNER",
            "boundsWidth": 640, "boundsHeight": 480,
            "boundsAlignment": 0})

    def test_sin_cuadro_y_sin_tamano_no_devuelve_nada(self):
        self.assertEqual(lugar_heredado({
            "boundsType": "OBS_BOUNDS_NONE", "width": 0, "height": 480}), {})
        self.assertEqual(lugar_heredado({
            "boundsType": "OBS_BOUNDS_NONE", "width": 640, "height": 0}), {})


class TestVentanaMostradaMuerta(unittest.TestCase):

    def test_si_la_ventana_mostrada_murio_se_muestra_la_pantalla(self):
        eleccion = elegir(_ventana(clase="Shell_TrayWnd",
                                   rectangulo=(0, 1040, 1920, 1080)),
                          False, PID_PROPIO)
        self.assertEqual(eleccion, ("pantalla", _recorte_inferior(40)))

    def test_si_no_hay_ventana_en_primer_plano_no_cambia_nada(self):
        self.assertIsNone(elegir(None, True, PID_PROPIO))


if __name__ == "__main__":
    unittest.main()
