# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Estado (F2) del diálogo de Preferencias.

Abren ventanas.
"""

import unittest

import wx

from guyrapu.capture import estado_sesion
from guyrapu.ui.preferencias_estado import PaginaEstado
from tests.ventanas_prueba import app_de_prueba, destruir


class TestPaginaEstado(unittest.TestCase):
    """La página es una sola lista con casillas sobre los componentes de F2.

    Abren ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)

    def _pagina(self, toggles=("estado", "titulo", "canal")):
        pagina = PaginaEstado({"estado_toggles": list(toggles)})
        panel = pagina.construir(self.marco)
        return pagina, panel

    def test_p1_la_lista_tiene_una_fila_por_componente_en_orden(self):
        pagina, _panel = self._pagina()

        self.assertEqual(pagina._lista.GetItemCount(),
                         len(estado_sesion.COMPONENTES))
        textos = [pagina._lista.GetItemText(indice, 0)
                  for indice in range(pagina._lista.GetItemCount())]
        self.assertEqual(textos, [estado_sesion.etiqueta(componente)
                                  for componente in estado_sesion.COMPONENTES])

    def test_p2_al_abrir_marca_solo_lo_activo(self):
        pagina, _panel = self._pagina()

        for indice, componente in enumerate(estado_sesion.COMPONENTES):
            with self.subTest(componente=componente):
                self.assertEqual(
                    pagina._lista.IsItemChecked(indice),
                    componente in {"estado", "titulo", "canal"})

    def test_p2_guardar_escribe_la_fila_desmarcada_y_la_quita(self):
        pagina, _panel = self._pagina()
        estado = estado_sesion.COMPONENTES.index("estado")
        espectadores = estado_sesion.COMPONENTES.index("espectadores")
        pagina._lista.CheckItem(estado, False)
        pagina._lista.CheckItem(espectadores, True)

        fijados = {}
        en_memoria = {}
        pagina.guardar(
            lambda seccion, clave, valor: fijados.__setitem__(
                (seccion, clave), valor), en_memoria)

        self.assertEqual(en_memoria["estado_toggles"],
                         {"titulo", "canal", "espectadores"})
        self.assertEqual(fijados[("estado", "estado")], "false")
        self.assertEqual(fijados[("estado", "espectadores")], "true")
        self.assertEqual(len(fijados), len(estado_sesion.COMPONENTES))

    def test_p3_la_nota_queda_arriba_de_la_lista(self):
        pagina, panel = self._pagina()
        panel.Layout()

        nota = [h for h in panel.GetChildren()
                if isinstance(h, wx.StaticText) and h.GetName() == "NotaEstado"][0]
        self.assertLess(nota.GetPosition().y, pagina._lista.GetPosition().y)

    def test_la_lista_tiene_nombre_y_es_la_unica_parada_de_tab(self):
        pagina, panel = self._pagina()

        self.assertEqual(pagina._lista.GetName(), "Lo que dice F2")
        con_foco = [h for h in panel.GetChildren()
                    if isinstance(h, wx.Control) and h.AcceptsFocus()]
        self.assertEqual(con_foco, [pagina._lista])


if __name__ == "__main__":
    unittest.main()
