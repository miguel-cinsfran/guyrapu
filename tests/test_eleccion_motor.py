# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cierre diferido del respaldo y la voz secundaria al cambiar de motor."""

import unittest

from guyrapu.voice import eleccion_motor
from guyrapu.voice import elevenlabs
from guyrapu.voice import gestor_motores


class Motor:

    def __init__(self, motor, voces=("Voz",)):
        self.motor = motor
        self._voces = list(voces)
        self.cerrado = False
        self.caracteres = 0

    def voces(self):
        return list(self._voces)

    def elegir_voz(self, idx):
        return True

    def parar(self):
        pass

    def cerrar(self):
        self.cerrado = True

    def fijar_velocidad(self, pct):
        pass

    def fijar_volumen(self, pct):
        pass

    def fijar_tono(self, pct):
        pass

    def caracteres_usados(self):
        return self.caracteres


class Fabrica:

    def __init__(self, principal):
        self.principal = principal
        self.creados = []

    def __call__(self, nombre):
        if nombre == self.principal.motor:
            return self.principal
        motor = Motor(nombre)
        self.creados.append(motor)
        return motor


class TestCierreDiferido(unittest.TestCase):

    def test_cierra_al_terminar_la_frase_sin_cortar_el_respaldo(self):
        principal = Motor("elevenlabs")
        fabrica = Fabrica(principal)
        gestor = gestor_motores.GestorMotores(fabrica)
        gestor.abrir("elevenlabs", None, 50, 100, 50)
        eleccion = eleccion_motor.EleccionMotor(
            {"motor": "elevenlabs"}, fabrica, gestor, lambda _aviso: None,
            None, lambda: (50, 100, 50))
        vistos = []

        def leer_frase(motor, texto):
            if motor is principal:
                raise elevenlabs.ElevenLabsError(
                    "red", "No se pudo conectar con ElevenLabs.")
            eleccion.cerrar()
            vistos.append((motor, motor.cerrado))
            return True

        eleccion._leer_frase = leer_frase
        eleccion.hablar("uno")
        self.assertEqual(len(fabrica.creados), 1)
        respaldo = fabrica.creados[0]
        self.assertFalse(vistos[0][1])
        self.assertTrue(respaldo.cerrado)

    def test_la_frase_siguiente_abre_un_respaldo_nuevo(self):
        principal = Motor("elevenlabs")
        fabrica = Fabrica(principal)
        gestor = gestor_motores.GestorMotores(fabrica)
        gestor.abrir("elevenlabs", None, 50, 100, 50)
        eleccion = eleccion_motor.EleccionMotor(
            {"motor": "elevenlabs"}, fabrica, gestor, lambda _aviso: None,
            None, lambda: (50, 100, 50))
        vistos = []

        def leer_frase(motor, texto):
            if motor is principal:
                raise elevenlabs.ElevenLabsError(
                    "red", "No se pudo conectar con ElevenLabs.")
            eleccion.cerrar()
            vistos.append((motor, motor.cerrado))
            return True

        eleccion._leer_frase = leer_frase
        eleccion.hablar("uno")
        eleccion.hablar("dos")
        self.assertEqual(len(fabrica.creados), 2)
        primero, segundo = fabrica.creados
        self.assertIsNot(primero, segundo)
        self.assertIs(vistos[1][0], segundo)
        self.assertFalse(vistos[1][1])
        self.assertTrue(segundo.cerrado)

    def test_cierra_al_terminar_la_frase_sin_cortar_la_secundaria(self):
        principal = Motor("sapi", ("Voz A",))
        fabrica = Fabrica(principal)
        gestor = gestor_motores.GestorMotores(fabrica)
        gestor.abrir("sapi", None, 50, 100, 50)
        eleccion = eleccion_motor.EleccionMotor(
            {"motor": "sapi", "voz_secundaria": "Voz B",
             "motor_secundaria": "phonon"},
            fabrica, gestor, lambda _aviso: None, None,
            lambda: (50, 100, 50))
        vistos = []

        def leer_frase(motor, texto):
            eleccion.cerrar()
            vistos.append((motor, motor.cerrado))
            return True

        eleccion._leer_frase = leer_frase
        eleccion.hablar("evento", secundaria=True)
        eleccion.hablar("otro", secundaria=True)
        self.assertEqual(len(fabrica.creados), 2)
        primero, segundo = fabrica.creados
        self.assertIsNot(primero, segundo)
        self.assertFalse(vistos[0][1])
        self.assertFalse(vistos[1][1])
        self.assertTrue(primero.cerrado)
        self.assertTrue(segundo.cerrado)


if __name__ == "__main__":
    unittest.main()
