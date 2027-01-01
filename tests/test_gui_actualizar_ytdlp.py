# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana de actualización de yt-dlp.

La lógica corre sin ventanas con una ventana falsa; la pseudotraducción
usa la ventana real y la abre. El texto final lo arma
`guyrapu/downloads/ytdlp_actualizar.py` y llega marcado.
"""

import unittest
from unittest import mock

from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir
from guyrapu.ui import gui_actualizar_ytdlp as ventana_ytdlp

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


class VentanaFalsa:
    """Doble de DialogoActualizacion: no abre nada en pantalla."""

    def __init__(self):
        self._cerrado = False
        self._cancelado = mock.Mock()
        self._cancelado.is_set.return_value = False
        self.mostrada = False
        self.elevada = False
        self.estados = []
        self.progresos = []
        self.valores = []
        self.sonidos_finales = []
        self.txt_estado = mock.Mock()
        self.txt_estado.SetValue.side_effect = self.valores.append
        self.btn_accion = mock.Mock()
        self.btn_accion.IsShown.return_value = True
        self.btn_cerrar = mock.Mock()

    @property
    def cerrado(self):
        return self._cerrado

    @property
    def cancelado(self):
        return self._cancelado

    def Show(self):
        self.mostrada = True

    def Raise(self):
        self.elevada = True

    def estado(self, texto):
        self.estados.append(texto)

    def avanzar(self, porcentaje, frase):
        self.progreso(porcentaje)
        self.valores.append(frase.format(porcentaje=porcentaje))

    def terminar_espera(self, sonido):
        self.sonidos_finales.append(sonido)

    def progreso(self, porcentaje):
        self.progresos.append(porcentaje)

    def en_hilo_principal(self, funcion, *args):
        funcion(*args)

    def cerrar(self):
        self._cerrado = True
        self._cancelado.is_set.return_value = True


def _hilo_inmediato(objetivo, _nombre):
    hilo = mock.Mock()
    hilo.start.side_effect = lambda: objetivo()
    return hilo


class TestVentanaYtdlp(unittest.TestCase):
    """La lógica, sin ventanas: corre acá."""

    def _abrir(self, actualizar):
        from guyrapu.downloads import ytdlp_actualizar
        ventanas = []

        def fabrica(padre, titulo, con_novedades=True):
            ventana = VentanaFalsa()
            ventana.titulo = titulo
            ventana.con_novedades = con_novedades
            ventanas.append(ventana)
            return ventana

        frame = mock.Mock()
        frame._ventana_actualizar_ytdlp = None
        with mock.patch("guyrapu.ui.gui_actualizacion.DialogoActualizacion",
                        side_effect=fabrica), \
                mock.patch.object(ytdlp_actualizar, "actualizar_ytdlp",
                                  side_effect=actualizar), \
                mock.patch("guyrapu.core.diagnostico.crear_hilo",
                           side_effect=_hilo_inmediato):
            ventana_ytdlp.abrir_ventana_actualizacion(frame)
        return frame, ventanas[0]

    def test_abre_busca_y_pasa_el_texto_marcado(self):
        def actualizar(avisar=None, progreso=None, cancelar=None):
            return ("ya_al_dia", "1.0", "1.0")

        with con_pseudo(), \
                mock.patch("guyrapu.ui.gui_actualizacion.anunciar"):
            _frame, ventana = self._abrir(actualizar)
        self.assertTrue(ventana.mostrada)
        self.assertEqual(ventana.titulo, "[¡Actualizar yt-dlp!]")
        self.assertFalse(ventana.con_novedades)
        self.assertEqual(ventana.estados[0],
                         "[¡Buscando la última versión de yt-dlp.!]")
        self.assertIn("[¡yt-dlp ya está actualizado, versión 1.0.!]",
                      ventana.estados)
        self.assertEqual(ventana.progresos, [100])

    def test_aviso_y_progreso_propios_salen_marcados(self):
        def actualizar(avisar=None, progreso=None, cancelar=None):
            avisar("2.0")
            progreso(40)
            return ("ya_al_dia", "1.0", "1.0")

        with con_pseudo(), \
                mock.patch("guyrapu.ui.gui_actualizacion.anunciar"):
            _frame, ventana = self._abrir(actualizar)
        self.assertIn("[¡Hay una versión nueva de yt-dlp, la 2.0. "
                      "Descargando.!]", ventana.estados)
        self.assertIn(40, ventana.progresos)
        self.assertEqual(
            ventana.valores, ["[¡Descargando yt-dlp: 40 por ciento!]"])

    def test_segunda_apertura_enfoca_la_ya_abierta(self):
        def actualizar(avisar=None, progreso=None, cancelar=None):
            return ("ya_al_dia", "1.0", "1.0")

        frame, ventana = self._abrir(actualizar)
        self.assertFalse(ventana.elevada)
        with mock.patch("guyrapu.ui.gui_actualizacion.DialogoActualizacion",
                        side_effect=AssertionError("no debe crear otra")), \
                mock.patch("guyrapu.core.diagnostico.crear_hilo",
                           side_effect=_hilo_inmediato):
            ventana_ytdlp.abrir_ventana_actualizacion(frame)
        self.assertTrue(ventana.elevada)
        ventana.btn_cerrar.SetFocus.assert_called()

    def test_ventana_cerrada_permite_abrir_otra(self):
        def actualizar(avisar=None, progreso=None, cancelar=None):
            return ("ya_al_dia", "1.0", "1.0")

        frame, ventana = self._abrir(actualizar)
        ventana.cerrar()
        frame2, ventana2 = self._abrir(actualizar)
        self.assertIsNot(ventana, ventana2)
        self.assertTrue(ventana2.mostrada)

    def test_terminar_deja_la_barra_en_cero_si_falla_y_en_cien_si_no(self):
        ventana = VentanaFalsa()
        ventana_ytdlp._ActualizacionYtdlp(ventana)._terminar(
            "otro_fallo", "No se pudo actualizar yt-dlp.")
        self.assertEqual(ventana.progresos, [0])
        self.assertEqual(ventana.estados, ["No se pudo actualizar yt-dlp."])
        self.assertEqual(ventana.sonidos_finales, ["error"])
        ventana.btn_cerrar.SetFocus.assert_called_once()

        ventana = VentanaFalsa()
        ventana_ytdlp._ActualizacionYtdlp(ventana)._terminar(
            "actualizado", "yt-dlp se actualizó.")
        self.assertEqual(ventana.progresos, [100])
        self.assertEqual(ventana.estados, ["yt-dlp se actualizó."])
        self.assertEqual(ventana.sonidos_finales, ["listo"])
        ventana.btn_cerrar.SetFocus.assert_called_once()


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPseudoVentanaYtdlp(unittest.TestCase):
    """Pseudotraducción de la ventana real."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        from guyrapu.downloads import ytdlp_actualizar

        def actualizar(avisar=None, progreso=None, cancelar=None):
            avisar("2.0")
            progreso(40)
            return ("ya_al_dia", "1.0", "1.0")

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        with con_pseudo(), \
                mock.patch.object(ytdlp_actualizar, "actualizar_ytdlp",
                                  side_effect=actualizar), \
                mock.patch("guyrapu.core.diagnostico.crear_hilo",
                           side_effect=_hilo_inmediato), \
                mock.patch("guyrapu.ui.gui_actualizacion.anunciar"):
            ventana_ytdlp.abrir_ventana_actualizacion(frame)
            ventana = frame._ventana_actualizar_ytdlp
            self.addCleanup(destruir, ventana)
            self.assertEqual(ventana.GetClientSize().height, 320)
            sin_marcar = textos_sin_marcar(ventana)
        self.assertEqual([], sin_marcar)


if __name__ == "__main__":
    unittest.main()
