# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que leen y aplican diseños de escena."""

import copy
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core.idioma import _
from guyrapu.mcp import atender
from guyrapu.mcp import obs_diseno
from guyrapu.mcp import obs_escena
from guyrapu.obs import (
    disenos_guardados, obs_cliente, orden_unica, ultimo_diseno)
from guyrapu.obs.disenos_escena import Diseno
from guyrapu.obs.fuente_chat import NOMBRE_FUENTE
from tests.rutas_temporales import redirigir_rutas
from tests.test_mcp_obs_escena import DobleEscena, DobleFusion
from tests.test_mcp_obs_lectura import _fabricante
from tests.test_obs_panel import elemento

ESCENA = "Escena"
CONTEXTO = {"version": "1.2.3", "idioma": "es", "config": {}}


def _elementos(con_chat=False):
    elementos = [
        elemento(10, "Juego", 1, x=0, y=0, ancho=1600, alto=900),
        elemento(11, "Camara", 2, x=1000, y=0, ancho=320, alto=240),
        elemento(12, "Fondo", 0, x=0, y=0, ancho=1600, alto=900),
    ]
    if con_chat:
        elementos.append(
            elemento(13, NOMBRE_FUENTE, 3, x=32, y=882, ancho=400, alto=900))
    return elementos


def _por_nombre(dobles, nombre):
    return next(elemento for elemento in dobles.elementos
                if elemento["sourceName"] == nombre)


def _estado(elementos):
    """Lo que se ve de cada fuente, con los valores de fábrica de lo que falta."""
    estados = []
    for elemento in elementos:
        origen = elemento["sceneItemTransform"]
        transformacion = {
            "positionX": origen.get("positionX", 0),
            "positionY": origen.get("positionY", 0),
            "alignment": origen.get("alignment", 0),
            "rotation": origen.get("rotation", 0),
            "scaleX": origen.get("scaleX", 1),
            "scaleY": origen.get("scaleY", 1),
            "boundsType": origen.get("boundsType"),
            "boundsAlignment": origen.get("boundsAlignment", 0),
            "cropLeft": origen.get("cropLeft", 0),
            "cropRight": origen.get("cropRight", 0),
            "cropTop": origen.get("cropTop", 0),
            "cropBottom": origen.get("cropBottom", 0),
        }
        if transformacion["boundsType"] != "OBS_BOUNDS_NONE":
            transformacion["boundsWidth"] = origen.get("boundsWidth")
            transformacion["boundsHeight"] = origen.get("boundsHeight")
        estados.append((elemento["sourceName"], elemento["sceneItemEnabled"],
                        elemento["sceneItemIndex"], transformacion))
    return estados


class DobleFallaMitad(DobleFusion):
    """Falla en la segunda transformación, después de mover la primera."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._transformaciones = 0
        self._fallo = False

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "SetSceneItemTransform" and not self._fallo:
            self._transformaciones += 1
            if self._transformaciones == 2:
                self._fallo = True
                self.llamadas.append((tipo, dict(datos or {}), parada))
                raise RuntimeError("falla a mitad de la aplicación")
        return super().pedir(tipo, datos, parada)


class DobleDisenoBloqueado(DobleFusion):
    """Se detiene a mitad de aplicar una orden de diseño."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.entrado = threading.Event()
        self.seguir = threading.Event()
        self.bloquear = True

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "SetSceneItemTransform" and self.bloquear:
            self.bloquear = False
            self.entrado.set()
            self.seguir.wait(5)
        return super().pedir(tipo, datos, parada)


class TestDisenos(unittest.TestCase):

    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporal.cleanup)
        self._redirigir = redirigir_rutas(Path(self._temporal.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        obs_escena._PASOS = obs_escena.PilaPasos()

    def _aplicar(self, dobles, argumentos, avisos, contexto=None):
        base = {**CONTEXTO, "avisar": avisos.append}
        if contexto:
            base.update(contexto)
        return obs_diseno.aplicar(
            argumentos, base, fabricante=_fabricante(dobles))

    def test_p1_lista_fabrica_y_guardados_con_nombre_clase_y_lugares(self):
        disenos_guardados.guardar_diseno(
            "Mi diseño", Diseno(clase="dividida", izquierda="Juego",
                                derecha="Camara"))
        texto = obs_diseno.listar({})[0]["text"]
        self.assertLess(texto.index("Pantalla completa"),
                        texto.index("Imagen en imagen"))
        self.assertLess(texto.index("Imagen en imagen"),
                        texto.index("Dividida en dos"))
        self.assertLess(texto.index("Dividida en dos"),
                        texto.index("Mi diseño"))
        self.assertIn("pantalla_completa", texto)
        self.assertIn("principal", texto)
        self.assertIn("dividida", texto)
        self.assertIn("izquierda, derecha", texto)

    def test_p1_cada_diseno_dice_su_clase_y_sus_lugares_en_una_frase(self):
        disenos_guardados.guardar_diseno(
            "Mi diseño", Diseno(clase="dividida", izquierda="Juego",
                                derecha="Camara"))
        texto = obs_diseno.listar({})[0]["text"]
        lineas = texto.splitlines()
        self.assertIn(
            f"{_('Pantalla completa')}: layout of type pantalla_completa, "
            "with places principal", lineas)
        self.assertIn(
            f"{_('Imagen en imagen')}: layout of type imagen_en_imagen, "
            "with places principal, secundaria", lineas)
        self.assertIn(
            f"{_('Dividida en dos')}: layout of type dividida, "
            "with places izquierda, derecha", lineas)
        self.assertIn(
            "Mi diseño: layout of type dividida, "
            "with places izquierda, derecha", lineas)
        self.assertNotIn("class ", texto)
        self.assertNotIn("; places", texto)

    def test_p2_aplica_la_fuente_elegida_y_si_falta_la_asigna_solo(self):
        with self.subTest(elegida=True):
            dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
            avisos = []
            partes = self._aplicar(
                dobles, {"layout": _("Pantalla completa"),
                         "main_source": "Camara"}, avisos)
            self.assertIn("Camara in principal", partes[0]["text"])
            self.assertEqual(_por_nombre(dobles, "Camara")["sceneItemTransform"]
                             ["boundsType"], "OBS_BOUNDS_SCALE_INNER")
            self.assertEqual(_por_nombre(dobles, "Juego")["sceneItemTransform"]
                             ["boundsType"], "OBS_BOUNDS_NONE")
        with self.subTest(elegida=False):
            dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
            avisos = []
            partes = self._aplicar(
                dobles, {"layout": _("Pantalla completa")}, avisos)
            self.assertIn("to the scene Escena", partes[0]["text"])
            self.assertIn("Juego in principal", partes[0]["text"])
            self.assertEqual(_por_nombre(dobles, "Juego")["sceneItemTransform"]
                             ["boundsType"], "OBS_BOUNDS_SCALE_INNER")

    def test_p3_el_modo_de_chat_que_da_manda_y_sin_el_queda_el_del_diseno(self):
        for chat, x in (("franja", 1200), (None, 32)):
            with self.subTest(chat=chat):
                dobles = DobleEscena(
                    elementos=_elementos(con_chat=True), escena=ESCENA)
                argumentos = {"layout": _("Pantalla completa")}
                if chat is not None:
                    argumentos["chat"] = chat
                self._aplicar(dobles, argumentos, [])
                posicion = _por_nombre(
                    dobles, NOMBRE_FUENTE)["sceneItemTransform"]["positionX"]
                self.assertEqual(posicion, x)

    def test_p4_con_transmision_aplica_igual(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        dobles.transmitiendo = True
        avisos = []
        self._aplicar(
            dobles, {"layout": _("Pantalla completa")}, avisos)
        self.assertEqual(
            avisos, ["Una aplicación de IA aplicó el diseño Pantalla completa "
                     "a la escena Escena."])
        self.assertFalse(obs_escena._PASOS.vacia)

    def test_p5_solo_mirar_rechaza_aplicar_y_deja_listar(self):
        def atender_pedido(nombre, argumentos, solo):
            return atender.atender(
                {"tool": nombre, "arguments": argumentos},
                {**CONTEXTO, "avisar": lambda _frase: None},
                solo_mirar=lambda: solo)

        respuesta = atender_pedido(
            "scene_layout_set", {"layout": _("Pantalla completa")}, True)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], atender.SOLO_MIRAR)
        respuesta = atender_pedido("scene_layout_list", {}, True)
        self.assertIs(respuesta["ok"], True)
        self.assertIn("Pantalla completa", respuesta["parts"][0]["text"])

    def test_p6_recuerda_el_diseno_aplicado_como_ultimo_de_la_escena(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        self._aplicar(dobles, {"layout": _("Pantalla completa")}, [])
        self.assertEqual(
            ultimo_diseno.ultimo(ESCENA),
            (_("Pantalla completa"),
             Diseno(clase="pantalla_completa", principal="Juego")))

    def test_p7_deshacer_el_diseno_vuelve_todo_y_el_ultimo_anterior(self):
        with self.subTest(habia_uno=True):
            previo = Diseno(clase="pantalla_completa", principal="Camara")
            ultimo_diseno.recordar(ESCENA, "Anterior", previo)
            elementos = _elementos()
            original = copy.deepcopy(elementos)
            dobles = DobleFusion(elementos=elementos, escena=ESCENA)
            avisos = []
            self._aplicar(
                dobles, {"layout": _("Pantalla completa")}, avisos)
            obs_escena.deshacer(
                {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
            self.assertEqual(_estado(dobles.elementos), _estado(original))
            self.assertEqual(ultimo_diseno.ultimo(ESCENA), ("Anterior", previo))
        with self.subTest(habia_uno=False):
            ultimo_diseno.olvidar(ESCENA)
            elementos = _elementos()
            original = copy.deepcopy(elementos)
            dobles = DobleFusion(elementos=elementos, escena=ESCENA)
            avisos = []
            self._aplicar(
                dobles, {"layout": _("Pantalla completa")}, avisos)
            obs_escena.deshacer(
                {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
            self.assertEqual(_estado(dobles.elementos), _estado(original))
            self.assertIsNone(ultimo_diseno.ultimo(ESCENA))

    def test_p7_dos_pasos_se_deshacen_en_orden(self):
        dobles = DobleFusion(elementos=_elementos(), escena=ESCENA)
        avisos = []
        obs_escena.cambiar(
            {"source": "Juego", "visible": False},
            {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self._aplicar(
            dobles, {"layout": _("Pantalla completa")}, avisos)
        obs_escena.deshacer(
            {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self.assertFalse(_por_nombre(dobles, "Juego")["sceneItemEnabled"])
        obs_escena.deshacer(
            {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self.assertTrue(_por_nombre(dobles, "Juego")["sceneItemEnabled"])

    def test_p4_la_aplicacion_de_ia_rechazada_no_deshace_la_orden_en_marcha(self):
        dobles = DobleDisenoBloqueado(elementos=_elementos(), escena=ESCENA)
        argumentos = {
            "layout": _("Imagen en imagen"),
            "main_source": "Juego",
            "secondary_source": "Camara",
        }
        errores = []

        def _primera():
            try:
                self._aplicar(dobles, argumentos, [])
            except Exception as error:
                errores.append(error)

        primero = threading.Thread(target=_primera)
        primero.start()
        self.assertTrue(dobles.entrado.wait(5))
        llamadas = list(dobles.llamadas)
        try:
            with self.assertRaises(orden_unica.OrdenEnMarcha):
                self._aplicar(dobles, argumentos, [])
            self.assertEqual(dobles.llamadas, llamadas)
            self.assertTrue(obs_escena._PASOS.vacia)
        finally:
            dobles.seguir.set()
            primero.join(5)
        self.assertFalse(primero.is_alive())
        self.assertEqual(errores, [])

    def test_p8_un_fallo_a_mitad_restaura_y_no_deja_paso(self):
        elementos = _elementos()
        original = copy.deepcopy(elementos)
        dobles = DobleFallaMitad(elementos=elementos, escena=ESCENA)
        avisos = []
        with self.assertRaises(RuntimeError):
            self._aplicar(
                dobles, {"layout": _("Imagen en imagen"),
                         "main_source": "Juego",
                         "secondary_source": "Camara"}, avisos)
        self.assertEqual(_estado(dobles.elementos), _estado(original))
        self.assertTrue(obs_escena._PASOS.vacia)
        self.assertEqual([], avisos)

    def test_p9_avisa_el_diseno_aplicado_y_el_deshecho(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        self._aplicar(dobles, {"layout": _("Pantalla completa")}, avisos)
        self.assertEqual(
            avisos, ["Una aplicación de IA aplicó el diseño Pantalla completa "
                     "a la escena Escena."])
        obs_escena.deshacer(
            {}, {"avisar": avisos.append}, fabricante=_fabricante(dobles))
        self.assertEqual(
            avisos[-1], "Una aplicación de IA deshizo el diseño Pantalla "
            "completa de la escena Escena.")

    def test_el_aviso_del_diseno_empieza_con_el_nombre_del_cliente(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        avisos = []
        self._aplicar(
            dobles, {"layout": _("Pantalla completa")}, avisos,
            contexto={"client": "claude-code"})
        self.assertEqual(
            avisos, ["Claude Code aplicó el diseño Pantalla completa "
                     "a la escena Escena."])

    def test_p10_diseno_y_fuente_que_no_existen_se_rechazan_con_la_lista(self):
        dobles = DobleEscena(elementos=_elementos(), escena=ESCENA)
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._aplicar(dobles, {"layout": "Fantasma"}, [])
        self.assertIn("Fantasma", str(contexto.exception))
        self.assertIn("Pantalla completa", str(contexto.exception))
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._aplicar(
                dobles, {"layout": _("Pantalla completa"),
                         "main_source": "Fantasma"}, [])
        self.assertIn("Fantasma", str(contexto.exception))
        self.assertIn("Juego", str(contexto.exception))

    def test_un_fallo_al_recordar_deshace_y_no_deja_paso(self):
        previo = Diseno(clase="pantalla_completa", principal="Camara")
        ultimo_diseno.recordar(ESCENA, "Anterior", previo)
        elementos = _elementos()
        original = copy.deepcopy(elementos)
        dobles = DobleFusion(elementos=elementos, escena=ESCENA)
        avisos = []
        with mock.patch.object(
                ultimo_diseno, "recordar",
                side_effect=FileNotFoundError("sin carpeta data")):
            with self.assertRaises(FileNotFoundError):
                self._aplicar(
                    dobles, {"layout": _("Pantalla completa")}, avisos)
        self.assertEqual(_estado(dobles.elementos), _estado(original))
        self.assertTrue(obs_escena._PASOS.vacia)
        self.assertEqual(ultimo_diseno.ultimo(ESCENA), ("Anterior", previo))
        self.assertEqual([], avisos)

    def test_un_lugar_sin_fuente_se_rechaza_antes_de_tocar_obs(self):
        dobles = DobleEscena(
            elementos=[elemento(10, "Juego", 1, x=0, y=0,
                                ancho=1600, alto=900)],
            escena=ESCENA)
        avisos = []
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._aplicar(
                dobles, {"layout": _("Imagen en imagen")}, avisos)
        mensaje = str(contexto.exception)
        self.assertIn(_("Imagen en imagen"), mensaje)
        self.assertIn("secundaria", mensaje)
        self.assertIn("Juego", mensaje)
        self.assertEqual([], avisos)
        self.assertTrue(obs_escena._PASOS.vacia)
        self.assertEqual([], [tipo for (tipo, _datos, _parada) in dobles.llamadas
                              if tipo.startswith("Set")])


if __name__ == "__main__":
    unittest.main()
