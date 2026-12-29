# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP de la música, con un control de mentira."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.mcp import atender
from guyrapu.mcp import herramientas
from guyrapu.music.modelo import EstadoMusica, Tema
from guyrapu.music.transporte import nuevo_volumen
from tests.rutas_temporales import redirigir_rutas


class ControlFalso:
    def __init__(self, estado=None):
        self.estado_actual = estado
        self.llamadas = []
        self.incluir = True

    def estado(self):
        return self.estado_actual

    def incluir_artista(self):
        return self.incluir

    def reproducir_o_pausar(self):
        self.llamadas.append("reproducir_o_pausar")

    def siguiente(self):
        self.llamadas.append("siguiente")

    def anterior(self):
        self.llamadas.append("anterior")

    def detener(self):
        self.llamadas.append("detener")

    def cambiar_volumen(self, paso):
        self.llamadas.append(("cambiar_volumen", paso))


def _cola(cantidad):
    return tuple(
        Tema(f"C:/musica/{numero}.mp3", f"Tema {numero}", artista="Ana")
        for numero in range(1, cantidad + 1))


def _estado(cola=None, posicion=0, pausado=False, terminado=False,
            volumen=60, aleatorio=True, repetir="todo"):
    return EstadoMusica(
        tuple(cola if cola is not None else _cola(3)), posicion, pausado,
        terminado, volumen, aleatorio, repetir)


def _contexto(control, **config):
    base = {
        "musica_volumen": 50,
        "musica_carpeta": "C:/musica",
        "musica_aleatorio": False,
        "musica_repetir": "no",
    }
    base.update(config)

    def no_avisar(*_args, **_kwargs):
        raise AssertionError("no debía anunciar por su cuenta")

    return {
        "musica": lambda: control,
        "config": lambda: base,
        "avisar": no_avisar,
    }


def _atender(herramienta, argumentos, contexto, solo=False):
    return atender.atender(
        {"tool": herramienta, "arguments": argumentos}, contexto,
        solo_mirar=lambda: solo)


class Base(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def _get(self, control, **config):
        respuesta = _atender(
            "music_get", {}, _contexto(control, **config))
        self.assertIs(respuesta["ok"], True)
        return respuesta["parts"][0]["text"]

    def _set(self, control, argumentos, **config):
        return _atender(
            "music_set", argumentos, _contexto(control, **config))


class TestRegistro(unittest.TestCase):

    def test_van_en_el_hilo_de_la_interfaz_y_con_su_lectura(self):
        for nombre, lectura in (("music_get", True), ("music_set", False)):
            with self.subTest(herramienta=nombre):
                entrada = herramientas.buscar(nombre)
                self.assertIsNotNone(entrada)
                self.assertIs(entrada["lectura"], lectura)
                self.assertEqual(
                    entrada["hilo"], herramientas.HILO_INTERFAZ)
                self.assertIn(nombre, atender.ATENDER)

    def test_p11_las_descripciones_juntas_no_pasan_de_1200(self):
        total = sum(
            len(herramientas.buscar(nombre)["description"])
            for nombre in ("music_get", "music_set"))
        self.assertLessEqual(total, 1200)

    def test_nuevo_volumen_deja_el_valor_pedido_partiendo_de_50(self):
        for pedido in (0, 37, 100):
            with self.subTest(pedido=pedido):
                self.assertEqual(nuevo_volumen(50, pedido - 50), pedido)


class TestGet(Base):

    def test_p2_dice_lo_que_suena_la_posicion_y_las_proximas(self):
        control = ControlFalso(_estado(
            cola=_cola(15), posicion=2, volumen=60, aleatorio=True,
            repetir="todo"))
        texto = self._get(control)
        self.assertIn("Tema 3, de Ana", texto)
        self.assertIn("3 of 15", texto)
        self.assertIn("Paused: no", texto)
        self.assertIn("Volume: 60%", texto)
        self.assertIn("Shuffle: yes", texto)
        self.assertIn("Repeat: whole queue", texto)
        self.assertIn("10 of 12", texto)
        self.assertIn("Tema 4", texto)
        self.assertIn("Tema 13", texto)
        self.assertNotIn("Tema 14", texto)
        self.assertNotIn("Tema 15", texto)

    def test_p2_dice_la_pausa_el_orden_y_la_repeticion(self):
        control = ControlFalso(_estado(
            cola=_cola(3), posicion=1, pausado=True, volumen=20,
            aleatorio=False, repetir="tema"))
        texto = self._get(control)
        self.assertIn("Paused: yes", texto)
        self.assertIn("Volume: 20%", texto)
        self.assertIn("Shuffle: no", texto)
        self.assertIn("Repeat: one song", texto)

        self.assertIn("2 of 3", texto)

    def test_p2_sin_musica_lo_dice_y_dice_como_empezar(self):
        control = ControlFalso(None)
        texto = self._get(control, musica_volumen=35)
        self.assertIn("Nothing is playing", texto)
        self.assertIn("music_set", texto)
        self.assertIn("play", texto)
        self.assertIn("folder chosen by the user", texto)
        self.assertIn("Volume: 35%", texto)


class TestSet(Base):

    def test_p3_play_sin_musica_pide_empezar_la_carpeta(self):
        control = ControlFalso(None)
        respuesta = self._set(control, {"action": "play"})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(control.llamadas, ["reproducir_o_pausar"])
        texto = respuesta["parts"][0]["text"]
        self.assertIn("requested", texto)
        self.assertIn("music_get", texto)
        self.assertNotIn("playing now", texto)

    def test_p3_cada_accion_usa_el_metodo_del_menu(self):
        casos = (
            ("next", _estado(), "siguiente"),
            ("previous", _estado(), "anterior"),
            ("stop", _estado(), "detener"),
        )
        for accion, estado, metodo in casos:
            with self.subTest(accion=accion):
                control = ControlFalso(estado)
                respuesta = self._set(control, {"action": accion})
                self.assertIs(respuesta["ok"], True)
                self.assertEqual(control.llamadas, [metodo])

    def test_p3_play_en_pausa_reanuda_y_pause_pausa(self):
        control = ControlFalso(_estado(pausado=True))
        respuesta = self._set(control, {"action": "play"})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(control.llamadas, ["reproducir_o_pausar"])
        control = ControlFalso(_estado(pausado=False))
        respuesta = self._set(control, {"action": "pause"})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(control.llamadas, ["reproducir_o_pausar"])

    def test_p3_play_sonando_y_pause_en_pausa_no_alternan(self):
        control = ControlFalso(_estado(pausado=False))
        respuesta = self._set(control, {"action": "play"})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(control.llamadas, [])
        self.assertIn("already playing", respuesta["parts"][0]["text"])
        control = ControlFalso(_estado(pausado=True))
        respuesta = self._set(control, {"action": "pause"})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(control.llamadas, [])
        self.assertIn("already paused", respuesta["parts"][0]["text"])

    def test_p3_sin_carpeta_play_es_error_y_dice_donde_elegir(self):
        control = ControlFalso(None)
        respuesta = self._set(
            control, {"action": "play"}, musica_carpeta="")
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("Preferences", texto)
        self.assertIn("Music", texto)
        self.assertEqual(control.llamadas, [])

    def test_p3_volumen_fija_el_valor_y_el_mismo_no_hace_nada(self):
        control = ControlFalso(None)
        respuesta = self._set(control, {"volume_percent": 37})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(control.llamadas, [("cambiar_volumen", -13)])
        self.assertIn("37", respuesta["parts"][0]["text"])
        control = ControlFalso(None)
        respuesta = self._set(control, {"volume_percent": 50})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(control.llamadas, [])
        self.assertIn("already", respuesta["parts"][0]["text"])

    def test_p3_el_paso_parte_del_volumen_guardado_como_el_menu(self):
        control = ControlFalso(_estado(volumen=60))
        self._set(control, {"volume_percent": 70}, musica_volumen=50)
        self.assertEqual(control.llamadas, [("cambiar_volumen", 20)])

    def test_p3_con_volumen_y_accion_primero_el_volumen(self):
        control = ControlFalso(None)
        respuesta = self._set(
            control, {"volume_percent": 37, "action": "next"})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(
            control.llamadas, [("cambiar_volumen", -13), "siguiente"])

    def test_p4_sin_campos_es_error_y_dice_que_se_puede_pedir(self):
        control = ControlFalso(None)
        respuesta = self._set(control, {})
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        for palabra in ("action", "volume_percent", "play", "stop"):
            self.assertIn(palabra, texto)
        self.assertEqual(control.llamadas, [])

    def test_p6_con_solo_mirar_se_rechaza(self):
        control = ControlFalso(None)
        respuesta = _atender(
            "music_set", {"action": "play"},
            _contexto(control), solo=True)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], atender.SOLO_MIRAR)
        self.assertEqual(control.llamadas, [])


if __name__ == "__main__":
    unittest.main()
