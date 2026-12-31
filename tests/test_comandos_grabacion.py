# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas sin ventana de `guyrapu/ui/comandos_grabacion.py`."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.obs import conexion_corta, grabaciones, obs_cliente
from guyrapu.ui import comandos_grabacion, orden_de_obs


def _llamada_inmediata(funcion, *args, **kwargs):
    return funcion(*args, **kwargs)


class HiloInmediato:
    """Doble de `diagnostico.crear_hilo` que ejecuta el objetivo al arrancar."""

    def __init__(self, target, nombre, **kwargs):
        self.target = target
        self.nombre = nombre
        self.daemon = kwargs.get("daemon", True)
        self.iniciado = False

    def start(self):
        self.iniciado = True
        self.target()


class GestorGrabacionFalso:
    """Doble de GestorPanelObs para los comandos de grabación del menú."""

    def __init__(self, grabando=False, en_pausa=False, fallo=None,
                 ruta_grabacion=""):
        self.grabando = grabando
        self.en_pausa = en_pausa
        self.fallo = fallo
        self.ruta_grabacion = ruta_grabacion
        self.llamadas = []
        self.cerrado = False

    def conectar(self):
        self.llamadas.append("conectar")
        if self.fallo is not None:
            raise self.fallo

    def cerrar(self):
        self.cerrado = True

    def estado_grabacion(self):
        self.llamadas.append("estado_grabacion")
        return {"outputActive": self.grabando, "outputPaused": self.en_pausa,
                "outputTimecode": "00:00:00.000"}

    def alternar_grabacion(self):
        self.llamadas.append("alternar_grabacion")
        self.grabando = not self.grabando
        return self.grabando

    def alternar_grabacion_con_ruta(self):
        self.llamadas.append("alternar_grabacion_con_ruta")
        self.grabando = not self.grabando
        return self.grabando, "" if self.grabando else self.ruta_grabacion

    def alternar_pausa_grabacion(self):
        anterior = self.en_pausa
        self.en_pausa = not self.en_pausa
        self.llamadas.append("alternar_pausa_grabacion")
        return self.en_pausa, anterior


class TestComandosGrabacion(unittest.TestCase):

    def _correr(self, funcion, gestor=None, config=None):
        gestor = gestor or GestorGrabacionFalso()
        gestor._cliente = object()

        def alternar(cliente, perfil, parada=None):
            activa, ruta = gestor.alternar_grabacion_con_ruta()
            return activa, ruta, ""

        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=gestor), \
                mock.patch.object(orden_de_obs.diagnostico,
                                  "crear_hilo", HiloInmediato), \
                mock.patch.object(comandos_grabacion.perfil_grabacion,
                                  "alternar", side_effect=alternar), \
                mock.patch.object(orden_de_obs, "avisar") as avisar:
            funcion(SimpleNamespace(_config=config or {}))
        return gestor, avisar

    def test_alternar_grabacion_inicia_y_avisa_como_el_panel(self):
        gestor, avisar = self._correr(
            comandos_grabacion.alternar_grabacion,
            GestorGrabacionFalso(grabando=False))
        self.assertTrue(gestor.grabando)
        avisar.assert_called_once_with("Grabación iniciada", "grabacion_iniciada")
        self.assertTrue(gestor.cerrado)

    def test_alternar_grabacion_pasa_el_perfil_de_la_configuracion(self):
        gestor = GestorGrabacionFalso(grabando=False)
        gestor._cliente = object()
        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=gestor), \
                mock.patch.object(orden_de_obs.diagnostico,
                                  "crear_hilo", HiloInmediato), \
                mock.patch.object(comandos_grabacion.perfil_grabacion,
                                  "alternar",
                                  return_value=(True, "", "")) as alternar, \
                mock.patch.object(orden_de_obs, "avisar"):
            comandos_grabacion.alternar_grabacion(
                SimpleNamespace(_config={"perfil_grabar": "Grabar"}))
        alternar.assert_called_once_with(gestor._cliente, "Grabar")

    def test_alternar_grabacion_antepone_el_aviso_al_anuncio(self):
        gestor = GestorGrabacionFalso(grabando=False)
        gestor._cliente = object()
        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=gestor), \
                mock.patch.object(orden_de_obs.diagnostico,
                                  "crear_hilo", HiloInmediato), \
                mock.patch.object(
                    comandos_grabacion.perfil_grabacion, "alternar",
                    return_value=(True, "",
                                  "Con el directo en marcha, se graba "
                                  "con el perfil Directo.")), \
                mock.patch.object(orden_de_obs, "avisar") as avisar:
            comandos_grabacion.alternar_grabacion(
                SimpleNamespace(_config={"perfil_grabar": "Grabar"}))
        avisar.assert_called_once_with(
            "Con el directo en marcha, se graba con el perfil Directo. "
            "Grabación iniciada", "grabacion_iniciada")

    def test_alternar_grabacion_detiene_y_avisa_como_el_panel(self):
        gestor, avisar = self._correr(
            comandos_grabacion.alternar_grabacion,
            GestorGrabacionFalso(grabando=True))
        self.assertFalse(gestor.grabando)
        avisar.assert_called_once_with("Grabación detenida", "grabacion_detenida")
        self.assertTrue(gestor.cerrado)

    def test_detener_con_ruta_anuncia_el_archivo_y_lo_anota(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "grabaciones.json"
            gestor = GestorGrabacionFalso(
                grabando=True, ruta_grabacion="C:/Videos/x.mp4")
            with mock.patch.object(grabaciones.paths, "grabaciones",
                                   return_value=ruta):
                gestor, avisar = self._correr(
                    comandos_grabacion.alternar_grabacion, gestor)
            self.assertEqual(grabaciones.leer(ruta),
                             [{"ruta": "C:/Videos/x.mp4", "fecha": mock.ANY}])
        avisar.assert_called_once_with("Grabación guardada: x.mp4", "grabacion_detenida")

    def test_pausar_avisa_y_suena_como_el_panel(self):
        gestor, avisar = self._correr(
            comandos_grabacion.alternar_pausa_grabacion,
            GestorGrabacionFalso(grabando=True, en_pausa=False))
        self.assertTrue(gestor.en_pausa)
        avisar.assert_called_once_with("Grabación en pausa", "grabacion_en_pausa")

    def test_reanudar_avisa_y_suena_como_el_panel(self):
        gestor, avisar = self._correr(
            comandos_grabacion.alternar_pausa_grabacion,
            GestorGrabacionFalso(grabando=True, en_pausa=True))
        self.assertFalse(gestor.en_pausa)
        avisar.assert_called_once_with("Grabación reanudada", "grabacion_reanudada")

    def test_pausar_sin_grabacion_avisa_y_no_toca_obs(self):
        gestor, avisar = self._correr(
            comandos_grabacion.alternar_pausa_grabacion,
            GestorGrabacionFalso(grabando=False))
        self.assertEqual(gestor.llamadas, ["conectar", "estado_grabacion"])
        avisar.assert_called_once_with("No hay ninguna grabación en curso.", "error", error=True)

    def test_pausa_sin_cambio_avisa_el_fallo_segun_el_estado(self):
        casos = (
            (False, "OBS no pausó la grabación: este perfil puede no permitirlo."),
            (True, "OBS no reanudó la grabación."),
        )
        for en_pausa, frase in casos:
            with self.subTest(en_pausa=en_pausa):
                gestor = GestorGrabacionFalso(grabando=True,
                                              en_pausa=en_pausa)
                gestor.alternar_pausa_grabacion = mock.Mock(
                    return_value=(None, en_pausa))
                gestor, avisar = self._correr(
                    comandos_grabacion.alternar_pausa_grabacion, gestor)
                avisar.assert_called_once_with(frase, "error", error=True)

    def test_si_cerrar_falla_igual_avisa_el_resultado(self):
        gestor = GestorGrabacionFalso(grabando=False)

        def cerrar():
            gestor.cerrado = True
            raise obs_cliente.ObsError("no se pudo cerrar")

        gestor.cerrar = cerrar
        with self.assertLogs(conexion_corta.logger, level="DEBUG"):
            gestor, avisar = self._correr(
                comandos_grabacion.alternar_grabacion, gestor)
        avisar.assert_called_once_with("Grabación iniciada", "grabacion_iniciada")
        self.assertTrue(gestor.cerrado)

    def test_sin_obs_avisa_su_mensaje_y_no_lo_abre(self):
        for funcion in (comandos_grabacion.alternar_grabacion,
                        comandos_grabacion.alternar_pausa_grabacion):
            with self.subTest(funcion=funcion.__name__):
                error = obs_cliente.ObsError("No se pudo conectar con OBS.")
                with mock.patch(
                        "guyrapu.obs.obs_lanzador.asegurar_obs") as asegurar:
                    gestor, avisar = self._correr(
                        funcion, GestorGrabacionFalso(fallo=error))
                asegurar.assert_not_called()
                avisar.assert_called_once_with(
                    obs_cliente.mensaje_de_fallo_obs(error), "error",
                    error=True)
                self.assertTrue(gestor.cerrado)

    def test_el_menu_usa_la_operacion_comun_de_grabacion(self):
        gestor = GestorGrabacionFalso()
        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=gestor), \
                mock.patch.object(orden_de_obs.diagnostico,
                                  "crear_hilo", HiloInmediato), \
                mock.patch.object(
                    comandos_grabacion, "alternar_grabacion_obs",
                    return_value=("Grabación iniciada", "grabacion_iniciada",
                                  True)) as operacion, \
                mock.patch.object(orden_de_obs, "avisar"):
            comandos_grabacion.alternar_grabacion(
                SimpleNamespace(_config={"perfil_grabar": "Grabar"}))
        operacion.assert_called_once_with(gestor, "Grabar")

    def test_el_menu_usa_la_operacion_comun_de_pausa(self):
        gestor = GestorGrabacionFalso(grabando=True)
        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=gestor), \
                mock.patch.object(orden_de_obs.diagnostico,
                                  "crear_hilo", HiloInmediato), \
                mock.patch.object(
                    comandos_grabacion, "alternar_pausa_obs",
                    return_value=("Grabación en pausa", "grabacion_en_pausa",
                                  True)) as operacion, \
                mock.patch.object(orden_de_obs, "avisar"):
            comandos_grabacion.alternar_pausa_grabacion(
                SimpleNamespace(_config={}))
        operacion.assert_called_once_with(gestor)

    def test_avisa_a_quien_se_suscribio_el_estado_confirmado(self):
        estados = []

        def al_cambiar(grabando, en_pausa):
            estados.append((grabando, en_pausa))

        comandos_grabacion.suscribir(al_cambiar)
        self.addCleanup(comandos_grabacion.desuscribir, al_cambiar)
        casos = (
            (comandos_grabacion.alternar_grabacion, False, False),
            (comandos_grabacion.alternar_grabacion, True, False),
            (comandos_grabacion.alternar_pausa_grabacion, True, False),
            (comandos_grabacion.alternar_pausa_grabacion, True, True),
        )
        with mock.patch.object(
                comandos_grabacion.wx, "CallAfter",
                side_effect=lambda funcion, *args: funcion(*args)):
            for funcion, grabando, en_pausa in casos:
                with self.subTest(funcion=funcion.__name__,
                                  grabando=grabando, en_pausa=en_pausa):
                    self._correr(
                        funcion, GestorGrabacionFalso(
                            grabando=grabando, en_pausa=en_pausa))
        self.assertEqual(estados, [
            (True, False), (False, False), (True, True), (True, False)])

    def test_no_avisa_si_falla_o_no_hay_grabacion(self):
        estados = []

        def al_cambiar(grabando, en_pausa):
            estados.append((grabando, en_pausa))

        comandos_grabacion.suscribir(al_cambiar)
        self.addCleanup(comandos_grabacion.desuscribir, al_cambiar)
        with mock.patch.object(
                comandos_grabacion.wx, "CallAfter",
                side_effect=lambda funcion, *args: funcion(*args)):
            self._correr(
                comandos_grabacion.alternar_pausa_grabacion,
                GestorGrabacionFalso(grabando=False))
            gestor = GestorGrabacionFalso(grabando=False)
            gestor.alternar_grabacion_con_ruta = mock.Mock(
                side_effect=obs_cliente.ObsError("rechazado"))
            gestor, avisar = self._correr(
                comandos_grabacion.alternar_grabacion, gestor)
        self.assertEqual(estados, [])
        avisar.assert_called_once_with("rechazado", "error", error=True)

    def test_la_interfaz_no_espera_a_obs(self):
        gestor = GestorGrabacionFalso()
        hilos = []

        class HiloSinArrancar:
            def __init__(self, target, nombre, **kwargs):
                self.target = target
                self.nombre = nombre
                hilos.append(self)

            def start(self):
                pass

        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=gestor), \
                mock.patch.object(orden_de_obs.diagnostico,
                                  "crear_hilo", HiloSinArrancar):
            comandos_grabacion.alternar_grabacion(
                SimpleNamespace(_config={"perfil_grabar": ""}))
        self.assertEqual([hilo.nombre for hilo in hilos], ["GrabacionObs"])
        self.assertEqual(gestor.llamadas, [])


if __name__ == "__main__":
    unittest.main()
