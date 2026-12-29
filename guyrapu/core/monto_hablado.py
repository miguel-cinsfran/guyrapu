# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se dice un importe en voz alta según su moneda.

Pura y sin wx. Única razón para cambiar: cómo se nombra en voz alta un
importe que la captura entrega como lo escribe la plataforma.
"""

from __future__ import annotations

from guyrapu.capture.montos import parsear_monto
from guyrapu.core.idioma import N_, _, idioma_actual

# Traductores: nombre de la moneda en singular y en plural; se usa el plural
# cuando el valor no es exactamente 1.
_MONEDAS = (
    (("PYG", "₲", "Gs", "Gs."), N_("guaraní"), N_("guaraníes")),
    (("US$", "USD"), N_("dólar"), N_("dólares")),
    (("€", "EUR"), N_("euro"), N_("euros")),
    (("R$", "BRL"), N_("real"), N_("reales")),
    (("ARS",), N_("peso argentino"), N_("pesos argentinos")),
    (("CLP",), N_("peso chileno"), N_("pesos chilenos")),
    (("COP",), N_("peso colombiano"), N_("pesos colombianos")),
    (("UYU",), N_("peso uruguayo"), N_("pesos uruguayos")),
    (("MX$", "MXN"), N_("peso mexicano"), N_("pesos mexicanos")),
    (("DOP", "RD$"), N_("peso dominicano"), N_("pesos dominicanos")),
    (("PEN",), N_("sol"), N_("soles")),
    (("BOB",), N_("boliviano"), N_("bolivianos")),
    (("£", "GBP"), N_("libra"), N_("libras")),
)


def _numero(valor: float) -> str:
    texto = f"{valor:.2f}"
    entero, centavos = texto.split(".")
    if centavos == "00":
        return entero
    separador = "." if idioma_actual() == "en" else ","
    return f"{entero}{separador}{centavos}"


def hablado(monto: str) -> str:
    """El importe como se dice en voz alta, o tal cual si no se puede leer."""
    datos = parsear_monto(monto)
    if datos is None:
        return monto
    divisa, valor = datos
    for signos, singular, plural in _MONEDAS:
        if divisa in signos:
            nombre = singular if valor == 1 else plural
            return f"{_numero(valor)} {_(nombre)}"
    return monto
