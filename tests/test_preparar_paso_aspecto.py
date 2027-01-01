# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso Sonidos y aspecto del Asistente de configuración inicial.

Abren ventanas reales. Ninguna prueba suena de verdad.
"""

from __future__ import annotations

import configparser
import contextlib
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.core import config_predeterminada
from guyrapu.ui import gui_aplicar_preferencias, preparar_aspecto
from guyrapu.ui import tema_de_sonido
from tests.letras_acceso import ingles, letras_repetidas
from tests.test_preparar_paso import BasePreparar, hasta_paso
from tests.ventanas_prueba import destruir

IDIOMAS = (("es", contextlib.nullcontext), ("en", ingles))
NOMBRES = [
    "Tema de sonido",
    "Reproducir sonido de inicio",
    "Mostrar a Guy, el pájaro",
    "Guy suena por su cuenta de vez en cuando",
    "Tamaño de letra del chat",
]


class TestPasoAspecto(BasePreparar):

    def setUp(self):
        super().setUp()
        (self.carpeta / "sounds.ini").write_text(
            "[sonidos]\nvolumen = 0.7\ntema = default\n", encoding="utf-8")
        for tema in ("default", "suave"):
            (self.carpeta / "sounds" / "themes" / tema).mkdir(parents=True)
        parche = mock.patch.object(tema_de_sonido._snd, "reproducir_archivo")
        self.oir = parche.start()
        self.addCleanup(parche.stop)
        parche = mock.patch.object(tema_de_sonido._snd, "cargar")
        self.cargar = parche.start()
        self.addCleanup(parche.stop)

    def _ini(self):
        parser = configparser.ConfigParser(interpolation=None,
                                           default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser

    def _instantanea(self):
        ruta = self.carpeta / "sounds.ini"
        return (self.carpeta / "config.ini").read_text(encoding="utf-8"), (
            ruta.read_text(encoding="utf-8") if ruta.exists() else None)

    def _mostrar(self, ventana, paso_id):
        indice = ventana._indice_de(paso_id)
        self.assertGreaterEqual(indice, 0)
        ventana._mostrar_paso(indice)
        wx.Yield()
        return ventana.pasos[indice]

    def _hasta(self, ventana, paso_id):
        return hasta_paso(ventana, paso_id, self._click)

    def test_p1_aparece_despues_de_lectura_antes_de_ia_y_sin_ia(self):
        for presentes, esperados in (
                (["claude_code"],
                 ["uso", "cuentas", "voz", "lectura", "descripciones",
                  "aspecto", "ia", "final"]),
                ([], ["uso", "cuentas", "voz", "lectura", "descripciones",
                      "aspecto", "final"])):
            with self.subTest(presentes=presentes):
                self._presentes = presentes
                ventana = self._ventana()
                try:
                    self.assertEqual([paso.id for paso in ventana.pasos],
                                     esperados)
                    paso = self._mostrar(ventana, "aspecto")
                    self.assertEqual(paso.nombre, "Sonidos y aspecto")
                    self.assertEqual(paso.titulo,
                                     "Elige cómo suena y cómo se ve")
                    self.assertEqual(
                        paso.frase,
                        "Se puede cambiar cuando quieras en Preferencias.")
                    self.assertTrue(
                        preparar_aspecto.PasoAspecto.corresponde(
                            ventana._contexto))
                finally:
                    destruir(ventana)

    def test_p2_controles_en_orden_con_nombre_de_preferencias(self):
        ventana = self._ventana()
        try:
            paso = self._mostrar(ventana, "aspecto")
            enfocables = [hijo.GetName()
                          for hijo in paso.panel.GetChildren()
                          if hijo.AcceptsFocusFromKeyboard()]
            self.assertEqual(enfocables, NOMBRES)
            self.assertEqual(paso.cho_tema.GetString(0), "Predeterminado")
            self.assertEqual(paso.chk_sonido_inicio.GetLabel(),
                             "Reproducir sonido de &inicio")
            self.assertEqual(paso.chk_guy_mostrar.GetLabel(),
                             "&Mostrar a Guy, el pájaro")
            self.assertEqual(paso.chk_guy.GetLabel(),
                             "G&uy suena por su cuenta de vez en cuando")
            self.assertEqual(
                paso.sp_fuente.GetName(), "Tamaño de letra del chat")
            self.assertTrue(paso.chk_sonido_inicio.GetValue())
            self.assertTrue(paso.chk_guy_mostrar.GetValue())
            self.assertTrue(paso.chk_guy.GetValue())
            self.assertEqual(paso.sp_fuente.GetValue(), 12)
        finally:
            destruir(ventana)

    def test_foco_en_el_tema_y_anuncio_del_paso_al_llegar(self):
        ventana = self._ventana()
        try:
            paso = self._hasta(ventana, "aspecto")
            self.assertEqual(wx.Window.FindFocus(), paso.cho_tema)
            self.assertEqual(
                self.anunciar.call_args.args[0],
                "Paso 6 de 7. Elige cómo suena y cómo se ve. Se puede "
                "cambiar cuando quieras en Preferencias.")
            self.assertEqual(ventana.pasos[ventana._indice].id, "aspecto")
        finally:
            destruir(ventana)

    def test_ninguna_letra_de_acceso_choca_en_espaniol_y_en_ingles(self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                ventana = self._ventana()
                try:
                    paso = self._mostrar(ventana, "aspecto")
                    contenedor = SimpleNamespace(GetChildren=lambda: [
                        paso.panel, ventana.btn_atras,
                        ventana.btn_siguiente, ventana.btn_omitir])
                    self.assertEqual(letras_repetidas(contenedor), {})
                finally:
                    destruir(ventana)

    def test_p3_al_cambiar_el_tema_suena_la_muestra_sin_aplicar(self):
        ventana = self._ventana()
        try:
            paso = self._hasta(ventana, "aspecto")
            antes = self._instantanea()
            self.anunciar.reset_mock()
            paso.cho_tema.SetStringSelection("Suave")
            evento = wx.CommandEvent(wx.wxEVT_CHOICE,
                                     paso.cho_tema.GetId())
            evento.SetEventObject(paso.cho_tema)
            evento.SetInt(paso.cho_tema.GetSelection())
            with mock.patch.object(gui_aplicar_preferencias,
                                   "aplicar_cambios") as aplicar:
                paso.cho_tema.GetEventHandler().ProcessEvent(evento)
                wx.Yield()
            self.oir.assert_called_once_with(
                config.ruta_muestra_tema("suave"))
            self.assertEqual(self._instantanea(), antes)
            aplicar.assert_not_called()
            self.anunciar.assert_not_called()
        finally:
            destruir(ventana)

    def test_p4_la_casilla_de_guy_se_muda_de_lectura_a_aspecto(self):
        texto = config_predeterminada.generar_texto().replace(
            "sonidos = todo", "sonidos = al_tocar", 1).replace(
            "asistente_camino =", "asistente_camino = paso", 1)
        (self.carpeta / "config.ini").write_text(texto, encoding="utf-8")
        self._cargar()
        ventana = self._ventana()
        try:
            lectura = self._mostrar(ventana, "lectura")
            self.assertFalse(hasattr(lectura, "chk_guy"))
            self.assertNotIn(
                "Guy suena por su cuenta de vez en cuando",
                [hijo.GetName() for hijo in lectura.panel.GetChildren()
                 if hijo.GetName()])
            aspecto = self._mostrar(ventana, "aspecto")
            self.assertFalse(aspecto.chk_guy.GetValue())
            aspecto.chk_guy.SetValue(True)
            aspecto._al_tocar_guy()
            self._click(ventana.btn_siguiente)
            self.assertEqual(self._ini().get("guy", "sonidos"), "todo")
            self.assertEqual(self.frame._config["guy_sonidos"], "todo")
        finally:
            destruir(ventana)

    def test_p5_siguiente_sin_tocar_nada_no_escribe(self):
        ventana = self._ventana()
        try:
            self._hasta(ventana, "aspecto")
            antes = self._instantanea()
            with mock.patch.object(gui_aplicar_preferencias,
                                   "aplicar_cambios") as aplicar:
                self._click(ventana.btn_siguiente)
            self.assertEqual(ventana.pasos[ventana._indice].id, "final")
            self.assertEqual(self._instantanea(), antes)
            aplicar.assert_not_called()
            self.cargar.assert_not_called()
        finally:
            destruir(ventana)

    def test_p5_cambiar_tema_y_tamano_escribe_solo_eso_y_aplica(self):
        ventana = self._ventana()
        try:
            paso = self._hasta(ventana, "aspecto")
            paso.cho_tema.SetStringSelection("Suave")
            paso.sp_fuente.SetValue(16)
            with mock.patch.object(
                    tema_de_sonido.cfg, "cargar_sonidos",
                    return_value={"eventos": {}}) as fabrica, \
                    mock.patch.object(
                        gui_aplicar_preferencias,
                        "aplicar_cambios") as aplicar:
                self._click(ventana.btn_siguiente)
            self.assertEqual(ventana.pasos[ventana._indice].id, "final")
            ini = self._ini()
            self.assertEqual(ini.get("ui", "tamanio_fuente_chat"), "16")
            self.assertEqual(ini.get("ui", "sonido_inicio"), "true")
            self.assertEqual(ini.get("guy", "mostrar"), "true")
            self.assertEqual(ini.get("guy", "sonidos"), "todo")
            self.assertEqual(self.frame._config["tamanio_fuente_chat"], 16)
            self.assertTrue(self.frame._config["sonido_inicio"])
            self.assertTrue(self.frame._config["guy_mostrar"])
            self.assertEqual(self.frame._config["guy_sonidos"], "todo")
            texto = (self.carpeta / "sounds.ini").read_text(
                encoding="utf-8")
            self.assertIn("tema = suave", texto)
            fabrica.assert_called_once_with()
            self.cargar.assert_called_once_with({"eventos": {}})
            self.assertTrue(aplicar.called)
        finally:
            destruir(ventana)

    def test_p5_omitir_no_cambia_nada(self):
        ventana = self._ventana()
        try:
            paso = self._hasta(ventana, "aspecto")
            paso.cho_tema.SetStringSelection("Suave")
            paso.chk_sonido_inicio.SetValue(False)
            paso.chk_guy_mostrar.SetValue(False)
            paso.chk_guy.SetValue(False)
            paso.sp_fuente.SetValue(16)
            antes = self._instantanea()
            with mock.patch.object(gui_aplicar_preferencias,
                                   "aplicar_cambios") as aplicar:
                self._click(ventana.btn_omitir)
            self.assertEqual(self._instantanea(), antes)
            aplicar.assert_not_called()
            self.cargar.assert_not_called()
        finally:
            destruir(ventana)

    def test_ocultar_a_guy_no_mueve_el_foco_ni_cambia_el_paso(self):
        ventana = self._ventana()
        try:
            paso = self._hasta(ventana, "aspecto")
            paso.chk_guy_mostrar.SetFocus()
            wx.Yield()
            evento = wx.CommandEvent(
                wx.wxEVT_CHECKBOX, paso.chk_guy_mostrar.GetId())
            evento.SetEventObject(paso.chk_guy_mostrar)
            paso.chk_guy_mostrar.SetValue(False)
            with mock.patch.object(gui_aplicar_preferencias,
                                   "aplicar_cambios"):
                paso.chk_guy_mostrar.GetEventHandler().ProcessEvent(evento)
                wx.Yield()
            self.assertEqual(ventana.pasos[ventana._indice].id, "aspecto")
            self.assertEqual(wx.Window.FindFocus(), paso.chk_guy_mostrar)
            self.assertIsNotNone(ventana.estampa)
        finally:
            destruir(ventana)

    def test_p7_el_resumen_dice_el_tema_elegido_antes_de_guy(self):
        ventana = self._ventana()
        try:
            paso = self._hasta(ventana, "aspecto")
            paso.cho_tema.SetStringSelection("Suave")
            with mock.patch.object(
                    tema_de_sonido.cfg, "cargar_sonidos",
                    return_value={"eventos": {}}):
                self._click(ventana.btn_siguiente)
            final = ventana.pasos[ventana._indice]
            self.assertEqual(final.id, "final")
            lineas = final.txt_resumen.GetValue().splitlines()
            self.assertIn("Tema de sonido: Suave", lineas)
            self.assertLess(
                lineas.index("Tema de sonido: Suave"),
                lineas.index(
                    "Guy suena por su cuenta de vez en cuando: Sí"))
        finally:
            destruir(ventana)


if __name__ == "__main__":
    unittest.main()
