# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Último paso del Asistente de configuración inicial, con ventanas reales.

Cubre las filas de lo que falta, los botones que llevan a resolverlo, el
resumen con sus títulos en negrita y el alto medido en renglones enteros.
"""

from __future__ import annotations

import unittest
from unittest import mock

import wx

from guyrapu.ui.skin import desplazamiento
from guyrapu.voice import motores
from tests.test_preparar_paso import BasePreparar, hasta_paso
from tests.ventanas_prueba import rect_visible

AIRE_RESUMEN = 16


class BaseFinal(BasePreparar):

    def _final(self, ventana):
        return hasta_paso(ventana, "final", self._click)

    def _ini(self):
        import configparser
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser

    def _cambiar_config(self, cambios):
        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8")
        for viejo, nuevo in cambios:
            self.assertIn(viejo, texto)
            texto = texto.replace(viejo, nuevo, 1)
        ruta.write_text(texto, encoding="utf-8")
        self._cargar()

    def _al_final_con(self, cambios=()):
        if cambios:
            self._cambiar_config(cambios)
        ventana = self._ventana()
        self._final(ventana)
        return ventana, ventana.pasos[ventana._indice]

    @staticmethod
    def _botones_de_falta(final):
        return [hijo for hijo in final.panel.GetChildren()
                if isinstance(hijo, wx.Button) and hijo.IsShown()]

    @staticmethod
    def _rectangulo_y_renglon(final):
        resumen = final.txt_resumen
        rect = desplazamiento._rect(resumen)
        ancho = max(1, rect.right - rect.left)
        total = desplazamiento.alto_texto(resumen, ancho)
        renglon = max(1, total // final._renglones())
        return rect.bottom - rect.top, renglon

    @staticmethod
    def _rotulos_de_falta(final):
        return [hijo.GetLabel() for hijo in final.panel.GetChildren()
                if isinstance(hijo, wx.StaticText) and hijo.IsShown()
                and hijo.GetLabel()]

    @staticmethod
    def _lineas(final):
        return final.txt_resumen.GetValue().splitlines()

    def _sin_voz(self):
        parche = mock.patch.object(
            motores, "listar_voces", return_value=[])
        parche.start()
        self.addCleanup(parche.stop)
        return self._al_final_con()

    def _con_dos_omitidos(self):
        ventana = self._ventana()
        self._click(ventana.btn_siguiente)   # uso
        self._click(ventana.btn_siguiente)   # cuentas
        self._click(ventana.btn_siguiente)   # voz
        self.assertEqual(ventana.pasos[ventana._indice].id, "lectura")
        self._click(ventana.btn_omitir)      # lectura
        self.assertEqual(
            ventana.pasos[ventana._indice].id, "descripciones")
        self._click(ventana.btn_siguiente)   # descripciones
        self.assertEqual(ventana.pasos[ventana._indice].id, "aspecto")
        self._click(ventana.btn_omitir)      # aspecto
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        return ventana, final

    def _voz_omitida_y_sin_voz(self):
        ventana = self._ventana()
        self._click(ventana.btn_siguiente)   # uso
        self._click(ventana.btn_siguiente)   # cuentas
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        self._click(ventana.btn_omitir)      # voz
        return ventana, self._final(ventana)


class TestPasoFinal(BaseFinal):

    def test_p1_sin_voz_es_una_fila_con_boton_a_voz_bold_y_anuncio(self):
        ventana, final = self._sin_voz()
        self.assertEqual(final.id, "final")
        self.assertEqual(final.titulo, "Falta poco")
        self.assertIn("Falta poco", ventana.GetTitle())
        botones = self._botones_de_falta(final)
        self.assertEqual(len(botones), 1)
        self.assertEqual(
            wx.Control.RemoveMnemonics(botones[0].GetLabel()), "Ir a Voz")
        self.assertEqual(botones[0].GetName(), "Ir a Voz, sin voz")
        self.assertEqual(self._rotulos_de_falta(final), ["Sin voz"])
        lineas = self._lineas(final)
        self.assertNotIn("Falta:", lineas)
        self.assertNotIn(
            "No hay ninguna voz. Se resuelve en Preferencias, Voces.",
            lineas)
        self.assertIn("Teclas:", lineas)
        self.assertEqual(wx.Window.FindFocus(), botones[0])
        self.assertEqual(
            self.anunciar.call_args.args[0],
            "Paso 7 de 7. Falta poco. Para empezar, pega el enlace de un "
            "directo en la ventana principal.")

    def test_p1_sin_sesion_al_transmitir_lleva_a_cuentas(self):
        ventana, final = self._al_final_con((
            ("asistente_camino = paso", "asistente_camino = recomendada"),
            ("asistente_uso =", "asistente_uso = transmitir"),
        ))
        self.assertEqual(final.titulo, "Falta poco")
        botones = self._botones_de_falta(final)
        self.assertEqual(len(botones), 1)
        self.assertEqual(
            wx.Control.RemoveMnemonics(botones[0].GetLabel()), "Ir a Cuentas")
        self.assertEqual(
            botones[0].GetName(), "Ir a Cuentas, sin sesión iniciada")
        self.assertEqual(
            self._rotulos_de_falta(final), ["Sin sesión iniciada"])
        self.assertNotIn(
            "Sin sesión iniciada en YouTube ni en TikTok. Se resuelve en "
            "Preferencias, YouTube y TikTok.", self._lineas(final))

    def test_p1_dos_pasos_omitidos_van_juntos_y_llevan_al_primero(self):
        _ventana, final = self._con_dos_omitidos()
        botones = self._botones_de_falta(final)
        self.assertEqual(len(botones), 1)
        self.assertEqual(
            wx.Control.RemoveMnemonics(botones[0].GetLabel()),
            "Ir a Lectura")
        self.assertEqual(
            botones[0].GetName(),
            "Ir a Lectura, sin configurar: Lectura, Sonidos y aspecto")
        self.assertEqual(
            self._rotulos_de_falta(final),
            ["Sin configurar: Lectura, Sonidos y aspecto"])
        lineas = self._lineas(final)
        self.assertFalse(
            [linea for linea in lineas if linea.startswith("Sin configurar")])
        self.assertNotIn(
            "Se resuelve en Ayuda, Asistente de configuración inicial.",
            lineas)

    def test_con_un_solo_paso_omitido_el_boton_no_repite_su_nombre(self):
        ventana = self._ventana()
        hasta_paso(ventana, "aspecto", self._click)
        self._click(ventana.btn_omitir)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(
            self._rotulos_de_falta(final),
            ["Sin configurar: Sonidos y aspecto"])
        self.assertEqual(
            self._botones_de_falta(final)[0].GetName(),
            "Ir a Sonidos y aspecto, sin configurar")

    def test_p1_voz_omitida_y_sin_voz_dan_una_sola_fila(self):
        _ventana, final = self._voz_omitida_y_sin_voz()
        botones = self._botones_de_falta(final)
        self.assertEqual(len(botones), 1)
        self.assertEqual(
            wx.Control.RemoveMnemonics(botones[0].GetLabel()), "Ir a Voz")
        self.assertEqual(botones[0].GetName(), "Ir a Voz, sin voz")
        self.assertEqual(self._rotulos_de_falta(final), ["Sin voz"])
        self.assertNotIn(
            "Sin configurar: Voz", self._rotulos_de_falta(final))

    def test_p1_sin_faltas_no_hay_filas_y_el_foco_queda_en_el_resumen(self):
        _ventana, final = self._al_final_con()
        self.assertEqual(final.titulo, "Todo listo")
        self.assertEqual(self._botones_de_falta(final), [])
        self.assertEqual(self._rotulos_de_falta(final), [])
        self.assertEqual(wx.Window.FindFocus(), final.txt_resumen)

    def test_p2_ir_a_un_paso_y_volver_quita_lo_resuelto_y_no_termina(
            self):
        ventana, final = self._voz_omitida_y_sin_voz()
        boton = self._botones_de_falta(final)[0]
        self._click(boton)
        self.assertTrue(ventana.IsShown())
        self.assertFalse(ventana._terminada)
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        paso_voz = ventana.pasos[ventana._indice]
        self.assertEqual(wx.Window.FindFocus(), paso_voz.primer_control())
        self.assertIn("Paso 3 de 7", self.anunciar.call_args.args[0])
        self.assertIn("Elige la voz que lee el chat",
                      self.anunciar.call_args.args[0])
        self.assertIn(
            "Guyrapu lee el chat con su propia voz", self.anunciar.call_args.args[0])
        self.assertEqual(
            self._ini().get("ui", "preparacion"), "pendiente")
        self._click(ventana.btn_siguiente)
        final = self._final(ventana)
        self.assertEqual(final.titulo, "Todo listo")
        self.assertEqual(self._botones_de_falta(final), [])
        self.assertEqual(self._rotulos_de_falta(final), [])
        self.assertEqual(final.txt_resumen.GetValue().find("Falta:"), -1)
        self.assertEqual(final.txt_resumen.GetValue().find("Sin configurar"), -1)

    def test_p2_ir_y_volver_conserva_lo_elegido_en_otros_pasos(self):
        ventana = self._ventana()
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        self._click(ventana.btn_omitir)
        lectura = ventana.pasos[ventana._indice]
        self.assertEqual(lectura.id, "lectura")
        lectura.chk_nombre.SetValue(False)
        final = self._final(ventana)
        self._click(self._botones_de_falta(final)[0])
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        self._click(ventana.btn_siguiente)
        self.assertEqual(ventana.pasos[ventana._indice].id, "lectura")
        self.assertFalse(ventana.pasos[ventana._indice].chk_nombre.GetValue())
        final = self._final(ventana)
        self.assertEqual(self._botones_de_falta(final), [])

    def test_p3_titulos_de_grupo_en_negrita_sin_cambiar_el_texto(self):
        _ventana, final = self._al_final_con()
        resumen = final.txt_resumen
        self.assertEqual(resumen.GetName(), "Resumen")
        self.assertTrue(resumen.GetWindowStyleFlag() & wx.TE_READONLY)
        self.assertTrue(resumen.GetWindowStyleFlag() & wx.TE_RICH2)
        texto = resumen.GetValue()
        self.assertIn("Teclas:", texto)
        self.assertIn("Elegido:", texto)
        for titulo in ("Teclas:", "Elegido:"):
            pos = texto.index(titulo)
            atributo = wx.TextAttr()
            self.assertTrue(resumen.GetStyle(pos, atributo))
            self.assertEqual(
                atributo.GetFont().GetWeight(), wx.FONTWEIGHT_BOLD)
        pos = texto.index("F6: pasar entre las partes de la ventana")
        atributo = wx.TextAttr()
        self.assertTrue(resumen.GetStyle(pos, atributo))
        self.assertNotEqual(
            atributo.GetFont().GetWeight(), wx.FONTWEIGHT_BOLD)
        self.assertFalse(texto.startswith("Falta:"))
        self.assertNotIn("\n\n\n", texto)

    def test_p4_el_alto_del_resumen_es_renglones_enteros_mas_el_aire(self):
        ventana, final = self._al_final_con()
        resumen = final.txt_resumen
        for alto_ventana in (520, 400):
            with self.subTest(alto=alto_ventana):
                ventana.SetClientSize((760, alto_ventana))
                wx.Yield()
                alto = resumen.GetSize().height
                renglon = resumen.GetCharHeight()
                self.assertEqual((alto - AIRE_RESUMEN) % renglon, 0)
                self.assertEqual(alto, resumen.GetMinSize().height)
                self.assertGreaterEqual(alto, renglon + AIRE_RESUMEN)
                self.assertLessEqual(
                    rect_visible(resumen).GetBottom(),
                    final.panel.GetClientSize().height)
                alto_rect, renglon_texto = self._rectangulo_y_renglon(final)
                self.assertGreater(alto_rect, 0)
                self.assertEqual(alto_rect % renglon_texto, 0)

    def test_p4_con_faltas_el_resumen_cede_lugar_y_no_corta_renglones(self):
        ventana, final = self._voz_omitida_y_sin_voz()
        resumen = final.txt_resumen
        for alto_ventana in (520, 400):
            with self.subTest(alto=alto_ventana):
                ventana.SetClientSize((760, alto_ventana))
                wx.Yield()
                alto = resumen.GetSize().height
                renglon = resumen.GetCharHeight()
                self.assertEqual((alto - AIRE_RESUMEN) % renglon, 0)
                self.assertEqual(alto, resumen.GetMinSize().height)
                alto_rect, renglon_texto = self._rectangulo_y_renglon(final)
                self.assertGreater(alto_rect, 0)
                self.assertEqual(alto_rect % renglon_texto, 0)

    def test_falta_de_un_paso_que_no_esta_entre_los_visibles_no_lleva_boton(
            self):
        ventana = self._ventana()
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            self._final(ventana)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(len(self._botones_de_falta(final)), 1)
        visibles = ventana._contexto.visibles
        ventana._contexto.visibles = tuple(
            paso_id for paso_id in visibles if paso_id != "voz")
        final.refrescar()
        wx.Yield()
        self.assertEqual(self._botones_de_falta(final), [])
        self.assertEqual(
            self._rotulos_de_falta(final),
            ["No hay ninguna voz. Se resuelve en Preferencias, Voces."])
        self.assertIn("Resumen", [
            hijo.GetName() for hijo in final.panel.GetChildren()
            if isinstance(hijo, wx.TextCtrl)])

    def test_p5_y_orden_de_tab_filas_resumen_atras_siguiente_y_omitir(self):
        ventana, final = self._al_final_con((
            ("asistente_camino = paso", "asistente_camino = recomendada"),
            ("asistente_uso =", "asistente_uso = transmitir"),
        ))
        # Con la voz elegida falta solo la sesión, y Omitir está oculto.
        self.assertEqual(len(self._botones_de_falta(final)), 1)
        boton = self._botones_de_falta(final)[0]
        self.assertEqual(wx.Window.FindFocus(), boton)
        orden = [boton]
        actual = boton
        for _ in range(6):
            actual.Navigate(wx.NavigationKeyEvent.IsForward)
            wx.Yield()
            nuevo = wx.Window.FindFocus()
            if not nuevo or nuevo is actual or nuevo in orden:
                break
            orden.append(nuevo)
            actual = nuevo
        self.assertIn(final.txt_resumen, orden)
        self.assertIn(ventana.btn_atras, orden)
        self.assertIn(ventana.btn_siguiente, orden)
        self.assertLess(orden.index(boton), orden.index(final.txt_resumen))
        self.assertLess(
            orden.index(final.txt_resumen), orden.index(ventana.btn_atras))
        self.assertLess(
            orden.index(ventana.btn_atras), orden.index(ventana.btn_siguiente))

    def test_omitir_va_ultimo_en_el_tab_aunque_se_vea_a_la_izquierda(self):
        ventana = self._ventana()
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        paso = ventana.pasos[ventana._indice]
        self.assertEqual(paso.id, "voz")
        self.assertTrue(ventana.btn_omitir.IsShown())
        self.assertLess(
            ventana.btn_omitir.GetScreenRect().x,
            ventana.btn_siguiente.GetScreenRect().x)
        ventana.btn_atras.SetFocus()
        wx.Yield()
        ventana.btn_atras.Navigate(wx.NavigationKeyEvent.IsForward)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), ventana.btn_siguiente)
        ventana.btn_siguiente.Navigate(wx.NavigationKeyEvent.IsForward)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), ventana.btn_omitir)


if __name__ == "__main__":
    unittest.main()
