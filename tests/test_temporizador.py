# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los temporizadores de ventana."""

import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

try:
    import wx
    from guyrapu.ui import temporizador
    from tests.ventanas_prueba import app_de_prueba, destruir
    _HAY_WX = True
except Exception:
    wx = None
    temporizador = None
    _HAY_WX = False

RAIZ = Path(__file__).resolve().parent.parent


class _TimerFalso:
    def __init__(self, *_argumentos):
        self.inicios = []
        self.paradas = 0
        self.corriendo = False

    def Start(self, ms):
        self.inicios.append(ms)
        self.corriendo = True

    def Stop(self):
        self.paradas += 1
        self.corriendo = False

    def IsRunning(self):
        return self.corriendo

    def GetInterval(self):
        return self.inicios[-1] if self.inicios else 0


GUION_PROCESO = r'''
import sys

sys.path.insert(0, {raiz!r})
import wx
from guyrapu.ui import temporizador

app = wx.App(False)
escenario = sys.argv[1]


def bombear(ms):
    guardia = wx.CallLater(ms, app.ExitMainLoop)
    try:
        app.MainLoop()
    finally:
        if guardia.IsRunning():
            guardia.Stop()


def probar_ventana():
    avisos = []
    padre = None

    def repetido():
        avisos.append("r")

    def una(*args):
        avisos.append(("u",) + args)

    if escenario == "dialog":
        ventana = wx.Dialog(None)
    elif escenario == "panel":
        padre = wx.Frame(None)
        ventana = wx.Panel(padre)
    else:
        ventana = wx.Frame(None)
    rep = temporizador.repetido(ventana, repetido)
    vez_rep = temporizador.una_vez(ventana, 150, una, "x")
    vez = temporizador.una_vez(ventana, 150, una, "y")
    rep.Start(10)
    bombear(50)
    if not any(aviso == "r" for aviso in avisos):
        raise SystemExit("el repetido no llegó a latir")
    if any(isinstance(aviso, tuple) for aviso in avisos):
        raise SystemExit("una de una sola vez se adelantó")
    avisos[:] = []
    ventana.Destroy()
    wx.SafeYield()
    bombear(250)
    if avisos:
        raise SystemExit("avisó tras destruir: %r" % (avisos,))
    if rep.IsRunning() or vez_rep.IsRunning() or vez.IsRunning():
        raise SystemExit("un temporizador sigue corriendo tras destruir")
    if padre is not None:
        padre.Destroy()
        wx.SafeYield()


def probar_hijo():
    avisos = []

    def repetido():
        avisos.append("r")

    marco = wx.Frame(None)
    hijo = wx.Panel(marco)
    rep = temporizador.repetido(marco, repetido)
    rep.Start(10)
    bombear(50)
    if not avisos:
        raise SystemExit("el repetido no llegó a latir")
    avisos[:] = []
    hijo.Destroy()
    wx.SafeYield()
    bombear(100)
    if not avisos:
        raise SystemExit("se frenó al destruir un hijo")
    marco.Destroy()
    wx.SafeYield()
    bombear(150)
    if rep.IsRunning():
        raise SystemExit("siguió corriendo tras destruir la ventana")


if escenario == "hijo":
    probar_hijo()
else:
    probar_ventana()
print("ok")
'''


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestTemporizador(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _procesar(self, ms):
        guardia = wx.CallLater(int(ms), self.app.ExitMainLoop)
        try:
            self.app.MainLoop()
        finally:
            if guardia.IsRunning():
                guardia.Stop()

    def _proceso(self, escenario):
        codigo = GUION_PROCESO.format(raiz=str(RAIZ))
        resultado = subprocess.run(
            [sys.executable, "-B", "-c", codigo, escenario],
            capture_output=True, text=True, cwd=str(RAIZ), timeout=30)
        self.assertEqual(
            (resultado.returncode, resultado.stdout.strip()),
            (0, "ok"),
            resultado.stdout + resultado.stderr)

    def test_procesos_aparte_frenan_al_destruir_frame_dialog_y_panel(self):
        for escenario in ("frame", "dialog", "panel"):
            with self.subTest(escenario=escenario):
                self._proceso(escenario)

    def test_destruir_un_hijo_no_frena_el_repetido_del_padre(self):
        self._proceso("hijo")

    def test_ventana_falsa_no_se_engancha_al_evento(self):
        ventana = SimpleNamespace(Bind=mock.Mock())
        with mock.patch.object(temporizador.wx, "Timer", _TimerFalso):
            pieza = temporizador.repetido(ventana, lambda: None)
        ventana.Bind.assert_not_called()
        self.assertFalse(pieza.IsRunning())
        pieza.Start(25)
        self.assertTrue(pieza.IsRunning())
        pieza.Stop()
        self.assertFalse(pieza.IsRunning())

    def test_una_vez_sobre_ventana_destruida_no_programa_ni_falla(self):
        marco = wx.Frame(None)
        marco.Destroy()
        wx.SafeYield()
        with mock.patch.object(temporizador.wx, "CallLater") as programar:
            pieza = temporizador.una_vez(marco, 50, lambda: None)
        programar.assert_not_called()
        self.assertFalse(pieza.IsRunning())
        pieza.Stop()

    def test_mil_una_vez_dejan_un_solo_manejador_de_destruccion(self):
        enlaces = []

        class Marco(wx.Frame):
            def __init__(self):
                super().__init__(None)

            def Bind(self, evento, *resto, **opciones):
                if evento is wx.EVT_WINDOW_DESTROY:
                    enlaces.append(1)
                return super().Bind(evento, *resto, **opciones)

        marco = Marco()
        self.addCleanup(destruir, marco)
        enlaces.clear()
        with mock.patch.object(temporizador.wx, "CallLater") as programar:
            piezas = [
                temporizador.una_vez(marco, 1000, lambda: None)
                for _ in range(1000)]
        programar.assert_called()
        self.assertEqual(len(enlaces), 1)
        for pieza in piezas:
            pieza.Stop()

    def test_repetido_llama_sin_evento_y_respeta_arranque_y_freno(self):
        llamadas = []
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pieza = temporizador.repetido(marco, lambda: llamadas.append(1))
        pieza.Start(10)
        self.assertTrue(pieza.IsRunning())
        self._procesar(100)
        self.assertTrue(llamadas)
        pieza.Stop()
        self.assertFalse(pieza.IsRunning())

    def test_una_vez_llama_con_argumentos_y_no_se_repite(self):
        llamadas = []
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        temporizador.una_vez(
            marco, 10, lambda *args: llamadas.append(args), "a", 7)
        self._procesar(150)
        self.assertEqual(llamadas, [("a", 7)])


if __name__ == "__main__":
    unittest.main()
