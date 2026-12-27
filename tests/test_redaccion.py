# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import unittest
from unittest import mock

from guyrapu.capture import deteccion
from guyrapu.ui import gui
from guyrapu.ui import gui_redactar
from guyrapu.capture import redaccion
from guyrapu.ui.sesion_conectada import SesionConectada
from tests.ventanas_prueba import app_de_prueba, destruir


class TestComoFrase(unittest.TestCase):
    def test_agrega_el_punto_solo_si_falta(self):
        for texto, esperado in (
                ("Error de red", "Error de red."), ("Listo.", "Listo."),
                ("¿Seguro?", "¿Seguro?"), ("Espera… ", "Espera…"), ("", "")):
            with self.subTest(texto=texto):
                self.assertEqual(redaccion.como_frase(texto), esperado)


class TestRedaccion(unittest.TestCase):
    def test_motivo_chat_prioriza_desconexion(self):
        self.assertEqual(redaccion.motivo_chat(False, False, False, False, False, False),
                         "Conéctate a un directo para escribir en el chat")

    def test_motivo_chat_tiktok_con_sesion_deja_escribir(self):
        self.assertEqual(redaccion.motivo_chat(True, True, True, True, True, True),
                         "")

    def test_motivo_chat_tiktok_sin_sesion_pide_iniciarla(self):
        self.assertEqual(
            redaccion.motivo_chat(True, True, True, True, False, True),
            "Inicia sesión en Preferencias, categoría TikTok, para escribir "
            "en el chat")

    def test_motivo_chat_video_sin_directo(self):
        self.assertEqual(redaccion.motivo_chat(True, False, False, True, True, True),
                         "Este vídeo no tiene chat")

    def test_motivo_chat_sin_librerias(self):
        self.assertEqual(redaccion.motivo_chat(True, False, True, False, True, True),
                         "Faltan las bibliotecas de la API para escribir en el chat")

    def test_motivo_chat_sin_sesion(self):
        self.assertIn("Inicia sesión", redaccion.motivo_chat(True, False, True, True, False, True))

    def test_motivo_chat_sin_acceso_al_chat(self):
        self.assertEqual(redaccion.motivo_chat(True, False, True, True, True, False),
                         "No se pudo acceder al chat de este directo")

    def test_motivo_chat_vacio_si_se_puede(self):
        self.assertEqual(redaccion.motivo_chat(True, False, True, True, True, True), "")

    def test_causa_sin_chat(self):
        casos = [
            ((False, False, False, False, ""), "sin_credenciales"),
            ((True, True, False, False, ""), "fallo_consulta"),
            ((True, False, False, False, ""), "sin_video"),
            ((True, False, True, False, ""), "no_es_directo"),
            ((True, False, True, True, ""), "chat_desactivado"),
            ((True, False, True, True, "chat"), ""),
        ]
        for argumentos, esperada in casos:
            with self.subTest(argumentos=argumentos):
                self.assertEqual(redaccion.causa_sin_chat(*argumentos), esperada)

    def test_motivo_chat_detalla_la_causa(self):
        casos = {
            "sin_credenciales": ("Falta la clave de API para saber si este directo permite "
                                  "escribir. Escríbela en Preferencias, categoría YouTube."),
            "sin_video": "No se encontró este vídeo",
            "no_es_directo": "Este vídeo no es un directo",
            "chat_desactivado": "Este directo tiene el chat desactivado",
            "desconocida": "No se pudo acceder al chat de este directo",
        }
        for causa, esperada in casos.items():
            with self.subTest(causa=causa):
                self.assertEqual(redaccion.motivo_chat(
                    True, False, True, True, True, False, causa), esperada)

    def test_motivo_chat_directo_sin_credenciales_no_inventa_chat_ausente(self):
        for hay_librerias, hay_sesion in ((False, False), (True, False)):
            with self.subTest(hay_librerias=hay_librerias):
                motivo = redaccion.motivo_chat(True, False, True, hay_librerias,
                                                hay_sesion, False)
                self.assertNotEqual(motivo, "Este vídeo no tiene chat")

    def test_motivo_chat_llega_al_panel_en_directo_sin_sesion(self):
        self.app = app_de_prueba()
        ventana = gui.wx.Frame(None)
        self.addCleanup(destruir, ventana)
        panel = gui_redactar.PanelRedactar(ventana, "Mensaje", 200, lambda texto: None)
        frame = gui.VentanaPrincipal.__new__(gui.VentanaPrincipal)
        frame._conectado = True
        frame.sesion = SesionConectada(
            es_tiktok=False, tipo_video=deteccion.LIVE,
            live_chat_id="", causa_sin_chat="")
        frame._panel_redactar = panel
        with mock.patch.object(gui.youtube_api, "google_disponible", return_value=True), \
                mock.patch.object(gui.credenciales, "hay_sesion", return_value=False):
            frame._actualizar_motivo_redaccion()
        self.assertIn("inicia sesión", panel.boton.GetLabel())
        self.assertNotIn("no tiene chat", panel.boton.GetLabel())

    def test_motivo_comentario(self):
        self.assertIn("Conéctate", redaccion.motivo_comentario(False, True))
        self.assertIn("desactivados", redaccion.motivo_comentario(True, False, True))
        self.assertIn("Inicia sesión", redaccion.motivo_comentario(True, False))
        self.assertEqual(redaccion.motivo_comentario(True, True), "")

    def test_motivo_lectura_comentarios_sin_librerias(self):
        self.assertEqual(
            redaccion.motivo_lectura_comentarios(False, True, True),
            "Faltan las bibliotecas de la API. Instálalas con: pip install "
            "google-api-python-client google-auth-oauthlib")

    def test_motivo_lectura_comentarios_sin_api_key(self):
        self.assertEqual(
            redaccion.motivo_lectura_comentarios(True, False, True),
            "Falta la clave de API para leer comentarios. Escríbela en "
            "Preferencias, categoría YouTube.")

    def test_motivo_lectura_comentarios_sin_video(self):
        self.assertEqual(redaccion.motivo_lectura_comentarios(True, True, False),
                         "Conéctate a un vídeo para poder leer los comentarios")

    def test_motivo_lectura_comentarios_vacio_si_se_puede(self):
        self.assertEqual(redaccion.motivo_lectura_comentarios(True, True, True), "")

    def test_motivo_lectura_comentarios_prioriza_librerias(self):
        self.assertIn("bibliotecas", redaccion.motivo_lectura_comentarios(False, False, False))

    def test_validar(self):
        self.assertIn("Escribe", redaccion.validar("  \n ", 3))
        self.assertIn("4 caracteres", redaccion.validar("  abcd  ", 3))
        self.assertEqual(redaccion.validar("  abc  ", 3), "")

    def test_validar_nombra_la_red_que_pone_el_maximo(self):
        self.assertEqual(
            redaccion.validar("x" * 151, 150, "TikTok"),
            "El mensaje tiene 151 caracteres y el máximo es 150 en TikTok")

    def test_limpiar_conserva_saltos_internos(self):
        self.assertEqual(redaccion.limpiar("  uno\ndos  "), "uno\ndos")

    def test_etiqueta_con_motivo(self):
        self.assertEqual(redaccion.etiqueta_con_motivo("Comentar", "Inicia sesión"),
                         "Comentar (inicia sesión)")
        self.assertEqual(redaccion.etiqueta_con_motivo("Comentar", ""), "Comentar")

    def test_mencion_agrega_una_arroba_y_un_espacio(self):
        for autor, esperado in (("Ana", "@Ana "), ("@Ana", "@Ana "),
                                ("@@Ana", "@Ana ")):
            with self.subTest(autor=autor):
                self.assertEqual(redaccion.preparar_mencion(autor), esperado)

    def test_mencion_conserva_el_texto_y_va_delante(self):
        self.assertEqual(redaccion.preparar_mencion("Ana", "hola"),
                         "@Ana hola")

    def test_mencion_no_se_repite_si_el_cuadro_ya_empieza_con_ella(self):
        self.assertEqual(redaccion.preparar_mencion("Ana", "@Ana hola"),
                         "@Ana hola")
        self.assertEqual(redaccion.preparar_mencion("Ana", "@Ana"), "@Ana ")

    def test_motivo_cargar_mas_mientras_carga(self):
        self.assertEqual(redaccion.motivo_cargar_mas(True, True, ""),
                         "Cargando comentarios")

    def test_motivo_cargar_mas_sin_paginas(self):
        self.assertEqual(redaccion.motivo_cargar_mas(False, False, ""),
                         "No hay más comentarios")

    def test_motivo_cargar_mas_prioriza_el_motivo_de_lectura(self):
        self.assertEqual(
            redaccion.motivo_cargar_mas(False, False, "Conéctate a un vídeo"),
            "Conéctate a un vídeo")
        self.assertEqual(
            redaccion.motivo_cargar_mas(False, True, "Conéctate a un vídeo."),
            "Conéctate a un vídeo")

    def test_motivo_cargar_mas_vacio_si_se_puede(self):
        self.assertEqual(redaccion.motivo_cargar_mas(False, True, ""), "")

    def test_cargar_mas_con_los_comentarios_desactivados_dice_ese_motivo(self):
        self.assertEqual(redaccion.motivo_cargar_mas(False, False, "", True),
                         "Este vídeo tiene los comentarios desactivados")

    def test_motivo_recargar_mientras_carga(self):
        self.assertEqual(redaccion.motivo_recargar(True, ""),
                         "Cargando comentarios")

    def test_motivo_recargar_devuelve_el_motivo_de_lectura(self):
        self.assertEqual(redaccion.motivo_recargar(False, "Conéctate a un vídeo"),
                         "Conéctate a un vídeo")
        self.assertEqual(redaccion.motivo_recargar(False, "Conéctate a un vídeo."),
                         "Conéctate a un vídeo")

    def test_motivo_recargar_vacio_si_se_puede(self):
        self.assertEqual(redaccion.motivo_recargar(False, ""), "")
