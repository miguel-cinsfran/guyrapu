# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los estados de la ventana principal del carril de NVDA.

Abren la ventana principal de verdad. La red queda bloqueada por la base de
pruebas y los estados reemplazan las conexiones por dobles.
"""

import contextlib
import queue
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import chat_adicional, tiktok_escritura
from guyrapu.ui import gui, gui_construccion
from qa.nvda import ventanas_principal
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class _Stats:
    def __init__(self):
        self.leidos = 0
        self.superchats = 0
        self.descartados = 0
        self.recibidos = 0
        self.filtrados = 0
        self.reconexiones = 0
        self.filtrados_nuevo = 0
        self.inicio = None

    def reset(self):
        self.leidos = 0
        self.superchats = 0
        self.descartados = 0
        self.recibidos = 0
        self.filtrados = 0
        self.reconexiones = 0
        self.filtrados_nuevo = 0


class TestEstadosPrincipales(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.pila = contextlib.ExitStack()
        self.addCleanup(self.pila.close)
        temporal = self.pila.enter_context(
            tempfile.TemporaryDirectory(ignore_cleanup_errors=True))
        self.pila.enter_context(redirigir_rutas(Path(temporal)))
        self.pila.enter_context(mock.patch.object(
            gui_construccion.cuota_pagina, "actualizar_en_segundo_plano",
            lambda: None))
        self.frame = self._ventana()
        self.addCleanup(destruir, self.frame)
        self.addCleanup(self._limpiar)

    def _limpiar(self):
        chat_adicional.detener()
        chat_adicional.usar(None)
        ventanas_principal.quitar_dobles()

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": False,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "autoplay_reproductor": True,
            "tamanio_fuente_chat": 12,
        }
        stats = _Stats()
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100,
            vaciar_cola=lambda: None, detener_actual=lambda: None,
            detener=lambda: None, esta_pausado=lambda: False)
        with (
            mock.patch.object(gui.diagnostico, "crear_hilo"),
            mock.patch.object(gui, "_gui_frame", None),
        ):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.pila.enter_context(mock.patch.object(gui, "_gui_frame", frame))
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame

    def _retrato(self):
        panel = self.frame._panel_redactar
        return {
            "cuadro": panel.texto.GetName(),
            "envio_visible": bool(panel.envio.IsShown()),
            "opciones": (tuple(panel.envio.GetStrings())
                         if panel.envio.IsShown() else ()),
            "chat": [self.frame.lb_chat.GetString(i)
                     for i in range(self.frame.lb_chat.GetCount())],
            "tipo": " ".join(self.frame.lbl_tipo.GetLabel().split()),
            "url": self.frame.txt_url.GetName(),
        }

    def _estado(self, nombre):
        ventanas_principal.carril_estado(self.frame, nombre)
        wx.Yield()

    def test_sin_conexion_deja_la_ventana_como_al_abrir(self):
        inicial = self._retrato()
        self.assertEqual(inicial["cuadro"], "Mensaje para el chat")
        self.assertFalse(inicial["envio_visible"])
        self._estado("sin_conexion")
        self.assertEqual(self._retrato(), inicial)

    def test_cada_estado_deja_a_guy_como_parada_de_la_columna(self):
        columna = self.frame._riel
        for nombre in ("sin_conexion", "directo_youtube",
                       "transmitiendo_dos_redes"):
            with self.subTest(estado=nombre):
                columna.foco.marcar(columna.botones[-1])
                self._estado(nombre)
                self.assertIs(columna.foco.vigente(), columna.guy)
        self._estado("sin_conexion")

    def test_directo_youtube_queda_con_una_red_y_su_cuadro(self):
        inicial = self._retrato()
        self._estado("directo_youtube")
        retrato = self._retrato()
        self.assertEqual(retrato["cuadro"], "Mensaje para el chat")
        self.assertFalse(retrato["envio_visible"])
        self.assertEqual(
            retrato["url"],
            "Enlace del directo o vídeo (hay una conexión activa)")
        self.assertEqual(self.frame.lb_chat.GetCount(), 1)
        self._estado("sin_conexion")
        self.assertEqual(self._retrato(), inicial)

    def test_transmitiendo_dos_redes_muestra_enviar_a_y_tres_mensajes(self):
        inicial = self._retrato()
        self._estado("transmitiendo_dos_redes")
        retrato = self._retrato()
        self.assertEqual(retrato["cuadro"], "Mensaje para todas las redes")
        self.assertTrue(retrato["envio_visible"])
        self.assertEqual(retrato["opciones"],
                         ("Todas las redes", "YouTube", "TikTok"))
        filas = retrato["chat"]
        self.assertEqual(len(filas), 3)
        self.assertEqual(sum(" - YouTube" in fila for fila in filas), 2)
        self.assertEqual(sum(" - TikTok" in fila for fila in filas), 1)
        for fila in filas:
            self.assertIn(ventanas_principal.HORA_MENSAJE, fila)
        modelos = list(self.frame.chat_vivo.modelo.todos)
        self.assertEqual([m.plataforma for m in modelos],
                         ["youtube", "youtube", "tiktok"])
        self.assertEqual({m.hora for m in modelos},
                         {ventanas_principal.HORA_MENSAJE})
        self.assertEqual(tiktok_escritura.compartido(),
                         ventanas_principal.ESCRITOR_FALSO)
        self._estado("sin_conexion")
        self.assertEqual(self._retrato(), inicial)


if __name__ == "__main__":
    unittest.main()
