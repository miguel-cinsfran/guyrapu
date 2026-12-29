# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El chat con la línea de vacío sigue contando y anunciando como antes."""

import unittest
from unittest import mock

from guyrapu.core.idioma import _
from guyrapu.ui import chat_acciones, chat_vacio


class _Lista:
    def __init__(self, filas):
        self.filas = list(filas)
        self.seleccion = 0 if filas else -1

    def GetCount(self):
        return len(self.filas)

    def GetString(self, indice):
        return self.filas[indice]

    def GetSelection(self):
        return self.seleccion


class TestClavesDeFiltro(unittest.TestCase):
    """Los nombres y los índices salen de la tabla de filtros del menú."""

    def test_nombres_e_indices_se_derivan_de_la_tabla(self):
        from guyrapu.ui import gui_menu

        claves = [entrada[2] for entrada in gui_menu.FILTROS]
        self.assertEqual(list(chat_acciones._NOMBRES_FILTRO), claves)
        self.assertEqual(chat_acciones.IDX_FILTRO,
                         {clave: indice for indice, clave in enumerate(claves)})


class TestLineaDeVacioEnLasAcciones(unittest.TestCase):

    def _acciones(self, lista):
        return chat_acciones.AccionesChat(
            lista, mock.Mock(), mock.Mock(), {}, mock.Mock(), mock.Mock())

    def test_el_filtro_con_el_chat_vacio_dice_cero_mensajes(self):
        for texto in (_(chat_vacio.VACIO_CHAT),
                      _(chat_vacio.VACIO_CHAT_CONECTADO)):
            with self.subTest(texto=texto):
                acciones = self._acciones(_Lista([texto]))
                with mock.patch.object(chat_acciones, "anunciar") as anunciar, \
                        mock.patch.object(chat_acciones, "guardar_opcion"):
                    acciones._aplicar_filtro(0)
                anunciar.assert_called_once_with("Filtro: Todos. 0 mensajes")

    def test_la_accion_sobre_la_linea_de_vacio_anuncia_la_fila(self):
        for texto in (_(chat_vacio.VACIO_CHAT),
                      _(chat_vacio.VACIO_CHAT_CONECTADO)):
            with self.subTest(texto=texto):
                acciones = self._acciones(_Lista([texto]))
                with mock.patch.object(chat_acciones, "anunciar") as anunciar:
                    self.assertIsNone(acciones._get_selected_data())
                anunciar.assert_called_once_with(texto)


class TestEmojisEnLaFila(unittest.TestCase):

    def test_la_fila_respeta_la_opcion_de_quitar_emojis(self):
        for limpiar, esperado in ((True, _("solo emojis")), (False, "\U0001f600")):
            with self.subTest(limpiar=limpiar):
                acciones = chat_acciones.AccionesChat(
                    _Lista([]), mock.Mock(), mock.Mock(),
                    {"limpiar_emojis": limpiar}, mock.Mock(), mock.Mock())
                fila = acciones._format_display(
                    "Ana", "\U0001f600", "10:00", "", "")
                self.assertIn(esperado, fila)


if __name__ == "__main__":
    unittest.main()
