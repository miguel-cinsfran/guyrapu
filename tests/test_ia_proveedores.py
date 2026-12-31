# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los proveedores de IA, sin red ni disco."""

import unittest

from guyrapu.ai import catalogo
from guyrapu.ai import protocolos
from guyrapu.ai import proveedores
from guyrapu.core.config import APP_NAME, APP_VERSION


def _muestra():
    return {
        "version": catalogo.VERSION,
        "fecha": "2026-10-21",
        "proveedores": {
            "opencode-go": {
                "nombre": "OpenCode Go",
                "modelos": [
                    {"id": "claude-oro",
                     "nombre": "Claude Oro",
                     "protocolo": protocolos.ANTHROPIC,
                     "base": "https://opencode.ai/inference/go/anthropic/v1",
                     "gratis": False, "contributor": False,
                     "piensa": True, "tope_salida": 128000},
                ],
            },
        },
    }


class TestTabla(unittest.TestCase):

    def test_orden_ids_y_nombres(self):
        self.assertEqual(
            [p.id for p in proveedores.PROVEEDORES],
            ["gemini", "openai", "anthropic", "openrouter", "opencode-go",
             "commandcode", "otro"])
        self.assertEqual(
            [p.nombre for p in proveedores.PROVEEDORES],
            ["Google Gemini", "OpenAI", "Anthropic", "OpenRouter",
             "OpenCode Go", "Command Code", "Otro compatible con OpenAI"])

    def test_solo_otro_pide_direccion(self):
        for proveedor in proveedores.PROVEEDORES:
            with self.subTest(proveedor=proveedor.id):
                self.assertEqual(proveedor.pide_direccion,
                                 proveedor.id == "otro")

    def test_otro_sin_catalogo_ni_base(self):
        otro = proveedores.por_id("otro")
        self.assertIsNone(otro.id_catalogo)
        self.assertIsNone(otro.base_por_defecto)
        for proveedor in proveedores.PROVEEDORES:
            if proveedor.id == "otro":
                continue
            with self.subTest(proveedor=proveedor.id):
                self.assertTrue(proveedor.id_catalogo)
                self.assertTrue(proveedor.base_por_defecto)

    def test_defectos_por_proveedor(self):
        esperados = {
            "gemini": (protocolos.GEMINI,
                       "https://generativelanguage.googleapis.com/v1beta"),
            "openai": (protocolos.RESPONSES, "https://api.openai.com/v1"),
            "anthropic": (protocolos.ANTHROPIC,
                          "https://api.anthropic.com/v1"),
            "openrouter": (protocolos.CHAT, "https://openrouter.ai/api/v1"),
            "opencode-go": (
                protocolos.CHAT,
                "https://opencode.ai/inference/go/openai/v1"),
            "commandcode": (
                protocolos.CHAT, "https://api.commandcode.ai/provider/v1"),
        }
        for ident, (protocolo, base) in esperados.items():
            with self.subTest(proveedor=ident):
                proveedor = proveedores.por_id(ident)
                self.assertEqual(proveedor.protocolo_por_defecto, protocolo)
                self.assertEqual(proveedor.base_por_defecto, base)

    def test_por_id_desconocido_da_none(self):
        self.assertIsNone(proveedores.por_id("inexistente"))

    def test_modelo_sugerido_de_cada_proveedor(self):
        esperados = {
            "gemini": "gemini-flash-latest",
            "openai": "gpt-5.4-mini",
            "anthropic": "claude-haiku-5-5",
            "openrouter": "anthropic/claude-haiku-5.5",
            "opencode-go": "claude-haiku-5-5",
            "commandcode": "claude-haiku-5-5",
        }
        for ident, modelo in esperados.items():
            with self.subTest(proveedor=ident):
                self.assertEqual(
                    proveedores.por_id(ident).modelo_sugerido, modelo)
        self.assertEqual(proveedores.por_id("otro").modelo_sugerido, "")

    def test_cada_modelo_sugerido_esta_en_el_catalogo_empaquetado(self):
        from guyrapu.core import paths

        muestra = catalogo.cargar(
            paths.catalogo_ia(), paths.catalogo_ia_empaquetado())
        for proveedor in proveedores.PROVEEDORES:
            if proveedor.id_catalogo is None:
                continue
            with self.subTest(proveedor=proveedor.id):
                ids = {modelo.id for modelo in catalogo.modelos(
                    muestra, proveedor.id_catalogo)}
                self.assertIn(proveedor.modelo_sugerido, ids)


class TestResolver(unittest.TestCase):

    def test_catalogo_gana_sobre_el_defecto(self):
        proveedor = proveedores.por_id("opencode-go")
        self.assertEqual(
            proveedores.resolver(proveedor, "claude-oro", _muestra()),
            (protocolos.ANTHROPIC,
             "https://opencode.ai/inference/go/anthropic/v1"))

    def test_ausente_cae_al_defecto(self):
        proveedor = proveedores.por_id("opencode-go")
        self.assertEqual(
            proveedores.resolver(proveedor, "modelo-escrito-a-mano",
                                 _muestra()),
            (protocolos.CHAT,
             "https://opencode.ai/inference/go/openai/v1"))

    def test_otro_con_direccion_buena(self):
        otro = proveedores.por_id("otro")
        self.assertEqual(
            proveedores.resolver(otro, "cualquiera", _muestra(),
                                 "https://mio.example.com/v1"),
            (protocolos.CHAT, "https://mio.example.com/v1"))

    def test_otro_quita_espacios_y_barra_final(self):
        otro = proveedores.por_id("otro")
        self.assertEqual(
            proveedores.resolver(otro, "cualquiera", _muestra(),
                                 "  https://mio.example.com/v1/  "),
            (protocolos.CHAT, "https://mio.example.com/v1"))

    def test_otro_con_direccion_mala(self):
        otro = proveedores.por_id("otro")
        for mala in ("", "   ", "mio.example.com/v1", "ftp://mio/x",
                     "http:/mio"):
            with self.subTest(direccion=mala):
                with self.assertRaises(ValueError):
                    proveedores.resolver(otro, "cualquiera", _muestra(),
                                         mala)


class TestCabeceras(unittest.TestCase):

    def test_opencode_go_lleva_sesion_y_agente(self):
        proveedor = proveedores.por_id("opencode-go")
        cabeceras = proveedores.cabeceras(proveedor, "sesion-1")
        self.assertEqual(cabeceras["x-opencode-session"], "sesion-1")
        self.assertEqual(cabeceras["User-Agent"],
                         "{}/{}".format(APP_NAME, APP_VERSION))

    def test_el_resto_vacio(self):
        for proveedor in proveedores.PROVEEDORES:
            if proveedor.id == "opencode-go":
                continue
            with self.subTest(proveedor=proveedor.id):
                self.assertEqual(proveedores.cabeceras(proveedor, "s"), {})


if __name__ == "__main__":
    unittest.main()
