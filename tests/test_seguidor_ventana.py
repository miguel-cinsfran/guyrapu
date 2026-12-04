# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de cómo se aplica a la escena al aire la ventana en primer plano."""

import time
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.core.ventana_al_frente import VentanaAlFrente
from guyrapu.obs import seguidor_ventana
from guyrapu.obs.seguidor_ventana import SeguidorVentana

PID_PROPIO = 999
MONITOR = (0, 0, 1920, 1080)
AREA_TRABAJO = (0, 0, 1920, 1040)


def _ventana(**cambios):
    datos = dict(
        identificador=10,
        titulo="Juego",
        clase="Juego",
        programa="juego.exe",
        pid=1234,
        rectangulo=(100, 100, 500, 400),
        monitor=MONITOR,
        area_trabajo=AREA_TRABAJO,
    )
    datos.update(cambios)
    return VentanaAlFrente(**datos)


class GestorFalso:
    def __init__(self, elementos, escena="Escena"):
        self.conectado = True
        self.escena = escena
        self.elementos_ = [dict(elemento) for elemento in elementos]
        self.pedidos = []
        self.falla = False
        self.cerrado = False
        self.consultas_elementos = 0

    def conectar(self, parada=None):
        self.conectado = True

    def cerrar(self):
        self.cerrado = True
        self.conectado = False

    def escena_al_aire(self, parada=None):
        return self.escena

    def elementos(self, escena, parada=None):
        self.consultas_elementos += 1
        return [dict(elemento) for elemento in self.elementos_]

    def _pedir(self, tipo, datos=None, parada=None):
        self.pedidos.append((tipo, datos))
        if self.falla:
            raise RuntimeError("OBS no contesta")
        if tipo == "SetSceneItemEnabled":
            for elemento in self.elementos_:
                if elemento["sceneItemId"] == datos["sceneItemId"]:
                    elemento["sceneItemEnabled"] = datos["sceneItemEnabled"]
        return {}


def _elementos(ventana_visible=True, pantalla_visible=False):
    return [
        {"sourceName": "Ventana", "sceneItemId": 1,
         "sceneItemEnabled": ventana_visible,
         "inputKind": "window_capture"},
        {"sourceName": "Pantalla", "sceneItemId": 2,
         "sceneItemEnabled": pantalla_visible,
         "inputKind": "monitor_capture"},
    ]


def _mutaciones(gestor):
    return [pedido for pedido in gestor.pedidos
            if pedido[0].startswith("Set")]


def _seguidor(gestor, ventana, viva=True):
    return SeguidorVentana(
        crear_gestor=lambda: gestor,
        leer_ventana=lambda: ventana,
        sigue_viva=lambda _identificador: viva,
        pid_propio=lambda: PID_PROPIO,
    )


class TestAplicacion(unittest.TestCase):

    def _pedidos_de(self, ventana, elementos, viva=True):
        gestor = GestorFalso(elementos)
        seguidor = _seguidor(gestor, ventana, viva)
        seguidor._ronda(mock.Mock(), gestor)
        return gestor.pedidos

    def test_ventana_normal_captura_la_ventana_y_oculta_la_pantalla(self):
        self.assertEqual(self._pedidos_de(
            _ventana(), _elementos(ventana_visible=True,
                                   pantalla_visible=True)), [
            ("SetInputSettings", {
                "inputName": "Ventana",
                "inputSettings": {"window": "Juego:Juego:juego.exe"}}),
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 2,
                "sceneItemEnabled": False}),
        ])

    def test_pantalla_completa_muestra_la_pantalla_sin_recorte(self):
        self.assertEqual(self._pedidos_de(
            _ventana(rectangulo=MONITOR),
            _elementos(ventana_visible=True, pantalla_visible=False)), [
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 2,
                "sceneItemEnabled": True}),
            ("SetSceneItemTransform", {
                "sceneName": "Escena", "sceneItemId": 2,
                "sceneItemTransform": {"cropLeft": 0, "cropTop": 0,
                                       "cropRight": 0, "cropBottom": 0}}),
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 1,
                "sceneItemEnabled": False}),
        ])

    def test_escritorio_muestra_la_pantalla_sin_la_barra(self):
        self.assertEqual(self._pedidos_de(
            _ventana(clase="Progman", rectangulo=MONITOR),
            _elementos(ventana_visible=True, pantalla_visible=False)), [
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 2,
                "sceneItemEnabled": True}),
            ("SetSceneItemTransform", {
                "sceneName": "Escena", "sceneItemId": 2,
                "sceneItemTransform": {"cropLeft": 0, "cropTop": 0,
                                       "cropRight": 0, "cropBottom": 40}}),
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 1,
                "sceneItemEnabled": False}),
        ])

    def test_de_paso_no_le_pide_nada_a_obs(self):
        self.assertEqual(self._pedidos_de(
            _ventana(clase="Shell_TrayWnd"), _elementos()), [])

    def test_al_pasar_de_pantalla_a_ventana_copia_el_lugar_y_luego_muestra(self):
        elementos = _elementos(ventana_visible=False, pantalla_visible=True)
        elementos[1]["sceneItemIndex"] = 3
        elementos[1]["sceneItemTransform"] = {
            "positionX": 10, "positionY": 20, "alignment": 5,
            "rotation": 90, "boundsType": "OBS_BOUNDS_NONE",
            "width": 800, "height": 600}
        gestor = GestorFalso(elementos)
        seguidor = _seguidor(gestor, _ventana())

        seguidor._ronda(mock.Mock(), gestor)

        self.assertEqual(gestor.pedidos, [
            ("SetInputSettings", {
                "inputName": "Ventana",
                "inputSettings": {"window": "Juego:Juego:juego.exe"}}),
            ("SetSceneItemTransform", {
                "sceneName": "Escena", "sceneItemId": 1,
                "sceneItemTransform": {
                    "positionX": 10, "positionY": 20, "alignment": 5,
                    "rotation": 90, "boundsType": "OBS_BOUNDS_SCALE_INNER",
                    "boundsWidth": 800, "boundsHeight": 600,
                    "boundsAlignment": 0}}),
            ("SetSceneItemIndex", {
                "sceneName": "Escena", "sceneItemId": 1,
                "sceneItemIndex": 3}),
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 1,
                "sceneItemEnabled": True}),
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 2,
                "sceneItemEnabled": False}),
        ])

    def test_cambiar_solo_la_ventana_capturada_no_copia_el_lugar(self):
        elementos = _elementos()
        elementos[1]["sceneItemIndex"] = 3
        elementos[1]["sceneItemTransform"] = {
            "positionX": 10, "positionY": 20, "boundsType": "OBS_BOUNDS_NONE",
            "width": 800, "height": 600}
        gestor = GestorFalso(elementos)
        seguidor = _seguidor(gestor, _ventana(titulo="Uno"))
        seguidor._ronda(mock.Mock(), gestor)
        gestor.pedidos.clear()

        seguidor._leer_ventana = lambda: _ventana(titulo="Dos")
        seguidor._ronda(mock.Mock(), gestor)

        self.assertEqual([tipo for tipo, _datos in gestor.pedidos],
                         ["SetInputSettings"])

    def test_si_la_que_entra_ya_estaba_visible_no_copia_el_lugar(self):
        elementos = _elementos(ventana_visible=True, pantalla_visible=True)
        elementos[1]["sceneItemIndex"] = 3
        elementos[1]["sceneItemTransform"] = {
            "positionX": 10, "positionY": 20, "boundsType": "OBS_BOUNDS_NONE",
            "width": 800, "height": 600}
        gestor = GestorFalso(elementos)
        seguidor = _seguidor(gestor, _ventana())

        seguidor._ronda(mock.Mock(), gestor)

        self.assertEqual(gestor.pedidos, [
            ("SetInputSettings", {
                "inputName": "Ventana",
                "inputSettings": {"window": "Juego:Juego:juego.exe"}}),
            ("SetSceneItemEnabled", {
                "sceneName": "Escena", "sceneItemId": 2,
                "sceneItemEnabled": False}),
        ])


class TestSinFuentes(unittest.TestCase):

    def _pedidos_de(self, ventana, elementos):
        gestor = GestorFalso(elementos)
        seguidor = _seguidor(gestor, ventana)
        seguidor._ronda(mock.Mock(), gestor)
        return gestor.pedidos

    def test_sin_captura_de_ventana_no_hace_nada(self):
        self.assertEqual(self._pedidos_de(
            _ventana(), _elementos()[1:]), [])

    def test_pantalla_sin_captura_de_pantalla_no_hace_nada(self):
        self.assertEqual(self._pedidos_de(
            _ventana(rectangulo=MONITOR), _elementos()[:1]), [])

    def test_escritorio_sin_captura_de_pantalla_no_hace_nada(self):
        self.assertEqual(self._pedidos_de(
            _ventana(clase="Progman", rectangulo=MONITOR),
            _elementos()[:1]), [])


class TestSoloCuandoCambia(unittest.TestCase):

    def test_dos_segundos_iguales_piden_solo_la_primera_vez(self):
        gestor = GestorFalso(_elementos())
        seguidor = _seguidor(gestor, _ventana())
        logger = mock.Mock()
        seguidor._ronda(logger, gestor)
        self.assertTrue(_mutaciones(gestor))
        gestor.pedidos.clear()
        consultas = gestor.consultas_elementos

        seguidor._ronda(logger, gestor)

        self.assertEqual(_mutaciones(gestor), [])
        self.assertEqual(gestor.consultas_elementos, consultas)

    def test_un_cambio_de_escena_repite_los_pedidos(self):
        gestor = GestorFalso(_elementos())
        seguidor = _seguidor(gestor, _ventana())
        logger = mock.Mock()
        seguidor._ronda(logger, gestor)
        gestor.pedidos.clear()

        gestor.escena = "Otra escena"
        seguidor._ronda(logger, gestor)

        tipos = [tipo for tipo, _datos in gestor.pedidos]
        self.assertIn("SetInputSettings", tipos)


class TestFallo(unittest.TestCase):

    def test_un_pedido_que_falla_no_corta_ni_avisa(self):
        gestor = GestorFalso(_elementos())
        gestor.falla = True
        seguidor = _seguidor(gestor, _ventana())
        logger = mock.Mock()

        seguidor._ronda(logger, gestor)

        logger.debug.assert_called()
        logger.warning.assert_not_called()
        logger.info.assert_not_called()
        self.assertTrue(gestor.cerrado)


class TestHilo(unittest.TestCase):

    def _detener_al_final(self, seguidor):
        self.addCleanup(seguidor.detener)

    def test_detener_termina_el_hilo(self):
        gestor = GestorFalso(_elementos())
        seguidor = _seguidor(gestor, None)
        with mock.patch.object(seguidor_ventana, "INTERVALO_SEGUIMIENTO", 0.01):
            seguidor.iniciar()
            time.sleep(0.05)
            self.assertTrue(seguidor._hilo.is_alive())
            seguidor.detener()
        self.assertFalse(seguidor._hilo.is_alive())

    def test_un_fallo_no_corta_el_hilo_ni_avisa(self):
        gestor = GestorFalso(_elementos())
        gestor.falla = True
        seguidor = _seguidor(gestor, _ventana())
        self._detener_al_final(seguidor)
        logger = mock.Mock()
        with mock.patch.object(seguidor_ventana, "INTERVALO_SEGUIMIENTO", 0.01), \
                mock.patch.object(seguidor_ventana.diagnostico,
                                  "obtener_logger", return_value=logger):
            seguidor.iniciar()
            time.sleep(0.05)
            vivo = seguidor._hilo.is_alive()
            seguidor.detener()
        self.assertTrue(vivo)
        logger.warning.assert_not_called()


class TestArranque(unittest.TestCase):

    def _frame(self, seguir, vigilante=None, seguidor=None):
        return SimpleNamespace(
            _config={"estado_toggles": set(),
                     "seguir_ventana_activa": seguir},
            _obs_vigilante=vigilante,
            _seguidor_ventana=seguidor,
        )

    def test_encender_la_casilla_arranca_el_seguidor(self):
        from guyrapu.ui import gui_vigilancia_obs

        with mock.patch.object(gui_vigilancia_obs.seguidor_ventana,
                               "SeguidorVentana") as clase:
            frame = self._frame(True)
            gui_vigilancia_obs.actualizar(frame)

        clase.return_value.iniciar.assert_called_once_with()
        self.assertIs(frame._seguidor_ventana, clase.return_value)

    def test_con_el_seguidor_andando_no_arranca_otro(self):
        from guyrapu.ui import gui_vigilancia_obs

        seguidor = mock.Mock()
        frame = self._frame(True, seguidor=seguidor)
        with mock.patch.object(gui_vigilancia_obs.seguidor_ventana,
                               "SeguidorVentana") as clase:
            gui_vigilancia_obs.actualizar(frame)

        clase.assert_not_called()
        seguidor.iniciar.assert_not_called()

    def test_apagar_la_casilla_detiene_el_seguidor(self):
        from guyrapu.ui import gui_vigilancia_obs

        seguidor = mock.Mock()
        frame = self._frame(False, seguidor=seguidor)

        gui_vigilancia_obs.actualizar(frame)

        seguidor.detener.assert_called_once_with()
        self.assertIsNone(frame._seguidor_ventana)

    def test_el_cierre_detiene_el_seguidor(self):
        from guyrapu.ui import gui_cierre

        seguidor = mock.Mock()
        frame = self._frame(False, seguidor=seguidor)

        gui_cierre.actualizar_vigilante_obs_cierre(frame)

        seguidor.detener.assert_called_once_with()
        self.assertIsNone(frame._seguidor_ventana)


if __name__ == "__main__":
    unittest.main()
