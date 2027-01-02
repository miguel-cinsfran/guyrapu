# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página TikTok de Preferencias: estados, botones, inicio y cierre de sesión.

Abren ventanas. Lo que habla con Edge va con dobles de `tiktok_sesion`: ninguna
prueba abre el navegador ni una ventana de TikTok.
"""

import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

import wx

from guyrapu.capture import redaccion, tiktok_sesion, tiktok_textos
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.ui import preferencias_tiktok, sesion_tiktok
from guyrapu.ui.tema import _T
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir
from tests.dobles import EsperaFalsa, HiloInmediato

INTRO = ("Con la sesión iniciada puedes escribir en el chat de los directos "
         "de TikTok. Se inicia una vez, en una ventana de Microsoft Edge que "
         "usa solo Guyrapu.")
TITULO_ESPERA = "Iniciar sesión en TikTok"
TEXTO_ESPERA = ("Inicia sesión en la ventana de Edge y ciérrala cuando "
                "termines.")
SIN_SESION = ("No se inició sesión en TikTok. Vuelve a intentarlo y cierra "
              "la ventana de Edge después de entrar en tu cuenta.")
CONFIRMAR = ("¿Cerrar la sesión de TikTok en Guyrapu? Para volver a escribir "
             "en el chat, tendrás que iniciar sesión otra vez.")


class HiloGuardado(HiloInmediato):
    creado = None

    def __init__(self, target, nombre, **kwargs):
        super().__init__(target, nombre, **kwargs)
        HiloGuardado.creado = self

    def start(self):
        pass


class _PaginaTikTok(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self.sesion = {"hay": False, "usuario": ""}
        for nombre, valor in (
                ("hay_sesion", lambda: self.sesion["hay"]),
                ("usuario", lambda: self.sesion["usuario"])):
            parche = mock.patch.object(
                tiktok_sesion, nombre, side_effect=valor)
            parche.start()
            self.addCleanup(parche.stop)
        EsperaFalsa.instancias = []
        HiloGuardado.creado = None

    def _pagina(self, hay=False, usuario=""):
        self.sesion.update(hay=hay, usuario=usuario)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = preferencias_tiktok.PaginaTikTok(marco)
        self.panel = pagina.construir(marco)
        return pagina, marco

    @staticmethod
    def _disparar(boton):
        boton.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))

    def _iniciar_con(self, usuario):
        def iniciar(_parada):
            self.sesion["hay"] = True
            self.sesion["usuario"] = usuario
            return True
        return iniciar

    @contextmanager
    def _iniciar(self, pagina, iniciar):
        with mock.patch.object(
                sesion_tiktok, "VentanaEspera", EsperaFalsa), \
                mock.patch.object(
                    sesion_tiktok.diagnostico, "crear_hilo",
                    HiloInmediato), \
                mock.patch.object(
                    sesion_tiktok.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(
                    tiktok_sesion, "iniciar", side_effect=iniciar) as llamar, \
                mock.patch.object(sesion_tiktok, "anunciar") as anunciar:
            self._disparar(pagina.btn_login)
            yield llamar, anunciar


class TestEstados(_PaginaTikTok):

    def test_sin_sesion_dice_el_estado_y_el_motivo_de_cerrar(self):
        pagina, _ = self._pagina(hay=False)
        self.assertEqual(pagina.lbl_estado.GetLabel(), "Sin sesión.")
        self.assertEqual(pagina.btn_login.GetLabel(), "&Iniciar sesión")
        self.assertEqual(pagina.btn_login.GetName(), "Iniciar sesión")
        self.assertTrue(pagina.btn_login.IsShown())
        self.assertFalse(pagina.btn_logout.IsShown())
        self.assertEqual(
            pagina.btn_logout.GetLabel(),
            redaccion.etiqueta_con_motivo(
                "Cerrar s&esión", "No hay sesión iniciada"))
        self.assertEqual(
            pagina.btn_logout.GetName(),
            "Cerrar sesión (no hay sesión iniciada)")

    def test_con_sesion_dice_el_estado_con_la_cuenta_y_el_motivo_de_iniciar(
            self):
        pagina, _ = self._pagina(hay=True, usuario="cuenta_uno")
        self.assertEqual(
            pagina.lbl_estado.GetLabel(),
            "Sesión iniciada con la cuenta cuenta_uno.")
        self.assertEqual(
            pagina.btn_login.GetLabel(),
            redaccion.etiqueta_con_motivo(
                "&Iniciar sesión", "Ya hay una sesión iniciada"))
        self.assertEqual(
            pagina.btn_login.GetName(),
            "Iniciar sesión (ya hay una sesión iniciada)")
        self.assertFalse(pagina.btn_login.IsShown())
        self.assertTrue(pagina.btn_logout.IsShown())
        self.assertEqual(pagina.btn_logout.GetLabel(), "Cerrar s&esión")
        self.assertEqual(pagina.btn_logout.GetName(), "Cerrar sesión")

    def test_con_sesion_sin_usuario_solo_dice_sesion_iniciada(self):
        pagina, _ = self._pagina(hay=True, usuario="")
        self.assertEqual(
            pagina.lbl_estado.GetLabel(), "Sesión iniciada.")
        self.assertEqual(
            pagina.btn_login.GetLabel(),
            redaccion.etiqueta_con_motivo(
                "&Iniciar sesión", "Ya hay una sesión iniciada"))
        self.assertEqual(pagina.btn_logout.GetLabel(), "Cerrar s&esión")
        self.assertFalse(pagina.btn_login.IsShown())
        self.assertTrue(pagina.btn_logout.IsShown())

    def test_p7_el_estado_va_encima_del_boton_visible_en_la_tarjeta(
            self):
        for hay, visible, oculto in (
                (False, "btn_login", "btn_logout"),
                (True, "btn_logout", "btn_login")):
            with self.subTest(hay=hay):
                pagina, marco = self._pagina(hay=hay)
                self.panel.SetSize((760, 600))
                self.panel.Layout()
                estado = self.panel._filas_ajuste.filas
                fila = next(f for f in estado
                            if pagina.lbl_estado in f.windows)
                self.assertTrue(fila.dentro)
                self.assertIsNotNone(fila.grupo)
                self.assertIn(pagina.btn_login, fila.control_windows)
                self.assertIn(pagina.btn_logout, fila.control_windows)
                boton = getattr(pagina, visible)
                self.assertTrue(boton.IsShown())
                self.assertFalse(getattr(pagina, oculto).IsShown())
                rect_estado = pagina.lbl_estado.GetRect()
                rect_boton = boton.GetRect()
                self.assertEqual(rect_estado.x, rect_boton.x)
                self.assertLessEqual(rect_estado.y + rect_estado.height,
                                     rect_boton.y)

    def test_p7_seccion_cuenta_lleva_el_estado_y_el_boton(self):
        from guyrapu.ui import formulario
        pagina, _ = self._pagina()
        titulos = [h.GetLabel() for h in self.panel.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and formulario.es_titulo_de_seccion(h)]
        self.assertEqual(titulos, ["Cuenta"])
        fila = next(f for f in self.panel._filas_ajuste.filas
                    if pagina.lbl_estado in f.windows)
        self.assertEqual(fila.grupo.filas, [fila])

    def test_p7_el_tab_solo_lleva_el_boton_que_se_ve(self):
        for hay, visible in ((False, "btn_login"), (True, "btn_logout")):
            with self.subTest(hay=hay):
                pagina, _ = self._pagina(hay=hay)
                mostrados = [h for h in self.panel.GetChildren()
                             if isinstance(h, wx.Control) and h.IsShown()
                             and h.AcceptsFocusFromKeyboard()]
                self.assertEqual(mostrados, [getattr(pagina, visible)])

    def test_p7_cambiar_de_sesion_pasa_el_foco_al_boton_que_queda(self):
        pagina, marco = self._pagina(hay=False)
        marco.SetClientSize((600, 400))
        self.panel.SetSize((600, 400))
        marco.Show()
        wx.Yield()
        pagina.btn_login.SetFocus()
        wx.Yield()
        self.sesion.update(hay=True, usuario="cuenta_uno")
        pagina._refrescar_estado()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), pagina.btn_logout)
        self.sesion.update(hay=False, usuario="")
        pagina._refrescar_estado()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), pagina.btn_login)

    def test_p8_la_introduccion_va_dentro_de_la_tarjeta_bajo_el_boton(
            self):
        from guyrapu.voice import motores
        from tests.ventanas_prueba import (armar_preferencias, destruir,
                                           pagina_por_titulo)
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = armar_preferencias({}, "TikTok")
        self.addCleanup(destruir, dialogo)
        panel = pagina_por_titulo(dialogo, "TikTok")
        panel.SetSize((760, 900))
        panel.Layout()
        titulo = next(h for h in panel.GetChildren()
                      if isinstance(h, wx.StaticText)
                      and getattr(h, "_titulo_pagina", False))
        intro = panel.FindWindowByName("IntroTikTok")
        self.assertIsNotNone(intro)
        seccion = next(h for h in panel.GetChildren()
                       if isinstance(h, wx.StaticText)
                       and h.GetLabel() == "Cuenta")
        self.assertLess(
            titulo.GetPosition().y + titulo.GetSize().height,
            seccion.GetPosition().y)
        self.assertLess(
            seccion.GetPosition().y,
            intro.GetPosition().y)

    def test_introduccion_estado_y_botones_en_orden(self):
        pagina, _ = self._pagina()
        hijos = list(self.panel.GetChildren())
        intro = [h for h in hijos if isinstance(h, wx.StaticText)
                 and " ".join(h.GetLabel().split()) == INTRO]
        self.assertEqual(len(intro), 1)
        self.assertEqual(intro[0].GetForegroundColour(), _T.dim)
        self.assertLess(hijos.index(pagina.lbl_estado),
                        hijos.index(intro[0]))
        self.assertLess(hijos.index(pagina.lbl_estado),
                        hijos.index(pagina.btn_login))
        self.assertLess(hijos.index(pagina.btn_login),
                        hijos.index(pagina.btn_logout))
        self.assertEqual(pagina.btn_login.GetParent(), self.panel)
        self.assertEqual(pagina.btn_logout.GetParent(), self.panel)


class TestBotones(_PaginaTikTok):

    def test_ambos_siguen_habilitados_en_todos_los_estados(self):
        for hay, usuario in ((False, ""), (True, ""), (True, "cuenta")):
            with self.subTest(hay=hay, usuario=usuario):
                pagina, _ = self._pagina(hay=hay, usuario=usuario)
                self.assertTrue(pagina.btn_login.IsEnabled())
                self.assertTrue(pagina.btn_logout.IsEnabled())

    def test_con_sesion_iniciar_anuncia_el_motivo_y_no_hace_nada(self):
        pagina, _ = self._pagina(hay=True, usuario="cuenta_uno")
        with mock.patch.object(
                sesion_tiktok, "VentanaEspera") as espera, \
                mock.patch.object(
                    sesion_tiktok.diagnostico, "crear_hilo") as crear, \
                mock.patch.object(sesion_tiktok, "anunciar") as anunciar:
            self._disparar(pagina.btn_login)
        anunciar.assert_called_once_with("Ya hay una sesión iniciada.")
        espera.assert_not_called()
        crear.assert_not_called()

    def test_sin_sesion_cerrar_anuncia_el_motivo_y_no_pregunta(self):
        pagina, _ = self._pagina(hay=False)
        with mock.patch.object(
                preferencias_tiktok.confirmar, "preguntar") as preguntar, \
                mock.patch.object(tiktok_sesion, "cerrar") as cerrar, \
                mock.patch.object(
                    preferencias_tiktok.diagnostico, "crear_hilo") as crear, \
                mock.patch.object(preferencias_tiktok, "anunciar") as anunciar:
            self._disparar(pagina.btn_logout)
        anunciar.assert_called_once_with("No hay sesión iniciada.")
        preguntar.assert_not_called()
        cerrar.assert_not_called()
        crear.assert_not_called()


class TestIniciarSesion(_PaginaTikTok):

    def test_abre_la_espera_comun_con_su_titulo_texto_y_parada(self):
        pagina, _ = self._pagina()
        with self._iniciar(pagina, self._iniciar_con("cuenta_uno")) as (
                llamar, _anunciar):
            pass
        espera = EsperaFalsa.instancias[0]
        self.assertIs(espera.padre, pagina._ventana)
        self.assertEqual(espera.titulo, TITULO_ESPERA)
        self.assertEqual(espera.texto, TEXTO_ESPERA)
        self.assertIsInstance(espera.parada, threading.Event)
        self.assertIs(llamar.call_args.args[0], espera.parada)
        self.assertTrue(espera.destruida)

    def test_iniciar_con_cuenta_escribe_el_resultado_y_actualiza_la_pagina(
            self):
        pagina, _ = self._pagina()
        with self._iniciar(pagina, self._iniciar_con("cuenta_uno")):
            pass
        self.assertEqual(
            EsperaFalsa.instancias[0].terminado,
            ("Sesión iniciada con la cuenta cuenta_uno.", False))
        self.assertEqual(
            pagina.lbl_estado.GetLabel(),
            "Sesión iniciada con la cuenta cuenta_uno.")
        self.assertEqual(pagina.btn_logout.GetLabel(), "Cerrar s&esión")

    def test_iniciar_sin_cuenta_escribe_el_resultado_sin_usuario(self):
        pagina, _ = self._pagina()
        with self._iniciar(pagina, self._iniciar_con("")):
            pass
        self.assertEqual(
            EsperaFalsa.instancias[0].terminado, ("Sesión iniciada.", False))
        self.assertEqual(
            pagina.lbl_estado.GetLabel(), "Sesión iniciada.")

    def test_sin_sesion_al_cerrar_edge_es_un_error(self):
        pagina, _ = self._pagina()
        with self._iniciar(pagina, lambda _parada: False):
            pass
        self.assertEqual(
            EsperaFalsa.instancias[0].terminado, (SIN_SESION, True))
        self.assertEqual(
            pagina.lbl_estado.GetLabel(), "Sin sesión.")

    def test_cada_fallo_de_iniciar_dice_que_paso_y_que_hacer(self):
        for motivo in (Motivo.SIN_EDGE, Motivo.PERFIL_EN_USO,
                       Motivo.PAGINA_NO_CARGO):
            with self.subTest(motivo=motivo):
                EsperaFalsa.instancias = []
                pagina, _ = self._pagina()

                def iniciar(_parada, motivo=motivo):
                    raise ErrorEscritura(motivo)

                with self._iniciar(pagina, iniciar):
                    pass
                esperado = tiktok_textos.texto(
                    ErrorEscritura(motivo))
                self.assertEqual(
                    EsperaFalsa.instancias[0].terminado, (esperado, True))

    def test_un_error_desconocido_al_iniciar_tambien_se_explica(self):
        pagina, _ = self._pagina()

        def iniciar(_parada):
            raise RuntimeError("KeyError: algo")

        with self._iniciar(pagina, iniciar):
            pass
        esperado = tiktok_textos.texto(RuntimeError("KeyError: algo"))
        self.assertEqual(
            EsperaFalsa.instancias[0].terminado, (esperado, True))

    def test_cancelar_cierra_la_espera_sin_error_y_no_cierra_edge(self):
        pagina, _ = self._pagina()
        with mock.patch.object(tiktok_sesion, "cerrar") as cerrar:
            def iniciar(parada):
                parada.set()
                return False

            with self._iniciar(pagina, iniciar) as (_llamar, anunciar):
                pass
        espera = EsperaFalsa.instancias[0]
        self.assertIsNone(espera.terminado)
        self.assertEqual(espera.end_modal, wx.ID_CANCEL)
        self.assertTrue(espera.destruida)
        cerrar.assert_not_called()
        anunciar.assert_not_called()
        self.assertEqual(
            pagina.lbl_estado.GetLabel(), "Sin sesión.")

    def test_al_cerrar_la_espera_el_foco_queda_en_cerrar_sesion(self):
        pagina, marco = self._pagina()
        marco.SetClientSize((600, 400))
        self.panel.SetSize((600, 400))
        marco.Show()
        wx.Yield()
        with self._iniciar(pagina, self._iniciar_con("cuenta_uno")):
            pass
        self.assertIs(wx.Window.FindFocus(), pagina.btn_logout)


class TestCerrarSesion(_PaginaTikTok):

    def test_con_no_no_borra_ni_pregunta_de_mas(self):
        pagina, _ = self._pagina(hay=True, usuario="cuenta_uno")
        with mock.patch.object(
                preferencias_tiktok, "confirmar") as confirmaciones, \
                mock.patch.object(tiktok_sesion, "cerrar") as cerrar, \
                mock.patch.object(
                    preferencias_tiktok.diagnostico, "crear_hilo") as crear, \
                mock.patch.object(preferencias_tiktok, "avisar") as avisar:
            confirmaciones.preguntar.return_value = False
            self._disparar(pagina.btn_logout)
        confirmaciones.preguntar.assert_called_once()
        argumentos = confirmaciones.preguntar.call_args
        self.assertIs(argumentos.args[0], pagina._ventana)
        self.assertEqual(argumentos.args[1], CONFIRMAR)
        self.assertEqual(argumentos.args[2], "Cerrar sesión de TikTok")
        self.assertEqual(argumentos.args[3], "Cerrar s&esión")
        self.assertEqual(argumentos.args[4], "&Cancelar")
        self.assertIs(argumentos.kwargs["predeterminado_si"], False)
        cerrar.assert_not_called()
        crear.assert_not_called()
        avisar.assert_not_called()
        self.assertEqual(
            pagina.lbl_estado.GetLabel(),
            "Sesión iniciada con la cuenta cuenta_uno.")

    def test_con_si_borra_una_vez_actualiza_el_estado_y_avisa(self):
        pagina, _ = self._pagina(hay=True, usuario="cuenta_uno")

        def cerrar():
            self.sesion.update(hay=False, usuario="")

        with mock.patch.object(
                preferencias_tiktok.confirmar, "preguntar",
                return_value=True), \
                mock.patch.object(
                    tiktok_sesion, "cerrar", side_effect=cerrar) as borrar, \
                mock.patch.object(
                    preferencias_tiktok.diagnostico, "crear_hilo",
                    HiloInmediato), \
                mock.patch.object(
                    preferencias_tiktok.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(preferencias_tiktok, "avisar") as avisar, \
                mock.patch.object(preferencias_tiktok, "anunciar") as anunciar:
            self._disparar(pagina.btn_logout)
        borrar.assert_called_once_with()
        avisar.assert_called_once_with("Sesión cerrada.", "desconectado")
        anunciar.assert_not_called()
        self.assertEqual(
            pagina.lbl_estado.GetLabel(), "Sin sesión.")
        self.assertEqual(
            pagina.btn_logout.GetLabel(),
            redaccion.etiqueta_con_motivo(
                "Cerrar s&esión", "No hay sesión iniciada"))
        self.assertEqual(pagina.btn_login.GetLabel(), "&Iniciar sesión")

    def test_fallo_al_cerrar_dice_que_paso_y_que_hacer(self):
        pagina, _ = self._pagina(hay=True, usuario="cuenta_uno")
        error = ErrorEscritura(Motivo.PERFIL_EN_USO)

        def cerrar():
            raise error

        with mock.patch.object(
                preferencias_tiktok.confirmar, "preguntar",
                return_value=True), \
                mock.patch.object(tiktok_sesion, "cerrar", side_effect=cerrar), \
                mock.patch.object(
                    preferencias_tiktok.diagnostico, "crear_hilo",
                    HiloInmediato), \
                mock.patch.object(
                    preferencias_tiktok.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(preferencias_tiktok, "avisar") as avisar:
            self._disparar(pagina.btn_logout)
        avisar.assert_called_once_with(
            tiktok_textos.texto(error), "error", error=True)
        self.assertEqual(
            pagina.lbl_estado.GetLabel(),
            "Sesión iniciada con la cuenta cuenta_uno.")

    def test_al_cerrar_sesion_el_foco_queda_en_iniciar_sesion(self):
        pagina, marco = self._pagina(hay=True, usuario="cuenta_uno")
        marco.SetClientSize((600, 400))
        self.panel.SetSize((600, 400))
        marco.Show()
        wx.Yield()

        def cerrar():
            self.sesion.update(hay=False, usuario="")

        with mock.patch.object(
                preferencias_tiktok.confirmar, "preguntar",
                return_value=True), \
                mock.patch.object(tiktok_sesion, "cerrar", side_effect=cerrar), \
                mock.patch.object(
                    preferencias_tiktok.diagnostico, "crear_hilo",
                    HiloInmediato), \
                mock.patch.object(
                    preferencias_tiktok.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(preferencias_tiktok, "avisar"):
            self._disparar(pagina.btn_logout)
        self.assertIs(wx.Window.FindFocus(), pagina.btn_login)


class TestCierreDuranteLaEspera(_PaginaTikTok):

    def test_cerrar_el_cuadro_mientras_trabaja_no_deja_error_ni_control_muerto(
            self):
        pagina, marco = self._pagina()
        with mock.patch.object(
                sesion_tiktok, "VentanaEspera", EsperaFalsa), \
                mock.patch.object(
                    sesion_tiktok.diagnostico, "crear_hilo",
                    HiloGuardado), \
                mock.patch.object(
                    sesion_tiktok.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(
                    tiktok_sesion, "iniciar", return_value=True), \
                mock.patch.object(sesion_tiktok, "anunciar") as anunciar, \
                mock.patch.object(preferencias_tiktok, "avisar") as avisar:
            self._disparar(pagina.btn_login)
            espera = EsperaFalsa.instancias[0]
            destruir(marco)
            self.assertTrue(espera.parada.is_set())
            HiloGuardado.creado.target()
        self.assertIsNone(espera.terminado)
        self.assertIsNone(espera.end_modal)
        anunciar.assert_not_called()
        avisar.assert_not_called()


class TestCuentaConExplicacion(_PaginaTikTok):

    def test_p6_sesion_tiene_el_estado_a_la_derecha_y_la_explicacion_bajo_el_boton(self):
        pagina, marco = self._pagina(hay=False)
        marco.SetClientSize((700, 600))
        self.panel.SetSize((700, 600))
        marco.Show()
        wx.Yield()
        rotulo = next(h for h in self.panel.GetChildren()
                      if isinstance(h, wx.StaticText)
                      and h.GetLabel() == "Sesión:")
        intro = self.panel.FindWindowByName("IntroTikTok")
        estado, boton = pagina.lbl_estado, pagina.btn_login
        self.assertGreater(estado.GetPosition().x,
                           rotulo.GetPosition().x + rotulo.GetSize().width)
        self.assertGreaterEqual(boton.GetPosition().y,
                                estado.GetPosition().y + estado.GetSize().height)
        self.assertGreaterEqual(intro.GetPosition().y,
                                boton.GetPosition().y + boton.GetSize().height)



if __name__ == "__main__":
    unittest.main()
