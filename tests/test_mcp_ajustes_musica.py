# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los ajustes de los pedidos de música que la aplicación de IA
lee y cambia, con los mismos valores y rangos que Preferencias, Música."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import config_musica
from guyrapu.core import idioma
from guyrapu.interaction import pedido_musica
from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_aplicar_preferencias
from tests.rutas_temporales import redirigir_rutas

CLAVES = (
    "musica.pedidos_donde", "musica.pedidos_duracion",
    "musica.pedidos_persona", "musica.pedidos_total",
    "musica.pedidos_responder", "musica.pedidos_bloquear",
)
ROTULOS = (
    "Reproducir pedidos", "Duración máxima de un pedido, en minutos",
    "Pedidos pendientes por persona", "Pedidos pendientes en total",
    "Responder en el chat cuando un pedido no se agrega",
    "Rechazar temas con palabras bloqueadas",
)
NO_BUSCAR = lambda *_args, **_kwargs: (_ for _ in ()).throw(
    AssertionError("no debía buscar"))


def _contexto(config, aplicar=None):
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
        "aplicar_ajuste": aplicar or no_aplicar,
        "preferencias_abiertas": lambda: False,
        "avisar": None,
        "config": lambda: config,
    }


def _listar(argumentos, contexto):
    return json.loads(ajustes_mcp.listar(argumentos, contexto)[0]["text"])


def _filas(contexto):
    grupos = _listar({}, contexto)["categories"]
    return [fila for grupo in grupos for fila in grupo["settings"]]


class Base(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)


class TestListarMusica(Base):

    def test_p1_settings_list_muestra_las_seis_claves_de_pedidos(self):
        grupos = [g for g in _listar(
            {"category": idioma._("Música")}, _contexto({}))["categories"]]
        self.assertEqual(len(grupos), 1)
        filas = grupos[0]["settings"]
        claves = [fila["key"] for fila in filas]
        self.assertTrue(set(CLAVES) <= set(claves))
        self.assertEqual(tuple(claves[-len(CLAVES):]), CLAVES)
        por_clave = {fila["key"]: fila for fila in filas}
        self.assertEqual(tuple(por_clave[c]["label"] for c in CLAVES), ROTULOS)

    def test_p1_las_seis_traen_su_tipo_su_valor_y_su_rango(self):
        filas = {fila["key"]: fila for fila in _filas(_contexto({}))}
        donde = filas["musica.pedidos_donde"]
        self.assertEqual(donde["type"], "string")
        self.assertEqual(donde["values"], list(config_musica.PEDIDOS_DONDES))
        self.assertEqual(filas["musica.pedidos_duracion"]["type"], "integer")
        self.assertEqual(filas["musica.pedidos_duracion"]["range"], [1, 60])
        self.assertEqual(filas["musica.pedidos_persona"]["range"], [1, 10])
        self.assertEqual(filas["musica.pedidos_total"]["range"], [1, 50])
        for clave in ("musica.pedidos_responder", "musica.pedidos_bloquear"):
            with self.subTest(clave=clave):
                self.assertEqual(filas[clave]["type"], "boolean")
                self.assertEqual(filas[clave]["values"], ["true", "false"])
        for clave in CLAVES:
            with self.subTest(clave=clave):
                self.assertEqual(
                    filas[clave]["category"], idioma._("Música"))
                self.assertNotIn("changeable", filas[clave])


class TestCambiarMusica(Base):

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.datos = Path(self._tmp.name)
        (self.datos / "config.ini").write_text(
            "[musica]\npedidos_donde = continuacion\npedidos_duracion = 10\n"
            "pedidos_persona = 2\npedidos_total = 10\n"
            "pedidos_responder = true\npedidos_bloquear = true\n",
            encoding="utf-8")
        self._redirigir = redirigir_rutas(self.datos)
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.frame = SimpleNamespace(_config={
            "musica_pedidos_donde": "continuacion",
            "musica_pedidos_duracion": 10,
            "musica_pedidos_persona": 2,
            "musica_pedidos_total": 10,
            "musica_pedidos_responder": True,
            "musica_pedidos_bloquear": True,
        })
        self.avisos = []

        def aplicar(entrada, texto):
            return gui_aplicar_preferencias.aplicar_ajuste(
                self.frame, entrada, texto)

        self.contexto = _contexto(self.frame._config, aplicar=aplicar)
        self.contexto["avisar"] = self.avisos.append

    def _ini(self):
        return (self.datos / "config.ini").read_text(encoding="utf-8")

    def _cambiar(self, clave, valor):
        with mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios"):
            return ajustes_mcp.cambiar(
                {"key": clave, "value": valor}, self.contexto)

    def test_p2_un_numero_escribe_el_ini_y_la_memoria(self):
        self._cambiar("musica.pedidos_persona", "5")
        self.assertIn("pedidos_persona = 5", self._ini())
        self.assertEqual(self.frame._config["musica_pedidos_persona"], 5)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn("Pedidos pendientes por persona", self.avisos[0])
        filas = {fila["key"]: fila for fila in _filas(self.contexto)}
        self.assertEqual(filas["musica.pedidos_persona"]["current"], "5")

    def test_p2_una_casilla_escribe_el_ini_y_la_memoria(self):
        self._cambiar("musica.pedidos_responder", "false")
        self.assertIn("pedidos_responder = false", self._ini())
        self.assertIs(self.frame._config["musica_pedidos_responder"], False)

    def test_p2_un_numero_fuera_de_rango_se_rechaza_sin_escribir(self):
        for clave, valor in (("musica.pedidos_duracion", "61"),
                             ("musica.pedidos_persona", "0"),
                             ("musica.pedidos_total", "51")):
            with self.subTest(clave=clave, valor=valor):
                with self.assertRaises(ValueError):
                    self._cambiar(clave, valor)
        self.assertNotIn("pedidos_duracion = 61", self._ini())
        self.assertEqual(self.frame._config["musica_pedidos_persona"], 2)

    def test_p2_pedidos_donde_rechaza_lo_que_no_esta_y_acepta_la_lista(self):
        with self.assertRaises(ValueError) as error:
            self._cambiar("musica.pedidos_donde", "otro")
        self.assertIn("final", str(error.exception))
        self.assertNotIn("pedidos_donde = otro", self._ini())
        self.assertEqual(self.frame._config["musica_pedidos_donde"],
                         "continuacion")
        self._cambiar("musica.pedidos_donde", "ahora")
        self.assertIn("pedidos_donde = ahora", self._ini())
        self.assertEqual(self.frame._config["musica_pedidos_donde"], "ahora")


class TestCambioSinReiniciar(Base):

    def test_p3_el_siguiente_pedido_usa_el_cupo_nuevo(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[musica]\npedidos_persona = 2\n", encoding="utf-8")
            with redirigir_rutas(Path(tmp)):
                frame = SimpleNamespace(_config={"musica_pedidos_persona": 2})
                entrada = cat.ajuste("musica", "pedidos_persona")
                with mock.patch.object(
                        gui_aplicar_preferencias, "aplicar_cambios"):
                    gui_aplicar_preferencias.aplicar_ajuste(
                        frame, entrada, "1")
                self.assertEqual(
                    frame._config["musica_pedidos_persona"], 1)
                ajustes = pedido_musica.ajustes_de(frame._config)
                pendientes = (pedido_musica.Pendiente(
                    ("youtube", "C1"),
                    "https://www.youtube.com/watch?v=abc123"),)
                pedido = pedido_musica.resolver(
                    "otra cosa", NO_BUSCAR, NO_BUSCAR, ajustes=ajustes,
                    pendientes=pendientes, persona=("youtube", "C1"))
                self.assertIsNone(pedido.tema)
                self.assertEqual(pedido.motivo,
                                 "ya tiene 1 pedidos pendientes")


if __name__ == "__main__":
    unittest.main()
