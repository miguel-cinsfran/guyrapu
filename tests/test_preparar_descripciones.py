# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso Descripciones con IA del Asistente de configuración inicial.

Abren ventanas reales. La red y el Administrador de credenciales van con
dobles; ninguna prueba sale a internet ni guarda una clave de verdad.
"""

from __future__ import annotations

import configparser
import contextlib
import shutil
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo, consulta, opciones_ia, protocolos
from guyrapu.core import config
from guyrapu.core.idioma import _
from guyrapu.ui import (formulario, preferencias_ia_clave,
                        preparar_descripciones, preparar_pasos,
                        prueba_clave_ia)
from tests.dobles import HiloInmediato
from tests.letras_acceso import ingles, letras_repetidas
from tests.test_preparar_paso import BasePreparar, hasta_paso
from tests.ventanas_prueba import destruir

CLAVE_OPENAI = "sk-" + "a" * 36
CLAVE_GEMINI = "AIza" + "a" * 35


class BaseDescripciones(BasePreparar):

    def setUp(self):
        super().setUp()
        shutil.copyfile(
            Path(__file__).resolve().parent.parent / "catalogo_ia.json",
            self.carpeta / "catalogo_ia.json")
        self.guardadas = []
        self.guardar = mock.patch.object(
            preferencias_ia_clave.claves, "guardar",
            side_effect=lambda proveedor, clave: self.guardadas.append(
                (proveedor, clave)))
        self.guardar.start()
        self.addCleanup(self.guardar.stop)

    def _ini(self):
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser

    def _poner_ia(self, clave, valor):
        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8")
        if clave == "proveedor":
            texto = texto.replace(
                "proveedor = gemini", f"proveedor = {valor}", 1)
        elif clave == "modelo":
            texto = texto.replace("modelo =\n", f"modelo = {valor}\n", 1)
        else:
            raise AssertionError(clave)
        ruta.write_text(texto, encoding="utf-8")
        self._cargar()

    def _reiniciar_config(self):
        ruta = self.carpeta / "config.ini"
        ruta.write_text(
            config._CONFIG_FALLBACK.replace(
                "asistente_camino =", "asistente_camino = paso", 1),
            encoding="utf-8")
        self._cargar()

    def _paso(self, ventana):
        return hasta_paso(ventana, "descripciones", self._click)

    def _elegir_proveedor(self, paso, proveedor_id):
        indice = [p.id for p in preparar_descripciones._PROVEEDORES].index(
            proveedor_id)
        paso.cho_proveedor.SetSelection(indice)
        evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                 paso.cho_proveedor.GetId())
        evento.SetEventObject(paso.cho_proveedor)
        paso.cho_proveedor.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    @contextlib.contextmanager
    def _red_doblada(self):
        with mock.patch.object(
                prueba_clave_ia.diagnostico, "crear_hilo",
                side_effect=lambda target, nombre="", **kw:
                HiloInmediato(target, nombre)), \
                mock.patch.object(
                    prueba_clave_ia.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(
                    prueba_clave_ia._snd, "reproducir") as sonar, \
                mock.patch.object(
                    preparar_descripciones, "anunciar") as anunciar, \
                mock.patch.object(
                    prueba_clave_ia.envio_ia, "enviar",
                    return_value=mock.Mock()) as enviar:
            yield enviar, sonar, anunciar

    def _llamadas_ia(self, guardar):
        return [llamada for llamada in guardar.call_args_list
                if llamada.args and len(llamada.args) > 1
                and any(seccion == "ia"
                        for seccion, _clave, _valor in llamada.args[1])]


class TestPasoDescripciones(BaseDescripciones):

    def test_p1_va_despues_de_lectura_y_no_sale_en_recomendada_ni_con_otro(
            self):
        ventana = self._ventana()
        ids = [paso.id for paso in ventana.pasos]
        self.assertEqual(ids.index("descripciones"),
                         ids.index("lectura") + 1)
        paso = self._paso(ventana)
        self.assertEqual(paso.nombre, "Descripciones con IA")
        self.assertEqual(paso.titulo, "Elige quién describe las imágenes")
        self.assertEqual(
            paso.frase,
            "Sirve para describir la escena, un vídeo o una imagen. Se puede "
            "dejar para después.")
        self.assertEqual(
            [paso.cho_proveedor.GetString(i)
             for i in range(paso.cho_proveedor.GetCount())],
            ["Google Gemini", "OpenAI", "Anthropic", "OpenRouter",
             "OpenCode Go", "Command Code"])
        self.assertEqual(
            paso.cho_proveedor.GetStringSelection(), "Google Gemini")
        destruir(ventana)

        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8")
        ruta.write_text(texto.replace(
            "asistente_camino = paso",
            "asistente_camino = recomendada", 1), encoding="utf-8")
        self._cargar()
        recomendada = self._ventana()
        self.assertNotIn("descripciones",
                         [paso.id for paso in recomendada.pasos])
        destruir(recomendada)

        ruta.write_text(texto.replace(
            "proveedor = gemini", "proveedor = otro", 1),
            encoding="utf-8")
        self._cargar()
        otro = self._ventana()
        self.assertNotIn("descripciones", [paso.id for paso in otro.pasos])
        self.assertFalse(
            preparar_descripciones.PasoDescripciones.corresponde(
                otro._contexto))
        destruir(otro)

    def test_p1_foco_en_proveedor_orden_de_tab_y_clave_oculta(self):
        ventana = self._ventana()
        paso = self._paso(ventana)
        self.assertIs(wx.Window.FindFocus(), paso.cho_proveedor)
        self.assertIs(paso.primer_control(), paso.cho_proveedor)
        self.assertTrue(
            paso.ia_clave.txt_clave.GetWindowStyleFlag() & wx.TE_PASSWORD)
        self.assertIsNone(paso.ia_clave.btn_borrar)
        self.assertTrue(hasattr(paso.ia_clave, "btn_guardar"))
        enfocables = [hijo.GetName() for hijo in paso.panel.GetChildren()
                      if hijo.AcceptsFocusFromKeyboard() and hijo.IsShown()]
        self.assertEqual(enfocables, [
            "Proveedor", "Modelo", "ClaveIA", "GuardarClaveIA",
            "Comprobar clave", "Obtener clave",
        ])
        destruir(ventana)

    def test_p1_fabrica_sin_modelo_elige_el_sugerido_y_lo_comprueba(self):
        ventana = self._ventana()
        paso = self._paso(ventana)
        self.assertEqual(paso._modelo_actual(), "gemini-flash-latest")
        self.assertEqual(self._ini().get("ia", "modelo"), "")
        paso.ia_clave.txt_clave.SetValue(CLAVE_GEMINI)
        with self._red_doblada() as (enviar, sonar, anunciar):
            self._click(paso.btn_probar_clave)
            pedido = enviar.call_args.args[0]
            self.assertIn("gemini-flash-latest", pedido.url)
            self.assertEqual(enviar.call_args.args[1], CLAVE_GEMINI)
            sonar.assert_called_once_with("listo")
            anunciar.assert_any_call(
                opciones_ia.TEXTO_PRUEBA_BIEN.format(
                    modelo="gemini-flash-latest"))
        self.assertEqual(self._ini().get("ia", "modelo"), "")
        self._click(paso.ia_clave.btn_guardar)
        self.assertEqual(self.guardadas, [("gemini", CLAVE_GEMINI)])
        self.assertEqual(self._ini().get("ia", "proveedor"), "gemini")
        self.assertEqual(
            self._ini().get("ia", "modelo"), "gemini-flash-latest")
        destruir(ventana)

    def test_p1_clave_buena_se_guarda_con_proveedor_y_modelo_y_avanza(self):
        original = config.guardar_opciones
        with mock.patch.object(
                config, "guardar_opciones", wraps=original) as guardar:
            ventana = self._ventana()
            paso = self._paso(ventana)
            self._elegir_proveedor(paso, "openai")
            self.assertEqual(paso._modelo_actual(), "gpt-5.4-mini")
            paso.ia_clave.txt_clave.SetValue(CLAVE_OPENAI)
            self._click(ventana.btn_siguiente)
        self.assertEqual(self.guardadas, [("openai", CLAVE_OPENAI)])
        self.assertEqual(self._ini().get("ia", "proveedor"), "openai")
        self.assertEqual(self._ini().get("ia", "modelo"), "gpt-5.4-mini")
        ia = self._llamadas_ia(guardar)
        self.assertEqual(len(ia), 1)
        self.assertIn(("ia", "proveedor", "openai"), ia[0].args[1])
        self.assertIn(("ia", "modelo", "gpt-5.4-mini"), ia[0].args[1])
        self.assertEqual(ventana.pasos[ventana._indice].id, "aspecto")
        destruir(ventana)

    def test_p1_clave_que_no_sirve_dice_por_que_y_no_avanza(self):
        ventana = self._ventana()
        paso = self._paso(ventana)
        paso.ia_clave.txt_clave.SetValue("AIzaSyAbc def1234567890")
        with mock.patch.object(
                preferencias_ia_clave, "avisar") as avisar:
            self._click(ventana.btn_siguiente)
        avisar.assert_called_once_with(
            opciones_ia.TEXTO_CLAVE_CARACTERES, "ia_error", error=True)
        self.assertEqual(self.guardadas, [])
        self.assertEqual(self._ini().get("ia", "proveedor"), "gemini")
        self.assertEqual(ventana.pasos[ventana._indice].id, "descripciones")
        destruir(ventana)

    def test_p1_en_blanco_avanza_sin_cambiar_el_proveedor_guardado(self):
        ventana = self._ventana()
        paso = self._paso(ventana)
        self._elegir_proveedor(paso, "openai")
        self._click(ventana.btn_siguiente)
        self.assertEqual(self.guardadas, [])
        self.assertEqual(self._ini().get("ia", "proveedor"), "gemini")
        self.assertEqual(self._ini().get("ia", "modelo"), "")
        self.assertEqual(ventana.pasos[ventana._indice].id, "aspecto")
        destruir(ventana)

    def test_p1_comprobar_clave_usa_la_misma_comprobacion_con_red_doblada(
            self):
        ventana = self._ventana()
        paso = self._paso(ventana)
        self._elegir_proveedor(paso, "openai")
        paso.ia_clave.txt_clave.SetValue(CLAVE_OPENAI)
        with self._red_doblada() as (enviar, sonar, anunciar):
            self._click(paso.btn_probar_clave)
            enviar.assert_called_once()
            self.assertEqual(enviar.call_args.args[1], CLAVE_OPENAI)
            pedido = enviar.call_args.args[0]
            self.assertEqual(pedido.cuerpo["model"], "gpt-5.4-mini")
            sonar.assert_called_once_with("listo")
            anunciar.assert_any_call(
                opciones_ia.TEXTO_PRUEBA_BIEN.format(
                    modelo="gpt-5.4-mini"))
            error = protocolos.ErrorIA(protocolos.CLAVE_RECHAZADA, "")
            enviar.side_effect = error
            self._click(paso.btn_probar_clave)
            sonar.assert_called_with("ia_error")
            anunciar.assert_any_call(consulta.texto_de_error(error))
        self.assertEqual(self.guardadas, [])
        destruir(ventana)

    def test_p1_modelo_guardado_se_usa_al_entrar_y_al_volver(self):
        self._poner_ia("modelo", "gemini-2.5-flash")
        ventana = self._ventana()
        paso = self._paso(ventana)
        self.assertEqual(paso._modelo_actual(), "gemini-2.5-flash")
        self._elegir_proveedor(paso, "openai")
        self.assertEqual(paso._modelo_actual(), "gpt-5.4-mini")
        self._elegir_proveedor(paso, "gemini")
        self.assertEqual(paso._modelo_actual(), "gemini-2.5-flash")
        destruir(ventana)

    def test_p1_modelo_a_mano_fuera_de_la_lista_va_primero_y_queda_elegido(
            self):
        self._poner_ia("modelo", "modelo-propio")
        ventana = self._ventana()
        paso = self._paso(ventana)
        self.assertEqual(paso._modelo_actual(), "modelo-propio")
        self.assertEqual(paso.cho_modelo.GetString(0), "modelo-propio")
        self.assertEqual(paso.cho_modelo.GetSelection(), 0)
        self._elegir_proveedor(paso, "openai")
        self.assertEqual(paso._modelo_actual(), "gpt-5.4-mini")
        self._elegir_proveedor(paso, "gemini")
        self.assertEqual(paso._modelo_actual(), "modelo-propio")
        self.assertEqual(paso.cho_modelo.GetSelection(), 0)
        paso.ia_clave.txt_clave.SetValue(CLAVE_GEMINI)
        self._click(ventana.btn_siguiente)
        self.assertEqual(self._ini().get("ia", "modelo"), "modelo-propio")
        destruir(ventana)

    def test_p1_comprobar_usa_el_modelo_a_la_vista_y_no_el_guardado(self):
        self._poner_ia("modelo", "gemini-2.5-flash")
        ventana = self._ventana()
        paso = self._paso(ventana)
        self._elegir_proveedor(paso, "openai")
        self.assertEqual(paso._modelo_actual(), "gpt-5.4-mini")
        paso.ia_clave.txt_clave.SetValue(CLAVE_OPENAI)
        with self._red_doblada() as (enviar, _sonar, _anunciar):
            self._click(paso.btn_probar_clave)
            pedido = enviar.call_args.args[0]
            self.assertEqual(pedido.cuerpo["model"], "gpt-5.4-mini")
            self.assertNotIn("gemini-2.5-flash", str(pedido.cuerpo))
        destruir(ventana)

    def test_p1_boton_guardar_clave_guarda_proveedor_y_modelo_en_una_escritura(
            self):
        original = config.guardar_opciones
        with mock.patch.object(
                config, "guardar_opciones", wraps=original) as guardar:
            ventana = self._ventana()
            paso = self._paso(ventana)
            self._elegir_proveedor(paso, "openai")
            paso.ia_clave.txt_clave.SetValue(CLAVE_OPENAI)
            self._click(paso.ia_clave.btn_guardar)
        self.assertEqual(self.guardadas, [("openai", CLAVE_OPENAI)])
        self.assertEqual(self._ini().get("ia", "proveedor"), "openai")
        self.assertEqual(self._ini().get("ia", "modelo"), "gpt-5.4-mini")
        ia = self._llamadas_ia(guardar)
        self.assertEqual(len(ia), 1)
        self.assertIn(("ia", "proveedor", "openai"), ia[0].args[1])
        self.assertIn(("ia", "modelo", "gpt-5.4-mini"), ia[0].args[1])
        destruir(ventana)

    def test_p1_con_clave_guardada_cambiar_proveedor_o_modelo_guarda_los_dos(
            self):
        for caso in ("proveedor", "modelo"):
            with self.subTest(caso=caso):
                self._reiniciar_config()
                self._poner_ia("modelo", "gemini-2.5-flash")
                original = config.guardar_opciones
                with mock.patch.object(
                        preferencias_ia_clave.claves, "leer",
                        return_value=CLAVE_GEMINI), \
                        mock.patch.object(
                            config, "guardar_opciones",
                            wraps=original) as guardar:
                    ventana = self._ventana()
                    paso = self._paso(ventana)
                    if caso == "proveedor":
                        esperado = ("openai", "gpt-5.4-mini")
                        self._elegir_proveedor(paso, "openai")
                    else:
                        indice = next(
                            i for i, ident in enumerate(paso._modelos_ids)
                            if ident != "gemini-2.5-flash")
                        esperado = ("gemini", paso._modelos_ids[indice])
                        paso.cho_modelo.SetSelection(indice)
                    self._click(ventana.btn_siguiente)
                self.assertEqual(self.guardadas, [])
                self.assertEqual(self._ini().get("ia", "proveedor"),
                                 esperado[0])
                self.assertEqual(self._ini().get("ia", "modelo"),
                                 esperado[1])
                ia = self._llamadas_ia(guardar)
                self.assertEqual(len(ia), 1)
                self.assertIn(("ia", "proveedor", esperado[0]),
                              ia[0].args[1])
                self.assertIn(("ia", "modelo", esperado[1]),
                              ia[0].args[1])
                destruir(ventana)

    def test_p2_obtener_clave_abre_la_pagina_del_proveedor(self):
        ventana = self._ventana()
        paso = self._paso(ventana)
        self.assertEqual(paso.btn_obtener_clave.GetLabel(), "Obtene&r clave")
        self.assertEqual(paso.btn_obtener_clave.GetName(), "Obtener clave")
        with mock.patch.object(
                preferencias_ia_clave.webbrowser, "open") as abrir, \
                mock.patch.object(
                    preferencias_ia_clave, "anunciar") as anunciar:
            self._click(paso.btn_obtener_clave)
            abrir.assert_called_once_with(
                "https://aistudio.google.com/apikey")
            self.assertIn("navegador", anunciar.call_args.args[0])
            self._elegir_proveedor(paso, "openai")
            self._click(paso.btn_obtener_clave)
            abrir.assert_called_with(
                "https://platform.openai.com/api-keys")
        destruir(ventana)

    def test_p1_modelo_sin_catalogo_muestra_el_texto_de_preferencias(self):
        with mock.patch.object(
                preparar_descripciones.catalogo, "cargar",
                return_value={"version": catalogo.VERSION, "fecha": None,
                              "proveedores": {}}):
            ventana = self._ventana()
            paso = self._paso(ventana)
            self.assertEqual(paso.cho_modelo.GetCount(), 1)
            self.assertEqual(paso.cho_modelo.GetString(0),
                             _(opciones_ia.TEXTO_SIN_MODELOS))
            self.assertEqual(paso._modelo_actual(), "")
            destruir(ventana)

    def test_p10_el_resumen_dice_si_faltan_y_no_las_nombra_en_recomendada(
            self):
        ventana = self._ventana()
        self._paso(ventana)
        self._click(ventana.btn_omitir)
        final = hasta_paso(ventana, "final", self._click)
        self.assertIn(
            "Sin configurar: Descripciones con IA",
            [" ".join(hijo.GetLabel().split())
             for hijo in final.panel.GetChildren()
             if isinstance(hijo, wx.StaticText) and hijo.IsShown()])
        self.assertNotIn(
            "Sin configurar: Descripciones con IA",
            final.txt_resumen.GetValue().splitlines())
        destruir(ventana)

        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8").replace(
            "asistente_camino = paso",
            "asistente_camino = recomendada", 1)
        ruta.write_text(texto, encoding="utf-8")
        self._cargar()
        otra = self._ventana()
        final = hasta_paso(otra, "final", self._click)
        self.assertNotIn(
            "Descripciones con IA", final.txt_resumen.GetValue())
        destruir(otra)

    def test_ninguna_letra_de_acceso_choca_en_espaniol_y_en_ingles(self):
        for codigo, contexto in (("es", contextlib.nullcontext),
                                 ("en", ingles)):
            with self.subTest(idioma=codigo), contexto():
                ventana = self._ventana()
                try:
                    paso = self._paso(ventana)
                    contenedor = mock.Mock()
                    contenedor.GetChildren.return_value = [
                        paso.panel, ventana.btn_atras,
                        ventana.btn_siguiente, ventana.btn_omitir]
                    self.assertEqual(letras_repetidas(contenedor), {})
                finally:
                    destruir(ventana)

    def test_los_tres_botones_van_en_una_fila_debajo_de_la_tarjeta(self):
        for codigo, contexto in (("es", contextlib.nullcontext),
                                 ("en", ingles)):
            for con_clave in (False, True):
                with self.subTest(idioma=codigo, con_clave=con_clave), \
                        contexto():
                    with mock.patch.object(
                            preferencias_ia_clave.claves, "leer",
                            return_value=CLAVE_GEMINI if con_clave else ""):
                        ventana = self._ventana()
                        try:
                            paso = self._paso(ventana)
                            wx.Yield()
                            self.assertEqual(
                                paso.ia_clave.btn_nueva.GetLabel(),
                                "Chang&e key" if codigo == "en"
                                else "Cambiar clav&e")
                            self.assertEqual(
                                paso.ia_clave.btn_nueva.GetName(),
                                "Change key" if codigo == "en"
                                else "Cambiar clave")
                            visibles = [
                                boton for boton in (
                                    paso.ia_clave.btn_guardar,
                                    paso.ia_clave.btn_nueva,
                                    paso.btn_probar_clave,
                                    paso.btn_obtener_clave)
                                if boton.IsShown()]
                            self.assertEqual(len(visibles), 3)
                            fila = visibles[0].GetContainingSizer()
                            self.assertIsInstance(fila, wx.WrapSizer)
                            for boton in visibles:
                                self.assertIs(boton.GetContainingSizer(),
                                              fila)
                            rects = [boton.GetRect() for boton in visibles]
                            self.assertEqual(rects[0].x, 0)
                            self.assertEqual(
                                len({rect.y for rect in rects}), 1, rects)
                            for antes, despues in zip(rects, rects[1:]):
                                self.assertEqual(
                                    despues.x - (antes.x + antes.width),
                                    formulario.ENTRE_BOTONES)
                            campo = paso.cho_proveedor.GetRect()
                            self.assertGreater(rects[0].y, campo.y)
                        finally:
                            destruir(ventana)

    def test_con_el_modelo_el_paso_entra_en_la_pantalla_chica_sin_desplazarse(
            self):
        from qa import galeria_pantalla

        with galeria_pantalla.simular(910, 472):
            ventana = self._ventana()
            try:
                paso = self._paso(ventana)
                wx.Yield()
                self.assertFalse(paso.panel.HasScrollbar(wx.VERTICAL))
                self.assertLessEqual(
                    paso.panel.GetSizer().GetMinSize().height,
                    paso.panel.GetClientSize().height)
            finally:
                destruir(ventana)

    def test_en_ingles_los_textos_del_paso_son_los_pedidos(self):
        with ingles():
            self.assertEqual(_("Obtene&r clave"), "&Get key")
            self.assertEqual(_("Cambiar clav&e"), "Chang&e key")
            paso = preparar_descripciones.PasoDescripciones(
                preparar_pasos.Contexto(self.frame))
            self.assertEqual(paso.nombre, "AI descriptions")
            self.assertEqual(paso.titulo, "Choose who describes images")
            self.assertEqual(
                paso.frase,
                "Used to describe the scene, a video or an image. You can "
                "leave it for later.")


if __name__ == "__main__":
    unittest.main()
