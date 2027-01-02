# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las encuestas que se votan con `!` desde cualquier chat."""

import random
import unittest

from guyrapu.core import plataformas
from guyrapu.core.config import TIPO_TEXTO
from guyrapu.interaction.encuestas import (
    Encuesta, partes_en_video, resultado_en_video, texto_en_video,
    validar_encuesta)
from guyrapu.interaction.evento import EventoDirecto
from guyrapu.interaction.partes_tarjeta import TITULO


def _evento(texto, autor_id="1", plataforma=plataformas.YOUTUBE):
    return EventoDirecto(
        plataforma=plataforma,
        autor_id=autor_id,
        autor="Ana",
        roles=frozenset(),
        tipo=TIPO_TEXTO,
        texto=texto,
        monto="")


def _encuesta(opciones=("pizza", "sushi", "tacos"), segundos=None,
              pregunta="¿Qué?"):
    encuesta = Encuesta(pregunta, opciones, segundos=segundos)
    encuesta.abrir(0)
    return encuesta


class TestVotar(unittest.TestCase):

    def test_el_primer_voto_de_cada_persona_es_el_que_cuenta(self):
        encuesta = _encuesta()
        self.assertEqual(1, encuesta.votar(_evento("!1", "1"), 1))
        self.assertIsNone(encuesta.votar(_evento("!2", "1"), 2))
        self.assertEqual([1, 0, 0], encuesta.votos())
        self.assertEqual(1, encuesta.total())

    def test_cuenta_el_numero_aunque_siga_texto(self):
        encuesta = _encuesta()
        self.assertEqual(2, encuesta.votar(_evento("!2 si", "1"), 1))

    def test_no_cuentan_los_numeros_que_no_son_opcion(self):
        encuesta = _encuesta()
        textos = ("!0", "!10", "!a", "sin comando", "!", "! 1")
        for indice, texto in enumerate(textos):
            with self.subTest(texto=texto):
                self.assertIsNone(
                    encuesta.votar(_evento(texto, str(indice + 1)), indice + 2))
        self.assertEqual(0, encuesta.total())

    def test_de_dos_a_nueve_opciones(self):
        self.assertTrue(validar_encuesta("¿Qué?", ["uno"]))
        self.assertTrue(validar_encuesta(
            "¿Qué?", [str(numero) for numero in range(10)]))
        self.assertEqual("", validar_encuesta("¿Qué?", ["uno", "dos"]))
        self.assertEqual("", validar_encuesta(
            "¿Qué?", [str(numero) for numero in range(9)]))

    def test_pregunta_y_opciones_no_pueden_estar_vacias(self):
        self.assertTrue(validar_encuesta("  ", ["uno", "dos"]))
        self.assertTrue(validar_encuesta("¿Qué?", ["uno", "  "]))
        self.assertEqual("", validar_encuesta("¿Qué?", ["uno", "dos"]))


class TestPropiedadDelTotal(unittest.TestCase):

    def test_el_total_nunca_supera_las_personas_distintas(self):
        azar = random.Random(940)
        for _ in range(200):
            encuesta = _encuesta(("a", "b", "c", "d"))
            personas = set()
            for _ in range(30):
                autor_id = str(azar.randrange(12))
                plataforma = azar.choice(
                    (plataformas.YOUTUBE, plataformas.TIKTOK))
                personas.add((plataforma, autor_id))
                texto = "!" + str(azar.randrange(0, 6))
                encuesta.votar(
                    _evento(texto, autor_id, plataforma), azar.random() * 10)
            self.assertLessEqual(encuesta.total(), len(personas))


class TestVotosEntrePlataformas(unittest.TestCase):

    def test_el_mismo_id_en_dos_plataformas_son_dos_personas(self):
        encuesta = _encuesta()
        self.assertEqual(1, encuesta.votar(
            _evento("!1", "7", plataformas.YOUTUBE), 1))
        self.assertEqual(1, encuesta.votar(
            _evento("!1", "7", plataformas.TIKTOK), 2))
        self.assertEqual([2, 0, 0], encuesta.votos())
        self.assertEqual(2, encuesta.total())

    def test_los_votos_de_ambas_plataformas_suman_en_la_opcion(self):
        encuesta = _encuesta()
        encuesta.votar(_evento("!2", "1", plataformas.YOUTUBE), 1)
        encuesta.votar(_evento("!2", "1", plataformas.TIKTOK), 2)
        self.assertEqual([0, 2, 0], encuesta.votos())


class TestCierre(unittest.TestCase):

    def test_cerrada_no_acepta_votos(self):
        encuesta = _encuesta()
        encuesta.cerrar()
        self.assertFalse(encuesta.abierta(1))
        self.assertIsNone(encuesta.votar(_evento("!1", "1"), 1))

    def test_vencida_no_acepta_votos(self):
        encuesta = _encuesta(segundos=60)
        self.assertTrue(encuesta.abierta(59))
        self.assertEqual(1, encuesta.votar(_evento("!1", "1"), 59))
        self.assertFalse(encuesta.abierta(60))
        self.assertIsNone(encuesta.votar(_evento("!2", "2"), 61))


class TestResumen(unittest.TestCase):

    def test_resumen_con_votos_y_tiempo(self):
        encuesta = _encuesta(("pizza", "sushi"), segundos=60)
        for autor_id, ahora in (("1", 1), ("2", 2), ("3", 3)):
            encuesta.votar(_evento("!1", autor_id), ahora)
        encuesta.votar(_evento("!2", "4"), 4)
        self.assertEqual(
            "Encuesta: ¿Qué? 1, pizza: 3 votos. 2, sushi: 1 voto. "
            "Total: 4 votos. Quedan 56 segundos.",
            encuesta.resumen(4))

    def test_resumen_cerrado(self):
        encuesta = _encuesta(("pizza", "sushi"))
        encuesta.votar(_evento("!1", "1"), 1)
        encuesta.cerrar()
        self.assertEqual(
            "Encuesta: ¿Qué? 1, pizza: 1 voto. 2, sushi: 0 votos. "
            "Total: 1 voto. Cerrada.",
            encuesta.resumen(2))

    def test_p6_sin_punto_despues_de_un_signo_de_cierre(self):
        for pregunta, inicio in (("¿Qué?", "Encuesta: ¿Qué?"),
                                 ("¡Vamos!", "Encuesta: ¡Vamos!"),
                                 ("Hola", "Encuesta: Hola.")):
            with self.subTest(pregunta=pregunta):
                resumen = _encuesta(("pizza", "sushi"),
                                    pregunta=pregunta).resumen(0)
                self.assertTrue(resumen.startswith(inicio + " 1, pizza:"),
                                resumen)

    def test_sin_tiempo_no_dice_cuanto_queda(self):
        resumen = _encuesta(("pizza", "sushi")).resumen(9999)
        self.assertNotIn("Quedan", resumen)
        self.assertTrue(resumen.endswith("Total: 0 votos."), resumen)


class TestTextoEnVideo(unittest.TestCase):

    def _con_votos(self):
        encuesta = _encuesta(
            ("Minecraft", "Fortnite", "Roblox"), segundos=45,
            pregunta="¿Qué jugamos después?")
        for autor_id, ahora in (("1", 0), ("2", 0), ("3", 0)):
            encuesta.votar(_evento("!1", autor_id), ahora)
        encuesta.votar(_evento("!2", "4"), 0)
        return encuesta

    def test_p1_abierta_muestra_renglones_votos_como_votar_y_tiempo(self):
        self.assertEqual(
            texto_en_video(self._con_votos(), 0),
            "¿Qué jugamos después?\n"
            "1. Minecraft: 3 votos\n"
            "2. Fortnite: 1 voto\n"
            "3. Roblox: 0 votos\n"
            "Escribe !1, !2 o !3 en el chat. Quedan 45 segundos.")

    def test_p1_con_el_tiempo_cumplido_no_dice_cuanto_queda(self):
        self.assertTrue(texto_en_video(self._con_votos(), 45).endswith(
            "Escribe !1, !2 o !3 en el chat."))

    def test_p1_sin_duracion_la_ultima_linea_solo_dice_como_votar(self):
        encuesta = _encuesta(("Minecraft", "Fortnite"),
                             pregunta="¿Qué jugamos después?")
        self.assertEqual(
            texto_en_video(encuesta, 999),
            "¿Qué jugamos después?\n"
            "1. Minecraft: 0 votos\n"
            "2. Fortnite: 0 votos\n"
            "Escribe !1 o !2 en el chat.")


class TestResultadoEnVideo(unittest.TestCase):

    def test_p2_cierre_muestra_las_mismas_lineas_y_quien_gano(self):
        encuesta = _encuesta(
            ("Minecraft", "Fortnite", "Roblox"),
            pregunta="¿Qué jugamos después?")
        for autor_id in ("1", "2", "3"):
            encuesta.votar(_evento("!1", autor_id), 0)
        encuesta.votar(_evento("!2", "4"), 0)
        encuesta.cerrar()
        self.assertEqual(
            resultado_en_video(encuesta),
            "¿Qué jugamos después?\n"
            "1. Minecraft: 3 votos\n"
            "2. Fortnite: 1 voto\n"
            "3. Roblox: 0 votos\n"
            "Ganó Minecraft.")

    def test_p2_empate_nombra_a_las_ganadoras(self):
        encuesta = _encuesta(("Minecraft", "Fortnite"),
                             pregunta="¿Qué jugamos?")
        encuesta.votar(_evento("!1", "1"), 0)
        encuesta.votar(_evento("!2", "2"), 0)
        encuesta.cerrar()
        self.assertTrue(
            resultado_en_video(encuesta).endswith(
                "\nEmpate entre Minecraft y Fortnite."))

    def test_p2_sin_votos_lo_dice(self):
        encuesta = _encuesta(("Minecraft", "Fortnite"),
                             pregunta="¿Qué jugamos?")
        encuesta.cerrar()
        self.assertEqual(
            resultado_en_video(encuesta),
            "¿Qué jugamos?\n"
            "1. Minecraft: 0 votos\n"
            "2. Fortnite: 0 votos\n"
            "Nadie votó.")


class TestPartesDeLaEncuesta(unittest.TestCase):

    def test_p3_cada_opcion_lleva_su_barra_sobre_el_total(self):
        encuesta = _encuesta(("Minecraft", "Fortnite", "Roblox"))
        for autor_id in ("1", "2", "3"):
            encuesta.votar(_evento("!1", autor_id), 0)
        encuesta.votar(_evento("!2", "4"), 0)
        partes = partes_en_video(encuesta, 0)
        self.assertEqual([renglon.fraccion for renglon in partes[1:-1]],
                         [0.75, 0.25, 0.0])

    def test_p3_sin_votos_las_barras_quedan_en_cero(self):
        partes = partes_en_video(_encuesta(("Minecraft", "Fortnite")), 0)
        self.assertEqual([renglon.fraccion for renglon in partes[1:-1]],
                         [0.0, 0.0])

    def test_p4_la_pregunta_va_en_negrita_y_la_instruccion_va_aparte(self):
        partes = partes_en_video(_encuesta(("Minecraft", "Fortnite")), 0)
        self.assertEqual(partes[0].tramos[0].papel, TITULO)
        self.assertEqual(partes[0].tramos[0].texto, "¿Qué?")
        self.assertEqual(partes[-1].escala, 0.8)


class TestGanadoras(unittest.TestCase):

    def test_sin_votos_no_hay_ganadoras(self):
        self.assertEqual([], _encuesta().ganadoras())

    def test_devuelve_todas_las_empatadas(self):
        encuesta = _encuesta()
        encuesta.votar(_evento("!1", "1"), 1)
        encuesta.votar(_evento("!1", "2"), 2)
        encuesta.votar(_evento("!3", "3"), 3)
        encuesta.votar(_evento("!3", "4"), 4)
        self.assertEqual([1, 3], encuesta.ganadoras())


if __name__ == "__main__":
    unittest.main()
