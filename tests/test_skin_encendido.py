# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del encendido temporal de las filas del chat, salvo la lista real de wx."""

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.core.config import TIPO_TEXTO
from guyrapu.ui import tema
from guyrapu.ui.lista_chat import MensajeChat
from guyrapu.ui.skin import encendido, movimiento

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


class _Rect:
    def __init__(self, indice, ancho=200, alto=20):
        self.left = 0
        self.top = indice * alto
        self.right = ancho
        self.bottom = self.top + alto


class _Lista:
    def __init__(self, claves):
        self.claves = list(claves)
        self.visible = True
        self.padre = None
        self.invalidados = []
        self.tamano = _Tamano(200, 100)

    def GetCount(self):
        return len(self.claves)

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


def _mensaje(identificador="1", texto="hola", autor="Ana"):
    return MensajeChat("youtube", autor, identificador, texto, "12:00",
                       TIPO_TEXTO, "")


def _rect_fila(_lista, indice):
    return _Rect(indice)


class TestEncendido(unittest.TestCase):

    def setUp(self):
        _Timer.instancias = []
        parches = (
            mock.patch.object(encendido, "_temporizador", _Timer),
            mock.patch.object(encendido, "_rect_de_fila", _rect_fila),
            mock.patch.object(movimiento, "activo", return_value=True),
            mock.patch.object(tema, "ALTO_CONTRASTE", False),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.reloj = [100.0]

    def _encendido(self, lista):
        return encendido.Encendido(
            lista, lambda indice: lista.claves[indice],
            reloj=lambda: self.reloj[0])

    def test_p1_de_uno_a_cero_en_600_ms_con_caida(self):
        clave = _mensaje()
        lista = _Lista([clave])
        enc = self._encendido(lista)
        self.assertTrue(enc.encender(clave))
        self.assertEqual(enc.cuanto(0), 1.0)
        self.reloj[0] += 0.3
        self.assertAlmostEqual(enc.cuanto(0), 0.25)
        self.reloj[0] += 0.3
        self.assertEqual(enc.cuanto(0), 0.0)
        self.reloj[0] += 1.0
        self.assertEqual(enc.cuanto(0), 0.0)

    def test_p3_cuatro_encendidas_y_la_quinta_espera(self):
        claves = [_mensaje(str(n)) for n in range(6)]
        lista = _Lista(claves)
        enc = self._encendido(lista)
        for clave in claves[:4]:
            self.assertTrue(enc.encender(clave))
        self.assertFalse(enc.encender(claves[4]))
        self.assertFalse(enc.encender(claves[5]))
        self.assertEqual(
            sum(enc.cuanto(i) > 0 for i in range(len(claves))), 4)
        self.assertEqual(len(_Timer.instancias), 1)
        self.assertEqual(_Timer.instancias[0].ms, 60)
        self.reloj[0] += 0.6
        _Timer.instancias[0].latir()
        self.assertTrue(enc.encender(claves[4]))
        self.assertTrue(enc.encender(claves[5]))
        self.assertEqual(
            sum(enc.cuanto(i) > 0 for i in range(len(claves))), 2)
        self.assertEqual(len(_Timer.instancias), 1)

    def test_p4_sin_mensajes_no_queda_temporizador_corriendo(self):
        clave = _mensaje()
        lista = _Lista([clave])
        enc = self._encendido(lista)
        self.assertIsNone(enc._timer)
        enc.encender(clave)
        timer = _Timer.instancias[0]
        self.assertTrue(timer.IsRunning())
        self.reloj[0] += 0.6
        timer.latir()
        self.assertFalse(timer.IsRunning())
        self.assertEqual(enc._encendidos, {})
        self.assertFalse(enc.encender(None))

    def test_p5_no_enciende_con_animaciones_apagadas_contraste_o_oculta(self):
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
                clave = _mensaje()
                lista = _Lista([clave])
                enc = self._encendido(lista)
                with cambiar(lista):
                    self.assertFalse(enc.encender(clave))
                self.assertEqual(enc.cuanto(0), 0.0)
                self.assertEqual(_Timer.instancias, [])

    def test_la_fila_vacia_nunca_se_enciende(self):
        clave = _mensaje()
        lista = _Lista([None, clave])
        enc = self._encendido(lista)
        self.assertFalse(enc.encender(None))
        self.assertEqual(enc.cuanto(0), 0.0)
        self.assertTrue(enc.encender(clave))
        self.assertEqual(enc.cuanto(1), 1.0)
        self.assertEqual(enc.cuanto(0), 0.0)

    def test_la_identidad_manda_y_no_la_igualdad(self):
        uno = _mensaje("1", "hola")
        otro = _mensaje("1", "hola")
        self.assertEqual(uno, otro)
        self.assertIsNot(uno, otro)
        lista = _Lista([uno, otro])
        enc = self._encendido(lista)
        self.assertTrue(enc.encender(uno))
        self.assertEqual(enc.cuanto(0), 1.0)
        self.assertEqual(enc.cuanto(1), 0.0)
        self.assertTrue(enc.encender(otro))
        self.assertEqual(enc.cuanto(0), 1.0)
        self.assertEqual(enc.cuanto(1), 1.0)

    def test_con_501_la_encendida_sigue_siendo_la_nueva_al_borrar_la_primera(self):
        claves = [_mensaje(str(n)) for n in range(501)]
        lista = _Lista(claves)
        lista.tamano = _Tamano(200, 20000)
        enc = self._encendido(lista)
        nueva = claves[-1]
        self.assertTrue(enc.encender(nueva))
        self.assertEqual(enc.cuanto(500), 1.0)
        lista.claves.pop(0)
        self.assertEqual(enc.cuanto(500 - 1), 1.0)
        self.reloj[0] += 0.06
        _Timer.instancias[0].latir()
        self.assertEqual(lista.invalidados, [(0, 499 * 20, 200, 20, False)])

    def test_cada_paso_invalida_solo_lo_visible_sin_borrar_y_reubica(self):
        claves = [_mensaje(str(n)) for n in range(20)]
        lista = _Lista(claves)
        enc = self._encendido(lista)
        self.assertTrue(enc.encender(claves[2]))
        self.assertTrue(enc.encender(claves[10]))
        self.reloj[0] += 0.06
        _Timer.instancias[0].latir()
        self.assertEqual(lista.invalidados, [(0, 40, 200, 20, False)])
        lista.claves.pop(0)
        del lista.invalidados[:]
        self.reloj[0] += 0.06
        _Timer.instancias[0].latir()
        self.assertEqual(lista.invalidados, [(0, 20, 200, 20, False)])
        del lista.invalidados[:]
        self.reloj[0] = 100.6
        _Timer.instancias[0].latir()
        self.assertEqual(lista.invalidados, [(0, 20, 200, 20, False)])
        self.assertEqual(enc._encendidos, {})
        self.assertFalse(_Timer.instancias[0].IsRunning())
        self.assertEqual(enc.cuanto(1), 0.0)

    def test_vaciar_y_cerrar_olvidan_y_detienen(self):
        clave = _mensaje()
        lista = _Lista([clave])
        enc = self._encendido(lista)
        enc.encender(clave)
        timer = _Timer.instancias[0]
        enc.vaciar()
        self.assertEqual(enc.cuanto(0), 0.0)
        self.assertEqual(enc._encendidos, {})
        self.assertFalse(timer.IsRunning())
        self.assertTrue(enc.encender(clave))
        self.assertTrue(timer.IsRunning())
        enc.cerrar()
        self.assertEqual(enc._encendidos, {})
        self.assertFalse(timer.IsRunning())
        self.assertIsNone(enc._timer)
        self.assertFalse(enc.encender(clave))
        self.assertEqual(enc.cuanto(0), 0.0)

    def test_el_evento_de_destruccion_cierra_el_encendido(self):
        clave = _mensaje()
        lista = _Lista([clave])
        enc = self._encendido(lista)
        enc.encender(clave)
        timer = _Timer.instancias[0]
        evento = SimpleNamespace(Skip=mock.Mock())
        enc._al_destruir(evento)
        evento.Skip.assert_called_once_with()
        self.assertFalse(timer.IsRunning())
        self.assertFalse(enc.encender(clave))


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestEncendidoConListaReal(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_destruir_la_lista_cierra_y_encender_no_arranca_nada(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        lista = wx.ListBox(marco)
        clave = _mensaje()
        enc = encendido.Encendido(lista, lambda indice: clave)
        lista.Destroy()
        wx.SafeYield()
        with mock.patch.object(movimiento, "activo", return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self.assertFalse(enc.encender(clave))
        self.assertTrue(enc._cerrado)
        self.assertIsNone(enc._timer)


if __name__ == "__main__":
    unittest.main()
