# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Proveedores de IA y resolución de protocolo y base por modelo.

La app programa protocolos, no proveedores. Este módulo dice qué
proveedores ofrece la ventana y cómo se le habla a cada uno.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.ai import catalogo
from guyrapu.ai import protocolos
from guyrapu.core.config import USER_AGENT
from guyrapu.core.idioma import N_


@dataclass(frozen=True)
class Proveedor:
    id: str
    nombre: str
    id_catalogo: str | None
    protocolo_por_defecto: str
    base_por_defecto: str | None
    pide_direccion: bool
    gratis_por_clave: bool = False
    prefijo_clave: str | tuple[str, ...] | None = None
    url_clave: str | None = None
    modelo_sugerido: str = ""


PROVEEDORES = (
    Proveedor("gemini", N_("Google Gemini"), "google", protocolos.GEMINI,
              "https://generativelanguage.googleapis.com/v1beta", False,
              gratis_por_clave=True, prefijo_clave=("AQ.", "AIza"),
              url_clave="https://aistudio.google.com/apikey",
              modelo_sugerido="gemini-flash-latest"),
    # Traductores: nombre comercial del proveedor; no se traduce.
    Proveedor("openai", N_("OpenAI"), "openai", protocolos.RESPONSES,
              "https://api.openai.com/v1", False, prefijo_clave="sk-",
              url_clave="https://platform.openai.com/api-keys",
              modelo_sugerido="gpt-5.4-mini"),
    # Traductores: nombre comercial del proveedor; no se traduce.
    Proveedor("anthropic", N_("Anthropic"), "anthropic", protocolos.ANTHROPIC,
              "https://api.anthropic.com/v1", False, prefijo_clave="sk-ant-",
              url_clave="https://platform.claude.com/keys/api-keys",
              modelo_sugerido="claude-haiku-5-5"),
    # Traductores: nombre comercial del proveedor; no se traduce.
    Proveedor("openrouter", N_("OpenRouter"), "openrouter", protocolos.CHAT,
              "https://openrouter.ai/api/v1", False, prefijo_clave="sk-or-",
              url_clave="https://openrouter.ai/settings/keys",
              modelo_sugerido="anthropic/claude-haiku-5.5"),
    Proveedor("opencode-go", N_("OpenCode Go"), "opencode-go", protocolos.CHAT,
              "https://opencode.ai/inference/go/openai/v1", False,
              url_clave="https://opencode.ai/auth",
              modelo_sugerido="claude-haiku-5-5"),
    Proveedor("commandcode", N_("Command Code"), "commandcode", protocolos.CHAT,
              "https://api.commandcode.ai/provider/v1", False,
              url_clave="https://commandcode.ai/studio",
              modelo_sugerido="claude-haiku-5-5"),
    Proveedor("otro", N_("Otro compatible con OpenAI"), None, protocolos.CHAT,
              None, True),
)


def por_id(ident):
    """El proveedor con ese id, o None si no existe."""
    for proveedor in PROVEEDORES:
        if proveedor.id == ident:
            return proveedor
    return None


# El proveedor de fábrica se busca por id, no por su lugar en el registro.
PREDETERMINADO = por_id("gemini").id


def _limpiar_direccion(direccion):
    return (direccion or "").strip().rstrip("/")


def _exigir_direccion(direccion):
    limpia = _limpiar_direccion(direccion)
    if not limpia or not limpia.startswith(("http://", "https://")):
        raise ValueError("dirección no admitida")
    return limpia


def resolver(proveedor, modelo_id, muestra, direccion=""):
    """Devuelve (protocolo, base) para ese modelo en ese proveedor."""
    if proveedor.id_catalogo is None:
        return (protocolos.CHAT, _exigir_direccion(direccion))
    for modelo in catalogo.modelos(muestra, proveedor.id_catalogo):
        if modelo.id == modelo_id:
            return (modelo.protocolo, modelo.base)
    return (proveedor.protocolo_por_defecto, proveedor.base_por_defecto)


def cabeceras(proveedor, sesion):
    """Cabeceras extra que pide el proveedor, o un dict vacío."""
    if proveedor.id == "opencode-go":
        return {"x-opencode-session": sesion,
                "User-Agent": USER_AGENT}
    return {}
