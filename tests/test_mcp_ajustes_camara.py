# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los ajustes de OBS y de la cámara que la IA lee y cambia.

El contexto trae lo que la interfaz resuelve, como en las pruebas de voz, para
que el catálogo siga siendo puro. La prueba de que el cambio rige sin
reiniciar pasa por `gui_aplicar_preferencias.aplicar_ajuste`.
"""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import idioma
from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_aplicar_preferencias
from tests.rutas_temporales import redirigir_rutas

CLAVES_OBS = (
    "transmision.clips_chat",
    "transmision.clips_chat_espera",
    "transmision.seguir_ventana_activa",
    "transmision.mantener_diseno",
)
CLAVES_CAMARA = (
    "transmision.avisar_encuadre",
    "transmision.camara_invertir",
    "transmision.guia_timbre",
    "transmision.camara_atajos_globales",
    "transmision.escena_atajos_globales",
)
ROTULOS_CAMARA = (
    "Avisar si el rostro queda fuera del encuadre",
    "Invertir izquierda y derecha",
    "Sonido de la guía",
    "Usar atajos de cámara en cualquier aplicación",
    "Describir la escena y consultar a la IA en cualquier aplicación",
)


def _entrada(clave):
    seccion, nombre = clave.split(".", 1)
    return cat.ajuste(seccion, nombre)


def _contexto(config, aplicador=None):
    def leer(entrada):
        return config.get(entrada.en_memoria, cat.fabrica(entrada))

    def no_aplicar(_entrada, _texto):
        raise AssertionError("no debía aplicarse")

    return {
        "idioma": "es",
        "leer_ajuste": leer,
        "aplicar_ajuste": aplicador or no_aplicar,
        "preferencias_abiertas": lambda: False,
        "avisar": None,
        "config": lambda: config,
    }


def _listar(argumentos, contexto):
    return json.loads(ajustes_mcp.listar(argumentos, contexto)[0]["text"])


def _filas(contexto, categoria):
    grupos = [g for g in _listar({"category": _(categoria)}, contexto)["categories"]
              if g["category"] == _(categoria)]
    return grupos[0]["settings"]


class Base(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)


class TestListarObs(Base):

    def test_p1_settings_list_muestra_las_cuatro_claves_de_obs(self):
        contexto = _contexto({})
        filas = _filas(contexto, "OBS")
        claves = [fila["key"] for fila in filas]
        self.assertEqual(claves[-4:], list(CLAVES_OBS))
        espera = next(f for f in filas
                      if f["key"] == "transmision.clips_chat_espera")
        self.assertEqual(espera["range"], [1, 60])
        self.assertNotIn(_("Cámara"),
                         _listar({}, contexto).get("not_available", []))


class TestListarCamara(Base):

    def test_p2_settings_list_muestra_las_cinco_claves_de_camara(self):
        contexto = _contexto({})
        filas = _filas(contexto, "Cámara")
        self.assertEqual(tuple(f["key"] for f in filas), CLAVES_CAMARA)
        self.assertEqual(tuple(f["label"] for f in filas), ROTULOS_CAMARA)
        timbre = next(f for f in filas
                      if f["key"] == "transmision.guia_timbre")
        self.assertEqual(timbre["values"], ["normal", "calido", "8bits"])
        self.assertNotIn(_("Cámara"),
                         _listar({}, contexto).get("not_available", []))


class TestAplicadorReal(Base):
    """settings_set escribe el ini y deja el valor en la config en memoria."""

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.datos = Path(self._tmp.name)

    def _intentar(self, clave, valor):
        (self.datos / "config.ini").write_text(
            "[transmision]\n", encoding="utf-8")
        frame = SimpleNamespace(_config={})
        contexto = _contexto(
            frame._config,
            aplicador=lambda entrada, texto: (
                gui_aplicar_preferencias.aplicar_ajuste(
                    frame, entrada, texto)))
        with redirigir_rutas(self.datos), mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios"):
            ajustes_mcp.cambiar({"key": clave, "value": valor}, contexto)
        return frame, (self.datos / "config.ini").read_text(encoding="utf-8")

    def _ini(self):
        return (self.datos / "config.ini").read_text(encoding="utf-8")

    def test_p3_cada_clave_escribe_el_ini_y_su_nombre_en_memoria(self):
        casos = (
            ("transmision.clips_chat", "false", False),
            ("transmision.clips_chat_espera", "30", 30),
            ("transmision.seguir_ventana_activa", "true", True),
            ("transmision.mantener_diseno", "true", True),
            ("transmision.avisar_encuadre", "true", True),
            ("transmision.camara_invertir", "true", True),
            ("transmision.guia_timbre", "calido", "calido"),
            ("transmision.camara_atajos_globales", "true", True),
            ("transmision.escena_atajos_globales", "false", False),
        )
        for clave, valor, esperado in casos:
            with self.subTest(clave=clave):
                entrada = _entrada(clave)
                frame, ini = self._intentar(clave, valor)
                self.assertEqual(frame._config[entrada.en_memoria], esperado)
                self.assertIn(
                    f"{entrada.clave} = "
                    f"{cat.texto_ini(entrada, esperado)}", ini)

    def test_p3_un_numero_fuera_de_rango_se_rechaza_sin_escribir(self):
        for valor in ("0", "61"):
            with self.subTest(valor=valor):
                (self.datos / "config.ini").write_text(
                    "[transmision]\n", encoding="utf-8")
                frame = SimpleNamespace(_config={})
                contexto = _contexto(
                    frame._config,
                    aplicador=lambda entrada, texto: (
                        gui_aplicar_preferencias.aplicar_ajuste(
                            frame, entrada, texto)))
                with redirigir_rutas(self.datos), mock.patch.object(
                        gui_aplicar_preferencias, "aplicar_cambios"):
                    with self.assertRaises(ValueError):
                        ajustes_mcp.cambiar(
                            {"key": "transmision.clips_chat_espera",
                             "value": valor}, contexto)
                self.assertEqual(frame._config, {})
                self.assertNotIn("clips_chat_espera", self._ini())

    def test_p3_un_timbre_fuera_de_la_lista_se_rechaza_sin_escribir(self):
        frame = SimpleNamespace(_config={})
        contexto = _contexto(
            frame._config,
            aplicador=lambda entrada, texto: (
                gui_aplicar_preferencias.aplicar_ajuste(
                    frame, entrada, texto)))
        (self.datos / "config.ini").write_text(
            "[transmision]\n", encoding="utf-8")
        with redirigir_rutas(self.datos), mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios"):
            with self.assertRaises(ValueError):
                ajustes_mcp.cambiar(
                    {"key": "transmision.guia_timbre", "value": "metal"},
                    contexto)
        self.assertEqual(frame._config, {})
        self.assertNotIn("guia_timbre", self._ini())


class TestEnCaliente(Base):

    def test_p4_avisar_encuadre_se_aplica_sin_reiniciar(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        datos = Path(self._tmp.name)
        (datos / "config.ini").write_text(
            "[transmision]\navisar_encuadre = false\n", encoding="utf-8")
        frame = SimpleNamespace(
            _config={"avisar_encuadre": False},
            _actualizar_vigilante_obs=lambda: None)
        vistos = []
        contexto = _contexto(
            frame._config,
            aplicador=lambda entrada, texto: (
                gui_aplicar_preferencias.aplicar_ajuste(
                    frame, entrada, texto)))
        with redirigir_rutas(datos), \
                mock.patch.object(
                    gui_aplicar_preferencias, "_reconstruir_atajos_y_menu"), \
                mock.patch.object(gui_aplicar_preferencias, "_aplicar_voz"), \
                mock.patch.object(
                    gui_aplicar_preferencias, "_aplicar_ajustes_de_voz"), \
                mock.patch.object(
                    gui_aplicar_preferencias, "_aplicar_interfaz_y_vista"), \
                mock.patch.object(
                    gui_aplicar_preferencias, "_aplicar_reproductor"), \
                mock.patch.object(gui_aplicar_preferencias, "_aplicar_musica"), \
                mock.patch.object(
                    gui_aplicar_preferencias, "_aplicar_recientes"), \
                mock.patch.object(
                    gui_aplicar_preferencias, "_aplicar_camara_atajos"), \
                mock.patch.object(
                    gui_aplicar_preferencias, "_aplicar_escena_atajos"), \
                mock.patch.object(
                    gui_aplicar_preferencias.encuadre_camara,
                    "aplicar_preferencia") as aplicar_preferencia, \
                mock.patch("guyrapu.ui.gui_mcp.sincronizar"):
            aplicar_preferencia.side_effect = lambda f: vistos.append(
                f._config.get("avisar_encuadre"))
            ajustes_mcp.cambiar(
                {"key": "transmision.avisar_encuadre", "value": "true"},
                contexto)
        self.assertIs(frame._config["avisar_encuadre"], True)
        self.assertEqual(vistos, [True])


def _(texto):
    return idioma._(texto)


if __name__ == "__main__":
    unittest.main()
