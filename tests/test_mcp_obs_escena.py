# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que acomodan fuentes de una escena de OBS."""

import copy
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.mcp import atender
from guyrapu.mcp import obs_escena
from guyrapu.obs import obs_cliente, restablecimiento, ultimo_diseno
from guyrapu.obs.disenos_escena import Diseno
from tests.rutas_temporales import redirigir_rutas
from tests.test_mcp_obs_lectura import DobleCompleto, _fabricante
from tests.test_obs_panel import elemento

ESCENA = "Escena"


def _elementos():
    return [
        elemento(10, "Fondo", 0, x=0, y=0, ancho=1600, alto=900),
        elemento(11, "Juego", 1, x=32, y=882, ancho=460, alto=620),
        elemento(12, "Camara", 2, x=1000, y=0, ancho=320, alto=240),
    ]


def _llamadas(dobles, tipo):
    return [datos for (nombre, datos, _parada) in dobles.llamadas
            if nombre == tipo]


class DobleEscena(DobleCompleto):
    """Devuelve copias al leer, como un OBS remoto que no muta la lista local."""

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "GetSceneItemList":
            self.llamadas.append((tipo, dict(datos or {}), parada))
            return {"responseData": {
                "sceneItems": copy.deepcopy(self.elementos)}}
        return super().pedir(tipo, datos, parada)


class DobleFusion(DobleEscena):
    """Aplica cada transformación parcial como lo hace OBS, sin perder claves."""

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "SetSceneItemTransform":
            self.llamadas.append((tipo, dict(datos or {}), parada))
            for item in self.elementos:
                if item["sceneItemId"] == datos["sceneItemId"]:
                    item["sceneItemTransform"].update(
                        datos["sceneItemTransform"])
            return {"responseData": {}}
        return super().pedir(tipo, datos, parada)


class DobleFallaAjuste(DobleFusion):
    """Falla al ajustar, después de que el pedido ya cambió el tamaño."""

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "SetSceneItemTransform":
            transformacion = (datos or {}).get("sceneItemTransform", {})
            if transformacion.get("boundsType") == "OBS_BOUNDS_SCALE_INNER":
                self.llamadas.append((tipo, dict(datos or {}), parada))
                raise RuntimeError("falla el ajuste")
        return super().pedir(tipo, datos, parada)


class TestCambiar(unittest.TestCase):

    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporal.cleanup)
        self._redirigir = redirigir_rutas(Path(self._temporal.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        obs_escena._PASOS = obs_escena.PilaPasos()
        obs_escena._RESTABLECIMIENTO = (
            restablecimiento.RegistroRestablecimiento())

    def _cambiar(self, dobles, argumentos, avisos, contexto=None):
        base = {"avisar": avisos.append}
        if contexto:
            base.update(contexto)
        return obs_escena.cambiar(
            argumentos, base, fabricante=_fabricante(dobles))

    def test_sin_nada_para_cambiar_es_error_y_nombra_los_campos(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._cambiar(dobles, {"source": "Juego"}, avisos)
        texto = str(contexto.exception)
        self.assertTrue(texto.startswith("Nothing to change."))
        for campo in ("position", "width_percent", "height_percent",
                      "visible", "layer", "fit"):
            self.assertIn(campo, texto)
        self.assertEqual([], avisos)
        self.assertTrue(obs_escena._PASOS.vacia)
        self.assertEqual([], [tipo for (tipo, _datos, _p) in dobles.llamadas
                              if tipo.startswith("Set")])

    def test_coloca_en_la_escena_pedida(self):
        dobles = DobleEscena(
            elementos=_elementos(), escenas=("Escena", "Otra"), escena=ESCENA)
        avisos = []
        self._cambiar(
            dobles, {"source": "Juego", "scene": "Otra", "position": "centro"},
            avisos)
        datos = _llamadas(dobles, "SetSceneItemTransform")[-1]
        self.assertEqual(datos["sceneName"], "Otra")
        self.assertEqual(datos["sceneItemTransform"]["positionX"], 800.0)
        self.assertEqual(datos["sceneItemTransform"]["positionY"], 450.0)

    def test_sin_escena_usa_la_que_esta_al_aire(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        self._cambiar(
            dobles, {"source": "Juego", "visible": False}, [])
        datos = _llamadas(dobles, "SetSceneItemEnabled")[-1]
        self.assertEqual(datos["sceneName"], ESCENA)

    def test_el_tamano_sin_alto_conserva_la_proporcion(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        self._cambiar(
            dobles, {"source": "Juego", "width_percent": 50}, [])
        transformacion = _llamadas(
            dobles, "SetSceneItemTransform")[-1]["sceneItemTransform"]
        self.assertAlmostEqual(
            transformacion["scaleX"], transformacion["scaleY"], places=2)

    def test_el_tamano_con_alto_usa_los_dos_porcentajes(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        self._cambiar(dobles, {
            "source": "Juego", "width_percent": 50, "height_percent": 25}, [])
        transformacion = _llamadas(
            dobles, "SetSceneItemTransform")[-1]["sceneItemTransform"]
        self.assertAlmostEqual(transformacion["scaleX"], 800 / 460)
        self.assertAlmostEqual(transformacion["scaleY"], 225 / 620)

    def test_oculta_y_muestra_la_fuente(self):
        for visible in (False, True):
            with self.subTest(visible=visible):
                dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
                self._cambiar(
                    dobles, {"source": "Juego", "visible": visible}, [])
                datos = _llamadas(dobles, "SetSceneItemEnabled")[-1]
                self.assertEqual(datos["sceneItemEnabled"], visible)

    def test_ordena_en_las_cuatro_capas(self):
        indices = {"front": 2, "forward": 2, "backward": 0, "back": 0}
        for capa in indices:
            with self.subTest(capa=capa):
                dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
                self._cambiar(
                    dobles, {"source": "Juego", "layer": capa}, [])
                datos = _llamadas(dobles, "SetSceneItemIndex")[-1]
                self.assertEqual(datos["sceneItemIndex"], indices[capa])

    def test_ajusta_centra_llena_y_restablece(self):
        casos = {
            "center": "OBS_BOUNDS_NONE",
            "fit": "OBS_BOUNDS_SCALE_INNER",
            "fill": "OBS_BOUNDS_SCALE_OUTER",
            "reset": "OBS_BOUNDS_NONE",
        }
        for ajuste, tipo in casos.items():
            with self.subTest(ajuste=ajuste):
                dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
                self._cambiar(dobles, {"source": "Juego", "fit": ajuste}, [])
                transformacion = _llamadas(
                    dobles, "SetSceneItemTransform")[-1][
                        "sceneItemTransform"]
                self.assertEqual(transformacion["boundsType"], tipo)

    def test_lugar_tamano_y_capa_juntos_y_undo_deja_como_estaba(self):
        elementos = _elementos()
        original = copy.deepcopy(elementos)
        dobles = DobleFusion(elementos=elementos, escena=ESCENA)
        avisos = []
        self._cambiar(dobles, {
            "source": "Juego", "position": "inferior-derecha",
            "width_percent": 50, "layer": "front"}, avisos)
        self.assertNotEqual(dobles.elementos[1], original[1])
        obs_escena.deshacer(
            {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self.assertEqual(dobles.elementos[1], original[1])
        self.assertIn("deshizo", avisos[-1])

    def test_un_fallo_a_mitad_restaura_y_saca_la_entrada(self):
        elementos = _elementos()
        original = copy.deepcopy(elementos)
        dobles = DobleFallaAjuste(elementos=elementos, escena=ESCENA)
        avisos = []
        with self.assertRaises(RuntimeError):
            self._cambiar(dobles, {
                "source": "Juego", "width_percent": 50, "fit": "fit"}, avisos)
        self.assertEqual(dobles.elementos[1], original[1])
        self.assertTrue(obs_escena._PASOS.vacia)
        self.assertEqual([], avisos)

    def test_con_transmision_en_marcha_cambia_igual(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        dobles.transmitiendo = True
        avisos = []
        self._cambiar(
            dobles, {"source": "Juego", "visible": False}, avisos)
        self.assertEqual(len(_llamadas(dobles, "SetSceneItemEnabled")), 1)
        self.assertIn("cambió Juego", avisos[-1])

    def test_una_escena_que_no_existe_rechaza_con_la_lista(self):
        dobles = DobleEscena(
            elementos=_elementos(), escenas=("Escena", "Otra"), escena=ESCENA)
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._cambiar(
                dobles, {"source": "Juego", "scene": "Fantasma"}, [])
        self.assertIn("Fantasma", str(contexto.exception))
        self.assertIn("Escena", str(contexto.exception))
        self.assertIn("Otra", str(contexto.exception))

    def test_una_fuente_que_no_existe_rechaza_con_la_lista(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._cambiar(dobles, {"source": "Fantasma"}, [])
        self.assertIn("Fantasma", str(contexto.exception))
        self.assertIn("Juego", str(contexto.exception))

    def test_el_alto_sin_ancho_se_rechaza(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._cambiar(
                dobles, {"source": "Juego", "height_percent": 50}, [])
        self.assertIn("height_percent", str(contexto.exception))

    def test_avisa_el_cambio_y_responde_la_fuente_y_los_problemas(self):
        dobles = DobleEscena(
            elementos=[
                elemento(10, "Fuera", 0, x=5000, y=0, ancho=100, alto=100),
                elemento(11, "Juego", 1, x=32, y=882, ancho=460, alto=620),
            ], escena=ESCENA)
        avisos = []
        respuesta = self._cambiar(
            dobles, {"source": "Juego", "visible": False}, avisos)
        self.assertEqual(
            avisos, ["Una aplicación de IA cambió Juego en la escena "
                     "Escena: oculta."])
        texto = respuesta[0]["text"]
        self.assertIn("Juego", texto)
        self.assertIn("Problems:", texto)

    def test_el_aviso_del_cambio_empieza_con_el_nombre_del_cliente(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        self._cambiar(
            dobles, {"source": "Juego", "visible": False}, avisos,
            contexto={"client": "claude-code"})
        self.assertEqual(
            avisos, ["Claude Code cambió Juego en la escena "
                     "Escena: oculta."])

    def test_el_lugar_va_con_minuscula_inicial_en_la_frase(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        self._cambiar(
            dobles, {"source": "Juego", "position": "superior-derecha"},
            avisos)
        self.assertEqual(
            avisos, ["Una aplicación de IA cambió Juego en la escena "
                     "Escena: arriba a la derecha."])

    def test_si_el_tamano_no_se_aplica_lo_explica_sin_decir_que_cambio(self):
        dobles = DobleEscena(
            elementos=[elemento(11, "Juego", 0, x=0, y=0, ancho=0, alto=0,
                                ancho_fuente=0, alto_fuente=0)],
            escena=ESCENA)
        avisos = []
        respuesta = self._cambiar(
            dobles, {"source": "Juego", "width_percent": 25}, avisos)
        self.assertEqual(avisos, ["Juego todavía no informa su tamaño."])
        texto = respuesta[0]["text"]
        self.assertNotIn("25%", texto)
        self.assertIn("Juego todavía no informa su tamaño.", texto)

    def test_undo_anuncia_la_fuente_y_sin_nada_lo_dice(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        self._cambiar(
            dobles, {"source": "Juego", "visible": False}, avisos)
        obs_escena.deshacer(
            {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA deshizo su último cambio en Juego.")
        respuesta = obs_escena.deshacer(
            {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self.assertEqual(respuesta[0]["text"], "There is nothing to undo.")

    def test_scene_undo_con_transmision_en_marcha_deshace(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        self._cambiar(
            dobles, {"source": "Juego", "visible": False}, avisos)
        dobles.transmitiendo = True
        obs_escena.deshacer(
            {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA deshizo su último cambio en Juego.")

    def _diseno(self):
        return Diseno(clase="pantalla_completa", principal="Juego")

    def test_p3_transformar_en_una_escena_con_diseno_recordado_lo_olvida(self):
        ultimo_diseno.recordar(ESCENA, "Anterior", self._diseno())
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        respuesta = self._cambiar(
            dobles, {"source": "Juego", "position": "centro"}, [])
        self.assertIsNone(ultimo_diseno.ultimo(ESCENA))
        self.assertIn("no longer keeps the layout", respuesta[0]["text"])

    def test_p3_el_aviso_dice_que_dejo_de_mantener_el_diseno(self):
        ultimo_diseno.recordar(ESCENA, "Anterior", self._diseno())
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        self._cambiar(dobles, {"source": "Juego", "visible": False}, avisos)
        self.assertEqual(avisos, [
            "Una aplicación de IA cambió Juego en la escena Escena: oculta. "
            "Guyrapu dejó de mantener el diseño de la escena Escena. Deshacer "
            "lo vuelve a mantener."])
        avisos = []
        self._cambiar(
            DobleEscena(elementos=_elementos(), escena=ESCENA),
            {"source": "Juego", "visible": False}, avisos)
        self.assertNotIn("dejó de mantener", avisos[-1])

    def test_p3_deshacer_vuelve_la_fuente_y_el_diseno(self):
        ultimo_diseno.recordar(ESCENA, "Anterior", self._diseno())
        elementos = _elementos()
        original = copy.deepcopy(elementos)
        dobles = DobleFusion(elementos=elementos, escena=ESCENA)
        self._cambiar(dobles, {"source": "Juego", "position": "centro"}, [])
        self.assertIsNone(ultimo_diseno.ultimo(ESCENA))
        obs_escena.deshacer(
            {}, {"avisar": lambda _frase: None},
            fabricante=_fabricante(dobles))
        self.assertEqual(dobles.elementos[1], original[1])
        self.assertEqual(
            ultimo_diseno.ultimo(ESCENA), ("Anterior", self._diseno()))

    def test_p3_sin_diseno_recordado_no_toca_el_ultimo(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        with mock.patch.object(ultimo_diseno, "olvidar") as olvidar, \
                mock.patch.object(ultimo_diseno, "recordar") as recordar:
            self._cambiar(
                dobles, {"source": "Juego", "position": "centro"}, [])
        olvidar.assert_not_called()
        recordar.assert_not_called()


class TestRegistro(unittest.TestCase):

    def test_las_dos_van_al_hilo_de_trabajo_y_no_son_de_lectura(self):
        for nombre in ("scene_source_set", "scene_undo"):
            with self.subTest(herramienta=nombre):
                entrada = atender.herramientas.buscar(nombre)
                self.assertIs(entrada["lectura"], False)
                self.assertEqual(entrada["hilo"], atender.herramientas.HILO_TRABAJO)


if __name__ == "__main__":
    unittest.main()
