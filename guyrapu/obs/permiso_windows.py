# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Si Windows bloquea la cámara o el micrófono para las aplicaciones."""

from __future__ import annotations

import winreg

from guyrapu.core.idioma import N_, _

_CONSENT_STORE = (r"Software\Microsoft\Windows\CurrentVersion"
                  r"\CapabilityAccessManager\ConsentStore")
_POLITICA = r"SOFTWARE\Policies\Microsoft\Windows\AppPrivacy"

DISPOSITIVOS = {
    "camara": {
        "clave": "webcam",
        "directiva": "LetAppsAccessCamera",
        "frase": N_(
            "Windows tiene bloqueada la cámara para las aplicaciones. "
            "Permite el acceso en Configuración de Windows, Privacidad, "
            "Cámara, y vuelve a intentarlo."),
    },
    "microfono": {
        "clave": "microphone",
        "directiva": "LetAppsAccessMicrophone",
        "frase": N_(
            "Windows tiene bloqueado el micrófono para las aplicaciones. "
            "Permite el acceso en Configuración de Windows, Privacidad, "
            "Micrófono, y vuelve a intentarlo."),
    },
}


def _leer_valor(raiz, clave, nombre):
    with winreg.OpenKey(raiz, clave) as subclave:
        valor, _tipo = winreg.QueryValueEx(subclave, nombre)
        return valor


def _valor_de(leer, raiz, clave, nombre):
    try:
        return leer(raiz, clave, nombre)
    except Exception:
        return None


def _claves_de(dispositivo):
    base = _CONSENT_STORE + "\\" + DISPOSITIVOS[dispositivo]["clave"]
    return (
        (winreg.HKEY_LOCAL_MACHINE, base),
        (winreg.HKEY_CURRENT_USER, base),
        (winreg.HKEY_CURRENT_USER, base + "\\NonPackaged"),
    )


def bloqueado(dispositivo: str, leer=None) -> bool:
    """¿Windows bloquea el dispositivo para las aplicaciones?"""
    leer = leer or _leer_valor
    for raiz, clave in _claves_de(dispositivo):
        if _valor_de(leer, raiz, clave, "Value") == "Deny":
            return True
    return _valor_de(leer, winreg.HKEY_LOCAL_MACHINE, _POLITICA,
                     DISPOSITIVOS[dispositivo]["directiva"]) == 2


def frase(dispositivo: str, leer=None) -> str:
    """Aviso del bloqueo, o "" si no hay bloqueo o no se puede saber."""
    if not bloqueado(dispositivo, leer):
        return ""
    texto = DISPOSITIVOS[dispositivo]["frase"]
    return _(texto)
