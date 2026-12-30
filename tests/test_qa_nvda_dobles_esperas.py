# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los dobles que dejan sin contestar los servicios del carril.

No abren ventanas ni tocan NVDA. Cada doble bloquea hasta que se lo suelta o
se agota su plazo, termina con un error que la aplicación ya maneja y deja
las funciones reales como estaban. Las claves son inventadas y no se escriben
en ningún archivo.
"""

import logging
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.ai import catalogo, claves, envio_ia, opciones_ia, protocolos
from guyrapu.core import config
from guyrapu.ui import clave_elevenlabs
from guyrapu.ui import preferencias_ia_clave
from guyrapu.ui import preferencias_voz_eleven
from guyrapu.youtube import credenciales, youtube_api
from qa.nvda import (dobles_esperas, preparaciones, ventanas_app,
                     ventanas_esperas, ventanas_principal)

CLAVE = "clave-de-prueba"


def _esperar(condicion, plazo=5.0):
    limite = time.monotonic() + plazo
    while time.monotonic() < limite:
        if condicion():
            return True
        time.sleep(0.01)
    return condicion()


def _en_hilo(objetivo):
    """Corre `objetivo` en un hilo y devuelve cómo observarlo."""
    resultado = {}
    termino = threading.Event()

    def correr():
        try:
            resultado["valor"] = objetivo()
        except BaseException as exc:  # la prueba mira qué excepción salió
            resultado["error"] = exc
        finally:
            termino.set()

    hilo = threading.Thread(target=correr, daemon=True)
    hilo.start()
    return hilo, termino, resultado


class _BancoEstados:
    """Ejecuta los estados como lo hace la sonda, en este mismo proceso."""

    def pedir(self, op, **extra):
        if op == "llamar" and extra.get("metodo") == "carril_estado":
            ventanas_principal.carril_estado(None, extra["args"][0])
        return {"datos": {}}


class TestEntradasDeEspera(unittest.TestCase):

    def _entradas(self):
        return {entrada["nombre"]: entrada
                for entrada in ventanas_esperas.VENTANAS}

    def _comprueba_accion(self, accion, control=None):
        self.assertEqual(accion.get("control"), control)
        self.assertEqual(accion["gesto"], "space")
        self.assertTrue(accion["espera"])
        self.assertGreater(accion["plazo_s"], 0)

    def test_las_tres_entradas_estan_en_la_tabla_y_se_preparan_por_estado(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        for nombre in ("espera_ia", "espera_elevenlabs", "espera_youtube"):
            with self.subTest(nombre=nombre):
                self.assertIn(nombre, por_nombre)
                entrada = por_nombre[nombre]
                self.assertEqual(entrada["preparar"], [{
                    "clase": "estado", "nombre": dobles_esperas.ESTADO}])
                self.assertEqual(entrada["deshacer"], [{
                    "clase": "estado", "nombre": dobles_esperas.SOLTAR}])
                self.assertIn(dobles_esperas.ESTADO,
                              ventanas_principal.ESTADOS)
                self.assertIn(dobles_esperas.SOLTAR,
                              ventanas_principal.ESTADOS)
                preparaciones.validar(entrada)

    def test_p1_ia_prueba_y_actualiza_con_doble_pulsacion_sin_control(self):
        entrada = self._entradas()["espera_ia"]
        self.assertEqual(entrada["pagina"], "Inteligencia artificial")
        self.assertEqual(entrada["primero"], "Proveedor:")
        self.assertNotIn("ajustes", entrada)
        acciones = entrada["acciones"]
        self.assertEqual(len(acciones), 4)
        self._comprueba_accion(acciones[0], "Comprobar clave")
        self.assertIn("probando la clave",
                      acciones[0]["espera"].casefold())
        self._comprueba_accion(acciones[1])
        self.assertIn("probando la clave",
                      acciones[1]["espera"].casefold())
        self._comprueba_accion(acciones[2],
                               "Actualizar lista de modelos")
        self.assertIn("actualizando la lista de modelos",
                      acciones[2]["espera"].casefold())
        self._comprueba_accion(acciones[3])
        self.assertIn("actualizando la lista de modelos",
                      acciones[3]["espera"].casefold())
        self.assertEqual(
            sorted(entrada["sonidos_variables"]),
            ["espera", "ia_analizando"])

    def test_p2_elevenlabs_prueba_dos_veces_sin_control(self):
        entrada = self._entradas()["espera_elevenlabs"]
        self.assertEqual(entrada["pagina"], "Voces")
        self.assertEqual(entrada["primero"], "Motor de voz")
        self.assertNotIn("ajustes", entrada)
        acciones = entrada["acciones"]
        self.assertEqual(len(acciones), 2)
        self._comprueba_accion(acciones[0], "Comprobar clave")
        self.assertIn("comprobando", acciones[0]["espera"].casefold())
        self._comprueba_accion(acciones[1])
        self.assertIn("comprobando", acciones[1]["espera"].casefold())
        self.assertEqual(entrada["sonidos_variables"], ["espera"])

    def test_elevenlabs_se_elige_en_memoria_y_se_devuelve_al_soltar(self):
        marco = type("Marco", (), {"_config": {"motor": "sapi"}})()
        ventanas_principal.carril_estado(marco, dobles_esperas.ESTADO)
        try:
            self.assertEqual(marco._config["motor"], "elevenlabs")
        finally:
            ventanas_principal.carril_estado(marco, dobles_esperas.SOLTAR)
        self.assertEqual(marco._config["motor"], "sapi")

    def test_p3_youtube_inicia_sesion_dos_veces_sin_control(self):
        entrada = self._entradas()["espera_youtube"]
        self.assertEqual(entrada["pagina"], "YouTube")
        self.assertEqual(entrada["primero"], "Clave de API:")
        acciones = entrada["acciones"]
        self.assertEqual(len(acciones), 2)
        self._comprueba_accion(acciones[0], "Iniciar sesión")
        self.assertIn("abriendo el navegador",
                      acciones[0]["espera"].casefold())
        self._comprueba_accion(acciones[1])
        self.assertIn("esperando la autorización",
                      acciones[1]["espera"].casefold())
        self.assertEqual(entrada["sonidos_variables"], ["espera"])


class TestDoblesQueNoContestan(unittest.TestCase):

    def tearDown(self):
        dobles_esperas.devolver()

    def test_las_claves_de_prueba_salen_del_doble_sin_tocar_campos(self):
        originales = (
            preferencias_ia_clave.SeccionClaveIA.clave_para_probar,
            preferencias_voz_eleven.BloqueElevenLabs.clave,
            preferencias_voz_eleven.BloqueElevenLabs.preparar_voces,
            credenciales.efectivas,
            youtube_api.google_disponible,
        )
        with (
            mock.patch.object(
                preferencias_ia_clave.SeccionClaveIA, "clave_para_probar",
                side_effect=AssertionError("clave real")),
            mock.patch.object(
                preferencias_voz_eleven.BloqueElevenLabs, "clave",
                side_effect=AssertionError("clave real")),
        ):
            dobles_esperas.poner()
            try:
                self.assertEqual(
                    preferencias_ia_clave.SeccionClaveIA.clave_para_probar(
                        object()), CLAVE)
                self.assertEqual(
                    preferencias_voz_eleven.BloqueElevenLabs.clave(object()),
                    CLAVE)
                self.assertIsNone(
                    preferencias_voz_eleven.BloqueElevenLabs.preparar_voces(
                        object()))
                self.assertEqual(credenciales.efectivas()[
                    "oauth_client_id"], CLAVE)
                self.assertEqual(credenciales.efectivas()[
                    "oauth_client_secret"], CLAVE)
                self.assertTrue(youtube_api.google_disponible())
                self.assertEqual(
                    opciones_ia.modelo_elegido("", ""), "modelo-de-prueba")
                self.assertEqual(
                    opciones_ia.modelo_elegido("otro", ""), "otro")
            finally:
                dobles_esperas.devolver()
        self.assertIs(
            preferencias_ia_clave.SeccionClaveIA.clave_para_probar,
            originales[0])
        self.assertIs(
            preferencias_voz_eleven.BloqueElevenLabs.clave, originales[1])
        self.assertIs(
            preferencias_voz_eleven.BloqueElevenLabs.preparar_voces,
            originales[2])
        self.assertIs(credenciales.efectivas, originales[3])
        self.assertIs(youtube_api.google_disponible, originales[4])

    def test_cada_doble_bloquea_se_suelta_y_devuelve_lo_real(self):
        casos = (
            ("envio_ia", envio_ia, "enviar",
             lambda: envio_ia.enviar(None, CLAVE, 1), protocolos.ErrorIA),
            ("catalogo", catalogo, "descargar",
             lambda: catalogo.descargar(Path("catalogo.json"), "fecha"),
             protocolos.ErrorIA),
            ("youtube", youtube_api, "iniciar_sesion",
             lambda: youtube_api.iniciar_sesion("id", "secreto"), OSError),
        )
        for nombre, modulo, atributo, llamar, esperado in casos:
            with self.subTest(doble=nombre):
                original = getattr(modulo, atributo)
                centinela = mock.Mock(side_effect=AssertionError(
                    f"función real de {nombre}"))
                setattr(modulo, atributo, centinela)
                try:
                    dobles_esperas.poner()
                    try:
                        _hilo, termino, resultado = _en_hilo(llamar)
                        self.assertFalse(
                            termino.wait(0.1),
                            f"{nombre} no esperó a que lo soltaran")
                        dobles_esperas.devolver()
                        self.assertTrue(
                            termino.wait(5.0),
                            f"{nombre} no terminó al soltarlo")
                        self.assertIsInstance(resultado.get("error"),
                                              esperado)
                        self.assertNotIn(CLAVE,
                                         str(resultado.get("error")))
                        self.assertIs(getattr(modulo, atributo), centinela)
                        centinela.assert_not_called()
                    finally:
                        dobles_esperas.devolver()
                finally:
                    setattr(modulo, atributo, original)

    def test_elevenlabs_avisa_del_error_al_soltar_sin_bloquear_la_ventana(self):
        centinela = mock.Mock(side_effect=AssertionError("red real"))
        al_ok = mock.Mock()
        al_fallo = mock.Mock()
        with (
            mock.patch.object(clave_elevenlabs, "comprobar", centinela),
            mock.patch.object(
                dobles_esperas, "_en_ui",
                side_effect=lambda funcion, *args: funcion(*args)),
        ):
            dobles_esperas.poner()
            try:
                _hilo, termino, resultado = _en_hilo(
                    lambda: clave_elevenlabs.comprobar(
                        CLAVE, al_ok, al_fallo))
                self.assertTrue(termino.wait(2.0),
                                "comprobar bloqueó a quien la llamó")
                self.assertFalse(al_fallo.called)
                dobles_esperas.devolver()
                self.assertTrue(_esperar(lambda: al_fallo.called),
                                "el hilo del doble no terminó")
                self.assertIsNone(resultado.get("error"))
                al_ok.assert_not_called()
                self.assertNotIn(CLAVE, str(al_fallo.call_args))
                self.assertIs(clave_elevenlabs.comprobar, centinela)
                centinela.assert_not_called()
            finally:
                dobles_esperas.devolver()

    def test_devolver_suelta_los_hilos_y_restaura_aunque_falle_el_recorrido(
            self):
        centinela = mock.Mock(side_effect=AssertionError("red real"))
        entrada = {
            "nombre": "prueba",
            "preparar": [{"clase": "estado",
                          "nombre": dobles_esperas.ESTADO}],
            "deshacer": [{"clase": "estado",
                          "nombre": dobles_esperas.SOLTAR}],
        }
        with mock.patch.object(envio_ia, "enviar", centinela):
            for falla in (False, True):
                with self.subTest(falla=falla):
                    banco = _BancoEstados()
                    hilo = termino = resultado = None
                    try:
                        if falla:
                            with self.assertRaises(RuntimeError):
                                with preparaciones.preparada(banco, entrada):
                                    hilo, termino, resultado = _en_hilo(
                                        lambda: envio_ia.enviar(
                                            None, CLAVE, 1))
                                    self.assertFalse(termino.wait(0.1))
                                    raise RuntimeError("falló el recorrido")
                        else:
                            with preparaciones.preparada(banco, entrada):
                                hilo, termino, resultado = _en_hilo(
                                    lambda: envio_ia.enviar(
                                        None, CLAVE, 1))
                                self.assertFalse(termino.wait(0.1))
                        self.assertTrue(termino.wait(5.0),
                                        "el hilo no terminó al deshacer")
                        self.assertIsInstance(resultado.get("error"),
                                              protocolos.ErrorIA)
                        self.assertIs(envio_ia.enviar, centinela)
                    finally:
                        if hilo is not None and hilo.is_alive():
                            dobles_esperas.devolver()
                            hilo.join(2.0)

    def test_ningun_doble_escribe_la_clave_ni_sale_a_internet(self):
        escrituras = []

        def prohibido(*args, **kwargs):
            escrituras.append((args, kwargs))
            raise AssertionError("acceso real prohibido")

        registros = []

        class Manejador(logging.Handler):
            def emit(self, record):
                registros.append(self.format(record))

        manejador = Manejador()
        raiz = logging.getLogger()
        nivel_previo = raiz.level
        raiz.addHandler(manejador)
        raiz.setLevel(logging.DEBUG)
        try:
            with (
                mock.patch.object(envio_ia, "enviar", side_effect=prohibido),
                mock.patch.object(catalogo, "descargar",
                                  side_effect=prohibido),
                mock.patch.object(clave_elevenlabs, "comprobar",
                                  side_effect=prohibido),
                mock.patch.object(youtube_api, "iniciar_sesion",
                                  side_effect=prohibido),
                mock.patch.object(credenciales, "guardar",
                                  side_effect=prohibido),
                mock.patch.object(credenciales, "guardar_campo",
                                  side_effect=prohibido),
                mock.patch.object(claves, "guardar", side_effect=prohibido),
                mock.patch.object(config, "guardar_opciones",
                                  side_effect=prohibido),
                mock.patch("urllib.request.urlopen", side_effect=prohibido),
            ):
                dobles_esperas.poner()
                try:
                    self.assertEqual(
                        preferencias_ia_clave.SeccionClaveIA
                        .clave_para_probar(object()), CLAVE)
                    self.assertEqual(
                        preferencias_voz_eleven.BloqueElevenLabs
                        .clave(object()), CLAVE)
                    self.assertEqual(
                        credenciales.efectivas()["oauth_client_id"], CLAVE)
                    self.assertEqual(
                        credenciales.cargar()["oauth_client_id"], "")
                    hilos = [
                        _en_hilo(lambda: envio_ia.enviar(None, CLAVE, 1)),
                        _en_hilo(lambda: catalogo.descargar(
                            Path("catalogo.json"), "fecha")),
                        _en_hilo(lambda: youtube_api.iniciar_sesion(
                            "id", "secreto")),
                    ]
                    for _hilo, termino, resultado in hilos:
                        self.assertFalse(termino.wait(0.1))
                        self.assertNotIn(CLAVE, resultado)
                    dobles_esperas.devolver()
                    for _hilo, termino, resultado in hilos:
                        self.assertTrue(termino.wait(5.0))
                        self.assertNotIn(CLAVE, str(resultado.get("error")))
                finally:
                    dobles_esperas.devolver()
        finally:
            raiz.removeHandler(manejador)
            raiz.setLevel(nivel_previo)
        self.assertEqual(escrituras, [])
        self.assertTrue(all(CLAVE not in registro
                            for registro in registros))


if __name__ == "__main__":
    unittest.main()
