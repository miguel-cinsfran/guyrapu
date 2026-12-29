# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las aplicaciones de IA instaladas en el equipo."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import archivos
from guyrapu.core import paths
from guyrapu.core import rutas_clientes_ia
from guyrapu.mcp import clientes
from guyrapu.mcp import clientes_equipo


class _BaseEquipo(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.user = self.raiz / "user"
        self.roaming = self.raiz / "roaming"
        self.local = self.raiz / "local"
        self.bin = self.raiz / "bin"
        self.claude_dir = self.raiz / "claude"
        self.codex_dir = self.raiz / "codex"
        for carpeta in (self.user, self.roaming, self.local, self.bin,
                        self.claude_dir, self.codex_dir):
            carpeta.mkdir()
        self.entorno = {
            "USERPROFILE": str(self.user),
            "HOME": str(self.user),
            "APPDATA": str(self.roaming),
            "LOCALAPPDATA": str(self.local),
            "PATH": str(self.bin),
            "CLAUDE_CONFIG_DIR": str(self.claude_dir),
            "CODEX_HOME": str(self.codex_dir),
        }
        parche = mock.patch.dict(os.environ, self.entorno)
        parche.start()
        self.addCleanup(parche.stop)
        self.comando = paths.orden_de_la_app() + ["--mcp"]

    def crear_ejecutable(self, nombre):
        ruta = self.bin / f"{nombre}.exe"
        ruta.write_bytes(b"")
        return ruta

    def crear_carpetas(self):
        for carpeta in (
                self.user / ".local" / "bin",
                self.local / "Programs" / "OpenAI" / "Codex",
                self.user / ".opencode",
                self.roaming / "Claude",
                self.local / "Programs" / "cursor"):
            carpeta.mkdir(parents=True, exist_ok=True)

    def escribir_config(self, identificador, comando):
        if identificador == "claude_code":
            ruta = rutas_clientes_ia.claude_code_archivo()
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(json.dumps({
                "mcpServers": {"guyrapu": {
                    "type": "stdio", "command": comando[0],
                    "args": comando[1:], "env": {}}},
            }), encoding="utf-8")
        elif identificador == "codex":
            ruta = rutas_clientes_ia.codex_archivo()
            ruta.parent.mkdir(parents=True, exist_ok=True)
            argumentos = ", ".join(json.dumps(a) for a in comando[1:])
            ruta.write_text(
                "[mcp_servers.guyrapu]\n"
                f"command = {json.dumps(comando[0])}\n"
                f"args = [{argumentos}]\n",
                encoding="utf-8")
        elif identificador == "opencode":
            ruta = rutas_clientes_ia.opencode_archivos()[1]
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(json.dumps({
                "mcp": {"guyrapu": {
                    "type": "local", "command": list(comando),
                    "enabled": True}}}, ensure_ascii=False), encoding="utf-8")
        else:
            if identificador == "claude_desktop":
                ruta = rutas_clientes_ia.claude_desktop_archivo()
            else:
                ruta = rutas_clientes_ia.cursor_archivo()
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(json.dumps({
                "mcpServers": {"guyrapu": {
                    "command": comando[0],
                    "args": list(comando[1:])}}}, ensure_ascii=False),
                encoding="utf-8")
        return ruta


class TestPresentes(_BaseEquipo):

    def test_p1_sin_aplicaciones_presentes_devuelve_vacio(self):
        self.assertEqual(clientes_equipo.presentes(), [])

    def test_p1_cada_aplicacion_se_detecta_por_su_ejecutable_o_carpeta(self):
        self.crear_ejecutable("claude")
        (self.local / "Programs" / "OpenAI" / "Codex").mkdir(
            parents=True)
        (self.user / ".opencode" / "bin").mkdir(parents=True)
        (self.user / ".opencode" / "bin" / "opencode.exe").write_bytes(b"")
        (self.roaming / "Claude").mkdir(parents=True)
        (self.local / "Programs" / "cursor").mkdir(parents=True)
        self.assertEqual(
            set(clientes_equipo.presentes()),
            {"claude_code", "codex", "opencode", "claude_desktop",
             "cursor"})
        self.assertNotIn("otra", clientes_equipo.presentes())

    def test_p1_carpeta_de_configuracion_suelta_no_alcanza(self):
        for carpeta in (self.user / ".config" / "opencode",
                        self.user / ".cursor",
                        self.user / ".codex",
                        self.user / ".claude"):
            carpeta.mkdir(parents=True)
        self.assertEqual(clientes_equipo.presentes(), [])

    def test_p1_no_busca_en_la_carpeta_actual(self):
        anterior = os.getcwd()
        with tempfile.TemporaryDirectory() as cwd:
            os.chdir(cwd)
            try:
                Path("claude.exe").write_bytes(b"")
                self.assertNotIn("claude_code",
                                 clientes_equipo.presentes())
            finally:
                os.chdir(anterior)

    def test_p1_solo_cmd_o_ps1_esta_presente_pero_agregar_pide_mano(self):
        for extension in (".cmd", ".ps1"):
            with self.subTest(extension=extension):
                ruta = self.bin / f"claude{extension}"
                if ruta.exists():
                    ruta.unlink()
                ruta.write_text("@echo off\n", encoding="utf-8")
                self.assertIn("claude_code", clientes_equipo.presentes())
                resultado = clientes_equipo.agregar("claude_code")
                self.assertFalse(resultado.ok)
                self.assertEqual(resultado.codigo,
                                 clientes_equipo.A_MANO)
                self.assertIn("pégala a mano", resultado.texto)
                self.assertFalse(
                    rutas_clientes_ia.claude_code_archivo().exists())

    def test_p1_las_rutas_salen_de_las_variables_de_entorno(self):
        self.assertEqual(rutas_clientes_ia.claude_code_archivo(),
                         self.claude_dir / ".claude.json")
        self.assertEqual(rutas_clientes_ia.codex_archivo(),
                         self.codex_dir / "config.toml")
        carpeta_opencode = self.user / ".config" / "opencode"
        self.assertEqual(
            rutas_clientes_ia.opencode_archivos(),
            (carpeta_opencode / "opencode.jsonc",
             carpeta_opencode / "opencode.json"))
        self.assertEqual(rutas_clientes_ia.claude_desktop_archivo(),
                         self.roaming / "Claude"
                         / "claude_desktop_config.json")
        self.assertEqual(rutas_clientes_ia.cursor_archivo(),
                         self.user / ".cursor" / "mcp.json")
        for ruta in (
                rutas_clientes_ia.claude_code_archivo(),
                rutas_clientes_ia.codex_archivo(),
                *rutas_clientes_ia.opencode_archivos(),
                rutas_clientes_ia.claude_desktop_archivo(),
                rutas_clientes_ia.cursor_archivo()):
            self.assertTrue(ruta.is_relative_to(self.raiz))
        self.assertFalse((self.user / ".claude.json").exists())
        self.assertFalse((self.user / ".config").exists())
        self.assertFalse((self.user / ".cursor").exists())


class TestEstado(_BaseEquipo):

    def setUp(self):
        super().setUp()
        self.crear_carpetas()

    def test_p2_estado_actual_otro_y_sin_agregar_en_cada_aplicacion(self):
        for cliente in (c for c in clientes.CLIENTES
                        if c.por_orden or c.por_archivo):
            with self.subTest(cliente=cliente.id):
                ruta = self.escribir_config(cliente.id, self.comando)
                resultado = clientes_equipo.estado(cliente.id)
                self.assertTrue(resultado.ok)
                self.assertEqual(resultado.codigo,
                                 clientes_equipo.CON_ESTA_ORDEN)
                otra = [r"C:\Otra Ruta\Guyrapu.exe", "--mcp"]
                self.escribir_config(cliente.id, otra)
                resultado = clientes_equipo.estado(cliente.id)
                self.assertTrue(resultado.ok)
                self.assertEqual(resultado.codigo,
                                 clientes_equipo.CON_OTRA_ORDEN)
                ruta.unlink()
                resultado = clientes_equipo.estado(cliente.id)
                self.assertTrue(resultado.ok)
                self.assertEqual(resultado.codigo,
                                 clientes_equipo.SIN_AGREGAR)


class TestAgregarQuitar(_BaseEquipo):

    def setUp(self):
        super().setUp()
        self.crear_carpetas()

    def test_p3_agregar_conserva_otros_servidores_en_mcp_json(self):
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        original = {
            "mcpServers": {
                "otro": {"command": "x.exe", "args": ["y"]},
            },
            "tema": "oscuro",
        }
        ruta.write_text(json.dumps(original, indent=2), encoding="utf-8")
        resultado = clientes_equipo.agregar("cursor")
        self.assertTrue(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.REINICIAR)
        self.assertIn("Guyrapu se agregó a Cursor.", resultado.texto)
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        self.assertEqual(datos["mcpServers"]["otro"],
                         original["mcpServers"]["otro"])
        self.assertEqual(datos["tema"], "oscuro")
        self.assertEqual(
            datos["mcpServers"]["guyrapu"]["command"], self.comando[0])
        self.assertEqual(
            datos["mcpServers"]["guyrapu"]["args"], self.comando[1:])

    def test_p3_reemplaza_otra_orden_y_conserva_el_resto_en_opencode(self):
        ruta = self.escribir_config(
            "opencode", [r"C:\Otra\Guyrapu.exe", "--mcp"])
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        datos["mcp"]["otro"] = {"type": "local", "command": ["x"]}
        datos["ajena"] = {"a": 1}
        ruta.write_text(json.dumps(datos, indent=2), encoding="utf-8")
        resultado = clientes_equipo.agregar("opencode")
        self.assertTrue(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.AGREGADO)
        self.assertIn("Guyrapu se agregó a opencode.", resultado.texto)
        nuevo = json.loads(ruta.read_text(encoding="utf-8"))
        self.assertEqual(nuevo["mcp"]["guyrapu"]["command"], self.comando)
        self.assertEqual(nuevo["mcp"]["otro"],
                         {"type": "local", "command": ["x"]})
        self.assertEqual(nuevo["ajena"], {"a": 1})

    def test_p7_agregar_claude_desktop_y_cursor_pide_reabrir(self):
        for identificador, nombre in (("claude_desktop", "Claude Desktop"),
                                      ("cursor", "Cursor")):
            with self.subTest(cliente=identificador):
                resultado = clientes_equipo.agregar(identificador)
                self.assertTrue(resultado.ok)
                self.assertEqual(
                    resultado.texto,
                    f"Guyrapu se agregó a {nombre}. "
                    f"Cierra {nombre} y vuelve a abrirlo para usar Guyrapu.")
                self.assertEqual(resultado.codigo,
                                 clientes_equipo.REINICIAR)

    def test_p4_quitar_borra_solo_su_entrada(self):
        for identificador, nombre in (("opencode", "opencode"),
                                      ("claude_desktop", "Claude Desktop"),
                                      ("cursor", "Cursor")):
            with self.subTest(cliente=identificador):
                ruta = self.escribir_config(identificador, self.comando)
                datos = json.loads(ruta.read_text(encoding="utf-8"))
                if identificador == "opencode":
                    datos["mcp"]["otro"] = {"type": "local"}
                else:
                    datos["mcpServers"]["otro"] = {"command": "x.exe"}
                datos["ajena"] = 1
                ruta.write_text(json.dumps(datos, indent=2),
                                encoding="utf-8")
                resultado = clientes_equipo.quitar(identificador)
                self.assertTrue(resultado.ok)
                self.assertEqual(resultado.codigo,
                                 clientes_equipo.QUITADO)
                self.assertEqual(resultado.texto,
                                 f"Guyrapu se eliminó de {nombre}.")
                nuevo = json.loads(ruta.read_text(encoding="utf-8"))
                self.assertEqual(nuevo["ajena"], 1)
                if identificador == "opencode":
                    self.assertNotIn("guyrapu", nuevo["mcp"])
                    self.assertIn("otro", nuevo["mcp"])
                else:
                    self.assertNotIn("guyrapu", nuevo["mcpServers"])
                    self.assertIn("otro", nuevo["mcpServers"])

    def test_p4_quitar_si_no_estaba_no_cambia_nada(self):
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        contenido = json.dumps(
            {"mcpServers": {"otro": {"command": "x.exe"}}},
            indent=2).encode("utf-8")
        ruta.write_bytes(contenido)
        resultado = clientes_equipo.quitar("cursor")
        self.assertTrue(resultado.ok)
        self.assertEqual(ruta.read_bytes(), contenido)
        self.assertFalse(
            ruta.with_name(ruta.name + ".guyrapu.bak").exists())
        ruta.unlink()
        resultado = clientes_equipo.quitar("cursor")
        self.assertTrue(resultado.ok)
        self.assertFalse(ruta.exists())

    def test_p5_json_con_comentario_o_roto_queda_identico_y_pide_mano(self):
        ruta = self.user / ".config" / "opencode" / "opencode.jsonc"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        con_comentario = b'{"mcp": {}} // comentario\n'
        ruta.write_bytes(con_comentario)
        resultado = clientes_equipo.agregar("opencode")
        self.assertFalse(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.A_MANO)
        self.assertEqual(
            resultado.texto,
            "No se pudo cambiar la configuración de opencode. "
            "Usa Copiar configuración y pégala a mano.")
        self.assertEqual(ruta.read_bytes(), con_comentario)
        self.assertFalse(
            ruta.with_name(ruta.name + ".guyrapu.bak").exists())
        estado = clientes_equipo.estado("opencode")
        self.assertFalse(estado.ok)
        self.assertEqual(estado.codigo, clientes_equipo.A_MANO)
        self.assertIn("pégala a mano", estado.texto)
        rota = rutas_clientes_ia.cursor_archivo()
        rota.parent.mkdir(parents=True, exist_ok=True)
        rota.write_bytes(b'{"mcpServers": {')
        resultado = clientes_equipo.agregar("cursor")
        self.assertFalse(resultado.ok)
        self.assertEqual(rota.read_bytes(), b'{"mcpServers": {')

    def test_fallo_al_quitar_pide_eliminar_desde_la_aplicacion(self):
        esperado = ("No se pudo cambiar la configuración de Cursor. "
                    "Elimina Guyrapu desde esa aplicación.")
        ruta = self.escribir_config("cursor", self.comando)
        contenido = ruta.read_bytes()
        with mock.patch.object(archivos, "escribir_texto_atomico",
                               side_effect=OSError("sin permiso")):
            resultado = clientes_equipo.quitar("cursor")
        self.assertFalse(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.ERROR)
        self.assertEqual(resultado.texto, esperado)
        self.assertEqual(ruta.read_bytes(), contenido)
        ruta.write_bytes(b'{"mcpServers": {')
        resultado = clientes_equipo.quitar("cursor")
        self.assertFalse(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.A_MANO)
        self.assertEqual(resultado.texto, esperado)

    def test_p6_fallo_de_escritura_deja_el_archivo_igual(self):
        ruta = self.escribir_config(
            "cursor", [r"C:\Otra\Guyrapu.exe", "--mcp"])
        contenido = ruta.read_bytes()
        with mock.patch.object(archivos, "escribir_texto_atomico",
                               side_effect=OSError("sin permiso")):
            resultado = clientes_equipo.agregar("cursor")
        self.assertFalse(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.ERROR)
        self.assertEqual(ruta.read_bytes(), contenido)


if __name__ == "__main__":
    unittest.main()
