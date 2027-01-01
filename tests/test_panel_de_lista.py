# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La base de las páginas de lista de Interacción.

Abre ventanas.
"""

import unittest

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import (
    comandos_ventana, disparadores_ventana, encuestas_ventana,
    estilos_ventana, medios_ventana, mensajes_automaticos_ventana,
    metas_ventana, panel_de_coleccion, panel_de_lista, preguntas_ventana)
from guyrapu.ui.lista_acciones import Accion
from tests.ventanas_prueba import app_de_prueba, destruir


def _ventanas_en_orden(sizer):
    ventanas = []
    for item in sizer.GetChildren():
        if item.GetWindow() is not None:
            ventanas.append(item.GetWindow())
        elif item.GetSizer() is not None:
            ventanas.extend(_ventanas_en_orden(item.GetSizer()))
    return ventanas


class PanelMinimo(panel_de_lista.PanelDeLista):

    NOMBRE_PANEL = "PanelMinimo"
    ROTULO = N_("Lista de &prueba:")
    NOMBRE_LISTA = "ListaMinima"
    NOMBRE_ACCESIBLE = N_("Elementos de prueba")
    VACIO = N_("No hay elementos de prueba.")
    BOTONES = ("agregar", "editar", "pausar")

    def __init__(self, padre):
        super().__init__(padre)
        self.elementos = ["Uno", "Dos"]
        self.llamadas = []
        self.crear_controles()

    def _armar_acciones(self):
        return (
            Accion("agregar", _("A&gregar"), self._agregar,
                   necesita_elemento=False),
            Accion("editar", _("&Editar"), self._editar, tecla="intro"),
            Accion("pausar", _("&Pausar o reanudar"), self._pausar),
            Accion("eliminar", _("E&liminar"), self._eliminar,
                   tecla="suprimir"),
        )

    def _textos(self):
        return list(self.elementos)

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self.elementos):
            return None
        return self.elementos[indice]

    def _antes_de_lista(self, sizer):
        self.nota = wx.StaticText(self, label="Nota")
        sizer.Add(self.nota, 0)

    def _despues_de_lista(self, sizer):
        self.extra = wx.StaticText(self, label="Extra")
        sizer.Add(self.extra, 0)

    def _agregar(self):
        self.llamadas.append("agregar")

    def _editar(self):
        self.llamadas.append("editar")

    def _pausar(self):
        self.llamadas.append("pausar")

    def _eliminar(self):
        self.llamadas.append("eliminar")


class PanelDeListaTest(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)

    def _panel(self):
        panel = PanelMinimo(self.marco)
        self.addCleanup(destruir, panel)
        return panel

    def test_arma_rotulo_lista_botones_sin_tomar_el_foco(self):
        self.marco.Show()
        self.addCleanup(self.marco.Hide)
        panel = self._panel()
        self.assertEqual(panel.GetName(), "PanelMinimo")
        self.assertEqual(panel.lista.GetName(), "Elementos de prueba")
        self.assertEqual(
            [panel.lista.GetString(0), panel.lista.GetString(1)],
            ["Uno", "Dos"])
        botones = [hijo for hijo in panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertEqual(
            [boton.GetLabel() for boton in botones],
            ["A&gregar", "&Editar", "&Pausar o reanudar", "E&liminar"])
        self.assertIsNot(wx.Window.FindFocus(), panel.lista)

    def test_la_linea_vacia_sale_de_la_clase(self):
        panel = self._panel()
        panel.elementos = []
        panel.fijar()
        self.assertEqual(panel.lista.GetString(0), "No hay elementos de prueba.")

    def test_los_ganchos_van_antes_y_despues_de_la_lista(self):
        panel = self._panel()
        ventanas = _ventanas_en_orden(panel.GetSizer())
        self.assertEqual(
            ventanas[:4],
            [panel.nota, ventanas[1], panel.lista, panel.extra])
        self.assertEqual(ventanas[1].GetLabel(), "Lista de &prueba:")

    def test_las_acciones_de_la_pagina_salen_de_su_lista(self):
        panel = self._panel()
        id_boton = panel.lista_acciones._accion("eliminar")
        self.assertEqual(id_boton.etiqueta, "E&liminar")
        panel.lista_acciones.ejecutar("agregar")
        panel.lista.SetSelection(1)
        panel.lista_acciones.ejecutar("editar")
        self.assertEqual(panel.elegido(), 1)
        self.assertEqual(panel.llamadas, ["agregar", "editar"])

    def test_fijar_deja_el_foco_y_la_seleccion(self):
        panel = self._panel()
        self.marco.Show()
        self.addCleanup(self.marco.Hide)
        panel.fijar(1)
        self.assertEqual(panel.elegido(), 1)
        self.assertEqual(panel.lista.GetSelection(), 1)
        self.assertIs(wx.Window.FindFocus(), panel.lista)

    def test_las_ocho_paginas_comparten_el_armado(self):
        paginas = (
            comandos_ventana.PanelComandos,
            disparadores_ventana.PanelDisparadores,
            encuestas_ventana.PanelEncuestas,
            estilos_ventana.PanelEstilos,
            medios_ventana.PanelMedios,
            mensajes_automaticos_ventana.PanelMensajesAutomaticos,
            metas_ventana.PanelMetas,
            preguntas_ventana.PanelPreguntas,
        )
        for clase in paginas:
            with self.subTest(pagina=clase.__name__):
                self.assertTrue(issubclass(clase, panel_de_lista.PanelDeLista))
                for metodo in ("crear_controles", "_fila_de_botones",
                               "fijar", "elegido"):
                    self.assertNotIn(metodo, clase.__dict__)

    def test_estilos_y_preguntas_usan_solo_la_base_de_lista(self):
        for clase in (estilos_ventana.PanelEstilos,
                      preguntas_ventana.PanelPreguntas):
            with self.subTest(pagina=clase.__name__):
                self.assertTrue(issubclass(clase, panel_de_lista.PanelDeLista))
                self.assertFalse(
                    issubclass(clase, panel_de_coleccion.PanelDeColeccion))


if __name__ == "__main__":
    unittest.main()
