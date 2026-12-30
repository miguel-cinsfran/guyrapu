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
from guyrapu.obs import escucha_microfono
from guyrapu.obs import obs_cliente
from guyrapu.obs import obs_entradas_audio
from tests.rutas_temporales import redirigir_rutas

CONTEXTO = {"version": "1.2.3", "idioma": "es", "config": {}}

DISPOSITIVOS = {
    "Mic/Aux": (("Predeterminado", "default"),
                ("Micrófono (USB)", "{mic-2}")),
    "Audio del escritorio": (("Predeterminado", "default"),
                             ("Altavoces (Realtek)", "{spk-2}")),
}


def _db(multiplicador):
    if multiplicador <= 0:
        return -100.0
    return 20 * math.log10(multiplicador)


def filtro(nombre, tipo, activo=True, ajustes=None):
    return {"filterName": nombre, "filterKind": tipo,
            "filterEnabled": activo, "filterSettings": ajustes or {}}


class DobleCliente:
    """OBS de prueba con silencio, volumen, filtros y dispositivos de verdad."""

    def __init__(self, fuentes=("Mic/Aux", "Audio del escritorio"),
                 silencios=None, volumenes=None, filtros=None,
                 dispositivos=None, actuales=None, monitoring=None,
                 monitor_forzado=None):
        self.fuentes = list(fuentes)
        self.silencios = {nombre: False for nombre in fuentes}
        self.silencios.update(silencios or {})
        self.volumenes = {nombre: (1.0, 0.0) for nombre in fuentes}
        self.volumenes.update(volumenes or {})
        self.filtros = {nombre: list((filtros or {}).get(nombre, ()))
                        for nombre in fuentes}
        self.dispositivos = dict(dispositivos or DISPOSITIVOS)
        self.actuales = {nombre: "" for nombre in fuentes}
        self.actuales.update(actuales or {})
        self.monitoring = {nombre: escucha_microfono.NINGUNA
                           for nombre in fuentes}
        self.monitoring.update(monitoring or {})
        self.monitor_forzado = monitor_forzado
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
        if tipo == "GetInputSettings":
            return {"responseData": {
                "inputKind": "",
                "inputSettings": {
                    "device_id": self.actuales[datos["inputName"]]}}}
        if tipo == "SetInputSettings":
            self.actuales[datos["inputName"]] = (
                datos["inputSettings"]["device_id"])
            return {"responseData": {}}
        if tipo == "GetInputPropertiesListPropertyItems":
            pares = self.dispositivos.get(datos["inputName"], ())
            return {"responseData": {"propertyItems": [
                {"itemName": nombre, "itemValue": valor}
                for nombre, valor in pares]}}
        if tipo == "GetInputAudioMonitorType":
            return {"responseData": {
                "monitorType": self.monitoring[datos["inputName"]]}}
        if tipo == "SetInputAudioMonitorType":
            pedido = datos["monitorType"]
            forzado = self.monitor_forzado or {}
            self.monitoring[datos["inputName"]] = forzado.get(
                pedido, pedido)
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


class TestDispositivos(unittest.TestCase):

    def test_p1_lista_dos_dispositivos_marcando_actual_y_predeterminado(self):
        cliente = DobleCliente(actuales={"Mic/Aux": "{mic-2}"})
        partes = audio_obs.dispositivos_de(
            {"source": "Mic/Aux"}, _contexto([]),
            crear_cliente=_fabricante(cliente))
        texto = partes[0]["text"]
        self.assertIn("Predeterminado (default) (default of Windows)", texto)
        self.assertIn("Micrófono (USB) ({mic-2}) (current)", texto)

    def test_p1_sin_dispositivo_fijo_el_predeterminado_es_el_actual(self):
        cliente = DobleCliente(actuales={"Mic/Aux": ""})
        texto = audio_obs.dispositivos_de(
            {"source": "Mic/Aux"}, _contexto([]),
            crear_cliente=_fabricante(cliente))[0]["text"]
        self.assertIn(
            "Predeterminado (default) (default of Windows) (current)", texto)

    def test_p1_sirve_para_una_fuente_de_salida(self):
        cliente = DobleCliente(actuales={"Audio del escritorio": "{spk-2}"})
        texto = audio_obs.dispositivos_de(
            {"source": "Audio del escritorio"}, _contexto([]),
            crear_cliente=_fabricante(cliente))[0]["text"]
        self.assertIn("Altavoces (Realtek) ({spk-2}) (current)", texto)

    def test_p1_es_de_lectura(self):
        entrada = atender.herramientas.buscar("audio_devices_get")
        self.assertIs(entrada["lectura"], True)


class TestCambioDispositivo(unittest.TestCase):

    def test_p2_cambia_uno_de_la_lista_por_su_nombre_y_avisa(self):
        cliente = DobleCliente(actuales={"Mic/Aux": "default"})
        avisos = []
        with mock.patch.object(
                obs_entradas_audio, "senal_microfono", return_value=True):
            partes = audio_obs.cambiar(
                {"source": "Mic/Aux", "device": "Micrófono (USB)"},
                _contexto(avisos, "claude-code"),
                crear_cliente=_fabricante(cliente))
        self.assertEqual(cliente.actuales["Mic/Aux"], "{mic-2}")
        self.assertEqual(cliente.pedidos("SetInputSettings"), [
            {"inputName": "Mic/Aux",
             "inputSettings": {"device_id": "{mic-2}"}, "overlay": True}])
        texto = partes[0]["text"]
        self.assertIn("Micrófono (USB)", texto)
        self.assertIn("It was Predeterminado", texto)
        self.assertEqual(avisos, [
            "Claude Code cambió el dispositivo de Mic/Aux a "
            "Micrófono (USB)."])

    def test_p2_acepta_el_identificador(self):
        cliente = DobleCliente(actuales={"Mic/Aux": "default"})
        with mock.patch.object(
                obs_entradas_audio, "senal_microfono", return_value=True):
            audio_obs.cambiar(
                {"source": "Mic/Aux", "device": "{mic-2}"}, _contexto([]),
                crear_cliente=_fabricante(cliente))
        self.assertEqual(cliente.actuales["Mic/Aux"], "{mic-2}")

    def test_p2_un_dispositivo_que_no_esta_se_rechaza_con_la_lista(self):
        cliente = DobleCliente()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            audio_obs.cambiar(
                {"source": "Mic/Aux", "device": "Altavoces"},
                _contexto([]), crear_cliente=_fabricante(cliente))
        self.assertIn("Micrófono (USB)", str(contexto.exception))
        self.assertEqual(cliente.pedidos("SetInputSettings"), [])


class TestMonitorizacion(unittest.TestCase):

    def test_p3_cada_valor_manda_el_tipo_de_obs_que_corresponde(self):
        for clave, tipo, desde in (
                ("off", escucha_microfono.NINGUNA,
                 escucha_microfono.MONITOR_Y_SALIDA),
                ("monitor_only", escucha_microfono.SOLO_MONITOR,
                 escucha_microfono.NINGUNA),
                ("monitor_and_output", escucha_microfono.MONITOR_Y_SALIDA,
                 escucha_microfono.NINGUNA)):
            with self.subTest(valor=clave):
                cliente = DobleCliente(monitoring={"Mic/Aux": desde})
                audio_obs.cambiar(
                    {"source": "Mic/Aux", "monitoring": clave},
                    _contexto([]), crear_cliente=_fabricante(cliente))
                self.assertEqual(cliente.pedidos("SetInputAudioMonitorType"), [
                    {"inputName": "Mic/Aux", "monitorType": tipo}])

    def test_p6_dice_el_anterior_y_avisa_con_la_aplicacion(self):
        cliente = DobleCliente(monitoring={
            "Mic/Aux": escucha_microfono.SOLO_MONITOR})
        avisos = []
        partes = audio_obs.cambiar(
            {"source": "Mic/Aux", "monitoring": "monitor_and_output"},
            _contexto(avisos, "claude-code"),
            crear_cliente=_fabricante(cliente))
        texto = partes[0]["text"]
        self.assertIn("Monitor and Output", texto)
        self.assertIn("Monitor Only (mute output)", texto)
        self.assertEqual(avisos, [
            "Claude Code cambió la monitorización de Mic/Aux: "
            "Monitorización activada"])

    def test_si_obs_deja_otro_tipo_dice_el_pedido_y_lo_que_quedo(self):
        cliente = DobleCliente(monitor_forzado={
            escucha_microfono.SOLO_MONITOR:
                escucha_microfono.MONITOR_Y_SALIDA})
        avisos = []
        partes = audio_obs.cambiar(
            {"source": "Mic/Aux", "monitoring": "monitor_only"},
            _contexto(avisos, "claude-code"),
            crear_cliente=_fabricante(cliente))
        texto = partes[0]["text"]
        self.assertIn("Monitor Only (mute output)", texto)
        self.assertIn("Monitor and Output", texto)
        self.assertIn("OBS left", texto)
        self.assertEqual(cliente.pedidos("GetInputAudioMonitorType"), [
            {"inputName": "Mic/Aux"}, {"inputName": "Mic/Aux"}])
        self.assertEqual(avisos, [
            "Claude Code cambió la monitorización de Mic/Aux: "
            "Monitorización activada"])


class TestSenal(unittest.TestCase):

    def _cambiar(self, cliente, avisos=None):
        return audio_obs.cambiar(
            {"source": "Mic/Aux", "device": "{mic-2}"},
            _contexto(avisos if avisos is not None else []),
            crear_cliente=_fabricante(cliente))

    def test_p4_silenciado_lo_dice_sin_medir(self):
        cliente = DobleCliente(silencios={"Mic/Aux": True})
        with mock.patch.object(
                obs_entradas_audio, "senal_microfono") as medir:
            texto = self._cambiar(cliente)[0]["text"]
        medir.assert_not_called()
        self.assertIn("muted in OBS", texto)

    def test_p4_sin_senal_mide_y_lo_dice(self):
        cliente = DobleCliente()
        with mock.patch.object(
                obs_entradas_audio, "senal_microfono",
                return_value=False) as medir:
            texto = self._cambiar(cliente)[0]["text"]
        medir.assert_called_once_with("Mic/Aux")
        self.assertIn("getting no sound", texto)

    def test_p4_con_senal_lo_dice(self):
        cliente = DobleCliente()
        with mock.patch.object(
                obs_entradas_audio, "senal_microfono", return_value=True):
            texto = self._cambiar(cliente)[0]["text"]
        self.assertIn("receiving sound", texto)

    def test_p4_si_no_se_pudo_medir_lo_dice(self):
        cliente = DobleCliente()
        with mock.patch.object(
                obs_entradas_audio, "senal_microfono", return_value=None):
            texto = self._cambiar(cliente)[0]["text"]
        self.assertIn("Could not tell", texto)

    def test_p4_una_fuente_de_salida_no_se_mide(self):
        cliente = DobleCliente()
        with mock.patch.object(
                obs_entradas_audio, "senal_microfono") as medir:
            audio_obs.cambiar(
                {"source": "Audio del escritorio",
                 "device": "Altavoces (Realtek)"}, _contexto([]),
                crear_cliente=_fabricante(cliente))
        medir.assert_not_called()


class TestListaMonitorizacion(unittest.TestCase):

    def test_p5_suma_la_monitorizacion_de_cada_fuente(self):
        cliente = DobleCliente(monitoring={
            "Mic/Aux": escucha_microfono.MONITOR_Y_SALIDA})
        texto = audio_obs.listar(
            {}, _contexto([]), crear_cliente=_fabricante(cliente))[0]["text"]
        self.assertIn(
            "Mic/Aux: active, 100%, 0.0 dB, monitoring: Monitor and Output",
            texto)
        self.assertIn(
            "Audio del escritorio: active, 100%, 0.0 dB, "
            "monitoring: Monitor Off", texto)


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

    def test_p2_sin_cambios_es_error_y_nombra_los_campos(self):
        cliente = DobleCliente()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            audio_obs.cambiar(
                {"source": "Mic/Aux"}, _contexto([]),
                crear_cliente=_fabricante(cliente))
        texto = str(contexto.exception)
        self.assertTrue(texto.startswith("Nothing to change."))
        for campo in ("muted", "volume_percent", "device", "monitoring"):
            self.assertIn(campo, texto)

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

    def test_p3_sin_cambios_es_error_y_nombra_los_campos(self):
        cliente = DobleCliente()
        avisos = []
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            audio_obs.aplicar_filtros(
                {"source": "Mic/Aux"}, _contexto(avisos),
                crear_cliente=_fabricante(cliente))
        texto = str(contexto.exception)
        self.assertTrue(texto.startswith("Nothing to change."))
        for campo in ("noise_suppression", "noise_gate", "gain_db"):
            self.assertIn(campo, texto)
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

    def test_las_cuatro_estan_con_su_esquema_y_marcas(self):
        for nombre, lectura, propiedades in (
                ("audio_list", True, set()),
                ("audio_set", False, {"source", "muted", "volume_percent",
                                      "device", "monitoring"}),
                ("audio_filters_set", False,
                 {"source", "noise_suppression", "noise_gate", "gain_db"}),
                ("audio_devices_get", True, {"source"})):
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
                        audio_obs.obs_cliente, "leer_ajustes",
                        return_value=object()), \
                        mock.patch.object(
                            audio_obs.obs_cliente, "ClienteObs",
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

    def test_p3_por_atender_cambia_la_monitorizacion(self):
        cliente = DobleCliente()
        avisos = []
        with mock.patch.object(
                audio_obs.obs_cliente, "leer_ajustes",
                return_value=object()), \
                mock.patch.object(
                    audio_obs.obs_cliente, "ClienteObs",
                    return_value=cliente):
            respuesta = atender.atender(
                {"tool": "audio_set",
                 "arguments": {"source": "Mic/Aux",
                               "monitoring": "monitor_only"}},
                {**CONTEXTO, "avisar": avisos.append},
                solo_mirar=lambda: False)
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(cliente.pedidos("SetInputAudioMonitorType"), [
            {"inputName": "Mic/Aux",
             "monitorType": escucha_microfono.SOLO_MONITOR}])
        self.assertEqual(avisos, [
            "Una aplicación de IA cambió la monitorización de Mic/Aux: "
            "Solo monitorización (salida silenciada)"])

    def test_audio_devices_get_no_se_rechaza_con_solo_mirar(self):
        cliente = DobleCliente()
        with mock.patch.object(
                audio_obs.obs_cliente, "leer_ajustes",
                return_value=object()), \
                mock.patch.object(
                    audio_obs.obs_cliente, "ClienteObs",
                    return_value=cliente):
            respuesta = atender.atender(
                {"tool": "audio_devices_get",
                 "arguments": {"source": "Mic/Aux"}},
                {**CONTEXTO, "avisar": lambda _frase: None},
                solo_mirar=lambda: True)
        self.assertIs(respuesta["ok"], True)


if __name__ == "__main__":
    unittest.main()
