# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los estados de Comentarios e Información del carril de NVDA.

Abren la ventana principal de verdad, sin NVDA. La red queda bloqueada por la
base de pruebas y los estados reemplazan las conexiones por dobles.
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

from guyrapu.capture import chat_adicional, redaccion
from guyrapu.core.idioma import _
from guyrapu.ui import gui, gui_comentarios, gui_construccion
from guyrapu.voice import sound_player
from guyrapu.youtube import credenciales
from qa.nvda import ventanas_principal
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

FILA_SIN_CLAVE = "No hay comentarios para mostrar."
FILA_CERRADOS = "Los comentarios están desactivados en este vídeo."
FILAS_COMENTARIOS = (
    "Ana [4 me gusta, 2 respuestas]: Comentario inventado con me gusta y "
    "respuestas",
    "Beto: Segundo comentario inventado",
    "    Respuesta de Cris: Respuesta inventada",
)
INFO_ESPERADA = (
    "Directo de prueba\nCanal: Canal de prueba\nPublicado: 15/01/2026\n\n"
    "Descripción:\nPrimera línea de la descripción inventada.\n"
    "Enlace de prueba: https://example.com"
)
VENTANAS = (
    "principal_comentarios_sin_clave",
    "principal_comentarios",
    "principal_comentarios_cerrados",
    "principal_informacion",
)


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


class TestEstadosPaneles(unittest.TestCase):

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
        self.pila.enter_context(mock.patch.object(
            sound_player, "reproducir"))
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
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100,
            vaciar_cola=lambda: None, detener_actual=lambda: None,
            detener=lambda: None, esta_pausado=lambda: False)
        with (
            mock.patch.object(gui.diagnostico, "crear_hilo"),
            mock.patch.object(gui, "_gui_frame", None),
        ):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), _Stats(), worker,
                threading.Event())
        self.pila.enter_context(mock.patch.object(gui, "_gui_frame", frame))
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame

    def _entrada(self, nombre):
        return next(entrada for entrada in ventanas_principal.VENTANAS
                    if entrada["nombre"] == nombre)

    def _estado(self, ventana):
        return self._entrada(ventana)["preparar"][0]["nombre"]

    def _armar(self, ventana):
        ventanas_principal.carril_estado(self.frame, self._estado(ventana))
        wx.Yield()

    def _deshacer(self):
        ventanas_principal.carril_estado(self.frame, "sin_conexion")
        wx.Yield()

    def _retrato(self):
        panel = self.frame._com_panel
        return {
            "pestana": self.frame.nb.GetPageText(
                self.frame.nb.GetSelection()),
            "filas": [panel.lb.GetString(i)
                      for i in range(panel.lb.GetCount())],
            "cargar_mas": panel.btn_mas.GetLabel(),
            "info": self.frame.txt_info.GetValue(),
            "chat": [self.frame.lb_chat.GetString(i)
                     for i in range(self.frame.lb_chat.GetCount())],
            "url": self.frame.txt_url.GetName(),
            "conectado": bool(self.frame._conectado),
            "zona": bool(self.frame._zona.IsShown()),
            "lectura": bool(credenciales.hay_lectura()),
        }

    def _casos(self):
        lectura = redaccion.motivo_lectura_comentarios(True, False, True)
        motivo_sin_clave = redaccion.motivo_cargar_mas(False, False, lectura)
        motivo_no_hay = redaccion.motivo_cargar_mas(False, False, "")
        motivo_cerrados = "Este vídeo tiene los comentarios desactivados"
        etiqueta_sin_clave = redaccion.etiqueta_con_motivo(
            _("Car&gar más"), motivo_sin_clave)
        etiqueta_no_hay = redaccion.etiqueta_con_motivo(
            _("Car&gar más"), motivo_no_hay)
        return {
            "principal_comentarios_sin_clave": {
                "pestana": "Comentarios",
                "filas": [FILA_SIN_CLAVE],
                "cargar_mas": etiqueta_sin_clave,
                "info": "No hay información de este vídeo.",
                "lectura": False,
                "espera": f"{motivo_sin_clave}.",
            },
            "principal_comentarios": {
                "pestana": "Comentarios",
                "filas": list(FILAS_COMENTARIOS),
                "cargar_mas": etiqueta_no_hay,
                "info": "No hay información de este vídeo.",
                "lectura": True,
                "espera": f"{motivo_no_hay}.",
            },
            "principal_comentarios_cerrados": {
                "pestana": "Comentarios",
                "filas": [FILA_CERRADOS],
                "cargar_mas": redaccion.etiqueta_con_motivo(
                    _("Car&gar más"), motivo_cerrados),
                "info": "No hay información de este vídeo.",
                "lectura": True,
                "espera": f"{motivo_cerrados}.",
            },
            "principal_informacion": {
                "pestana": "Información",
                "filas": [FILA_SIN_CLAVE],
                "cargar_mas": etiqueta_no_hay,
                "info": INFO_ESPERADA,
                "lectura": True,
            },
        }

    def test_las_cuatro_ventanas_estan_en_el_grupo_principal(self):
        for nombre in VENTANAS:
            with self.subTest(ventana=nombre):
                entrada = self._entrada(nombre)
                self.assertEqual(entrada["grupo"], "principal")

    def test_cada_estado_deja_sus_datos_y_la_vuelta_igual_al_principio(self):
        self._deshacer()
        base = self._retrato()
        for ventana, esperado in self._casos().items():
            with self.subTest(ventana=ventana):
                self._armar(ventana)
                retrato = self._retrato()
                self.assertEqual(retrato["pestana"], esperado["pestana"])
                self.assertEqual(retrato["filas"], esperado["filas"])
                self.assertEqual(retrato["cargar_mas"],
                                 esperado["cargar_mas"])
                self.assertEqual(retrato["info"], esperado["info"])
                self.assertEqual(retrato["lectura"], esperado["lectura"])
                self.assertTrue(retrato["conectado"])
                self._deshacer()
                self.assertEqual(self._retrato(), base)
                self._armar(ventana)
                self.assertEqual(self._retrato(), retrato)
                self._deshacer()
                self.assertEqual(self._retrato(), base)

    def test_cargar_mas_en_cada_estado_anuncia_el_motivo(self):
        for ventana in VENTANAS[:3]:
            with self.subTest(ventana=ventana):
                self._armar(ventana)
                esperado = self._casos()[ventana]["espera"]
                panel = self.frame._com_panel
                with (
                    mock.patch.object(gui_comentarios, "anunciar") as aviso,
                    mock.patch.object(gui_comentarios.diagnostico,
                                      "crear_hilo") as hilo,
                ):
                    boton = panel.btn_mas
                    evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                             boton.GetId())
                    evento.SetEventObject(boton)
                    boton.GetEventHandler().ProcessEvent(evento)
                hilo.assert_not_called()
                aviso.assert_called_once_with(esperado)
                self._deshacer()

    def test_ningun_estado_abre_hilo_de_carga_de_comentarios(self):
        for ventana in VENTANAS:
            with self.subTest(ventana=ventana):
                with mock.patch.object(
                        gui_comentarios.diagnostico, "crear_hilo") as hilo:
                    self._armar(ventana)
                hilo.assert_not_called()
                self.assertFalse(self.frame._com_panel._cargando)
                self._deshacer()


if __name__ == "__main__":
    unittest.main()
