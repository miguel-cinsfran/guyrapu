# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ejecutar un instalador elevado y retener el archivo ejecutado.

Su única razón para cambiar es cómo se pide la elevación con
ShellExecuteExW y cómo se retiene un archivo en Windows. No usa wx.
"""

from __future__ import annotations

import ctypes
import msvcrt
import os
from contextlib import contextmanager
from ctypes import wintypes

from guyrapu.core.idioma import _

_ERROR_CANCELLED = 1223
_SEE_MASK_NOCLOSEPROCESS = 0x00000040
_SEE_MASK_FLAG_NO_UI = 0x00000400
_SW_HIDE = 0
_GENERIC_READ = 0x80000000
_FILE_SHARE_READ = 0x00000001
_OPEN_EXISTING = 3
_FILE_ATTRIBUTE_NORMAL = 0x80
_WAIT_OBJECT_0 = 0
_WAIT_TIMEOUT = 0x102
_COINIT_APARTMENTTHREADED = 0x2
_S_OK = 0
_S_FALSE = 1
_RPC_E_CHANGED_MODE = 0x80010106
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


class PermisoRechazado(Exception):
    """La persona rechazó el aviso de permisos de administrador."""


class TiempoAgotado(Exception):
    """El proceso no terminó dentro de la espera pedida."""


class SHELLEXECUTEINFOW(ctypes.Structure):
    """Estructura de ShellExecuteExW con los tipos de 64 bits."""

    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("fMask", wintypes.ULONG),
        ("hwnd", wintypes.HWND),
        ("lpVerb", wintypes.LPCWSTR),
        ("lpFile", wintypes.LPCWSTR),
        ("lpParameters", wintypes.LPCWSTR),
        ("lpDirectory", wintypes.LPCWSTR),
        ("nShow", ctypes.c_int),
        ("hInstApp", wintypes.HINSTANCE),
        ("lpIDList", ctypes.c_void_p),
        ("lpClass", wintypes.LPCWSTR),
        ("hkeyClass", wintypes.HKEY),
        ("dwHotKey", wintypes.DWORD),
        ("hIcon", wintypes.HANDLE),
        ("hProcess", wintypes.HANDLE),
    ]


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.GetExitCodeProcess.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.GetExitCodeProcess.restype = wintypes.BOOL
    return kernel32


@contextmanager
def retenido(ruta):
    """Abre `ruta` en solo lectura sin compartir escritura ni borrado.

    Otro proceso todavía puede leerlo, que es lo que necesita el instalador
    para ejecutarse, pero no puede escribirlo ni borrarlo mientras el
    contexto siga abierto.
    """
    kernel32 = _kernel32()
    handle = kernel32.CreateFileW(
        str(ruta), _GENERIC_READ, _FILE_SHARE_READ, None, _OPEN_EXISTING,
        _FILE_ATTRIBUTE_NORMAL, None)
    if not handle or handle == _INVALID_HANDLE_VALUE:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        descriptor = msvcrt.open_osfhandle(
            handle, os.O_RDONLY | getattr(os, "O_BINARY", 0))
    except OSError:
        kernel32.CloseHandle(handle)
        raise
    try:
        archivo = os.fdopen(descriptor, "rb")
    except OSError:
        os.close(descriptor)
        raise
    with archivo:
        yield archivo


def _armar_info(verbo, ruta, argumentos):
    info = SHELLEXECUTEINFOW()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = _SEE_MASK_NOCLOSEPROCESS | _SEE_MASK_FLAG_NO_UI
    info.nShow = _SW_HIDE
    buffers = (
        ctypes.create_unicode_buffer(verbo),
        ctypes.create_unicode_buffer(str(ruta)),
        ctypes.create_unicode_buffer(argumentos or ""),
    )
    info.lpVerb = ctypes.cast(buffers[0], wintypes.LPCWSTR)
    info.lpFile = ctypes.cast(buffers[1], wintypes.LPCWSTR)
    info.lpParameters = ctypes.cast(buffers[2], wintypes.LPCWSTR)
    return info, buffers


def _shell_execute_ex(info):
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(SHELLEXECUTEINFOW)]
    shell32.ShellExecuteExW.restype = wintypes.BOOL
    if shell32.ShellExecuteExW(ctypes.byref(info)):
        return True, 0
    return False, ctypes.get_last_error()


def _inicializar_com():
    ole32 = ctypes.WinDLL("ole32", use_last_error=True)
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    ole32.CoInitializeEx.restype = ctypes.c_uint32
    ole32.CoUninitialize.argtypes = []
    ole32.CoUninitialize.restype = None
    resultado = ole32.CoInitializeEx(None, _COINIT_APARTMENTTHREADED)
    if resultado == _RPC_E_CHANGED_MODE:
        return ole32, False
    if resultado not in (_S_OK, _S_FALSE):
        raise OSError(f"CoInitializeEx falló con código {resultado:#x}")
    return ole32, True


def _esperar_proceso(handle, espera):
    kernel32 = _kernel32()
    resultado = kernel32.WaitForSingleObject(handle, int(espera * 1000))
    if resultado == _WAIT_OBJECT_0:
        codigo = wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(codigo)):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(codigo.value)
    if resultado == _WAIT_TIMEOUT:
        raise TiempoAgotado(
            _("El proceso no terminó dentro de la espera."))
    raise ctypes.WinError(ctypes.get_last_error())


def ejecutar(ruta, argumentos, espera, verbo="runas"):
    """Abre `ruta` con `verbo`, espera y devuelve su código de salida.

    El verbo de fábrica es `runas`, que pide permisos de administrador. Si
    la persona rechaza el aviso se lanza `PermisoRechazado`; si se agota la
    espera se lanza `TiempoAgotado` sin cerrar el proceso.
    """
    ole32, inicializado = _inicializar_com()
    try:
        info, _buffers = _armar_info(verbo, ruta, argumentos)
        correcto, error = _shell_execute_ex(info)
        if not correcto:
            if error == _ERROR_CANCELLED:
                raise PermisoRechazado(
                    _("No se concedieron permisos de administrador."))
            raise ctypes.WinError(error)
        handle = info.hProcess
        if not handle:
            raise OSError("ShellExecuteExW no devolvió el proceso.")
        try:
            return _esperar_proceso(handle, espera)
        finally:
            _kernel32().CloseHandle(handle)
    finally:
        if inicializado:
            ole32.CoUninitialize()
