# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la prueba del micrófono del asistente, con ventanas reales."""

import threading
import time
import unittest
from unittest import mock

import wx

from guyrapu.capture import redaccion
from guyrapu.core.idioma import _
from guyrapu.obs import nivel_microfono
from guyrapu.ui import medidor_nivel, prueba_microfono_windows
from guyrapu.ui.prueba_microfono_windows import PruebaMicrofono
from tests.ventanas_prueba import app_de_prueba, destruir

BASE = _("Probar micróf&ono")
MOTIVO = _("Midiendo el micrófono")


class _Medida:
    def __init__(self, pico=None, error=None, espera=None):
        self.pico = pico
        self.error = error
        self.espera = espera
        self.abierta = threading.Event()
        self.parada = False
        self.cerrada = threading.Event()

    def parar(self):
        self.parada = True
        if self.espera is not None:
            self.espera.set()

    def medir(self):
        self.abierta.set()
        try:
            if self.espera is not None:
                self.espera.wait(10.0)
                return None
            if self.error is not None:
                raise self.error
            return self.pico
        finally:
            self.cerrada.set()


class _HiloInmediato:
    def __init__(self, target, nombre="", **_kwargs):
        self.target = target

    def start(self):
        self.target()


def _esperar(condicion, plazo=3.0):
    limite = time.monotonic() + plazo
    while time.monotonic() < limite:
        wx.Yield()
        if condicion():
            return True
        time.sleep(0.01)
    return bool(condicion())


class BasePruebaMicrofono(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        marco_sizer = wx.BoxSizer(wx.VERTICAL)
        marco_sizer.Add(self.panel, 1, wx.EXPAND)
        self.marco.SetSizer(marco_sizer)
        self.vs = wx.BoxSizer(wx.VERTICAL)
        self.panel.SetSizer(self.vs)
        self.boton = wx.Button(self.panel, label=BASE,
                               name="ProbarMicrofono")
        self.vs.Add(self.boton, 0)
        self.anuncios = []
        self.sonidos = []
        self.medidas = []
        self._medida = None
        self.parches = [
            mock.patch.object(
                prueba_microfono_windows, "anunciar",
                side_effect=self.anuncios.append),
            mock.patch.object(
                prueba_microfono_windows._snd, "reproducir",
                side_effect=self.sonidos.append),
            mock.patch.object(
                prueba_microfono_windows.nivel_microfono.permiso_windows,
                "frase", return_value=""),
        ]
        for parche in self.parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.prueba = PruebaMicrofono(self.panel, self.vs, self.boton)
        self.marco.SetClientSize((420, 300))
        self.marco.Show()
        wx.Yield()

    def _instalar_medida(self, medida, hilo_inmediato=True):
        self._medida = medida
        self.medidas.append(medida)
        parche = mock.patch.object(
            prueba_microfono_windows.nivel_entrada, "NivelEntrada",
            side_effect=lambda **_kw: self._medida)
        parche.start()
        self.addCleanup(parche.stop)
        if hilo_inmediato:
            parche = mock.patch.object(
                prueba_microfono_windows.diagnostico, "crear_hilo",
                side_effect=lambda target, nombre="", **kw: _HiloInmediato(
                    target, nombre))
        else:
            parche = mock.patch.object(
                prueba_microfono_windows.diagnostico, "crear_hilo",
                side_effect=lambda target, nombre="", **kw: threading.Thread(
                    target=target, daemon=True))
        parche.start()
        self.addCleanup(parche.stop)


class TestEstadosDelMicrofono(BasePruebaMicrofono):

    def test_cada_estado_dice_su_frase_su_sonido_y_lo_deja_escrito(self):
        casos = (
            (-15.0, nivel_microfono.BIEN),
            (-30.0, nivel_microfono.BAJO),
            (-5.0, nivel_microfono.ALTO),
            (-0.2, nivel_microfono.SATURADO),
            (-70.0, nivel_microfono.SILENCIO),
        )
        for pico, estado in casos:
            with self.subTest(estado=estado):
                self.anuncios.clear()
                self.sonidos.clear()
                self._instalar_medida(_Medida(pico=pico))
                self.prueba.empezar()
                wx.Yield()
                nivel = nivel_microfono.nivel_de_pico(pico)
                frase = nivel_microfono.frase_de_tramo(nivel)
                self.assertEqual(self.anuncios[0],
                                 _("Habla como en un directo."))
                self.assertEqual(
                    [texto for texto in self.anuncios if texto == frase],
                    [frase])
                self.assertEqual(
                    self.sonidos,
                    [nivel_microfono.sonido_de_tramo(nivel)])
                self.assertTrue(self.prueba.lbl_resultado.IsShown())
                self.assertEqual(
                    self.prueba.lbl_resultado.GetName(), frase)
                self.assertFalse(self.prueba.medidor.IsShown())
                self.assertEqual(self.boton.GetLabel(), BASE)

    def test_si_no_se_pudo_abrir_dice_la_frase_sin_nombrar_obs(self):
        for frase_permiso, esperada in (
                ("", _("No se pudo abrir el micrófono. Comprueba que esté "
                       "conectado.")),
                ("Windows tiene bloqueado el micrófono para las "
                 "aplicaciones.", "Windows tiene bloqueado el micrófono "
                 "para las aplicaciones.")):
            with self.subTest(permiso=bool(frase_permiso)):
                self.anuncios.clear()
                self.sonidos.clear()
                with mock.patch.object(
                        prueba_microfono_windows.nivel_microfono
                        .permiso_windows, "frase",
                        return_value=frase_permiso):
                    self._instalar_medida(
                        _Medida(error=OSError("sin dispositivo")))
                    self.prueba.empezar()
                    wx.Yield()
                self.assertEqual(self.anuncios[-1], esperada)
                self.assertEqual(self.sonidos, ["microfono_sin_senal"])
                self.assertNotIn("OBS", esperada)
                self.assertFalse(self.prueba.medidor.IsShown())


class TestMedidorYEspera(BasePruebaMicrofono):

    def test_el_medidor_no_recibe_el_foco_ni_se_lee(self):
        medidor = self.prueba.medidor
        self.assertFalse(medidor.AcceptsFocus())
        self.assertFalse(medidor.AcceptsFocusFromKeyboard())
        self.assertEqual(medidor.GetName(), "")
        self.assertEqual(medidor.GetMinSize().height,
                         medidor.FromDIP(medidor_nivel.ALTO))
        self.assertEqual(medidor_nivel.ALTO, 8)

    def test_mientras_mide_muestra_el_medidor_ancho_y_lo_oculta(self):
        espera = threading.Event()
        self._instalar_medida(_Medida(espera=espera), hilo_inmediato=False)
        self.prueba.empezar()
        self.assertTrue(self._medida.abierta.wait(2.0))
        self.assertTrue(_esperar(lambda: self.prueba.medidor.IsShown()))
        self.assertEqual(
            self.prueba.medidor.GetSize().width,
            self.panel.GetClientSize().width)
        self.assertEqual(self.boton.GetLabel(),
                         redaccion.etiqueta_con_motivo(BASE, MOTIVO))
        self.prueba.empezar()
        self.assertIn("Midiendo el micrófono.", self.anuncios)
        self.assertEqual(len(self.medidas), 1)
        espera.set()
        self.assertTrue(_esperar(
            lambda: not self.prueba.medidor.IsShown()
            and self.prueba.lbl_resultado.IsShown()))
        self.assertEqual(self.boton.GetLabel(), BASE)

    def test_medidor_y_resultado_quedan_a_ocho_pixeles_de_lo_anterior(self):
        self.assertFalse(self.prueba.medidor.IsShown())
        self.assertFalse(self.prueba.lbl_resultado.IsShown())
        self.assertEqual(self.vs.CalcMin().height,
                         self.boton.GetSize().height)
        espera = threading.Event()
        self._instalar_medida(_Medida(espera=espera), hilo_inmediato=False)
        self.prueba.empezar()
        self.assertTrue(self._medida.abierta.wait(2.0))
        self.assertTrue(_esperar(lambda: self.prueba.medidor.IsShown()))
        wx.Yield()
        boton = self.boton.GetRect()
        medidor = self.prueba.medidor.GetRect()
        frase = self.prueba.lbl_resultado.GetRect()
        self.assertEqual(medidor.y - (boton.y + boton.height), 8)
        self.assertEqual(frase.y - (medidor.y + medidor.height), 8)
        espera.set()
        self.assertTrue(_esperar(
            lambda: not self.prueba.medidor.IsShown()
            and self.prueba.lbl_resultado.IsShown()))
        wx.Yield()
        boton = self.boton.GetRect()
        frase = self.prueba.lbl_resultado.GetRect()
        self.assertEqual(frase.y - (boton.y + boton.height), 8)

    def test_cortar_para_la_medicion_y_restaura_el_boton(self):
        espera = threading.Event()
        self._instalar_medida(_Medida(espera=espera), hilo_inmediato=False)
        self.prueba.empezar()
        self.assertTrue(self._medida.abierta.wait(2.0))
        self.prueba.cortar()
        self.assertTrue(self._medida.parada)
        self.assertTrue(self._medida.cerrada.wait(2.0))
        self.assertFalse(self.prueba.medidor.IsShown())
        self.assertEqual(self.boton.GetLabel(), BASE)

    def test_lo_que_llega_despues_de_cortar_no_suena_ni_se_anuncia(self):
        for medida in (_Medida(pico=-15.0),
                       _Medida(error=OSError("sin dispositivo"))):
            with self.subTest(error=medida.error is not None):
                self._instalar_medida(medida)
                self.prueba.empezar()
                self.prueba.cortar()
                self.anuncios.clear()
                self.sonidos.clear()
                wx.Yield()
                self.assertEqual(self.anuncios, [])
                self.assertEqual(self.sonidos, [])


if __name__ == "__main__":
    unittest.main()
