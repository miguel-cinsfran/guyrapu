# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP de disposiciones propias de OBS."""

import copy
import tempfile
import unittest
from pathlib import Path

from guyrapu.core.idioma import _
from guyrapu.mcp import atender
from guyrapu.mcp import obs_diseno
from guyrapu.mcp import obs_disposiciones
from guyrapu.mcp import obs_escena
from guyrapu.obs import (disposiciones_propias, disenos_guardados,
                         obs_cliente, ultimo_diseno)
from guyrapu.obs.disenos_escena import Diseno
from tests.rutas_temporales import redirigir_rutas
from tests.test_mcp_obs_diseno import DobleFusion, _elementos, _estado
from tests.test_mcp_obs_lectura import _fabricante

ESCENA = "Escena"
CONTEXTO = {"version": "1.2.3", "idioma": "es", "config": {}}


class DobleOrden(DobleFusion):
    """Reindexa de verdad al mover una capa, como OBS."""

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "SetSceneItemIndex":
            self.llamadas.append((tipo, dict(datos or {}), parada))
            ordenados = sorted(
                self.elementos, key=lambda elemento: elemento["sceneItemIndex"])
            movido = next(elemento for elemento in ordenados
                          if elemento["sceneItemId"] == datos["sceneItemId"])
            ordenados.remove(movido)
            ordenados.insert(datos["sceneItemIndex"], movido)
            for indice, elemento in enumerate(ordenados):
                elemento["sceneItemIndex"] = indice
            return {"responseData": {}}
        return super().pedir(tipo, datos, parada)


def _completos():
    elementos = _elementos()
    for elemento in elementos:
        elemento["sceneItemTransform"].update({
            "rotation": 0, "cropLeft": 0, "cropRight": 0,
            "cropTop": 0, "cropBottom": 0})
    return elementos


def _contexto(avisos, cliente=None):
    base = {**CONTEXTO, "avisar": avisos.append}
    if cliente is not None:
        base["client"] = cliente
    return base


def _guardar(dobles, argumentos, avisos, cliente=None):
    return obs_disposiciones.guardar(
        argumentos, _contexto(avisos, cliente),
        fabricante=_fabricante(dobles))


def _aplicar(dobles, argumentos, avisos):
    return obs_diseno.aplicar(
        argumentos, _contexto(avisos), fabricante=_fabricante(dobles))


class TestDisposiciones(unittest.TestCase):

    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporal.cleanup)
        self._redirigir = redirigir_rutas(Path(self._temporal.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        obs_escena._PASOS = obs_escena.PilaPasos()

    def _dobles(self, elementos=None):
        return DobleOrden(
            elementos=_elementos() if elementos is None else elementos,
            escenas=("Escena", "Otra"), escena=ESCENA)

    def test_p4_guarda_la_escena_pedida_y_sin_escena_la_del_aire(self):
        dobles = self._dobles()
        avisos = []
        _guardar(dobles, {"name": "Foto", "scene": "Otra"}, avisos)
        self.assertEqual(
            dict(disposiciones_propias.cargar())["Foto"]["escena"], "Otra")
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA guardó la disposición Foto de la escena "
            "Otra.")
        _guardar(dobles, {"name": "Al aire"}, avisos)
        self.assertEqual(
            dict(disposiciones_propias.cargar())["Al aire"]["escena"], ESCENA)

    def test_p4_rechaza_nombres_de_fabrica_y_de_diseno_guardado(self):
        disenos_guardados.guardar_diseno(
            "Guardado", Diseno(clase="pantalla_completa"))
        dobles = self._dobles()
        for nombre in (_("Pantalla completa"), "Guardado"):
            with self.subTest(nombre=nombre):
                with self.assertRaises(obs_cliente.ObsError):
                    _guardar(dobles, {"name": nombre}, [])
        self.assertEqual(disposiciones_propias.cargar(), [])

    def test_p4_sin_replace_rechaza_otra_disposicion_y_con_replace_la_pisa(self):
        dobles = self._dobles()
        _guardar(dobles, {"name": "Foto"}, [])
        with self.assertRaises(obs_cliente.ObsError):
            _guardar(dobles, {"name": "foto"}, [])
        _guardar(dobles, {"name": "foto", "replace": True}, [])
        self.assertEqual(
            [nombre for nombre, _entrada in disposiciones_propias.cargar()],
            ["foto"])
        with self.assertRaises(obs_cliente.ObsError):
            _guardar(
                dobles, {"name": _("Pantalla completa"), "replace": True}, [])

    def test_p5_borra_una_disposicion_por_su_nombre(self):
        dobles = self._dobles()
        avisos = []
        _guardar(dobles, {"name": "Foto"}, avisos)
        partes = obs_disposiciones.borrar({"name": "Foto"}, _contexto(avisos))
        self.assertEqual(
            avisos[-1], "Una aplicación de IA borró la disposición Foto.")
        self.assertEqual(disposiciones_propias.cargar(), [])
        self.assertIn("Foto", partes[0]["text"])
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            obs_disposiciones.borrar({"name": "Fantasma"}, _contexto(avisos))
        self.assertIn("Fantasma", str(contexto.exception))

    def test_p6_lista_las_disposiciones_despues_de_los_guardados(self):
        disenos_guardados.guardar_diseno(
            "Guardado", Diseno(clase="pantalla_completa"))
        dobles = self._dobles()
        _guardar(dobles, {"name": "Foto"}, [])
        texto = obs_diseno.listar({})[0]["text"]
        self.assertLess(texto.index("Guardado"), texto.index("Foto"))
        linea = next(linea for linea in texto.splitlines()
                     if linea.startswith("Foto:"))
        self.assertEqual(
            linea, "Foto: saved arrangement of the scene Escena, "
                   "with sources Camara, Juego, Fondo")
        self.assertNotIn("arrangement;", linea)

    def test_p6_aplica_una_disposicion_por_su_nombre(self):
        original = _completos()
        dobles = self._dobles(copy.deepcopy(original))
        avisos = []
        _guardar(dobles, {"name": "Foto"}, avisos)
        dobles.elementos[0]["sceneItemTransform"]["positionX"] = 5000
        dobles.elementos[0]["sceneItemEnabled"] = False
        dobles.elementos[1]["sceneItemTransform"]["rotation"] = 90
        dobles.elementos[0]["sceneItemIndex"] = 2
        dobles.elementos[1]["sceneItemIndex"] = 1
        _aplicar(dobles, {"layout": "Foto"}, avisos)
        self.assertEqual(_estado(dobles.elementos), _estado(original))

    def test_p6_rechaza_fuentes_por_lugar_y_modo_del_chat(self):
        dobles = self._dobles()
        _guardar(dobles, {"name": "Foto"}, [])
        for extra in ({"main_source": "Juego"}, {"chat": "franja"}):
            with self.subTest(extra=extra):
                with self.assertRaises(obs_cliente.ObsError):
                    _aplicar(dobles, {"layout": "Foto", **extra}, [])
        self.assertTrue(obs_escena._PASOS.vacia)

    def test_p6_deshacer_una_disposicion_la_deshace_entera(self):
        dobles = self._dobles(_completos())
        avisos = []
        _guardar(dobles, {"name": "Foto"}, avisos)
        dobles.elementos[0]["sceneItemTransform"]["positionX"] = 5000
        dobles.elementos[0]["sceneItemEnabled"] = False
        antes = copy.deepcopy(dobles.elementos)
        _aplicar(dobles, {"layout": "Foto"}, avisos)
        obs_escena.deshacer(
            {}, _contexto(avisos), fabricante=_fabricante(dobles))
        self.assertEqual(_estado(dobles.elementos), _estado(antes))
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA deshizo la disposición Foto de la escena "
            "Escena.")

    def test_p7_aplicar_olvida_el_ultimo_diseno_y_deshacer_lo_repone(self):
        previo = Diseno(clase="pantalla_completa", principal="Camara")
        ultimo_diseno.recordar(ESCENA, "Anterior", previo)
        dobles = self._dobles()
        avisos = []
        _guardar(dobles, {"name": "Foto"}, avisos)
        _aplicar(dobles, {"layout": "Foto"}, avisos)
        self.assertIsNone(ultimo_diseno.ultimo(ESCENA))
        obs_escena.deshacer(
            {}, _contexto(avisos), fabricante=_fabricante(dobles))
        self.assertEqual(ultimo_diseno.ultimo(ESCENA), ("Anterior", previo))

    def test_p8_solo_mirar_rechaza_las_tres_que_cambian_algo(self):
        for nombre, argumentos in (
                ("scene_arrangement_set", {"name": "Foto"}),
                ("scene_arrangement_remove", {"name": "Foto"}),
                ("scene_layout_set", {"layout": "Foto"})):
            with self.subTest(herramienta=nombre):
                respuesta = atender.atender(
                    {"tool": nombre, "arguments": argumentos},
                    {**CONTEXTO, "avisar": lambda _frase: None},
                    solo_mirar=lambda: True)
                self.assertIs(respuesta["ok"], False)
                self.assertEqual(
                    respuesta["parts"][0]["text"], atender.SOLO_MIRAR)

    def test_p8_guardar_y_borrar_andan_al_aire_y_aplicar_se_rechaza(self):
        dobles = self._dobles()
        dobles.transmitiendo = True
        avisos = []
        _guardar(dobles, {"name": "Foto"}, avisos)
        self.assertEqual(len(disposiciones_propias.cargar()), 1)
        obs_disposiciones.borrar({"name": "Foto"}, _contexto(avisos))
        self.assertEqual(disposiciones_propias.cargar(), [])
        _guardar(dobles, {"name": "Foto"}, avisos)
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            _aplicar(dobles, {"layout": "Foto"}, avisos)
        self.assertIn("streaming", str(contexto.exception))
        self.assertTrue(obs_escena._PASOS.vacia)

    def test_p9_avisa_guardar_borrar_aplicar_y_deshacer(self):
        dobles = self._dobles()
        avisos = []
        _guardar(dobles, {"name": "Foto"}, avisos)
        _aplicar(dobles, {"layout": "Foto"}, avisos)
        obs_escena.deshacer(
            {}, _contexto(avisos), fabricante=_fabricante(dobles))
        obs_disposiciones.borrar({"name": "Foto"}, _contexto(avisos))
        self.assertEqual(avisos, [
            "Una aplicación de IA guardó la disposición Foto de la escena "
            "Escena.",
            "Una aplicación de IA aplicó la disposición Foto a la escena "
            "Escena.",
            "Una aplicación de IA deshizo la disposición Foto de la escena "
            "Escena.",
            "Una aplicación de IA borró la disposición Foto.",
        ])

    def test_los_avisos_empiezan_con_el_nombre_del_cliente(self):
        dobles = self._dobles()
        avisos = []
        _guardar(dobles, {"name": "Foto"}, avisos, cliente="claude-code")
        obs_disposiciones.borrar(
            {"name": "Foto"}, _contexto(avisos, cliente="claude-code"))
        self.assertEqual(avisos, [
            "Claude Code guardó la disposición Foto de la escena Escena.",
            "Claude Code borró la disposición Foto.",
        ])


if __name__ == "__main__":
    unittest.main()
