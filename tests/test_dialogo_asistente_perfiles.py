# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los cuadros del asistente de perfiles. Abren ventanas con wx."""

import unittest
from unittest import mock

import wx

from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible
from guyrapu.core.idioma import _
from guyrapu.obs import ajustes_perfil, asistente_perfiles
from guyrapu.ui import dialogo_asistente_perfiles as modulo
from guyrapu.ui import formulario, paleta, tema, usos_de_perfiles


def _perfil(nombre, uso):
    return asistente_perfiles.PerfilPreparado(
        nombre, uso, ajustes_perfil.valores_iniciales(uso == "perfil_vertical",
                                                      "x264"))


class TestDialogoAsistentePerfiles(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.dialogo = modulo.DialogoAsistentePerfiles(None)
        self.addCleanup(destruir, self.dialogo)

    def test_las_casillas_nacen_como_se_pide(self):
        self.assertTrue(self.dialogo.casillas["perfil_horizontal"].GetValue())
        self.assertTrue(self.dialogo.casillas["perfil_vertical"].GetValue())
        self.assertFalse(self.dialogo.casillas["perfil_grabar"].GetValue())
        self.assertTrue(self.dialogo.chk_probar.GetValue())

    def test_las_casillas_tienen_su_nombre_accesible_sin_la_letra(self):
        self.assertEqual(
            self.dialogo.casillas["perfil_horizontal"].GetName(),
            "Transmitir en horizontal (YouTube)")
        self.assertEqual(
            self.dialogo.casillas["perfil_vertical"].GetName(),
            "Transmitir en vertical (TikTok)")
        self.assertEqual(self.dialogo.casillas["perfil_grabar"].GetName(),
                         "Grabar")
        self.assertEqual(self.dialogo.chk_probar.GetName(),
                         "Probar cada perfil con el equipo")

    def test_preparar_sin_ningun_uso_lo_dice_y_no_entrega_eleccion(self):
        for casilla in self.dialogo.casillas.values():
            casilla.SetValue(False)
        with mock.patch.object(modulo, "anunciar") as anunciar:
            self.dialogo._al_preparar(None)
        anunciar.assert_called_once_with(_(modulo.SIN_USO))
        self.assertEqual(self.dialogo.usos(), [])

    def test_la_eleccion_devuelve_los_usos_y_la_prueba(self):
        self.dialogo.casillas["perfil_grabar"].SetValue(True)
        self.dialogo.chk_probar.SetValue(False)
        self.assertEqual(
            self.dialogo.eleccion(),
            (["perfil_horizontal", "perfil_vertical", "perfil_grabar"],
             False, False, False))


class TestAsistenteConEleccion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_con_eleccion_no_abre_el_cuadro_y_llega_a_preparar(self):
        capturado = {}

        def preparar_falso(cliente, usos, **opciones):
            capturado["usos"] = usos
            capturado.update(opciones)
            return asistente_perfiles.ResultadoAsistente(())

        panel = modulo.AsistentePerfilesPanel(
            None, _OperacionesQueEjecuta(), lambda: object(), {},
            lambda _resultado: None)
        with mock.patch.object(modulo, "DialogoAsistentePerfiles") as cuadro, \
                mock.patch.object(modulo.asistente_perfiles, "preparar",
                                  preparar_falso), \
                mock.patch.object(modulo, "VentanaEspera", _ProgresoFalso):
            panel.empezar((["perfil_vertical"], False))
        cuadro.assert_not_called()
        self.assertEqual(capturado["usos"], ["perfil_vertical"])
        self.assertIs(capturado["probar"], False)

    def test_con_eleccion_sin_usos_no_abre_ni_corre(self):
        panel = modulo.AsistentePerfilesPanel(
            None, _OperacionesQueEjecuta(), lambda: object(), {},
            lambda _resultado: None)
        with mock.patch.object(modulo, "DialogoAsistentePerfiles") as cuadro, \
                mock.patch.object(modulo.asistente_perfiles, "preparar") as correr:
            panel.empezar(([], True))
        cuadro.assert_not_called()
        correr.assert_not_called()

    def _correr_con_equipo(self, resultado, eventos, eleccion):
        class Operaciones:
            def en_hilo(self, funcion, al_terminar=None):
                valor = funcion()
                if al_terminar is not None:
                    al_terminar(valor)

        class Progreso:
            def __init__(self, _ventana, _titulo, _texto, _parada):
                pass

            def ShowModal(self):
                return wx.ID_OK

            def EndModal(self, _codigo):
                pass

            def Destroy(self):
                eventos.append("destroy")

            def estado(self, _texto):
                pass

            def terminar(self, texto, error=False):
                eventos.append(("terminar", texto, error))

        class Resumen:
            def __init__(self, _padre, _texto):
                pass

            def ShowModal(self):
                eventos.append("resumen")
                return wx.ID_OK

            def Destroy(self):
                pass

        panel = modulo.AsistentePerfilesPanel(
            None, Operaciones(), lambda: object(), {},
            lambda _resultado: None)
        with mock.patch.object(modulo.asistente_perfiles, "preparar",
                               return_value=resultado), \
                mock.patch.object(modulo, "VentanaEspera", Progreso), \
                mock.patch.object(modulo, "DialogoResumenAsistente",
                                  Resumen), \
                mock.patch.object(modulo.agregar_equipo, "empezar") \
                as empezar:
            empezar.side_effect = lambda *args: eventos.append(
                ("equipo", args))
            panel.empezar(eleccion)
        return empezar

    def test_con_equipo_y_perfiles_bien_lo_agrega_tras_cerrar_el_resumen(self):
        eventos = []
        eleccion = usos_de_perfiles.Eleccion(
            ["perfil_vertical"], False, True, True)
        empezar = self._correr_con_equipo(
            asistente_perfiles.ResultadoAsistente(()), eventos, eleccion)
        empezar.assert_called_once_with(None, {}, eleccion)
        self.assertEqual(
            [evento if isinstance(evento, str) else evento[0]
             for evento in eventos],
            ["resumen", "destroy", "equipo"])

    def test_con_equipo_y_fallo_de_perfiles_igual_lo_agrega(self):
        eventos = []
        eleccion = usos_de_perfiles.Eleccion(
            ["perfil_grabar"], True, True, False)
        with mock.patch.object(
                modulo.asistente_perfiles, "preparar",
                side_effect=RuntimeError("sin OBS")):
            # El trabajo devuelve el error; el panel lo deja escrito y sigue.
            class Operaciones:
                def en_hilo(self, funcion, al_terminar=None):
                    al_terminar(funcion())

            class Progreso:
                def __init__(self, _ventana, _titulo, _texto, _parada):
                    pass

                def ShowModal(self):
                    return wx.ID_CANCEL

                def EndModal(self, _codigo):
                    pass

                def Destroy(self):
                    eventos.append("destroy")

                def estado(self, _texto):
                    pass

                def terminar(self, texto, error=False):
                    eventos.append(("terminar", texto, error))

            panel = modulo.AsistentePerfilesPanel(
                None, Operaciones(), lambda: object(), {},
                lambda _resultado: None)
            with mock.patch.object(modulo, "VentanaEspera", Progreso), \
                    mock.patch.object(modulo.agregar_equipo, "empezar") \
                    as empezar:
                empezar.side_effect = lambda *args: eventos.append(
                    ("equipo", args))
                panel.empezar(eleccion)
        empezar.assert_called_once_with(None, {}, eleccion)
        self.assertEqual(
            [evento[0] if isinstance(evento, tuple) else evento
             for evento in eventos],
            ["terminar", "destroy", "equipo"])
        self.assertEqual(eventos[0][1], "sin OBS")

    def test_con_equipo_y_perfiles_cancelados_igual_lo_agrega(self):
        eventos = []
        eleccion = usos_de_perfiles.Eleccion(
            ["perfil_horizontal"], False, False, True)
        empezar = self._correr_con_equipo(
            asistente_perfiles.ResultadoAsistente((), cancelada=True),
            eventos, eleccion)
        empezar.assert_called_once_with(None, {}, eleccion)
        self.assertEqual(eventos[-1][0], "equipo")

    def test_sin_usos_con_equipo_lo_agrega_enseguida(self):
        eventos = []
        eleccion = usos_de_perfiles.Eleccion(
            [], False, True, True)
        panel = modulo.AsistentePerfilesPanel(
            None, _OperacionesQueEjecuta(), lambda: object(), {},
            lambda _resultado: None)
        with mock.patch.object(modulo, "DialogoAsistentePerfiles") as cuadro, \
                mock.patch.object(modulo.asistente_perfiles, "preparar") \
                as correr, \
                mock.patch.object(modulo.agregar_equipo, "empezar") as empezar:
            panel.empezar(eleccion)
        cuadro.assert_not_called()
        correr.assert_not_called()
        empezar.assert_called_once_with(None, {}, eleccion)

    def test_sin_usos_ni_equipo_no_llama_a_agregar(self):
        panel = modulo.AsistentePerfilesPanel(
            None, _OperacionesQueEjecuta(), lambda: object(), {},
            lambda _resultado: None)
        with mock.patch.object(modulo.agregar_equipo, "empezar") as empezar:
            panel.empezar(([], False))
        empezar.assert_not_called()

    def test_sin_eleccion_pregunta_al_cuadro_y_usa_su_eleccion(self):
        class CuadroFalso:
            def __init__(self, padre):
                pass

            def ShowModal(self):
                return wx.ID_OK

            def Destroy(self):
                pass

            def eleccion(self):
                return (["perfil_grabar"], True)

        capturado = {}

        def preparar_falso(cliente, usos, **opciones):
            capturado["usos"] = usos
            capturado.update(opciones)
            return asistente_perfiles.ResultadoAsistente(())

        panel = modulo.AsistentePerfilesPanel(
            None, _OperacionesQueEjecuta(), lambda: object(), {},
            lambda _resultado: None)
        with mock.patch.object(modulo, "DialogoAsistentePerfiles",
                               CuadroFalso), \
                mock.patch.object(modulo.asistente_perfiles, "preparar",
                                  preparar_falso), \
                mock.patch.object(modulo, "VentanaEspera", _ProgresoFalso):
            panel.empezar()
        self.assertEqual(capturado["usos"], ["perfil_grabar"])
        self.assertIs(capturado["probar"], True)


class TestDialogoResumen(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self):
        resultado = asistente_perfiles.ResultadoAsistente((
            _perfil("Guyrapu horizontal", "perfil_horizontal"),
            _perfil("Guyrapu grabación", "perfil_grabar"),
        ))
        texto = "\n".join(asistente_perfiles.lineas_resumen(resultado))
        dialogo = modulo.DialogoResumenAsistente(None, texto)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _tecla(self, dialogo, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = codigo
        dialogo.GetEventHandler().ProcessEvent(evento)
        return evento

    def test_muestra_una_linea_por_perfil_y_recibe_el_foco(self):
        resultado = asistente_perfiles.ResultadoAsistente((
            _perfil("Guyrapu horizontal", "perfil_horizontal"),
            _perfil("Guyrapu grabación", "perfil_grabar"),
        ))
        texto = "\n".join(asistente_perfiles.lineas_resumen(resultado))
        dialogo = modulo.DialogoResumenAsistente(None, texto)
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.txt_resumen.GetValue().count("\n"), 1)
        self.assertIn("Guyrapu horizontal", dialogo.txt_resumen.GetValue())
        self.assertEqual(dialogo.btn_cerrar.GetLabel(), _("&Cerrar"))
        self.assertEqual(dialogo.btn_cerrar.GetName(), "Cerrar")
        self.assertIs(wx.Window.FindFocus(), dialogo.txt_resumen)

    def test_escape_cierra_como_el_boton_cerrar(self):
        dialogo = self._dialogo()
        with mock.patch.object(dialogo, "EndModal") as fin:
            self._tecla(dialogo, wx.WXK_ESCAPE)
        fin.assert_called_once_with(wx.ID_OK)

    def test_otra_tecla_no_cierra_y_sigue_su_curso(self):
        dialogo = self._dialogo()
        with mock.patch.object(dialogo, "EndModal") as fin:
            evento = self._tecla(dialogo, wx.WXK_DOWN)
        fin.assert_not_called()
        self.assertTrue(evento.GetSkipped())

    def test_el_boton_de_cerrar_sigue_cerrando(self):
        dialogo = self._dialogo()
        with mock.patch.object(dialogo, "EndModal") as fin:
            dialogo._cerrar(None)
        fin.assert_called_once_with(wx.ID_OK)


class _OperacionesQueEjecuta:
    """Corre el trabajo en el acto y no avisa el final."""

    def en_hilo(self, funcion, al_terminar=None):
        funcion()


class _ProgresoFalso:
    def __init__(self, _ventana, _titulo, _texto, _parada):
        pass

    def ShowModal(self):
        return wx.ID_OK

    def Destroy(self):
        pass

    def estado(self, _texto):
        pass


class TestAnteriores(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_preparar_recibe_el_perfil_que_tenia_cada_uso(self):
        capturado = {}

        def preparar_falso(cliente, usos, **opciones):
            capturado.update(opciones)
            return asistente_perfiles.ResultadoAsistente(())

        config = {"perfil_horizontal": "YouTube", "perfil_vertical": "TikTok",
                  "perfil_grabar": ""}
        panel = modulo.AsistentePerfilesPanel(
            None, _OperacionesQueEjecuta(), lambda: object(), config,
            lambda _resultado: None)
        with mock.patch.object(modulo.asistente_perfiles, "preparar",
                               preparar_falso), \
                mock.patch.object(modulo, "VentanaEspera",
                                  _ProgresoFalso):
            panel._correr(["perfil_horizontal"], True)
        self.assertEqual(
            capturado["anteriores"],
            {"perfil_horizontal": "YouTube", "perfil_vertical": "TikTok",
             "perfil_grabar": ""})

    def test_un_fallo_despues_de_abrir_la_ventana_queda_escrito(self):
        panel = modulo.AsistentePerfilesPanel(
            None, _OperacionesQueEjecuta(), lambda: object(), {},
            lambda _resultado: None)
        progreso = mock.Mock()
        panel._terminado(progreso, RuntimeError("sin OBS"))
        progreso.terminar.assert_called_once_with("sin OBS", error=True)

    def test_una_cancelacion_queda_escrita_en_la_ventana(self):
        resultado = asistente_perfiles.ResultadoAsistente((), cancelada=True)
        progreso = mock.Mock()
        with mock.patch.object(modulo, "anunciar") as anunciar:
            modulo.AsistentePerfilesPanel(
                None, _OperacionesQueEjecuta(), lambda: object(), {},
                lambda _resultado: None)._terminado(progreso, resultado)
        progreso.terminar.assert_called_once_with(
            _(modulo.MENSAJE_CANCELADO), error=False)
        anunciar.assert_not_called()


class TestGeometria(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _tamaño(self, cuadro):
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        ancho, alto = cuadro.GetClientSize()
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO,
                                f"tamaño {ancho} x {alto}")
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO,
                             f"tamaño {ancho} x {alto}")

    def test_el_asistente_usa_las_medidas_comunes(self):
        cuadro = modulo.DialogoAsistentePerfiles(None)
        self._tamaño(cuadro)
        self.assertEqual(cuadro.btn_preparar.GetSize().width,
                         cuadro.btn_cancelar.GetSize().width)
        self.assertEqual(cuadro.btn_cancelar.GetPosition().x - (
            cuadro.btn_preparar.GetPosition().x
            + cuadro.btn_preparar.GetSize().width),
            formulario.ENTRE_BOTONES)
        panel = cuadro.btn_preparar.GetParent()
        self.assertEqual(panel.GetClientSize().width - (
            cuadro.btn_cancelar.GetPosition().x
            + cuadro.btn_cancelar.GetSize().width), formulario.MARGEN)
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(cuadro.btn_preparar.GetBackgroundColour(),
                             tema._T.primary)

    def test_preparar_lleva_el_color_de_la_accion_principal(self):
        with mock.patch.object(paleta, "pintar_ventana"):
            cuadro = modulo.DialogoAsistentePerfiles(None)
        self.addCleanup(destruir, cuadro)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        self.assertEqual(cuadro.btn_preparar.GetBackgroundColour(),
                         tema._T.primary)

    def test_el_resumen_usa_las_medidas_comunes(self):
        cuadro = self._resumen()
        self._tamaño(cuadro)
        panel = cuadro.btn_cerrar.GetParent()
        self.assertEqual(panel.GetClientSize().width - (
            cuadro.btn_cerrar.GetPosition().x
            + cuadro.btn_cerrar.GetSize().width), formulario.MARGEN)
        self.assertGreater(cuadro.btn_cerrar.GetPosition().y,
                           rect_visible(cuadro.txt_resumen).y)
        self.assertEqual(rect_visible(cuadro.txt_resumen).width,
                         panel.GetClientSize().width - 2 * formulario.MARGEN)

    def _resumen(self):
        resultado = asistente_perfiles.ResultadoAsistente((
            _perfil("Guyrapu horizontal", "perfil_horizontal"),))
        texto = "\n".join(asistente_perfiles.lineas_resumen(resultado))
        return modulo.DialogoResumenAsistente(None, texto)


if __name__ == "__main__":
    unittest.main()
