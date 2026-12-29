# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la carpeta de datos temporal del carril de MCP real."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre):
    ruta = RAIZ / "qa" / (nombre + ".py")
    espec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(espec)
    sys.modules[nombre] = modulo
    espec.loader.exec_module(modulo)
    return modulo


mcp_datos = _cargar("mcp_datos")
mcp_real = _cargar("mcp_real")
from guyrapu.ai import ajustes_ia  # noqa: E402

CONFIGURACION_DE_HOY = (
    "[mcp]\nactivo = true\nsolo_mirar = false\n\n"
    "[ui]\ntamanio_fuente_chat = 12\npreparacion = hecha\n")


class TestConfiguracionTemporal(unittest.TestCase):

    def test_con_ia_usa_gemini_y_acepta_la_privacidad(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos, _python, _opencode = mcp_datos.preparar(
                Path(tmp), con_ia=True)
            ajustes = ajustes_ia.leer(datos / "config.ini")
        self.assertEqual(ajustes.proveedor, "gemini")
        self.assertEqual(ajustes.modelo, mcp_datos.MODELO_IA)
        self.assertTrue(ajustes.privacidad_aceptada)

    def test_el_modelo_con_ia_esta_en_el_catalogo(self):
        from guyrapu.ai import catalogo
        muestra = catalogo.cargar(Path("no-existe"),
                                  RAIZ / "catalogo_ia.json")
        ids = {modelo.id for modelo in catalogo.modelos(muestra, "google")}
        self.assertIn(mcp_datos.MODELO_IA, ids)

    def test_sin_ia_es_la_configuracion_de_hoy(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos, _python, _opencode = mcp_datos.preparar(Path(tmp))
            texto = (datos / "config.ini").read_text(encoding="utf-8")
        self.assertEqual(texto, CONFIGURACION_DE_HOY)


class TestClaveDeLaIA(unittest.TestCase):

    def test_sin_clave_se_detiene_y_lo_dice(self):
        with mock.patch.object(mcp_datos.claves, "leer", return_value=None):
            motivo = mcp_datos.comprobar_clave()
        self.assertIn("clave", motivo)
        self.assertIn("gemini", motivo)

    def test_con_clave_sigue_y_no_la_devuelve(self):
        with mock.patch.object(mcp_datos.claves, "leer",
                               return_value="clave-secreta"):
            motivo = mcp_datos.comprobar_clave()
            with tempfile.TemporaryDirectory() as tmp:
                datos, _python, _opencode = mcp_datos.preparar(
                    Path(tmp), con_ia=True)
                texto = (datos / "config.ini").read_text(encoding="utf-8")
        self.assertEqual(motivo, "")
        self.assertNotIn("clave-secreta", motivo)
        self.assertNotIn("clave-secreta", texto)

    def test_con_clave_el_carril_arma_la_configuracion_con_ia(self):
        ctx = {}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(mcp_datos.claves, "leer",
                                  return_value="clave-secreta"), \
                mock.patch.object(mcp_real.tempfile, "mkdtemp",
                                  return_value=tmp), \
                mock.patch.object(mcp_real, "_verificar",
                                  return_value="alto"):
            codigo = mcp_real._iniciar(ctx, con_ia=True)
            ajustes = ajustes_ia.leer(ctx["datos"] / "config.ini")
        self.assertEqual(codigo, 2)
        self.assertEqual(ajustes.proveedor, "gemini")
        self.assertTrue(ajustes.privacidad_aceptada)

    def test_sin_clave_el_carril_con_ia_se_detiene_antes_de_lanzar(self):
        guardados = []
        with mock.patch.object(mcp_datos.claves, "leer", return_value=None), \
                mock.patch.object(mcp_real, "_guardar",
                                  side_effect=lambda ctx, _m: guardados.append(ctx)), \
                mock.patch.object(mcp_real, "_limpiar"):
            codigo = mcp_real.main(["--con-ia", "--veces", "1"])
        self.assertEqual(codigo, 2)
        self.assertIn("clave", guardados[0]["nota"])


if __name__ == "__main__":
    unittest.main()
