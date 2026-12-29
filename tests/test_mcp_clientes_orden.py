# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la configuración de Claude Code y Codex por su propia orden."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import paths
from guyrapu.core import rutas_clientes_ia
from guyrapu.core import subprocesos
from guyrapu.mcp import clientes_equipo


def _buscar_exe_real(nombre, conocidas):
    for carpeta in os.environ.get("PATH", "").split(os.pathsep):
        if not carpeta:
            continue
        ruta = Path(carpeta) / f"{nombre}.exe"
        if ruta.is_file():
            return ruta
    for ruta in conocidas:
        if ruta.is_file():
            return ruta
    return None


USUARIO_REAL = Path(os.environ.get("USERPROFILE") or Path.home())
LOCAL_REAL = Path(os.environ.get("LOCALAPPDATA")
                  or USUARIO_REAL / "AppData" / "Local")
CLAUDE_REAL = _buscar_exe_real(
    "claude", [USUARIO_REAL / ".local" / "bin" / "claude.exe"])
CODEX_REAL = _buscar_exe_real(
    "codex",
    [LOCAL_REAL / "Programs" / "OpenAI" / "Codex" / "bin" / "codex.exe"])


class _BaseOrden(unittest.TestCase):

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
        self.parche = mock.patch.dict(os.environ, {
            "USERPROFILE": str(self.user),
            "HOME": str(self.user),
            "APPDATA": str(self.roaming),
            "LOCALAPPDATA": str(self.local),
            "PATH": str(self.bin),
            "CLAUDE_CONFIG_DIR": str(self.claude_dir),
            "CODEX_HOME": str(self.codex_dir),
        })
        self.parche.start()
        self.addCleanup(self.parche.stop)
        self.comando = paths.orden_de_la_app() + ["--mcp"]

    def crear_ejecutable(self, nombre):
        ruta = self.bin / f"{nombre}.exe"
        ruta.write_bytes(b"")
        return ruta


class TestOrden(_BaseOrden):

    def test_claude_code_cambia_con_su_orden_y_cumple_el_contrato(self):
        exe = self.crear_ejecutable("claude")
        ruta = rutas_clientes_ia.claude_code_archivo()
        ruta.write_text(json.dumps({
            "ajena": 1,
            "mcpServers": {"guyrapu": {
                "type": "stdio",
                "command": r"C:\Otra\Guyrapu.exe",
                "args": ["--mcp"], "env": {}}},
        }), encoding="utf-8")
        llamadas = []

        def fake_ejecutar(argumentos, **opciones):
            llamadas.append((list(argumentos), dict(opciones)))
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            if "remove" in argumentos:
                datos["mcpServers"].pop("guyrapu", None)
            else:
                despues = argumentos[argumentos.index("--") + 1:]
                datos["mcpServers"]["guyrapu"] = {
                    "type": "stdio", "command": despues[0],
                    "args": despues[1:], "env": {}}
            ruta.write_text(json.dumps(datos), encoding="utf-8")
            return subprocesos.Estado.exito

        with mock.patch.object(subprocesos, "ejecutar",
                               side_effect=fake_ejecutar):
            resultado = clientes_equipo.agregar("claude_code")
        self.assertTrue(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.AGREGADO)
        self.assertEqual(len(llamadas), 2)
        quitar, agregar = llamadas
        self.assertEqual(quitar[0], [
            str(exe), "mcp", "remove", "--scope", "user", "guyrapu"])
        self.assertEqual(agregar[0], [
            str(exe), "mcp", "add", "--scope", "user", "guyrapu",
            "--", *self.comando])
        for _argumentos, opciones in llamadas:
            self.assertEqual(opciones["tope_segundos"], 60)
            self.assertIs(opciones["stdin"], subprocess.DEVNULL)
            self.assertIs(opciones["stdout"], subprocess.DEVNULL)
            self.assertIs(opciones["stderr"], subprocess.DEVNULL)
            self.assertEqual(opciones["cwd"], paths.carpeta_instalacion())
            self.assertNotIn("shell", opciones)
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        self.assertEqual(datos["ajena"], 1)
        self.assertEqual(
            datos["mcpServers"]["guyrapu"]["command"], self.comando[0])
        self.assertEqual(
            clientes_equipo.estado("claude_code").codigo,
            clientes_equipo.CON_ESTA_ORDEN)

    def test_codex_agrega_y_quita_con_su_orden(self):
        exe = self.crear_ejecutable("codex")
        ruta = rutas_clientes_ia.codex_archivo()
        llamadas = []

        def fake_ejecutar(argumentos, **opciones):
            llamadas.append(list(argumentos))
            if "remove" in argumentos:
                ruta.unlink(missing_ok=True)
            else:
                despues = argumentos[argumentos.index("--") + 1:]
                argumentos_toml = ", ".join(
                    json.dumps(a) for a in despues[1:])
                ruta.write_text(
                    "[mcp_servers.guyrapu]\n"
                    f"command = {json.dumps(despues[0])}\n"
                    f"args = [{argumentos_toml}]\n",
                    encoding="utf-8")
            return subprocesos.Estado.exito

        with mock.patch.object(subprocesos, "ejecutar",
                               side_effect=fake_ejecutar):
            resultado = clientes_equipo.agregar("codex")
            self.assertTrue(resultado.ok)
            self.assertEqual(llamadas[0], [
                str(exe), "mcp", "add", "guyrapu", "--", *self.comando])
            self.assertEqual(
                clientes_equipo.estado("codex").codigo,
                clientes_equipo.CON_ESTA_ORDEN)
            resultado = clientes_equipo.quitar("codex")
        self.assertTrue(resultado.ok)
        self.assertEqual(resultado.texto, "Guyrapu se eliminó de Codex.")
        self.assertEqual(llamadas[1], [
            str(exe), "mcp", "remove", "guyrapu"])
        self.assertEqual(
            clientes_equipo.estado("codex").codigo,
            clientes_equipo.SIN_AGREGAR)

    def test_quitar_sin_entrada_no_ejecuta_ni_toca(self):
        self.crear_ejecutable("claude")
        with mock.patch.object(subprocesos, "ejecutar") as ejecutar:
            resultado = clientes_equipo.quitar("claude_code")
        self.assertTrue(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.QUITADO)
        ejecutar.assert_not_called()

    def test_archivo_invalido_no_se_toca_ni_ejecuta(self):
        self.crear_ejecutable("claude")
        ruta = rutas_clientes_ia.claude_code_archivo()
        original = b'{"mcpServers": {"guyrapu": {}}} // comentario\n'
        ruta.write_bytes(original)
        with mock.patch.object(subprocesos, "ejecutar") as ejecutar:
            resultado = clientes_equipo.agregar("claude_code")
        self.assertFalse(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.A_MANO)
        self.assertIn("pégala a mano", resultado.texto)
        self.assertEqual(ruta.read_bytes(), original)
        ejecutar.assert_not_called()

    def test_fallo_del_proceso_deja_el_archivo_como_estaba(self):
        self.crear_ejecutable("claude")
        ruta = rutas_clientes_ia.claude_code_archivo()
        original = b'{"mcpServers": {}}\n'
        ruta.write_bytes(original)
        with mock.patch.object(
                subprocesos, "ejecutar",
                return_value=subprocesos.Estado.fallo) as ejecutar:
            resultado = clientes_equipo.agregar("claude_code")
        self.assertFalse(resultado.ok)
        self.assertEqual(resultado.codigo, clientes_equipo.ERROR)
        self.assertIn("pégala a mano", resultado.texto)
        self.assertEqual(ruta.read_bytes(), original)
        ejecutar.assert_called_once()


class TestFronteraRealProceso(_BaseOrden):

    def _preparar_path(self, exe):
        return os.pathsep.join({
            str(exe.parent),
            os.environ.get("PATH", ""),
        })

    def test_frontera_real_claude_code_agregar_otra_y_quitar(self):
        if CLAUDE_REAL is None:
            self.skipTest("claude.exe no está instalado")
        with mock.patch.dict(os.environ, {
                "PATH": self._preparar_path(CLAUDE_REAL)}):
            ruta = rutas_clientes_ia.claude_code_archivo()
            ruta.write_text(json.dumps({"ajena": 1}), encoding="utf-8")
            self.assertEqual(
                clientes_equipo.estado("claude_code").codigo,
                clientes_equipo.SIN_AGREGAR)
            self.assertTrue(clientes_equipo.agregar("claude_code").ok)
            self.assertEqual(
                clientes_equipo.estado("claude_code").codigo,
                clientes_equipo.CON_ESTA_ORDEN)
            otra = [r"C:\Ruta con espacios y ñ\Guyrapu.exe", "--mcp"]
            with mock.patch.object(paths, "orden_de_la_app",
                                   return_value=otra[:-1]):
                self.assertEqual(
                    clientes_equipo.estado("claude_code").codigo,
                    clientes_equipo.CON_OTRA_ORDEN)
                self.assertTrue(clientes_equipo.agregar("claude_code").ok)
            self.assertEqual(
                clientes_equipo.estado("claude_code").codigo,
                clientes_equipo.CON_OTRA_ORDEN)
            self.assertTrue(clientes_equipo.agregar("claude_code").ok)
            self.assertEqual(
                clientes_equipo.estado("claude_code").codigo,
                clientes_equipo.CON_ESTA_ORDEN)
            self.assertTrue(clientes_equipo.quitar("claude_code").ok)
            self.assertEqual(
                clientes_equipo.estado("claude_code").codigo,
                clientes_equipo.SIN_AGREGAR)
            self.assertEqual(
                json.loads(ruta.read_text(encoding="utf-8"))["ajena"], 1)

    def test_frontera_real_codex_agregar_otra_y_quitar(self):
        if CODEX_REAL is None:
            self.skipTest("codex.exe no está instalado")
        with mock.patch.dict(os.environ, {
                "PATH": self._preparar_path(CODEX_REAL)}):
            ruta = rutas_clientes_ia.codex_archivo()
            ruta.write_text("ajena = 1\n", encoding="utf-8")
            self.assertEqual(
                clientes_equipo.estado("codex").codigo,
                clientes_equipo.SIN_AGREGAR)
            self.assertTrue(clientes_equipo.agregar("codex").ok)
            self.assertEqual(
                clientes_equipo.estado("codex").codigo,
                clientes_equipo.CON_ESTA_ORDEN)
            otra = [r"C:\Ruta con espacios y ñ\Guyrapu.exe", "--mcp"]
            with mock.patch.object(paths, "orden_de_la_app",
                                   return_value=otra[:-1]):
                self.assertTrue(clientes_equipo.agregar("codex").ok)
            self.assertEqual(
                clientes_equipo.estado("codex").codigo,
                clientes_equipo.CON_OTRA_ORDEN)
            self.assertTrue(clientes_equipo.agregar("codex").ok)
            self.assertEqual(
                clientes_equipo.estado("codex").codigo,
                clientes_equipo.CON_ESTA_ORDEN)
            self.assertTrue(clientes_equipo.quitar("codex").ok)
            self.assertEqual(
                clientes_equipo.estado("codex").codigo,
                clientes_equipo.SIN_AGREGAR)
            self.assertIn("ajena = 1", ruta.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
