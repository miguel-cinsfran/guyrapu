# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del texto de configuración de cada aplicación de IA."""

import json
import unittest

from guyrapu.core import idioma
from guyrapu.mcp import clientes


EMPAQUETADO = [r"C:\Archivos de programa\Guyrapu\Guyrapu.exe", "--mcp"]
CODIGO = [r"C:\Python 3.14\python.exe",
          r"C:\Mis documentos\guyrapu\main.py", "--mcp"]

FORMA_EN_COMANDO = (clientes.CLAUDE, clientes.CODEX)


class TestConfiguracion(unittest.TestCase):

    def test_cada_cliente_pide_el_comando_de_este_guyrapu(self):
        for cliente in clientes.CLIENTES:
            for comando in (EMPAQUETADO, CODIGO):
                with self.subTest(cliente=cliente.id, comando=comando):
                    texto = clientes.configuracion(cliente.id, comando)
                    self._comprobar(cliente, comando, texto)

    def _comprobar(self, cliente, comando, texto):
        if cliente.forma in FORMA_EN_COMANDO:
            for argumento in comando:
                self.assertIn(f'"{argumento}"', texto)
            return
        datos = json.loads(texto)
        if cliente.forma == clientes.OPENCODE:
            servidor = datos["mcp"]["guyrapu"]
            self.assertIs(servidor["enabled"], True)
            self.assertEqual(servidor["type"], "local")
            self.assertEqual(servidor["command"], comando)
            return
        servidor = datos["mcpServers"]["guyrapu"]
        self.assertEqual(servidor["command"], comando[0])
        self.assertEqual(servidor["args"], comando[1:])

    def test_claude_code_usa_el_alcance_de_usuario(self):
        texto = clientes.configuracion("claude_code", EMPAQUETADO)
        self.assertIn("claude mcp add --scope user guyrapu --", texto)

    def test_cada_forma_anuncia_lo_que_hacer_con_lo_copiado(self):
        for cliente in clientes.CLIENTES:
            with self.subTest(cliente=cliente.id):
                if cliente.forma in FORMA_EN_COMANDO:
                    self.assertEqual(
                        cliente.indicacion,
                        clientes.INDICACION_TERMINAL)
                elif cliente.forma == clientes.OPENCODE:
                    self.assertEqual(
                        cliente.indicacion, clientes.INDICACION_OPENCODE)
                else:
                    self.assertEqual(
                        cliente.indicacion, clientes.INDICACION_OTRA)


class TestFormaDeAgregar(unittest.TestCase):

    def test_cada_entrada_dice_si_se_agrega_por_orden_o_por_archivo(self):
        esperado = {
            "claude_code": (True, False),
            "codex": (True, False),
            "opencode": (False, True),
            "claude_desktop": (False, True),
            "cursor": (False, True),
            "otra": (False, False),
        }
        self.assertEqual(
            {cliente.id: (cliente.por_orden, cliente.por_archivo)
             for cliente in clientes.CLIENTES},
            esperado)


class TestNombre(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_p2_cada_conocido_se_dice_como_se_escribe(self):
        self.assertEqual(clientes.nombre("claude-code"), "Claude Code")
        self.assertEqual(clientes.nombre("claude-ai"), "Claude")
        self.assertEqual(clientes.nombre("opencode"), "opencode")
        self.assertEqual(clientes.nombre("codex-mcp-client"), "Codex")

    def test_p2_un_desconocido_se_dice_tal_cual_limpio_y_recortado(self):
        self.assertEqual(clientes.nombre("  Mi\\Cliente\n"), "MiCliente")
        self.assertEqual(clientes.nombre("a" * 60), "a" * 40)
        self.assertEqual(clientes.nombre("mi-cliente_2.0"), "mi-cliente_2.0")

    def test_p2_vacio_o_ausente_es_una_aplicacion_de_ia(self):
        for valor in ("", "   ", None, "\n\t", 7):
            with self.subTest(valor=valor):
                self.assertEqual(
                    clientes.nombre(valor), clientes.GENERICO)


if __name__ == "__main__":
    unittest.main()
