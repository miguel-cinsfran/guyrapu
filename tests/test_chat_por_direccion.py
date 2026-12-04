# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de reconocer el chat por la dirección del panel, sin ventanas."""

import ast
import types
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.obs import (
    aplicar_diseno, chat_en_video, consultas_transmision, deshacer,
    disenos_escena, fuente_chat, fuente_nueva, fuentes_obs, obs_cliente,
    obs_disposicion, obs_panel, obs_panel_recarga)
from guyrapu.obs.fuente_chat import NOMBRE_FUENTE
from tests.test_obs_panel import DobleObs, elemento

RAIZ = Path(__file__).resolve().parent.parent
URL_PANEL = "http://127.0.0.1:8730/chat"


class PedirLista:
    def __init__(self, entradas, urls=None, error_en=None):
        self.entradas = list(entradas)
        self.urls = dict(urls or {})
        self.error_en = error_en
        self.llamadas = []

    def __call__(self, tipo, datos=None, parada=None):
        self.llamadas.append(tipo)
        if tipo == "GetInputList":
            return {"inputs": list(self.entradas)}
        if tipo == "GetInputSettings":
            nombre = (datos or {}).get("inputName", "")
            if nombre == self.error_en:
                raise obs_cliente.ObsError("sin respuesta")
            return {"inputSettings": {"url": self.urls.get(nombre, "")}}
        return {}


def _lista_de_manu():
    entradas = [
        {"inputName": "Chat dragón", "inputKind": "browser_source"},
        {"inputName": "Dragón pixel", "inputKind": "browser_source"},
        {"inputName": "Cámara", "inputKind": "dshow_input"},
    ]
    urls = {
        "Chat dragón": URL_PANEL,
        "Dragón pixel": "file:///C:/pixel.png",
    }
    return entradas, urls


def _escena_con_chat_reconocido():
    juego = elemento(1, "Juego", 0, ancho=1600, alto=900,
                     ancho_fuente=1600, alto_fuente=900)
    juego["inputKind"] = "game_capture"
    camara = elemento(2, "Cámara", 1, ancho=640, alto=480,
                      ancho_fuente=1280, alto_fuente=720)
    camara["inputKind"] = "dshow_input"
    chat = elemento(3, "Chat dragón", 2, ancho=460, alto=620,
                    ancho_fuente=400, alto_fuente=600)
    chat["inputKind"] = "browser_source"
    entradas = [
        {"inputName": "Chat dragón", "inputKind": "browser_source"},
        {"inputName": "Cámara", "inputKind": "dshow_input"},
        {"inputName": "Juego", "inputKind": "game_capture"},
    ]
    return [juego, camara, chat], entradas, {"Chat dragón": URL_PANEL}


def _aplicar_franja():
    elementos, entradas, urls = _escena_con_chat_reconocido()
    doble = DobleConAjustes(elementos, entradas, urls)
    gestor = obs_panel.GestorPanelObs(doble)
    diseno = disenos_escena.Diseno(
        clase="imagen_en_imagen", principal="Juego", secundaria="Cámara",
        chat="franja")
    aplicar_diseno.aplicar_diseno(gestor, None, "Escena", diseno, 8730)
    return doble


class DobleConAjustes(DobleObs):
    def __init__(self, elementos, entradas, urls):
        super().__init__(elementos, entradas=entradas)
        self.urls = dict(urls)

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "GetInputSettings":
            self.llamadas.append((tipo, datos or {}, parada))
            nombre = (datos or {}).get("inputName", "")
            return {"responseData": {
                "inputSettings": {"url": self.urls.get(nombre, "")}}}
        return super().pedir(tipo, datos, parada)


class DireccionDelPanelTest(unittest.TestCase):

    def test_tabla_de_direcciones(self):
        cuentan = (
            "http://127.0.0.1:8730/chat",
            "http://localhost:8730/chat",
            "http://LOCALHOST:8730/chat",
            "http://[::1]:8730/chat",
            "http://127.0.0.1:8730/chat/",
            "http://127.0.0.1:8730/chat?x=1",
        )
        for url in cuentan:
            with self.subTest(url=url):
                self.assertTrue(
                    fuente_chat.es_direccion_del_panel(url, {8730}))
        no_cuentan = (
            "http://127.0.0.1:9000/chat",
            "http://192.168.0.2:8730/chat",
            "http://127.0.0.1:8730/chatx",
            "https://127.0.0.1:8730/chat",
            "file:///C:/panel/chat",
        )
        for url in no_cuentan:
            with self.subTest(url=url):
                self.assertFalse(
                    fuente_chat.es_direccion_del_panel(url, {8730}))


class PuertosConocidosTest(unittest.TestCase):

    def test_junta_el_servicio_la_configuracion_y_el_de_fabrica(self):
        with mock.patch.object(chat_en_video.overlay_servidor,
                               "puerto_actual", return_value=9001):
            self.assertEqual(
                chat_en_video.puertos_conocidos({"overlay_puerto": 9000}),
                frozenset({8730, 9000, 9001}))

    def test_sin_servicio_ni_configuracion_queda_el_de_fabrica(self):
        with mock.patch.object(chat_en_video.overlay_servidor,
                               "puerto_actual", return_value=None):
            self.assertEqual(chat_en_video.puertos_conocidos(),
                             frozenset({8730}))


class NombresDelChatTest(unittest.TestCase):

    def test_la_lista_de_manu_solo_reconoce_el_chat_de_verdad(self):
        entradas, urls = _lista_de_manu()
        self.assertEqual(
            fuente_chat.nombres_del_chat(PedirLista(entradas, urls), {8730}),
            frozenset({"Chat dragón"}))

    def test_el_nombre_de_fabrica_cuenta_aunque_la_direccion_sea_otra(self):
        entradas = [{"inputName": NOMBRE_FUENTE,
                     "inputKind": "browser_source"}]
        self.assertEqual(
            fuente_chat.nombres_del_chat(
                PedirLista(entradas, {NOMBRE_FUENTE: "https://ejemplo"}),
                {8730}),
            frozenset({NOMBRE_FUENTE}))

    def test_una_lectura_que_falla_no_corta_el_resto(self):
        entradas = [
            {"inputName": "Chat dragón", "inputKind": "browser_source"},
            {"inputName": "Otro panel", "inputKind": "browser_source"},
        ]
        pedir = PedirLista(entradas, {
            "Chat dragón": URL_PANEL,
            "Otro panel": URL_PANEL,
        }, error_en="Chat dragón")
        self.assertEqual(fuente_chat.nombres_del_chat(pedir, {8730}),
                         frozenset({"Otro panel"}))


class SincronizacionTest(unittest.TestCase):

    def test_la_fuente_de_manu_enciende_el_panel(self):
        entradas, urls = _lista_de_manu()
        gestor = mock.Mock()
        gestor._pedir.side_effect = PedirLista(entradas, urls)
        gestor.escena_al_aire.return_value = "Gaming dragón"
        gestor.estado_transmision.return_value = {}
        gestor.estado_grabacion.return_value = {}
        gestor.perfil_actual.return_value = ""
        gestor.entradas_audio.return_value = ()
        gestor.microfono_especial.return_value = ""
        datos = consultas_transmision.leer_estado(gestor, "")
        accion = chat_en_video.decidir(
            datos.tiene_chat, servicio_encendido=False, obs_conectado=True)
        self.assertEqual(accion, chat_en_video.ENCENDER)


class RecargaTest(unittest.TestCase):

    class Cliente:
        def __init__(self, entradas, urls):
            self.entradas = list(entradas)
            self.urls = dict(urls)
            self.pedidos = []

        def conectar(self, parada=None):
            pass

        def cerrar(self):
            pass

        def pedir(self, tipo, datos=None, parada=None):
            datos = datos or {}
            self.pedidos.append((tipo, datos))
            if tipo == "GetInputList":
                return {"responseData": {"inputs": list(self.entradas)}}
            if tipo == "GetInputSettings":
                nombre = datos.get("inputName", "")
                return {"responseData": {
                    "inputSettings": {"url": self.urls.get(nombre, "")}}}
            return {"responseData": {}}

    def test_recarga_todas_las_fuentes_reconocidas(self):
        entradas = [
            {"inputName": NOMBRE_FUENTE, "inputKind": "browser_source"},
            {"inputName": "Chat dragón", "inputKind": "browser_source"},
            {"inputName": "Otra imagen", "inputKind": "browser_source"},
        ]
        cliente = self.Cliente(entradas, {
            NOMBRE_FUENTE: "https://ejemplo",
            "Chat dragón": URL_PANEL,
            "Otra imagen": "file:///C:/imagen.png",
        })
        resultado = obs_panel_recarga.recargar_fuente_panel(
            crear_cliente=lambda: cliente, obs_abierto=lambda: True)
        self.assertTrue(resultado)
        pulsadas = [datos["inputName"] for tipo, datos in cliente.pedidos
                    if tipo == "PressInputPropertiesButton"]
        self.assertEqual(pulsadas, [NOMBRE_FUENTE, "Chat dragón"])


class AgregarFuenteTest(unittest.TestCase):

    class Gestor:
        def __init__(self, fuentes, pedir):
            self._fuentes = tuple(fuentes)
            self._pedir = pedir
            self.agregadas = []

        def fuentes(self, escena):
            return self._fuentes

        def asegurar_fuente(self, *args):
            self.agregadas.append(args)

    def test_no_agrega_si_la_escena_ya_tiene_una_reconocida(self):
        entradas, urls = _lista_de_manu()
        gestor = self.Gestor(("Cámara", "Chat dragón"),
                             PedirLista(entradas, urls))
        self.assertFalse(
            chat_en_video.agregar_fuente(gestor, "Gaming dragón", 8730))
        self.assertEqual(gestor.agregadas, [])


class DisenoTest(unittest.TestCase):

    def test_clasifica_la_fuente_de_manu_como_chat(self):
        chat = elemento(1, "Chat dragón", 0)
        chat["inputKind"] = "browser_source"
        entradas, urls = _lista_de_manu()
        gestor = obs_panel.GestorPanelObs(
            DobleConAjustes([chat], entradas, urls))
        fuentes = aplicar_diseno.fuentes_de_escena(gestor, "Gaming dragón")
        self.assertEqual([(fuente.nombre, fuente.tipo) for fuente in fuentes],
                         [("Chat dragón", "chat")])
        self.assertTrue(
            aplicar_diseno._es_chat({"nombre": "Chat dragón"},
                                    {"Chat dragón"}))


class ConsumidoresTest(unittest.TestCase):

    def test_elegir_fuente_prefiere_la_reconocida(self):
        self.assertEqual(
            consultas_transmision.elegir_fuente(
                ("Cámara", "Chat dragón"), {"Chat dragón"}),
            "Chat dragón")

    def test_aplicar_tamano_redimensiona_la_reconocida(self):
        entradas, urls = _lista_de_manu()
        gestor = mock.Mock()
        gestor._pedir.side_effect = PedirLista(entradas, urls)
        aplicada = obs_disposicion.SnapshotPanel(ancho=800, alto=600)
        gestor.instantanea.return_value = aplicada
        snap, aplicado = consultas_transmision.aplicar_tamano(
            gestor, mock.Mock(), "Gaming dragón", "Chat dragón", 800, 600)
        self.assertIs(snap, aplicada)
        self.assertTrue(aplicado)
        gestor.redimensionar.assert_called_once_with(
            "Gaming dragón", 800, 600, fuente="Chat dragón")
        gestor.escalar.assert_not_called()

    def test_motivo_para_no_duplicar_reconoce_la_fuente(self):
        self.assertEqual(
            fuentes_obs.motivo_para_no_duplicar(
                "Chat dragón", "", {"Chat dragón"}),
            "Solo puede haber un chat en el vídeo.")

    def test_propiedades_no_muestra_las_de_la_fuente_reconocida(self):
        entradas, urls = _lista_de_manu()
        self.assertEqual(
            fuente_nueva.propiedades(
                PedirLista(entradas, urls), "Chat dragón"), ("", {}))

    def test_la_fuente_que_tapa_el_panel_se_busca_por_la_reconocida(self):
        chat = elemento(1, "Chat dragón", 0)
        tapada = elemento(2, "Captura de pantalla", 1)
        self.assertEqual(
            fuente_chat.fuente_encima_del_panel(
                [chat, tapada], {"Chat dragón"}),
            "Captura de pantalla")

    def test_traer_panel_adelante_usa_la_fuente_reconocida(self):
        chat = elemento(1, "Chat dragón", 0)
        chat["inputKind"] = "browser_source"
        tapada = elemento(2, "Captura de pantalla", 1)
        tapada["inputKind"] = "monitor_capture"
        entradas, urls = _lista_de_manu()
        doble = DobleConAjustes([chat, tapada], entradas, urls)
        nombre = obs_panel.GestorPanelObs(doble).traer_panel_adelante()
        self.assertEqual(nombre, "Captura de pantalla")
        indices = [datos for tipo, datos, _parada in doble.llamadas
                   if tipo == "SetSceneItemIndex"]
        self.assertEqual(indices[-1]["sceneItemId"], 1)


class RedimensionChatTest(unittest.TestCase):

    def test_redimensionar_escribe_la_entrada_indicada_y_la_de_fabrica_por_defecto(self):
        for fuente, esperado in ((None, NOMBRE_FUENTE),
                                 ("Chat dragón", "Chat dragón")):
            with self.subTest(fuente=fuente):
                entradas, urls = _lista_de_manu()
                doble = DobleConAjustes(
                    [elemento(1, "Chat dragón", 0)], entradas, urls)
                gestor = obs_panel.GestorPanelObs(doble)
                if fuente is None:
                    gestor.redimensionar("Escena", 800, 600)
                else:
                    gestor.redimensionar("Escena", 800, 600, fuente=fuente)
                lecturas = [datos["inputName"] for tipo, datos, _parada
                            in doble.llamadas if tipo == "GetInputSettings"]
                escrituras = [datos for tipo, datos, _parada
                              in doble.llamadas if tipo == "SetInputSettings"]
                self.assertEqual(lecturas, [esperado])
                self.assertEqual([datos["inputName"] for datos in escrituras],
                                 [esperado])
                self.assertEqual(
                    (escrituras[0]["inputSettings"]["width"],
                     escrituras[0]["inputSettings"]["height"]), (800, 600))

    def test_diseno_con_franja_redimensiona_el_chat_reconocido(self):
        doble = _aplicar_franja()
        nombres = [datos["inputName"] for tipo, datos, _parada
                   in doble.llamadas if tipo == "SetInputSettings"]
        self.assertEqual(nombres, ["Chat dragón"])

    def test_franja_deja_la_escala_en_uno_y_sin_cuadro(self):
        doble = _aplicar_franja()
        transformacion = next(
            datos["sceneItemTransform"] for tipo, datos, _parada
            in doble.llamadas if tipo == "SetSceneItemTransform"
            and datos["sceneItemId"] == 3)
        self.assertEqual((transformacion["scaleX"], transformacion["scaleY"]),
                         (1.0, 1.0))
        self.assertEqual(transformacion["boundsType"], "OBS_BOUNDS_NONE")
        self.assertNotIn("boundsWidth", transformacion)
        self.assertNotIn("boundsHeight", transformacion)

    def test_deshacer_redimensiona_el_chat_reconocido(self):
        entradas, urls = _lista_de_manu()
        gestor = mock.Mock()
        gestor._pedir.side_effect = PedirLista(entradas, urls)
        gestor.instantanea.return_value = types.SimpleNamespace(
            ancho=460, alto=620, visible=True, bloqueada=False)
        gestor.fuentes.return_value = ("Cámara", "Chat dragón")
        gestor.elementos.return_value = [
            {"sourceName": "Chat dragón", "sceneItemTransform": {}}]
        pila = deshacer.PilaDeshacer()
        pila.guardar(gestor, "Escena", "Chat dragón", "tamaño")
        pila.deshacer(gestor)
        gestor.redimensionar.assert_called_once_with(
            "Escena", 460, 620, fuente="Chat dragón")


class MigracionTest(unittest.TestCase):

    def test_no_renombra_una_fuente_creada_por_el_usuario(self):
        entradas, urls = _lista_de_manu()
        pedir = PedirLista(entradas, urls)
        fuente_chat.renombrar_anterior(pedir)
        self.assertEqual(pedir.llamadas, ["GetInputList"])


NOMBRES_DEL_CHAT = {"NOMBRE_FUENTE", "NOMBRE_ANTERIOR"}


def _nombres_importados(arbol):
    importados = set()
    modulos = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom):
            modulo = nodo.module or ""
            for alias in nodo.names:
                if alias.name in NOMBRES_DEL_CHAT:
                    importados.add(alias.asname or alias.name)
                elif modulo.startswith("guyrapu.obs"):
                    modulos.add(alias.asname or alias.name)
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                if alias.name.startswith("guyrapu.obs"):
                    modulos.add(alias.asname or alias.name.split(".")[-1])
    return importados, modulos


def _menciona_el_nombre(nodo, importados, modulos):
    if isinstance(nodo, ast.Name):
        return nodo.id in importados
    if isinstance(nodo, ast.Attribute):
        return (nodo.attr in NOMBRES_DEL_CHAT
                and isinstance(nodo.value, ast.Name)
                and nodo.value.id in modulos)
    return False


class ComparacionesNombreChatTest(unittest.TestCase):

    def test_fuera_de_fuente_chat_no_se_compara_el_nombre(self):
        hallazgos = []
        for ruta in sorted((RAIZ / "guyrapu").rglob("*.py")):
            relativa = ruta.relative_to(RAIZ).as_posix()
            if relativa == "guyrapu/obs/fuente_chat.py":
                continue
            arbol = ast.parse(ruta.read_text(encoding="utf-8"))
            importados, modulos = _nombres_importados(arbol)
            for nodo in ast.walk(arbol):
                if not isinstance(nodo, ast.Compare):
                    continue
                operandos = [nodo.left] + list(nodo.comparators)
                if any(_menciona_el_nombre(parte, importados, modulos)
                       for operando in operandos
                       for parte in ast.walk(operando)):
                    hallazgos.append(f"{relativa}:{nodo.lineno}")
        self.assertEqual([], hallazgos, "Comparaciones con el nombre del chat: "
                         + ", ".join(hallazgos))


if __name__ == "__main__":
    unittest.main()
