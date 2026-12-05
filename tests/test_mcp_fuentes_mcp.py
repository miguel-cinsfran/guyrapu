# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que listan y agregan fuentes de OBS."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.mcp import atender
from guyrapu.mcp import fuentes_mcp
from guyrapu.mcp import herramientas
from guyrapu.obs import obs_captura_ia, obs_cliente, obs_panel
from guyrapu.obs import obs_camara_nueva
from tests.rutas_temporales import redirigir_rutas
from tests.test_fuente_nueva import Doble, item

CONTEXTO = {"version": "1.2.3", "idioma": "es", "config": {}}
VENTANA = "[juego.exe]: Champions"
VALOR = "Champions:Ventana:juego.exe"


def _contexto(avisos, cliente=None):
    base = {**CONTEXTO, "avisar": avisos.append}
    if cliente is not None:
        base["client"] = cliente
    return base


class Cliente(Doble):
    """OBS de prueba con escenas, transmisión y listas por propiedad."""

    def __init__(self, escena="Escena", escenas=("Escena",),
                 transmitiendo=False, opciones=None, **kwargs):
        super().__init__(**kwargs)
        self.conectado = True
        self.escena = escena
        self.escenas_lista = list(escenas)
        self.transmitiendo = transmitiendo
        self.opciones = dict(opciones or {})

    def conectar(self, parada=None):
        pass

    def cerrar(self):
        pass

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        if tipo == "GetSceneList":
            self.llamadas.append((tipo, datos))
            return {"responseData": {"scenes": [
                {"sceneName": nombre} for nombre in self.escenas_lista]}}
        if tipo == "GetCurrentProgramScene":
            self.llamadas.append((tipo, datos))
            return {"responseData": {
                "currentProgramSceneName": self.escena}}
        if tipo == "GetStreamStatus":
            self.llamadas.append((tipo, datos))
            return {"responseData": {"outputActive": self.transmitiendo}}
        if tipo == "GetInputPropertiesListPropertyItems":
            self.llamadas.append((tipo, datos))
            return {"responseData": {"propertyItems": list(
                self.opciones.get(datos.get("propertyName", ""), []))}}
        respuesta = super().pedir(tipo, datos, parada)
        if tipo in ("CreateInput", "CreateSceneItem"):
            self._dar_transformacion(tipo, datos, respuesta)
        return respuesta

    def _dar_transformacion(self, tipo, datos, respuesta):
        identificador = (respuesta.get("responseData", {}) or {}).get(
            "sceneItemId")
        escena = datos.get("sceneName", "")
        for elemento in self.elementos.get(escena, ()):
            if elemento.get("sceneItemId") == identificador:
                elemento.setdefault("sceneItemTransform", {
                    "positionX": 0, "positionY": 0, "alignment": 0,
                    "sourceWidth": 640, "sourceHeight": 360,
                    "boundsType": "OBS_BOUNDS_SCALE_INNER",
                    "boundsWidth": 540, "boundsHeight": 303})


def _fabricante(cliente):
    return lambda: obs_panel.GestorPanelObs(cliente)


def _texto(partes):
    return partes[0]["text"]


def _creada(cliente, nombre="Nueva"):
    return next(datos for tipo, datos in cliente.llamadas
                if tipo == "CreateInput"
                and datos.get("inputName") == nombre)


class OpcionesTest(unittest.TestCase):

    def _opciones(self, clave, cliente):
        return fuentes_mcp.opciones(
            {"type": clave}, CONTEXTO, fabricante=_fabricante(cliente))

    def test_p1_lista_las_ventanas_para_ventana_y_juego(self):
        for clave in ("ventana", "juego"):
            with self.subTest(tipo=clave):
                cliente = Cliente(opciones={"window": [item(VENTANA, VALOR)]})
                texto = _texto(self._opciones(clave, cliente))
                self.assertIn("Champions, de juego.exe", texto)
                self.assertIn(VALOR, texto)

    def test_p1_lista_las_pantallas(self):
        cliente = Cliente(opciones={"monitor_id": [
            item("HP V202: 1600x900", "\\\\?\\DISPLAY#1")]})
        datos = json.loads(_texto(self._opciones("pantalla", cliente)))
        self.assertEqual(datos["options"], [{
            "name": "HP V202: 1600x900",
            "value": "\\\\?\\DISPLAY#1"}])

    def test_p1_lista_las_camaras(self):
        cliente = Cliente(opciones={"video_device_id": [
            item("Cámara HD", "camara-1")]})
        datos = json.loads(_texto(self._opciones("camara", cliente)))
        self.assertEqual(datos["options"], [
            {"name": "Cámara HD", "value": "camara-1"}])

    def test_p1_source_options_get_es_de_lectura_y_de_trabajo(self):
        entrada = herramientas.buscar("source_options_get")
        self.assertIsNotNone(entrada)
        self.assertIs(entrada["lectura"], True)
        self.assertEqual(entrada["hilo"], herramientas.HILO_TRABAJO)


class AgregarTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        redirigir = redirigir_rutas(Path(self._tmp.name))
        redirigir.__enter__()
        self.addCleanup(redirigir.__exit__, None, None, None)

    def _config(self, fuentes_en_vivo):
        texto = ("true" if fuentes_en_vivo else "false")
        (Path(self._tmp.name) / "config.ini").write_text(
            "[mcp]\nfuentes_en_vivo = " + texto + "\n", encoding="utf-8")

    def _agregar(self, clave, datos, cliente=None, avisos=None,
                 cliente_ia=None):
        cliente = cliente or Cliente(
            tipos=("text_gdiplus_v2",),
            opciones={"window": [item(VENTANA, VALOR)], "monitor_id": [
                item("Pantalla 1", "MONITOR")], "video_device_id": [
                item("Cámara HD", "camara-1")]})
        avisos = [] if avisos is None else avisos
        partes = fuentes_mcp.agregar(
            {"type": clave, **datos}, _contexto(avisos, cliente_ia),
            fabricante=_fabricante(cliente))
        return cliente, avisos, partes

    def test_p2_cada_tipo_soportado_manda_los_ajustes_de_su_tipo(self):
        casos = (
            ("pantalla", {"option": "MONITOR"}, "monitor_capture",
             {"monitor_id": "MONITOR"}),
            ("ventana", {"option": VALOR}, "window_capture",
             {"window": VALOR}),
            ("juego", {"option": VALOR}, "game_capture",
             {"capture_mode": "window", "window": VALOR}),
            ("juego", {}, "game_capture",
             {"capture_mode": "any_fullscreen"}),
            ("imagen", {"file": "C:/foto.png"}, "image_source",
             {"file": "C:/foto.png"}),
            ("multimedia", {"file": "C:/video.mp4"}, "ffmpeg_source",
             {"local_file": "C:/video.mp4", "is_local_file": True,
              "looping": False}),
            ("pagina", {"url": "https://ejemplo.com/"}, "browser_source",
             {"is_local_file": False, "url": "https://ejemplo.com/",
              "width": 1600, "height": 900}),
            ("texto", {"text": "Hola"}, "text_gdiplus_v2",
             {"text": "Hola", "font": {"face": "Arial", "size": 72}}),
        )
        for clave, datos, clase, ajustes in casos:
            with self.subTest(tipo=clave, datos=datos):
                cliente, _avisos, _partes = self._agregar(
                    clave, {"name": "Nueva", **datos})
                creada = _creada(cliente)
                self.assertEqual(creada["inputKind"], clase)
                self.assertEqual(creada["inputSettings"], ajustes)

    def test_p2_source_add_no_es_destructiva_y_va_en_trabajo(self):
        entrada = herramientas.buscar("source_add")
        self.assertIsNotNone(entrada)
        self.assertIs(entrada["lectura"], False)
        self.assertIs(entrada["destructiva"], False)
        self.assertEqual(entrada["hilo"], herramientas.HILO_TRABAJO)

    def _agregar_camara(self, datos, cliente=None, avisos=None):
        cliente = cliente or Cliente(opciones={"video_device_id": [
            item("Cámara HD", "camara-1")]})
        avisos = [] if avisos is None else avisos
        partes = fuentes_mcp.agregar(
            {"type": "camara", **datos}, _contexto(avisos),
            fabricante=_fabricante(cliente))
        return cliente, avisos, partes

    def _camera_creadas(self, cliente):
        return [datos for tipo, datos in cliente.llamadas
                if tipo == "CreateInput"
                and datos.get("inputKind") == "dshow_input"
                and datos.get("inputName") != obs_camara_nueva.NOMBRE_SONDA]

    def test_p1_agrega_la_camara_con_el_dispositivo_elegido(self):
        cliente, avisos, partes = self._agregar_camara(
            {"name": "Cámara", "option": "camara-1"})
        creadas = self._camera_creadas(cliente)
        self.assertEqual(len(creadas), 1)
        self.assertEqual(creadas[0]["inputName"], "Cámara")
        self.assertEqual(creadas[0]["inputSettings"],
                         {"video_device_id": "camara-1"})
        tipos = [tipo for tipo, _datos in cliente.llamadas]
        self.assertIn("SetSceneItemIndex", tipos)
        self.assertIn("SetSceneItemTransform", tipos)
        self.assertIn("Added the camera Cámara to the scene Escena", _texto(partes))
        self.assertEqual(
            avisos[-1], "Una aplicación de IA agregó Cámara a la escena Escena.")

    def test_p1_rechaza_una_opcion_que_no_esta_en_la_lista(self):
        cliente = Cliente(opciones={"video_device_id": [
            item("Cámara HD", "camara-1")]})
        with self.assertRaises(obs_cliente.ObsError):
            fuentes_mcp.agregar(
                {"type": "camara", "name": "Cámara", "option": "otra"},
                _contexto([]), fabricante=_fabricante(cliente))
        self.assertEqual(self._camera_creadas(cliente), [])

    def test_p2_agrega_la_camara_existente_a_otra_escena_sin_crear_otra(self):
        cliente = Cliente(
            escenas=("Escena", "Otra"),
            opciones={"video_device_id": [item("Cámara HD", "camara-1")]},
            entradas=({"inputName": "Mi cámara", "inputKind": "dshow_input"},),
            ajustes={"Mi cámara": {"video_device_id": "camara-1"}})
        _cliente, _avisos, partes = self._agregar_camara(
            {"name": "Cámara", "option": "camara-1", "scene": "Otra"},
            cliente=cliente)
        self.assertEqual(self._camera_creadas(cliente), [])
        creado = next(datos for tipo, datos in cliente.llamadas
                      if tipo == "CreateSceneItem")
        self.assertEqual(creado["sourceName"], "Mi cámara")
        self.assertEqual(creado["sceneName"], "Otra")
        self.assertIn("Mi cámara", _texto(partes))

    def test_p2_no_toca_nada_si_la_camara_ya_esta_en_la_escena(self):
        cliente = Cliente(
            opciones={"video_device_id": [item("Cámara HD", "camara-1")]},
            entradas=({"inputName": "Mi cámara", "inputKind": "dshow_input"},),
            ajustes={"Mi cámara": {"video_device_id": "camara-1"}})
        cliente.elementos.setdefault("Escena", []).append({
            "sceneItemId": 7, "sourceName": "Mi cámara",
            "sceneItemIndex": 0})
        _cliente, _avisos, partes = self._agregar_camara(
            {"name": "Cámara", "option": "camara-1"}, cliente=cliente)
        tipos = [tipo for tipo, _datos in cliente.llamadas]
        self.assertEqual(self._camera_creadas(cliente), [])
        self.assertNotIn("CreateSceneItem", tipos)
        self.assertIn("already in the scene Escena", _texto(partes))
        self.assertIn("Nothing changed", _texto(partes))

    def test_p3_camara_en_vivo_en_la_escena_actual_rechaza_sin_permiso(self):
        self._config(False)
        cliente = Cliente(
            transmitiendo=True,
            opciones={"video_device_id": [item("Cámara HD", "camara-1")]})
        with self.assertRaises(obs_cliente.ObsError):
            fuentes_mcp.agregar(
                {"type": "camara", "name": "Cámara", "option": "camara-1"},
                _contexto([]), fabricante=_fabricante(cliente))
        self.assertNotIn(
            "CreateInput", [tipo for tipo, _datos in cliente.llamadas])

    def test_p3_camara_en_vivo_en_la_escena_actual_entra_oculta(self):
        cliente, avisos, partes = self._agregar_camara(
            {"name": "Cámara", "option": "camara-1"},
            cliente=Cliente(transmitiendo=True, opciones={
                "video_device_id": [item("Cámara HD", "camara-1")]}))
        creada = _creada(cliente, "Cámara")
        self.assertIs(creada["sceneItemEnabled"], False)
        self.assertIn("hidden", _texto(partes))
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA agregó Cámara a la escena Escena, "
            "oculta hasta comprobarla.")

    def test_p4_dice_negra_con_una_captura_negra_de_doble(self):
        cliente = Cliente(opciones={"video_device_id": [
            item("Cámara HD", "camara-1")]})
        captura = obs_captura_ia.Captura(b"JPEG", 640, 360, True)
        with mock.patch.object(obs_captura_ia, "capturar",
                               return_value=captura):
            _cliente, _avisos, partes = self._agregar_camara(
                {"name": "Cámara", "option": "camara-1"}, cliente=cliente)
        self.assertIn("It is black", _texto(partes))
        self.assertIn("Cámara", _texto(partes))

    def test_p4_rechaza_un_nombre_repetido_sin_distinguir_mayusculas(self):
        cliente = Cliente(entradas=(
            {"inputName": "Imagen", "inputKind": "image_source"},))
        with self.assertRaises(obs_cliente.ObsError):
            fuentes_mcp.agregar(
                {"type": "imagen", "name": "imagen",
                 "file": "C:/foto.png"},
                _contexto([]), fabricante=_fabricante(cliente))
        self.assertNotIn(
            "CreateInput", [tipo for tipo, _datos in cliente.llamadas])

    def test_p4_rechaza_un_nombre_vacio(self):
        with self.assertRaises(obs_cliente.ObsError):
            fuentes_mcp.agregar(
                {"type": "imagen", "name": "  ", "file": "C:/foto.png"},
                _contexto([]), fabricante=_fabricante(Cliente()))

    def test_p3_en_vivo_en_la_escena_actual_entra_oculta(self):
        cliente, avisos, partes = self._agregar(
            "ventana", {"name": "Captura", "option": VALOR},
            cliente=Cliente(transmitiendo=True, opciones={
                "window": [item(VENTANA, VALOR)]}))
        creada = _creada(cliente, "Captura")
        self.assertIs(creada["sceneItemEnabled"], False)
        texto = _texto(partes)
        self.assertIn("hidden", texto)
        self.assertIn("Champions, de juego.exe", texto)
        self.assertIn("scene_source_set", texto)
        self.assertEqual(
            avisos[-1],
            "Una aplicación de IA agregó Captura a la escena Escena, "
            "oculta hasta comprobarla.")

    def test_p3_en_vivo_en_otra_escena_entra_visible(self):
        cliente, _avisos, _partes = self._agregar(
            "ventana", {"name": "Captura", "option": VALOR, "scene": "Otra"},
            cliente=Cliente(escenas=("Escena", "Otra"), transmitiendo=True,
                            opciones={"window": [item(VENTANA, VALOR)]}))
        self.assertIs(_creada(cliente, "Captura")["sceneItemEnabled"], True)

    def test_p3_sin_transmitir_entra_visible(self):
        cliente, _avisos, _partes = self._agregar(
            "ventana", {"name": "Captura", "option": VALOR})
        self.assertIs(_creada(cliente, "Captura")["sceneItemEnabled"], True)

    def test_p3_sin_permiso_en_vivo_en_la_escena_actual_rechaza_sin_crear(self):
        self._config(False)
        cliente = Cliente(transmitiendo=True, opciones={
            "window": [item(VENTANA, VALOR)]})
        with self.assertRaises(obs_cliente.ObsError) as error:
            fuentes_mcp.agregar(
                {"type": "ventana", "name": "Captura", "option": VALOR},
                _contexto([]), fabricante=_fabricante(cliente))
        texto = str(error.exception)
        self.assertIn("does not allow", texto)
        self.assertIn("another scene", texto)
        self.assertIn("scene_switch", texto)
        self.assertNotIn(
            "CreateInput", [tipo for tipo, _datos in cliente.llamadas])

    def test_p3_sin_permiso_fuera_del_caso_sigue_agregando(self):
        self._config(False)
        casos = (
            ("Otra escena en vivo", Cliente(
                escenas=("Escena", "Otra"), transmitiendo=True,
                opciones={"window": [item(VENTANA, VALOR)]}), "Otra"),
            ("Sin transmisión", Cliente(
                opciones={"window": [item(VENTANA, VALOR)]}), "Escena"),
        )
        for nombre, cliente, escena in casos:
            with self.subTest(caso=nombre):
                datos = {"type": "ventana", "name": "Captura",
                         "option": VALOR}
                if escena != "Escena":
                    datos["scene"] = escena
                fuentes_mcp.agregar(
                    datos, _contexto([]), fabricante=_fabricante(cliente))
                self.assertIs(
                    _creada(cliente, "Captura")["sceneItemEnabled"], True)

    def test_p4_el_aviso_empieza_con_la_aplicacion(self):
        _cliente, avisos, _partes = self._agregar(
            "imagen", {"name": "Foto", "file": "C:/foto.png"},
            cliente_ia="claude-code")
        self.assertEqual(
            avisos[-1], "Claude Code agregó Foto a la escena Escena.")

    def test_p4_con_solo_mirar_atender_rechaza_source_add(self):
        respuesta = atender.atender(
            {"tool": "source_add",
             "arguments": {"type": "imagen", "name": "Foto",
                           "file": "C:/foto.png"}},
            CONTEXTO, solo_mirar=lambda: True)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], atender.SOLO_MIRAR)


if __name__ == "__main__":
    unittest.main()
