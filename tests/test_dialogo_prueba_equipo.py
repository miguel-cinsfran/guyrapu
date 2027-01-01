# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los cuadros de la prueba del equipo. Abren ventanas."""

import unittest
from dataclasses import replace
from unittest import mock

import wx

from guyrapu.obs import ajustes_perfil, obs_cliente, prueba_equipo
from guyrapu.ui import dialogo_prueba_equipo, formulario, paleta, tema
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


def _ajustes():
    return ajustes_perfil.AjustesPerfil(
        ancho_lienzo=1920, alto_lienzo=1080,
        ancho_salida=1920, alto_salida=1080,
        fps=60, codificador="x264", preset="veryfast")


def _resultado(aguantaron, pasos=None):
    original = _ajustes()
    if pasos is None:
        pasos = (prueba_equipo.PasoEquipo(original, 1, 100, 1, 100),)
    return prueba_equipo.ResultadoEquipo(
        "Casa", original, aguantaron, pasos)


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


class TestDialogoPruebaEquipo(BaseCuadro):

    def test_p3_dice_perfil_ajustes_y_duracion_uno_por_linea_y_enfoca_empezar(self):
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoPruebaEquipo(
            None, "Casa", _ajustes(), 48))
        self.assertEqual(cuadro.texto(), (
            "Se va a probar el perfil «Casa».\n"
            "\n"
            "Codificador: Procesador (x264)\n"
            "Preajuste: Muy rápido\n"
            "Fotogramas por segundo: 60\n"
            "Salida: 1920 × 1080\n"
            "Duración máxima: 48 segundos"))
        self.assertTrue(cuadro.txt_detalle.GetWindowStyle() & wx.TE_READONLY)
        self.assertTrue(cuadro.txt_detalle.GetWindowStyle() & wx.TE_RICH2)
        atributo = wx.TextAttr()
        self.assertTrue(cuadro.txt_detalle.GetStyle(0, atributo))
        self.assertGreater(
            atributo.GetFont().GetNumericWeight(), 500)
        self.assertFalse(cuadro.txt_detalle.HasScrollbar(wx.VERTICAL))
        self.assertTrue(cuadro.btn_empezar.HasFocus())
        self.assertEqual(cuadro.btn_cancelar.GetLabel(), "&Cancelar")

    def test_el_texto_se_alcanza_con_tab_antes_de_los_botones(self):
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoPruebaEquipo(
            None, "Casa", _ajustes(), 48))
        self.assertLess(rect_visible(cuadro.txt_detalle).y,
                        cuadro.btn_empezar.GetPosition().y)

    def test_p1_el_detalle_y_el_resultado_miden_de_dos_a_ocho_renglones(self):
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoPruebaEquipo(
            None, "Casa", _ajustes(), 48))
        self._comprobar_renglones(cuadro.txt_detalle)
        resultado = _resultado(_ajustes())
        terminado = self._mostrar(
            dialogo_prueba_equipo.DialogoResultadoPrueba(None, resultado))
        self._comprobar_renglones(terminado.txt_resultado)

    def _comprobar_renglones(self, campo):
        self.assertTrue(campo.GetWindowStyle() & wx.TE_READONLY)
        aire = campo.FromDIP(4) + 2 * campo.FromDIP(7)
        campo.SetValue("Corto.")
        wx.Yield()
        if campo.GetWindowStyle() & wx.TE_RICH2:
            from guyrapu.ui.skin import desplazamiento
            renglon = desplazamiento.alto_texto(
                campo, campo.FromDIP(10000))
        else:
            renglon = campo.GetCharHeight()
        self.assertEqual(rect_visible(campo).height, 2 * renglon + aire)
        campo.SetValue("\n".join(f"Línea {n}" for n in range(20)))
        wx.Yield()
        self.assertEqual(rect_visible(campo).height, 8 * renglon + aire)


class TestCasillaVertical(BaseCuadro):

    def test_con_el_plugin_la_casilla_esta_sin_marcar_antes_de_empezar(self):
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoPruebaEquipo(
            None, "Casa", _ajustes(), 48, vertical=True))
        self.assertIsNotNone(cuadro.chk_vertical)
        self.assertFalse(cuadro.chk_vertical.IsChecked())
        self.assertEqual(
            cuadro.chk_vertical.GetName(),
            "Incluir el lienzo vertical, para transmitir en horizontal y "
            "vertical a la vez. Si lo incluyes, se graban los dos lienzos "
            "y se borran las dos grabaciones.")
        self.assertLess(rect_visible(cuadro.txt_detalle).y,
                        cuadro.chk_vertical.GetPosition().y)
        self.assertLess(cuadro.chk_vertical.GetPosition().y,
                        cuadro.nota_vertical.GetPosition().y)
        self.assertLess(cuadro.nota_vertical.GetPosition().y,
                        cuadro.btn_empezar.GetPosition().y)
        self.assertEqual(
            cuadro.nota_vertical.GetLabel(),
            "Si lo incluyes, se graban los dos lienzos y se borran las dos "
            "grabaciones.")
        self.assertTrue(cuadro.btn_empezar.HasFocus())
        self.assertNotIn("se graban", cuadro.texto())

    def test_sin_el_plugin_no_hay_casilla_ni_frase(self):
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoPruebaEquipo(
            None, "Casa", _ajustes(), 48))
        self.assertIsNone(cuadro.chk_vertical)
        self.assertIsNone(cuadro.nota_vertical)
        self.assertNotIn("se graban", cuadro.texto())


class TestDialogoResultadoPrueba(BaseCuadro):

    def test_si_aguanta_tal_cual_lo_dice_y_solo_cierra(self):
        resultado = _resultado(_ajustes())
        cuadro = self._mostrar(
            dialogo_prueba_equipo.DialogoResultadoPrueba(None, resultado))
        self.assertIn("tal como está", cuadro.texto())
        self.assertFalse(hasattr(cuadro, "btn_guardar"))
        self.assertTrue(hasattr(cuadro, "btn_cerrar"))
        self.assertTrue(cuadro.txt_resultado.HasFocus())

    def test_si_aguanta_con_cambios_dice_cuales_y_ofrece_guardar(self):
        resultado = _resultado(replace(_ajustes(), fps=30,
                                       ancho_salida=1280, alto_salida=720))
        cuadro = self._mostrar(
            dialogo_prueba_equipo.DialogoResultadoPrueba(None, resultado))
        self.assertIn("cambios", cuadro.texto())
        self.assertIn("30", cuadro.texto())
        self.assertTrue(hasattr(cuadro, "btn_guardar"))
        self.assertTrue(hasattr(cuadro, "btn_dejar"))
        self.assertFalse(cuadro.guardar())
        self.assertTrue(cuadro.txt_resultado.HasFocus())

    def test_si_queda_una_grabacion_la_nombra(self):
        original = _ajustes()
        paso = prueba_equipo.PasoEquipo(original, 0, 100, 0, 100)
        resultado = prueba_equipo.ResultadoEquipo(
            "Casa", original, original, (paso,), False,
            ("C:/Vídeos/prueba.mkv",))
        cuadro = self._mostrar(
            dialogo_prueba_equipo.DialogoResultadoPrueba(None, resultado))
        self.assertIn("No se pudo eliminar la grabación", cuadro.texto())
        self.assertIn("C:/Vídeos/prueba.mkv", cuadro.texto())

    def test_si_nada_aguanta_lo_dice_con_los_porcentajes_del_ultimo(self):
        original = _ajustes()
        paso = prueba_equipo.PasoEquipo(original, 10, 100, 20, 100)
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoResultadoPrueba(
            None, _resultado(None, (paso,))))
        texto = cuadro.texto()
        self.assertIn("Ningún ajuste aguantó", texto)
        self.assertIn("10 %", texto)
        self.assertIn("20 %", texto)
        self.assertTrue(hasattr(cuadro, "btn_cerrar"))

    def test_escape_cierra_como_el_boton_cerrar(self):
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoResultadoPrueba(
            None, _resultado(_ajustes())))
        with mock.patch.object(cuadro, "EndModal") as fin:
            self._tecla(cuadro, wx.WXK_ESCAPE)
        fin.assert_called_once_with(wx.ID_CANCEL)
        self.assertFalse(cuadro.guardar())

    def test_escape_deja_como_estaba_sin_guardar(self):
        resultado = _resultado(replace(_ajustes(), fps=30,
                                       ancho_salida=1280, alto_salida=720))
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoResultadoPrueba(
            None, resultado))
        with mock.patch.object(cuadro, "EndModal") as fin:
            self._tecla(cuadro, wx.WXK_ESCAPE)
        fin.assert_called_once_with(wx.ID_CANCEL)
        self.assertFalse(cuadro.guardar())

    def test_otra_tecla_no_cierra_y_sigue_su_curso(self):
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoResultadoPrueba(
            None, _resultado(_ajustes())))
        with mock.patch.object(cuadro, "EndModal") as fin:
            evento = self._tecla(cuadro, wx.WXK_DOWN)
        fin.assert_not_called()
        self.assertTrue(evento.GetSkipped())

    def test_el_boton_de_guardar_sigue_guardando(self):
        resultado = _resultado(replace(_ajustes(), fps=30,
                                       ancho_salida=1280, alto_salida=720))
        cuadro = self._mostrar(dialogo_prueba_equipo.DialogoResultadoPrueba(
            None, resultado))
        with mock.patch.object(cuadro, "EndModal") as fin:
            cuadro._al_guardar(None)
        fin.assert_called_once_with(wx.ID_OK)
        self.assertTrue(cuadro.guardar())


class TestCoordinador(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.refrescos = []

    def _panel(self, en_hilo=None, anunciar_texto=None, escribir_texto=None):
        return dialogo_prueba_equipo.PruebaEquipoPanel(
            None, en_hilo or (lambda _funcion, _terminar: None),
            "cliente", lambda: self.refrescos.append(True),
            anunciar_texto or (lambda _texto, error=False: None),
            escribir_texto)

    def test_al_cancelar_lo_deja_escrito_en_la_ventana(self):
        resultado = prueba_equipo.ResultadoEquipo(
            "Casa", _ajustes(), None, (), cancelada=True)
        progreso = mock.Mock()
        self._panel()._terminada(progreso, resultado)
        progreso.terminar.assert_called_once_with(
            "Prueba cancelada. OBS quedó como estaba.", error=False)
        self.assertTrue(self.refrescos)

    def test_un_fallo_despues_de_abrir_la_ventana_queda_escrito(self):
        avisos = []
        escritos = []
        panel = self._panel(
            anunciar_texto=lambda texto, error=False: avisos.append(texto),
            escribir_texto=escritos.append)
        progreso = mock.Mock()
        panel._terminada(progreso, obs_cliente.ObsError("sin OBS"))
        texto = progreso.terminar.call_args.args[0]
        self.assertIn("sin OBS", texto)
        self.assertIn("OBS quedó como estaba", texto)
        self.assertEqual(progreso.terminar.call_args.kwargs["error"], True)
        self.assertEqual(escritos, [texto])
        self.assertEqual(avisos, [])

    def test_preparar_avisa_si_esta_el_plugin_vertical(self):
        panel = self._panel()
        preparacion = mock.Mock()
        with mock.patch.object(
                dialogo_prueba_equipo.prueba_equipo, "preparar",
                return_value=preparacion), \
                mock.patch.object(
                    dialogo_prueba_equipo.lienzo_vertical, "detectar",
                    return_value={"canvasUuid": "x"}):
            self.assertEqual(panel._preparar(), (preparacion, True))
        with mock.patch.object(
                dialogo_prueba_equipo.prueba_equipo, "preparar",
                return_value=preparacion), \
                mock.patch.object(
                    dialogo_prueba_equipo.lienzo_vertical, "detectar",
                    return_value=None):
            self.assertEqual(panel._preparar(), (preparacion, False))

    def _correr_capturando(self, incluir_vertical):
        panel = self._panel()
        capturado = {}

        def en_hilo(funcion, al_terminar=None):
            capturado["funcion"] = funcion

        panel._en_hilo = en_hilo
        with mock.patch.object(
                dialogo_prueba_equipo, "VentanaEspera"), \
                mock.patch.object(
                    dialogo_prueba_equipo.prueba_equipo,
                    "ejecutar") as ejecutar, \
                mock.patch.object(
                    dialogo_prueba_equipo, "prueba_vertical") as vertical:
            vertical.ClienteVertical.return_value = "envuelto"
            panel._correr(mock.Mock(disponibles=()),
                          incluir_vertical=incluir_vertical)
            capturado["funcion"]()
        return ejecutar, vertical

    def test_con_la_casilla_marcada_corre_con_el_cliente_envuelto(self):
        ejecutar, vertical = self._correr_capturando(True)
        vertical.ClienteVertical.assert_called_once_with("cliente")
        self.assertEqual(ejecutar.call_args.args[0], "envuelto")

    def test_con_la_casilla_sin_marcar_corre_con_el_cliente_de_siempre(self):
        ejecutar, vertical = self._correr_capturando(False)
        vertical.ClienteVertical.assert_not_called()
        self.assertEqual(ejecutar.call_args.args[0], "cliente")

    def test_al_guardar_avisa_y_refresca(self):
        resultado = prueba_equipo.ResultadoEquipo(
            "Casa", _ajustes(), replace(_ajustes(), fps=30),
            (prueba_equipo.PasoEquipo(_ajustes(), 0, 100, 0, 100),))

        def en_hilo(funcion, al_terminar):
            al_terminar(funcion())

        with mock.patch.object(
                dialogo_prueba_equipo, "DialogoResultadoPrueba") as cuadro, \
                mock.patch.object(
                    dialogo_prueba_equipo.perfiles_obs,
                    "guardar_ajustes") as guardar, \
                mock.patch.object(dialogo_prueba_equipo, "anunciar") as anunciar:
            cuadro.return_value.guardar.return_value = True
            self._panel(en_hilo)._terminada(mock.Mock(), resultado)
        guardar.assert_called_once_with(
            "cliente", resultado.aguantaron, "Casa")
        anunciar.assert_called_once_with(
            "Ajustes guardados en el perfil Casa.")
        self.assertTrue(self.refrescos)


class TestFalloDelPanel(unittest.TestCase):

    def test_p5_un_fallo_antes_de_abrir_la_ventana_va_por_el_aviso(self):
        recibidos = []
        panel = dialogo_prueba_equipo.PruebaEquipoPanel(
            None, lambda _funcion, _terminar: None, "cliente",
            lambda: None,
            lambda texto, error=False: recibidos.append((texto, error)))
        panel._preparado(obs_cliente.ObsError("sin OBS"))
        self.assertEqual(recibidos[0][1], True)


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
        cuadro = dialogo_prueba_equipo.DialogoPruebaEquipo(
            None, "Casa", _ajustes(), 48)
        self._tamaño(cuadro)
        panel = cuadro.btn_empezar.GetParent()
        self.assertEqual(rect_visible(cuadro.txt_detalle).width,
                         panel.GetClientSize().width - 2 * formulario.MARGEN)
        self._pie(cuadro, cuadro.btn_empezar, cuadro.btn_cancelar)
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(cuadro.btn_empezar.GetBackgroundColour(),
                             tema._T.primary)

    def test_el_resultado_usa_las_medidas_comunes(self):
        resultado = _resultado(replace(_ajustes(), fps=30))
        cuadro = dialogo_prueba_equipo.DialogoResultadoPrueba(None, resultado)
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
            cuadro = dialogo_prueba_equipo.DialogoPruebaEquipo(
                None, "Casa", _ajustes(), 48)
        self.addCleanup(destruir, cuadro)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        self.assertEqual(cuadro.btn_empezar.GetBackgroundColour(),
                         tema._T.primary)

    def test_guardar_en_el_perfil_lleva_el_color_de_la_accion_principal(self):
        resultado = _resultado(replace(_ajustes(), fps=30))
        with mock.patch.object(paleta, "pintar_ventana"):
            cuadro = dialogo_prueba_equipo.DialogoResultadoPrueba(
                None, resultado)
        self.addCleanup(destruir, cuadro)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        self.assertEqual(cuadro.btn_guardar.GetBackgroundColour(),
                         tema._T.primary)


if __name__ == "__main__":
    unittest.main()
