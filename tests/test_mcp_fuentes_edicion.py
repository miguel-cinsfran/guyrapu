# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que quitan, renombran y recapturan fuentes."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.mcp import atender
from guyrapu.mcp import fuentes_edicion
from guyrapu.obs import obs_cliente
from tests.rutas_temporales import redirigir_rutas
from tests.test_fuente_nueva import item
from tests.test_mcp_fuentes_mcp import Cliente

CONTEXTO = {"version": "1.2.3", "idioma": "es", "config": {}}
VENTANA = "[juego.exe]: Champions"
VIEJO = "Vieja:Ventana:juego.exe"
NUEVO = "Champions:Ventana:juego.exe"
LEGIBLE = "Champions, de juego.exe"


class ClienteEdicion(Cliente):
    """OBS de prueba que además renombra entradas y cambia visibilidad."""

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        if tipo == "SetInputName":
            self.llamadas.append((tipo, datos))
            antes, nuevo = datos["inputName"], datos["newInputName"]
            for entrada in self.entradas:
                if entrada.get("inputName") == antes:
                    entrada["inputName"] = nuevo
            for elementos in self.elementos.values():
                for elemento in elementos:
                    if elemento.get("sourceName") == antes:
                        elemento["sourceName"] = nuevo
            if antes in self.ajustes:
                self.ajustes[nuevo] = self.ajustes.pop(antes)
            return {"responseData": {}}
        if tipo == "SetSceneItemEnabled":
            self.llamadas.append((tipo, datos))
            for elemento in self.elementos.get(datos.get("sceneName", ""), ()):
                if elemento.get("sceneItemId") == datos.get("sceneItemId"):
                    elemento["sceneItemEnabled"] = datos["sceneItemEnabled"]
            return {"responseData": {}}
        return super().pedir(tipo, datos, parada)


def _fabricante(cliente):
    from guyrapu.obs import obs_panel
    return lambda: obs_panel.GestorPanelObs(cliente)


def _contexto(avisos, cliente=None):
    base = {**CONTEXTO, "avisar": avisos.append}
    if cliente is not None:
        base["client"] = cliente
    return base


def _elemento(identificador, nombre, visible=True):
    return {"sceneItemId": identificador, "sourceName": nombre,
            "sceneItemIndex": 0, "sceneItemEnabled": visible}


def _cliente(escena="Escena", escenas=("Escena",), transmitiendo=False,
             tipo="window_capture", ventana=VIEJO, opciones=None):
    ajustes = {"inputKind": tipo,
               "inputSettings": {"window": ventana} if tipo in (
                   "window_capture", "game_capture") else {"monitor_id": ventana}}
    opciones = dict(opciones or {"window": [item(VENTANA, VIEJO),
                                            item(VENTANA, NUEVO)],
                                 "monitor_id": [item("Pantalla 1", VIEJO),
                                                item("Pantalla 2", NUEVO)]})
    return ClienteEdicion(
        escena=escena, escenas=escenas, transmitiendo=transmitiendo,
        elementos={escena: [_elemento(1, "Captura")]},
        entradas=({"inputName": "Captura", "inputKind": tipo},),
        ajustes={"Captura": ajustes}, opciones=opciones)


def _tipos(cliente):
    return [tipo for tipo, _datos in cliente.llamadas]


def _llamada(cliente, tipo):
    return next(datos for usado, datos in cliente.llamadas if usado == tipo)


class QuitarTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_p1_fuera_de_vivo_quita_de_la_escena_y_avisa(self):
        cliente = _cliente()
        avisos = []
        partes = fuentes_edicion.quitar(
            {"source": "Captura"}, _contexto(avisos, "claude-code"),
            fabricante=_fabricante(cliente))
        self.assertIn("RemoveSceneItem", _tipos(cliente))
        self.assertEqual(_llamada(cliente, "RemoveSceneItem"),
                         {"sceneName": "Escena", "sceneItemId": 1})
        self.assertEqual(
            avisos[-1],
            "Claude Code eliminó Captura de la escena Escena.")
        self.assertIn("Removed the source Captura", partes[0]["text"])

    def test_p1_en_vivo_rechaza_y_dice_que_oculte_y_quite_despues(self):
        cliente = _cliente(transmitiendo=True)
        with self.assertRaises(obs_cliente.ObsError) as error:
            fuentes_edicion.quitar(
                {"source": "Captura"}, _contexto([]),
                fabricante=_fabricante(cliente))
        texto = str(error.exception)
        self.assertIn("hide", texto)
        self.assertIn("after the stream", texto)
        self.assertNotIn("RemoveSceneItem", _tipos(cliente))


class RenombrarTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_p2_rechaza_vacio_y_uno_ocupado(self):
        cliente = _cliente()
        cliente.entradas.append(
            {"inputName": "Otra", "inputKind": "image_source"})
        casos = (
            ("  ", "cannot be empty"),
            ("otra", "already used"),
        )
        for nombre, frase in casos:
            with self.subTest(nombre=nombre):
                with self.assertRaises(obs_cliente.ObsError) as error:
                    fuentes_edicion.renombrar(
                        {"source": "Captura", "name": nombre},
                        _contexto([]), fabricante=_fabricante(cliente))
                self.assertIn(frase, str(error.exception))
        self.assertNotIn("SetInputName", _tipos(cliente))

    def test_p4_el_mismo_nombre_no_es_error(self):
        cliente = _cliente()
        avisos = []
        partes = fuentes_edicion.renombrar(
            {"source": "Captura", "name": "Captura"},
            _contexto(avisos), fabricante=_fabricante(cliente))
        self.assertEqual(
            partes[0]["text"], "The source is already named Captura.")
        self.assertEqual(avisos, [])
        self.assertNotIn("SetInputName", _tipos(cliente))

    def test_p2_renombra_avisa_y_dice_que_cambia_en_todas_las_escenas(self):
        cliente = _cliente()
        avisos = []
        partes = fuentes_edicion.renombrar(
            {"source": "Captura", "name": "Nueva"},
            _contexto(avisos, "claude-code"),
            fabricante=_fabricante(cliente))
        self.assertEqual(_llamada(cliente, "SetInputName"),
                         {"inputName": "Captura", "newInputName": "Nueva"})
        self.assertEqual(
            avisos[-1],
            "Claude Code cambió el nombre de Captura a Nueva.")
        texto = partes[0]["text"]
        self.assertIn("Renamed the source Captura to Nueva", texto)
        self.assertIn("every scene that uses it", texto)


class CapturaTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def _config(self, fuentes_en_vivo):
        texto = ("true" if fuentes_en_vivo else "false")
        (Path(self._tmp.name) / "config.ini").write_text(
            "[mcp]\nfuentes_en_vivo = " + texto + "\n", encoding="utf-8")

    def test_p3_cambia_la_opcion_con_los_ajustes_del_tipo(self):
        cliente = _cliente()
        avisos = []
        partes = fuentes_edicion.cambiar_captura(
            {"source": "Captura", "option": NUEVO},
            _contexto(avisos, "claude-code"),
            fabricante=_fabricante(cliente))
        self.assertEqual(_llamada(cliente, "SetInputSettings"), {
            "inputName": "Captura",
            "inputSettings": {"window": NUEVO},
            "overlay": True})
        self.assertIn("Champions, de juego.exe", partes[0]["text"])
        self.assertIn(VIEJO, partes[0]["text"])
        self.assertEqual(
            avisos[-1],
            "Claude Code cambió lo que captura Captura.")

    def test_p3_rechaza_una_fuente_que_no_es_captura_y_una_opcion_ajena(self):
        imagen = _cliente(tipo="image_source", ventana="C:/foto.png")
        with self.assertRaises(obs_cliente.ObsError) as error:
            fuentes_edicion.cambiar_captura(
                {"source": "Captura", "option": NUEVO}, _contexto([]),
                fabricante=_fabricante(imagen))
        for tipo in ("ventana", "juego", "pantalla"):
            self.assertIn(tipo, str(error.exception))
        self.assertNotIn("SetInputSettings", _tipos(imagen))

        cliente = _cliente()
        with self.assertRaises(obs_cliente.ObsError) as error:
            fuentes_edicion.cambiar_captura(
                {"source": "Captura", "option": "no-existe"}, _contexto([]),
                fabricante=_fabricante(cliente))
        self.assertIn("source_options_get", str(error.exception))
        self.assertNotIn("SetInputSettings", _tipos(cliente))

    def test_p3_sin_permiso_en_vivo_en_la_escena_actual_rechaza_sin_cambiar(self):
        self._config(False)
        cliente = _cliente(transmitiendo=True)
        with self.assertRaises(obs_cliente.ObsError) as error:
            fuentes_edicion.cambiar_captura(
                {"source": "Captura", "option": NUEVO}, _contexto([]),
                fabricante=_fabricante(cliente))
        texto = str(error.exception)
        self.assertIn("does not allow", texto)
        self.assertIn("another scene", texto)
        self.assertIn("scene_switch", texto)
        self.assertNotIn("SetInputSettings", _tipos(cliente))
        self.assertNotIn("SetSceneItemEnabled", _tipos(cliente))

    def test_p3_sin_permiso_fuera_del_caso_sigue_cambiando(self):
        self._config(False)
        casos = (
            ("Otra escena en vivo", _cliente(
                escenas=("Escena", "Otra"), transmitiendo=True), "Otra"),
            ("Sin transmisión", _cliente(transmitiendo=False), "Escena"),
        )
        for nombre, cliente, escena in casos:
            with self.subTest(caso=nombre):
                argumentos = {"source": "Captura", "option": NUEVO}
                if escena != cliente.escena:
                    cliente.elementos["Otra"] = [_elemento(2, "Captura")]
                    argumentos["scene"] = escena
                partes = fuentes_edicion.cambiar_captura(
                    argumentos, _contexto([]), fabricante=_fabricante(cliente))
                self.assertIn("Champions, de juego.exe", partes[0]["text"])
                self.assertNotIn("hidden", partes[0]["text"])

    def test_p4_en_vivo_en_la_escena_actual_oculta_antes_de_aplicar(self):
        cliente = _cliente(transmitiendo=True)
        avisos = []
        partes = fuentes_edicion.cambiar_captura(
            {"source": "Captura", "option": NUEVO},
            _contexto(avisos, "claude-code"),
            fabricante=_fabricante(cliente))
        tipos = _tipos(cliente)
        self.assertIn("SetSceneItemEnabled", tipos)
        self.assertEqual(_llamada(cliente, "SetSceneItemEnabled"), {
            "sceneName": "Escena", "sceneItemId": 1,
            "sceneItemEnabled": False})
        self.assertLess(tipos.index("SetSceneItemEnabled"),
                        tipos.index("SetInputSettings"))
        texto = partes[0]["text"]
        self.assertIn(LEGIBLE, texto)
        self.assertIn("hidden", texto)
        self.assertIn("scene_source_set", texto)
        self.assertEqual(
            avisos[-1],
            "Claude Code cambió lo que captura Captura, oculta hasta "
            "comprobarla.")

    def test_p4_fuera_de_en_vivo_o_de_la_escena_actual_no_toca_la_visibilidad(self):
        casos = (
            ("Otra escena en vivo", _cliente(
                escena="Escena", escenas=("Escena", "Otra"),
                transmitiendo=True), "Otra"),
            ("Sin transmisión", _cliente(transmitiendo=False), "Escena"),
        )
        for nombre, cliente, escena in casos:
            with self.subTest(caso=nombre):
                argumentos = {"source": "Captura", "option": NUEVO}
                if escena != cliente.escena:
                    cliente.elementos["Otra"] = [
                        _elemento(2, "Captura")]
                argumentos["scene"] = escena
                partes = fuentes_edicion.cambiar_captura(
                    argumentos, _contexto([]), fabricante=_fabricante(cliente))
                self.assertNotIn("SetSceneItemEnabled", _tipos(cliente))
                self.assertNotIn("hidden", partes[0]["text"])


class SoloMirarTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_p5_con_solo_mirar_atender_rechaza_las_tres(self):
        pedidos = (
            ("source_remove", {"source": "Captura"}),
            ("source_rename",
             {"source": "Captura", "name": "Nueva"}),
            ("source_capture_set",
             {"source": "Captura", "option": NUEVO}),
        )
        for nombre, argumentos in pedidos:
            with self.subTest(herramienta=nombre):
                respuesta = atender.atender(
                    {"tool": nombre, "arguments": argumentos},
                    CONTEXTO, solo_mirar=lambda: True)
                self.assertIs(respuesta["ok"], False)
                self.assertEqual(
                    respuesta["parts"][0]["text"], atender.SOLO_MIRAR)


if __name__ == "__main__":
    unittest.main()
