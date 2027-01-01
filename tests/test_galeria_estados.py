# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Estados de la galería que la gente ve todos los días.

Cada prueba arma una de las muestras nuevas y comprueba su estado con un
dato de la ventana real. Abren ventanas: se corren en la PC sin dueño.
"""

import contextlib
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import chat_vacio
from guyrapu.voice import sound_player
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

_RAIZ = Path(__file__).resolve().parent.parent
_QA = _RAIZ / "qa"
sys.path.insert(0, str(_QA))
_paquete = importlib.util.spec_from_file_location(
    "galeria_estados_prueba", _QA / "galeria_muestras.py")
registro = importlib.util.module_from_spec(_paquete)
_paquete.loader.exec_module(registro)


class TestMuestrasDeEstados(unittest.TestCase):

    def setUp(self):
        app_de_prueba()
        self.addCleanup(self._comprobar_cierre, len(wx.GetTopLevelWindows()))
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.pila = contextlib.ExitStack()
        self.addCleanup(self.pila.close)
        self.pila.enter_context(redirigir_rutas(self.temporal.name))
        self.pila.enter_context(
            mock.patch.object(sound_player, "reproducir"))

    def _comprobar_cierre(self, antes):
        self.assertLessEqual(len(wx.GetTopLevelWindows()), antes)

    def _armar(self, nombre):
        entrada = next(e for e in registro.MUESTRAS if e[0] == nombre)
        ventana = entrada[3](SimpleNamespace(
            pila=self.pila, carpeta=Path(self.temporal.name)))
        ventana.ShowWithoutActivating()
        # Las muestras de diálogos crean también la ventana de la que cuelgan.
        self.addCleanup(destruir, ventana.GetParent())
        self.addCleanup(destruir, ventana)
        return ventana

    def test_descargas_con_resultados(self):
        dialogo = self._armar("descargas_con_resultados")
        pagina = dialogo.pagina_buscador
        self.assertEqual(pagina.campo.GetValue(),
                         "música tranquila para trabajar")
        self.assertEqual(pagina.lista.GetItemCount(), 8)
        elegida = pagina.lista.GetFirstSelected()
        self.assertGreaterEqual(elegida, 0)
        self.assertTrue(pagina.lbl_detalles.IsShown())
        self.assertTrue(pagina.txt_detalles.IsShown())
        self.assertIn(pagina.lista.GetItemText(elegida, 0),
                      pagina.txt_detalles.GetValue())
        titulos = [resultado.titulo for resultado in pagina._resultados]
        self.assertTrue(any(len(titulo) > 90 for titulo in titulos))
        self.assertTrue(any(
            resultado.en_directo and resultado.duracion is None
            for resultado in pagina._resultados))
        self.assertTrue(any(
            (resultado.vistas or 0) >= 1_000_000
            for resultado in pagina._resultados))
        self.assertTrue(any(
            resultado.vistas == 10 for resultado in pagina._resultados))

    def test_descargas_contenido(self):
        dialogo = self._armar("descargas_contenido")
        pagina = dialogo.pagina_buscador
        self.assertTrue(pagina._vista.activa)
        self.assertTrue(pagina.btn_volver.IsShown())
        self.assertIn("Volver a los resultados",
                      pagina.btn_volver.GetLabel())
        self.assertGreater(pagina.lista.GetItemCount(), 0)

    def test_descargas_vacia(self):
        from guyrapu.ui import descargas_listas

        dialogo = self._armar("descargas_vacia")
        pagina = dialogo.pagina_descargas
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertEqual(pagina.lista.GetItemText(0, 0),
                         _(descargas_listas.VACIO))

    def test_obs_en_vivo(self):
        from guyrapu.ui import banda

        ventana = self._armar("obs_en_vivo")
        self.assertEqual(
            ventana._franja._titular.GetName(),
            "En directo en YouTube: 1 h 12 min")
        self.assertEqual(ventana._franja._tono, banda.VIVO)
        lineas = list(ventana._pagina_general.lista.GetStrings())
        self.assertIn("Conectado con OBS. Perfil: Casa.", lineas)
        self.assertIn("Micrófono Mic/Aux: silenciado", lineas)
        self.assertIn(
            "Fotogramas omitidos por retraso en la codificación: "
            "0 de 130800.", lineas)
        self.assertIn("Grabación: en curso, 01:12:40", lineas)

    def test_principal_con_video(self):
        frame = self._armar("principal_con_video")
        panel = frame._rep_panel
        self.assertTrue(panel._video.IsShown())
        self.assertTrue(panel.botones_visibles())
        for boton in (panel.btn_play, panel.btn_retro, panel.btn_avanz,
                      panel.btn_stop, panel.btn_mute, panel.btn_fs):
            self.assertTrue(boton.IsShown(), boton.GetName())
        self.assertEqual(panel.btn_play.GetLabel(), "Pausar")
        self.assertTrue(chat_vacio.filas_de_chat(frame.lb_chat))

    def test_principal_conectando(self):
        frame = self._armar("principal_conectando")
        self.assertTrue(frame._conectando)
        self.assertIn("Cancelar conexión", frame.btn_conectar.GetLabel())
        self.assertEqual(list(frame.lb_chat.GetStrings()),
                         [_(chat_vacio.VACIO_CHAT_CONECTADO)])

    def test_principal_sin_mensajes(self):
        frame = self._armar("principal_sin_mensajes")
        self.assertTrue(frame._conectado)
        self.assertTrue(frame._zona.IsShown())
        self.assertIn("Desconectar", frame.btn_conectar.GetLabel())
        self.assertEqual(list(frame.lb_chat.GetStrings()),
                         [_(chat_vacio.VACIO_CHAT_CONECTADO)])

    def test_interaccion_vacia(self):
        from guyrapu.interaction import comandos
        from guyrapu.obs import estilos_aviso
        from guyrapu.ui import interaccion_ventana
        from guyrapu.ui import palabras_bloqueadas_ventana

        ventana = self._armar("interaccion_vacia")
        self.assertEqual(ventana.libro.GetPageCount(), 9)
        for clave, _etiqueta in interaccion_ventana.PAGINAS:
            panel = ventana._paginas[clave]
            with self.subTest(pagina=clave):
                if clave == "comandos":
                    self.assertEqual(
                        [elemento["especial"]
                         for elemento in panel._elementos],
                        list(comandos.ESPECIALES))
                    continue
                if clave == "estilos":
                    self.assertEqual(panel._usuario, [])
                    self.assertEqual(
                        list(panel.lista.GetStrings()),
                        [panel.fila(estilo, True)
                         for estilo in estilos_aviso.FABRICA])
                    continue
                vacio = getattr(panel, "VACIO",
                                palabras_bloqueadas_ventana.VACIO)
                self.assertEqual(list(panel.lista.GetStrings()),
                                 [_(vacio)])

    def test_musica_vacia(self):
        from guyrapu.ui import musica_ventana_acciones

        ventana = self._armar("musica_vacia")
        self.assertEqual(
            ventana.lb_temas.GetStrings(),
            [_(musica_ventana_acciones.TEXTO_SIN_CANCIONES)])
        self.assertEqual(
            ventana.lb_cola.GetStrings(),
            [_(musica_ventana_acciones.TEXTO_COLA_VACIA)])

    def test_historial_vacio(self):
        from guyrapu.ui import gui_historial

        ventana = self._armar("historial_vacio")
        for plataforma, titulo in (("youtube", "YouTube"),
                                   ("tiktok", "TikTok")):
            with self.subTest(plataforma=plataforma):
                self.assertEqual(
                    list(ventana._listas[plataforma].GetStrings()),
                    [_(gui_historial.VACIO).format(plataforma=titulo)])


if __name__ == "__main__":
    unittest.main()
