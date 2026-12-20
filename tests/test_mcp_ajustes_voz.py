# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los ajustes de voz que la aplicación de IA lee y cambia.

El contexto trae las listas del momento, como las trae la interfaz, para que
el catálogo siga siendo puro y la IA no vuelva a listar motores por su cuenta.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import idioma
from guyrapu.core.ajuste import (
    FUENTE_DISENOS_CHAT, FUENTE_MODELOS_IA, FUENTE_PROVEEDORES_IA)

from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_aplicar_preferencias
from tests.rutas_temporales import redirigir_rutas

CLAVES = (
    "voz.motor", "voz.voz", "voz.velocidad_voz", "voz.volumen", "voz.tono",
    "voz.motor_secundaria", "voz.voz_secundaria",
    "voz.velocidad_secundaria", "voz.volumen_secundaria",
    "voz.elevenlabs_tope", "voz.elevenlabs_solo_importantes",
)
ROTULOS = (
    "Motor de voz", "Voz principal", "Velocidad de la voz",
    "Volumen de la voz", "Tono de la voz", "Motor de la voz secundaria",
    "Voz secundaria", "Velocidad de la voz secundaria",
    "Volumen de la voz secundaria", "Límite de caracteres de ElevenLabs",
    "Solo lo importante con ElevenLabs",
)
MOTORES = ("sapi", "onecore")
VOCES = ("Voz A", "Voz B")


class Aplicador:
    """Doble que escribe en la config en memoria como la interfaz."""

    def __init__(self, config):
        self.config = config
        self.llamadas = []

    def __call__(self, entrada, texto):
        self.config[entrada.en_memoria] = cat.memoria_desde_ini(entrada, texto)
        self.llamadas.append((entrada.seccion, entrada.clave, texto))


def _contexto(config, aplicador=None, *, motores=MOTORES, voces=VOCES,
              voces_secundaria=None, sin_voces=(), avisos=None):
    fuentes = {
        cat.FUENTE_MOTORES_PRINCIPAL: list(motores),
        cat.FUENTE_MOTORES_SECUNDARIA: [""] + list(motores),
        cat.FUENTE_VOCES_PRINCIPAL: list(voces),
        cat.FUENTE_VOCES_SECUNDARIA: list(
            voces_secundaria if voces_secundaria is not None
            else ("",) + tuple(voces)),
        FUENTE_PROVEEDORES_IA: [],
        FUENTE_MODELOS_IA: [],
        FUENTE_DISENOS_CHAT: ["tarjetas", "subtitulos", "burbujas"],
    }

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
        "aplicar_ajuste": aplicador or no_aplicar,
        "preferencias_abiertas": lambda: False,
        "avisar": (avisos.append if avisos is not None else None),
        "config": lambda: config,
        "fuentes_del_momento": lambda entrada: fuentes[entrada.fuente],
        "voces_del_motor": lambda motor: (
            [] if motor in sin_voces else list(voces)),
    }


def _listar(argumentos, contexto):
    return json.loads(ajustes_mcp.listar(argumentos, contexto)[0]["text"])


def _filas(contexto):
    grupos = _listar({}, contexto)["categories"]
    return {fila["key"]: fila for grupo in grupos for fila in grupo["settings"]}


def _deshacer(texto):
    return json.loads(re.search(r"settings_set with: (\{.*\})", texto).group(1))


class Base(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)


class TestListarVoces(Base):

    def test_p1_settings_list_muestra_las_once_claves_en_la_categoria(self):
        respuesta = _listar({"category": _("Voces")}, _contexto({}))
        grupos = [g for g in respuesta["categories"]
                  if g["category"] == _("Voces")]
        self.assertEqual(len(grupos), 1)
        filas = grupos[0]["settings"]
        self.assertEqual(tuple(f["key"] for f in filas), CLAVES)
        self.assertEqual(tuple(f["label"] for f in filas), ROTULOS)
        self.assertNotIn(_("Voces"), respuesta.get("not_available", []))

    def test_p1_las_filas_son_cambiables_y_tienen_su_valor_actual(self):
        config = {"motor": "sapi", "voz": "Voz A", "velocidad_voz": 80,
                  "volumen": 0.8, "tono": 60, "motor_secundaria": "onecore",
                  "voz_secundaria": "Voz B", "velocidad_secundaria": 70,
                  "volumen_secundaria": 0.5, "elevenlabs_tope": 30000,
                  "elevenlabs_solo_importantes": True}
        filas = _filas(_contexto(config))
        for clave in CLAVES:
            with self.subTest(clave=clave):
                self.assertNotIn("changeable", filas[clave])
        self.assertEqual(filas["voz.velocidad_voz"]["current"], "80")
        self.assertEqual(filas["voz.volumen"]["current"], "80")
        self.assertEqual(filas["voz.volumen_secundaria"]["current"], "50")
        self.assertEqual(filas["voz.elevenlabs_solo_importantes"]["current"],
                         "true")

    def test_p3_las_listas_vienen_del_momento_y_no_del_catalogo(self):
        for clave in ("voz.voz", "voz.voz_secundaria", "voz.motor",
                      "voz.motor_secundaria"):
            seccion, nombre = clave.split(".", 1)
            self.assertIsNone(cat.ajuste(seccion, nombre).opciones)
        filas = _filas(_contexto({}))
        self.assertEqual(filas["voz.voz"]["values"], ["Voz A", "Voz B"])
        self.assertEqual(filas["voz.voz_secundaria"]["values"],
                         ["", "Voz A", "Voz B"])
        otras = _filas(_contexto({}, voces=("Voz C",)))
        self.assertEqual(otras["voz.voz"]["values"], ["Voz C"])


class TestCambiarVoces(Base):

    def setUp(self):
        super().setUp()
        self.config = {"motor": "sapi", "voz": "Voz A", "velocidad_voz": 50,
                       "volumen": 1.0, "tono": 50}
        self.aplicador = Aplicador(self.config)
        self.avisos = []

    def _contexto(self, **cambios):
        opciones = {"aplicador": self.aplicador, "avisos": self.avisos}
        opciones.update(cambios)
        return _contexto(self.config, **opciones)

    def test_p2_la_escala_de_velocidad_volumen_y_tono_es_la_de_preferencias(self):
        contexto = self._contexto()
        ajustes_mcp.cambiar({"key": "voz.velocidad_voz", "value": "80"},
                            contexto)
        ajustes_mcp.cambiar({"key": "voz.volumen", "value": "80"}, contexto)
        ajustes_mcp.cambiar({"key": "voz.tono", "value": "75"}, contexto)
        self.assertEqual(self.config["velocidad_voz"], 80)
        self.assertEqual(self.config["volumen"], 0.8)
        self.assertEqual(self.config["tono"], 75)
        self.assertEqual(self.aplicador.llamadas, [
            ("voz", "velocidad_voz", "80"),
            ("voz", "volumen", "0.80"),
            ("voz", "tono", "75")])
        self.assertEqual(_filas(contexto)["voz.volumen"]["current"], "80")

    def test_p2_el_volumen_secundario_va_en_la_misma_escala(self):
        self.config.update(volumen_secundaria=1.0, velocidad_secundaria=50)
        ajustes_mcp.cambiar(
            {"key": "voz.volumen_secundaria", "value": "80"}, self._contexto())
        self.assertEqual(self.config["volumen_secundaria"], 0.8)

    def test_p2_los_ajustes_de_elevenlabs_se_lean_y_se_cambian(self):
        self.config.update(elevenlabs_tope=30000,
                           elevenlabs_solo_importantes=False)
        contexto = self._contexto()
        ajustes_mcp.cambiar({"key": "voz.elevenlabs_tope", "value": "5000"},
                            contexto)
        ajustes_mcp.cambiar(
            {"key": "voz.elevenlabs_solo_importantes", "value": "true"},
            contexto)
        self.assertEqual(self.config["elevenlabs_tope"], 5000)
        self.assertIs(self.config["elevenlabs_solo_importantes"], True)

    def test_p4_rechaza_una_voz_ausente_sin_escribir(self):
        with self.assertRaises(ValueError) as error:
            ajustes_mcp.cambiar({"key": "voz.voz", "value": "Voz Z"},
                                self._contexto())
        self.assertIn("Voz A", str(error.exception))
        self.assertIn("Voz B", str(error.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p4_rechaza_un_motor_sin_voces_en_este_equipo(self):
        with self.assertRaises(ValueError):
            ajustes_mcp.cambiar(
                {"key": "voz.motor", "value": "onecore"},
                self._contexto(sin_voces=("onecore",)))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p4_el_motor_vacio_de_la_secundaria_se_acepta(self):
        self.config["motor_secundaria"] = "onecore"
        ajustes_mcp.cambiar(
            {"key": "voz.motor_secundaria", "value": ""}, self._contexto())
        self.assertEqual(self.config["motor_secundaria"], "")

    def test_p5_elevenlabs_no_se_ofrece_y_se_rechaza_con_el_motivo(self):
        filas = _filas(self._contexto())
        self.assertNotIn("elevenlabs", filas["voz.motor"]["values"])
        self.assertNotIn("elevenlabs", filas["voz.motor_secundaria"]["values"])
        for clave in ("voz.motor", "voz.motor_secundaria"):
            with self.subTest(clave=clave):
                with self.assertRaises(ValueError) as error:
                    ajustes_mcp.cambiar({"key": clave, "value": "elevenlabs"},
                                        self._contexto())
                self.assertIn("Preferences", str(error.exception))
                self.assertIn("Voices", str(error.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p6_el_cambio_se_aplica_y_se_avisa_una_sola_vez(self):
        ajustes_mcp.cambiar({"key": "voz.voz", "value": "Voz B"},
                            self._contexto())
        self.assertEqual(self.aplicador.llamadas,
                         [("voz", "voz", "Voz B")])
        self.assertEqual(len(self.avisos), 1)
        self.assertIn("Voz principal", self.avisos[0])
        self.assertIn("Voz B", self.avisos[0])

    def test_p7_la_respuesta_devuelve_el_valor_anterior_para_deshacer(self):
        partes = ajustes_mcp.cambiar(
            {"key": "voz.velocidad_voz", "value": "80"}, self._contexto())
        vote = _deshacer(partes[0]["text"])
        self.assertEqual(vote, {"key": "voz.velocidad_voz", "value": "50"})

    def test_p7_el_deshacer_del_volumen_va_en_la_escala_mostrada(self):
        partes = ajustes_mcp.cambiar(
            {"key": "voz.volumen", "value": "80"}, self._contexto())
        texto = partes[0]["text"]
        self.assertEqual(_deshacer(texto)["value"], "100")
        self.assertNotIn("0.80", texto)

    def test_p2_el_volumen_no_acepta_el_texto_del_ini(self):
        with self.assertRaises(ValueError):
            ajustes_mcp.cambiar(
                {"key": "voz.volumen", "value": "0.5"}, self._contexto())
        self.assertEqual([], self.aplicador.llamadas)


class TestAplicadorReal(Base):

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        (Path(self._tmp.name) / "config.ini").write_text(
            "[voz]\nvolumen = 0.80\nvelocidad_voz = 50\nvoz = Voz A\n",
            encoding="utf-8")
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.frame = SimpleNamespace(
            _config={"volumen": 0.8, "velocidad_voz": 50, "voz": "Voz A"},
            _voces_menu=["Voz A", "Voz B"])

    def _ini(self):
        return (Path(self._tmp.name) / "config.ini").read_text(encoding="utf-8")

    def test_p2_el_ini_guarda_0_80_la_memoria_0_8_y_se_muestra_80(self):
        with mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"):
            entrada = cat.ajuste("voz", "volumen")
            self.assertEqual(gui_aplicar_preferencias.leer_ajuste(
                self.frame, entrada), 80)
            self.assertEqual(gui_aplicar_preferencias.aplicar_ajuste(
                self.frame, entrada, "0.80"), 80)
            self.assertEqual(self.frame._config["volumen"], 0.8)
        self.assertIn("volumen = 0.80", self._ini())

    def test_p7_deshacer_el_volumen_y_la_voz_deja_el_ini_y_la_memoria(self):
        contexto = _contexto(
            self.frame._config,
            aplicador=lambda entrada, texto: (
                gui_aplicar_preferencias.aplicar_ajuste(
                    self.frame, entrada, texto)),
            avisos=[])
        with mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"):
            for clave, nuevo, ini_nuevo, ini_viejo, memoria in (
                    ("voz.volumen", "100", "1.00", "0.80", 0.8),
                    ("voz.voz", "Voz B", "Voz B", "Voz A", "Voz A")):
                with self.subTest(clave=clave):
                    partes = ajustes_mcp.cambiar(
                        {"key": clave, "value": nuevo}, contexto)
                    self.assertIn(ini_nuevo, self._ini())
                    vote = _deshacer(partes[0]["text"])
                    self.assertEqual(
                        vote["value"],
                        "80" if clave == "voz.volumen" else "Voz A")
                    ajustes_mcp.cambiar(vote, contexto)
                    self.assertIn(ini_viejo, self._ini())
                    self.assertEqual(
                        self.frame._config[
                            "volumen" if clave == "voz.volumen" else "voz"],
                        memoria)


def _(texto):
    return idioma._(texto)


if __name__ == "__main__":
    unittest.main()
