# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso Cuentas del Asistente de configuración inicial, con ventanas reales.

Abre ventanas. Ninguna prueba abre el navegador, Edge ni la red, ni lee las
sesiones de la PC: las sesiones van con dobles.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import redaccion, tiktok_sesion, tiktok_textos
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.core import config, primera_vez
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import (gui_aplicar_preferencias, preparar_cuentas,
                        preparar_uso, preparar_ventana, sesion_tiktok,
                        sesion_youtube)
from guyrapu.voice import motores
from guyrapu.youtube import credenciales
from tests.rutas_temporales import redirigir_rutas
from tests.test_preparar_paso import hasta_paso
from tests.ventanas_prueba import app_de_prueba, destruir
from tests.dobles import EsperaFalsa, HiloInmediato

VOCES = ["Voz de prueba", "Otra voz"]
TOKEN = '{"refresh_token": "x"}'
TITULO_ESPERA = "Iniciar sesión en TikTok"
TEXTO_ESPERA = ("Inicia sesión en la ventana de Edge y ciérrala cuando "
                "termines.")
SIN_SESION_TIKTOK = ("No se inició sesión en TikTok. Vuelve a intentarlo y "
                     "cierra la ventana de Edge después de entrar en tu "
                     "cuenta.")
BASE_YOUTUBE = "Iniciar sesión en &YouTube"
BASE_TIKTOK = "Iniciar sesión en Ti&kTok"


class HiloGuardado(HiloInmediato):
    creado = None

    def __init__(self, target, nombre, **kwargs):
        super().__init__(target, nombre, **kwargs)
        HiloGuardado.creado = self

    def start(self):
        pass


class TestPrepararCuentas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        ruta = self.carpeta / "config.ini"
        ruta.write_text(ruta.read_text(encoding="utf-8").replace(
            "asistente_camino =", "asistente_camino = paso", 1),
            encoding="utf-8")
        self.frame = SimpleNamespace(_config=None, txt_url=mock.Mock())
        self.frame._config = config.cargar_configuracion()
        self.sesion = {"youtube": False, "tiktok": False, "usuario": ""}
        self._parches = [
            mock.patch.object(preparar_ventana, "anunciar"),
            mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"),
            mock.patch.object(motores, "listar_voces",
                              return_value=list(VOCES)),
            mock.patch.object(
                preparar_uso.obs_lanzador, "ruta_obs", return_value=""),
            mock.patch.object(
                clientes_equipo, "presentes", return_value=[]),
            mock.patch.object(
                credenciales, "hay_sesion",
                side_effect=lambda: self.sesion["youtube"]),
            mock.patch.object(
                tiktok_sesion, "hay_sesion",
                side_effect=lambda: self.sesion["tiktok"]),
            mock.patch.object(
                tiktok_sesion, "usuario",
                side_effect=lambda: self.sesion["usuario"]),
        ]
        activos = []
        for parche in self._parches:
            activos.append(parche.start())
            self.addCleanup(parche.stop)
        self.anunciar = activos[0]
        EsperaFalsa.instancias = []

    def _ventana(self):
        ventana = preparar_ventana.VentanaPreparar(None, self.frame)
        self.addCleanup(destruir, ventana)
        ventana.Show()
        wx.Yield()
        return ventana

    @staticmethod
    def _click(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _siguiente(self, ventana):
        self._click(ventana.btn_siguiente)
        return ventana

    def _en_cuentas(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        return ventana, ventana.pasos[ventana._indice]

    def _en_cuentas_transmitiendo(self):
        ventana = self._ventana()
        uso = ventana.pasos[ventana._indice]
        uso.rad_uso.SetSelection(1)
        uso.rad_camino.SetSelection(0)
        self._siguiente(ventana)
        return ventana, ventana.pasos[ventana._indice]

    def _al_final(self, ventana):
        return hasta_paso(ventana, "final", self._click)

    @contextlib.contextmanager
    def _parchear(self, parches):
        with contextlib.ExitStack() as pila:
            activos = [pila.enter_context(parche) for parche in parches]
            yield activos

    def test_p1_cuentas_va_entre_uso_y_voz_y_enfoca_youtube_antes_de_anunciar(
            self):
        ventana = self._ventana()
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura",
                          "descripciones", "aspecto", "final"])
        vistos = []
        self.anunciar.side_effect = (
            lambda texto: vistos.append((texto, wx.Window.FindFocus())))
        self._siguiente(ventana)
        paso = ventana.pasos[ventana._indice]
        self.assertEqual(paso.id, "cuentas")
        self.assertIsInstance(paso, preparar_cuentas.PasoCuentas)
        self.assertEqual(paso.nombre, "Cuentas")
        self.assertEqual(paso.titulo, "Inicia sesión en tus cuentas")
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 7, Cuentas. Asistente de configuración inicial")
        texto, foco = vistos[-1]
        self.assertEqual(
            texto,
            "Paso 2 de 7. Inicia sesión en tus cuentas. Sirve para escribir "
            "y moderar en el chat. Para escuchar un directo no hace falta.")
        self.assertIs(foco, paso.btn_youtube)

    def test_p3_la_frase_dice_para_que_sirve_y_que_no_hace_falta(self):
        ventana, paso = self._en_cuentas()
        self.assertEqual(
            paso.frase,
            "Sirve para escribir y moderar en el chat. Para escuchar un "
            "directo no hace falta.")
        self.assertEqual(
            " ".join(ventana.lbl_frase.GetLabel().split()), paso.frase)

    def test_p2_estado_y_boton_por_servicio_con_nombre_que_dice_el_estado(
            self):
        _ventana, paso = self._en_cuentas()
        self.assertEqual(paso.lbl_youtube.GetLabel(), "YouTube: sin sesión.")
        self.assertEqual(paso.lbl_tiktok.GetLabel(), "TikTok: sin sesión.")
        self.assertEqual(paso.btn_youtube.GetLabel(), BASE_YOUTUBE)
        self.assertEqual(paso.btn_tiktok.GetLabel(), BASE_TIKTOK)
        self.assertEqual(paso.btn_youtube.GetName(),
                         "Iniciar sesión en YouTube, sin sesión")
        self.assertEqual(paso.btn_tiktok.GetName(),
                         "Iniciar sesión en TikTok, sin sesión")
        self.assertTrue(paso.btn_youtube.IsEnabled())
        self.assertTrue(paso.btn_tiktok.IsEnabled())
        hijos = list(paso.panel.GetChildren())
        self.assertLess(hijos.index(paso.lbl_youtube),
                        hijos.index(paso.btn_youtube))
        self.assertLess(hijos.index(paso.btn_youtube),
                        hijos.index(paso.lbl_tiktok))
        self.assertLess(hijos.index(paso.lbl_tiktok),
                        hijos.index(paso.btn_tiktok))

        self.sesion.update(youtube=True, tiktok=True, usuario="cuenta_uno")
        paso.refrescar()
        self.assertEqual(paso.lbl_youtube.GetLabel(),
                         "YouTube: sesión iniciada.")
        self.assertEqual(
            " ".join(paso.lbl_tiktok.GetLabel().split()),
            "TikTok: sesión iniciada con la cuenta cuenta_uno.")
        self.assertEqual(
            paso.btn_youtube.GetLabel(),
            redaccion.etiqueta_con_motivo(
                BASE_YOUTUBE, "Ya hay una sesión iniciada"))
        self.assertEqual(
            paso.btn_tiktok.GetLabel(),
            redaccion.etiqueta_con_motivo(
                BASE_TIKTOK, "Ya hay una sesión iniciada"))
        self.assertEqual(
            paso.btn_youtube.GetName(),
            "Iniciar sesión en YouTube, sesión iniciada")
        self.assertEqual(
            paso.btn_tiktok.GetName(),
            "Iniciar sesión en TikTok, sesión iniciada con la cuenta "
            "cuenta_uno")
        self.assertTrue(paso.btn_youtube.IsEnabled())
        self.assertTrue(paso.btn_tiktok.IsEnabled())

        self.sesion.update(youtube=False, tiktok=True, usuario="")
        paso.refrescar()
        self.assertEqual(paso.lbl_youtube.GetLabel(), "YouTube: sin sesión.")
        self.assertEqual(paso.lbl_tiktok.GetLabel(),
                         "TikTok: sesión iniciada.")
        self.assertEqual(paso.btn_tiktok.GetName(),
                         "Iniciar sesión en TikTok, sesión iniciada")

    def test_mientras_espera_autorizacion_dice_el_motivo_y_al_terminar_el_estado(
            self):
        HiloGuardado.creado = None
        _ventana, paso = self._en_cuentas()

        def iniciar(_cid, _secret):
            self.sesion["youtube"] = True
            return TOKEN

        parches = [
            mock.patch.object(
                sesion_youtube.youtube_api, "google_disponible",
                return_value=False),
        ]
        with self._parchear(parches):
            paso.refrescar()
        self.assertEqual(
            paso.btn_youtube.GetLabel(),
            redaccion.etiqueta_con_motivo(
                BASE_YOUTUBE, "Faltan las bibliotecas de Google"))
        self.assertEqual(
            paso.btn_youtube.GetName(),
            "Iniciar sesión en YouTube, faltan las bibliotecas de Google")
        parches = [
            mock.patch.object(
                sesion_youtube.diagnostico, "crear_hilo", HiloGuardado),
            mock.patch.object(
                sesion_youtube.youtube_api, "google_disponible",
                return_value=True),
            mock.patch.object(
                sesion_youtube.credenciales, "efectivas",
                return_value={"oauth_client_id": "ID-APP",
                              "oauth_client_secret": "SEC-APP"}),
            mock.patch.object(
                sesion_youtube.youtube_api, "iniciar_sesion",
                side_effect=iniciar),
            mock.patch.object(
                sesion_youtube.wx, "CallAfter",
                side_effect=lambda f, *a: f(*a)),
            mock.patch.object(sesion_youtube, "anunciar"),
            mock.patch.object(sesion_youtube, "avisar"),
            mock.patch.object(sesion_youtube.confirmar, "avisar"),
            mock.patch.object(sesion_youtube._snd, "reproducir"),
            mock.patch.object(credenciales, "guardar_campo"),
        ]
        with self._parchear(parches):
            self._click(paso.btn_youtube)
            self.assertEqual(
                paso.btn_youtube.GetLabel(),
                redaccion.etiqueta_con_motivo(
                    BASE_YOUTUBE,
                    "Esperando la autorización en el navegador"))
            self.assertEqual(
                paso.btn_youtube.GetName(),
                "Iniciar sesión en YouTube, esperando la autorización en "
                "el navegador")
            HiloGuardado.creado.target()
        self.assertEqual(paso.lbl_youtube.GetLabel(),
                         "YouTube: sesión iniciada.")
        self.assertEqual(
            paso.btn_youtube.GetLabel(),
            redaccion.etiqueta_con_motivo(
                BASE_YOUTUBE, "Ya hay una sesión iniciada"))
        self.assertEqual(paso.btn_youtube.GetName(),
                         "Iniciar sesión en YouTube, sesión iniciada")

    def _youtube(self, iniciar):
        return [
            mock.patch.object(
                sesion_youtube.diagnostico, "crear_hilo", HiloInmediato),
            mock.patch.object(
                sesion_youtube.youtube_api, "google_disponible",
                return_value=True),
            mock.patch.object(
                sesion_youtube.credenciales, "efectivas",
                return_value={"oauth_client_id": "ID-APP",
                              "oauth_client_secret": "SEC-APP"}),
            mock.patch.object(
                sesion_youtube.youtube_api, "iniciar_sesion",
                side_effect=iniciar),
            mock.patch.object(
                sesion_youtube.wx, "CallAfter",
                side_effect=lambda f, *a: f(*a)),
            mock.patch.object(sesion_youtube, "anunciar"),
            mock.patch.object(sesion_youtube, "avisar"),
            mock.patch.object(sesion_youtube.confirmar, "avisar"),
            mock.patch.object(sesion_youtube._snd, "reproducir"),
            mock.patch.object(credenciales, "guardar_campo"),
        ]

    def _tiktok(self, iniciar):
        return [
            mock.patch.object(
                sesion_tiktok, "VentanaEspera", EsperaFalsa),
            mock.patch.object(
                sesion_tiktok.diagnostico, "crear_hilo", HiloInmediato),
            mock.patch.object(
                sesion_tiktok.wx, "CallAfter",
                side_effect=lambda f, *a: f(*a)),
            mock.patch.object(
                tiktok_sesion, "iniciar", side_effect=iniciar),
            mock.patch.object(sesion_tiktok, "anunciar"),
        ]

    def test_p4_youtube_termina_bien_como_en_preferencias(self):
        def iniciar(cid, secret):
            self.assertEqual((cid, secret), ("ID-APP", "SEC-APP"))
            self.sesion["youtube"] = True
            return TOKEN

        _ventana, paso = self._en_cuentas()
        paso.btn_tiktok.SetFocus()
        with self._parchear(self._youtube(iniciar)) as (
                _crear, _disponible, _efectivas, login, _call,
                anunciar, avisar, confirmar, sonar, guardar):
            self._click(paso.btn_youtube)
        login.assert_called_once_with("ID-APP", "SEC-APP")
        guardar.assert_called_once_with("token", TOKEN)
        self.assertEqual(anunciar.call_args_list[-1].args[0],
                         "Abriendo el navegador para iniciar sesión. "
                         "Autoriza y vuelve aquí.")
        avisar.assert_called_once_with(
            "Sesión iniciada correctamente.", "conectado")
        confirmar.assert_not_called()
        sonar.assert_not_called()
        self.assertEqual(paso.lbl_youtube.GetLabel(),
                         "YouTube: sesión iniciada.")
        self.assertEqual(
            paso.btn_youtube.GetLabel(),
            redaccion.etiqueta_con_motivo(
                BASE_YOUTUBE, "Ya hay una sesión iniciada"))
        self.assertEqual(paso.btn_youtube.GetName(),
                         "Iniciar sesión en YouTube, sesión iniciada")
        self.assertTrue(paso.btn_youtube.IsEnabled())
        self.assertIs(wx.Window.FindFocus(), paso.btn_youtube)

    def test_youtube_termina_en_otro_paso_y_el_foco_no_se_mueve(self):
        def iniciar(_cid, _secret):
            self.sesion["youtube"] = True
            return TOKEN

        HiloGuardado.creado = None
        ventana, paso = self._en_cuentas()
        parches = self._youtube(iniciar)
        parches[0] = mock.patch.object(
            sesion_youtube.diagnostico, "crear_hilo", HiloGuardado)
        with self._parchear(parches):
            self._click(paso.btn_youtube)
            self._siguiente(ventana)
            ventana.btn_siguiente.SetFocus()
            HiloGuardado.creado.target()
        self.assertFalse(paso.panel.IsShown())
        self.assertIs(wx.Window.FindFocus(), ventana.btn_siguiente)
        self.assertEqual(paso.lbl_youtube.GetLabel(),
                         "YouTube: sesión iniciada.")

    def test_p4_youtube_falla_como_en_preferencias(self):
        def iniciar(_cid, _secret):
            raise OSError("sin red")

        _ventana, paso = self._en_cuentas()
        paso.btn_tiktok.SetFocus()
        with self._parchear(self._youtube(iniciar)) as (
                _crear, _disponible, _efectivas, _login, _call,
                anunciar, avisar, confirmar, sonar, guardar):
            self._click(paso.btn_youtube)
        avisar.assert_not_called()
        guardar.assert_not_called()
        sonar.assert_called_once_with("error")
        self.assertEqual(anunciar.call_args_list[-1].args[0],
                         "No se pudo iniciar sesión.")
        confirmar.assert_called_once()
        self.assertEqual(
            confirmar.call_args.args[1],
            "No se pudo iniciar sesión:\n\nsin red")
        self.assertEqual(confirmar.call_args.args[2],
                         "Error de inicio de sesión")
        self.assertEqual(paso.lbl_youtube.GetLabel(), "YouTube: sin sesión.")
        self.assertEqual(paso.btn_youtube.GetName(),
                         "Iniciar sesión en YouTube, sin sesión")
        self.assertIs(wx.Window.FindFocus(), paso.btn_youtube)

    def test_p4_tiktok_termina_bien_como_en_preferencias(self):
        def iniciar(_parada):
            self.sesion.update(tiktok=True, usuario="cuenta_uno")
            return True

        ventana, paso = self._en_cuentas()
        paso.btn_youtube.SetFocus()
        with self._parchear(self._tiktok(iniciar)):
            self._click(paso.btn_tiktok)
        espera = EsperaFalsa.instancias[0]
        self.assertIs(espera.padre, ventana)
        self.assertEqual(espera.titulo, TITULO_ESPERA)
        self.assertEqual(espera.texto, TEXTO_ESPERA)
        self.assertEqual(
            espera.terminado,
            ("Sesión iniciada con la cuenta cuenta_uno.", False))
        self.assertTrue(espera.destruida)
        self.assertEqual(
            " ".join(paso.lbl_tiktok.GetLabel().split()),
            "TikTok: sesión iniciada con la cuenta cuenta_uno.")
        self.assertEqual(
            paso.btn_tiktok.GetLabel(),
            redaccion.etiqueta_con_motivo(
                BASE_TIKTOK, "Ya hay una sesión iniciada"))
        self.assertEqual(
            paso.btn_tiktok.GetName(),
            "Iniciar sesión en TikTok, sesión iniciada con la cuenta "
            "cuenta_uno")
        self.assertIs(wx.Window.FindFocus(), paso.btn_tiktok)

    def test_p4_tiktok_falla_como_en_preferencias(self):
        for caso in ("sin_sesion", "error"):
            with self.subTest(caso=caso):
                EsperaFalsa.instancias = []

                def iniciar(_parada, caso=caso):
                    if caso == "sin_sesion":
                        return False
                    raise ErrorEscritura(Motivo.PERFIL_EN_USO)

                _ventana, paso = self._en_cuentas()
                with self._parchear(self._tiktok(iniciar)):
                    self._click(paso.btn_tiktok)
                espera = EsperaFalsa.instancias[0]
                if caso == "sin_sesion":
                    esperado = SIN_SESION_TIKTOK
                else:
                    esperado = tiktok_textos.texto(
                        ErrorEscritura(Motivo.PERFIL_EN_USO))
                self.assertEqual(espera.terminado, (esperado, True))
                self.assertEqual(paso.lbl_tiktok.GetLabel(),
                                 "TikTok: sin sesión.")
                self.assertEqual(paso.btn_tiktok.GetName(),
                                 "Iniciar sesión en TikTok, sin sesión")
                self.assertIs(wx.Window.FindFocus(), paso.btn_tiktok)

    def test_p6_siguiente_y_omitir_no_cambian_ninguna_sesion(self):
        from guyrapu.youtube import youtube_api
        with mock.patch.object(credenciales, "guardar_campo") as guardar, \
                mock.patch.object(credenciales, "cerrar_sesion") as cerrar, \
                mock.patch.object(tiktok_sesion, "cerrar") as cerrar_tk, \
                mock.patch.object(tiktok_sesion, "iniciar") as iniciar_tk, \
                mock.patch.object(youtube_api, "iniciar_sesion") as iniciar:
            ventana, _paso = self._en_cuentas()
            self._siguiente(ventana)
            self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
            self._click(ventana.btn_atras)
            self.assertEqual(ventana.pasos[ventana._indice].id, "cuentas")
            self._click(ventana.btn_omitir)
        for funcion in (guardar, cerrar, cerrar_tk, iniciar_tk, iniciar):
            funcion.assert_not_called()
        self.assertEqual(self.sesion,
                         {"youtube": False, "tiktok": False, "usuario": ""})

    @staticmethod
    def _rotulos_de_falta(final):
        return [hijo.GetLabel() for hijo in final.panel.GetChildren()
                if isinstance(hijo, wx.StaticText) and hijo.IsShown()]

    def test_p6_omitir_sin_sesion_lo_deja_sin_configurar(self):
        ventana, _paso = self._en_cuentas()
        self._click(ventana.btn_omitir)
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        final = self._al_final(ventana)
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertNotIn("Falta:", lineas)
        self.assertIn("Sin configurar: Cuentas",
                      self._rotulos_de_falta(final))
        self.assertNotIn("Sin configurar: Cuentas", lineas)
        self.assertIn("Sin sesión iniciada en YouTube ni en TikTok.", lineas)

    def test_p6_omitir_con_sesion_no_lo_deja_sin_configurar(self):
        for clave in ("youtube", "tiktok"):
            with self.subTest(sesion=clave):
                self.sesion.update(
                    youtube=False, tiktok=False, usuario="")
                self.sesion[clave] = True
                ventana, _paso = self._en_cuentas()
                self._click(ventana.btn_omitir)
                self.assertNotIn("cuentas", ventana._omitidos)
                final = self._al_final(ventana)
                lineas = final.txt_resumen.GetValue().splitlines()
                self.assertNotIn("Sin configurar: Cuentas", lineas)
                self.assertNotIn("Sin configurar: Cuentas",
                                 self._rotulos_de_falta(final))

    def test_p6_siguiente_cuenta_el_paso_como_visto(self):
        ventana, _paso = self._en_cuentas()
        self._click(ventana.btn_omitir)
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "cuentas")
        self._siguiente(ventana)
        final = self._al_final(ventana)
        self.assertNotIn("Sin configurar: Cuentas",
                         final.txt_resumen.GetValue().splitlines())
        self.assertNotIn("Sin configurar: Cuentas",
                         self._rotulos_de_falta(final))

    def test_cerrar_asistente_mientras_espera_no_toca_controles_destruidos(
            self):
        HiloGuardado.creado = None
        ventana, paso = self._en_cuentas()
        with mock.patch.object(
                sesion_tiktok, "VentanaEspera", EsperaFalsa), \
                mock.patch.object(
                    sesion_tiktok.diagnostico, "crear_hilo", HiloGuardado), \
                mock.patch.object(
                    sesion_tiktok.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(
                    tiktok_sesion, "iniciar", return_value=True), \
                mock.patch.object(sesion_tiktok, "anunciar") as anunciar:
            self._click(paso.btn_tiktok)
            destruir(ventana)
            HiloGuardado.creado.target()
        self.assertIsNone(paso.panel)
        anunciar.assert_not_called()

    def test_p6_cada_cuenta_es_una_fila_con_el_estado_a_la_izquierda(self):
        _ventana, paso = self._en_cuentas()
        wx.Yield()
        for etiqueta, boton in ((paso.lbl_youtube, paso.btn_youtube),
                                (paso.lbl_tiktok, paso.btn_tiktok)):
            with self.subTest(etiqueta=etiqueta.GetLabel()):
                rect_etiqueta = etiqueta.GetScreenRect()
                rect_boton = boton.GetScreenRect()
                self.assertLess(rect_etiqueta.x, rect_boton.x)
                self.assertLessEqual(
                    rect_etiqueta.right, rect_boton.x)
                self.assertGreaterEqual(
                    rect_etiqueta.bottom, rect_boton.top + 1)
                self.assertLessEqual(
                    rect_etiqueta.top, rect_boton.bottom - 1)
                self.assertGreaterEqual(rect_boton.width,
                                        boton.GetBestSize().width)

    def test_p6_nombre_de_cuenta_largo_se_parte_y_no_tapa_el_boton(self):
        usuario = ("cuenta_con_un_nombre_muy_largo_para_probar_el_corte_del_"
                   "estado_en_dos_renglones")
        self.sesion.update(tiktok=True, usuario=usuario)
        _ventana, paso = self._en_cuentas()
        paso.refrescar()
        wx.Yield()
        texto = paso.lbl_tiktok.GetLabel()
        self.assertIn("\n", texto)
        self.assertEqual(
            "".join(texto.split()),
            "".join(
                f"TikTok: sesión iniciada con la cuenta {usuario}.".split()))
        rect_etiqueta = paso.lbl_tiktok.GetScreenRect()
        rect_boton = paso.btn_tiktok.GetScreenRect()
        self.assertLessEqual(rect_etiqueta.right, rect_boton.x)
        self.assertGreaterEqual(rect_boton.width,
                                paso.btn_tiktok.GetBestSize().width)
        self.assertLessEqual(
            rect_boton.right,
            paso.panel.ClientToScreen(
                (paso.panel.GetClientSize().width, 0)).x)
        for linea in texto.splitlines():
            self.assertLessEqual(
                paso.lbl_tiktok.GetTextExtent(linea).width,
                rect_etiqueta.width)

    def test_p1_youtube_con_resumen_a_la_vista_actualiza_fila_texto_y_titulos(
            self):
        def iniciar(_cid, _secret):
            self.sesion["youtube"] = True
            return TOKEN

        HiloGuardado.creado = None
        ventana, paso = self._en_cuentas_transmitiendo()
        parches = self._youtube(iniciar)
        parches[0] = mock.patch.object(
            sesion_youtube.diagnostico, "crear_hilo", HiloGuardado)
        with self._parchear(parches) as (
                _crear, _disponible, _efectivas, _login, _call,
                _anunciar, avisar, _confirmar, _sonar, _guardar):
            self._click(paso.btn_youtube)
            final = self._al_final(ventana)
            self.assertIn("Sin sesión iniciada",
                          self._rotulos_de_falta(final))
            self.assertEqual(final.titulo, "Falta poco")
            antes = self.anunciar.call_count
            HiloGuardado.creado.target()
        self.assertEqual(final.id, "final")
        self.assertNotIn("Sin sesión iniciada",
                         self._rotulos_de_falta(final))
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertIn("Sesión iniciada: YouTube.", lineas)
        self.assertNotIn(
            "Sin sesión iniciada en YouTube ni en TikTok.", lineas)
        self.assertEqual(final.titulo, "Todo listo")
        self.assertEqual(ventana.lbl_titulo.GetLabel(), "Todo listo")
        total = len(ventana.pasos)
        self.assertEqual(
            ventana.GetTitle(),
            f"Paso {total} de {total}, Todo listo. "
            "Asistente de configuración inicial")
        self.assertIs(wx.Window.FindFocus(), final.txt_resumen)
        self.assertEqual(self.anunciar.call_count, antes + 1)
        self.assertTrue(self.anunciar.call_args.args[0].startswith(
            f"Paso {total} de {total}. Todo listo."))
        avisar.assert_called_once_with(
            "Sesión iniciada correctamente.", "conectado")

    def test_p2_tiktok_con_resumen_a_la_vista_actualiza_fila_texto_y_titulos(
            self):
        def iniciar(_parada):
            self.sesion.update(tiktok=True, usuario="cuenta_uno")
            return True

        EsperaFalsa.instancias = []
        ventana, paso = self._en_cuentas_transmitiendo()
        final = self._al_final(ventana)
        self.assertIn("Sin sesión iniciada", self._rotulos_de_falta(final))
        self.assertEqual(final.titulo, "Falta poco")
        antes = self.anunciar.call_count
        with self._parchear(self._tiktok(iniciar)):
            paso._iniciar_tiktok()
        self.assertNotIn("Sin sesión iniciada",
                         self._rotulos_de_falta(final))
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertIn("Sesión iniciada: TikTok.", lineas)
        self.assertNotIn(
            "Sin sesión iniciada en YouTube ni en TikTok.", lineas)
        self.assertEqual(final.titulo, "Todo listo")
        self.assertEqual(ventana.lbl_titulo.GetLabel(), "Todo listo")
        total = len(ventana.pasos)
        self.assertEqual(
            ventana.GetTitle(),
            f"Paso {total} de {total}, Todo listo. "
            "Asistente de configuración inicial")
        self.assertIs(wx.Window.FindFocus(), final.txt_resumen)
        self.assertEqual(self.anunciar.call_count, antes + 1)
        self.assertTrue(self.anunciar.call_args.args[0].startswith(
            f"Paso {total} de {total}. Todo listo."))

    def test_p3_omitir_cuentas_destruye_panel_y_youtube_igual_actualiza_resumen(
            self):
        def iniciar(_cid, _secret):
            self.sesion["youtube"] = True
            return TOKEN

        HiloGuardado.creado = None
        ventana, paso = self._en_cuentas_transmitiendo()
        parches = self._youtube(iniciar)
        parches[0] = mock.patch.object(
            sesion_youtube.diagnostico, "crear_hilo", HiloGuardado)
        with self._parchear(parches):
            self._click(paso.btn_youtube)
            self._click(ventana.btn_omitir)
            self.assertIsNone(paso.panel)
            final = self._al_final(ventana)
            self.assertIn("Sin sesión iniciada",
                          self._rotulos_de_falta(final))
            antes = self.anunciar.call_count
            HiloGuardado.creado.target()
        self.assertNotIn("Sin sesión iniciada",
                         self._rotulos_de_falta(final))
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertIn("Sesión iniciada: YouTube.", lineas)
        self.assertNotIn(
            "Sin sesión iniciada en YouTube ni en TikTok.", lineas)
        self.assertEqual(self.anunciar.call_count, antes + 1)

    def test_p4_en_otro_paso_youtube_no_cambia_foco_titulos_ni_anuncia(self):
        def iniciar(_cid, _secret):
            self.sesion["youtube"] = True
            return TOKEN

        HiloGuardado.creado = None
        ventana, paso = self._en_cuentas_transmitiendo()
        parches = self._youtube(iniciar)
        parches[0] = mock.patch.object(
            sesion_youtube.diagnostico, "crear_hilo", HiloGuardado)
        with self._parchear(parches):
            self._click(paso.btn_youtube)
            self._siguiente(ventana)
            self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
            ventana.btn_siguiente.SetFocus()
            wx.Yield()
            titulos = (ventana.lbl_paso.GetLabel(),
                       ventana.lbl_titulo.GetLabel(),
                       ventana.lbl_frase.GetLabel(),
                       ventana.GetTitle())
            anuncios = self.anunciar.call_count
            HiloGuardado.creado.target()
        self.assertIs(wx.Window.FindFocus(), ventana.btn_siguiente)
        self.assertEqual(
            (ventana.lbl_paso.GetLabel(), ventana.lbl_titulo.GetLabel(),
             ventana.lbl_frase.GetLabel(), ventana.GetTitle()),
            titulos)
        self.assertEqual(self.anunciar.call_count, anuncios)

    def test_p4_al_volver_atras_desde_el_resumen_no_lo_trae_de_nuevo(self):
        def iniciar(_cid, _secret):
            self.sesion["youtube"] = True
            return TOKEN

        HiloGuardado.creado = None
        ventana, paso = self._en_cuentas_transmitiendo()
        parches = self._youtube(iniciar)
        parches[0] = mock.patch.object(
            sesion_youtube.diagnostico, "crear_hilo", HiloGuardado)
        with self._parchear(parches):
            self._click(paso.btn_youtube)
            final = self._al_final(ventana)
            self._click(ventana.btn_atras)
            anterior = ventana.pasos[ventana._indice].id
            self.assertNotEqual(anterior, final.id)
            anuncios = self.anunciar.call_count
            HiloGuardado.creado.target()
        self.assertEqual(ventana.pasos[ventana._indice].id, anterior)
        self.assertEqual(self.anunciar.call_count, anuncios)

    def test_p5_asistente_cerrado_con_resumen_a_la_vista_no_toca_controles(
            self):
        def iniciar(_cid, _secret):
            self.sesion["youtube"] = True
            return TOKEN

        HiloGuardado.creado = None
        ventana, paso = self._en_cuentas_transmitiendo()
        parches = self._youtube(iniciar)
        parches[0] = mock.patch.object(
            sesion_youtube.diagnostico, "crear_hilo", HiloGuardado)
        with self._parchear(parches) as (
                _crear, _disponible, _efectivas, _login, _call,
                _anunciar, avisar, _confirmar, _sonar, _guardar):
            self._click(paso.btn_youtube)
            self._al_final(ventana)
            anuncios = self.anunciar.call_count
            destruir(ventana)
            HiloGuardado.creado.target()
        avisar.assert_not_called()
        self.assertEqual(self.anunciar.call_count, anuncios)

    def test_p7_resumen_dice_que_cuentas_tienen_sesion(self):
        casos = (
            (False, False, "", "Sin sesión iniciada en YouTube ni en TikTok."),
            (True, False, "", "Sesión iniciada: YouTube."),
            (False, True, "", "Sesión iniciada: TikTok."),
            (True, True, "", "Sesión iniciada: YouTube y TikTok."),
        )
        for youtube, tiktok, usuario, esperado in casos:
            with self.subTest(youtube=youtube, tiktok=tiktok):
                self.sesion.update(
                    youtube=youtube, tiktok=tiktok, usuario=usuario)
                ventana = self._ventana()
                final = self._al_final(ventana)
                lineas = final.txt_resumen.GetValue().splitlines()
                transmitir = next(
                    i for i, linea in enumerate(lineas)
                    if linea.startswith("Transmitir desde este equipo:"))
                self.assertEqual(lineas[transmitir + 1], esperado)


if __name__ == "__main__":
    unittest.main()
