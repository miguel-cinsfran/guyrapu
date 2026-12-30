# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Inicio de sesión de TikTok desde una ventana, con dobles y sin ventanas."""

import threading
import unittest
from unittest import mock

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.ui import sesion_tiktok

TITULO_ESPERA = "Iniciar sesión en TikTok"
TEXTO_ESPERA = ("Inicia sesión en la ventana de Edge y ciérrala cuando "
                "termines.")
SIN_SESION = ("No se inició sesión en TikTok. Vuelve a intentarlo y cierra "
              "la ventana de Edge después de entrar en tu cuenta.")


class VentanaFalsa:
    def __init__(self):
        self.viva = True
        self.manejadores = []

    def Bind(self, _evento, manejador):
        self.manejadores.append(manejador)

    def __bool__(self):
        return self.viva

    def destruir(self):
        self.viva = False
        evento = mock.Mock()
        evento.GetEventObject.return_value = self
        for manejador in list(self.manejadores):
            manejador(evento)


class HiloInmediato:
    def __init__(self, target, nombre, **kwargs):
        self.target = target

    def start(self):
        self.target()


class HiloGuardado(HiloInmediato):
    creado = None

    def __init__(self, target, nombre, **kwargs):
        super().__init__(target, nombre, **kwargs)
        HiloGuardado.creado = self

    def start(self):
        pass


class EsperaFalsa:
    instancias = []

    def __init__(self, padre, titulo, texto, parada=None):
        self.padre = padre
        self.titulo = titulo
        self.texto = texto
        self.parada = parada
        self.terminado = None
        self.end_modal = None
        self.destruida = False
        EsperaFalsa.instancias.append(self)

    def ShowModal(self):
        return wx.ID_CANCEL

    def terminar(self, texto, error=False):
        self.terminado = (texto, error)

    def EndModal(self, codigo):
        self.end_modal = codigo

    def Destroy(self):
        self.destruida = True


class TestSesionTikTok(unittest.TestCase):

    def setUp(self):
        EsperaFalsa.instancias = []
        HiloGuardado.creado = None
        self.ventana = VentanaFalsa()
        self.cambios = []
        self.hay_sesion = {"valor": False}
        self.usuario = {"valor": ""}
        self.parches = [
            mock.patch.object(sesion_tiktok, "VentanaEspera", EsperaFalsa),
            mock.patch.object(
                tiktok_sesion, "hay_sesion",
                side_effect=lambda: self.hay_sesion["valor"]),
            mock.patch.object(
                tiktok_sesion, "usuario",
                side_effect=lambda: self.usuario["valor"]),
            mock.patch.object(sesion_tiktok, "anunciar"),
        ]
        activos = []
        for parche in self.parches:
            activos.append(parche.start())
            self.addCleanup(parche.stop)
        self.anunciar = activos[-1]
        self.sesion = sesion_tiktok.SesionTikTok(
            self.ventana, lambda: self.cambios.append(True))

    def _iniciar(self, iniciar, inmediato=True):
        parches = [
            mock.patch.object(
                sesion_tiktok.diagnostico, "crear_hilo",
                HiloInmediato if inmediato else HiloGuardado),
            mock.patch.object(
                sesion_tiktok.wx, "CallAfter",
                side_effect=lambda f, *a: f(*a)),
            mock.patch.object(
                tiktok_sesion, "iniciar", side_effect=iniciar),
        ]
        activos = []
        for parche in parches:
            activos.append(parche.start())
            self.addCleanup(parche.stop)
        return activos

    def test_abre_la_espera_comun_con_texto_y_parada(self):
        self._iniciar(lambda _parada: True)
        self.assertTrue(self.sesion.iniciar())
        espera = EsperaFalsa.instancias[0]
        self.assertIs(espera.padre, self.ventana)
        self.assertEqual(espera.titulo, TITULO_ESPERA)
        self.assertEqual(espera.texto, TEXTO_ESPERA)
        self.assertIsInstance(espera.parada, threading.Event)
        self.assertTrue(espera.destruida)

    def test_termina_bien_con_cuenta_refresca_y_dice_el_resultado(self):
        def iniciar(_parada):
            self.hay_sesion["valor"] = True
            self.usuario["valor"] = "cuenta_uno"
            return True

        self._iniciar(iniciar)
        self.assertTrue(self.sesion.iniciar())
        self.assertEqual(
            EsperaFalsa.instancias[0].terminado,
            ("Sesión iniciada con la cuenta cuenta_uno.", False))
        self.assertEqual(self.cambios, [True])
        self.anunciar.assert_not_called()

    def test_termina_bien_sin_cuenta(self):
        def iniciar(_parada):
            self.hay_sesion["valor"] = True
            return True

        self._iniciar(iniciar)
        self.sesion.iniciar()
        self.assertEqual(EsperaFalsa.instancias[0].terminado,
                         ("Sesión iniciada.", False))

    def test_sin_sesion_al_cerrar_edge_es_un_error(self):
        self._iniciar(lambda _parada: False)
        self.sesion.iniciar()
        self.assertEqual(EsperaFalsa.instancias[0].terminado,
                         (SIN_SESION, True))
        self.assertEqual(self.cambios, [True])

    def test_cada_fallo_de_iniciar_se_explica_como_en_preferencias(self):
        for motivo in (Motivo.SIN_EDGE, Motivo.PERFIL_EN_USO,
                       Motivo.PAGINA_NO_CARGO):
            with self.subTest(motivo=motivo):
                EsperaFalsa.instancias = []
                self.cambios.clear()

                def iniciar(_parada, motivo=motivo):
                    raise ErrorEscritura(motivo)

                self._iniciar(iniciar)
                self.sesion.iniciar()
                esperado = sesion_tiktok.tiktok_textos.texto(
                    ErrorEscritura(motivo))
                self.assertEqual(EsperaFalsa.instancias[0].terminado,
                                 (esperado, True))

    def test_un_error_desconocido_se_explica(self):
        def iniciar(_parada):
            raise RuntimeError("KeyError: algo")

        self._iniciar(iniciar)
        self.sesion.iniciar()
        esperado = sesion_tiktok.tiktok_textos.texto(
            RuntimeError("KeyError: algo"))
        self.assertEqual(EsperaFalsa.instancias[0].terminado,
                         (esperado, True))

    def test_con_sesion_anuncia_el_motivo_y_no_abre_espera(self):
        self.hay_sesion["valor"] = True
        self.assertFalse(self.sesion.iniciar())
        self.anunciar.assert_called_once_with(
            "Ya hay una sesión iniciada.")
        self.assertFalse(EsperaFalsa.instancias)

    def test_cancelar_cierra_la_espera_sin_error_ni_cambios(self):
        with mock.patch.object(tiktok_sesion, "cerrar") as cerrar:
            def iniciar(parada):
                parada.set()
                return False

            self._iniciar(iniciar)
            self.sesion.iniciar()
        espera = EsperaFalsa.instancias[0]
        self.assertIsNone(espera.terminado)
        self.assertEqual(espera.end_modal, wx.ID_CANCEL)
        self.assertTrue(espera.destruida)
        self.assertEqual(self.cambios, [])
        cerrar.assert_not_called()

    def test_destruir_la_ventana_corta_la_parada_en_curso(self):
        parada = threading.Event()
        self.sesion._parada_actual = parada
        self.ventana.destruir()
        self.assertTrue(parada.is_set())
        self.assertFalse(self.sesion.viva())

    def test_ventana_destruida_durante_la_espera_no_toca_nada(self):
        self._iniciar(lambda _parada: True, inmediato=False)
        espera = EsperaFalsa(None, TITULO_ESPERA, TEXTO_ESPERA,
                             parada=threading.Event())
        self.sesion._espera_actual = espera
        self.sesion._parada_actual = espera.parada
        self.ventana.destruir()
        self.cambios.clear()
        self.anunciar.reset_mock()
        self.sesion._login_terminado(espera, espera.parada, True)
        self.assertIsNone(espera.terminado)
        self.assertIsNone(espera.end_modal)
        self.assertEqual(self.cambios, [])
        self.anunciar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
