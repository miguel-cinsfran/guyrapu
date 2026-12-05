# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que leen y cambian el audio de OBS."""

import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.mcp import atender
from guyrapu.mcp import audio_obs
from guyrapu.obs import obs_cliente
from tests.rutas_temporales import redirigir_rutas

CONTEXTO = {"version": "1.2.3", "idioma": "es", "config": {}}


def _db(multiplicador):
    if multiplicador <= 0:
        return -100.0
    return 20 * math.log10(multiplicador)


def filtro(nombre, tipo, activo=True, ajustes=None):
    return {"filterName": nombre, "filterKind": tipo,
            "filterEnabled": activo, "filterSettings": ajustes or {}}


class DobleCliente:
    """OBS de prueba con silencio, volumen y filtros de verdad."""

    def __init__(self, fuentes=("Mic/Aux", "Audio del escritorio"),
                 silencios=None, volumenes=None, filtros=None):
        self.fuentes = list(fuentes)
        self.silencios = {nombre: False for nombre in fuentes}
        self.silencios.update(silencios or {})
        self.volumenes = {nombre: (1.0, 0.0) for nombre in fuentes}
        self.volumenes.update(volumenes or {})
        self.filtros = {nombre: list((filtros or {}).get(nombre, ()))
                        for nombre in fuentes}
        self.transmitiendo = False
        self.llamadas = []
        self.conectado = False

    def conectar(self, parada=None):
        self.conectado = True

    def cerrar(self):
        self.conectado = False

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        self.llamadas.append((tipo, datos, parada))
        if tipo == "GetInputList":
            return {"responseData": {"inputs": [
                {"inputName": nombre} for nombre in self.fuentes]}}
        if tipo == "GetInputMute":
            return {"responseData": {
                "inputMuted": self.silencios[datos["inputName"]]}}
        if tipo == "SetInputMute":
            self.silencios[datos["inputName"]] = bool(datos["inputMuted"])
            return {"responseData": {}}
        if tipo == "GetInputVolume":
            multiplicador, db = self.volumenes[datos["inputName"]]
            return {"responseData": {"inputVolumeMul": multiplicador,
                                     "inputVolumeDb": db}}
        if tipo == "SetInputVolume":
            multiplicador = datos["inputVolumeMul"]
            self.volumenes[datos["inputName"]] = (
                multiplicador, _db(multiplicador))
            return {"responseData": {}}
        if tipo == "GetStreamStatus":
            return {"responseData": {"outputActive": self.transmitiendo}}
        if tipo == "GetSourceFilterList":
            return {"responseData": {"filters": list(
                self.filtros[datos["sourceName"]])}}
        if tipo == "CreateSourceFilter":
            self.filtros[datos["sourceName"]].append(filtro(
                datos["filterName"], datos["filterKind"], True,
                datos.get("filterSettings")))
            return {"responseData": {}}
        if tipo == "SetSourceFilterEnabled":
            for existente in self.filtros[datos["sourceName"]]:
                if existente["filterName"] == datos["filterName"]:
                    existente["filterEnabled"] = bool(datos["filterEnabled"])
            return {"responseData": {}}
        if tipo == "SetSourceFilterSettings":
            for existente in self.filtros[datos["sourceName"]]:
                if existente["filterName"] == datos["filterName"]:
                    existente["filterSettings"] = dict(
                        datos["filterSettings"])
            return {"responseData": {}}
        return {"responseData": {}}

    def pedidos(self, tipo):
        return [datos for nombre, datos, _parada in self.llamadas
                if nombre == tipo]


def _contexto(avisos, cliente=None):
    base = {**CONTEXTO, "avisar": avisos.append}
    if cliente is not None:
        base["client"] = cliente
    return base


def _fabricante(cliente):
    return lambda: cliente


class TestLista(unittest.TestCase):

    def test_p1_lista_dos_fuentes_con_su_estado_volumen_y_db(self):
        cliente = DobleCliente(
            silencios={"Audio del escritorio": True},
            volumenes={"Mic/Aux": (0.5, -6.0),
                       "Audio del escritorio": (1.0, 0.0)})
        partes = audio_obs.listar({}, _contexto([]),
                                  crear_cliente=_fabricante(cliente))
        texto = partes[0]["text"]
        self.assertIn("Mic/Aux: active", texto)
        self.assertIn("50%", texto)
        self.assertIn("-6.0 dB", texto)
        self.assertIn("Audio del escritorio: muted", texto)
        self.assertIn("100%", texto)

    def test_p1_es_de_lectura(self):
        entrada = atender.herramientas.buscar("audio_list")
        self.assertIs(entrada["lectura"], True)


class TestCambio(unittest.TestCase):

    def test_p2_silencia_y_avisa(self):
        cliente = DobleCliente()
        avisos = []
        partes = audio_obs.cambiar(
            {"source": "Mic/Aux", "muted": True},
            _contexto(avisos, "claude-code"),
            crear_cliente=_fabricante(cliente))
        self.assertTrue(cliente.silencios["Mic/Aux"])
        self.assertEqual(cliente.pedidos("SetInputMute"),
                         [{"inputName": "Mic/Aux", "inputMuted": True}])
        self.assertIn("was active", partes[0]["text"])
        self.assertEqual(avisos, ["Claude Code silenció Mic/Aux."])

    def test_p2_activa_y_avisa(self):
        cliente = DobleCliente(silencios={"Mic/Aux": True})
        avisos = []
        partes = audio_obs.cambiar(
            {"source": "Mic/Aux", "muted": False},
            _contexto(avisos, "claude-code"),
            crear_cliente=_fabricante(cliente))
        self.assertFalse(cliente.silencios["Mic/Aux"])
        self.assertEqual(cliente.pedidos("SetInputMute"),
                         [{"inputName": "Mic/Aux", "inputMuted": False}])
        self.assertIn("was muted", partes[0]["text"])
        self.assertEqual(avisos, ["Claude Code activó Mic/Aux."])

    def test_p2_si_ya_estaba_asi_lo_dice_sin_pedir_nada(self):
        cliente = DobleCliente(silencios={"Mic/Aux": True})
        avisos = []
        partes = audio_obs.cambiar(
            {"source": "Mic/Aux", "muted": True}, _contexto(avisos),
            crear_cliente=_fabricante(cliente))
        self.assertEqual(cliente.pedidos("SetInputMute"), [])
        self.assertIn("already muted", partes[0]["text"])
        self.assertEqual(avisos, [])

    def test_p2_cambia_el_volumen_y_responde_el_anterior(self):
        cliente = DobleCliente(volumenes={"Mic/Aux": (1.0, 0.0)})
        avisos = []
        partes = audio_obs.cambiar(
            {"source": "Mic/Aux", "volume_percent": 50},
            _contexto(avisos, "claude-code"),
            crear_cliente=_fabricante(cliente))
        self.assertAlmostEqual(cliente.volumenes["Mic/Aux"][0], 0.5)
        self.assertEqual(cliente.pedidos("SetInputVolume"),
                         [{"inputName": "Mic/Aux", "inputVolumeMul": 0.5}])
        texto = partes[0]["text"]
        self.assertIn("50%", texto)
        self.assertIn("100%", texto)
        self.assertEqual(
            avisos, ["Claude Code cambió el volumen de Mic/Aux a 50 %."])

    def test_p2_sin_cambios_lo_dice(self):
        cliente = DobleCliente()
        partes = audio_obs.cambiar(
            {"source": "Mic/Aux"}, _contexto([]),
            crear_cliente=_fabricante(cliente))
        self.assertEqual(partes, [{"text": audio_obs.NADA}])

    def test_p2_fuente_desconocida_se_rechaza_con_la_lista(self):
        cliente = DobleCliente()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            audio_obs.cambiar(
                {"source": "Fantasma", "muted": True}, _contexto([]),
                crear_cliente=_fabricante(cliente))
        self.assertIn("Mic/Aux", str(contexto.exception))
        self.assertIn("Audio del escritorio", str(contexto.exception))

    def test_p4_con_transmision_activa_pide_a_obs_igual(self):
        cliente = DobleCliente()
        cliente.transmitiendo = True
        audio_obs.cambiar(
            {"source": "Mic/Aux", "muted": True}, _contexto([]),
            crear_cliente=_fabricante(cliente))
        self.assertEqual(len(cliente.pedidos("SetInputMute")), 1)


class TestFiltros(unittest.TestCase):

    def test_p3_aplica_y_deja_lo_no_pedido_como_estaba(self):
        filtros = {"Mic/Aux": [
            filtro("Eliminación de ruido", "noise_suppress_filter_v2"),
            filtro("Ganancia", "gain_filter", True, {"db": 6})]}
        cliente = DobleCliente(filtros=filtros)
        avisos = []
        partes = audio_obs.aplicar_filtros(
            {"source": "Mic/Aux", "noise_gate": True},
            _contexto(avisos, "claude-code"),
            crear_cliente=_fabricante(cliente))
        estado = {existente["filterKind"]: existente for existente
                  in cliente.filtros["Mic/Aux"]}
        self.assertTrue(estado["noise_suppress_filter_v2"]["filterEnabled"])
        self.assertTrue(estado["noise_gate_filter"]["filterEnabled"])
        self.assertEqual(estado["gain_filter"]["filterSettings"], {"db": 6})
        self.assertEqual(avisos, [
            "Claude Code cambió los filtros de Mic/Aux: "
            "Filtros del micrófono aplicados. Eliminación de ruido activada. "
            "Puerta anti-ruidos activada. Ganancia: Subir 6 dB."])
        self.assertIn("Puerta anti-ruidos", partes[0]["text"])

    def test_p3_fuente_desconocida_se_rechaza_con_la_lista(self):
        cliente = DobleCliente()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            audio_obs.aplicar_filtros(
                {"source": "Fantasma", "noise_gate": True}, _contexto([]),
                crear_cliente=_fabricante(cliente))
        self.assertIn("Mic/Aux", str(contexto.exception))

    def test_p3_sin_cambios_lo_dice(self):
        cliente = DobleCliente()
        avisos = []
        partes = audio_obs.aplicar_filtros(
            {"source": "Mic/Aux"}, _contexto(avisos),
            crear_cliente=_fabricante(cliente))
        self.assertEqual(partes, [{"text": audio_obs.NADA}])
        self.assertEqual(avisos, [])

    def test_p4_con_transmision_activa_pide_a_obs_igual(self):
        cliente = DobleCliente()
        cliente.transmitiendo = True
        audio_obs.aplicar_filtros(
            {"source": "Mic/Aux", "noise_suppression": True},
            _contexto([]), crear_cliente=_fabricante(cliente))
        self.assertEqual(len(cliente.pedidos("CreateSourceFilter")), 1)


class TestRegistro(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_las_tres_estan_con_su_esquema_y_marcas(self):
        for nombre, lectura, propiedades in (
                ("audio_list", True, set()),
                ("audio_set", False, {"source", "muted", "volume_percent"}),
                ("audio_filters_set", False,
                 {"source", "noise_suppression", "noise_gate", "gain_db"})):
            with self.subTest(herramienta=nombre):
                entrada = atender.herramientas.buscar(nombre)
                self.assertIsNotNone(entrada)
                self.assertIs(entrada["lectura"], lectura)
                self.assertIs(entrada["destructiva"], False)
                self.assertEqual(
                    entrada["hilo"], atender.herramientas.HILO_TRABAJO)
                esquema = entrada["input_schema"]
                self.assertIs(esquema["additionalProperties"], False)
                self.assertEqual(set(esquema["properties"]), propiedades)
                self.assertIn(nombre, atender.ATENDER)

    def test_p2_volume_percent_fuera_de_rango_se_rechaza_sin_pedir_a_obs(self):
        for valor in (150, -1):
            with self.subTest(valor=valor):
                with mock.patch.object(
                        audio_obs, "_cliente_por_defecto",
                        side_effect=AssertionError("pidió a OBS")) as fabrica:
                    respuesta = atender.atender(
                        {"tool": "audio_set",
                         "arguments": {"source": "Mic/Aux",
                                       "volume_percent": valor}},
                        {**CONTEXTO, "avisar": lambda _frase: None},
                        solo_mirar=lambda: False)
                self.assertIs(respuesta["ok"], False)
                self.assertIn(
                    "volume_percent", respuesta["parts"][0]["text"])
                fabrica.assert_not_called()

    def test_p4_solo_mirar_rechaza_los_dos_cambios(self):
        for nombre, argumentos in (
                ("audio_set", {"source": "Mic/Aux", "muted": True}),
                ("audio_filters_set",
                 {"source": "Mic/Aux", "noise_gate": True})):
            with self.subTest(herramienta=nombre):
                respuesta = atender.atender(
                    {"tool": nombre, "arguments": argumentos},
                    {**CONTEXTO, "avisar": lambda _frase: None},
                    solo_mirar=lambda: True)
                self.assertIs(respuesta["ok"], False)
                self.assertEqual(
                    respuesta["parts"][0]["text"], atender.SOLO_MIRAR)


if __name__ == "__main__":
    unittest.main()
