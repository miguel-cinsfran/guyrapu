# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Opciones y rótulos que ofrece el cuadro de diseños de escena.

Su única razón para cambiar: qué opciones y rótulos ofrece el cuadro.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_
from guyrapu.obs import obs_disposicion
from guyrapu.obs.disenos_escena import ESQUINAS

_OPCIONES_AJUSTE = (("", N_("Automático")), ("ajustar", N_("Ajustar")),
                    ("llenar", N_("Cubrir")))
_OPCIONES_ESQUINA = tuple(
    (nombre, N_(obs_disposicion.etiqueta_anclaje(nombre)))
    for nombre in ESQUINAS)
_OPCIONES_TAMANO = (
    ("chica", N_("Pequeño, un quinto del ancho")),
    ("mediana", N_("Mediano, un cuarto del ancho")),
    ("grande", N_("Grande, un tercio del ancho")))
_OPCIONES_REPARTO = (("mitades", N_("Mitad y mitad")),
                     ("dos_tercios", N_("Dos tercios y un tercio")),
                     ("a_la_medida", N_("A la medida de la primera fuente")))
_OPCIONES_CHAT = (
    ("ninguno", N_("Sin chat")),
    ("superpuesto", N_("Encima de la imagen")),
    ("franja", N_("En una franja a la derecha")))
_OPCIONES_CHAT_VERTICAL = _OPCIONES_CHAT[:2] + (
    ("franja", N_("En una franja inferior")),)
_ETIQUETAS_LUGAR = {
    "principal": (N_("&Fuente principal:"),
                  N_("Ajuste de la fuente principal")),
    "secundaria": (N_("Fuente en la &esquina:"),
                   N_("Ajuste de la fuente en la esquina")),
    "izquierda": (N_("Fuente a la &izquierda:"),
                  N_("Ajuste de la fuente a la izquierda")),
    "derecha": (N_("Fuente a la de&recha:"),
                N_("Ajuste de la fuente a la derecha")),
}
_ETIQUETAS_LUGAR_VERTICAL = {
    "izquierda": (N_("Fuente &superior:"),
                  N_("Ajuste de la fuente superior")),
    "derecha": (N_("Fuente &inferior:"),
                N_("Ajuste de la fuente inferior")),
}
_ETIQUETAS_FONDO = (N_("F&ondo:"), N_("Ajuste del fondo"))
_OPCION_NINGUNO = N_("Ninguno")
