# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del ayudante MCP por stdio contra un canal real."""

import asyncio
import base64
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters
import mcp_types as types

from guyrapu.core import config
from guyrapu.mcp import atender
from guyrapu.mcp import ayudante
from guyrapu.mcp import puerta
from guyrapu.mcp.canal import Canal
from tests.rutas_temporales import redirigir_rutas

RAIZ = Path(__file__).resolve().parent.parent

_SITE = """\
import os, sys
raiz = os.environ["GUYRAPU_PRUEBAS_RAIZ"]
datos = os.environ["GUYRAPU_PRUEBAS_DATOS"]
sys.path.insert(0, raiz)
from pathlib import Path
from guyrapu.core import paths
paths.carpeta_instalacion = lambda: Path(datos)
paths.carpeta_datos = lambda: Path(datos)
"""


def _entorno(datos, carpeta_python):
    (carpeta_python / "sitecustomize.py").write_text(_SITE, encoding="utf-8")
    entorno = dict(os.environ)
    entorno.update({
        "PYTHONPATH": str(carpeta_python),
        "GUYRAPU_PRUEBAS_RAIZ": str(RAIZ),
        "GUYRAPU_PRUEBAS_DATOS": str(datos),
        "GUYRAPU_IDIOMA": "es",
        "PYTHONWARNINGS": "ignore",
    })
    return entorno


def _parametros(entorno):
    return StdioServerParameters(
        command=sys.executable, args=["main.py", "--mcp"],
        env=entorno, cwd=str(RAIZ))


def _despachar(pedido, plazo):
    return atender.atender(
        pedido, {"version": config.APP_VERSION, "idioma": "es"},
        solo_mirar=lambda: False, plazo=plazo)


async def _usar(cliente):
    lista = await cliente.list_tools()
    estatus = await cliente.call_tool("status_get", {})
    return lista, estatus


async def _solo_estatus(cliente):
    return await cliente.call_tool("status_get", {})


async def _solo_imagen(cliente):
    return await cliente.call_tool("scene_image_get", {})


class TestAyudante(unittest.TestCase):

    def test_initialize_lista_herramientas_y_responde_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            python = Path(tmp) / "python"
            datos.mkdir()
            python.mkdir()
            entorno = _entorno(datos, python)
            clave = puerta.nueva_clave()
            canal = Canal(_despachar, clave)
            puerto = canal.iniciar()
            self.addCleanup(canal.detener)
            with redirigir_rutas(datos):
                puerta.escribir(puerto, clave)
                lista, estatus = asyncio.run(
                    _conectar(entorno, _usar))
        nombres = [herramienta.name for herramienta in lista.tools]
        self.assertEqual(nombres, [
            "status_get", "guide_get", "scene_list", "scene_get",
            "scene_image_get", "scene_description_get", "scene_source_set",
            "scene_undo", "scene_layout_list", "scene_layout_set",
            "scene_arrangement_set", "scene_arrangement_remove",
            "obs_profile_get", "obs_profile_set", "problem_report_get",
            "settings_list", "settings_set",
            "scene_create", "scene_rename", "scene_duplicate",
            "scene_switch", "scene_remove",
            "source_options_get", "source_add", "source_remove",
            "source_rename", "source_capture_set",
            "audio_list", "audio_devices_get", "audio_set",
            "audio_filters_set",
            "camera_background_get", "camera_background_set",
            "music_get", "music_set",
            "interaction_list", "interaction_set", "interaction_remove",
            "poll_live_get", "poll_live_set",
            "checklist_get", "checklist_set",
            "chat_design_preview", "chat_design_list", "chat_design_create",
            "chat_design_set", "chat_design_rename", "chat_design_remove"])
        for herramienta in lista.tools:
            if herramienta.name in ("obs_profile_set", "scene_source_set",
                                    "scene_undo", "scene_layout_set",
                                    "scene_arrangement_set", "scene_create",
                                    "scene_rename", "scene_duplicate",
                                    "scene_switch", "source_add",
                                    "source_rename",
                                    "source_capture_set",
                                    "settings_set", "audio_set",
                                    "audio_filters_set",
                                     "camera_background_set", "music_set",
                                     "interaction_set", "poll_live_set",
                                     "checklist_set",
                                     "chat_design_preview",
                                     "chat_design_create",
                                     "chat_design_set",
                                     "chat_design_rename"):
                self.assertIs(herramienta.annotations.read_only_hint, False)
                self.assertIs(herramienta.annotations.destructive_hint, False)
                continue
            if herramienta.name in ("scene_arrangement_remove",
                                    "scene_remove", "source_remove",
                                    "interaction_remove",
                                    "chat_design_remove"):
                self.assertIs(herramienta.annotations.read_only_hint, False)
                self.assertIs(herramienta.annotations.destructive_hint, True)
                continue
            self.assertIs(herramienta.annotations.read_only_hint, True)
            self.assertIs(herramienta.annotations.destructive_hint, False)
        self.assertIs(estatus.is_error, False)
        texto = estatus.content[0].text
        self.assertIn("Version: " + config.APP_VERSION, texto)
        self.assertIn("Interface language: es", texto)
        self.assertIn("AI may only look:", texto)

    def test_un_ping_responde_mientras_un_tools_call_espera(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            python = Path(tmp) / "python"
            datos.mkdir()
            python.mkdir()
            entorno = _entorno(datos, python)
            entro = threading.Event()
            liberar = threading.Event()

            def lento(pedido, plazo):
                entro.set()
                liberar.wait(10)
                return {"ok": True, "parts": [{"text": "listo"}]}

            clave = puerta.nueva_clave()
            canal = Canal(lento, clave)
            puerto = canal.iniciar()
            self.addCleanup(canal.detener)
            with redirigir_rutas(datos):
                puerta.escribir(puerto, clave)
                demora = asyncio.run(
                    _conectar(entorno,
                              lambda cliente: _ping_mientras(
                                  cliente, entro, liberar),
                              mode="legacy"))
        self.assertIsNotNone(demora, "el pedido no llegó al canal")
        self.assertLess(demora, 2.0)

    def test_una_parte_de_imagen_llega_como_image_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            python = Path(tmp) / "python"
            datos.mkdir()
            python.mkdir()
            entorno = _entorno(datos, python)
            imagen = base64.b64encode(b"JPEG").decode("ascii")

            def despachar(_pedido, _plazo):
                return {"ok": True, "parts": [
                    {"image": imagen, "mime": "image/jpeg"},
                    {"text": "Scene: Juego. 1280x720."},
                ]}

            clave = puerta.nueva_clave()
            canal = Canal(despachar, clave)
            puerto = canal.iniciar()
            self.addCleanup(canal.detener)
            with redirigir_rutas(datos):
                puerta.escribir(puerto, clave)
                respuesta = asyncio.run(_conectar(entorno, _solo_imagen))
        self.assertIs(respuesta.is_error, False)
        self.assertEqual(respuesta.content[0].type, "image")
        self.assertEqual(respuesta.content[0].mime_type, "image/jpeg")
        self.assertEqual(respuesta.content[0].data, imagen)
        self.assertEqual(respuesta.content[1].text, "Scene: Juego. 1280x720.")

    def test_sin_puerta_responde_is_error_y_que_hacer(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            python = Path(tmp) / "python"
            datos.mkdir()
            python.mkdir()
            entorno = _entorno(datos, python)
            estatus = asyncio.run(_conectar(entorno, _solo_estatus))
        self.assertIs(estatus.is_error, True)
        self.assertEqual(estatus.content[0].text, ayudante.CERRADO)

    def test_p1_manda_el_nombre_con_el_que_se_presento_el_cliente(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            python = Path(tmp) / "python"
            datos.mkdir()
            python.mkdir()
            entorno = _entorno(datos, python)
            vistos = []

            def despachar(pedido, plazo):
                vistos.append(pedido)
                return {"ok": True, "parts": [{"text": "eco"}]}

            clave = puerta.nueva_clave()
            canal = Canal(despachar, clave)
            puerto = canal.iniciar()
            self.addCleanup(canal.detener)
            info = types.Implementation(name="claude-code", version="2")
            with redirigir_rutas(datos):
                puerta.escribir(puerto, clave)
                estatus = asyncio.run(
                    _conectar(entorno, _solo_estatus, info=info))
        self.assertIs(estatus.is_error, False)
        self.assertEqual(vistos[0].get("client"), "claude-code")


async def _conectar(entorno, accion, mode="auto", info=None):
    async with Client(
            _parametros(entorno), read_timeout_seconds=30,
            mode=mode, client_info=info) as cliente:
        return await accion(cliente)


async def _ping_mientras(cliente, entro, liberar):
    llamada = asyncio.create_task(cliente.call_tool("status_get", {}))
    try:
        if not await asyncio.to_thread(entro.wait, 5):
            return None
        inicio = time.monotonic()
        await asyncio.wait_for(cliente.send_ping(), timeout=2)
        demora = time.monotonic() - inicio
    finally:
        liberar.set()
    await asyncio.wait_for(llamada, timeout=10)
    return demora


if __name__ == "__main__":
    unittest.main()
