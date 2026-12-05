# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que crean, renombran, duplican y eliminan escenas."""

import copy
import tempfile
import unittest
from pathlib import Path

from guyrapu.mcp import atender
from guyrapu.mcp import herramientas
from guyrapu.mcp import obs_escenas
from guyrapu.obs import obs_cliente
from tests.rutas_temporales import redirigir_rutas
from tests.test_mcp_obs_lectura import _fabricante
from tests.test_obs_panel import elemento

ESCENA = "Escena"
CONTEXTO = {"version": "1.2.3", "idioma": "es", "config": {}}


class DobleEscenas:
    """OBS con escenas de verdad: crea, renombra, duplica y elimina."""

    def __init__(self, escenas=("Escena", "Otra"), escena="Escena",
                 fuentes=None):
        self.escenas = list(escenas)
        self.escena = escena
        self.fuentes = {
            nombre: copy.deepcopy(list((fuentes or {}).get(nombre, ())))
            for nombre in escenas}
        self.llamadas = []
        self.transmitiendo = False
        self.conectado = True
        self._siguiente = 100

    def conectar(self, parada=None):
        self.conectado = True

    def cerrar(self):
        self.conectado = False

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        self.llamadas.append((tipo, datos, parada))
        if tipo == "GetSceneList":
            return {"responseData": {"scenes": [
                {"sceneName": nombre} for nombre in self.escenas]}}
        if tipo == "GetCurrentProgramScene":
            return {"responseData": {"currentProgramSceneName": self.escena}}
        if tipo == "SetCurrentProgramScene":
            self.escena = datos["sceneName"]
            return {"responseData": {}}
        if tipo == "GetStreamStatus":
            return {"responseData": {"outputActive": self.transmitiendo}}
        if tipo == "CreateScene":
            self.escenas.append(datos["sceneName"])
            self.fuentes[datos["sceneName"]] = []
            return {"responseData": {}}
        if tipo == "SetSceneName":
            antes, nombre = datos["sceneName"], datos["newSceneName"]
            self.escenas[self.escenas.index(antes)] = nombre
            self.fuentes[nombre] = self.fuentes.pop(antes)
            if self.escena == antes:
                self.escena = nombre
            return {"responseData": {}}
        if tipo == "RemoveScene":
            nombre = datos["sceneName"]
            self.escenas.remove(nombre)
            self.fuentes.pop(nombre, None)
            return {"responseData": {}}
        if tipo == "GetSceneItemList":
            return {"responseData": {"sceneItems": copy.deepcopy(
                self.fuentes.get(datos["sceneName"], []))}}
        if tipo == "GetInputList":
            return {"responseData": {"inputs": []}}
        if tipo == "DuplicateSceneItem":
            origen = datos["sceneName"]
            original = next(
                item for item in self.fuentes[origen]
                if item["sceneItemId"] == datos["sceneItemId"])
            self._siguiente += 1
            copia = copy.deepcopy(original)
            copia["sceneItemId"] = self._siguiente
            self.fuentes[datos["destinationSceneName"]].append(copia)
            return {"responseData": {"sceneItemId": self._siguiente}}
        if tipo in ("SetSceneItemIndex", "SetSceneItemEnabled"):
            return {"responseData": {}}
        raise AssertionError(f"pedido inesperado: {tipo}")


def _contexto(avisos, cliente=None):
    base = {**CONTEXTO, "avisar": avisos.append}
    if cliente is not None:
        base["client"] = cliente
    return base


def _llamadas(dobles, tipo):
    return [datos for (nombre, datos, _parada) in dobles.llamadas
            if nombre == tipo]


class TestEscenas(unittest.TestCase):

    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporal.cleanup)
        self._redirigir = redirigir_rutas(Path(self._temporal.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_p1_crea_una_escena_vacia_y_avisa(self):
        dobles = DobleEscenas()
        avisos = []
        partes = obs_escenas.crear(
            {"name": "Nueva"}, _contexto(avisos),
            fabricante=_fabricante(dobles))
        self.assertIn("Nueva", dobles.escenas)
        self.assertEqual(dobles.fuentes["Nueva"], [])
        self.assertEqual(_llamadas(dobles, "CreateScene"),
                         [{"sceneName": "Nueva"}])
        self.assertEqual(
            avisos[-1], "Una aplicación de IA creó la escena Nueva.")
        self.assertIn("Nueva", partes[0]["text"])
        self.assertIn("The scenes are:", partes[0]["text"])

    def test_p2_cambia_el_nombre_de_una_escena_y_avisa(self):
        dobles = DobleEscenas()
        avisos = []
        partes = obs_escenas.renombrar(
            {"scene": "Otra", "name": "Renombrada"}, _contexto(avisos),
            fabricante=_fabricante(dobles))
        self.assertIn("Renombrada", dobles.escenas)
        self.assertNotIn("Otra", dobles.escenas)
        self.assertEqual(_llamadas(dobles, "SetSceneName"),
                         [{"sceneName": "Otra", "newSceneName": "Renombrada"}])
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA cambió el nombre de la escena Otra a "
            "Renombrada.")
        self.assertIn("Renombrada", partes[0]["text"])

    def test_p3_duplica_una_escena_con_sus_fuentes_y_avisa(self):
        fuentes = {"Escena": [elemento(1, "Camara", 0),
                              elemento(2, "Juego", 1)]}
        dobles = DobleEscenas(fuentes=fuentes)
        avisos = []
        obs_escenas.duplicar(
            {"scene": "Escena", "name": "Escena - copia"}, _contexto(avisos),
            fabricante=_fabricante(dobles))
        self.assertIn("Escena - copia", dobles.escenas)
        self.assertEqual(
            [item["sourceName"]
             for item in dobles.fuentes["Escena - copia"]],
            ["Camara", "Juego"])
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA duplicó la escena Escena como "
            "Escena - copia.")

    def test_p4_elimina_una_escena_y_avisa(self):
        dobles = DobleEscenas()
        avisos = []
        partes = obs_escenas.eliminar(
            {"scene": "Otra"}, _contexto(avisos),
            fabricante=_fabricante(dobles))
        self.assertNotIn("Otra", dobles.escenas)
        self.assertEqual(_llamadas(dobles, "RemoveScene"),
                         [{"sceneName": "Otra"}])
        self.assertEqual(
            avisos[-1], "Una aplicación de IA eliminó la escena Otra.")
        self.assertIn("Otra", partes[0]["text"])

    def test_p4_nunca_elimina_la_unica_escena(self):
        dobles = DobleEscenas(escenas=("Sola",), escena="Sola")
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            obs_escenas.eliminar(
                {"scene": "Sola"}, _contexto([]),
                fabricante=_fabricante(dobles))
        self.assertIn("only", str(contexto.exception))
        self.assertEqual(_llamadas(dobles, "RemoveScene"), [])

    def test_p5_rechaza_nombre_vacio_o_repetido(self):
        casos = (
            (obs_escenas.crear, {"name": ""}, "CreateScene"),
            (obs_escenas.crear, {"name": "Otra"}, "CreateScene"),
            (obs_escenas.duplicar,
             {"scene": "Escena", "name": "Otra"}, "CreateScene"),
            (obs_escenas.duplicar,
             {"scene": "Escena", "name": " "}, "CreateScene"),
            (obs_escenas.renombrar,
             {"scene": "Escena", "name": "Otra"}, "SetSceneName"),
            (obs_escenas.renombrar,
             {"scene": "Escena", "name": ""}, "SetSceneName"),
        )
        for herramienta, argumentos, pedido in casos:
            with self.subTest(argumentos=argumentos):
                dobles = DobleEscenas()
                with self.assertRaises(obs_cliente.ObsError):
                    herramienta(
                        argumentos, _contexto([]),
                        fabricante=_fabricante(dobles))
                self.assertEqual(_llamadas(dobles, pedido), [])

    def test_p5_renombrar_al_mismo_nombre_no_cuenta_como_repetido(self):
        dobles = DobleEscenas()
        avisos = []
        obs_escenas.renombrar(
            {"scene": "Escena", "name": "Escena"}, _contexto(avisos),
            fabricante=_fabricante(dobles))
        self.assertEqual(_llamadas(dobles, "SetSceneName"), [])
        self.assertEqual(avisos, [])

    def test_p5_eliminar_rechaza_nombre_vacio_o_desconocido(self):
        for nombre in ("", "Fantasma"):
            with self.subTest(nombre=nombre):
                dobles = DobleEscenas()
                with self.assertRaises(obs_cliente.ObsError):
                    obs_escenas.eliminar(
                        {"scene": nombre}, _contexto([]),
                        fabricante=_fabricante(dobles))
                self.assertEqual(_llamadas(dobles, "RemoveScene"), [])

    def test_p5_en_vivo_crear_renombrar_y_duplicar_siguen(self):
        dobles = DobleEscenas()
        dobles.transmitiendo = True
        obs_escenas.crear(
            {"name": "Nueva"}, _contexto([]), fabricante=_fabricante(dobles))
        obs_escenas.renombrar(
            {"scene": "Nueva", "name": "Renombrada"}, _contexto([]),
            fabricante=_fabricante(dobles))
        obs_escenas.duplicar(
            {"scene": "Escena", "name": "Copia"}, _contexto([]),
            fabricante=_fabricante(dobles))
        self.assertIn("Renombrada", dobles.escenas)
        self.assertIn("Copia", dobles.escenas)
        self.assertEqual(_llamadas(dobles, "CreateScene"),
                         [{"sceneName": "Nueva"}, {"sceneName": "Copia"}])

    def test_p5_en_vivo_eliminar_se_rechaza(self):
        dobles = DobleEscenas()
        dobles.transmitiendo = True
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            obs_escenas.eliminar(
                {"scene": "Otra"}, _contexto([]),
                fabricante=_fabricante(dobles))
        self.assertIn("hide the sources", str(contexto.exception))
        self.assertEqual(_llamadas(dobles, "RemoveScene"), [])

    def test_p2_scene_switch_cambia_la_escena_y_avisa(self):
        dobles = DobleEscenas()
        avisos = []
        partes = obs_escenas.cambiar_escena(
            {"scene": "Otra"}, _contexto(avisos),
            fabricante=_fabricante(dobles))
        self.assertEqual(dobles.escena, "Otra")
        self.assertEqual(_llamadas(dobles, "SetCurrentProgramScene"),
                         [{"sceneName": "Otra"}])
        self.assertEqual(
            avisos[-1], "Una aplicación de IA cambió a la escena Otra.")
        self.assertIn("Otra (current scene)", partes[0]["text"])

    def test_p2_scene_switch_si_ya_es_la_actual_no_pide_nada(self):
        dobles = DobleEscenas(escena="Escena")
        avisos = []
        partes = obs_escenas.cambiar_escena(
            {"scene": "Escena"}, _contexto(avisos),
            fabricante=_fabricante(dobles))
        self.assertEqual(_llamadas(dobles, "SetCurrentProgramScene"), [])
        self.assertEqual(avisos, [])
        self.assertIn("already the current scene", partes[0]["text"])

    def test_p2_scene_switch_en_vivo_cambia(self):
        dobles = DobleEscenas()
        dobles.transmitiendo = True
        obs_escenas.cambiar_escena(
            {"scene": "Otra"}, _contexto([]),
            fabricante=_fabricante(dobles))
        self.assertEqual(dobles.escena, "Otra")

    def test_p2_scene_switch_rechaza_una_escena_que_no_existe(self):
        dobles = DobleEscenas()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            obs_escenas.cambiar_escena(
                {"scene": "Fantasma"}, _contexto([]),
                fabricante=_fabricante(dobles))
        self.assertIn("Fantasma", str(contexto.exception))
        self.assertIn("Escena", str(contexto.exception))
        self.assertEqual(_llamadas(dobles, "SetCurrentProgramScene"), [])

    def test_p5_solo_mirar_rechaza_las_cuatro(self):
        for nombre, argumentos in (
                ("scene_create", {"name": "Nueva"}),
                ("scene_rename", {"scene": "Escena", "name": "Nueva"}),
                ("scene_duplicate", {"scene": "Escena", "name": "Nueva"}),
                ("scene_switch", {"scene": "Otra"}),
                ("scene_remove", {"scene": "Otra"})):
            with self.subTest(herramienta=nombre):
                respuesta = atender.atender(
                    {"tool": nombre, "arguments": argumentos},
                    {**CONTEXTO, "avisar": lambda _frase: None},
                    solo_mirar=lambda: True)
                self.assertIs(respuesta["ok"], False)
                self.assertEqual(
                    respuesta["parts"][0]["text"], atender.SOLO_MIRAR)

    def test_los_avisos_empiezan_con_el_nombre_de_la_aplicacion(self):
        dobles = DobleEscenas()
        avisos = []

        def contexto():
            return _contexto(avisos, cliente="claude-code")

        obs_escenas.crear(
            {"name": "Nueva"}, contexto(), fabricante=_fabricante(dobles))
        obs_escenas.renombrar(
            {"scene": "Nueva", "name": "Renombrada"}, contexto(),
            fabricante=_fabricante(dobles))
        obs_escenas.duplicar(
            {"scene": "Escena", "name": "Copia"}, contexto(),
            fabricante=_fabricante(dobles))
        obs_escenas.eliminar(
            {"scene": "Copia"}, contexto(), fabricante=_fabricante(dobles))
        self.assertEqual(avisos, [
            "Claude Code creó la escena Nueva.",
            "Claude Code cambió el nombre de la escena Nueva a Renombrada.",
            "Claude Code duplicó la escena Escena como Copia.",
            "Claude Code eliminó la escena Copia.",
        ])


class TestRegistro(unittest.TestCase):

    def test_las_cuatro_estan_con_su_esquema_y_marcas(self):
        for nombre, destructiva, propiedades in (
                ("scene_create", False, {"name"}),
                ("scene_rename", False, {"scene", "name"}),
                ("scene_duplicate", False, {"scene", "name"}),
                ("scene_switch", False, {"scene"}),
                ("scene_remove", True, {"scene"})):
            with self.subTest(herramienta=nombre):
                entrada = herramientas.buscar(nombre)
                self.assertIsNotNone(entrada)
                self.assertIs(entrada["lectura"], False)
                self.assertIs(entrada["destructiva"], destructiva)
                self.assertEqual(
                    entrada["hilo"], herramientas.HILO_TRABAJO)
                esquema = entrada["input_schema"]
                self.assertEqual(esquema["type"], "object")
                self.assertIs(esquema["additionalProperties"], False)
                self.assertEqual(set(esquema["properties"]), propiedades)
                self.assertIn(nombre, atender.ATENDER)

    def test_las_descripciones_dicen_cual_funciona_en_vivo(self):
        for nombre in ("scene_create", "scene_rename", "scene_duplicate",
                       "scene_switch"):
            with self.subTest(herramienta=nombre):
                self.assertIn(
                    "Works while streaming.",
                    herramientas.buscar(nombre)["description"])
        self.assertIn(
            "Not while streaming.",
            herramientas.buscar("scene_remove")["description"])
        self.assertIn(
            "cannot be undone",
            herramientas.buscar("scene_remove")["description"])


if __name__ == "__main__":
    unittest.main()
