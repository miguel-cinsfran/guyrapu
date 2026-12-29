# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas con ventanas de la ficha de accesibilidad de la galería.

Abren un diálogo real con los tres defectos pedidos, un diálogo cuyo foco se
sale y una muestra real de la galería recorrida en su propio proceso.
"""

import unittest

import wx

from qa import ventanas_escritorio
from qa.nvda import fichas_galeria
from tests.ventanas_prueba import app_de_prueba, destruir


class TestFichaDeGaleria(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo_con_defectos(self):
        dialogo = wx.Dialog(None, title="Ficha de prueba",
                            name="DialogoFichaGaleria")
        self.addCleanup(destruir, dialogo)
        sin_nombre = wx.Button(dialogo, label="", name="", size=(80, 28))
        aceptar = wx.Button(dialogo, label="&Aceptar", name="Aceptar")
        agregar = wx.Button(dialogo, label="&Agregar", name="Agregar")
        listo = wx.Button(dialogo, label="&Listo", name="Listo")
        sin_tab = wx.TextCtrl(dialogo, style=wx.TE_READONLY,
                              name="Campo sin Tab")
        caja = wx.BoxSizer(wx.VERTICAL)
        for control in (sin_nombre, aceptar, agregar, listo, sin_tab):
            caja.Add(control, 0, wx.ALL, 6)
        dialogo.SetSizer(caja)
        dialogo.Show()
        dialogo.Layout()
        wx.SafeYield()
        visibles = [handle for handle, _titulo, _pid
                    in ventanas_escritorio.ventanas_visibles()]
        self.assertIn(int(dialogo.GetHandle()), visibles)
        listo.SetFocus()
        wx.SafeYield()
        return dialogo, {
            "sin_nombre": sin_nombre, "aceptar": aceptar,
            "agregar": agregar, "listo": listo, "sin_tab": sin_tab,
        }

    def test_p2_p3_p5_un_dialogo_real_marca_sus_defectos_y_nada_mas(self):
        dialogo, controles = self._dialogo_con_defectos()
        resultado = fichas_galeria.recorrer_ventana(dialogo, "prueba")
        hallazgos = resultado["hallazgos"]
        reglas = [hallazgo["regla"] for hallazgo in hallazgos]
        self.assertEqual(
            sorted(reglas),
            ["fuera_del_tab", "letra_repetida", "sin_nombre"],
            hallazgos)
        sin_nombre = [h for h in hallazgos if h["regla"] == "sin_nombre"]
        self.assertEqual(len(sin_nombre), 1)
        self.assertIn(str(controles["sin_nombre"].GetHandle()),
                      sin_nombre[0]["control"])
        fuera = [h for h in hallazgos if h["regla"] == "fuera_del_tab"]
        self.assertEqual(len(fuera), 1)
        self.assertIn("Campo sin Tab", fuera[0]["control"])
        letra = [h for h in hallazgos if h["regla"] == "letra_repetida"]
        self.assertEqual(len(letra), 1)
        self.assertIn("Aceptar", letra[0]["control"])
        self.assertIn("Agregar", letra[0]["control"])
        for hallazgo in hallazgos:
            self.assertEqual(hallazgo["muestra"], "prueba")

    def _dialogo_que_sale(self, otro):
        dialogo = wx.Dialog(None, title="Foco que se sale",
                            name="DialogoFocoQueSale")
        self.addCleanup(destruir, dialogo)
        primero = wx.Button(dialogo, label="&Primero", name="Primero")
        fuga = wx.Button(dialogo, label="&Fuga", name="Fuga")

        def salir(_evento):
            otro.SetFocus()

        fuga.Bind(wx.EVT_SET_FOCUS, salir)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(primero, 0, wx.ALL, 6)
        caja.Add(fuga, 0, wx.ALL, 6)
        dialogo.SetSizer(caja)
        dialogo.Show()
        dialogo.Layout()
        wx.SafeYield()
        primero.SetFocus()
        wx.SafeYield()
        return dialogo

    def test_p6_marca_el_foco_que_se_sale_y_sigue_con_la_otra_ventana(self):
        otro = wx.Dialog(None, title="Otra ventana", name="DialogoOtra")
        self.addCleanup(destruir, otro)
        boton = wx.Button(otro, label="&Otra", name="Otra")
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(boton, 0, wx.ALL, 6)
        otro.SetSizer(caja)
        otro.Show()
        otro.Layout()
        wx.SafeYield()
        dialogo = self._dialogo_que_sale(otro)
        hallazgos = fichas_galeria.recorrer_ventana(
            dialogo, "fuga")["hallazgos"]
        self.assertEqual(len(hallazgos), 1)
        self.assertEqual(hallazgos[0]["regla"], "foco_trabado")
        self.assertTrue(hallazgos[0]["detalle"])

        sano = wx.Dialog(None, title="Sana", name="DialogoSana")
        self.addCleanup(destruir, sano)
        sano_boton = wx.Button(sano, label="&Listo", name="Listo")
        caja_sana = wx.BoxSizer(wx.VERTICAL)
        caja_sana.Add(sano_boton, 0, wx.ALL, 6)
        sano.SetSizer(caja_sana)
        sano.Show()
        sano.Layout()
        wx.SafeYield()
        sano_boton.SetFocus()
        wx.SafeYield()
        self.assertEqual(
            fichas_galeria.recorrer_ventana(sano, "sana")["hallazgos"], [])

    def test_r5_selector_de_carpeta_no_se_marca_fuera_del_tab(self):
        dialogo = wx.Dialog(None, title="Selector de carpeta",
                            name="DialogoSelectorCarpeta")
        self.addCleanup(destruir, dialogo)
        etiqueta = wx.StaticText(dialogo, label="Carpeta de &música:")
        picker = wx.DirPickerCtrl(
            dialogo, path="C:/temp", name="Carpeta de música",
            message="Elige la carpeta de música")
        if hasattr(picker, "GetTextCtrl"):
            from guyrapu.ui import accesibilidad
            accesibilidad.nombre_accesible(
                picker.GetTextCtrl(), "Carpeta de música")
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(etiqueta, 0, wx.ALL, 6)
        caja.Add(picker, 0, wx.EXPAND | wx.ALL, 6)
        dialogo.SetSizer(caja)
        dialogo.Show()
        dialogo.Layout()
        wx.SafeYield()
        picker.SetFocus()
        wx.SafeYield()
        resultado = fichas_galeria.recorrer_ventana(
            dialogo, "preferencias")
        fuera = [hallazgo for hallazgo in resultado["hallazgos"]
                 if hallazgo["regla"] == "fuera_del_tab"
                 and "Carpeta de música" in hallazgo["control"]]
        self.assertEqual(fuera, [])

    def test_r6_marca_nombre_distinto_con_un_cuadro_de_solo_lectura(self):
        from guyrapu.core import nombre_msaa
        from guyrapu.ui import accesibilidad

        dialogo = wx.Dialog(None, title="Nombre distinto",
                            name="DialogoNombreDistinto")
        self.addCleanup(destruir, dialogo)
        boton = wx.Button(dialogo, label="&Iniciar", name="Iniciar")
        campo = wx.TextCtrl(
            dialogo, style=wx.TE_MULTILINE | wx.TE_READONLY,
            name="Resumen")
        accesibilidad.nombre_accesible(campo, "Resumen")
        nombre_msaa.poner(campo.GetHandle(), "Iniciar")
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(boton, 0, wx.ALL, 6)
        caja.Add(campo, 0, wx.EXPAND | wx.ALL, 6)
        dialogo.SetSizer(caja)
        dialogo.Show()
        dialogo.Layout()
        wx.SafeYield()
        campo.SetFocus()
        wx.SafeYield()
        resultado = fichas_galeria.recorrer_ventana(dialogo, "prueba")
        hallazgos = [hallazgo for hallazgo in resultado["hallazgos"]
                     if hallazgo["regla"] == "nombre_distinto"]
        self.assertEqual(len(hallazgos), 1)
        self.assertIn("Resumen", hallazgos[0]["control"])
        self.assertIn("Iniciar", hallazgos[0]["detalle"])

    def test_abre_una_muestra_real_de_la_galeria_y_la_recorre(self):
        resultado = fichas_galeria._una_muestra("principal_desconectada")
        self.assertEqual(resultado["muestra"], "principal_desconectada")
        self.assertGreaterEqual(len(resultado["paginas"]), 3)
        self.assertIn("Chat del directo", resultado["paginas"])
        self.assertTrue(isinstance(resultado["hallazgos"], list))
        reglas = {hallazgo["regla"] for hallazgo in resultado["hallazgos"]}
        self.assertNotIn("fallo_muestra", reglas)


if __name__ == "__main__":
    unittest.main()
