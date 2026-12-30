# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las barritas de la fila que suena, salvo la lista real de wx."""

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.ui import tema
from guyrapu.ui.skin import barritas, movimiento

try:
    import wx
    from tests.ventanas_prueba import app_de_prueba, destruir
    _HAY_WX = True
except Exception:
    wx = None
    _HAY_WX = False


class _Tamano:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class _Icono:
    def __init__(self, x=14, y=3, ancho=16, alto=16):
        self.left = x
        self.top = y
        self.width = ancho
        self.height = alto
        self.right = x + ancho
        self.bottom = y + alto


class _Lista:
    def __init__(self, filas):
        self.filas = list(filas)
        self.visible = True
        self.padre = None
        self.invalidados = []
        self.tamano = _Tamano(200, 100)

    def GetCount(self):
        return len(self.filas)

    def IsShownOnScreen(self):
        return self.visible

    def GetTopLevelParent(self):
        return self.padre

    def GetClientSize(self):
        return self.tamano

    def RefreshRect(self, rect, borrar=True):
        self.invalidados.append(
            (rect.left, rect.top, rect.width, rect.height, borrar))


class _Timer:
    instancias = []

    def __init__(self, lista, manejador):
        self.lista = lista
        self.manejador = manejador
        self.ms = None
        self.corriendo = False
        _Timer.instancias.append(self)

    def Start(self, ms):
        self.ms = ms
        self.corriendo = True

    def Stop(self):
        self.corriendo = False

    def IsRunning(self):
        return self.corriendo

    def latir(self):
        self.manejador()


def _fila(marca="barras"):
    return SimpleNamespace(marca=marca)


class TestAlturas(unittest.TestCase):

    def test_p1_tres_alturas_de_0_25_a_1(self):
        for ms in range(0, 3300, 37):
            alturas = barritas.alturas(ms)
            self.assertEqual(len(alturas), 3)
            for altura in alturas:
                self.assertGreaterEqual(altura, 0.25)
                self.assertLessEqual(altura, 1.0)

    def test_cada_barra_lleva_su_periodo(self):
        for indice, periodo in enumerate((700, 900, 1100)):
            for ms in (0.0, 123.4, 500.0, 987.6):
                self.assertAlmostEqual(
                    barritas.alturas(ms)[indice],
                    barritas.alturas(ms + periodo)[indice], places=9)

    def test_p3_quietas_valen_0_5_0_9_y_0_65(self):
        self.assertEqual(barritas.QUIETAS, (0.5, 0.9, 0.65))
        self.assertEqual(len(set(barritas.QUIETAS)), 3)


class TestReloj(unittest.TestCase):

    def setUp(self):
        _Timer.instancias = []
        self.rects = {0: _Icono(0, 0, 200, 20),
                      1: _Icono(0, 20, 200, 20)}
        parches = (
            mock.patch.object(barritas, "_temporizador", _Timer),
            mock.patch.object(
                barritas, "_rect_de_fila", lambda lista, i: self.rects[i]),
            mock.patch.object(movimiento, "activo", return_value=True),
            mock.patch.object(tema, "ALTO_CONTRASTE", False),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.reloj = [100.0]

    def _lista(self, filas=(_fila(),)):
        lista = _Lista(filas)
        lista._fila_skin = lambda indice: lista.filas[indice]
        return lista

    def _barritas(self, lista):
        return barritas.Barritas(lista, reloj=lambda: self.reloj[0])

    def test_p1_el_reloj_corre_y_un_cuadro_repinta_solo_el_icono(self):
        lista = self._lista()
        barras = self._barritas(lista)
        icono = _Icono()
        barras.mostrar(0, icono)
        self.assertEqual(len(_Timer.instancias), 1)
        timer = _Timer.instancias[0]
        self.assertEqual(timer.ms, 80)
        self.assertTrue(timer.IsRunning())
        timer.latir()
        self.assertEqual(lista.invalidados, [(14, 3, 16, 16, False)])
        barras.mostrar(0, icono)
        self.assertEqual(len(_Timer.instancias), 1)

    def test_p2_no_hay_reloj_con_animaciones_apagadas_contraste_oculto_o_minimizado(
            self):
        casos = (
            ("animaciones", lambda lista: mock.patch.object(
                movimiento, "activo", return_value=False)),
            ("contraste", lambda lista: mock.patch.object(
                tema, "ALTO_CONTRASTE", True)),
            ("oculta", lambda lista: mock.patch.object(
                lista, "visible", False)),
            ("minimizada", lambda lista: mock.patch.object(
                lista, "padre",
                SimpleNamespace(IsIconized=lambda: True))),
        )
        for nombre, cambiar in casos:
            with self.subTest(nombre=nombre):
                _Timer.instancias = []
                lista = self._lista()
                barras = self._barritas(lista)
                with cambiar(lista):
                    barras.mostrar(0, _Icono())
                self.assertEqual(_Timer.instancias, [])
                self.assertIsNone(barras._timer)

    def test_p2_el_reloj_se_frena_cuando_la_fila_sale_de_la_vista(self):
        lista = self._lista()
        barras = self._barritas(lista)
        barras.mostrar(0, _Icono())
        timer = _Timer.instancias[0]
        self.assertTrue(timer.IsRunning())
        self.rects[0] = _Icono(0, -20, 200, 20)
        timer.latir()
        self.assertFalse(timer.IsRunning())
        self.assertEqual(lista.invalidados, [])

    def test_p2_el_reloj_se_frena_al_minimizar_u_ocultar(self):
        for cambiar in (
                lambda lista: setattr(lista, "visible", False),
                lambda lista: setattr(
                    lista, "padre",
                    SimpleNamespace(IsIconized=lambda: True))):
            with self.subTest(caso=cambiar):
                _Timer.instancias = []
                lista = self._lista()
                barras = self._barritas(lista)
                barras.mostrar(0, _Icono())
                timer = _Timer.instancias[0]
                self.assertTrue(timer.IsRunning())
                cambiar(lista)
                timer.latir()
                self.assertFalse(timer.IsRunning())

    def test_p5_pausar_ocultar_cerrar_y_vaciar_detienen_y_volver_a_sonar_arranca(
            self):
        lista = self._lista()
        barras = self._barritas(lista)
        barras.mostrar(0, _Icono())
        timer = _Timer.instancias[0]
        self.assertTrue(timer.IsRunning())
        lista.filas[0] = _fila("pause")
        timer.latir()
        self.assertFalse(timer.IsRunning())
        lista.filas[0] = _fila("barras")
        barras.mostrar(0, _Icono())
        self.assertTrue(timer.IsRunning())
        barras.ocultar(0)
        self.assertFalse(timer.IsRunning())
        barras.mostrar(0, _Icono())
        self.assertTrue(timer.IsRunning())
        lista.filas.clear()
        timer.latir()
        self.assertFalse(timer.IsRunning())

    def test_cambiar_de_cancion_cambia_el_indice_y_reinicia(self):
        lista = self._lista((_fila(), _fila()))
        barras = self._barritas(lista)
        barras.mostrar(0, _Icono(14, 3))
        timer = _Timer.instancias[0]
        self.assertTrue(timer.IsRunning())
        barras.mostrar(1, _Icono(14, 63))
        self.assertEqual(barras._indice, 1)
        self.assertTrue(timer.IsRunning())
        timer.latir()
        self.assertEqual(lista.invalidados, [(14, 63, 16, 16, False)])

    def test_cerrar_detiene_y_suelta_el_temporizador(self):
        lista = self._lista()
        barras = self._barritas(lista)
        barras.mostrar(0, _Icono())
        timer = _Timer.instancias[0]
        barras.cerrar()
        self.assertFalse(timer.IsRunning())
        self.assertIsNone(barras._timer)
        barras.mostrar(0, _Icono())
        self.assertIsNone(barras._timer)

    def test_el_evento_de_destruccion_cierra_las_barras(self):
        lista = self._lista()
        barras = self._barritas(lista)
        barras.mostrar(0, _Icono())
        timer = _Timer.instancias[0]
        evento = SimpleNamespace(Skip=mock.Mock())
        barras._al_destruir(evento)
        evento.Skip.assert_called_once_with()
        self.assertFalse(timer.IsRunning())
        self.assertTrue(barras._cerrado)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestBarritasConListaReal(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_destruir_la_lista_cierra_y_mostrar_no_arranca_nada(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        lista = wx.ListBox(marco)
        barras = barritas.Barritas(lista)
        lista.Destroy()
        wx.SafeYield()
        with mock.patch.object(movimiento, "activo", return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            barras.mostrar(0, wx.Rect(0, 0, 16, 16))
        self.assertTrue(barras._cerrado)
        self.assertIsNone(barras._timer)


if __name__ == "__main__":
    unittest.main()
