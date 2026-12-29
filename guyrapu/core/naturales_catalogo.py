# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Catálogo inmutable de las voces naturales de Windows y su adaptador.

Solo cambia si cambia lo que se descarga: la dirección, los bytes y la suma
SHA-256 de cada archivo se miden antes de fijarlos.
"""

from __future__ import annotations

from typing import NamedTuple

_RAIZ_VOCES = "https://dl.nvdacn.com/NVDA-Addons/TTS/NaturalVoices/"


class Paquete(NamedTuple):
    url: str
    bytes: int
    sha256: str


class Voz(NamedTuple):
    nombre: str
    carpeta: str
    idioma: str
    genero: str
    url: str
    bytes: int
    sha256: str


ADAPTADOR = Paquete(
    "https://github.com/gexgd0419/NaturalVoiceSAPIAdapter/releases/download/"
    "v0.2.11/NaturalVoiceSAPIAdapter_v0.2.11_x86_x64.zip",
    23055994,
    "01a0d38e4b42750af3cbd82a120215c83bea9a5b1ae133805e0f82819c911994",
)

VOCES = (
    Voz(
        "Dalia", "Dalia", "es-MX", "femenina",
        _RAIZ_VOCES
        + "MicrosoftWindows.Voice.es-MX.Dalia.1_1.0.3.0_x64__cw5n1h2txyewy.Msix",
        21017833,
        "5dead59a77b1446be75d88777e3288d8e785da3644971ebe76cb665a0de14ea1",
    ),
    Voz(
        "Jorge", "Jorge", "es-MX", "masculina",
        _RAIZ_VOCES
        + "MicrosoftWindows.Voice.es-MX.Jorge.1_1.0.2.0_x64__cw5n1h2txyewy.Msix",
        21027412,
        "7b71e37acaf8be086e75c54c7f8aabb4f09d260b1ce4cd1421f465d1c9cfc76f",
    ),
    Voz(
        "Elvira", "Elvira", "es-ES", "femenina",
        _RAIZ_VOCES
        + "MicrosoftWindows.Voice.es-ES.Elvira.1_1.0.3.0_x64__cw5n1h2txyewy.Msix",
        21376937,
        "b8ce6c52e83b7a031efa94b04a3056627097cdf7f7991b1d3a3dca1eb81e09fa",
    ),
    Voz(
        "Álvaro", "Alvaro", "es-ES", "masculina",
        _RAIZ_VOCES
        + "MicrosoftWindows.Voice.es-ES.Alvaro.1_1.0.3.0_x64__cw5n1h2txyewy.Msix",
        21383248,
        "51fe4a9c5437423cbb37e5b9d245a0afb99d3d62697851fc176d88453fa5aa9f",
    ),
)
