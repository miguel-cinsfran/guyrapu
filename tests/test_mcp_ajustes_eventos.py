# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los ajustes del directo, la lectura y la cola que cambia la IA.

El contexto trae lo mismo que la interfaz: el valor en memoria y la función
que escribe el ini y lo aplica. Así se comprueba el cableado completo, sin
abrir Preferencias ni crear controles.
"""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import avisos_tiktok
from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import idioma
from guyrapu.core import lectura_eventos
from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_aplicar_preferencias
from tests.rutas_temporales import redirigir_rutas

CLAVES = (
    "eventos.superchat", "eventos.miembro", "eventos.entrada",
    "eventos.me_gusta", "eventos.seguir", "eventos.compartir",
    "eventos.cofre", "eventos.encuesta", "eventos.meta",
    "eventos.batalla", "eventos.comando",
)
ROTULOS = (
    "Aviso de Super Chats y regalos", "Aviso de membresías",
    "Aviso de entradas al directo", "Aviso de me gusta",
    "Aviso de seguidores nuevos", "Aviso de directo compartido",
    "Aviso de cofres", "Aviso de encuestas", "Aviso de metas",
    "Aviso de batallas", "Aviso de comandos del chat",
)
MODOS = ("principal", "secundaria", "principal_sin_sonido",
         "secundaria_sin_sonido", "mostrar", "lista", "ocultar")
FORMATOS = ("nombre_mensaje", "mensaje_nombre", "solo_mensaje", "solo_nombre")


def _(texto):
    return idioma._(texto)


def _listar(argumentos, contexto):
    return json.loads(ajustes_mcp.listar(argumentos, contexto)[0]["text"])


def _filas(contexto):
    grupos = _listar({}, contexto)["categories"]
    return {fila["key"]: fila for grupo in grupos for fila in grupo["settings"]}


class Base(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)


class TestListar(Base):

    def test_p1_settings_list_muestra_las_once_claves_y_los_siete_modos(self):
        respuesta = _listar({"category": _("Eventos del directo")}, _contexto({}))
        grupos = [g for g in respuesta["categories"]
                  if g["category"] == _("Eventos del directo")]
        self.assertEqual(len(grupos), 1)
        filas = [f for f in grupos[0]["settings"]
                 if f["key"].startswith("eventos.")]
        self.assertEqual(tuple(f["key"] for f in filas), CLAVES)
        self.assertEqual(tuple(f["label"] for f in filas), ROTULOS)
        for fila in filas:
            with self.subTest(clave=fila["key"]):
                self.assertEqual(fila["values"], list(MODOS))
                self.assertNotIn("changeable", fila)

    def test_p2_settings_list_muestra_el_formato_y_la_estrategia(self):
        filas = _filas(_contexto({}))
        formato = filas["lectura.formato_prefijo"]
        estrategia = filas["cola.estrategia"]
        self.assertEqual(formato["label"], "Formato de lectura")
        self.assertEqual(formato["category"], _("Lectura"))
        self.assertEqual(formato["values"], list(FORMATOS))
        self.assertEqual(estrategia["label"], "Estrategia de la cola")
        self.assertEqual(estrategia["category"], _("Cola de lectura"))
        self.assertEqual(estrategia["values"], ["todas", "limite"])
        self.assertNotIn("changeable", formato)
        self.assertNotIn("changeable", estrategia)


def _contexto(config):
    def leer(entrada):
        if entrada.en_memoria in config:
            return cat.mostrado_desde_memoria(
                entrada, config[entrada.en_memoria])
        return cat.fabrica(entrada)

    def no_aplicar(_entrada, _texto):
        raise AssertionError("no debía aplicarse")

    return {
        "idioma": "es",
        "leer_ajuste": leer,
        "aplicar_ajuste": no_aplicar,
        "preferencias_abiertas": lambda: False,
        "avisar": None,
        "config": lambda: config,
    }


class TestCambiar(Base):

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        (Path(self._tmp.name) / "config.ini").write_text(
            "[eventos]\nsuperchat = principal\n"
            "[lectura]\nformato_prefijo = nombre_mensaje\n"
            "[cola]\nestrategia = limite\n", encoding="utf-8")
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.frame = SimpleNamespace(_config={
            "evento_superchat": "principal",
            "formato_prefijo": "nombre_mensaje",
            "estrategia": "limite",
            "limpiar_emojis": True,
        })
        self.aplicadas = []
        self.avisos = []

    def _ini(self):
        return (Path(self._tmp.name) / "config.ini").read_text(encoding="utf-8")

    def _contexto(self):
        contexto = _contexto(self.frame._config)

        def aplicar(entrada, texto):
            self.aplicadas.append((entrada.seccion, entrada.clave, texto))
            return gui_aplicar_preferencias.aplicar_ajuste(
                self.frame, entrada, texto)

        contexto["aplicar_ajuste"] = aplicar
        contexto["avisar"] = self.avisos.append
        return contexto

    def test_p3_settings_set_escribe_el_ini_y_deja_el_valor_en_memoria(self):
        with mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"):
            for clave, valor, texto, memoria in (
                    ("eventos.superchat", "ocultar", "ocultar",
                     "evento_superchat"),
                    ("lectura.formato_prefijo", "solo_mensaje",
                     "solo_mensaje", "formato_prefijo"),
                    ("cola.estrategia", "todas", "todas", "estrategia")):
                with self.subTest(clave=clave):
                    ajustes_mcp.cambiar(
                        {"key": clave, "value": valor}, self._contexto())
                    self.assertEqual(self.frame._config[memoria], valor)
        self.assertIn("superchat = ocultar", self._ini())
        self.assertIn("formato_prefijo = solo_mensaje", self._ini())
        self.assertIn("estrategia = todas", self._ini())
        self.assertEqual(len(self.avisos), 3)

    def test_p3_rechaza_un_valor_ausente_sin_escribir(self):
        with self.assertRaises(ValueError) as error:
            ajustes_mcp.cambiar(
                {"key": "eventos.superchat", "value": "mal"}, self._contexto())
        self.assertIn("ocultar", str(error.exception))
        self.assertEqual([], self.aplicadas)
        self.assertNotIn("mal", self._ini())

    def test_p4_el_modo_nuevo_rige_en_el_siguiente_evento(self):
        with mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"):
            ajustes_mcp.cambiar(
                {"key": "eventos.superchat", "value": "ocultar"},
                self._contexto())
        self.assertEqual(
            avisos_tiktok.modo_evento(self.frame._config, "superchat"),
            "ocultar")

    def test_p4_el_formato_nuevo_rige_en_el_siguiente_mensaje(self):
        with mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"):
            ajustes_mcp.cambiar(
                {"key": "lectura.formato_prefijo", "value": "solo_mensaje"},
                self._contexto())
        self.assertEqual(
            lectura_eventos.construir_tts(
                "Ana", "Hola", self.frame._config), "Hola")


if __name__ == "__main__":
    unittest.main()
