# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de cómo se agregan a OBS el micrófono y la cámara al terminar.

No abren ventanas ni tocan OBS: la conexión, el micrófono, la medición y la
cámara van con dobles.
"""

from __future__ import annotations

import contextlib
import unittest
from contextlib import ExitStack
from unittest import mock

from guyrapu.obs import obs_cliente
from guyrapu.ui import agregar_equipo, gui_microfono, usos_de_perfiles

FRASE_MICROFONO = (
    "Windows tiene bloqueado el micrófono para las aplicaciones. Permite el "
    "acceso en Configuración de Windows, Privacidad, Micrófono, y vuelve a "
    "intentarlo.")
SIN_SENAL = (
    "El micrófono no recibe sonido. Comprueba cuál está elegido en Windows o en "
    "OBS.")
SILENCIADO = "El micrófono está silenciado en OBS."
RECIBE = "El micrófono recibe sonido."
SIN_OBS = "OBS no pudo crear el micrófono."


def _bloqueado(raiz, clave, nombre):
    return "Deny" if clave.endswith("NonPackaged") else "Allow"


def _hilo_sincrono():
    def crear(target, nombre, *args, **kwargs):
        hilo = mock.Mock()
        hilo.start.side_effect = lambda: target(*args)
        return hilo
    return mock.patch.object(agregar_equipo.diagnostico, "crear_hilo",
                             side_effect=crear)


def _llamada_directa():
    return mock.patch.object(agregar_equipo, "_en_ui",
                             side_effect=lambda fn, *a, **k: fn(*a, **k))


def _abierta(cliente, eventos=None, fallo=None):
    @contextlib.contextmanager
    def abierta(crear=None):
        if eventos is not None:
            eventos.append("abrir")
        if fallo is not None:
            raise fallo
        try:
            yield cliente
        finally:
            if eventos is not None:
                eventos.append("cerrar")
    return mock.patch.object(agregar_equipo.conexion_corta, "abierta",
                             side_effect=abierta)


class TestAgregarEquipo(unittest.TestCase):

    def setUp(self):
        self.ventana = mock.Mock()
        self.config = {"obs_microfono": "Audio USB"}
        self.eventos = []
        self.anuncios = []
        self.sonidos = []
        self.guardado = []
        self.camaras = []
        parche_espera = mock.patch.object(
            agregar_equipo, "EsperaSonora")
        self.espera = parche_espera.start().return_value
        self.addCleanup(parche_espera.stop)
        self.espera.empezar.side_effect = lambda: self.eventos.append(
            "espera")
        self.espera.terminar.side_effect = lambda estado: self.eventos.append(
            ("terminar", estado))
        parches = (
            mock.patch.object(
                agregar_equipo, "anunciar",
                side_effect=lambda texto: (
                    self.anuncios.append(texto),
                    self.eventos.append("microfono"))),
            mock.patch.object(
                agregar_equipo._snd, "reproducir",
                side_effect=self.sonidos.append),
            mock.patch.object(
                gui_microfono, "guardar_fuente",
                side_effect=lambda _destino, fuente: self.guardado.append(
                    fuente)),
            mock.patch.object(
                agregar_equipo.agregar_camara, "agregar",
                side_effect=lambda ventana, al_agregar: (
                    self.camaras.append((ventana, al_agregar)),
                    self.eventos.append("camara"))),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def _correr(self, microfono=False, camara=False):
        agregar_equipo.empezar(
            self.ventana, self.config,
            usos_de_perfiles.Eleccion([], False, microfono, camara))

    def _microfono_en_obs(self, pila, fuente="Micrófono", senal=True,
                          silenciada=False):
        cliente = mock.Mock()
        pila.enter_context(_abierta(cliente, self.eventos))
        agregar = pila.enter_context(mock.patch.object(
            agregar_equipo.obs_microfono_nuevo, "agregar",
            return_value=fuente))
        pila.enter_context(mock.patch.object(
            agregar_equipo.obs_entradas_audio, "silenciada",
            return_value=silenciada))
        medir = pila.enter_context(mock.patch.object(
            agregar_equipo.obs_entradas_audio, "senal_microfono",
            return_value=senal))
        pila.enter_context(_hilo_sincrono())
        pila.enter_context(_llamada_directa())
        return cliente, agregar, medir

    def test_microfono_nuevo_se_agrega_mide_guarda_y_anuncia(self):
        with ExitStack() as pila:
            cliente, agregar, medir = self._microfono_en_obs(pila)
            self._correr(microfono=True)
        agregar.assert_called_once_with(cliente)
        medir.assert_called_once_with("Micrófono")
        self.assertEqual(self.guardado, ["Micrófono"])
        self.assertEqual(self.anuncios, [RECIBE])
        self.assertEqual(self.sonidos, [])
        self.espera.empezar.assert_called_once_with()
        self.espera.terminar.assert_called_once_with("listo")
        self.assertEqual(self.camaras, [])

    def test_microfono_ya_existente_no_agrega_otro(self):
        cliente = mock.Mock()
        cliente.pedir.side_effect = lambda tipo, datos=None, parada=None: (
            {"responseData": {"inputs": [{
                "inputName": "Mic/Aux",
                "inputKind": "wasapi_input_capture",
                "inputKindCaps": 1 << 1}]}}
            if tipo == "GetInputList" else self.fail(f"Pedido: {tipo}"))
        with _abierta(cliente), \
                mock.patch.object(
                    agregar_equipo.obs_entradas_audio, "silenciada",
                    return_value=False), \
                mock.patch.object(
                    agregar_equipo.obs_entradas_audio, "senal_microfono",
                    return_value=True) as medir, \
                _hilo_sincrono(), _llamada_directa():
            self._correr(microfono=True)
        self.assertEqual(
            [llamada.args[0] for llamada in cliente.pedir.call_args_list],
            ["GetInputList"])
        medir.assert_called_once_with("Mic/Aux")
        self.assertEqual(self.guardado, ["Mic/Aux"])
        self.assertEqual(self.anuncios, [RECIBE])

    def test_sin_senal_suena_y_anuncia_el_motivo(self):
        for bloqueado, esperado in (
                (True, FRASE_MICROFONO), (False, SIN_SENAL)):
            with self.subTest(bloqueado=bloqueado):
                self.anuncios.clear()
                self.sonidos.clear()
                self.eventos.clear()
                self.espera.terminar.reset_mock()
                leer = (_bloqueado if bloqueado
                        else (lambda raiz, clave, nombre: "Allow"))
                with mock.patch.object(
                        gui_microfono.permiso_windows, "_leer_valor",
                        side_effect=leer), ExitStack() as pila:
                    self._microfono_en_obs(pila, senal=False)
                    self._correr(microfono=True)
                self.assertEqual(self.anuncios, [esperado])
                self.assertEqual(self.sonidos, ["microfono_sin_senal"])
                self.espera.terminar.assert_called_once_with(None)

    def test_silenciado_no_mide_y_lo_dice(self):
        with ExitStack() as pila:
            _cliente, _agregar, medir = self._microfono_en_obs(
                pila, silenciada=True)
            self._correr(microfono=True)
        medir.assert_not_called()
        self.assertEqual(self.anuncios, [SILENCIADO])
        self.assertEqual(self.sonidos, [])
        self.espera.terminar.assert_called_once_with("listo")

    def test_sin_poder_medir_lo_dice(self):
        with ExitStack() as pila:
            self._microfono_en_obs(pila, senal=None)
            self._correr(microfono=True)
        self.assertEqual(self.anuncios, [
            "El micrófono está en OBS, pero no se pudo comprobar si recibe "
            "sonido."])
        self.espera.terminar.assert_called_once_with("listo")

    def test_fallo_de_obs_se_dice_y_pide_la_camara_igual(self):
        error = obs_cliente.ObsError(SIN_OBS)
        with _abierta(mock.Mock(), self.eventos, fallo=error), \
                mock.patch.object(
                    agregar_equipo.obs_microfono_nuevo, "agregar") as agregar, \
                _hilo_sincrono(), _llamada_directa():
            self._correr(microfono=True, camara=True)
        agregar.assert_not_called()
        self.assertEqual(self.anuncios, [SIN_OBS])
        self.espera.terminar.assert_called_once_with("error")
        self.assertEqual(self.guardado, [])
        self.assertEqual(len(self.camaras), 1)
        self.assertIs(self.camaras[0][0], self.ventana)
        self.assertTrue(callable(self.camaras[0][1]))
        self.assertLess(self.eventos.index("microfono"),
                        self.eventos.index("camara"))

    def test_con_microfono_y_camara_primero_el_microfono(self):
        with ExitStack() as pila:
            self._microfono_en_obs(pila)
            self._correr(microfono=True, camara=True)
        self.assertEqual(self.anuncios, [RECIBE])
        self.assertEqual(len(self.camaras), 1)
        self.assertLess(self.eventos.index("microfono"),
                        self.eventos.index("camara"))

    def test_solo_camara_no_toca_el_microfono(self):
        with mock.patch.object(
                agregar_equipo.conexion_corta, "abierta") as abierta, \
                mock.patch.object(
                    agregar_equipo.obs_microfono_nuevo, "agregar") as agregar:
            self._correr(camara=True)
        abierta.assert_not_called()
        agregar.assert_not_called()
        self.espera.empezar.assert_not_called()
        self.assertEqual(self.anuncios, [])
        self.assertEqual(len(self.camaras), 1)
        self.assertIs(self.camaras[0][0], self.ventana)

    def test_ninguno_no_toca_nada(self):
        with mock.patch.object(
                agregar_equipo.conexion_corta, "abierta") as abierta:
            self._correr()
        abierta.assert_not_called()
        self.espera.empezar.assert_not_called()
        self.assertEqual(self.anuncios, [])
        self.assertEqual(self.camaras, [])


class TestGuardarFuente(unittest.TestCase):

    def test_guarda_en_el_ini_y_en_la_configuracion_recibida(self):
        config = {"obs_microfono": "Audio USB"}
        with mock.patch.object(gui_microfono, "guardar_opcion") as guardar, \
                mock.patch("guyrapu.ui.gui.RUTA_CONFIG", "RUTA"):
            gui_microfono.guardar_fuente(config, "Micrófono")
        guardar.assert_called_once_with(
            "RUTA", "obs", "microfono", "Micrófono")
        self.assertEqual(config["obs_microfono"], "Micrófono")


if __name__ == "__main__":
    unittest.main()
