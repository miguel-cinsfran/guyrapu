# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aviso y del lanzamiento al salir con un fin pendiente."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.capture import tiktok_escritura
from guyrapu.core import config
from guyrapu.ui import gui_cierre
from guyrapu.ui.lista_chat import MensajeChat
from guyrapu.ui.participacion_chat import Participacion
from tests.rutas_temporales import redirigir_rutas

TEXTO = ("El directo de YouTube sigue abierto porque no hay conexión. "
         "Guyrapu lo finalizará solo cuando vuelva la conexión, aunque "
         "la aplicación esté cerrada.")


class TestCierreConFinPendiente(unittest.TestCase):

    def _frame(self):
        frame = mock.Mock()
        frame._apagando = False
        frame._cerrar_sin_preguntar = False
        frame._config = {"confirmar_salida": False}
        frame._conectado = False
        frame._supervisor = None
        frame._obs_transmitiendo = False
        frame._obs_vigilante = None
        frame._diagnostico_parada = mock.Mock()
        frame.chat_vivo = mock.Mock()
        frame.on_desconectar_cb = None
        frame._parada = mock.Mock()
        frame._rep_panel = mock.Mock()
        frame._musica = mock.Mock()
        frame._recientes = mock.Mock()
        frame._worker = mock.Mock()
        frame._timer = mock.Mock()
        frame._diagnostico_timer = mock.Mock()
        return frame

    def _evento(self, vetable=True):
        evento = mock.Mock()
        evento.CanVeto.return_value = vetable
        return evento

    def _cerrar(self, frame, evento, pendientes):
        gestor = mock.Mock()
        gestor.lista.return_value = []
        with mock.patch.object(gui_cierre, "gestor", return_value=gestor), \
                mock.patch.object(gui_cierre.confirmar, "avisar") as avisar, \
                mock.patch.object(gui_cierre.finalizar_aparte,
                                  "lanzar") as lanzar, \
                mock.patch.object(gui_cierre.fin_pendiente, "leer",
                                  return_value=pendientes), \
                mock.patch.object(gui_cierre, "comprobar_cierre"), \
                mock.patch.object(gui_cierre.overlay_servidor, "apagar"), \
                mock.patch.object(gui_cierre._snd, "cerrar"), \
                mock.patch.object(
                    gui_cierre.diagnostico, "hilos_vivos_de_la_aplicacion",
                    return_value=()):
            gui_cierre.on_close(frame, evento)
        return avisar, lanzar

    def test_con_un_pendiente_avisa_y_lanza(self):
        frame = self._frame()

        avisar, lanzar = self._cerrar(
            frame, self._evento(), [{"id": "GNu-oOA-6Tc"}])

        avisar.assert_called_once_with(
            frame, TEXTO, "Directo sin finalizar", "Aceptar")
        lanzar.assert_called_once_with()
        self.assertTrue(frame._apagando)

    def test_sin_pendientes_no_avisa_ni_lanza(self):
        frame = self._frame()

        avisar, lanzar = self._cerrar(frame, self._evento(), [])

        avisar.assert_not_called()
        lanzar.assert_not_called()
        self.assertTrue(frame._apagando)

    def test_sin_veto_lanza_sin_aviso(self):
        frame = self._frame()

        avisar, lanzar = self._cerrar(
            frame, self._evento(vetable=False), [{"id": "GNu-oOA-6Tc"}])

        avisar.assert_not_called()
        lanzar.assert_called_once_with()
        self.assertTrue(frame._apagando)

    def test_apagar_detiene_la_atenuacion_antes_de_esperar_los_hilos(self):
        frame = self._frame()
        orden = []
        gestor = mock.Mock()
        gestor.lista.return_value = []
        with mock.patch.object(gui_cierre, "gestor", return_value=gestor), \
                mock.patch.object(
                    gui_cierre.atenuacion, "detener",
                    side_effect=lambda: orden.append("detener")), \
                mock.patch.object(
                    gui_cierre, "comprobar_cierre",
                    side_effect=lambda _: orden.append("comprobar")), \
                mock.patch.object(gui_cierre.fin_pendiente, "leer",
                                  return_value=[]), \
                mock.patch.object(gui_cierre.overlay_servidor, "apagar"), \
                mock.patch.object(gui_cierre._snd, "cerrar"), \
                mock.patch.object(
                    gui_cierre.diagnostico, "hilos_vivos_de_la_aplicacion",
                    return_value=()):
            gui_cierre.on_close(frame, self._evento())
        self.assertEqual(orden, ["detener", "comprobar"])

    def test_apagar_guarda_el_resumen_de_participacion(self):
        frame = self._frame()
        frame.chat_vivo.participacion = Participacion()
        frame.chat_vivo.participacion.sumar(MensajeChat(
            plataforma="youtube", autor="Ana", identificador="C",
            texto="hola", hora="12:00", tipo=config.TIPO_TEXTO, monto="",
            rol=""))
        with tempfile.TemporaryDirectory() as tmp, redirigir_rutas(tmp):
            self._cerrar(frame, self._evento(), [])
            archivos = list((Path(tmp) / "resumenes_sesion").glob("*.txt"))
            self.assertEqual(len(archivos), 1)
            contenido = archivos[0].read_text(encoding="utf-8")
        self.assertEqual(contenido, "Ana: 1 mensaje\n")

    def test_apagar_guarda_el_lugar_antes_de_ocultar(self):
        frame = self._frame()
        orden = []
        frame.Hide = mock.Mock(side_effect=lambda: orden.append("ocultar"))

        def anotar(*_args):
            orden.append("guardar")

        with mock.patch.object(gui_cierre.recordar_lugar, "guardar",
                               side_effect=anotar) as guardar, \
                mock.patch.object(gui_cierre, "comprobar_cierre"), \
                mock.patch.object(gui_cierre.overlay_servidor, "apagar"), \
                mock.patch.object(gui_cierre._snd, "cerrar"), \
                mock.patch.object(gui_cierre.atenuacion, "detener"), \
                mock.patch.object(
                    gui_cierre.diagnostico, "hilos_vivos_de_la_aplicacion",
                    return_value=()), \
                mock.patch.object(
                    gui_cierre.diagnostico, "registrar_cierre_pedido"), \
                mock.patch.object(gui_cierre.fin_pendiente, "leer",
                                  return_value=[]), \
                mock.patch("guyrapu.ui.gui_mcp.apagar"), \
                mock.patch("guyrapu.ui.gui_sesion.guardar_resumen_sesion"):
            gui_cierre.apagar(frame)
        guardar.assert_called_once_with(frame, "principal")
        self.assertEqual(orden[:2], ["guardar", "ocultar"])

    def test_p7_al_cerrar_la_ventana_cierra_el_escritor_compartido(self):
        frame = self._frame()

        class EscritorDoble:
            def __init__(self):
                self.cerrado = 0

            def cerrar(self):
                self.cerrado += 1

        escritor = EscritorDoble()
        with mock.patch.object(tiktok_escritura, "_compartido", escritor):
            self._cerrar(frame, self._evento(), [])
        self.assertEqual(escritor.cerrado, 1)

    def test_p7_sin_escritor_no_se_crea_ninguno(self):
        frame = self._frame()
        with mock.patch.object(tiktok_escritura, "_compartido", None), \
                mock.patch.object(
                    tiktok_escritura, "EscritorTikTok") as clase:
            self._cerrar(frame, self._evento(), [])
            self.assertIsNone(tiktok_escritura._compartido)
        clase.assert_not_called()

    def test_p7_el_cierre_de_tiktok_no_frena_mas_de_dos_segundos(self):
        frame = self._frame()
        creados = []

        class HiloFalso:
            def __init__(self, target, name=None, daemon=None):
                self.target = target
                self.name = name
                self.daemon = daemon
                self.esperas = []
                creados.append(self)

            def start(self):
                pass

            def join(self, timeout=None):
                self.esperas.append(timeout)

        with mock.patch.object(gui_cierre.threading, "Thread", HiloFalso):
            self._cerrar(frame, self._evento(), [])
        self.assertEqual(len(creados), 1)
        self.assertTrue(creados[0].daemon)
        self.assertEqual(creados[0].esperas, [2.0])
        self.assertIs(creados[0].target,
                      tiktok_escritura.cerrar_compartido)


if __name__ == "__main__":
    unittest.main()
