# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la decisión y la ejecución de un pedido ya recibido."""

import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import rutas_mcp
from guyrapu.mcp import atender as modulo
from guyrapu.mcp import herramientas
from tests.rutas_temporales import redirigir_rutas

MANUAL = (
    "# Guyrapu\n"
    "\n"
    "## Uso\n"
    "Texto de uso.\n"
    "Segunda línea.\n"
    "Tercera línea.\n"
    "## Preguntas\n"
    "Texto de preguntas.\n"
)

CONTEXTO = {"version": "1.2.3", "idioma": "es"}


def _pedido(herramienta, argumentos=None):
    return {"tool": herramienta, "arguments": argumentos or {}}


class TestAtender(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        ruta = Path(self._tmp.name) / "docs" / "es"
        ruta.mkdir(parents=True)
        (ruta / "MANUAL.md").write_text(MANUAL, encoding="utf-8")
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def _atender(self, pedido, solo=False, plazo=None, registro=None):
        return modulo.atender(
            pedido, CONTEXTO, solo_mirar=lambda: solo, plazo=plazo,
            registro_herramientas=registro or herramientas.REGISTRO)

    def test_status_get_dice_version_idioma_y_si_solo_mira(self):
        respuesta = self._atender(_pedido("status_get"))
        texto = respuesta["parts"][0]["text"]
        self.assertIs(respuesta["ok"], True)
        self.assertIn("Version: 1.2.3", texto)
        self.assertIn("Interface language: es", texto)
        self.assertIn("AI may only look: no", texto)

    def test_status_get_dice_cuando_solo_mira(self):
        texto = self._atender(_pedido("status_get"), solo=True)["parts"][0]["text"]
        self.assertIn("AI may only look: yes", texto)

    def test_p1_status_get_suma_el_estado_de_la_sesion_tras_session(self):
        contexto = {**CONTEXTO, "estado_sesion": lambda: ["Desconectado",
                                                          "Mensajes en cola: 0"]}
        respuesta = modulo.atender(
            _pedido("status_get"), contexto, solo_mirar=lambda: False)
        texto = respuesta["parts"][0]["text"]
        self.assertTrue(texto.startswith(
            "Version: 1.2.3\nInterface language: es\n"
            "AI may only look: no"))
        self.assertIn(
            "\nSession:\nDesconectado\nMensajes en cola: 0", texto)

    def test_p1_status_get_sigue_andando_sin_estado_de_sesion(self):
        def revienta():
            raise RuntimeError("falla")

        for contexto in (CONTEXTO, {**CONTEXTO, "estado_sesion": revienta}):
            with self.subTest(contexto=contexto):
                respuesta = modulo.atender(
                    _pedido("status_get"), contexto,
                    solo_mirar=lambda: False)
                self.assertIs(respuesta["ok"], True)
                texto = respuesta["parts"][0]["text"]
                self.assertNotIn("Session:", texto)
                self.assertEqual(
                    texto,
                    "Version: 1.2.3\nInterface language: es\n"
                    "AI may only look: no")

    def test_guide_get_sin_seccion_lista_las_secciones(self):
        respuesta = self._atender(_pedido("guide_get"))
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(respuesta["parts"][0]["text"], "Uso\nPreguntas")

    def test_guide_get_con_seccion_da_esa_seccion(self):
        respuesta = self._atender(
            _pedido("guide_get", {"section": "Uso"}))
        texto = respuesta["parts"][0]["text"]
        self.assertIn("Texto de uso.", texto)
        self.assertNotIn("Texto de preguntas.", texto)
        self.assertIn("(Lines 1 to 4 of 4.)", texto)

    def test_guide_get_con_from_sigue_desde_esa_linea(self):
        respuesta = self._atender(
            _pedido("guide_get", {"section": "Uso", "from": 3}))
        texto = respuesta["parts"][0]["text"]
        self.assertNotIn("(Lines 1", texto)
        self.assertIn("(Lines 3 to 4 of 4.)", texto)

    def test_una_seccion_que_no_existe_es_error_con_la_lista(self):
        respuesta = self._atender(
            _pedido("guide_get", {"section": "No existe"}))
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("There is no section named No existe.", texto)
        self.assertIn("Uso", texto)
        self.assertIn("Preguntas", texto)

    def test_una_herramienta_desconocida_se_rechaza_y_dice_como_seguir(self):
        respuesta = self._atender(_pedido("no_existe_get"))
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("no_existe_get", texto)
        self.assertIn("list of tools again", texto)

    def test_un_argumento_que_el_esquema_no_acepta_nombra_los_aceptados(self):
        respuesta = self._atender(_pedido("status_get", {"sobra": 1}))
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("sobra", texto)
        self.assertIn("does not take arguments", texto)
        respuesta = self._atender(
            _pedido("guide_get", {"section": "Uso", "sobra": 1}))
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("sobra", texto)
        self.assertIn("section", texto)
        self.assertIn("from", texto)

    def test_un_argumento_del_tipo_equivocado_se_rechaza(self):
        respuesta = self._atender(_pedido("guide_get", {"from": "tres"}))
        self.assertIs(respuesta["ok"], False)
        self.assertIn("from", respuesta["parts"][0]["text"])

    def test_from_menor_que_uno_se_rechaza(self):
        respuesta = self._atender(_pedido("guide_get", {"from": 0}))
        self.assertIs(respuesta["ok"], False)
        self.assertIn("from", respuesta["parts"][0]["text"])

    def test_p1_el_nombre_del_cliente_llega_al_contexto_del_manejador(self):
        vistos = []

        def espia(argumentos, contexto):
            vistos.append(contexto.get("client"))
            return [{"text": "ok"}]

        registro = ({
            "name": "fake_get",
            "description": "prueba",
            "input_schema": {
                "type": "object", "properties": {},
                "additionalProperties": False,
            },
            "lectura": True,
        },)
        with mock.patch.dict(modulo.ATENDER, {"fake_get": espia}):
            self._atender(
                {"tool": "fake_get", "arguments": {},
                 "client": "claude-code"}, registro=registro)
            self._atender(_pedido("fake_get"), registro=registro)
        self.assertEqual(vistos, ["claude-code", None])

    def test_solo_mirar_rechaza_una_herramienta_de_escritura(self):
        registro = ({
            "name": "variable_set",
            "description": "escribe",
            "input_schema": {
                "type": "object", "properties": {},
                "additionalProperties": False,
            },
            "lectura": False,
        },)
        respuesta = self._atender(
            _pedido("variable_set"), solo=True, registro=registro)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], modulo.SOLO_MIRAR)
        log = rutas_mcp.registro().read_text(encoding="utf-8")
        self.assertIn("variable_set", log)
        self.assertIn("refused: Guyrapu lets the AI only look", log)

    def test_un_booleano_del_esquema_se_valida(self):
        registro = ({
            "name": "variable_set",
            "description": "escribe",
            "input_schema": {
                "type": "object",
                "properties": {
                    "activo": {"type": "boolean", "description": "algo"}
                },
                "additionalProperties": False,
            },
            "lectura": True,
        },)

        def escribe(argumentos, contexto):
            return [{"text": str(argumentos["activo"])}]

        with mock.patch.dict(modulo.ATENDER, {"variable_set": escribe}):
            respuesta = self._atender(
                _pedido("variable_set", {"activo": True}), registro=registro)
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(respuesta["parts"][0]["text"], "True")
        respuesta = self._atender(
            _pedido("variable_set", {"activo": 1}), registro=registro)
        self.assertIs(respuesta["ok"], False)
        self.assertIn("activo", respuesta["parts"][0]["text"])

    def test_solo_mirar_rechaza_obs_profile_set(self):
        respuesta = self._atender(
            _pedido("obs_profile_set", {"fps": 60}), solo=True)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], modulo.SOLO_MIRAR)
    def test_solo_mirar_rechaza_las_dos_herramientas_de_escena(self):
        for nombre in ("scene_source_set", "scene_undo"):
            with self.subTest(herramienta=nombre):
                respuesta = self._atender(_pedido(nombre), solo=True)
                self.assertIs(respuesta["ok"], False)
                self.assertEqual(
                    respuesta["parts"][0]["text"], modulo.SOLO_MIRAR)

    def test_sin_solo_mirar_la_de_escritura_no_se_rechaza_por_eso(self):
        registro = ({
            "name": "variable_set",
            "description": "escribe",
            "input_schema": {
                "type": "object", "properties": {},
                "additionalProperties": False,
            },
            "lectura": False,
        },)
        respuesta = self._atender(
            _pedido("variable_set"), solo=False, registro=registro)
        self.assertNotEqual(respuesta["parts"][0]["text"], modulo.SOLO_MIRAR)

    def test_un_pedido_vencido_no_se_ejecuta(self):
        ejecutada = []

        def espia(argumentos, contexto):
            ejecutada.append(True)
            return [{"text": "no"}]

        registro = ({
            "name": "fake_get",
            "description": "prueba",
            "input_schema": {
                "type": "object", "properties": {},
                "additionalProperties": False,
            },
            "lectura": True,
        },)
        with mock.patch.dict(modulo.ATENDER, {"fake_get": espia}):
            respuesta = self._atender(
                _pedido("fake_get"), plazo=time.monotonic() - 1,
                registro=registro)
        self.assertEqual([], ejecutada)
        self.assertEqual(respuesta["parts"][0]["text"], modulo.VENCIDO)
        self.assertIs(respuesta["ok"], False)

    def test_una_excepcion_se_convierte_en_rechazo_con_su_primera_linea(self):
        def revienta(argumentos, contexto):
            raise RuntimeError("boom\nsegunda línea")

        registro = ({
            "name": "boom_get",
            "description": "prueba",
            "input_schema": {
                "type": "object", "properties": {},
                "additionalProperties": False,
            },
            "lectura": True,
        },)
        with mock.patch.dict(modulo.ATENDER, {"boom_get": revienta}):
            respuesta = self._atender(_pedido("boom_get"), registro=registro)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], "boom")

    def test_el_registro_no_guarda_argumentos_ni_respuesta(self):
        secreto = "clave-secreta-123"

        def ecos(argumentos, contexto):
            return [{"text": secreto}]

        registro = ({
            "name": "echo_get",
            "description": "prueba",
            "input_schema": {
                "type": "object",
                "properties": {
                    "secreto": {"type": "string", "description": "algo"}
                },
                "additionalProperties": False,
            },
            "lectura": True,
        },)
        with mock.patch.dict(modulo.ATENDER, {"echo_get": ecos}):
            self._atender(_pedido("echo_get", {"secreto": secreto}),
                          registro=registro)
        linea = rutas_mcp.registro().read_text(encoding="utf-8")
        self.assertNotIn(secreto, linea)
        self.assertRegex(
            linea,
            r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\techo_get\tdone\n$")

    def test_minutes_del_informe_fuera_de_rango_se_rechaza(self):
        for valor in (0, 31):
            with self.subTest(valor=valor):
                respuesta = self._atender(
                    _pedido("problem_report_get", {"minutes": valor}))
                self.assertIs(respuesta["ok"], False)
                self.assertIn("minutes", respuesta["parts"][0]["text"])

    def test_around_del_informe_desconocido_se_rechaza(self):
        respuesta = self._atender(
            _pedido("problem_report_get", {"around": "ayer"}))
        self.assertIs(respuesta["ok"], False)
        self.assertIn("around", respuesta["parts"][0]["text"])

    def test_cada_herramienta_del_registro_tiene_atencion_y_argumentos(self):
        for entrada in herramientas.REGISTRO:
            with self.subTest(herramienta=entrada["name"]):
                self.assertIn(entrada["name"], modulo.ATENDER)
                for nombre, regla in entrada["input_schema"]["properties"].items():
                    with self.subTest(propiedad=nombre):
                        self.assertTrue(regla.get("description", "").strip())


class TestRegistro(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_pasado_un_mib_rota_el_archivo(self):
        from guyrapu.mcp import registro
        ruta = rutas_mcp.registro()
        ruta.write_bytes(b"x" * (registro.LIMITE + 1))
        registro.escribir("status_get")
        self.assertTrue((Path(self._tmp.name) / "mcp.log.1").is_file())
        self.assertLess(ruta.stat().st_size, 1024)
        self.assertIn("\tstatus_get\tdone", ruta.read_text(encoding="utf-8"))

    def test_p4_anota_el_nombre_presentado(self):
        modulo.atender(
            {"tool": "status_get", "arguments": {},
             "client": "claude-code"},
            CONTEXTO, solo_mirar=lambda: False)
        linea = rutas_mcp.registro().read_text(encoding="utf-8")
        self.assertIn("\tstatus_get\tdone\tclaude-code", linea)


if __name__ == "__main__":
    unittest.main()
