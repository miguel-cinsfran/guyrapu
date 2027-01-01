# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del menú Inteligencia artificial de la barra principal."""

import unittest
from unittest import mock

from guyrapu.core.idioma import _
from guyrapu.ui import menu_ia


class TestMenuInteligenciaArtificial(unittest.TestCase):

    def _construir(self):
        etiquetas = []

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()

            def agregar(*args):
                item = mock.Mock()
                item._etiqueta = args[-1]
                etiquetas.append(item)
                return item

            menu.Append.side_effect = agregar
            return menu

        frame = mock.Mock()
        frame._accel.side_effect = lambda accion: "\t" + accion
        barra = mock.Mock()
        with mock.patch.object(menu_ia.wx, "Menu", side_effect=crear_menu):
            menu_ia.construir(frame, barra)
        return frame, barra, etiquetas

    def test_dos_entradas_en_orden_con_su_atajo(self):
        _frame, barra, etiquetas = self._construir()
        self.assertEqual(
            [item._etiqueta for item in etiquetas],
            ["Preguntar a la &IA sobre la imagen…\tpreguntar_ia",
             "Consul&ta rápida a la IA\tconsulta_rapida_ia"])
        self.assertEqual(barra.Append.call_args.args[1],
                         _("Inteligencia arti&ficial"))

    def test_cada_entrada_llama_a_su_funcion(self):
        frame, _barra, etiquetas = self._construir()
        enlaces = {
            llamada.args[0]: llamada.args[1:]
            for llamada in frame._bind_menu.call_args_list}
        self.assertEqual(enlaces[etiquetas[0]],
                         (menu_ia.abrir_ia, frame))
        self.assertEqual(enlaces[etiquetas[1]],
                         (menu_ia.consulta_rapida, frame))

    def test_abrir_ia_abre_la_ventana_con_el_marco(self):
        frame = mock.Mock()
        with mock.patch("guyrapu.ui.ia_ventana.abrir_ventana") as abrir:
            menu_ia.abrir_ia(frame)
        abrir.assert_called_once_with(frame)

    def test_consulta_rapida_consulta_con_el_marco(self):
        frame = mock.Mock()
        with mock.patch("guyrapu.ui.ia_consulta_rapida.consultar") as consultar:
            menu_ia.consulta_rapida(frame)
        consultar.assert_called_once_with(frame)

    def test_gui_menu_no_deja_alias_de_las_funciones_de_ia(self):
        from guyrapu.ui import gui_menu

        self.assertFalse(hasattr(gui_menu, "_abrir_ia"))
        self.assertFalse(hasattr(gui_menu, "_consulta_rapida"))


if __name__ == "__main__":
    unittest.main()
