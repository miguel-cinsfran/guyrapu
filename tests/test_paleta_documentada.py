# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La tabla de colores de docs/PALETA-COLORES.md dice los de `tema.py`."""

import re
import unittest
from pathlib import Path

from guyrapu.ui import tema

DOCUMENTO = Path(__file__).resolve().parents[1] / "docs" / "PALETA-COLORES.md"
FILA = re.compile(r"^\| `(\w+)` \| `(#[0-9A-F]{6})` \| `(#[0-9A-F]{6})` \|", re.M)


def _hex(color):
    return "#{:02X}{:02X}{:02X}".format(*tuple(color)[:3])


class TestPaletaDocumentada(unittest.TestCase):

    def test_cada_color_de_la_ventana_esta_y_es_el_del_codigo(self):
        escritos = {papel: (clara, oscura) for papel, clara, oscura
                    in FILA.findall(DOCUMENTO.read_text(encoding="utf-8"))}
        self.assertEqual(escritos, {
            papel: (_hex(tema._CLARA[papel]), _hex(tema._OSCURA[papel]))
            for papel in tema._ROLES})


if __name__ == "__main__":
    unittest.main()
