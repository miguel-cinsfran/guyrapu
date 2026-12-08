# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de proveedor y modelo de IA por MCP.

Sin entorno gráfico y sin red: las fuentes del momento y la clave se
resuelven con dobles, y el catálogo de las pruebas vive en una carpeta
temporal.
"""

import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.ai import ajustes_ia
from guyrapu.ai import catalogo
from guyrapu.ai import claves
from guyrapu.ai import fuentes_ia
from guyrapu.ai import protocolos
from guyrapu.ai import sondeo_gratis
from guyrapu.core import ajuste
from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import idioma
from guyrapu.core import paths
from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_aplicar_preferencias
from guyrapu.ui import gui_mcp
from tests.rutas_temporales import redirigir_rutas


def _contexto(estado, modelos=None, claves=None):
    """Contexto con las fuentes y la clave resueltas por dobles."""
    modelos = modelos or {}
    claves = claves if claves is not None else {"gemini": True}

    def leer(entrada):
        return estado.get(entrada.en_memoria, cat.fabrica(entrada))

    def aplicar(entrada, texto):
        anterior = leer(entrada)
        estado[entrada.en_memoria] = cat.memoria_desde_ini(entrada, texto)
        return anterior

    def fuentes(entrada):
        if entrada.fuente == ajuste.FUENTE_PROVEEDORES_IA:
            return fuentes_ia.proveedores()
        if entrada.fuente == ajuste.FUENTE_MODELOS_IA:
            proveedor = estado.get("ia_proveedor", "gemini")
            return modelos.get(proveedor, [])
        return []

    def hay_clave(proveedor):
        return claves.get(proveedor, False)

    return {
        "idioma": "es",
        "leer_ajuste": leer,
        "aplicar_ajuste": aplicar,
        "preferencias_abiertas": lambda: False,
        "avisar": None,
        "config": lambda: estado,
        "fuentes_del_momento": fuentes,
        "hay_clave_ia": hay_clave,
    }


def _listar(contexto):
    partes = ajustes_mcp.listar({}, contexto)
    return json.loads(partes[0]["text"])


def _ajustes(contexto):
    return {ajuste["key"]: ajuste
            for grupo in _listar(contexto)["categories"]
            for ajuste in grupo["settings"]}


class TestP1Listar(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_muestra_proveedor_y_modelo_en_su_categoria(self):
        estado = {"ia_proveedor": "gemini", "ia_modelo": "gemini-falso"}
        contexto = _contexto(estado, {"gemini": ["gemini-falso", "gemini-caro"]})
        ajustes = _ajustes(contexto)
        self.assertIn("ia.proveedor", ajustes)
        self.assertIn("ia.modelo", ajustes)
        self.assertEqual(ajustes["ia.proveedor"]["category"],
                         _("Inteligencia artificial"))
        self.assertEqual(ajustes["ia.modelo"]["category"],
                         _("Inteligencia artificial"))

    def test_proveedores_sin_direccion_y_modelos_del_proveedor_guardado(self):
        estado = {"ia_proveedor": "openai"}
        contexto = _contexto(estado, {"openai": ["gpt-falso"]})
        ajustes = _ajustes(contexto)
        self.assertEqual(ajustes["ia.proveedor"]["values"], [
            "gemini", "openai", "anthropic", "openrouter",
            "opencode-go", "commandcode"])
        self.assertNotIn("otro", ajustes["ia.proveedor"]["values"])
        self.assertEqual(ajustes["ia.modelo"]["values"], ["gpt-falso"])
        self.assertNotIn("changeable", ajustes["ia.proveedor"])
        self.assertNotIn("changeable", ajustes["ia.modelo"])


class TestP2Proveedor(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_rechaza_sin_clave_sin_escribir(self):
        estado = {"ia_proveedor": "gemini"}
        contexto = _contexto(
            estado, claves={"gemini": True, "openai": False})
        with self.assertRaises(ValueError) as salida:
            ajustes_mcp.cambiar(
                {"key": "ia.proveedor", "value": "openai"}, contexto)
        self.assertIn("Preferences", str(salida.exception))
        self.assertIn("Artificial intelligence", str(salida.exception))
        self.assertEqual(estado["ia_proveedor"], "gemini")

    def test_rechaza_el_que_pide_direccion_sin_escribir(self):
        estado = {"ia_proveedor": "gemini"}
        contexto = _contexto(estado, claves={"gemini": True, "otro": True})
        with self.assertRaises(ValueError):
            ajustes_mcp.cambiar(
                {"key": "ia.proveedor", "value": "otro"}, contexto)
        self.assertEqual(estado["ia_proveedor"], "gemini")

    def test_acepta_el_que_tiene_clave(self):
        estado = {"ia_proveedor": "gemini"}
        contexto = _contexto(
            estado, claves={"gemini": True, "openai": True})
        ajustes_mcp.cambiar(
            {"key": "ia.proveedor", "value": "openai"}, contexto)
        self.assertEqual(estado["ia_proveedor"], "openai")


class TestP3Modelo(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_rechaza_un_modelo_fuera_de_la_lista_sin_escribir(self):
        estado = {"ia_proveedor": "gemini", "ia_modelo": "m1"}
        contexto = _contexto(estado, {"gemini": ["m1", "m2"]})
        with self.assertRaises(ValueError) as salida:
            ajustes_mcp.cambiar(
                {"key": "ia.modelo", "value": "inventado"}, contexto)
        self.assertIn("m1", str(salida.exception))
        self.assertEqual(estado["ia_modelo"], "m1")

    def test_acepta_un_modelo_de_la_lista(self):
        estado = {"ia_proveedor": "gemini", "ia_modelo": "m1"}
        contexto = _contexto(estado, {"gemini": ["m1", "m2"]})
        ajustes_mcp.cambiar({"key": "ia.modelo", "value": "m2"}, contexto)
        self.assertEqual(estado["ia_modelo"], "m2")


class TestP4CambiarProveedor(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_no_toca_el_modelo_y_lista_los_del_nuevo(self):
        estado = {"ia_proveedor": "gemini", "ia_modelo": "m1"}
        contexto = _contexto(
            estado,
            {"gemini": ["m1", "m2"], "openai": ["x1", "x2"]},
            claves={"gemini": True, "openai": True})
        ajustes_mcp.cambiar(
            {"key": "ia.proveedor", "value": "openai"}, contexto)
        self.assertEqual(estado["ia_modelo"], "m1")
        self.assertEqual(_ajustes(contexto)["ia.modelo"]["values"],
                         ["x1", "x2"])


class TestP6ValeEnLaSiguienteConsulta(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_aplicar_el_modelo_queda_en_el_ini_que_se_relee(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[ia]\nmodelo = viejo\n", encoding="utf-8")
            with redirigir_rutas(tmp):
                frame = SimpleNamespace(_config={})
                with mock.patch.object(gui_aplicar_preferencias,
                                       "aplicar_cambios"):
                    gui_aplicar_preferencias.aplicar_ajuste(
                        frame, cat.ajuste("ia", "modelo"), "modelo-nuevo")
                self.assertEqual(
                    ajustes_ia.leer(paths.config_ini()).modelo,
                    "modelo-nuevo")


class TestValorActualDesdeElIni(unittest.TestCase):
    """Sin la clave en memoria, el valor actual sale del texto del ini."""

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def _contexto(self, frame):
        def no_aplicar(_entrada, _texto):
            raise AssertionError("no debía aplicarse")

        return {
            "idioma": "es",
            "leer_ajuste": lambda entrada: (
                gui_aplicar_preferencias.leer_ajuste(frame, entrada)),
            "aplicar_ajuste": no_aplicar,
            "preferencias_abiertas": lambda: False,
            "avisar": None,
            "config": lambda: frame._config,
        }

    def test_leer_ajuste_toma_la_seccion_y_la_clave_del_ini(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[ia]\nlargo = corta\n", encoding="utf-8")
            with redirigir_rutas(tmp):
                frame = SimpleNamespace(_config={})
                self.assertEqual(
                    gui_aplicar_preferencias.leer_ajuste(
                        frame, cat.ajuste("ia", "largo")), "corta")

    def test_settings_set_en_el_valor_del_ini_dice_que_ya_estaba(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[ia]\nlargo = corta\n", encoding="utf-8")
            with redirigir_rutas(tmp):
                frame = SimpleNamespace(_config={})
                partes = ajustes_mcp.cambiar(
                    {"key": "ia.largo", "value": "corta"},
                    self._contexto(frame))
                self.assertIn("already", partes[0]["text"])
                self.assertIn("corta", partes[0]["text"])


class TestClavePorElCanal(unittest.TestCase):
    """El canal de MCP pregunta si hay clave antes de cambiar el proveedor."""

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_settings_set_sin_clave_responde_el_error_y_no_escribe(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[ia]\nproveedor = gemini\n", encoding="utf-8")
            with redirigir_rutas(tmp), \
                    mock.patch.object(claves, "leer", return_value=None):
                frame = SimpleNamespace(_config={})
                respuesta = gui_mcp._atender(
                    {"tool": "settings_set",
                     "arguments": {"key": "ia.proveedor", "value": "openai"}},
                    time.monotonic() + 5, frame)
            self.assertIs(respuesta["ok"], False)
            self.assertIn("Artificial intelligence",
                          respuesta["parts"][0]["text"])
            self.assertNotIn(
                "openai",
                (Path(tmp) / "config.ini").read_text(encoding="utf-8"))


def _catalogo_de_prueba():
    def modelo(ident, nombre, gratis=False):
        return {"id": ident, "nombre": nombre, "protocolo": protocolos.GEMINI,
                "base": "https://generativelanguage.googleapis.com/v1beta",
                "gratis": gratis, "contributor": False, "piensa": False,
                "temperatura": False, "tope_salida": None}

    return {"version": catalogo.VERSION, "fecha": "2026-12-08",
            "proveedores": {"google": {"nombre": "Google", "modelos": [
                modelo("gemini-falso", "Gemini Falso"),
                modelo("gemini-caro", "Gemini Caro")]}}}


class TestFuentesModelos(unittest.TestCase):

    def test_solo_gratis_verdadero_y_falso_con_las_marcas_en_disco(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "catalogo_ia.json").write_text(
                json.dumps(_catalogo_de_prueba()), encoding="utf-8")
            (Path(tmp) / "gratis_ia.json").write_text(json.dumps({
                "proveedores": {"gemini": {
                    "fecha": "2026-12-08",
                    "marcas": {"gemini-falso": sondeo_gratis.MARCA_GRATIS}}}}),
                encoding="utf-8")
            with redirigir_rutas(tmp):
                self.assertEqual(
                    fuentes_ia.modelos("gemini", False),
                    ["gemini-falso", "gemini-caro"])
                self.assertEqual(
                    fuentes_ia.modelos("gemini", True), ["gemini-falso"])


class TestP5SinRed(unittest.TestCase):

    def test_no_se_descarga_el_catalogo(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "catalogo_ia.json").write_text(
                json.dumps(_catalogo_de_prueba()), encoding="utf-8")
            with redirigir_rutas(tmp), \
                    mock.patch.object(catalogo, "descargar",
                                      side_effect=AssertionError("red")):
                self.assertTrue(fuentes_ia.proveedores())
                self.assertEqual(
                    fuentes_ia.modelos("gemini", False),
                    ["gemini-falso", "gemini-caro"])


def _(texto):
    return idioma._(texto)


if __name__ == "__main__":
    unittest.main()
