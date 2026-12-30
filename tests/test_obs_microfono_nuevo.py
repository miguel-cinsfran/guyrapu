# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de cómo se agrega a OBS el micrófono predeterminado de Windows.

Sin ventanas: todo pasa por un cliente falso que guarda escenas y entradas.
"""

import unittest

from guyrapu.obs import obs_cliente
from guyrapu.obs import obs_microfono_nuevo
from guyrapu.obs import tipos_obs


class ClienteFalso:
    def __init__(self, escenas=("Escena",), actual="", entradas=(),
                 ajustes=None, fallo_crear=None, fallo_en_escena=None):
        self.escenas = list(escenas)
        self.actual = actual or self.escenas[0]
        self.entradas = [dict(entrada) for entrada in entradas]
        self.ajustes = {nombre: dict(valores)
                        for nombre, valores in (ajustes or {}).items()}
        self.fallo_crear = fallo_crear
        self.fallo_en_escena = dict(fallo_en_escena or {})
        self.elementos = {escena: [] for escena in self.escenas}
        self.llamadas = []
        self.siguiente_id = 0

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        self.llamadas.append((tipo, datos))
        if tipo == "GetCurrentProgramScene":
            return {"responseData": {
                "currentProgramSceneName": self.actual}}
        if tipo == "GetSceneList":
            return {"responseData": {
                "scenes": [{"sceneName": escena}
                           for escena in self.escenas]}}
        if tipo == "GetInputList":
            return {"responseData": {
                "inputs": [dict(entrada) for entrada in self.entradas]}}
        if tipo == "CreateInput":
            if self.fallo_crear is not None:
                raise self.fallo_crear
            nombre = datos["inputName"]
            self.entradas.append({
                "inputName": nombre,
                "inputKind": datos.get("inputKind", ""),
                "inputKindCaps": 1 << 1})
            self.ajustes[nombre] = dict(datos.get("inputSettings") or {})
            self.siguiente_id += 1
            self.elementos[datos["sceneName"]].append({
                "sceneItemId": self.siguiente_id,
                "sourceName": nombre})
            return {"responseData": {"sceneItemId": self.siguiente_id}}
        if tipo == "CreateSceneItem":
            escena = datos["sceneName"]
            if escena in self.fallo_en_escena:
                raise self.fallo_en_escena[escena]
            self.siguiente_id += 1
            self.elementos[escena].append({
                "sceneItemId": self.siguiente_id,
                "sourceName": datos["sourceName"]})
            return {"responseData": {"sceneItemId": self.siguiente_id}}
        raise AssertionError(f"Pedido inesperado: {tipo}")

    def tipos(self):
        return [llamada[0] for llamada in self.llamadas]

    def fuentes_en(self, escena):
        return [elemento["sourceName"]
                for elemento in self.elementos[escena]]

    def microfonos(self):
        return [entrada["inputName"] for entrada in self.entradas
                if entrada["inputKind"] == tipos_obs.MICROFONO]


def _pedido(cliente, tipo):
    return next(datos for llamado, datos in cliente.llamadas
                if llamado == tipo)


class AgregarMicrofonoTest(unittest.TestCase):

    def test_una_escena_crea_el_microfono_predeterminado_en_ella(self):
        cliente = ClienteFalso(
            entradas=({"inputName": "Texto", "inputKind": tipos_obs.TEXTO},),
            ajustes={"Texto": {"text": "hola"}})
        self.assertEqual(obs_microfono_nuevo.agregar(cliente), "Micrófono")
        crear = _pedido(cliente, "CreateInput")
        self.assertEqual(crear["sceneName"], "Escena")
        self.assertEqual(crear["inputKind"], tipos_obs.MICROFONO)
        self.assertEqual(crear["inputSettings"], {"device_id": "default"})
        self.assertTrue(crear["sceneItemEnabled"])
        self.assertEqual(cliente.fuentes_en("Escena"), ["Micrófono"])
        self.assertEqual(cliente.microfonos(), ["Micrófono"])
        self.assertEqual(cliente.ajustes["Texto"], {"text": "hola"})
        self.assertNotIn("CreateSceneItem", cliente.tipos())
        for prohibido in ("SetInputMute", "SetInputVolume",
                          "SetInputSettings"):
            self.assertNotIn(prohibido, cliente.tipos())

    def test_con_tres_escenas_la_pone_en_todas(self):
        cliente = ClienteFalso(
            escenas=("Uno", "Dos", "Tres"), actual="Dos")
        self.assertEqual(obs_microfono_nuevo.agregar(cliente), "Micrófono")
        self.assertEqual(_pedido(cliente, "CreateInput")["sceneName"], "Dos")
        self.assertEqual(cliente.microfonos(), ["Micrófono"])
        for escena in cliente.escenas:
            self.assertEqual(cliente.fuentes_en(escena), ["Micrófono"])
        otras = [datos["sceneName"] for tipo, datos in cliente.llamadas
                 if tipo == "CreateSceneItem"]
        self.assertEqual(otras, ["Uno", "Tres"])

    def test_el_nombre_ocupado_usa_el_primero_libre(self):
        cliente = ClienteFalso(
            entradas=({"inputName": "Micrófono",
                       "inputKind": tipos_obs.TEXTO},))
        self.assertEqual(obs_microfono_nuevo.agregar(cliente), "Micrófono 2")
        self.assertEqual(_pedido(cliente, "CreateInput")["inputName"],
                         "Micrófono 2")

    def test_un_microfono_aparecido_entre_medio_no_crea_otro(self):
        cliente = ClienteFalso(
            escenas=("Uno", "Dos"),
            entradas=({"inputName": "Mic/Aux",
                       "inputKind": tipos_obs.MICROFONO},))
        self.assertEqual(obs_microfono_nuevo.agregar(cliente), "Mic/Aux")
        self.assertNotIn("CreateInput", cliente.tipos())
        self.assertNotIn("CreateSceneItem", cliente.tipos())
        self.assertEqual(len(cliente.microfonos()), 1)

    def test_si_una_escena_no_acepta_la_fuente_queda_en_las_demas(self):
        error = obs_cliente.ObsError("La escena no acepta la fuente.")
        cliente = ClienteFalso(
            escenas=("Uno", "Dos", "Tres"), actual="Uno",
            fallo_en_escena={"Dos": error})
        self.assertEqual(obs_microfono_nuevo.agregar(cliente), "Micrófono")
        self.assertEqual(cliente.fuentes_en("Uno"), ["Micrófono"])
        self.assertEqual(cliente.fuentes_en("Dos"), [])
        self.assertEqual(cliente.fuentes_en("Tres"), ["Micrófono"])
        otras = [datos["sceneName"] for tipo, datos in cliente.llamadas
                 if tipo == "CreateSceneItem"]
        self.assertEqual(otras, ["Dos", "Tres"])

    def test_si_falla_al_crear_no_toca_las_escenas_y_propaga(self):
        error = obs_cliente.ObsError("OBS no pudo crear el micrófono.")
        cliente = ClienteFalso(
            escenas=("Uno", "Dos"), actual="Uno", fallo_crear=error)
        with self.assertRaises(obs_cliente.ObsError) as fallo:
            obs_microfono_nuevo.agregar(cliente)
        self.assertIs(fallo.exception, error)
        self.assertEqual(
            [tipo for tipo in cliente.tipos() if tipo.startswith("Create")],
            ["CreateInput"])
        self.assertEqual(cliente.fuentes_en("Uno"), [])
        self.assertEqual(cliente.fuentes_en("Dos"), [])


if __name__ == "__main__":
    unittest.main()
