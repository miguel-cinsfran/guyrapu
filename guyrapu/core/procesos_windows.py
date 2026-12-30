# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Procesos de Windows, preguntados al sistema sin lanzar otro programa."""

import ctypes
from ctypes import wintypes

_TH32CS_SNAPPROCESS = 0x00000002
_ERROR_NO_MORE_FILES = 18
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
_MAX_PATH = 260

_kernel32_instancia = None


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * _MAX_PATH),
    ]


def _kernel32():
    """Instancia propia de kernel32 con los tipos de cada función.

    Sin los tipos declarados, en 64 bits el identificador de la instantánea
    se corta y CloseHandle recibe otro valor.
    """
    global _kernel32_instancia
    if _kernel32_instancia is None:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateToolhelp32Snapshot.argtypes = [
            wintypes.DWORD, wintypes.DWORD]
        kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel32.Process32FirstW.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        kernel32.Process32FirstW.restype = wintypes.BOOL
        kernel32.Process32NextW.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        kernel32.Process32NextW.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        _kernel32_instancia = kernel32
    return _kernel32_instancia


def _error_de_windows():
    return ctypes.WinError(ctypes.get_last_error())


def pids_de(ejecutable):
    """Identificadores de los procesos cuyo archivo se llama así.

    Compara sin distinguir mayúsculas y devuelve una tupla vacía si no hay
    ninguno. Si Windows no puede entregar la instantánea, lanza OSError con
    su código.
    """
    kernel32 = _kernel32()
    instantanea = kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
    if instantanea in (0, None, _INVALID_HANDLE_VALUE):
        raise _error_de_windows()
    try:
        return _recorrer_instantanea(kernel32, instantanea, ejecutable)
    finally:
        kernel32.CloseHandle(instantanea)


def _recorrer_instantanea(kernel32, instantanea, ejecutable):
    entrada = _PROCESSENTRY32W()
    entrada.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
    buscado = ejecutable.casefold()
    if not kernel32.Process32FirstW(instantanea, ctypes.byref(entrada)):
        if ctypes.get_last_error() != _ERROR_NO_MORE_FILES:
            raise _error_de_windows()
        return ()
    pids = []
    while True:
        if entrada.szExeFile.casefold() == buscado:
            pids.append(int(entrada.th32ProcessID))
        if not kernel32.Process32NextW(instantanea, ctypes.byref(entrada)):
            break
    return tuple(pids)
