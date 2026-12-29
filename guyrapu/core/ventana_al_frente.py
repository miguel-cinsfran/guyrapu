# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lee la ventana en primer plano de Windows y si sigue viva.

Una sola responsabilidad: cómo se lee de Windows la ventana en primer plano,
con ctypes sobre `user32` y `kernel32`, como `guyrapu/obs/obs_ventana.py`.
Fuera de Windows no hay ventana que leer.
"""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes
from dataclasses import dataclass

from guyrapu.core import diagnostico

logger = diagnostico.obtener_logger(__name__)

_MONITOR_DEFAULTTONEAREST = 2
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


@dataclass(frozen=True, slots=True)
class VentanaAlFrente:
    identificador: int
    titulo: str
    clase: str
    programa: str
    pid: int
    rectangulo: tuple[int, int, int, int]
    monitor: tuple[int, int, int, int]
    area_trabajo: tuple[int, int, int, int]


class _MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def ventana_al_frente() -> VentanaAlFrente | None:
    """La ventana en primer plano, o None si no hay o no es Windows."""
    if sys.platform != "win32":
        return None
    try:
        return _leer_ventana()
    except Exception as error:
        logger.debug("no se pudo leer la ventana en primer plano: %s", error)
        return None


def guyrapu_al_frente() -> bool:
    """True si la ventana en primer plano es de este proceso."""
    ventana = ventana_al_frente()
    if ventana is None:
        return False
    return ventana.pid == os.getpid()


def sigue_viva(identificador) -> bool:
    """True si la ventana sigue existiendo, visible y sin minimizar."""
    if sys.platform != "win32" or not identificador:
        return False
    try:
        user32, _kernel32 = _cargar()
        ventana = wintypes.HWND(identificador)
        return bool(user32.IsWindow(ventana)
                    and user32.IsWindowVisible(ventana)
                    and not user32.IsIconic(ventana))
    except Exception as error:
        logger.debug("no se pudo comprobar la ventana %s: %s",
                     identificador, error)
        return False


def _leer_ventana() -> VentanaAlFrente | None:
    user32, kernel32 = _cargar()
    ventana = user32.GetForegroundWindow()
    if not ventana:
        return None
    pid = _pid_de(user32, ventana)
    monitor, area = _monitor_de(user32, ventana)
    return VentanaAlFrente(
        identificador=int(ventana),
        titulo=_texto(user32.GetWindowTextW, ventana),
        clase=_texto(user32.GetClassNameW, ventana),
        programa=_programa(kernel32, pid),
        pid=pid,
        rectangulo=_rectangulo_de(user32, ventana),
        monitor=monitor,
        area_trabajo=area,
    )


def _cargar():
    user32 = ctypes.WinDLL("user32")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowTextW.argtypes = [
        wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetClassNameW.argtypes = [
        wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetWindowRect.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = [
        wintypes.HMONITOR, ctypes.POINTER(_MonitorInfo)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    for funcion in (user32.IsWindow, user32.IsWindowVisible, user32.IsIconic):
        funcion.argtypes = [wintypes.HWND]
        funcion.restype = wintypes.BOOL
    kernel32.OpenProcess.argtypes = [
        wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    return user32, kernel32


def _texto(fuente, ventana, tamano=512) -> str:
    bufer = ctypes.create_unicode_buffer(tamano)
    fuente(ventana, bufer, tamano)
    return bufer.value or ""


def _pid_de(user32, ventana) -> int:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
    return int(pid.value)


def _programa(kernel32, pid) -> str:
    if not pid:
        return ""
    proceso = kernel32.OpenProcess(
        _PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not proceso:
        return ""
    try:
        tamano = wintypes.DWORD(260)
        bufer = ctypes.create_unicode_buffer(tamano.value)
        if not kernel32.QueryFullProcessImageNameW(
                proceso, 0, bufer, ctypes.byref(tamano)):
            return ""
        ruta = bufer.value or ""
        return ruta.rsplit("\\", 1)[-1].rsplit("/", 1)[-1].lower()
    finally:
        kernel32.CloseHandle(proceso)


def _rectangulo_de(user32, ventana):
    rect = wintypes.RECT()
    user32.GetWindowRect(ventana, ctypes.byref(rect))
    return _tupla(rect)


def _monitor_de(user32, ventana):
    monitor = user32.MonitorFromWindow(ventana, _MONITOR_DEFAULTTONEAREST)
    info = _MonitorInfo()
    info.cbSize = ctypes.sizeof(_MonitorInfo)
    if not monitor or not user32.GetMonitorInfoW(
            monitor, ctypes.byref(info)):
        return (0, 0, 0, 0), (0, 0, 0, 0)
    return _tupla(info.rcMonitor), _tupla(info.rcWork)


def _tupla(rect):
    return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
