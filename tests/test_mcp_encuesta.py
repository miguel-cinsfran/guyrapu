# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP de la encuesta en vivo."""

import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import paths
from guyrapu.interaction import encuestas_guardadas
from guyrapu.interaction.evento import desde_entrante
from guyrapu.mcp import atender
from guyrapu.mcp import herramientas
from guyrapu.ui import encuesta_en_vivo
from tests.rutas_temporales import redirigir_rutas

SIN_SESION = (
    "Conecta un directo o empieza un ensayo para iniciar una encuesta.")


def _datos(pregunta="¿Qué pizza?", **cambios):
    datos = {
        "pregunta": pregunta,
        "nombre": pregunta,
        "opciones": ["muzzarella", "napolitana"],
        "segundos": 120,
        "destino": "chat",
        "estilo": "clasico",
        "avisar": True,
    }
    datos.update(cambios)
    return datos


def _evento(texto, autor="Ana", autor_id="A"):
    return desde_entrante(autor, texto, "texto", "", autor_id, "", "youtube")


class _Timer:
    """Temporizador doble: no crea ventanas ni dispara solo."""

    def __init__(self, _frame, _manejador):
        self.ms = None
        self.activo = False

    def Start(self, ms):
        self.ms = ms
        self.activo = True

    def Stop(self):
        self.activo = False


class _Acceso:
    """El acceso que `gui_mcp` ata a las funciones reales de la encuesta."""

    def __init__(self, frame):
        self._frame = frame

    def abierta(self):
        return encuesta_en_vivo.abierta(self._frame)

    def estado(self):
        return encuesta_en_vivo.frase_estado(self._frame)

    def motivo(self):
        return encuesta_en_vivo.motivo_para_no_iniciar(self._frame)

    def iniciar(self, datos):
        encuesta_en_vivo.iniciar(self._frame, datos)

    def cerrar(self):
        return encuesta_en_vivo.cerrar(self._frame)


class Base(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.anuncios = []
        self.enviados = []
        parches = (
            mock.patch.object(encuesta_en_vivo, "_temporizador", _Timer),
            mock.patch.object(
                encuesta_en_vivo, "_avisar",
                side_effect=lambda texto, sonido: self.anuncios.append(
                    (texto, sonido))),
            mock.patch.object(encuesta_en_vivo, "_capa", return_value=mock.Mock()),
            mock.patch.object(
                encuesta_en_vivo, "_enviar_chat",
                side_effect=lambda frame, texto: self.enviados.append(texto)
                or True),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.frame = types.SimpleNamespace(
            _conectado=True, sesion=object(), Bind=mock.Mock())

    def _guardar(self, encuestas):
        encuestas_guardadas.guardar(paths.encuestas(), encuestas)

    def _atender(self, herramienta, argumentos, frame=None, solo=False):
        frame = self.frame if frame is None else frame

        def no_avisar(*_args, **_kwargs):
            raise AssertionError("el MCP no debe avisar por su cuenta")

        contexto = {
            "encuesta": lambda: _Acceso(frame),
            "avisar": no_avisar,
        }
        return atender.atender(
            {"tool": herramienta, "arguments": argumentos}, contexto,
            solo_mirar=lambda: solo)


class TestRegistro(unittest.TestCase):

    def test_van_en_el_hilo_de_la_interfaz_y_son_de_lectura_y_cambio(self):
        for nombre, lectura in (("poll_live_get", True),
                                ("poll_live_set", False)):
            with self.subTest(herramienta=nombre):
                entrada = herramientas.buscar(nombre)
                self.assertIsNotNone(entrada)
                self.assertIs(entrada["lectura"], lectura)
                self.assertEqual(
                    entrada["hilo"], herramientas.HILO_INTERFAZ)
                self.assertIn(nombre, atender.ATENDER)
        self.assertIs(herramientas.anotaciones(
            herramientas.buscar("poll_live_set"))["destructiveHint"], False)

    def test_la_descripcion_de_set_avisa_que_publica_en_el_chat(self):
        descripcion = herramientas.buscar(
            "poll_live_set")["description"].lower()
        self.assertIn("chat", descripcion)
        self.assertIn("destination", descripcion)


class TestGet(Base):

    def test_p1_sin_encuesta_abierta_lo_dice(self):
        respuesta = self._atender("poll_live_get", {})
        self.assertIs(respuesta["ok"], True)
        self.assertIn("No poll is open", respuesta["parts"][0]["text"])

    def test_p1_con_abierta_da_votos_y_tiempo_sin_cambiar_nada(self):
        self._guardar([_datos("¿Qué pizza?")])
        self._atender(
            "poll_live_set", {"action": "start", "name": "¿Qué pizza?"})
        encuesta_en_vivo.votar(self.frame, _evento("!1"))
        self.anuncios.clear()
        respuesta = self._atender("poll_live_get", {})
        self.assertIs(respuesta["ok"], True)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("¿Qué pizza?", texto)
        self.assertIn("1, muzzarella: 1 voto.", texto)
        self.assertIn("Quedan", texto)
        self.assertIn("segundos.", texto)
        self.assertTrue(encuesta_en_vivo.abierta(self.frame))
        self.assertEqual(self.anuncios, [])


class TestSet(Base):

    def test_p2_start_abre_la_guardada_por_su_pregunta_sin_espacios(self):
        self._guardar([_datos("¿Qué bebida?"), _datos("¿Qué pizza?")])
        respuesta = self._atender(
            "poll_live_set", {"action": "start", "name": "  ¿Qué pizza?  "})
        self.assertIs(respuesta["ok"], True)
        self.assertIn("¿Qué pizza?", respuesta["parts"][0]["text"])
        self.assertEqual(
            self.anuncios, [("Encuesta abierta: ¿Qué pizza?", "listo")])
        self.assertTrue(encuesta_en_vivo.abierta(self.frame))

    def test_p2_y_p7_close_devuelve_el_resumen_final_con_los_votos(self):
        self._guardar([_datos("¿Qué pizza?")])
        self._atender(
            "poll_live_set", {"action": "start", "name": "¿Qué pizza?"})
        encuesta_en_vivo.votar(self.frame, _evento("!1"))
        encuesta_en_vivo.votar(self.frame, _evento("!2", "Beto", "B"))
        self.anuncios.clear()
        respuesta = self._atender(
            "poll_live_set", {"action": "close"})
        self.assertIs(respuesta["ok"], True)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("1, muzzarella: 1 voto.", texto)
        self.assertIn("2, napolitana: 1 voto.", texto)
        self.assertIn("Total: 2 votos.", texto)
        self.assertIn("Cerrada.", texto)
        self.assertEqual(self.anuncios, [(texto, "listo")])
        self.assertFalse(encuesta_en_vivo.abierta(self.frame))

    def test_p7_close_sin_abierta_lo_dice_y_no_es_error(self):
        respuesta = self._atender(
            "poll_live_set", {"action": "close"})
        self.assertIs(respuesta["ok"], True)
        self.assertIn("No poll is open", respuesta["parts"][0]["text"])
        self.assertEqual(self.anuncios, [])

    def test_p3_start_con_otra_abierta_se_niega_y_dice_cual(self):
        self._guardar([_datos("¿Vieja?"), _datos("¿Nueva?")])
        self._atender(
            "poll_live_set", {"action": "start", "name": "¿Vieja?"})
        self.anuncios.clear()
        respuesta = self._atender(
            "poll_live_set", {"action": "start", "name": "¿Nueva?"})
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("¿Vieja?", texto)
        self.assertIn("Close it before", texto)
        self.assertIn("¿Vieja?", encuesta_en_vivo.frase_estado(self.frame))
        self.assertEqual(self.anuncios, [])

    def test_p4_start_sin_directo_ni_ensayo_se_niega_con_el_motivo(self):
        self.frame._conectado = False
        self._guardar([_datos("¿Qué pizza?")])
        respuesta = self._atender(
            "poll_live_set", {"action": "start", "name": "¿Qué pizza?"})
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], SIN_SESION)
        self.assertFalse(encuesta_en_vivo.abierta(self.frame))
        self.assertEqual(self.anuncios, [])

    def test_p5_solo_mirar_get_anda_y_set_no(self):
        self._guardar([_datos("¿Qué pizza?")])
        self._atender(
            "poll_live_set", {"action": "start", "name": "¿Qué pizza?"})
        lectura = self._atender("poll_live_get", {}, solo=True)
        self.assertIs(lectura["ok"], True)
        self.assertIn("¿Qué pizza?", lectura["parts"][0]["text"])
        cierre = self._atender(
            "poll_live_set", {"action": "close"}, solo=True)
        self.assertIs(cierre["ok"], False)
        self.assertEqual(cierre["parts"][0]["text"], atender.SOLO_MIRAR)
        self.assertTrue(encuesta_en_vivo.abierta(self.frame))

    def test_start_sin_nombre_se_rechaza(self):
        self._guardar([_datos("¿Qué pizza?")])
        for argumentos in ({"action": "start"},
                           {"action": "start", "name": "   "}):
            with self.subTest(argumentos=argumentos):
                respuesta = self._atender(
                    "poll_live_set", argumentos)
                self.assertIs(respuesta["ok"], False)
                self.assertIn("saved poll", respuesta["parts"][0]["text"])
                self.assertFalse(encuesta_en_vivo.abierta(self.frame))

    def test_start_si_no_esta_dice_cuales_hay(self):
        self._guardar([_datos("Uno"), _datos("Dos")])
        respuesta = self._atender(
            "poll_live_set", {"action": "start", "name": "Tres"})
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("Uno", texto)
        self.assertIn("Dos", texto)
        self.assertFalse(encuesta_en_vivo.abierta(self.frame))

    def test_start_con_dos_preguntas_iguales_usa_la_primera(self):
        self._guardar([
            _datos("¿Qué?", opciones=["primera", "otra"]),
            _datos("¿Qué?", opciones=["segunda", "otra"]),
        ])
        respuesta = self._atender(
            "poll_live_set", {"action": "start", "name": "¿Qué?"})
        self.assertIs(respuesta["ok"], True)
        estado = encuesta_en_vivo.frase_estado(self.frame)
        self.assertIn("primera", estado)
        self.assertNotIn("segunda", estado)


if __name__ == "__main__":
    unittest.main()
