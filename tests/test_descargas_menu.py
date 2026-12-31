# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del menú de la lista de descargas y de sus órdenes sin fila."""

import unittest
from unittest import mock

from tests.ventanas_prueba import app_de_prueba, destruir

try:
    import wx
    from guyrapu.ui import descargas_listas, lista_acciones
    _HAY_WX = True
except Exception:
    wx = None
    descargas_listas = None
    lista_acciones = None
    _HAY_WX = False


class _GestorVacio:
    """Gestor de descargas sin filas para el caso vacío."""

    def lista(self):
        return []


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestMenuDescargas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)

    def _menu(self, acciones):
        menu = acciones._construir_menu()
        self.addCleanup(menu.Destroy)
        return menu.GetMenuItems()

    def test_p3_descargas_vacia_muestra_solo_las_ordenes_sin_fila(self):
        with mock.patch.object(
                descargas_listas.aviso_progreso, "vigilar"), \
                mock.patch.object(
                    descargas_listas.historial_descargas, "cargar",
                    return_value=[]):
            pagina = descargas_listas.PaginaDescargas(
                self.marco, _GestorVacio(), "C:/descargas.json",
                lambda: None)
        items = self._menu(pagina._lista_acciones)
        self.assertEqual(
            [item.GetItemLabel() for item in items],
            ["Cancelar &todas", "Eliminar c&ompletadas"])
        self.assertEqual(
            [item.IsEnabled() for item in items], [True, True])

    def test_p3_sin_ninguna_orden_libre_sale_como_hoy(self):
        lista = wx.ListBox(self.marco)
        acciones = (
            lista_acciones.Accion("editar", "&Editar", lambda: None),
            lista_acciones.Accion("abrir", "&Abrir", lambda: None),
        )
        pieza = lista_acciones.ListaConAcciones(
            lista, acciones, "Sin elementos.")
        pieza.fijar([])
        items = self._menu(pieza)
        self.assertEqual(
            [item.GetItemLabel() for item in items],
            ["&Editar", "&Abrir"])
        self.assertEqual(
            [item.IsEnabled() for item in items], [False, False])


if __name__ == "__main__":
    unittest.main()
