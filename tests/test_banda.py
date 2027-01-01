# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la banda de estado común."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import banda, tema
from guyrapu.ui.banda_musica import BandaMusica
from guyrapu.ui.skin import iconos_riel
from tests.ventanas_prueba import app_de_prueba, destruir


class _ControlMusica:

    _config = {}

    def estado(self):
        return None

    def tiempo_ms(self):
        return None

    def silenciada(self):
        return False


class TestBanda(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, icono="broadcast", ancho=400, alto=76):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = banda.Banda(marco, icono)
        self.addCleanup(destruir, panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(panel, 0, wx.EXPAND)
        marco.SetSizer(caja)
        marco.SetClientSize((ancho, alto))
        marco.Layout()
        return marco, panel

    def _capturar(self, panel, ancho=400, alto=76, avance=None):
        bitmap = wx.Bitmap(ancho, alto)
        dc = wx.MemoryDC(bitmap)
        dc.SetBackground(wx.Brush(panel.GetParent().GetBackgroundColour()))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        panel._pintar_skin(dc, gc, wx.Size(ancho, alto))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return bitmap.ConvertToImage()

    def _pixel(self, imagen, x, y):
        return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                imagen.GetBlue(x, y))

    def _gris_circulo(self, panel, tono):
        panel.poner("Título", "Detalle", tono=tono)
        imagen = self._capturar(panel)
        x0 = panel.FromDIP(20)
        y0 = (76 - 44) // 2
        return tuple(self._pixel(imagen, x, y)[0]
                     for y in range(y0, y0 + 44)
                     for x in range(x0, x0 + 44))

    def test_alto_minimo_es_76_o_lo_que_piden_los_dos_renglones(self):
        _marco, panel = self._crear()
        panel.poner("Título", "Detalle")
        alto = panel.GetMinSize().height
        self.assertGreaterEqual(alto, panel.FromDIP(76))
        panel.poner("Título", "")
        self.assertEqual(panel.GetMinSize().height, alto)

    def test_poner_repinta_solo_si_cambia_algo_de_lo_que_muestra(self):
        _marco, panel = self._crear()
        panel.poner("Título", "Detalle", 0.25, banda.NORMAL)
        with mock.patch.object(panel, "Refresh") as refrescar:
            panel.poner("Título", "Detalle", 0.25, banda.NORMAL)
            refrescar.assert_not_called()
            panel.poner("Título", "Detalle", 0.5, banda.NORMAL)
            refrescar.assert_called_once_with(False)
        with mock.patch.object(panel, "Refresh") as refrescar:
            panel.poner("Título", "Detalle", 0.5, banda.NORMAL)
            refrescar.assert_not_called()
            panel.poner("Título", "Detalle", 0.5, banda.VIVO)
            refrescar.assert_called_once_with(False)
        with mock.patch.object(panel, "Refresh") as refrescar:
            panel.poner("Otro", "Detalle", 0.5, banda.VIVO)
            refrescar.assert_called_once_with(False)

    def test_la_banda_no_agrega_ningun_reloj(self):
        with mock.patch.object(banda.wx, "Timer") as temporizador:
            _marco, panel = self._crear()
        temporizador.assert_not_called()
        self.assertFalse(hasattr(panel, "_timer"))

    def test_p4_el_circulo_empieza_en_el_margen_comun(self):
        from guyrapu.ui import formulario
        self.assertEqual(banda.MARGEN, formulario.MARGEN)

    def test_la_banda_no_recibe_el_foco(self):
        _marco, panel = self._crear()
        self.assertFalse(panel.AcceptsFocus())
        self.assertFalse(panel.AcceptsFocusFromKeyboard())
        self.assertFalse(panel.AcceptsFocusRecursively())

    def test_los_dos_textos_son_de_la_ventana_con_el_contenido_completo(self):
        _marco, panel = self._crear(ancho=320)
        titulo = "Un título muy largo para la banda " * 8
        detalle = "Un detalle muy largo para la banda " * 8
        panel.poner(titulo, detalle)
        panel.SetSize((320, 76))
        panel.ajustar_textos()
        textos = [hijo for hijo in panel.GetChildren()
                  if isinstance(hijo, wx.StaticText)]
        self.assertEqual(len(textos), 2)
        self.assertEqual(panel._titular.GetName(), titulo)
        self.assertEqual(panel._detalle.GetName(), detalle)
        self.assertNotEqual(panel._titular.GetLabel(), titulo)
        self.assertNotEqual(panel._detalle.GetLabel(), detalle)
        self.assertTrue(panel._titular.GetLabel().endswith(("...", "…")))
        self.assertTrue(panel._detalle.GetLabel().endswith(("...", "…")))

    def test_los_textos_declaran_el_fondo_de_la_banda(self):
        # En alto contraste mandan los colores del sistema.
        if tema.ALTO_CONTRASTE:
            self.skipTest("alto contraste")
        _marco, panel = self._crear()
        for texto in (panel._titular, panel._detalle):
            self.assertEqual(texto.GetBackgroundColour(), panel.GetBackgroundColour())

    def test_los_cuatro_tonos_se_distinguen_en_gris_y_tienen_su_dibujo(self):
        _marco, panel = self._crear()
        imagenes = [self._gris_circulo(panel, tono)
                    for tono in (banda.NORMAL, banda.VIVO, banda.AVISO,
                                 banda.APAGADO)]
        self.assertEqual(len(set(imagenes)), 4)
        colores = {
            banda.NORMAL: (0x15, 0x54, 0x50),
            banda.VIVO: (0x5C, 0xCF, 0xC0),
            banda.AVISO: (0xFF, 0x8F, 0x85),
            banda.APAGADO: (0x0A, 0x36, 0x34),
        }
        x = panel.FromDIP(banda.MARGEN) + panel.FromDIP(4)
        y = 38
        for tono, esperado in colores.items():
            with self.subTest(tono=tono):
                panel.poner("Título", "Detalle", tono=tono)
                imagen = self._capturar(panel)
                self.assertEqual(self._pixel(imagen, x, y), esperado)

    def test_el_icono_de_aviso_existe(self):
        bitmap = iconos_riel.icono("warning", tema._T.rail, 24)
        self.assertEqual(bitmap.GetWidth(), 24)
        self.assertEqual(bitmap.GetHeight(), 24)

    def test_la_barra_de_avance_va_en_el_borde_de_abajo(self):
        _marco, panel = self._crear()
        panel.poner("Título", "", avance=0.5, tono=banda.VIVO)
        imagen = self._capturar(panel)
        y = 76 - 2
        self.assertEqual(self._pixel(imagen, 10, y), (0x5C, 0xCF, 0xC0))
        self.assertEqual(self._pixel(imagen, 390, y), (0x15, 0x54, 0x50))
        panel.poner("Título", "", avance=None, tono=banda.VIVO)
        imagen = self._capturar(panel)
        self.assertEqual(self._pixel(imagen, 10, y), (0x0A, 0x36, 0x34))

    def test_si_la_lamina_falla_la_banda_queda_sin_rama(self):
        _marco, panel = self._crear()
        panel.poner("Título", "")

        def sin_lamina(*_args):
            # Una excepción ya creada, guardada en el doble, retiene el lienzo
            # hasta el cierre y el proceso muere al soltarlo.
            raise OSError("sin lámina")

        with mock.patch.object(banda.laminas, "mapa", sin_lamina):
            imagen = self._capturar(panel)
        self.assertEqual(self._pixel(imagen, 390, 10), (0x0A, 0x36, 0x34))

    def test_sin_rama_el_texto_llega_al_margen_derecho(self):
        _marco, panel = self._crear(ancho=700)
        panel.poner("Título muy largo " * 12, "Detalle muy largo " * 12)
        ancho = panel.GetClientSize().width
        for texto in (panel._titular, panel._detalle):
            self.assertEqual(ancho - panel.FromDIP(banda.MARGEN) - 1,
                             texto.GetRect().GetRight())

    def test_solo_la_banda_de_musica_dibuja_la_rama(self):
        self.assertFalse(banda.Banda.CON_RAMA)
        self.assertTrue(BandaMusica.CON_RAMA)
        _marco, panel = self._crear(ancho=960)
        panel.poner("Título", "")
        with mock.patch.object(banda.laminas, "mapa") as mapa:
            self._capturar(panel, 960, 76)
        mapa.assert_not_called()
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        musica = BandaMusica(marco, _ControlMusica())
        self.addCleanup(destruir, musica)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(musica, 0, wx.EXPAND)
        marco.SetSizer(caja)
        marco.SetClientSize((musica.FromDIP(960), musica.FromDIP(88)))
        marco.Layout()
        ancho = musica.FromDIP(960)
        self.assertTrue(musica._debe_dibujar_rama(ancho))
        with mock.patch.object(
                banda.laminas, "mapa", wraps=banda.laminas.mapa) as mapa:
            self._capturar(musica, ancho, musica.FromDIP(88))
        mapa.assert_called()

    def test_con_alto_contraste_mandan_los_colores_del_sistema_sin_circulo(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            _marco, panel = self._crear()
            panel.poner("Título muy largo " * 8, "Detalle muy largo " * 8)
            self.assertFalse(panel.UseBackgroundColour())
            self.assertFalse(panel._titular.UseForegroundColour())
            self.assertFalse(panel._detalle.UseForegroundColour())
            self.assertEqual(panel._titular.GetName(), "Título muy largo " * 8)
            with mock.patch.object(banda.laminas, "mapa") as mapa:
                imagen = self._capturar(panel)
            mapa.assert_not_called()
        colores = {
            self._pixel(imagen, x, y)
            for y in range(76) for x in range(400)
        }
        self.assertEqual(len(colores), 1)


if __name__ == "__main__":
    unittest.main()
