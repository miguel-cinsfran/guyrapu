# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El diálogo de Preferencias conserva su ancho al recorrer las categorías.

Abre ventanas en español y en inglés, con una voz, una salida y un modelo
de nombre largo, y recorre las veintiuna páginas.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.ai import protocolos
from guyrapu.core import config, diagnostico
from guyrapu.ui import (filas_ajuste_dibujo, gui_preferencias, preferencias_ia,
                        preferencias_ia_clave, preferencias_transmision, tema)
from guyrapu.ui.tema import _T
from guyrapu.voice import motores
from guyrapu.voice import reproductor_pcm
from tests.letras_acceso import ingles
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, pagina_por_titulo


class _HiloQueNoCorre:
    def start(self):
        pass


def _catalogo_largo(modelo):
    base = "https://generativelanguage.googleapis.com/v1beta"
    return {
        "version": catalogo.VERSION,
        "fecha": "2026-12-29",
        "proveedores": {
            "google": {
                "nombre": "Google",
                "modelos": [{
                    "id": modelo,
                    "nombre": modelo,
                    "protocolo": protocolos.GEMINI,
                    "base": base,
                }],
            },
        },
    }


class TestAnchoDePreferencias(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        self.voz = "V" + "o" * 79
        self.salida = "S" + "a" * 79
        self.modelo = "M" + "o" * 79
        texto = config._CONFIG_FALLBACK.replace(
            "modelo =\n", f"modelo = {self.modelo}\n", 1)
        (self.ruta / "config.ini").write_text(texto, encoding="utf-8")
        self.configuracion = {
            "motor": "sapi",
            "voz": self.voz,
            "voz_secundaria": self.voz,
            "voz_respaldo": self.voz,
            "voz_respaldo_secundaria": self.voz,
            "salida_voz": self.salida,
            "musica_salida": self.salida,
            "musica_salida_nombre": self.salida,
        }

    def _recorrer(self, idioma):
        with redirigir_rutas(self.ruta):
            parches = [
                mock.patch.object(
                    motores, "listar_voces", return_value=[self.voz]),
                mock.patch.object(
                    reproductor_pcm, "listar_salidas",
                    return_value=[self.salida]),
                mock.patch.object(
                    preferencias_ia_clave.claves, "leer", return_value=""),
                mock.patch.object(
                    preferencias_ia.catalogo, "cargar",
                    return_value=_catalogo_largo(self.modelo)),
                mock.patch.object(
                    diagnostico, "crear_hilo",
                    side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
                mock.patch.object(
                    preferencias_transmision, "_crear_hilo",
                    side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
            ]
            for parche in parches:
                parche.start()
            try:
                with idioma():
                    dialogo = gui_preferencias.PreferenciasDialog(
                        None, self.configuracion, perezosa=True)
                    try:
                        dialogo.ShowWithoutActivating()
                        dialogo.Layout()
                        wx.Yield()
                        ancho_inicial, alto_inicial = dialogo.GetSize()
                        for indice in range(dialogo.nb.GetPageCount()):
                            dialogo.nb.SetSelection(indice)
                            dialogo.nb.GetParent().Layout()
                            wx.Yield()
                            titulo = dialogo.nb.GetPageText(indice)
                            panel = dialogo._libro_perezoso._paneles[indice]
                            necesario = panel.GetSizer().GetMinSize().width
                            ancho, alto = dialogo.GetSize()
                            self.assertEqual(
                                alto, alto_inicial,
                                f"La página {titulo} cambió el alto")
                            if ancho != ancho_inicial:
                                self.fail(
                                    f"La página {titulo} lo cambió: pidió "
                                    f"{necesario} px y el ancho pasó de "
                                    f"{ancho_inicial} a {ancho}")
                    finally:
                        destruir(dialogo)
            finally:
                for parche in reversed(parches):
                    parche.stop()

    def test_conserva_el_ancho_al_recorrer_las_veintiuna_paginas(self):
        self._recorrer(contextlib.nullcontext)

    def test_en_ingles_conserva_el_ancho_al_recorrer_las_veintiuna_paginas(self):
        self._recorrer(ingles)

    @contextlib.contextmanager
    def _abierto(self):
        parches = [
            mock.patch.object(motores, "listar_voces", return_value=[self.voz]),
            mock.patch.object(reproductor_pcm, "listar_salidas",
                              return_value=[self.salida]),
            mock.patch.object(preferencias_ia_clave.claves, "leer",
                              return_value=""),
            mock.patch.object(preferencias_ia.catalogo, "cargar",
                              return_value=_catalogo_largo(self.modelo)),
            mock.patch.object(diagnostico, "crear_hilo",
                              side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
            mock.patch.object(preferencias_transmision, "_crear_hilo",
                              side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
        ]
        for parche in parches:
            parche.start()
        try:
            with redirigir_rutas(self.ruta):
                dialogo = gui_preferencias.PreferenciasDialog(
                    None, self.configuracion, perezosa=True)
                try:
                    dialogo.ShowWithoutActivating()
                    dialogo.Layout()
                    wx.Yield()
                    yield dialogo
                finally:
                    destruir(dialogo)
        finally:
            for parche in reversed(parches):
                parche.stop()

    def _elegir(self, dialogo, titulo):
        indice = next(i for i in range(dialogo.nb.GetPageCount())
                      if dialogo.nb.GetPageText(i) == titulo)
        dialogo.nb.SetSelection(indice)
        dialogo.nb.GetParent().Layout()
        wx.Yield()
        pagina = pagina_por_titulo(dialogo, titulo)
        pagina.Layout()
        wx.Yield()
        return pagina

    def test_el_pie_mide_lo_mismo_que_la_lista_al_abrir(self):
        with self._abierto() as dialogo:
            lista = dialogo.lista_categorias
            pie = dialogo.FindWindowByName("PieDeColumna")
            wx.Yield()
            self.assertEqual(pie.GetSize().width, lista.GetSize().width)

    def test_el_pie_no_pide_acomodo_al_padre_si_la_lista_cambia_de_ancho(self):
        with self._abierto() as dialogo:
            lista = dialogo.lista_categorias
            pie = dialogo.FindWindowByName("PieDeColumna")
            padre = pie.GetParent()
            ancho = lista.GetSize().width
            alto = lista.GetSize().height
            pedidos = []
            with mock.patch.object(
                    padre, "Layout", side_effect=lambda: pedidos.append(True)):
                for nuevo in (ancho - 40, ancho - 80, ancho):
                    lista.SetSize((nuevo, alto))
                    wx.Yield()
                    self.assertEqual(pie.GetSize().width, nuevo)
            self.assertEqual(pedidos, [])

    def test_p2_el_pie_tiene_fondo_de_tarjeta_y_cancelar_termina_en_su_borde(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                with self._abierto() as dialogo:
                    panel = dialogo.FindWindowByName("PanelPreferencias")
                    lista = dialogo.lista_categorias
                    ancho, alto = panel.GetClientSize()
                    bitmap = wx.Bitmap(ancho, alto)
                    dc = wx.MemoryDC(bitmap)
                    dc.SetBackground(wx.Brush(wx.Colour(255, 0, 255)))
                    dc.Clear()
                    gc = wx.GraphicsContext.Create(dc)
                    panel._pintar_skin(dc, gc, panel.GetClientSize())
                    del gc
                    dc.SelectObject(wx.NullBitmap)
                    imagen = bitmap.ConvertToImage()
                    y = dialogo.nb.GetPosition().y + dialogo.nb.GetSize().height
                    x_columna = lista.GetSize().width
                    derecha = (imagen.GetRed(ancho - 4, y + 8),
                               imagen.GetGreen(ancho - 4, y + 8),
                               imagen.GetBlue(ancho - 4, y + 8))
                    self.assertEqual(derecha, (_T.field.Red(),
                                               _T.field.Green(),
                                               _T.field.Blue()))
                    izquierda = (imagen.GetRed(2, y + 8),
                                 imagen.GetGreen(2, y + 8),
                                 imagen.GetBlue(2, y + 8))
                    self.assertNotEqual(izquierda, derecha)
                    x_linea = min(ancho - 2, x_columna + 20)
                    filas = [
                        (imagen.GetRed(x_linea, yy),
                         imagen.GetGreen(x_linea, yy),
                         imagen.GetBlue(x_linea, yy))
                        for yy in range(y - 2, y + 3)]
                    borde = (_T.edge.Red(), _T.edge.Green(), _T.edge.Blue())
                    self.assertTrue(any(
                        all(abs(a - b) <= 8 for a, b in zip(fila, borde))
                        for fila in filas), filas)

                    guardar = dialogo.FindWindowByName("GuardarPreferencias")
                    cancelar = dialogo.FindWindowByName("CancelarPreferencias")
                    self.assertLess(guardar.GetPosition().x,
                                    cancelar.GetPosition().x)
                    self.assertEqual(guardar.GetPosition().y,
                                     cancelar.GetPosition().y)
                    self.assertEqual(guardar.GetSize().height,
                                     guardar.FromDIP(36))
                    self.assertEqual(cancelar.GetSize().height,
                                     cancelar.FromDIP(36))
                    self.assertEqual(
                        cancelar.GetPosition().x - (
                            guardar.GetPosition().x + guardar.GetSize().width),
                        8)
                    for titulo in ("General", "Voces"):
                        pagina = self._elegir(dialogo, titulo)
                        estado = pagina._filas_ajuste
                        superficies = [
                            filas_ajuste_dibujo.rect_superficie(
                                pagina, estado, grupo)
                            for grupo in estado.grupos]
                        superficies = [s for s in superficies if s is not None]
                        self.assertTrue(superficies, titulo)
                        borde_tarjeta = max(s.x + s.width for s in superficies)
                        derecho_tarjeta = pagina.ClientToScreen(
                            wx.Point(borde_tarjeta, 0)).x
                        derecho_cancelar = cancelar.ClientToScreen(
                            wx.Point(cancelar.GetSize().width, 0)).x
                        self.assertEqual(derecho_cancelar, derecho_tarjeta,
                                         titulo)
        with self.subTest("alto contraste"):
            with mock.patch.object(tema, "ALTO_CONTRASTE", True):
                with self._abierto() as dialogo:
                    panel = dialogo.FindWindowByName("PanelPreferencias")
                    ancho, alto = panel.GetClientSize()
                    bitmap = wx.Bitmap(ancho, alto)
                    dc = wx.MemoryDC(bitmap)
                    dc.SetBackground(wx.Brush(wx.Colour(255, 0, 255)))
                    dc.Clear()
                    gc = wx.GraphicsContext.Create(dc)
                    panel._pintar_skin(dc, gc, panel.GetClientSize())
                    del gc
                    dc.SelectObject(wx.NullBitmap)
                    imagen = bitmap.ConvertToImage()
                    self.assertEqual(
                        (imagen.GetRed(ancho - 4, alto - 4),
                         imagen.GetGreen(ancho - 4, alto - 4),
                         imagen.GetBlue(ancho - 4, alto - 4)),
                        (255, 0, 255))


if __name__ == "__main__":
    unittest.main()
