# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso Chat en el vídeo del Asistente de configuración inicial.

Abren ventanas reales. El diseño no se aplica contra OBS ni contra el
servidor del chat.
"""

from __future__ import annotations

import configparser
import contextlib
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import rutas_escena
from guyrapu.obs import disenos_chat, disenos_chat_propios
from guyrapu.ui import diseno_de_chat, gui_aplicar_preferencias
from tests.letras_acceso import ingles, letras_repetidas
from tests.test_preparar_paso import BasePreparar
from tests.ventanas_prueba import destruir

IDIOMAS = (("es", contextlib.nullcontext), ("en", ingles))


class TestPrepararChatVideo(BasePreparar):

    def setUp(self):
        super().setUp()
        parche = mock.patch.object(diseno_de_chat, "anunciar")
        self.anunciar_diseno = parche.start()
        self.addCleanup(parche.stop)

    def _ini(self):
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser

    def _valores_ini(self):
        parser = self._ini()
        return {seccion: dict(parser[seccion])
                for seccion in parser.sections()}

    def _elegir_uso(self, ventana, transmitir):
        uso = ventana.pasos[0]
        uso.rad_uso.SetSelection(1 if transmitir else 0)
        evento = wx.CommandEvent(wx.wxEVT_RADIOBOX, uso.rad_uso.GetId())
        evento.SetEventObject(uso.rad_uso)
        uso.rad_uso.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _hasta(self, ventana, paso_id):
        for _ in range(len(ventana.pasos) + 2):
            if ventana.pasos[ventana._indice].id == paso_id:
                return ventana.pasos[ventana._indice]
            self._click(ventana.btn_siguiente)
        raise AssertionError(f"no llegó al paso {paso_id}")

    def _al_chat_video(self, ventana):
        self._elegir_uso(ventana, True)
        return self._hasta(ventana, "chat_video")

    def _crear_propio(self, nombre="Azul", descripcion="Fondo azul"):
        clave, motivo = disenos_chat_propios.crear(
            rutas_escena.disenos_chat_propios(), nombre, descripcion,
            "tarjetas", {"radio": 20})
        self.assertEqual(motivo, "")
        return clave

    def test_p1_aparece_solo_si_se_transmite_y_cuenta_en_el_total(self):
        ventana = self._ventana()
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura", "aspecto",
                          "final"])
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 6, Uso. Asistente de configuración inicial")
        self._elegir_uso(ventana, True)
        self._click(ventana.btn_siguiente)
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura", "aspecto",
                          "chat_video", "obs", "equipo", "final"])
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 9, Cuentas. Asistente de configuración inicial")
        self.assertIn("Paso 2 de 9", self.anunciar.call_args.args[0])
        self._click(ventana.btn_atras)
        self._elegir_uso(ventana, False)
        self._click(ventana.btn_siguiente)
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura", "aspecto",
                          "final"])
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 6, Cuentas. Asistente de configuración inicial")
        self.assertIn("Paso 2 de 6", self.anunciar.call_args.args[0])

    def test_p1_con_aplicacion_de_ia_el_paso_va_antes_de_ia(self):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        self._elegir_uso(ventana, True)
        self._click(ventana.btn_siguiente)
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura", "aspecto",
                          "chat_video", "obs", "equipo", "ia", "final"])

    def test_p2_ofrece_fabrica_y_propios_con_descripcion_y_orden_de_tab(self):
        self._crear_propio()
        ventana = self._ventana()
        paso = self._al_chat_video(ventana)
        self.assertEqual(paso.nombre, "Chat en el vídeo")
        self.assertEqual(paso.titulo,
                         "Elige cómo se ve el chat en el vídeo")
        self.assertEqual(
            paso.frase,
            "Es lo que ve el público de tu directo. Se puede cambiar cuando "
            "quieras en Preferencias.")
        lista = paso.cho_diseno_chat
        self.assertEqual(
            [lista.GetString(i) for i in range(lista.GetCount())],
            ["Tarjetas", "Subtítulos", "Burbujas", "Azul"])
        self.assertEqual(lista.GetName(), "Diseño del chat en el vídeo")
        self.assertEqual(lista.GetStringSelection(), "Tarjetas")
        campo = paso.txt_aspecto_chat
        self.assertEqual(campo.GetName(), "Aspecto para el público")
        self.assertEqual(campo.GetValue(),
                         disenos_chat.por_clave("tarjetas").descripcion)
        estilo = campo.GetWindowStyle()
        self.assertTrue(estilo & wx.TE_READONLY)
        self.assertTrue(estilo & wx.TE_MULTILINE)
        enfocables = [hijo.GetName()
                      for hijo in paso.panel.GetChildren()
                      if hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(enfocables,
                         ["Diseño del chat en el vídeo",
                          "Aspecto para el público"])
        self.assertIs(paso.primer_control(), lista)
        self.assertIs(wx.Window.FindFocus(), lista)
        etiquetas = [hijo.GetLabel() for hijo in paso.panel.GetChildren()
                     if isinstance(hijo, wx.StaticText)]
        self.assertIn("&Diseño del chat en el vídeo:", etiquetas)
        self.assertIn("Aspecto para el público:", etiquetas)

    def test_p3_cambiar_de_diseno_anuncia_su_descripcion(self):
        ventana = self._ventana()
        paso = self._al_chat_video(ventana)
        self.anunciar_diseno.assert_not_called()
        lista = paso.cho_diseno_chat
        lista.SetValue("burbujas")
        evento = wx.CommandEvent(wx.wxEVT_CHOICE, lista.GetId())
        evento.SetEventObject(lista)
        lista.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        descripcion = disenos_chat.por_clave("burbujas").descripcion
        self.assertEqual(paso.txt_aspecto_chat.GetValue(), descripcion)
        self.anunciar_diseno.assert_called_once_with(descripcion)

    def test_p4_siguiente_sin_tocar_no_escribe_ni_aplica(self):
        ventana = self._ventana()
        self._al_chat_video(ventana)
        antes = self._valores_ini()
        with mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios") as aplicar:
            self._click(ventana.btn_siguiente)
            self.assertEqual(ventana.pasos[ventana._indice].id, "obs")
            self._click(ventana.btn_siguiente)
            self._click(ventana.btn_siguiente)
        self.assertEqual(ventana.pasos[ventana._indice].id, "final")
        self.assertEqual(self._valores_ini(), antes)
        aplicar.assert_not_called()

    def test_p4_cambiar_el_diseno_escribe_solo_ese_ajuste_y_lo_aplica(self):
        ventana = self._ventana()
        paso = self._al_chat_video(ventana)
        antes = self._valores_ini()
        lista = paso.cho_diseno_chat
        lista.SetValue("burbujas")
        evento = wx.CommandEvent(wx.wxEVT_CHOICE, lista.GetId())
        evento.SetEventObject(lista)
        lista.GetEventHandler().ProcessEvent(evento)
        with mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios") as aplicar:
            self._click(ventana.btn_siguiente)
            self.assertEqual(ventana.pasos[ventana._indice].id, "obs")
            self._click(ventana.btn_siguiente)
            self._click(ventana.btn_siguiente)
        despues = self._valores_ini()
        self.assertEqual(ventana.pasos[ventana._indice].id, "final")
        self.assertEqual(despues["overlay"]["diseno_chat"], "burbujas")
        self.assertEqual(self.frame._config["overlay_diseno_chat"],
                         "burbujas")
        cambios = {
            (seccion, clave)
            for seccion in set(antes) | set(despues)
            for clave in set(antes.get(seccion, {}))
            | set(despues.get(seccion, {}))
            if antes.get(seccion, {}).get(clave)
            != despues.get(seccion, {}).get(clave)
        }
        self.assertEqual(cambios, {("overlay", "diseno_chat")})
        aplicar.assert_called_once()

    def test_p4_omitir_no_cambia_nada(self):
        ventana = self._ventana()
        paso = self._al_chat_video(ventana)
        antes = self._valores_ini()
        paso.cho_diseno_chat.SetValue("burbujas")
        with mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios") as aplicar:
            self._click(ventana.btn_omitir)
            self.assertEqual(ventana.pasos[ventana._indice].id, "obs")
            self._click(ventana.btn_siguiente)
            self._click(ventana.btn_siguiente)
        self.assertEqual(ventana.pasos[ventana._indice].id, "final")
        self.assertEqual(self._valores_ini(), antes)
        self.assertEqual(self.frame._config["overlay_diseno_chat"],
                         "tarjetas")
        aplicar.assert_not_called()

    def test_p6_resumen_sin_transmitir_no_dice_el_diseno(self):
        ventana = self._ventana()
        final = self._hasta(ventana, "final")
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertIn("Transmitir desde este equipo: No", lineas)
        self.assertFalse(
            [linea for linea in lineas
             if linea.startswith("Diseño del chat en el vídeo:")])

    def test_p6_resumen_con_transmitir_dice_el_diseno_elegido(self):
        ventana = self._ventana()
        paso = self._al_chat_video(ventana)
        lista = paso.cho_diseno_chat
        lista.SetValue("burbujas")
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        lineas = final.txt_resumen.GetValue().splitlines()
        indice = lineas.index("Transmitir desde este equipo: Sí")
        self.assertEqual(
            lineas[indice + 1],
            "Diseño del chat en el vídeo: Burbujas.")
        self.assertEqual(
            lineas[indice + 2],
            "Al terminar: se instala OBS y se preparan los perfiles.")
        self.assertEqual(
            lineas[indice + 3],
            "Al terminar se agrega a OBS: micrófono.")
        self.assertTrue(
            lineas[indice + 4].startswith(("Sesión iniciada",
                                           "Sin sesión iniciada")))

    def test_p6_resumen_muestra_el_nombre_visible_de_un_diseno_propio(self):
        clave = self._crear_propio("Celeste", "Fondo celeste")
        ventana = self._ventana()
        paso = self._al_chat_video(ventana)
        lista = paso.cho_diseno_chat
        lista.SetValue(clave)
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        final = ventana.pasos[ventana._indice]
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertIn("Diseño del chat en el vídeo: Celeste.", lineas)

    def test_ninguna_letra_de_acceso_choca_en_espaniol_y_en_ingles(self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                ventana = self._ventana()
                try:
                    paso = self._al_chat_video(ventana)
                    contenedor = SimpleNamespace(GetChildren=lambda: [
                        paso.panel, ventana.btn_atras,
                        ventana.btn_siguiente, ventana.btn_omitir])
                    self.assertEqual(letras_repetidas(contenedor), {})
                finally:
                    destruir(ventana)


if __name__ == "__main__":
    unittest.main()
