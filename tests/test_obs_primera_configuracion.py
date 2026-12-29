# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la configuración inicial de OBS sobre carpetas temporales."""

import configparser
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.obs import obs_activacion
from guyrapu.obs import obs_primera_configuracion


class BaseConfiguracion(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.appdata = Path(self._tmp.name)
        self.obs = self.appdata / "obs-studio"
        self.user = self.obs / "user.ini"
        self.global_ini = self.obs / "global.ini"
        self.config = (self.obs / "plugin_config" / "obs-websocket"
                       / "config.json")
        parche = mock.patch.dict(os.environ, {"APPDATA": str(self.appdata)})
        parche.start()
        self.addCleanup(parche.stop)

    def _escribir(self, ruta, datos):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(datos)

    def _config_apagada(self):
        return {
            "alerts_enabled": True,
            "auth_required": True,
            "first_load": False,
            "server_enabled": False,
            "server_password": "secreto-de-prueba",
            "server_port": 4456,
        }


class TestPrimeraConfiguracion(BaseConfiguracion):

    def test_sin_configuracion_escribe_config_y_user_ini(self):
        with self.assertLogs("guyrapu", level="DEBUG") as registro:
            resultado = obs_primera_configuracion.preparar()

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertTrue(self.config.is_file())
        datos = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertTrue(datos["server_enabled"])
        self.assertEqual(datos["server_port"], 4455)
        self.assertTrue(datos["auth_required"])
        self.assertFalse(datos["alerts_enabled"])
        self.assertFalse(datos["first_load"])
        password = datos["server_password"]
        self.assertEqual(len(password), 16)
        self.assertTrue(password.isalnum())
        self.assertTrue(self.user.is_file())
        self.assertFalse(self.global_ini.exists())
        lector = configparser.ConfigParser()
        lector.read(self.user, encoding="utf-8")
        self.assertTrue(lector.getboolean("General", "FirstRun"))
        texto_registro = "\n".join(registro.output)
        self.assertNotIn(password, texto_registro)
        self.assertNotIn(password, resultado.frase)

    def test_con_archivo_previo_sin_config_escribe_solo_config(self):
        contenido = b"[General]\nFirstRun=false\nAlgo=1\n"
        for nombre in ("user.ini", "global.ini"):
            with self.subTest(archivo=nombre):
                self.user.unlink(missing_ok=True)
                self.global_ini.unlink(missing_ok=True)
                self.config.unlink(missing_ok=True)
                previo = self.obs / nombre
                self._escribir(previo, contenido)

                resultado = obs_primera_configuracion.preparar()

                self.assertTrue(resultado.correcta, resultado.frase)
                self.assertTrue(self.config.is_file())
                self.assertEqual(previo.read_bytes(), contenido)
                otro = self.obs / (
                    "global.ini" if nombre == "user.ini" else "user.ini")
                self.assertFalse(otro.exists())

    def test_con_config_apagado_activa_solo_el_servidor(self):
        ajustes = self._config_apagada()
        self._escribir(self.config, json.dumps(ajustes).encode("utf-8"))
        user_previo = b"[General]\nFirstRun=false\n"
        extra_previo = b"otro archivo intacto\n"
        self._escribir(self.user, user_previo)
        self._escribir(self.global_ini, b"[General]\nIdioma=es\n")
        self._escribir(self.obs / "basic" / "perfil.txt", extra_previo)
        global_previo = self.global_ini.read_bytes()

        with mock.patch.object(obs_primera_configuracion.obs_activacion,
                               "activar_servidor",
                               wraps=obs_activacion.activar_servidor) as activar:
            resultado = obs_primera_configuracion.preparar()

        self.assertTrue(resultado.correcta, resultado.frase)
        activar.assert_called_once_with(self.config)
        datos = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertTrue(datos["server_enabled"])
        for clave in ("alerts_enabled", "auth_required", "first_load",
                      "server_password", "server_port"):
            self.assertEqual(datos[clave], ajustes[clave])
        self.assertEqual(self.user.read_bytes(), user_previo)
        self.assertEqual(self.global_ini.read_bytes(), global_previo)
        self.assertEqual((self.obs / "basic" / "perfil.txt").read_bytes(),
                         extra_previo)

    def test_con_config_encendido_no_toca_nada(self):
        ajustes = dict(self._config_apagada(), server_enabled=True)
        contenido_config = (json.dumps(ajustes, indent=4) + "\n").encode(
            "utf-8")
        self._escribir(self.config, contenido_config)
        user_previo = b"[General]\nFirstRun=false\n"
        self._escribir(self.user, user_previo)

        with mock.patch.object(obs_primera_configuracion.obs_activacion,
                               "activar_servidor") as activar:
            resultado = obs_primera_configuracion.preparar()

        self.assertTrue(resultado.correcta, resultado.frase)
        activar.assert_not_called()
        self.assertEqual(self.config.read_bytes(), contenido_config)
        self.assertEqual(self.user.read_bytes(), user_previo)


if __name__ == "__main__":
    unittest.main()
