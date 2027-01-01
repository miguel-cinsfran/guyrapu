# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Orden de los comandos en la barra de menús ya armada.

Abre ventanas. La barra se arma con `gui_menu.construir_menu` sobre un marco
oculto y se leen las etiquetas de sus menús reales.
"""

import types
import unittest

import wx

from guyrapu.ui import gui_menu
from tests.ventanas_prueba import app_de_prueba, destruir


class _MarcoDoble:
    """Marco oculto con lo que necesita `construir_menu` y nada más."""

    def __init__(self):
        self._real = wx.Frame(None)
        self._config = {
            "mostrar_botones_reproductor": True,
            "avisar_sobrecarga": True,
            "grabar_al_transmitir": False,
            "musica_aleatorio": False,
        }
        self._accel = lambda _accion: ""
        self._chat_acciones = types.SimpleNamespace(
            fi_items=[],
            _aplicar_filtro=lambda _indice: None,
            _copiar_enlace_directo=lambda: None,
        )

    def __getattr__(self, _nombre):
        return lambda *_args, **_kwargs: None

    def GetMenuBar(self):
        return self._real.GetMenuBar()

    def SetMenuBar(self, barra):
        self._real.SetMenuBar(barra)

    def Bind(self, *args, **kwargs):
        return self._real.Bind(*args, **kwargs)

    def _bind_menu(self, item, fn, *args):
        self._real.Bind(wx.EVT_MENU,
                        lambda _evento: wx.CallAfter(fn, *args), item)

    def _sincronizar_pausa(self):
        return None


def _visible(texto):
    return texto.split("\t")[0].replace("&&", "&").replace("&", "")


def _etiquetas_de(barra, titulo):
    indice = next(
        i for i in range(barra.GetMenuCount())
        if _visible(barra.GetMenuLabel(i)) == titulo)
    menu = barra.GetMenu(indice)
    return ["---" if item.IsSeparator() else _visible(item.GetItemLabel())
            for item in menu.GetMenuItems()]


class TestMenuOrden(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _barra(self):
        marco = _MarcoDoble()
        self.addCleanup(destruir, marco._real)
        gui_menu.construir_menu(marco)
        return marco.GetMenuBar()

    def test_interaccion_abre_con_panico_y_silenciar_medios(self):
        etiquetas = _etiquetas_de(self._barra(), "Interacción")
        self.assertEqual([
            "Abrir Interacción…",
            "Probar sin directo…",
            "---",
            "Mensajes automáticos…",
            "Comandos del chat…",
            "Estilos del vídeo…",
            "---",
            "Modo pánico",
            "Silenciar medios",
            "---",
            "Pausar cola del vídeo",
            "Omitir mensaje del vídeo",
            "Vaciar cola del vídeo",
            "---",
            "Pausar comandos",
            "Activar mensajes automáticos",
            "---",
            "Cerrar encuesta",
            "Leer siguiente pregunta",
            "Estado de la interacción",
        ], etiquetas)

    def test_obs_agrupa_el_programa_lo_que_graba_la_escena_y_la_camara(self):
        etiquetas = _etiquetas_de(self._barra(), "OBS")
        self.assertEqual([
            "Panel de OBS…",
            "Mostrar OBS",
            "Cerrar OBS",
            "---",
            "Iniciar o detener grabación",
            "Pausar o reanudar grabación",
            "Guardar clip",
            "---",
            "Volver a aplicar el diseño",
            "Describir escena de OBS",
            "Silenciar micrófono de OBS",
            "---",
            "Mostrar u ocultar la cámara",
            "Anunciar encuadre de cámara",
            "Avisar si el rostro queda fuera del encuadre",
            "---",
            "Avisar si OBS se sobrecarga",
        ], [texto for texto in etiquetas if texto != "Instalar OBS…"])

    def test_ayuda_separa_los_documentos_los_problemas_y_la_version(self):
        self.assertEqual([
            "Manual de uso",
            "Novedades",
            "Asistente de configuración inicial…",
            "Guía de configuración de la API",
            "Licencias de las voces",
            "---",
            "Marcar incidencia",
            "Informar de un problema…",
            "Abrir carpeta de registros",
            "---",
            "Buscar actualizaciones…",
            "Acerca de…",
        ], _etiquetas_de(self._barra(), "Ayuda"))

    def test_subir_va_antes_que_bajar_en_voz_y_reproductor(self):
        barra = self._barra()
        voz = _etiquetas_de(barra, "Voz")
        par_voz = (
            ("Subir velocidad de la voz", "Bajar velocidad de la voz"),
            ("Subir volumen de la voz", "Bajar volumen de la voz"),
            ("Subir tono de la voz", "Bajar tono de la voz"),
        )
        for subir, bajar in par_voz:
            with self.subTest(par=subir):
                self.assertLess(voz.index(subir), voz.index(bajar))
        reproductor = _etiquetas_de(barra, "Reproductor")
        self.assertLess(
            reproductor.index("Subir volumen del reproductor"),
            reproductor.index("Bajar volumen del reproductor"))

    def test_voz_pone_silenciar_arriba_de_los_ajustes(self):
        etiquetas = _etiquetas_de(self._barra(), "Voz")
        self.assertEqual([
            "Pausar lectura",
            "Detener voz",
            "Vaciar cola de lectura",
            "---",
            "Anunciar estado",
            "Anunciar autor del último mensaje",
            "Mensajes recientes del chat",
            "---",
            "Silenciar lectura",
            "Silenciar sonidos",
            "---",
            "Subir velocidad de la voz",
            "Bajar velocidad de la voz",
            "Subir volumen de la voz",
            "Bajar volumen de la voz",
            "Subir tono de la voz",
            "Bajar tono de la voz",
            "---",
            "Administrar voces…",
        ], etiquetas)


if __name__ == "__main__":
    unittest.main()
