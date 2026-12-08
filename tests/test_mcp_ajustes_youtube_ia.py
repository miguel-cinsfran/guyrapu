# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los ajustes de YouTube, descargas e IA que la aplicación de IA
lee y cambia por MCP.

Los valores de las listas salen de las mismas constantes que usa la app.
"""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.ai import ajustes_ia
from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import config_descargas
from guyrapu.core import idioma
from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_aplicar_preferencias
from guyrapu.youtube import emision
from tests.rutas_temporales import redirigir_rutas

CLAVES_YOUTUBE = (
    "transmision.youtube_privacidad", "transmision.youtube_latencia",
    "transmision.youtube_categoria", "transmision.youtube_ninos",
    "transmision.youtube_dvr",
)
CLAVES_IA = (
    "ia.largo", "ia.tiempo_espera", "ia.solo_gratis", "ia.decir_analizando",
)


class Aplicador:
    """Doble que escribe en la config en memoria como la interfaz."""

    def __init__(self, config):
        self.config = config
        self.llamadas = []

    def __call__(self, entrada, texto):
        self.config[entrada.en_memoria] = cat.memoria_desde_ini(entrada, texto)
        self.llamadas.append((entrada.seccion, entrada.clave, texto))


def _contexto(config, aplicador=None, abiertas=False):
    def leer(entrada):
        return config.get(entrada.en_memoria, cat.fabrica(entrada))

    def no_aplicar(_entrada, _texto):
        raise AssertionError("no debía aplicarse")

    return {
        "idioma": "es",
        "leer_ajuste": leer,
        "aplicar_ajuste": aplicador or no_aplicar,
        "preferencias_abiertas": lambda: abiertas,
        "avisar": None,
        "config": lambda: config,
    }


def _listar(argumentos, contexto):
    return json.loads(ajustes_mcp.listar(argumentos, contexto)[0]["text"])


def _filas(categoria, contexto):
    respuesta = _listar({"category": categoria}, contexto)
    grupos = [g for g in respuesta["categories"]
              if g["category"] == categoria]
    return respuesta, {fila["key"]: fila for grupo in grupos
                       for fila in grupo["settings"]}


class Base(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)


class TestListar(Base):

    def test_p1_settings_list_muestra_los_cinco_ajustes_de_youtube(self):
        respuesta, filas = _filas(_("YouTube"), _contexto({}))
        self.assertEqual(tuple(filas), CLAVES_YOUTUBE)
        self.assertNotIn(_("YouTube"), respuesta.get("not_available", []))
        self.assertEqual(filas["transmision.youtube_privacidad"]["values"],
                         list(emision.PRIVACIDADES))
        self.assertEqual(filas["transmision.youtube_latencia"]["values"],
                         list(emision.LATENCIAS))
        self.assertEqual(filas["transmision.youtube_categoria"]["values"],
                         [identificador for identificador, _texto
                          in emision.CATEGORIAS])
        self.assertEqual(filas["transmision.youtube_ninos"]["values"],
                         ["true", "false"])
        self.assertEqual(filas["transmision.youtube_dvr"]["values"],
                         ["true", "false"])

    def test_p1_el_catalogo_no_se_separa_de_emision(self):
        # Las opciones son literales para no cerrar un import circular con
        # config: esta prueba vigila que sigan iguales a las de emision.
        self.assertEqual(cat.ajuste("transmision", "youtube_privacidad").opciones,
                         emision.PRIVACIDADES)
        self.assertEqual(cat.ajuste("transmision", "youtube_latencia").opciones,
                         emision.LATENCIAS)
        self.assertEqual(
            cat.ajuste("transmision", "youtube_categoria").opciones,
            tuple(identificador for identificador, _texto
                  in emision.CATEGORIAS))

    def test_p2_settings_list_muestra_enumerar_en_descargas(self):
        respuesta, filas = _filas(_("Descargas"), _contexto({}))
        self.assertEqual(tuple(filas), ("descargas.enumerar",))
        self.assertNotIn(_("Descargas"), respuesta.get("not_available", []))
        self.assertEqual(filas["descargas.enumerar"]["values"],
                         ["true", "false"])

    def test_p3_settings_list_muestra_los_cuatro_ajustes_de_ia(self):
        respuesta, filas = _filas(_("Inteligencia artificial"), _contexto({}))
        self.assertEqual(tuple(filas), CLAVES_IA)
        self.assertNotIn(_("Inteligencia artificial"),
                         respuesta.get("not_available", []))
        self.assertEqual(filas["ia.largo"]["values"], list(ajustes_ia.LARGOS))
        self.assertEqual(filas["ia.tiempo_espera"]["range"],
                         [ajustes_ia.TIEMPO_MINIMO, ajustes_ia.TIEMPO_MAXIMO])
        self.assertEqual(filas["ia.solo_gratis"]["values"], ["true", "false"])
        self.assertEqual(filas["ia.decir_analizando"]["values"],
                         ["true", "false"])

    def test_p3_el_catalogo_no_se_separa_de_los_ajustes_de_ia(self):
        # Las opciones salen de conversacion para no cerrar un import circular,
        # y el rango son literales: esta prueba vigila que sigan iguales a
        # los que usa la app al consultar.
        self.assertEqual(cat.ajuste("ia", "largo").opciones,
                         ajustes_ia.LARGOS)
        self.assertEqual(
            cat.rango("ia", "tiempo_espera"),
            (ajustes_ia.TIEMPO_MINIMO, ajustes_ia.TIEMPO_MAXIMO))


class TestAplicar(Base):
    """El aplicador real escribe el ini y el valor vale en el siguiente uso."""

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.datos = Path(self._tmp.name)
        (self.datos / "config.ini").write_text(
            "[transmision]\nyoutube_privacidad = unlisted\n\n"
            "[descargas]\nenumerar = false\n", encoding="utf-8")
        self._redirigir = redirigir_rutas(self.datos)
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.frame = SimpleNamespace(_config={})

    def _ini(self):
        return (self.datos / "config.ini").read_text(encoding="utf-8")

    def _contexto(self):
        return _contexto(
            self.frame._config,
            aplicador=lambda entrada, texto:
                gui_aplicar_preferencias.aplicar_ajuste(
                    self.frame, entrada, texto))

    def _aplicar_a_mano(self, clave, texto):
        entrada = cat.ajuste(*clave.split(".", 1))
        with mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"):
            return gui_aplicar_preferencias.aplicar_ajuste(
                self.frame, entrada, texto)

    def test_p4_ia_largo_escribe_el_ini_y_la_siguiente_consulta_lo_lee(self):
        self._aplicar_a_mano("ia.largo", "corta")
        self.assertIn("largo = corta", self._ini())
        self.assertEqual(
            ajustes_ia.leer(self.datos / "config.ini").largo, "corta")

    def test_p4_youtube_privacidad_queda_en_la_config_en_memoria(self):
        self._aplicar_a_mano("transmision.youtube_privacidad", "private")
        self.assertIn("youtube_privacidad = private", self._ini())
        self.assertEqual(
            self.frame._config["transmision_youtube_privacidad"], "private")

    def test_p4_descargas_enumerar_lo_lee_la_siguiente_descarga(self):
        self._aplicar_a_mano("descargas.enumerar", "true")
        self.assertIn("enumerar = true", self._ini())
        self.assertIs(config_descargas.obtener_opciones_descarga()["enumerar"],
                      True)

    def test_p4_rechaza_fuera_de_lista_y_fuera_de_rango_sin_escribir(self):
        contexto = self._contexto()
        antes = self._ini()
        with mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"):
            for clave, valor in (
                    ("ia.largo", "enorme"),
                    ("ia.tiempo_espera", "400"),
                    ("ia.tiempo_espera", "4"),
                    ("transmision.youtube_privacidad", "secreta")):
                with self.subTest(clave=clave, valor=valor):
                    with self.assertRaises(ValueError):
                        ajustes_mcp.cambiar(
                            {"key": clave, "value": valor}, contexto)
        self.assertEqual(self._ini(), antes)


def _(texto):
    return idioma._(texto)


if __name__ == "__main__":
    unittest.main()
