# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pseudotraducción de la página General de Preferencias.

Abre ventanas.
Comprueba que ningún texto visible de la página queda sin pasar por
gettext.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import config
from guyrapu.core import idioma
from guyrapu.ui import gui, gui_preferencias, preferencias_general, tema
from guyrapu.ui import preferencias_transmision
from guyrapu.voice import motores
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo, rect_visible)


class TestGeneralSinTextosSinEnvolver(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias(configuracion or {}, "General")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _pagina(self, dialogo):
        return pagina_por_titulo(dialogo, "General")

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            dialogo = self._dialogo()
            sin_marcar = textos_sin_marcar(self._pagina(dialogo))

        # Los nombres de los idiomas van en su propio idioma y no se
        # traducen: la excepción sale de `NOMBRES_IDIOMA`, no va a mano.
        esperados = [nombre for _valor, nombre in idioma.idiomas_disponibles()
                     if nombre in idioma.NOMBRES_IDIOMA.values()]
        self.assertEqual(sorted(sin_marcar), sorted(esperados))

    def test_los_avisos_en_pantalla_van_antes_que_el_cuadro_de_mensaje(self):
        dialogo = self._dialogo()
        pagina = self._pagina(dialogo)
        casillas = [h for h in pagina.GetChildren()
                    if isinstance(h, gui.wx.CheckBox)]
        self.assertEqual(
            [casilla.GetName() for casilla in casillas[:2]],
            ["Mostrar los avisos en pantalla",
             "Mostrar avisos importantes también en un cuadro de mensaje"])


class TestCanalDeActualizaciones(unittest.TestCase):
    """Cuadro combinado Estable o Beta de la página General.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias(configuracion or {}, "General")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_es_un_cuadro_combinado_con_estable_y_beta(self):
        dialogo = self._dialogo()
        control = dialogo.pagina_general.cho_canal_actualizaciones
        self.assertIsInstance(control, gui.wx.Choice)
        self.assertEqual(control.GetName(), "Canal de actualización")
        self.assertEqual(
            [control.GetString(i) for i in range(control.GetCount())],
            ["Estable", "Beta"])
        self.assertEqual(control.GetSelection(), 0)

    def test_canal_guardado_beta_se_muestra(self):
        (self.ruta / "config.ini").write_text(
            "[actualizaciones]\ncanal = beta\n", encoding="utf-8")
        dialogo = self._dialogo()
        self.assertEqual(dialogo.pagina_general.cho_canal_actualizaciones.GetSelection(), 1)

    def test_guardar_escribe_el_canal_elegido(self):
        dialogo = self._dialogo()
        dialogo.pagina_general.cho_canal_actualizaciones.SetSelection(1)
        with mock.patch.object(gui_preferencias.cfg, "guardar_opciones",
                               return_value=True) as guardar, \
                mock.patch.object(gui_preferencias.cfg,
                                  "guardar_opciones_descarga"), \
                mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        escritos = {(seccion, clave): valor
                    for seccion, clave, valor in guardar.call_args.args[1]}
        self.assertEqual(escritos.get(("actualizaciones", "canal")), "beta")


class _CuadroFalso:
    respuesta = gui.wx.ID_CANCEL
    ultimo = None

    def __init__(self, *args, **kwargs):
        self.estilo = (args[3] if len(args) > 3
                       else kwargs.get("style", 0))
        self.etiquetas = None
        self.destruido = False
        _CuadroFalso.ultimo = self

    def SetOKCancelLabels(self, si, no):
        self.etiquetas = (si, no)

    def ShowModal(self):
        return self.respuesta

    def Destroy(self):
        self.destruido = True


class TestReinicioPorIdioma(unittest.TestCase):
    """Cuadro de reinicio y relanzado de la aplicación.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()

    def test_reiniciar_ahora_es_el_boton_de_fabrica(self):
        _CuadroFalso.respuesta = gui.wx.ID_CANCEL

        with mock.patch.object(preferencias_general.confirmar,
                               "MessageDialog", _CuadroFalso):
            preferencias_general.ofrecer_reinicio(None)
        cuadro = _CuadroFalso.ultimo
        self.assertFalse(cuadro.estilo & gui.wx.CANCEL_DEFAULT)
        self.assertTrue(cuadro.estilo & gui.wx.OK)
        self.assertTrue(cuadro.estilo & gui.wx.ICON_QUESTION)

    def test_mas_tarde_no_programa_el_reinicio(self):
        _CuadroFalso.respuesta = gui.wx.ID_CANCEL
        with mock.patch.object(preferencias_general.confirmar,
                               "MessageDialog", _CuadroFalso), \
                mock.patch.object(preferencias_general.wx, "CallAfter") as llamar:
            self.assertFalse(preferencias_general.ofrecer_reinicio(None))
        llamar.assert_not_called()
        self.assertEqual(_CuadroFalso.ultimo.etiquetas,
                         ("&Reiniciar ahora", "&Más tarde"))
        self.assertTrue(_CuadroFalso.ultimo.destruido)

    def test_reiniciar_ahora_programa_el_reinicio(self):
        _CuadroFalso.respuesta = gui.wx.ID_OK
        padre = object()
        with mock.patch.object(preferencias_general.confirmar,
                               "MessageDialog", _CuadroFalso), \
                mock.patch.object(preferencias_general.wx, "CallAfter") as llamar:
            self.assertTrue(preferencias_general.ofrecer_reinicio(padre))
        llamar.assert_called_once_with(preferencias_general._reiniciar, padre)

    def test_close_devuelve_falso_cuando_el_cierre_se_veta(self):
        marco = gui.wx.Frame(None)
        self.addCleanup(marco.Destroy)

        def vetar(evento):
            evento.Veto()

        marco.Bind(gui.wx.EVT_CLOSE, vetar)
        self.assertFalse(marco.Close())

    def test_reiniciar_lanza_y_cierra(self):
        padre = mock.Mock()
        padre.Close.return_value = True
        proceso = mock.Mock()
        orden = ["App.exe", "--esperar-pid", "9"]
        with mock.patch.object(preferencias_general.instancia, "orden_reabrir",
                               return_value=orden) as armar, \
                mock.patch.object(preferencias_general.subprocess, "Popen",
                                  return_value=proceso) as lanzar:
            preferencias_general._reiniciar(padre)
        armar.assert_called_once_with(os.getpid())
        lanzar.assert_called_once_with(
            orden,
            creationflags=getattr(preferencias_general.subprocess,
                                  "CREATE_NO_WINDOW", 0),
            close_fds=True)
        padre.Close.assert_called_once_with()
        proceso.terminate.assert_not_called()

    def test_cierre_vetado_termina_lo_lanzado(self):
        padre = mock.Mock()
        padre.Close.return_value = False
        proceso = mock.Mock()
        with mock.patch.object(preferencias_general.instancia, "orden_reabrir",
                               return_value=["App.exe"]), \
                mock.patch.object(preferencias_general.subprocess, "Popen",
                                  return_value=proceso):
            preferencias_general._reiniciar(padre)
        proceso.terminate.assert_called_once_with()


def _dialogo_falso(cambiar_idioma):
    class DialogoFalso:
        def __init__(self, parent, config, perezosa=False):
            self._config = config
            self.avisos = []

        def ShowModal(self):
            if cambiar_idioma:
                self._config["idioma"] = "en"
            return gui.wx.ID_OK

        def hubo_cambios(self):
            return True

        def Destroy(self):
            pass

    return DialogoFalso


class TestCuadroSoloSiCambiaElIdioma(unittest.TestCase):
    """`abrir_preferencias` decide el cuadro comparando el idioma.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()

    def test_el_cuadro_aparece_solo_si_cambio_el_idioma(self):
        for cambiar, esperado in ((True, 1), (False, 0)):
            with self.subTest(cambiar=cambiar):
                with mock.patch.object(
                        gui_preferencias, "PreferenciasDialog",
                        _dialogo_falso(cambiar)), \
                        mock.patch.object(
                            gui_preferencias, "ofrecer_reinicio") as ofrecer:
                    gui_preferencias.abrir_preferencias(None, {"idioma": "es"})
                self.assertEqual(ofrecer.call_count, esperado)


class TestDisenoDeLosBotones(unittest.TestCase):
    """Los tres botones de archivo en un renglón, a su ancho natural, y
    Restablecer aparte, debajo y como acción destructiva.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                               encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "General")
        self.addCleanup(destruir, dialogo)
        return dialogo

    @staticmethod
    def _botones(dialogo):
        pagina = dialogo.pagina_general
        return (pagina.btn_abrir_datos, pagina.btn_exportar_prefs,
                pagina.btn_importar_prefs, pagina.btn_restablecer_prefs)

    def test_los_tres_botones_del_archivo_van_en_un_renglon_natural(self):
        dialogo = self._dialogo()
        abrir, exportar, importar, _restablecer = self._botones(dialogo)
        pagina = pagina_por_titulo(dialogo, "General")
        pagina.SetSize((760, 900))
        pagina.Layout()
        fila = abrir.GetContainingSizer()
        for boton in (exportar, importar):
            self.assertIs(boton.GetContainingSizer(), fila)
        self.assertEqual([hijo.GetWindow() for hijo in fila.GetChildren()],
                         [abrir, exportar, importar])
        for boton in (abrir, exportar, importar):
            with self.subTest(boton=boton.GetName()):
                self.assertEqual(boton.GetSize().width,
                                 boton.GetBestSize().width)
                self.assertEqual(boton.GetPosition().y,
                                 abrir.GetPosition().y)

    def test_restablecer_va_sixteen_abajo_y_como_peligro(self):
        dialogo = self._dialogo()
        abrir, exportar, importar, restablecer = self._botones(dialogo)
        pagina = pagina_por_titulo(dialogo, "General")
        pagina.SetSize((760, 900))
        pagina.Layout()
        self.assertIsNot(restablecer.GetContainingSizer(),
                         abrir.GetContainingSizer())
        self.assertEqual(restablecer.GetSize().width,
                         restablecer.GetBestSize().width)
        abajo = max(boton.GetPosition().y + boton.GetSize().height
                    for boton in (abrir, exportar, importar))
        self.assertEqual(restablecer.GetPosition().y - abajo,
                         restablecer.FromDIP(16))
        self.assertEqual(restablecer.GetForegroundColour(), tema._T.red)
        self.assertEqual(restablecer.GetBackgroundColour(), tema._T.btn)

    def test_el_orden_de_tab_conserva_los_cuatro_botones(self):
        dialogo = self._dialogo()
        botones = self._botones(dialogo)
        pagina = pagina_por_titulo(dialogo, "General")
        self.assertEqual(
            [hijo for hijo in pagina.GetChildren()
             if isinstance(hijo, gui.wx.Button)],
            list(botones))


class TestVentanaFinalDeGeneral(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _ventana(self):
        def mostrar(ventana):
            ventana.ShowWithoutActivating()
            ventana.Layout()

            def recorrer(actual):
                sizer = getattr(actual, "GetSizer", None)
                if callable(sizer) and sizer():
                    actual.Layout()
                for hijo in actual.GetChildren():
                    recorrer(hijo)

            for hijo in ventana.GetChildren():
                recorrer(hijo)
            gui.wx.SafeYield()

        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = gui_preferencias.PreferenciasDialog(None, {})
        self.addCleanup(destruir, dialogo)
        mostrar(dialogo)
        indice = next(i for i in range(dialogo.nb.GetPageCount())
                      if dialogo.nb.GetPageText(i) == "General")
        dialogo.nb.SetSelection(indice)
        gui.wx.SafeYield()
        dialogo._libro_perezoso.construir(indice)
        mostrar(dialogo)
        return dialogo

    def test_r3_restablecer_queda_en_rojo_en_la_ventana_final(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                dialogo = self._ventana()
                boton = dialogo.pagina_general.btn_restablecer_prefs
                self.assertEqual(
                    boton.GetForegroundColour(), tema._T.red,
                    (boton.GetForegroundColour(),
                     boton.GetBackgroundColour(),
                     boton.UseForegroundColour(),
                     boton.UseBackgroundColour(),
                     dialogo.GetDefaultItem()))
                self.assertTrue(boton.UseForegroundColour())
                self.assertTrue(boton.UseBackgroundColour())


class TestRitmoDeLaPagina(unittest.TestCase):
    """Rótulos a cuatro píxeles de su control y botones sin estirarse.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "General")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_el_idioma_esta_a_cuatro_pixeles_de_su_rotulo(self):
        dialogo = self._dialogo()
        panel = pagina_por_titulo(dialogo, "General")
        panel.SetSize((760, 900))
        panel.Layout()
        control = dialogo.pagina_general.cho_idioma
        etiqueta = [h for h in panel.GetChildren()
                    if isinstance(h, gui.wx.StaticText)
                    and h.GetLabel() == "Idi&oma:"][0]
        rect = rect_visible(control)
        self.assertGreater(rect.x, etiqueta.GetPosition().x)
        self.assertEqual(
            rect.x - (etiqueta.GetPosition().x
                      + etiqueta.GetSize().width),
            control.FromDIP(16))

    def test_restablecer_preferencias_va_a_su_ancho_natural(self):
        dialogo = self._dialogo()
        panel = pagina_por_titulo(dialogo, "General")
        panel.SetSize((760, 900))
        panel.Layout()
        boton = dialogo.pagina_general.btn_restablecer_prefs
        self.assertEqual(boton.GetSize().width, boton.GetBestSize().width)


if __name__ == "__main__":
    unittest.main()
