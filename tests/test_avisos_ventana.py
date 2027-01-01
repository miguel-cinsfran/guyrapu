# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas con ventanas de los avisos recientes, su copia y su vigilancia.

Abren ventanas: se corren en la PC de pruebas.
"""

import threading
import time
import unittest
from datetime import datetime
from unittest import mock

import wx

from guyrapu.core import avisos_recientes
from guyrapu.ui import accesibilidad, avisos_ventana, gui
from guyrapu.ui.skin import filas
from tests.ventanas_prueba import app_de_prueba, destruir

VACIO = (
    "No hay avisos. Aquí aparecen los avisos de Guyrapu desde que se abrió, "
    "para volver a leerlos.")


def _esperar(condicion, plazo=3.0):
    inicio = time.monotonic()
    while not condicion():
        if time.monotonic() - inicio >= plazo:
            return False
        wx.Yield()
        time.sleep(0.01)
    return True


class _LectorFalso:
    def __init__(self):
        self.hablado = []
        self.interrupciones = []
        self.brailleado = []

    def speak(self, texto, interrupt=None):
        self.hablado.append(texto)
        self.interrupciones.append(interrupt)

    def braille(self, texto):
        self.brailleado.append(texto)


def _avisos():
    return [(aviso.texto, aviso.hora, aviso.error)
            for aviso in avisos_recientes.recientes()]


class BaseAvisos(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        avisos_recientes.limpiar()
        self.addCleanup(avisos_recientes.limpiar)
        self.lector_anterior = accesibilidad._lector
        self.addCleanup(setattr, accesibilidad, "_lector", self.lector_anterior)
        self.addCleanup(self._cerrar_ventana)

    def _cerrar_ventana(self):
        abierta = getattr(avisos_ventana, "_ABIERTA", None)
        if abierta is not None:
            try:
                destruir(abierta)
            finally:
                avisos_ventana._ABIERTA = None

    def _registrar(self, texto, hora, error=False):
        avisos_recientes.registrar(
            texto, error, ahora=datetime(2026, 12, 31, *hora))

    def _ventana(self):
        dialogo = avisos_ventana.VentanaAvisos(None)
        self.addCleanup(destruir, dialogo)
        return dialogo


class TestAvisosRecientesVentana(BaseAvisos):

    def test_p1_muestra_los_ultimos_del_mas_nuevo_al_mas_viejo_con_hora(self):
        self._registrar("Transmisión iniciada", (20, 15, 3))
        self._registrar("Falló la conexión", (20, 16, 4), error=True)
        dialogo = self._ventana()
        self.assertEqual(dialogo.GetTitle(), "Avisos recientes")
        self.assertEqual(dialogo._lista.GetCount(), 2)
        self.assertEqual(
            [dialogo._lista.GetString(i) for i in range(2)],
            ["Error: Falló la conexión, 20:16:04",
             "Transmisión iniciada, 20:15:03"])
        self.assertEqual(dialogo._lista_acciones.indice(), 0)
        self.assertIs(dialogo.FindFocus(), dialogo._lista)
        self.assertEqual(dialogo.txt_completo.GetValue(),
                         "Falló la conexión")
        normal = dialogo._fila(1)
        self.assertEqual(normal, filas.Fila(
            "Transmisión iniciada", "", "20:15:03"))
        error = dialogo._fila(0)
        self.assertEqual(error, filas.Fila(
            "Error: Falló la conexión", "", "20:16:04",
            "warning", "error"))

    def test_p1_el_campo_del_texto_completo_tiene_tres_renglones(self):
        self._registrar("Un aviso", (20, 15, 3))
        dialogo = self._ventana()
        self.assertEqual(dialogo.txt_completo.GetName(), "Texto completo")
        estilo = dialogo.txt_completo.GetWindowStyleFlag()
        self.assertTrue(estilo & wx.TE_MULTILINE)
        self.assertTrue(estilo & wx.TE_READONLY)
        self.assertGreaterEqual(
            dialogo.txt_completo.GetMinSize().height,
            3 * dialogo.txt_completo.GetCharHeight())

    def test_p1_elegir_otro_aviso_cambia_el_texto_completo(self):
        self._registrar("Primero", (20, 15, 3))
        self._registrar("Segundo", (20, 16, 4))
        dialogo = self._ventana()
        dialogo._lista.SetSelection(1)
        evento = wx.CommandEvent(wx.wxEVT_LISTBOX, dialogo._lista.GetId())
        evento.SetEventObject(dialogo._lista)
        dialogo._lista.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(dialogo.txt_completo.GetValue(), "Primero")

    def test_p1_la_ventana_mide_640_por_480_es_minimo_y_se_agranda(self):
        dialogo = self._ventana()
        self.assertTrue(dialogo.GetWindowStyleFlag() & wx.RESIZE_BORDER)
        self.assertEqual(tuple(dialogo.GetMinSize()),
                         tuple(dialogo.FromDIP((640, 480))))
        dialogo.SetSize(dialogo.FromDIP((800, 600)))
        dialogo.Show()
        wx.Yield()
        self.assertGreaterEqual(dialogo.GetSize().width,
                                dialogo.FromDIP(800))
        self.assertGreaterEqual(dialogo.GetSize().height,
                                dialogo.FromDIP(600))

    def test_p3_copiar_con_ctrl_c_copia_y_no_agrega_a_la_lista(self):
        self._registrar("Primero", (20, 15, 3))
        self._registrar("Segundo", (20, 16, 4))
        dialogo = self._ventana()
        dialogo._lista.SetSelection(1)
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(ord("C"))
        evento.SetControlDown(True)
        with mock.patch.object(gui, "copiar_al_portapapeles") as copiar, \
                mock.patch.object(avisos_ventana, "anunciar") as anunciar:
            dialogo._lista.GetEventHandler().ProcessEvent(evento)
        copiar.assert_called_once_with("Primero")
        anunciar.assert_called_once_with("Aviso copiado", a_la_vista=False)
        self.assertEqual(len(avisos_recientes.recientes()), 2)
        self.assertEqual(dialogo._lista.GetCount(), 2)

    def test_p3_ctrl_c_copia_desde_cualquier_control_de_la_ventana(self):
        self._registrar("Un aviso", (20, 15, 3))
        dialogo = self._ventana()
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(ord("C"))
        evento.SetControlDown(True)
        with mock.patch.object(gui, "copiar_al_portapapeles") as copiar:
            dialogo.GetEventHandler().ProcessEvent(evento)
        copiar.assert_called_once_with("Un aviso")

    def test_p3_el_boton_y_la_accion_de_intro_copian(self):
        self._registrar("Un aviso", (20, 15, 3))
        dialogo = self._ventana()
        with mock.patch.object(gui, "copiar_al_portapapeles") as copiar, \
                mock.patch.object(avisos_ventana, "anunciar"):
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo._btn_copiar.GetId())
            evento.SetEventObject(dialogo._btn_copiar)
            dialogo._btn_copiar.GetEventHandler().ProcessEvent(evento)
            self.assertEqual(copiar.call_args_list, [mock.call("Un aviso")])
            intro = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
            intro.SetKeyCode(wx.WXK_RETURN)
            dialogo._lista.GetEventHandler().ProcessEvent(intro)
            self.assertEqual(copiar.call_count, 2)
        self.assertEqual(len(avisos_recientes.recientes()), 1)

    def test_p3_el_menu_de_la_tecla_aplicaciones_tiene_copiar(self):
        self._registrar("Un aviso", (20, 15, 3))
        dialogo = self._ventana()
        vistos = []

        def _popup(menu, _posicion=None):
            vistos.extend((item.GetItemLabel(), item.IsEnabled())
                          for item in menu.GetMenuItems())
            menu.ProcessEvent(wx.CommandEvent(
                wx.EVT_MENU.typeId, menu.GetMenuItems()[0].GetId()))

        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(wx.WXK_WINDOWS_MENU)
        with mock.patch.object(dialogo._lista, "PopupMenu",
                               side_effect=_popup) as popup, \
                mock.patch.object(gui, "copiar_al_portapapeles") as copiar:
            dialogo._lista.GetEventHandler().ProcessEvent(evento)
        popup.assert_called_once()
        self.assertEqual(vistos, [("&Copiar\tEnter", True)])
        copiar.assert_called_once_with("Un aviso")

    def test_p7_lista_vacia_muestra_su_linea_y_copiar_dice_por_que(self):
        dialogo = self._ventana()
        self.assertEqual(dialogo._lista.GetCount(), 1)
        self.assertEqual(dialogo._lista.GetString(0), VACIO)
        self.assertEqual(dialogo.txt_completo.GetValue(), "")
        self.assertTrue(dialogo._lista_acciones.vacia())
        with mock.patch.object(gui, "copiar_al_portapapeles") as copiar, \
                mock.patch("guyrapu.ui.lista_acciones.anunciar") as anunciar:
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo._btn_copiar.GetId())
            evento.SetEventObject(dialogo._btn_copiar)
            dialogo._btn_copiar.GetEventHandler().ProcessEvent(evento)
        copiar.assert_not_called()
        self.assertEqual(anunciar.call_args.args, (VACIO,))

    def test_contrato_escape_cierra_y_el_tab_recorre_lista_texto_y_botones(
            self):
        self._registrar("Un aviso", (20, 15, 3))
        dialogo = self._ventana()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        wx.Yield()
        dialogo._lista.SetFocus()
        wx.Yield()
        vistos = []
        for _vuelta in range(4):
            foco = wx.Window.FindFocus()
            vistos.append(foco)
            foco.Navigate(wx.NavigationKeyEvent.IsForward)
        self.assertEqual(vistos, [
            dialogo._lista, dialogo.txt_completo,
            dialogo._btn_copiar, dialogo._btn_cerrar])
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(wx.WXK_ESCAPE)
        with mock.patch.object(dialogo, "_cerrar") as cerrar:
            dialogo.GetEventHandler().ProcessEvent(evento)
        cerrar.assert_called_once()

    def test_punto_6_un_aviso_nuevo_entra_arriba_sin_mover_la_fila_ni_el_foco(
            self):
        self._registrar("Viejo", (20, 15, 3))
        self._registrar("Medio", (20, 16, 4))
        dialogo = self._ventana()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        wx.Yield()
        dialogo._lista.SetSelection(1)
        dialogo.txt_completo.SetFocus()
        wx.Yield()
        accesibilidad._lector = None
        with mock.patch("guyrapu.ui.aviso_visible.mostrar"):
            accesibilidad.anunciar("Nuevo")
        self.assertEqual(dialogo._lista.GetCount(), 3)
        self.assertTrue(dialogo._lista.GetString(0).startswith("Nuevo, "))
        self.assertEqual(dialogo._lista.GetString(2),
                         "Viejo, 20:15:03")
        self.assertEqual(dialogo._lista_acciones.indice(), 2)
        self.assertEqual(dialogo.txt_completo.GetValue(), "Viejo")
        self.assertIs(wx.Window.FindFocus(), dialogo.txt_completo)

    def test_cerrar_libera_la_ventana_abierta(self):
        dialogo = self._ventana()
        self.assertIs(avisos_ventana._ABIERTA, dialogo)
        dialogo._cerrar()
        wx.Yield()
        self.assertIsNone(avisos_ventana._ABIERTA)


class TestAnunciarGuarda(BaseAvisos):

    def test_p4_sin_lector_guarda_aunque_no_se_vea(self):
        accesibilidad._lector = None
        with mock.patch.object(
                avisos_ventana, "_ABIERTA", None), \
                mock.patch("guyrapu.ui.aviso_visible.mostrar") as mostrar:
            accesibilidad.anunciar("Aviso sin lector")
        mostrar.assert_called_once_with("Aviso sin lector", False)
        self.assertEqual([a[0] for a in _avisos()], ["Aviso sin lector"])
        self.assertFalse(_avisos()[0][2])

    def test_p4_con_lector_guarda_y_habla(self):
        lector = _LectorFalso()
        accesibilidad._lector = lector
        with mock.patch("guyrapu.ui.aviso_visible.mostrar"):
            accesibilidad.anunciar("Aviso con lector")
        self.assertEqual([a[0] for a in _avisos()], ["Aviso con lector"])
        self.assertEqual(lector.hablado, ["Aviso con lector"])
        self.assertEqual(lector.brailleado, ["Aviso con lector"])

    def test_p4_desde_otro_hilo_guarda_con_y_sin_lector(self):
        for con_lector in (False, True):
            with self.subTest(con_lector=con_lector):
                avisos_recientes.limpiar()
                lector = _LectorFalso() if con_lector else None
                accesibilidad._lector = lector
                texto = "Hilo con lector" if con_lector else "Hilo sin lector"

                def trabajar(texto=texto):
                    accesibilidad.anunciar(texto)

                hilo = threading.Thread(target=trabajar)
                with mock.patch("guyrapu.ui.aviso_visible.mostrar"):
                    hilo.start()
                    self.assertTrue(_esperar(
                        lambda: any(a[0] == texto for a in _avisos())))
                    hilo.join(timeout=3)
                self.assertEqual([a[0] for a in _avisos()], [texto])
                if lector is not None:
                    self.assertTrue(_esperar(
                        lambda: lector.hablado == [texto]))
                    self.assertEqual(lector.brailleado, [texto])

    def test_p4_con_la_preferencia_apagada_guarda_sin_mostrar_en_pantalla(self):
        from guyrapu.ui import aviso_visible

        ventana = mock.Mock()
        ventana._config = {"avisos_pantalla": False}
        accesibilidad._lector = None
        with mock.patch.object(aviso_visible, "ventana_en_uso",
                               return_value=ventana), \
                mock.patch.object(aviso_visible, "_controlador_de",
                                  return_value=None) as control:
            accesibilidad.anunciar("Con avisos apagados")
        control.assert_called_once_with(ventana, crear=False)
        self.assertEqual([a[0] for a in _avisos()],
                         ["Con avisos apagados"])

    def test_p4_a_la_vista_falso_no_guarda_ni_con_ni_sin_lector(self):
        for con_lector in (False, True):
            with self.subTest(con_lector=con_lector):
                avisos_recientes.limpiar()
                accesibilidad._lector = _LectorFalso() if con_lector else None
                with mock.patch("guyrapu.ui.aviso_visible.mostrar") as mostrar:
                    accesibilidad.anunciar("Solo para el lector",
                                           a_la_vista=False)
                mostrar.assert_not_called()
                self.assertEqual(_avisos(), [])

    def test_p4_un_fallo_al_guardar_no_impide_el_aviso(self):
        from guyrapu.ui import aviso_visible
        with mock.patch.object(avisos_recientes, "registrar",
                               side_effect=OSError("sin espacio")), \
                mock.patch.object(aviso_visible, "mostrar") as mostrar:
            accesibilidad._mostrar_aviso("Aviso", True)
        mostrar.assert_called_once_with("Aviso", True)


if __name__ == "__main__":
    unittest.main()
