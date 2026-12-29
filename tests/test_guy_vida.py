# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la vida de Guy: gestos, espera, sueño y sonido, sin ventanas."""

import random
import re
import unittest
from unittest import mock

from guyrapu.ui.guy import estados, momento, movimiento, textos, vida

GESTOS_DE_BOLSA = (
    "cantar", "martillear", "gran_campanada", "coro", "afinar",
    "media_vuelta", "picada", "planear", "desplegar", "capa", "reverencia",
    "estirar_ala", "acicalar_ala", "sacudirse", "bostezar", "mirar_atras",
    "comer_fruta", "semilla", "terere", "bailar", "tambalear", "inflarse",
    "arpa", "trueno", "gota", "luciernaga", "estornudo", "pluma_suelta",
    "esconderse", "crujido", "aprendiz", "visita")


def _azar(semilla=7):
    return random.Random(semilla)


def _permitidos(m):
    if m == momento.DIA:
        return set(GESTOS_DE_BOLSA) - set(vida.SOLO_DE_NOCHE)
    return set(GESTOS_DE_BOLSA) - set(vida.SOLO_DE_DIA)


class _Elige:
    """Azar mínimo que devuelve un índice fijo, para recorrer todos los textos."""

    def __init__(self, indice):
        self.indice = indice

    def choice(self, opciones):
        return opciones[self.indice]


class TestBolsaDeGestos(unittest.TestCase):

    def test_el_primer_toque_es_cantar_y_no_repite_hasta_agotar_en_cada_momento(self):
        for m in (momento.DIA, momento.NOCHE):
            with self.subTest(momento=m):
                permitidos = _permitidos(m)
                v = vida.Vida(azar=_azar(11))
                v.cambiar_momento(m)
                hechos = []
                for i in range(len(permitidos)):
                    gesto, _texto, _familia = v.tocar(i * 3.0, True)
                    hechos.append(gesto)
                self.assertEqual("cantar", hechos[0])
                self.assertEqual(permitidos, set(hechos))
                self.assertEqual(len(hechos), len(set(hechos)))

    def test_al_vaciar_se_baraja_y_no_empieza_por_el_ultimo(self):
        for m in (momento.DIA, momento.NOCHE):
            with self.subTest(momento=m):
                permitidos = _permitidos(m)
                v = vida.Vida(azar=_azar(12))
                v.cambiar_momento(m)
                hechos = []
                for i in range(2 * len(permitidos)):
                    gesto, _texto, _familia = v.tocar(i * 3.0, True)
                    hechos.append(gesto)
                for corte in range(len(permitidos), len(hechos),
                                   len(permitidos)):
                    self.assertNotEqual(hechos[corte - 1], hechos[corte])
                self.assertEqual(permitidos,
                                 set(hechos[len(permitidos):2 * len(permitidos)]))

    def test_al_cambiar_de_momento_salta_lo_que_quedo_en_la_bolsa(self):
        casos = (
            (momento.DIA, momento.NOCHE, "estornudo", "luciernaga"),
            (momento.NOCHE, momento.DIA, "luciernaga", "estornudo"),
        )
        for inicial, final, restringido, aparece in casos:
            with self.subTest(inicial=inicial, final=final):
                v = vida.Vida(azar=_azar(14))
                v.cambiar_momento(inicial)
                v.tocar(0.0, True)
                v.cambiar_momento(final)
                hechos = []
                for i in range(1, 2 * len(GESTOS_DE_BOLSA) + 1):
                    gesto, _texto, _familia = v.tocar(i * 3.0, True)
                    hechos.append(gesto)
                self.assertNotIn(restringido, hechos)
                self.assertIn(aparece, hechos)

    def test_los_solo_de_cada_momento(self):
        self.assertEqual(("estornudo",), vida.SOLO_DE_DIA)
        self.assertEqual(("luciernaga",), vida.SOLO_DE_NOCHE)

    def test_la_espera_mezcla_sus_gestos_en_cada_momento_sin_repetir(self):
        for m, prohibidos in (
                (momento.DIA, vida.SOLO_DE_NOCHE),
                (momento.NOCHE, vida.SOLO_DE_DIA)):
            with self.subTest(momento=m):
                v = vida.Vida(situacion=vida.LEYENDO, azar=_azar(45))
                v.cambiar_momento(m)
                exclusivos = ((set(vida._ESPERA) | {"bailar"})
                              - set(vida._BOLSA)) | (
                    (set(vida._BOLSA) - set(vida.CON_SONIDO_PROPIO))
                    - set(vida._ESPERA))
                hechos = []
                for _ in range(180):
                    gesto, _segundos = v.esperar(0.0)
                    self.assertIn(gesto, (
                        set(vida._ESPERA) | {"bailar"}
                        | (set(vida._BOLSA) - set(vida.CON_SONIDO_PROPIO))))
                    hechos.append(gesto)
                for previo, actual in zip(hechos, hechos[1:]):
                    self.assertNotEqual(previo, actual)
                self.assertIn("bailar", hechos)
                for prohibido in prohibidos:
                    self.assertNotIn(prohibido, hechos)
                for grupo in ((set(vida._ESPERA) | {"bailar"}) - set(vida._BOLSA),
                              (set(vida._BOLSA) - set(vida.CON_SONIDO_PROPIO))
                              - set(vida._ESPERA)):
                    self.assertTrue(set(hechos) & grupo)
                self.assertTrue(set(hechos) & exclusivos)

    def test_al_aire_no_saca_auriculares(self):
        v = vida.Vida(situacion=vida.AL_AIRE, azar=_azar(13))
        hechos = []
        for i in range(60):
            gesto, _texto, _familia = v.tocar(i * 3.0, True)
            hechos.append(gesto)
        self.assertNotIn("auriculares", hechos)
        self.assertNotIn("salir_al_aire", hechos)
        self.assertEqual("cantar", hechos[0])


class TestToqueYTosquillas(unittest.TestCase):

    def test_cuatro_toques_en_menos_de_dos_segundos_y_medio_dan_cosquillas(self):
        v = vida.Vida(azar=_azar(21))
        v.tocar(0.0, True)
        v.tocar(0.5, True)
        gesto, _texto, _familia = v.tocar(1.0, True)
        self.assertNotEqual("cosquillas", gesto)
        gesto, _texto, _familia = v.tocar(2.4, True)
        self.assertEqual("cosquillas", gesto)

    def test_cuatro_toques_repartidos_no_dan_cosquillas(self):
        v = vida.Vida(azar=_azar(22))
        for ahora in (0.0, 0.6, 1.2, 2.5):
            gesto, _texto, _familia = v.tocar(ahora, True)
            self.assertNotEqual("cosquillas", gesto)

    def test_tras_las_cosquillas_la_cuenta_vuelve_a_cero(self):
        v = vida.Vida(azar=_azar(23))
        for ahora in (0.0, 0.1, 0.2, 0.3):
            v.tocar(ahora, True)
        gesto, _texto, _familia = v.tocar(0.4, True)
        self.assertNotEqual("cosquillas", gesto)
        self.assertNotIn(gesto, movimiento.DEL_SUENO)


class TestTextoYSonidoAlTocar(unittest.TestCase):

    def test_proporciones_de_frase_de_situacion_y_silencio(self):
        v = vida.Vida(azar=_azar(31))
        situaciones = {texto for frases in textos.FRASES_DE_SITUACION.values()
                       for texto in frases}
        gestos = {texto for frases in textos.TEXTOS.values()
                  for texto in frases}
        mudos = 0
        de_situacion = 0
        anteriores = []
        for i in range(1200):
            gesto, texto, familia = v.tocar(i * 3.0, True)
            self.assertIsNotNone(familia)
            if texto is None:
                mudos += 1
                self.assertFalse(anteriores and anteriores[-1] is None)
            else:
                self.assertTrue(texto in situaciones or texto in gestos)
                de_situacion += texto in situaciones
            anteriores.append(texto)
        self.assertIsNotNone(anteriores[0])
        self.assertTrue(0.15 <= mudos / 1200 <= 0.25, mudos)
        hablados = 1200 - mudos
        self.assertTrue(0.28 <= de_situacion / hablados <= 0.42,
                        de_situacion / hablados)

    def test_nunca_calla_solo_si_no_se_puede_sonar(self):
        v = vida.Vida(azar=_azar(32))
        for i in range(300):
            _gesto, texto, familia = v.tocar(i * 3.0, False)
            self.assertIsNotNone(texto)
            self.assertIsNotNone(familia)

    def test_el_silencio_nunca_es_el_primero(self):
        for semilla in range(60):
            v = vida.Vida(azar=_azar(semilla))
            _gesto, texto, _familia = v.tocar(0.0, True)
            self.assertIsNotNone(texto)

    def test_la_familia_de_sonido_cubre_los_gestos(self):
        esperadas = {
            "cantar": "campana",
            "cantar_alto": "campana",
            "gran_campanada_alto": "gran_campanada",
            "afinar_alto": "afinar",
            "martillear": "martillo",
            "media_vuelta": "aleteo",
            "aletear": "aleteo",
            "vuelo": "despegue",
            "estirar_ala": "plumas",
            "acicalar_pecho": "plumas",
            "acicalar_ala": "plumas",
            "sacudirse": "plumas",
            "ladear": "trino",
            "mirar_atras": "trino",
            "frotarse": "plumas",
            "comer_fruta": "fruta",
            "limpiar_pico": "trino",
            "bostezar": "bostezo",
            "reverencia": "aleteo",
            "saludar": "aleteo",
            "bailar": "trino",
            "auriculares": "trino",
            "festejar": "trino",
            "salir_al_aire": "trino",
            "una_pata": "trino",
            "tambalear": "aleteo",
            "abanicar_cola": "plumas",
            "asentir": "trino",
            "negar": "trino",
            "guino": "trino",
            "inflarse": "plumas",
            "pasear": "trino",
            "escuchar": "trino",
            "gran_campanada": "gran_campanada",
            "desplegar": "aleteo",
            "picada": "despegue",
            "planear": "despegue",
            "contra_viento": "plumas",
            "eco": "eco",
            "sacar_pecho": "trino",
            "vigilar": "trino",
            "cosquillas": "risa",
            "adormecerse": "trino",
            "dormirse": "trino",
            "dormitar": "trino",
            "despertar": "plumas",
            "arpa": "arpa",
            "terere": "terere",
            "trueno": "trueno",
            "gota": "gota",
            "semilla": "semilla",
            "luciernaga": "trino",
            "estornudo": "estornudo",
            "afinar": "afinar",
            "coro": "coro",
            "pluma_suelta": "plumas",
            "esconderse": "trino",
            "capa": "capa",
            "crujido": "crujido",
            "roncar": "ronquido",
            "aprendiz": "aprendiz",
            "visita": "visita",
            "mudarse": "vuelo",
        }
        self.assertEqual(esperadas, vida.FAMILIA_DE_SONIDO)


class TestEspera(unittest.TestCase):

    def test_devuelve_gesto_mezclado_y_espera_entre_10_y_18(self):
        v = vida.Vida(situacion=vida.LEYENDO, azar=_azar(41))
        de_espera = set(vida._ESPERA) | {"bailar"}
        de_bolsa = set(vida._BOLSA) - set(vida.CON_SONIDO_PROPIO)
        permitidos = de_espera | de_bolsa
        hechos = []
        with mock.patch.object(v, "_siguiente_de_espera",
                               wraps=v._siguiente_de_espera) as espera, \
                mock.patch.object(v, "_siguiente_de_bolsa_grande",
                                  wraps=v._siguiente_de_bolsa_grande) as bolsa:
            for _ in range(300):
                gesto, segundos = v.esperar(0.0)
                self.assertIn(gesto, permitidos)
                self.assertTrue(10 <= segundos <= 18, segundos)
                if hechos:
                    self.assertNotEqual(hechos[-1], gesto)
                hechos.append(gesto)
        self.assertEqual(180, espera.call_count)
        self.assertEqual(120, bolsa.call_count)
        self.assertTrue(set(hechos) & de_bolsa)

    def test_en_silencio_no_hace_los_gestos_con_sonido_propio(self):
        v = vida.Vida(situacion=vida.LEYENDO, azar=_azar(44))
        hechos = [v.esperar(0.0, sonar=False)[0] for _ in range(200)]
        self.assertFalse(set(hechos) & set(vida.CON_SONIDO_PROPIO))

    def test_cuando_toca_sonar_elige_un_gesto_con_sonido_propio(self):
        v = vida.Vida(situacion=vida.LEYENDO, azar=_azar(45))
        altos = set(vida.ALTOS.values())
        bolsa = set(vida.CON_SONIDO_PROPIO)
        hechos = []
        for _ in range(30):
            gesto, segundos = v.esperar(0.0, sonar=True)
            self.assertTrue(10 <= segundos <= 18)
            self.assertTrue(gesto in altos or (
                gesto in bolsa and gesto not in vida.ALTOS))
            hechos.append(gesto)
        self.assertTrue(set(hechos) & altos)

    def test_en_sin_conexion_no_aparece_bailar(self):
        v = vida.Vida(azar=_azar(42))
        hechos = {v.esperar(0.0)[0] for _ in range(80)}
        self.assertNotIn("bailar", hechos)
        self.assertIn("mudarse", hechos)

    def test_no_devuelve_texto_ni_sonido(self):
        v = vida.Vida(azar=_azar(43))
        resultado = v.esperar(0.0)
        self.assertEqual(2, len(resultado))


class TestSueno(unittest.TestCase):

    def test_se_duerme_en_pasos_despues_de_180_segundos_sin_conexion(self):
        v = vida.Vida(azar=_azar(51))
        v.tocar(0.0, True)
        self.assertNotIn(v.esperar(179.0)[0], movimiento.DEL_SUENO)
        self.assertEqual("adormecerse", v.esperar(180.0)[0])
        self.assertEqual("adormilado", v.sueno)
        self.assertEqual("dormirse", v.esperar(200.0)[0])
        self.assertEqual("dormido", v.sueno)
        siguientes = [v.esperar(220.0 + i)[0] for i in range(9)]
        suenos = [g for g in siguientes if g in ("dormitar", "roncar")]
        self.assertEqual(["dormitar", "roncar", "dormitar"], suenos)

    def test_primer_toque_dormido_no_despierta_el_segundo_si(self):
        v = vida.Vida(azar=_azar(52))
        v.tocar(0.0, True)
        v.esperar(180.0)
        v.esperar(200.0)
        gesto, texto, familia = v.tocar(210.0, True)
        self.assertEqual("dormitar", gesto)
        self.assertIsNotNone(texto)
        self.assertIsNone(familia)
        self.assertEqual("dormido", v.sueno)
        gesto, _texto, familia = v.tocar(211.0, True)
        self.assertEqual("despertar", gesto)
        self.assertEqual("despierto", v.sueno)
        self.assertEqual("plumas", familia)

    def test_adormilado_despierta_al_tocarlo(self):
        v = vida.Vida(azar=_azar(53))
        v.tocar(0.0, True)
        v.esperar(180.0)
        gesto, _texto, _familia = v.tocar(190.0, True)
        self.assertEqual("despertar", gesto)
        self.assertEqual("despierto", v.sueno)

    def test_conectar_un_directo_despierta_y_los_cambios_devuelven_su_gesto(self):
        v = vida.Vida(azar=_azar(54))
        v.tocar(0.0, True)
        v.esperar(180.0)
        v.esperar(200.0)
        self.assertEqual("despertar", v.cambiar_situacion(vida.LEYENDO, 210.0))
        v.cambiar_situacion(vida.SIN_CONEXION, 220.0)
        self.assertEqual("cantar_alto",
                         v.cambiar_situacion(vida.LEYENDO, 230.0))
        self.assertEqual("salir_al_aire",
                         v.cambiar_situacion(vida.AL_AIRE, 240.0))
        self.assertIsNone(v.cambiar_situacion(vida.EN_PAUSA, 250.0))

    def test_solo_se_duerme_sin_conexion_y_con_movimiento_todo(self):
        for situacion in (vida.LEYENDO, vida.EN_PAUSA, vida.AL_AIRE):
            with self.subTest(situacion=situacion):
                v = vida.Vida(situacion=situacion, azar=_azar(55))
                for i in range(50):
                    gesto, _segundos = v.esperar(1000.0 + i * 40)
                    self.assertNotIn(gesto, movimiento.DEL_SUENO)
                self.assertEqual("despierto", v.sueno)
        v = vida.Vida(movimiento=vida.AL_TOCAR, azar=_azar(56))
        for i in range(20):
            self.assertIsNone(v.esperar(200.0 + i * 40)[0])
        self.assertEqual("despierto", v.sueno)

    def test_el_toque_reinicia_la_cuenta(self):
        v = vida.Vida(azar=_azar(57))
        v.tocar(0.0, True)
        v.tocar(170.0, True)
        self.assertNotIn(v.esperar(349.0)[0], movimiento.DEL_SUENO)
        self.assertEqual("adormecerse", v.esperar(350.0)[0])


class TestMovimiento(unittest.TestCase):

    def test_con_ninguno_no_hay_gesto_pero_si_texto_y_familia(self):
        v = vida.Vida(movimiento=vida.NINGUNO, azar=_azar(61))
        gesto, texto, familia = v.tocar(0.0, True)
        self.assertIsNone(gesto)
        self.assertIsNotNone(texto)
        self.assertIsNotNone(familia)

    def test_con_al_tocar_o_ninguno_no_hay_gestos_de_espera_cambio_ni_festejo(self):
        for modo in (vida.AL_TOCAR, vida.NINGUNO):
            with self.subTest(modo=modo):
                v = vida.Vida(movimiento=modo, azar=_azar(62))
                self.assertIsNone(v.esperar(0.0)[0])
                self.assertIsNone(v.cambiar_situacion(vida.LEYENDO, 1.0))
                v.cambiar_situacion(vida.SIN_CONEXION, 2.0)
                self.assertIsNone(v.cambiar_situacion(vida.LEYENDO, 3.0))
                self.assertIsNone(v.cambiar_situacion(vida.AL_AIRE, 4.0))
                self.assertIsNone(v.festejar(5.0))
                gesto, _texto, familia = v.tocar(6.0, True)
                if modo == vida.AL_TOCAR:
                    self.assertIsNotNone(gesto)
                else:
                    self.assertIsNone(gesto)
                self.assertIsNotNone(familia)

    def test_base_devuelve_la_postura_correspondiente(self):
        v = vida.Vida(azar=_azar(63))
        for situacion in (vida.SIN_CONEXION, vida.EN_PAUSA,
                          vida.LEYENDO, vida.AL_AIRE):
            with self.subTest(situacion=situacion):
                v.cambiar_situacion(situacion, 1.0)
                self.assertEqual(estados.BASES[situacion], v.base())
        v.cambiar_situacion(vida.SIN_CONEXION, 2.0)
        v.tocar(3.0, True)
        v.esperar(183.0)
        self.assertEqual(movimiento.ADORMILADO, v.base())
        v.esperar(204.0)
        self.assertEqual(movimiento.DORMIDO, v.base())


class TestFestejar(unittest.TestCase):

    def test_gran_campanada_una_cada_8_segundos(self):
        v = vida.Vida(azar=_azar(71))
        self.assertEqual("gran_campanada_alto", v.festejar(10.0))
        self.assertIsNone(v.festejar(17.9))
        self.assertEqual("gran_campanada_alto", v.festejar(18.0))

    def test_dormido_no_festeja(self):
        v = vida.Vida(azar=_azar(72))
        v.tocar(0.0, True)
        v.esperar(180.0)
        v.esperar(200.0)
        self.assertIsNone(v.festejar(210.0))


class TestLargos(unittest.TestCase):

    def test_los_largos_son_los_seis_del_material(self):
        self.assertEqual(
            ("aprendiz", "visita", "mudarse", "arpa", "terere", "trueno"),
            vida.LARGOS)

    def test_durante_un_largo_responde_la_situacion_sin_sonido_ni_cosquillas(self):
        v = vida.Vida(situacion=vida.LEYENDO, azar=_azar(81))
        frases = set(textos.FRASES_DE_SITUACION[vida.LEYENDO])
        for i in range(5):
            gesto, texto, familia = v.tocar(i * 0.1, True, "arpa")
            self.assertIsNone(gesto)
            self.assertIsNone(familia)
            self.assertIn(texto, frases)
        gesto, _texto, familia = v.tocar(1.0, True)
        self.assertNotEqual("cosquillas", gesto)
        self.assertIsNotNone(familia)

    def test_un_largo_frena_el_cambio_de_situacion_y_el_festejo(self):
        v = vida.Vida(azar=_azar(82))
        self.assertIsNone(v.cambiar_situacion(vida.LEYENDO, 10.0, "arpa"))
        self.assertEqual(vida.LEYENDO, v.situacion)
        self.assertEqual(estados.BASES[vida.LEYENDO], v.base())
        self.assertIsNone(v.festejar(20.0, "mudarse"))
        self.assertIsNone(v.festejar(20.0, "visita"))
        self.assertEqual("gran_campanada_alto", v.festejar(20.0))
        otra = vida.Vida(azar=_azar(83))
        self.assertEqual("cantar_alto",
                         otra.cambiar_situacion(vida.LEYENDO, 1.0))


class TestTextos(unittest.TestCase):

    def test_de_noche_ningun_texto_nombra_el_sol_y_de_dia_ninguno_la_luna(self):
        prohibido = {
            momento.DIA: re.compile(r"\bluna\b", re.IGNORECASE),
            momento.NOCHE: re.compile(r"\bsol\b", re.IGNORECASE),
        }
        for m in (momento.DIA, momento.NOCHE):
            for gesto, frases in textos.TEXTOS.items():
                for i in range(len(frases)):
                    with self.subTest(momento=m, gesto=gesto, indice=i):
                        texto = textos.texto_de_gesto(gesto, _Elige(i), m)
                        self.assertNotRegex(texto, prohibido[m])
            for situacion, frases in textos.FRASES_DE_SITUACION.items():
                for i in range(len(frases)):
                    with self.subTest(momento=m, situacion=situacion, indice=i):
                        texto = textos.texto_de_situacion(
                            situacion, _Elige(i), m)
                        self.assertNotRegex(texto, prohibido[m])

    def test_las_frases_de_noche_que_mencionaban_el_sol_dicen_la_luna(self):
        self.assertEqual(
            "La gran campanada de Guy enciende la luna. Caen hojas de los árboles.",
            textos.texto_de_gesto("gran_campanada", _Elige(1), momento.NOCHE))
        self.assertEqual(
            "Guy abre las alas muy despacio, hasta tapar la luna.",
            textos.texto_de_gesto("desplegar", _Elige(1), momento.NOCHE))
        self.assertEqual(
            "Guy tiene la luna a la espalda: el directo está al aire.",
            textos.texto_de_situacion("al_aire", _Elige(0), momento.NOCHE))
        self.assertEqual(
            "Las nubes tapan la luna y truena a lo lejos. Guy se encoge de un "
            "salto y después saca pecho.",
            textos.texto_de_gesto("trueno", _Elige(0), momento.NOCHE))

    def test_los_textos_cubren_todos_los_gestos_y_las_situaciones(self):
        sin_texto = {"adormecerse", "dormirse", "festejar", "salir_al_aire"}
        self.assertEqual(set(movimiento.GESTOS) - sin_texto,
                         set(textos.TEXTOS))
        for gesto in set(movimiento.GESTOS) - sin_texto:
            self.assertEqual(2, len(textos.TEXTOS[gesto]))
            for semilla in range(2):
                texto = textos.texto_de_gesto(gesto, _azar(semilla))
                self.assertIn(texto, textos.TEXTOS[gesto])
        for situacion in (vida.SIN_CONEXION, vida.LEYENDO,
                          vida.EN_PAUSA, vida.AL_AIRE):
            frases = textos.FRASES_DE_SITUACION[situacion]
            self.assertGreaterEqual(len(frases), 2)
            for semilla in range(2):
                self.assertIn(
                    textos.texto_de_situacion(situacion, _azar(semilla)),
                    frases)


if __name__ == "__main__":
    unittest.main()
