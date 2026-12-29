# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la edición de archivos de configuración de aplicaciones de IA."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import archivos
from guyrapu.core import paths
from guyrapu.core import rutas_clientes_ia
from guyrapu.mcp import clientes_archivo
from guyrapu.mcp import clientes_equipo


class _BaseArchivo(unittest.TestCase):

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
        parche = mock.patch.dict(os.environ, {
            "USERPROFILE": str(self.user),
            "HOME": str(self.user),
            "APPDATA": str(self.roaming),
            "LOCALAPPDATA": str(self.local),
            "PATH": str(self.bin),
            "CLAUDE_CONFIG_DIR": str(self.claude_dir),
            "CODEX_HOME": str(self.codex_dir),
        })
        parche.start()
        self.addCleanup(parche.stop)
        self.comando = paths.orden_de_la_app() + ["--mcp"]


class TestFormato(_BaseArchivo):

    def test_agregar_conserva_orden_sangria_y_bom(self):
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True)
        texto = (
            '\ufeff{\n'
            '    "zeta": 1,\n'
            '    "mcpServers": {\n'
            '        "alfa": {\n'
            '            "command": "a.exe"\n'
            '        }\n'
            '    },\n'
            '    "alfa": 2\n'
            '}\n')
        original = texto.encode("utf-8")
        ruta.write_bytes(original)
        resultado = clientes_equipo.agregar("cursor")
        self.assertTrue(resultado.ok)
        nuevo = ruta.read_bytes()
        self.assertTrue(nuevo.startswith(b"\xef\xbb\xbf"))
        escrito = nuevo.decode("utf-8-sig")
        self.assertTrue(all(
            linea.startswith("    ") or linea.startswith("}")
            for linea in escrito.splitlines()[1:-1]))
        datos = json.loads(escrito)
        self.assertEqual(
            list(datos), ["zeta", "mcpServers", "alfa"])
        self.assertEqual(
            list(datos["mcpServers"]), ["alfa", "guyrapu"])
        respaldo = ruta.with_name(ruta.name + ".guyrapu.bak")
        self.assertEqual(respaldo.read_bytes(), original)

    def test_si_el_archivo_no_existe_se_crea_y_quitar_lo_deja_valido(self):
        ruta = rutas_clientes_ia.claude_desktop_archivo()
        resultado = clientes_equipo.agregar("claude_desktop")
        self.assertTrue(resultado.ok)
        self.assertTrue(ruta.is_file())
        self.assertIn("guyrapu",
                      json.loads(ruta.read_text(encoding="utf-8"))
                      ["mcpServers"])
        resultado = clientes_equipo.quitar("claude_desktop")
        self.assertTrue(resultado.ok)
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        self.assertNotIn("guyrapu", datos["mcpServers"])

    def test_en_un_enlace_escribe_en_su_destino(self):
        destino = self.raiz / "destino.json"
        destino.write_text('{"mcpServers": {}}', encoding="utf-8")
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True)
        try:
            os.symlink(destino, ruta)
        except (OSError, NotImplementedError):
            self.skipTest("Windows no permite crear enlaces aquí")
        resultado = clientes_equipo.agregar("cursor")
        self.assertTrue(resultado.ok)
        self.assertTrue(ruta.is_symlink())
        datos = json.loads(destino.read_text(encoding="utf-8"))
        self.assertEqual(
            datos["mcpServers"]["guyrapu"]["command"], self.comando[0])

    def test_con_paquete_de_claude_desktop_usa_solo_el_archivo_del_paquete(self):
        normal = self.roaming / "Claude" / "claude_desktop_config.json"
        normal.parent.mkdir(parents=True)
        normal.write_text(json.dumps({
            "mcpServers": {"guyrapu": {
                "command": self.comando[0],
                "args": self.comando[1:]}}}, ensure_ascii=False),
            encoding="utf-8")
        original_normal = normal.read_bytes()
        paquete = (self.local / "Packages" / "Claude_abc" / "LocalCache"
                   / "Roaming" / "Claude")
        paquete.mkdir(parents=True)
        archivo_paquete = paquete / "claude_desktop_config.json"
        estado = clientes_equipo.estado("claude_desktop")
        self.assertTrue(estado.ok)
        self.assertEqual(estado.codigo, clientes_equipo.SIN_AGREGAR)
        resultado = clientes_equipo.agregar("claude_desktop")
        self.assertTrue(resultado.ok)
        self.assertEqual(normal.read_bytes(), original_normal)
        self.assertTrue(archivo_paquete.is_file())
        self.assertEqual(
            json.loads(archivo_paquete.read_text(encoding="utf-8"))
            ["mcpServers"]["guyrapu"]["command"], self.comando[0])
        self.assertEqual(
            clientes_equipo.estado("claude_desktop").codigo,
            clientes_equipo.CON_ESTA_ORDEN)
        self.assertTrue(clientes_equipo.quitar("claude_desktop").ok)
        self.assertEqual(normal.read_bytes(), original_normal)
        self.assertNotIn(
            "guyrapu",
            json.loads(archivo_paquete.read_text(encoding="utf-8"))
            ["mcpServers"])
        self.assertEqual(
            clientes_equipo.estado("claude_desktop").codigo,
            clientes_equipo.SIN_AGREGAR)
        self.assertTrue(clientes_equipo.quitar("claude_desktop").ok)
        self.assertEqual(normal.read_bytes(), original_normal)

    def test_conserva_el_fin_de_linea_al_agregar_y_quitar(self):
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True)
        base = (
            b'{\n'
            b'  "mcpServers": {\n'
            b'    "otro": {\n'
            b'      "command": "x.exe"\n'
            b'    }\n'
            b'  },\n'
            b'  "ajena": 1\n'
            b'}\n')
        for fin in (b"\n", b"\r\n"):
            with self.subTest(fin=fin):
                ruta.write_bytes(base if fin == b"\n"
                                 else base.replace(b"\n", b"\r\n"))
                self.assertTrue(clientes_equipo.agregar("cursor").ok)
                datos = ruta.read_bytes()
                if fin == b"\n":
                    self.assertNotIn(b"\r\n", datos)
                else:
                    self.assertIn(b"\r\n", datos)
                    self.assertEqual(datos.count(b"\n"),
                                     datos.count(b"\r\n"))
                self.assertTrue(clientes_equipo.quitar("cursor").ok)
                datos = ruta.read_bytes()
                if fin == b"\n":
                    self.assertNotIn(b"\r\n", datos)
                else:
                    self.assertIn(b"\r\n", datos)
                    self.assertEqual(datos.count(b"\n"),
                                     datos.count(b"\r\n"))

    def test_escribir_texto_atomico_respeta_el_fin_de_linea(self):
        ruta = self.raiz / "fin-de-linea.txt"
        archivos.escribir_texto_atomico(ruta, "a\nb\n",
                                        fin_de_linea="\n")
        self.assertEqual(ruta.read_bytes(), b"a\nb\n")
        archivos.escribir_texto_atomico(ruta, "a\nb\n",
                                        fin_de_linea="\r\n")
        self.assertEqual(ruta.read_bytes(), b"a\r\nb\r\n")
        archivos.escribir_texto_atomico(ruta, "a\nb\n")
        self.assertEqual(
            ruta.read_bytes(),
            f"a{os.linesep}b{os.linesep}".encode("utf-8"))

    def test_opencode_elige_archivo_con_guyrapu_o_el_que_exista(self):
        carpeta = self.user / ".config" / "opencode"
        carpeta.mkdir(parents=True)
        jsonc = carpeta / "opencode.jsonc"
        js = carpeta / "opencode.json"
        jsonc.write_text('{"mcp": {"guyrapu": {"command": ["x"]}}}',
                         encoding="utf-8")
        js.write_text('{"mcp": {}}', encoding="utf-8")
        clientes_equipo.agregar("opencode")
        self.assertEqual(
            json.loads(jsonc.read_text(encoding="utf-8"))
            ["mcp"]["guyrapu"]["command"], self.comando)
        self.assertEqual(
            json.loads(js.read_text(encoding="utf-8")), {"mcp": {}})
        jsonc.unlink()
        clientes_equipo.agregar("opencode")
        self.assertEqual(
            json.loads(js.read_text(encoding="utf-8"))
            ["mcp"]["guyrapu"]["command"], self.comando)
        js.unlink()
        jsonc.unlink(missing_ok=True)
        clientes_equipo.agregar("opencode")
        self.assertTrue(js.is_file())
        self.assertFalse(jsonc.exists())


class TestFallos(_BaseArchivo):

    def test_cambio_entre_lectura_y_escritura_no_escribe(self):
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True)
        original = b'{"mcpServers": {}}\n'
        ruta.write_bytes(original)
        externo = b'{"mcpServers": {"otro": {"command": "x"}}}\n'
        serializar_real = clientes_archivo._serializar

        def cambiar(*args, **kwargs):
            ruta.write_bytes(externo)
            return serializar_real(*args, **kwargs)

        with mock.patch.object(clientes_archivo, "_serializar",
                               side_effect=cambiar):
            resultado = clientes_equipo.agregar("cursor")
        self.assertFalse(resultado.ok)
        self.assertEqual(ruta.read_bytes(), externo)

    def test_si_la_comprobacion_falla_restaura_el_archivo(self):
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True)
        original = b'{"mcpServers": {}}\n'
        ruta.write_bytes(original)

        def escribir_mal(destino, texto, **opciones):
            Path(destino).write_text("contenido roto", encoding="utf-8")

        with mock.patch.object(archivos, "escribir_texto_atomico",
                               side_effect=escribir_mal):
            resultado = clientes_equipo.agregar("cursor")
        self.assertFalse(resultado.ok)
        self.assertEqual(ruta.read_bytes(), original)

    def test_json_que_no_es_objeto_no_se_toca(self):
        ruta = rutas_clientes_ia.cursor_archivo()
        ruta.parent.mkdir(parents=True)
        original = b"[1, 2, 3]"
        ruta.write_bytes(original)
        resultado = clientes_equipo.agregar("cursor")
        self.assertFalse(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.A_MANO)
        self.assertEqual(ruta.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
