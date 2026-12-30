# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la herramienta MCP que describe la escena con la IA de Guyrapu."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.ai import ajustes_ia, consulta, protocolos
from guyrapu.core import idioma, paths
from guyrapu.mcp import atender, canal, obs_descripcion_ia, obs_lectura
from guyrapu.obs import obs_captura_ia
from tests.rutas_temporales import redirigir_rutas

CONTEXTO = {"version": "1.2.3", "idioma": "es"}
DESCRIPCION = "Escena Juego: una captura y un texto."
RESPUESTA = "Se ve un juego con texto."
CLAVE_SECRETA = "CLAVE-SECRETA-123"


class GestorFalso:
    """El gestor del panel reducido a lo que usa la herramienta."""

    def __init__(self):
        self._cliente = object()
        self.cerrado = False

    def conectar(self, parada=None):
        pass

    def cerrar(self):
        self.cerrado = True

    def _pedir(self, tipo, datos=None, parada=None):
        return {"baseWidth": 1280, "baseHeight": 720}

    def descripcion_escena(self, escena=None, parada=None):
        return DESCRIPCION


class Envio:
    """Envía falso: guarda el pedido y el plazo, o falla si se pide."""

    def __init__(self, fallo=None):
        self.llamadas = []
        self.fallo = fallo

    def __call__(self, pedido, clave, tiempo_espera):
        self.llamadas.append((pedido, clave, tiempo_espera))
        if self.fallo is not None:
            raise self.fallo
        return protocolos.Respuesta(RESPUESTA)


class TestDescripcion(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self._redirigir = redirigir_rutas(Path(temporal.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self._gestor = GestorFalso()
        fabricante = mock.patch.object(
            obs_descripcion_ia, "GestorPanelObs", lambda: self._gestor)
        fabricante.start()
        self.addCleanup(fabricante.stop)
        self._opciones = mock.patch.object(
            obs_descripcion_ia.obs_captura_ia, "opciones",
            return_value=(obs_captura_ia.OpcionCaptura(
                "Juego", "Juego", 1280, 720),))
        self._opciones.start()
        self.addCleanup(self._opciones.stop)
        capturar = mock.patch.object(
            obs_descripcion_ia.obs_captura_ia, "capturar",
            return_value=obs_captura_ia.Captura(b"JPEG", 1280, 720, False))
        self._capturar = capturar.start()
        self.addCleanup(capturar.stop)
        clave = mock.patch.object(obs_descripcion_ia.consulta_lista.claves, "leer",
                                  return_value="clave-de-prueba")
        clave.start()
        self.addCleanup(clave.stop)
        self._envio = Envio()
        enviar = mock.patch.object(obs_descripcion_ia.envio_ia, "enviar",
                                   self._envio)
        enviar.start()
        self.addCleanup(enviar.stop)

    def _configurar(self, **cambios):
        valores = dict(proveedor="otro", modelo="modelo-x",
                       direccion="https://ejemplo.test/v1",
                       pregunta="Pregunta de Preferencias",
                       tiempo_espera=300, privacidad_aceptada=True)
        valores.update(cambios)
        ruta = paths.config_ini()
        ruta.write_text("[ia]\n", encoding="utf-8")
        ajustes_ia.guardar(ruta, ajustes_ia.AjustesIA(**valores))

    def _pedir(self, argumentos=None, solo=False):
        return atender.atender(
            {"tool": "scene_description_get", "arguments": argumentos or {}},
            CONTEXTO, solo_mirar=lambda: solo)

    def test_p1_devuelve_descripcion_y_respuesta_y_manda_la_pregunta(self):
        self._configurar()
        respuesta = self._pedir({"question": "¿Qué se ve?"})
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(respuesta["parts"][0]["text"],
                         f"{DESCRIPCION}\n\n{RESPUESTA}")
        self.assertEqual(len(self._envio.llamadas), 1)
        cuerpo = str(self._envio.llamadas[0][0].cuerpo)
        self.assertIn("¿Qué se ve?", cuerpo)
        self.assertNotIn("Pregunta de Preferencias", cuerpo)

    def test_p1_sin_question_usa_la_de_preferencias(self):
        self._configurar()
        self.assertIs(self._pedir()["ok"], True)
        cuerpo = str(self._envio.llamadas[0][0].cuerpo)
        self.assertIn("Pregunta de Preferencias", cuerpo)

    def test_p1_sin_scene_captura_la_escena_al_aire(self):
        self._configurar()
        self.assertIs(self._pedir()["ok"], True)
        self.assertEqual(self._capturar.call_args.args[1].fuente, "Juego")

    def test_p2_sin_privacidad_no_captura_ni_envia_y_da_el_motivo(self):
        self._configurar(privacidad_aceptada=False)
        respuesta = self._pedir()
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"],
                         idioma._(obs_descripcion_ia.SIN_PRIVACIDAD))
        self.assertEqual(self._capturar.call_count, 0)
        self.assertEqual(self._envio.llamadas, [])

    def test_envia_con_los_mismos_ajustes_que_dieron_el_permiso(self):
        self._configurar()
        with mock.patch.object(ajustes_ia, "leer",
                               wraps=ajustes_ia.leer) as leer:
            self.assertIs(self._pedir()["ok"], True)
        self.assertEqual(leer.call_count, 1)

    def test_p3_sin_clave_da_el_texto_de_consulta_y_no_envia(self):
        self._configurar(modelo="")
        with mock.patch.object(obs_descripcion_ia.consulta_lista.claves, "leer",
                               return_value=None):
            respuesta = self._pedir()
        esperado = consulta.texto_de_error(consulta.FaltaConfiguracion(
            idioma._(consulta._MSG_MODELO)))
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], esperado)
        self.assertEqual(self._envio.llamadas, [])

    def test_p4_con_captura_negra_no_envia_y_da_el_motivo_de_imagen(self):
        self._configurar()
        self._capturar.return_value = obs_captura_ia.Captura(
            b"JPEG", 1280, 720, True, "sin_fuente", "")
        respuesta = self._pedir()
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"],
                         idioma._(obs_lectura.SIN_FUENTE))
        self.assertEqual(self._envio.llamadas, [])

    def test_p5_recorta_la_espera_y_si_la_ia_tarda_responde_error(self):
        self._configurar()
        self.assertIs(self._pedir()["ok"], True)
        self.assertLess(self._envio.llamadas[0][2], canal.TIMEOUT_RESPUESTA)
        fallo = protocolos.ErrorIA(protocolos.TIEMPO_AGOTADO, "tarde")
        self._envio.fallo = fallo
        respuesta = self._pedir()
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"],
                         consulta.texto_de_error(fallo))

    def test_p6_con_solo_mirar_responde(self):
        self._configurar()
        respuesta = self._pedir(solo=True)
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(len(self._envio.llamadas), 1)

    def test_la_respuesta_no_lleva_la_clave(self):
        self._configurar()
        with mock.patch.object(obs_descripcion_ia.consulta_lista.claves, "leer",
                               return_value=CLAVE_SECRETA):
            respuesta = self._pedir()
        self.assertIs(respuesta["ok"], True)
        self.assertNotIn(CLAVE_SECRETA, respuesta["parts"][0]["text"])

    def test_los_errores_no_filtran_la_clave(self):
        for caso in ("falta_modelo", "fallo_envio"):
            with self.subTest(caso=caso):
                self._configurar(
                    modelo="" if caso == "falta_modelo" else "modelo-x")
                with mock.patch.object(obs_descripcion_ia.consulta_lista.claves, "leer",
                                       return_value=CLAVE_SECRETA):
                    if caso == "fallo_envio":
                        self._envio.fallo = RuntimeError(
                            f"rechazada: {CLAVE_SECRETA}")
                    respuesta = self._pedir()
                self.assertIs(respuesta["ok"], False)
                self.assertNotIn(CLAVE_SECRETA,
                                 respuesta["parts"][0]["text"])
                if caso == "fallo_envio":
                    with self.assertRaises(
                            obs_descripcion_ia.ErrorDescripcion) as contexto:
                        obs_descripcion_ia.describir({}, None)
                    self.assertNotIn(CLAVE_SECRETA,
                                     str(contexto.exception))


if __name__ == "__main__":
    unittest.main()
