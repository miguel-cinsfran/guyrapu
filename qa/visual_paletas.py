# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paletas y colores del sistema de cada apariencia, en hexadecimal y sin wx."""

# La paleta de `guyrapu/ui/tema.py` (`_T`) en hexadecimal. Ese módulo arranca
# wx, que acá no se importa. Medido el 19/11/2026.
PALETAS = {
    "clara": frozenset((
        "#F3F6F6", "#FFFFFF", "#1C2629", "#56656A", "#0B6E63", "#B42318",
        "#E2E8E8",
    )),
    # La paleta oscura de `guyrapu/ui/tema.py` (`_OSCURA`), medido el 19/12/2026.
    "oscura": frozenset((
        "#161C1E", "#1F2729", "#252E31", "#E6EDEE", "#A3B1B5", "#5CCFC0",
        "#FF8F85", "#2F3A3D", "#0A1F1C",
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
