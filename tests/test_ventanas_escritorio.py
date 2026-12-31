# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del buscador de ventanas de primer nivel, con ventanas de verdad.

Arman dos ventanas en un proceso aparte, una con el bucle de mensajes
bloqueado y otra que contesta, y miden cuánto tarda en encontrar la que se
busca.
"""

import os
import subprocess
import sys
import threading
import time
import unittest

from qa import ventanas_escritorio

_TITULO_BLOQUEADA = "Guyrapu QA ventana bloqueada"
_TITULO_BUSCADA = "Guyrapu QA ventana buscada"

_CODIGO_VENTANA = r"""
import ctypes
import os
import sys
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)

user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UpdateWindow.argtypes = [wintypes.HWND]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND,
                               wintypes.UINT, wintypes.UINT]
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]

titulo = sys.argv[1]
modo = sys.argv[2]
ventana = user32.CreateWindowExW(
    0, "STATIC", titulo, 0x10CF0000,
    120, 120, 320, 200, None, None, None, None)
if not ventana:
    raise SystemExit(3)
user32.ShowWindow(ventana, 5)
user32.UpdateWindow(ventana)
print(f"listo {os.getpid()}", flush=True)
if modo == "atenta":
    mensaje = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(mensaje), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(mensaje))
        user32.DispatchMessageW(ctypes.byref(mensaje))
else:
    time.sleep(120)
"""


class _ProcesoVentana:
    """Una ventana de primer nivel en un proceso aparte, que se mata al salir."""

    def __init__(self, titulo, modo):
        self.titulo = titulo
        self.modo = modo
        self.proceso = None
        self.pid = None

    def __enter__(self):
        self.proceso = subprocess.Popen(
            [sys.executable, "-c", _CODIGO_VENTANA, self.titulo, self.modo],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            encoding="utf-8")
        partes = self.proceso.stdout.readline().split()
        if len(partes) != 2 or partes[0] != "listo":
            self.__exit__()
            raise RuntimeError("la ventana de prueba no se abrió")
        self.pid = int(partes[1])
        return self

    def __exit__(self, *_excepcion):
        if self.proceso is not None:
            self.proceso.kill()
            self.proceso.wait(timeout=10)
            if self.proceso.stdout is not None:
                self.proceso.stdout.close()
        return False


def _segundos_del_recorrido_uia():
    """Cuánto tarda `Desktop(...).windows()`; corta la espera a 5 s."""
    from pywinauto import Desktop

    resultado = {}

    def medir():
        inicio = time.monotonic()
        try:
            Desktop(backend="uia").windows()
        finally:
            resultado["segundos"] = time.monotonic() - inicio

    hilo = threading.Thread(target=medir, daemon=True)
    hilo.start()
    hilo.join(5.0)
    return resultado.get("segundos", 5.0)


class BuscarVentanaTest(unittest.TestCase):

    def test_encuentra_la_ventana_por_titulo(self):
        with _ProcesoVentana(_TITULO_BUSCADA, "atenta") as proceso:
            encontradas = ventanas_escritorio.buscar(titulo=_TITULO_BUSCADA)

            self.assertEqual(len(encontradas), 1)
            self.assertEqual(encontradas[0].window_text(), _TITULO_BUSCADA)
            self.assertEqual(encontradas[0].element_info.process_id,
                             proceso.pid)

    def test_filtra_por_proceso(self):
        with _ProcesoVentana(_TITULO_BUSCADA, "atenta") as proceso:
            propias = ventanas_escritorio.buscar(
                titulo=_TITULO_BUSCADA, proceso=proceso.pid)
            ajenas = ventanas_escritorio.buscar(
                titulo=_TITULO_BUSCADA, proceso=proceso.pid + 1)

        self.assertEqual(len(propias), 1)
        self.assertEqual(ajenas, [])

    def test_filtra_por_arbol_de_procesos(self):
        with _ProcesoVentana(_TITULO_BUSCADA, "atenta") as proceso:
            del_arbol = ventanas_escritorio.buscar(
                titulo=_TITULO_BUSCADA, raiz=os.getpid(),
                padres={proceso.pid: os.getpid()})
            ajeno = ventanas_escritorio.buscar(
                titulo=_TITULO_BUSCADA, raiz=os.getpid(),
                padres={proceso.pid: 1})

        self.assertEqual(len(del_arbol), 1)
        self.assertEqual(ajeno, [])


class VentanaBloqueadaTest(unittest.TestCase):

    def test_encuentra_la_ventana_buscada_con_otra_bloqueada(self):
        with _ProcesoVentana(_TITULO_BLOQUEADA, "bloqueada"), \
                _ProcesoVentana(_TITULO_BUSCADA, "atenta") as proceso:
            inicio = time.monotonic()
            encontradas = ventanas_escritorio.buscar(titulo=_TITULO_BUSCADA)
            demora = time.monotonic() - inicio

            self.assertEqual(len(encontradas), 1)
            self.assertEqual(encontradas[0].element_info.process_id,
                             proceso.pid)
        self.assertLess(demora, 2.0)

    def test_z_el_recorrido_uia_del_escritorio_tarda_mas_de_dos_segundos(self):
        with _ProcesoVentana(_TITULO_BLOQUEADA, "bloqueada"):
            self.assertGreater(_segundos_del_recorrido_uia(), 2.0)


class TestMenusEmergentes(unittest.TestCase):

    def test_ve_un_menu_abierto_y_no_uno_escondido(self):
        """Un menú de Windows no tiene título: la lista de ventanas no lo da."""
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.CreateWindowExW.restype = wintypes.HWND
        user32.DestroyWindow.argtypes = [wintypes.HWND]
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        menu = user32.CreateWindowExW(
            0, "#32768", None, 0x80000000, 0, 0, 1, 1, None, None, None, None)
        self.assertTrue(menu)
        self.addCleanup(user32.DestroyWindow, menu)
        self.assertNotIn(menu, ventanas_escritorio.menus_emergentes())
        user32.ShowWindow(menu, 4)
        self.assertIn(menu, ventanas_escritorio.menus_emergentes())
        self.assertNotIn(
            menu, [v[0] for v in ventanas_escritorio.ventanas_visibles()])


if __name__ == "__main__":
    unittest.main()
