# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana de espera común. Abren ventanas con wx."""

import threading
import time
import unittest
from unittest import mock

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import espera_sonora, formulario, ventana_espera
from guyrapu.ui.skin import linea_espera
from guyrapu.ui.tema import _T
from guyrapu.ui.ventana_espera import VentanaEspera
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

TITULO = "Probando la conexión"
TEXTO_FALLO = ("Ocurrió un error inesperado y no se pudo terminar. "
               "Vuelve a intentarlo.")


class VigilanteEspera:
    """Cierra la espera cuando queda terminada con el foco en Cerrar o vence el plazo."""

    def __init__(self, cuadro, plazo=5.0):
        self.cuadro = cuadro
        self.datos = {}
        self._limite = time.monotonic() + plazo
        self._timer = wx.Timer(cuadro)
        cuadro.Bind(wx.EVT_TIMER, self._al_tiempo, self._timer)
        self._timer.Start(50)

    def _al_tiempo(self, _evento):
        cuadro = self.cuadro
        boton = cuadro._btn
        foco = wx.Window.FindFocus()
        listo = cuadro._terminada and (boton is None or foco is boton)
        if not listo and time.monotonic() < self._limite:
            return
        self.datos.update({
            "texto": cuadro.txt_estado.GetValue(),
            "etiqueta": boton.GetLabel() if boton is not None else None,
            "id_boton": boton.GetId() if boton is not None else None,
            "foco_en_cerrar": boton is not None and foco is boton,
        })
        self._timer.Stop()
        try:
            if cuadro._terminada and boton is not None:
                cuadro._al_boton(None)
            else:
                cuadro.EndModal(wx.ID_CANCEL)
        except RuntimeError:
            pass

    def detener(self):
        try:
            self._timer.Stop()
        except RuntimeError:
            pass


class _Evento:
    def __init__(self):
        self.saltado = False

    def Skip(self):
        self.saltado = True


class TestVentanaEspera(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _abrir(self, parada=None):
        cuadro = VentanaEspera(None, _(TITULO), "", parada)
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        return cuadro

    def test_el_estado_se_escribe_y_se_anuncia_una_vez(self):
        cuadro = self._abrir(threading.Event())
        with mock.patch.object(ventana_espera, "anunciar") as anunciar:
            cuadro.estado("Probando a 2500 kbps…")
        self.assertEqual(cuadro.txt_estado.GetValue(),
                         "Probando a 2500 kbps…")
        anunciar.assert_called_once_with("Probando a 2500 kbps…")

    def test_el_campo_lleva_el_titulo_es_solo_lectura_y_recibe_el_foco(self):
        cuadro = self._abrir(threading.Event())
        self.assertEqual(cuadro.txt_estado.GetName(), _(TITULO))
        estilo = cuadro.txt_estado.GetWindowStyle()
        self.assertTrue(estilo & wx.TE_READONLY)
        self.assertTrue(estilo & wx.TE_MULTILINE)
        self.assertIs(wx.Window.FindFocus(), cuadro.txt_estado)
        self.assertLess(rect_visible(cuadro.txt_estado).y,
                        cuadro._btn.GetPosition().y)

    def test_sin_parada_no_hay_cancelar(self):
        cuadro = self._abrir()
        self.assertIsNone(cuadro._btn)

    def test_p5_la_linea_va_debajo_del_texto_y_es_la_misma_al_rearmar(self):
        cuadro = self._abrir(threading.Event())
        linea = cuadro._linea
        rect_texto = rect_visible(cuadro.txt_estado)
        rect_linea = rect_visible(linea)
        self.assertEqual(
            rect_linea.y - (rect_texto.y + rect_texto.height),
            formulario.CONTROL_A_ETIQUETA)
        self.assertEqual(rect_linea.height, linea.FromDIP(linea_espera.ALTO))
        self.assertEqual(rect_linea.width, rect_texto.width)
        self.assertFalse(linea.AcceptsFocus())
        self.assertFalse(linea.AcceptsFocusFromKeyboard())
        self.assertFalse(linea.AcceptsFocusRecursively())
        self.assertEqual(linea.GetName(), "")
        self.assertIs(wx.Window.FindFocus(), cuadro.txt_estado)
        cuadro.terminar("La prueba terminó.")
        wx.Yield()
        self.assertIs(cuadro._linea, linea)
        lineas = [hijo for hijo in cuadro._panel.GetChildren()
                  if isinstance(hijo, linea_espera.LineaEspera)]
        self.assertEqual(lineas, [linea])
        self.assertIs(wx.Window.FindFocus(), cuadro._btn)

    def test_p5_terminar_le_pasa_el_error_a_la_linea(self):
        for error in (False, True):
            with self.subTest(error=error):
                cuadro = self._abrir(threading.Event())
                with mock.patch.object(
                        cuadro._linea, "terminar") as terminar:
                    cuadro.terminar("Falló." if error else "Listo.",
                                    error=error)
                terminar.assert_called_once_with(error=error)

    def test_cancelar_marca_la_parada_detiene_la_espera_sigue_habilitado_y_avisa(
            self):
        parada = threading.Event()
        cuadro = self._abrir(parada)
        with mock.patch.object(ventana_espera, "anunciar") as anunciar:
            cuadro._cancelar()
            cuadro._cancelar()
        self.assertTrue(parada.is_set())
        self.assertFalse(cuadro._espera._timer.IsRunning())
        self.assertTrue(cuadro._btn.IsEnabled())
        self.assertEqual(cuadro.txt_estado.GetValue(), _("Cancelando…"))
        anunciar.assert_called_once_with(_("Cancelando…"))

    def test_terminar_escribe_cambia_a_cerrar_para_el_timer_y_enfoca(self):
        cuadro = self._abrir(threading.Event())
        with mock.patch.object(ventana_espera, "anunciar") as anunciar:
            cuadro.terminar("La prueba terminó.")
        self.assertEqual(cuadro.txt_estado.GetValue(), "La prueba terminó.")
        anunciar.assert_called_once_with("La prueba terminó.")
        self.assertEqual(cuadro._btn.GetLabel(), _("&Cerrar"))
        self.assertEqual(cuadro._btn.GetName(), _("Cerrar"))
        self.assertFalse(cuadro._espera._timer.IsRunning())
        self.assertIs(wx.Window.FindFocus(), cuadro._btn)

    def test_terminar_con_error_reproduce_el_sonido_de_error(self):
        cuadro = self._abrir(threading.Event())
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            cuadro.terminar("Falló.", error=True)
        sonar.assert_called_once_with("error")

    def test_terminar_bien_despues_de_un_tic_reproduce_listo(self):
        cuadro = self._abrir(threading.Event())
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            cuadro._espera._al_tiempo(None)
            sonar.reset_mock()
            cuadro.terminar("La prueba terminó.")
        sonar.assert_called_once_with("listo")

    def test_el_temporizador_reproduce_espera(self):
        cuadro = self._abrir(threading.Event())
        self.assertTrue(cuadro._espera._timer.IsRunning())
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            cuadro._espera._al_tiempo(None)
        sonar.assert_called_once_with("espera")

    def test_cerrar_la_ventana_detiene_el_timer(self):
        cuadro = self._abrir(threading.Event())
        evento = _Evento()
        cuadro._al_cerrar(evento)
        self.assertFalse(cuadro._espera._timer.IsRunning())
        self.assertTrue(evento.saltado)

    def test_correr_ejecuta_el_trabajo_en_un_hilo_y_destruye_al_cerrar(self):
        cuadro = VentanaEspera(None, _(TITULO), "Empezando.",
                               threading.Event())
        self.addCleanup(destruir, cuadro)
        hilo = {}

        def trabajo():
            hilo["actual"] = threading.current_thread()
            hilo["nombre"] = threading.current_thread().name
            wx.CallAfter(cuadro.terminar, "La prueba terminó.")

        vigilante = VigilanteEspera(cuadro)
        try:
            cuadro.correr(trabajo, "PruebaEspera")
        finally:
            vigilante.detener()
        self.assertIsNot(hilo["actual"], threading.current_thread())
        self.assertEqual(hilo["nombre"], "PruebaEspera")
        self.assertEqual(vigilante.datos["texto"], "La prueba terminó.")
        self.assertTrue(cuadro._destruida)

    def test_un_trabajo_que_lanza_sin_cancelar_termina_como_error(self):
        cuadro = VentanaEspera(None, _(TITULO), "Empezando.", None)
        self.addCleanup(destruir, cuadro)
        self.assertIsNone(cuadro._btn)

        def trabajo():
            raise RuntimeError("falla inesperada")

        with mock.patch.object(ventana_espera, "anunciar") as anunciar, \
                mock.patch.object(
                    espera_sonora.sound_player, "reproducir") as sonar, \
                mock.patch.object(threading, "excepthook"):
            vigilante = VigilanteEspera(cuadro)
            try:
                cuadro.correr(trabajo, "PruebaFallaSinCancelar")
            finally:
                vigilante.detener()
        self.assertEqual(vigilante.datos["texto"], TEXTO_FALLO)
        self.assertEqual(vigilante.datos["etiqueta"], _("&Cerrar"))
        self.assertEqual(vigilante.datos["id_boton"], wx.ID_CANCEL)
        self.assertTrue(vigilante.datos["foco_en_cerrar"])
        self.assertTrue(cuadro._destruida)
        anunciar.assert_called_once_with(TEXTO_FALLO)
        self.assertIn(mock.call("error"), sonar.call_args_list)

    def test_un_trabajo_que_lanza_deja_el_fallo_en_el_registro_con_traza(self):
        cuadro = VentanaEspera(None, _(TITULO), "Empezando.",
                               threading.Event())
        self.addCleanup(destruir, cuadro)
        registrado = threading.Event()
        capturas = []

        def anotar(args):
            capturas.append(args)
            registrado.set()

        def trabajo():
            raise ValueError("falla con traza")

        with mock.patch.object(threading, "excepthook", anotar), \
                mock.patch.object(ventana_espera, "anunciar"), \
                mock.patch.object(espera_sonora.sound_player, "reproducir"):
            vigilante = VigilanteEspera(cuadro)
            try:
                cuadro.correr(trabajo, "PruebaFallaConRegistro")
                self.assertTrue(registrado.wait(5))
            finally:
                vigilante.detener()
        self.assertEqual(len(capturas), 1)
        self.assertIs(capturas[0].exc_type, ValueError)
        self.assertEqual(str(capturas[0].exc_value), "falla con traza")
        self.assertIsNotNone(capturas[0].exc_traceback)

    def test_un_fallo_despues_de_terminar_no_cambia_lo_dicho(self):
        cuadro = VentanaEspera(None, _(TITULO), "Empezando.",
                               threading.Event())
        self.addCleanup(destruir, cuadro)

        def trabajo():
            wx.CallAfter(cuadro.terminar, "La prueba terminó.")
            raise RuntimeError("tarde")

        with mock.patch.object(ventana_espera, "anunciar") as anunciar, \
                mock.patch.object(
                    espera_sonora.sound_player, "reproducir") as sonar, \
                mock.patch.object(threading, "excepthook"):
            vigilante = VigilanteEspera(cuadro)
            try:
                cuadro.correr(trabajo, "PruebaFallaTardia")
            finally:
                vigilante.detener()
        self.assertEqual(vigilante.datos["texto"], "La prueba terminó.")
        self.assertNotIn(mock.call(TEXTO_FALLO), anunciar.call_args_list)
        self.assertNotIn(mock.call("error"), sonar.call_args_list)

    def test_un_fallo_cuando_la_ventana_ya_no_existe_no_hace_nada(self):
        cuadro = VentanaEspera(None, _(TITULO), "", threading.Event())
        cuadro.Destroy()
        wx.Yield()
        with mock.patch.object(ventana_espera, "anunciar") as anunciar, \
                mock.patch.object(
                    espera_sonora.sound_player, "reproducir") as sonar:
            cuadro._fallo_inesperado()
        anunciar.assert_not_called()
        sonar.assert_not_called()


class TestAltoDeLaEspera(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _abrir(self, texto, parada=None):
        cuadro = VentanaEspera(None, _(TITULO), texto, parada)
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        self.addCleanup(cuadro.Hide)
        wx.Yield()
        return cuadro

    def test_p3_abre_con_el_alto_de_su_texto(self):
        corto = self._abrir("Corto.")
        largo = self._abrir("\n".join(
            f"Renglón {n}" for n in range(8)))
        campo = corto.txt_estado
        self.assertEqual(
            rect_visible(campo).height,
            2 * campo.GetCharHeight() + campo.FromDIP(4)
            + 2 * campo.FromDIP(7))
        self.assertGreater(largo.GetClientSize().height,
                           corto.GetClientSize().height)

    def test_p3_crece_con_texto_largo_y_no_se_achica_al_volver_a_corto(self):
        cuadro = self._abrir("Corto.", threading.Event())
        campo = cuadro.txt_estado
        boton = cuadro._btn
        self.assertIs(wx.Window.FindFocus(), campo)
        alto_corto = rect_visible(campo).height
        boton_corto = boton.GetPosition().y
        ventana_corta = cuadro.GetClientSize()

        largo = "\n".join(f"Renglón {n}" for n in range(5))
        with mock.patch.object(ventana_espera, "anunciar") as anunciar:
            cuadro.estado(largo)
            wx.Yield()
        anunciar.assert_called_once_with(largo)
        alto_largo = rect_visible(campo).height
        boton_largo = boton.GetPosition().y
        ventana_larga = cuadro.GetClientSize()
        self.assertGreater(alto_largo, alto_corto)
        self.assertGreater(boton_largo, boton_corto)
        self.assertGreater(ventana_larga.height, ventana_corta.height)
        self.assertIs(wx.Window.FindFocus(), campo)

        with mock.patch.object(ventana_espera, "anunciar") as anunciar:
            cuadro.estado("Corto.")
            wx.Yield()
        anunciar.assert_called_once_with("Corto.")
        self.assertEqual(rect_visible(campo).height, alto_largo)
        self.assertEqual(boton.GetPosition().y, boton_largo)
        self.assertEqual(cuadro.GetClientSize(), ventana_larga)
        self.assertIs(wx.Window.FindFocus(), campo)

        with mock.patch.object(ventana_espera, "anunciar") as anunciar:
            cuadro._cancelar()
            wx.Yield()
        anunciar.assert_called_once_with(_("Cancelando…"))
        self.assertEqual(rect_visible(campo).height, alto_largo)
        self.assertEqual(boton.GetPosition().y, boton_largo)
        self.assertEqual(cuadro.GetClientSize(), ventana_larga)
        self.assertIs(wx.Window.FindFocus(), campo)


class TestUsarVozEnLaEspera(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _cuadro(self, al_usar=None):
        cuadro = VentanaEspera(
            None, _(TITULO), "Empezando.", threading.Event(),
            al_usar=al_usar)
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        return cuadro

    def _pulsar(self, boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def test_bien_ofrece_usar_enfoca_ese_boton_y_tab_llega_a_cerrar(self):
        usado = mock.Mock()
        cuadro = self._cuadro(al_usar=usado)
        cuadro.terminar("Instalación completada: Piper A.", listo=True)
        wx.Yield()
        boton = cuadro._btn_usar
        self.assertTrue(boton.IsShown())
        self.assertEqual(boton.GetLabel(), _("&Usar esta voz"))
        self.assertEqual(boton.GetName(), _("Usar esta voz"))
        self.assertEqual(cuadro._btn.GetLabel(), _("&Cerrar"))
        self.assertIs(wx.Window.FindFocus(), boton)
        hijos = cuadro._panel.GetChildren()
        self.assertLess(hijos.index(boton), hijos.index(cuadro._btn))
        self.assertEqual(cuadro._btn.GetId(), wx.ID_CANCEL)
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            self._pulsar(boton)
        usado.assert_not_called()
        self.assertTrue(cuadro._uso_pedido)
        cerrar.assert_called_once_with(wx.ID_OK)

    def test_cerrar_sin_usar_no_la_usa(self):
        usado = mock.Mock()
        cuadro = self._cuadro(al_usar=usado)
        cuadro.terminar("Instalación completada: Piper A.", listo=True)
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            self._pulsar(cuadro._btn)
        usado.assert_not_called()
        cerrar.assert_called_once_with(wx.ID_CANCEL)

    def test_con_error_o_cancelada_no_se_ofrece_y_enfoca_cerrar(self):
        for listo in (False, None):
            with self.subTest(listo=listo):
                cuadro = self._cuadro(al_usar=mock.Mock())
                if listo is None:
                    cuadro.terminar("No se pudo instalar.",
                                    error=True, listo=False)
                else:
                    cuadro.terminar("Instalación cancelada.", listo=listo)
                wx.Yield()
                self.assertFalse(cuadro._btn_usar.IsShown())
                self.assertEqual(cuadro._btn.GetLabel(), _("&Cerrar"))
                self.assertIs(wx.Window.FindFocus(), cuadro._btn)

    def test_otra_espera_sigue_con_un_solo_boton_cerrar(self):
        cuadro = self._cuadro()
        cuadro.terminar("La prueba terminó.")
        wx.Yield()
        botones = [hijo for hijo in cuadro._panel.GetChildren()
                   if isinstance(hijo, wx.Button) and hijo.IsShown()]
        self.assertEqual(botones, [cuadro._btn])
        self.assertIs(cuadro._btn_usar, None)
        self.assertIs(wx.Window.FindFocus(), cuadro._btn)


class TestGeometria(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_la_ventana_usa_las_medidas_comunes(self):
        cuadro = VentanaEspera(None, _(TITULO), "", threading.Event())
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        ancho, alto = cuadro.GetClientSize()
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO,
                                f"tamaño {ancho} x {alto}")
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO,
                             f"tamaño {ancho} x {alto}")
        panel = cuadro._btn.GetParent()
        self.assertEqual(panel.GetClientSize().width - (
            cuadro._btn.GetPosition().x + cuadro._btn.GetSize().width),
            formulario.MARGEN)
        estado = rect_visible(cuadro.txt_estado)
        self.assertGreater(cuadro._btn.GetPosition().y, estado.y)
        self.assertEqual(estado.width,
                         panel.GetClientSize().width - 2 * formulario.MARGEN)

    def test_el_fondo_es_el_de_la_paleta(self):
        cuadro = VentanaEspera(None, _(TITULO), "", threading.Event())
        self.addCleanup(destruir, cuadro)
        self.assertEqual(cuadro.GetBackgroundColour(), _T.bg)
        self.assertEqual(cuadro._panel.GetBackgroundColour(), _T.bg)


if __name__ == "__main__":
    unittest.main()
