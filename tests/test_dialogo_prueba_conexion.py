# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los cuadros de la prueba de conexión. Abren ventanas."""

import unittest
from dataclasses import replace
from unittest import mock

import wx

from guyrapu.core.idioma import _
from guyrapu.obs import ajustes_perfil, obs_cliente, prueba_conexion
from guyrapu.ui import dialogo_prueba_conexion, formulario, paleta, tema
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


def _ajustes():
    return ajustes_perfil.AjustesPerfil(bitrate_video=2500)


def _resultado(aguantaron, mayor=None, pasos=None, errores=()):
    original = _ajustes()
    if pasos is None:
        pasos = (prueba_conexion.PasoRed(2500, 0, 100),)
    return prueba_conexion.ResultadoConexion(
        "Casa", original, 2500, aguantaron, mayor, pasos, False, errores)


class BaseCuadro(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _mostrar(self, cuadro):
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        return cuadro

    def _tecla(self, cuadro, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = codigo
        cuadro.GetEventHandler().ProcessEvent(evento)
        return evento


class TestDialogoPruebaConexion(BaseCuadro):

    def test_dice_que_se_va_a_hacer_perfil_bitrate_y_duracion(self):
        cuadro = self._mostrar(dialogo_prueba_conexion.DialogoPruebaConexion(
            None, "Casa", 2500, 60))
        texto = cuadro.texto()
        self.assertIn("directo privado de prueba", texto)
        self.assertIn("nadie ve", texto)
        self.assertIn("se borra al terminar", texto)
        self.assertIn("Casa", texto)
        self.assertIn("2500 kbps", texto)
        self.assertIn("60 segundos", texto)
        self.assertTrue(cuadro.txt_detalle.GetWindowStyle() & wx.TE_READONLY)
        self.assertTrue(cuadro.btn_empezar.HasFocus())
        self.assertEqual(cuadro.btn_cancelar.GetLabel(), "&Cancelar")

    def test_el_texto_se_alcanza_con_tab_antes_de_los_botones(self):
        cuadro = self._mostrar(dialogo_prueba_conexion.DialogoPruebaConexion(
            None, "Casa", 2500, 60))
        self.assertLess(rect_visible(cuadro.txt_detalle).y,
                        cuadro.btn_empezar.GetPosition().y)

    def test_p1_el_detalle_y_el_resultado_miden_de_dos_a_ocho_renglones(self):
        cuadro = self._mostrar(dialogo_prueba_conexion.DialogoPruebaConexion(
            None, "Casa", 2500, 60))
        self._comprobar_renglones(cuadro.txt_detalle)
        resultado = _resultado(2500, mayor=3800)
        terminado = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, resultado))
        self._comprobar_renglones(terminado.txt_resultado)

    def _comprobar_renglones(self, campo):
        self.assertTrue(campo.GetWindowStyle() & wx.TE_READONLY)
        aire = campo.FromDIP(4) + 2 * campo.FromDIP(7)
        char = campo.GetCharHeight()
        campo.SetValue("Corto.")
        wx.Yield()
        self.assertEqual(rect_visible(campo).height, 2 * char + aire)
        campo.SetValue("\n".join(f"Línea {n}" for n in range(20)))
        wx.Yield()
        self.assertEqual(rect_visible(campo).height, 8 * char + aire)


class TestDialogoResultadoPruebaConexion(BaseCuadro):

    def test_si_el_perfil_aguanta_lo_dice_con_el_mayor_y_solo_cierra(self):
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(2500, mayor=3800)))
        texto = cuadro.texto()
        self.assertIn("aguantó con 2500 kbps", texto)
        self.assertIn("hasta 3800 kbps", texto)
        self.assertFalse(hasattr(cuadro, "btn_guardar"))
        self.assertTrue(hasattr(cuadro, "btn_cerrar"))
        self.assertTrue(cuadro.txt_resultado.HasFocus())

    def test_si_aguanta_uno_menor_ofrece_guardar_y_dejar(self):
        pasos = (prueba_conexion.PasoRed(2500, 5, 100),
                 prueba_conexion.PasoRed(1300, 0, 100))
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(1300, pasos=pasos)))
        texto = cuadro.texto()
        self.assertIn("no aguantó con 2500 kbps", texto)
        self.assertIn("Aguanta con 1300 kbps", texto)
        self.assertTrue(hasattr(cuadro, "btn_guardar"))
        self.assertTrue(hasattr(cuadro, "btn_dejar"))
        self.assertFalse(cuadro.guardar())

    def test_si_nada_aguanta_lo_dice_con_el_porcentaje_del_ultimo(self):
        pasos = (prueba_conexion.PasoRed(2500, 5, 100),
                 prueba_conexion.PasoRed(1300, 3, 100))
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(None, pasos=pasos)))
        texto = cuadro.texto()
        self.assertIn("Ninguna tasa de bits aguantó", texto)
        self.assertIn("3 %", texto)
        self.assertTrue(hasattr(cuadro, "btn_cerrar"))

    def test_si_quedo_algo_pendiente_lo_nombra(self):
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(2500, errores=(
                    "El directo privado «Prueba de conexión de Guyrapu» quedó "
                    "en YouTube.",))))
        self.assertIn("Quedó pendiente", cuadro.texto())
        self.assertIn("Prueba de conexión de Guyrapu", cuadro.texto())

    def test_escape_cierra_como_el_boton_cerrar(self):
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(2500, mayor=3800)))
        with mock.patch.object(cuadro, "EndModal") as fin:
            self._tecla(cuadro, wx.WXK_ESCAPE)
        fin.assert_called_once_with(wx.ID_CANCEL)
        self.assertFalse(cuadro.guardar())

    def test_escape_deja_como_estaba_sin_guardar(self):
        pasos = (prueba_conexion.PasoRed(2500, 5, 100),
                 prueba_conexion.PasoRed(1300, 0, 100))
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(1300, pasos=pasos)))
        with mock.patch.object(cuadro, "EndModal") as fin:
            self._tecla(cuadro, wx.WXK_ESCAPE)
        fin.assert_called_once_with(wx.ID_CANCEL)
        self.assertFalse(cuadro.guardar())

    def test_otra_tecla_no_cierra_y_sigue_su_curso(self):
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(2500, mayor=3800)))
        with mock.patch.object(cuadro, "EndModal") as fin:
            evento = self._tecla(cuadro, wx.WXK_DOWN)
        fin.assert_not_called()
        self.assertTrue(evento.GetSkipped())

    def test_el_boton_de_guardar_sigue_guardando(self):
        pasos = (prueba_conexion.PasoRed(2500, 5, 100),
                 prueba_conexion.PasoRed(1300, 0, 100))
        cuadro = self._mostrar(
            dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(1300, pasos=pasos)))
        with mock.patch.object(cuadro, "EndModal") as fin:
            cuadro._al_guardar(None)
        fin.assert_called_once_with(wx.ID_OK)
        self.assertTrue(cuadro.guardar())


class TestCoordinador(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.refrescos = []

    def _panel(self, en_hilo=None, anunciar_texto=None, cliente=None,
               escribir_texto=None):
        return dialogo_prueba_conexion.PruebaConexionPanel(
            None, en_hilo or (lambda _funcion, _terminar: None),
            cliente or "cliente-obs", "cliente-yt", True,
            lambda: self.refrescos.append(True),
            anunciar_texto or (lambda _texto, error=False: None),
            escribir_texto)

    def test_al_cancelar_lo_deja_escrito_en_la_ventana(self):
        resultado = replace(_resultado(None, pasos=()), cancelada=True)
        progreso = mock.Mock()
        self._panel()._terminada(progreso, resultado)
        progreso.terminar.assert_called_once_with(
            "Prueba cancelada. OBS quedó como estaba y la prueba se borró "
            "de YouTube.", error=False)
        self.assertTrue(self.refrescos)

    def test_un_fallo_despues_de_abrir_la_ventana_queda_escrito_con_error(self):
        avisos = []
        escritos = []
        panel = self._panel(
            anunciar_texto=lambda texto, error=False: avisos.append(texto),
            escribir_texto=escritos.append)
        progreso = mock.Mock()
        panel._terminada(
            progreso, prueba_conexion.ErrorPruebaConexion("sin sesión"))
        progreso.terminar.assert_called_once_with(
            "sin sesión", error=True)
        self.assertEqual(escritos, ["sin sesión"])
        self.assertEqual(avisos, [])

    def test_al_guardar_avisa_con_el_perfil_y_el_bitrate(self):
        resultado = _resultado(1300)

        def en_hilo(funcion, al_terminar):
            al_terminar(funcion())

        with mock.patch.object(
                dialogo_prueba_conexion, "DialogoResultadoPruebaConexion") as cuadro, \
                mock.patch.object(
                    dialogo_prueba_conexion.perfiles_obs,
                    "guardar_ajustes") as guardar, \
                mock.patch.object(dialogo_prueba_conexion, "anunciar") as anunciar:
            cuadro.return_value.guardar.return_value = True
            self._panel(en_hilo)._terminada(mock.Mock(), resultado)
        guardar.assert_called_once_with(
            "cliente-obs", replace(resultado.original, bitrate_video=1300),
            "Casa")
        anunciar.assert_called_once_with(
            "Tasa de bits guardada en el perfil Casa: 1300 kbps.")
        self.assertTrue(self.refrescos)

    def test_un_error_de_obs_generico_dice_que_fue_de_la_prueba(self):
        progreso = mock.Mock()
        self._panel()._terminada(progreso, obs_cliente.ObsError("sin OBS"))
        texto = progreso.terminar.call_args.args[0]
        self.assertIn("sin OBS", texto)
        self.assertIn("prueba de conexión", texto)


class TestFalloDelPanel(unittest.TestCase):

    def _panel(self, anunciar_texto):
        return dialogo_prueba_conexion.PruebaConexionPanel(
            None, lambda _funcion, _terminar: None, "cliente-obs",
            "cliente-yt", True, lambda: None, anunciar_texto)

    def test_p3_una_sesion_vencida_dice_que_hay_que_volver_a_entrar(self):
        error = RuntimeError(
            "('invalid_grant: Token has been expired or revoked.', {})")
        texto = self._panel(lambda _texto, error=False: None)._texto_fallo(
            error)
        self.assertEqual(
            texto,
            "Tu sesión de YouTube caducó. Vuelve a iniciar sesión en "
            "Preferencias, categoría YouTube.")

    def test_p4_el_texto_con_algo_pendiente_no_termina_con_dos_puntos(self):
        error = prueba_conexion.ErrorPruebaConexion(
            _(prueba_conexion.MENSAJE_ERROR_RESTABLECER).format(
                error="OBS no pudo completar la operación. Vuelve a intentarlo.",
                errores="Restablecer los ajustes del perfil: OBS no pudo "
                        "completar la operación. Vuelve a intentarlo."))
        texto = self._panel(lambda _texto, error=False: None)._texto_fallo(
            error)
        self.assertFalse(texto.endswith(".."), texto)

    def test_p5_un_fallo_antes_de_abrir_la_ventana_va_por_el_aviso(self):
        recibidos = []
        panel = self._panel(
            lambda texto, error=False: recibidos.append((texto, error)))
        panel._preparado(obs_cliente.ObsError("sin OBS"))
        self.assertEqual(recibidos[0][1], True)

    def test_p5_el_texto_de_error_va_por_avisar_con_el_sonido_de_error(self):
        from guyrapu.ui import obs_ventana
        general = mock.Mock()
        falso = mock.Mock()
        falso._pagina_general = general
        with mock.patch.object(
                obs_ventana.aviso_importante, "avisar") as avisar, \
                mock.patch.object(obs_ventana, "anunciar") as anunciar:
            obs_ventana.VentanaObs._anunciar_equipo(
                falso, "sin OBS", error=True)
        general.mostrar_aviso.assert_called_once_with("sin OBS")
        avisar.assert_called_once_with("sin OBS", "error", error=True)
        anunciar.assert_not_called()

    def test_p5_un_texto_sin_error_se_sigue_anunciando(self):
        from guyrapu.ui import obs_ventana
        general = mock.Mock()
        falso = mock.Mock()
        falso._pagina_general = general
        with mock.patch.object(
                obs_ventana.aviso_importante, "avisar") as avisar, \
                mock.patch.object(obs_ventana, "anunciar") as anunciar:
            obs_ventana.VentanaObs._anunciar_equipo(falso, "listo")
        general.mostrar_aviso.assert_called_once_with("listo")
        anunciar.assert_called_once_with("listo")
        avisar.assert_not_called()


class TestGeometria(BaseCuadro):

    def _tamaño(self, cuadro):
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        ancho, alto = cuadro.GetClientSize()
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO,
                                f"tamaño {ancho} x {alto}")
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO,
                             f"tamaño {ancho} x {alto}")

    def _pie(self, cuadro, *botones):
        panel = botones[0].GetParent()
        for anterior, boton in zip(botones, botones[1:]):
            self.assertEqual(boton.GetSize().width, anterior.GetSize().width)
            self.assertEqual(boton.GetPosition().x - (
                anterior.GetPosition().x + anterior.GetSize().width),
                formulario.ENTRE_BOTONES)
        self.assertEqual(panel.GetClientSize().width - (
            botones[-1].GetPosition().x + botones[-1].GetSize().width),
            formulario.MARGEN)

    def test_la_prueba_usa_las_medidas_comunes(self):
        cuadro = dialogo_prueba_conexion.DialogoPruebaConexion(
            None, "Casa", 2500, 60)
        self._tamaño(cuadro)
        panel = cuadro.btn_empezar.GetParent()
        self.assertEqual(rect_visible(cuadro.txt_detalle).width,
                         panel.GetClientSize().width - 2 * formulario.MARGEN)
        self._pie(cuadro, cuadro.btn_empezar, cuadro.btn_cancelar)
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(cuadro.btn_empezar.GetBackgroundColour(),
                             tema._T.primary)

    def test_el_resultado_usa_las_medidas_comunes(self):
        pasos = (prueba_conexion.PasoRed(2500, 5, 100),
                 prueba_conexion.PasoRed(1300, 0, 100))
        cuadro = dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
            None, _resultado(1300, pasos=pasos))
        self._tamaño(cuadro)
        panel = cuadro.btn_guardar.GetParent()
        self.assertEqual(rect_visible(cuadro.txt_resultado).width,
                         panel.GetClientSize().width - 2 * formulario.MARGEN)
        self._pie(cuadro, cuadro.btn_guardar, cuadro.btn_dejar)
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(cuadro.btn_guardar.GetBackgroundColour(),
                             tema._T.primary)

    def test_iniciar_lleva_el_color_de_la_accion_principal(self):
        with mock.patch.object(paleta, "pintar_ventana"):
            cuadro = dialogo_prueba_conexion.DialogoPruebaConexion(
                None, "Casa", 2500, 60)
        self.addCleanup(destruir, cuadro)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        self.assertEqual(cuadro.btn_empezar.GetBackgroundColour(),
                         tema._T.primary)

    def test_guardar_en_el_perfil_lleva_el_color_de_la_accion_principal(self):
        pasos = (prueba_conexion.PasoRed(2500, 5, 100),
                 prueba_conexion.PasoRed(1300, 0, 100))
        with mock.patch.object(paleta, "pintar_ventana"):
            cuadro = dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
                None, _resultado(1300, pasos=pasos))
        self.addCleanup(destruir, cuadro)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        self.assertEqual(cuadro.btn_guardar.GetBackgroundColour(),
                         tema._T.primary)


if __name__ == "__main__":
    unittest.main()
