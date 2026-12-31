# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paletas y colores del sistema de cada apariencia, en hexadecimal y sin wx."""

# La paleta de `guyrapu/ui/tema.py` (`_T`) en hexadecimal. Ese módulo arranca
# wx, que acá no se importa. Medido el 19/11/2026.
PALETAS = {
    "clara": frozenset((
        "#F1F5F5", "#FFFFFF", "#16211F", "#51625F", "#0B6E63", "#B42318",
        "#CBD8D8", "#74888B", "#DDEFEC", "#8A9896", "#CBE6E1", "#E3EAE9",
        "#FFF1CF", "#6B4700", "#E0A21B", "#FBE9F1", "#A02A63", "#B0306F",
        "#0A3634", "#EAF5F3", "#9CC5BF", "#155450",
        "#D6E9E6", "#C2DFDA", "#FBE7E4",
    )),
    # La paleta oscura de `guyrapu/ui/tema.py` (`_OSCURA`).
    "oscura": frozenset((
        "#121A1B", "#1B2526", "#E8F0EF", "#A5B6B4", "#5CCFC0", "#FF8F85",
        "#06211D", "#2E3C3E", "#6F8587", "#1F3B39", "#74888B", "#224743",
        "#2A3536", "#3A2F14", "#FFD98A", "#E0A21B", "#3A2230", "#F2A0C6",
        "#D9679D",
        "#0B2423", "#EAF5F3", "#9CC5BF", "#17413E",
        "#233B3A", "#2C4B49", "#3E2524",
    )),
}

# Colores que wx toma del sistema cuando el control no fija los suyos: caras y
# textos por defecto de Windows (SYS_COLOUR_BTNFACE, WINDOWTEXT, BTNTEXT,
# GRAYTEXT y HIGHLIGHT). Medido el 19/11/2026.
COLORES_SISTEMA = {
    "clara": frozenset((
        "#F0F0F0", "#000000", "#6D6D6D", "#0078D7", "#FFFFFF",
    )),
    # En modo oscuro wx pone fondos #191919 y #1C1C1C, texto #FFFFFF en listas
    # y casillas, y el vídeo tiene papel fijo negro #000000. Medido el 19/12/2026.
    "oscura": frozenset(("#191919", "#1C1C1C", "#FFFFFF", "#000000")),
}
