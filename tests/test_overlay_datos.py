# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import colorsys
import re
import unittest
from pathlib import Path

from guyrapu.obs.overlay_datos import (
    COLOR_CUERPO,
    COLOR_DORADO,
    COLOR_TIKTOK,
    COLOR_YOUTUBE,
    FONDO_PEOR,
    PALETA_NOMBRES,
    color_de_nombre,
    evento_de_mensaje,
    inicial_de,
    relacion_de_contraste,
    va_al_chat_en_el_video,
)
from guyrapu.core.tipos_mensaje import (
    TIPO_TEXTO, TIPO_SUPERCHAT, TIPO_STICKER, TIPO_MIEMBRO, TIPO_ENTRADA,
    TIPO_SEGUIR, TIPO_COMPARTIR, TIPO_COFRE, TIPO_ME_GUSTA,
    TIPO_ENCUESTA, TIPO_ENCUESTA_FIN, TIPO_META, TIPO_BATALLA,
    TIPO_BATALLA_FIN,
)


class OverlayDatosTests(unittest.TestCase):
    def test_color_de_nombre_es_determinista_y_reparte_la_paleta(self):
        nombres = [f"Nombre {i:03d}" for i in range(300)]
        reparto = tuple(sum(color_de_nombre(n) == color for n in nombres)
                        for color in PALETA_NOMBRES)
        self.assertEqual(reparto, (36, 30, 23, 22, 23, 31, 26, 20, 18, 17, 26, 28))

    def test_inicial_vacia(self):
        self.assertEqual(inicial_de("  "), "?")
        self.assertEqual(inicial_de("álex"), "Á")

    def test_paridad_con_la_pagina_por_puntos_de_codigo(self):
        # chat.html recorre Array.from(nombre) y codePointAt: un emoji cuenta
        # como un solo carácter en los dos lados. Valores calculados a mano
        # con FNV-1a sobre puntos de código; si cambian, cambió el contrato.
        self.assertEqual(inicial_de("😀 hola"), "😀")
        h = 2166136261
        for caracter in "a😀":
            h = ((h ^ ord(caracter)) * 16777619) & 0xFFFFFFFF
        h ^= h >> 13
        self.assertEqual(color_de_nombre("a😀"), PALETA_NOMBRES[h % len(PALETA_NOMBRES)])

    def test_evento_tiene_las_claves_exactas(self):
        evento = evento_de_mensaje("Ana", "Hola", "tiktok", "100")
        self.assertEqual(set(evento), {"autor", "texto", "plataforma", "monto"})
        self.assertEqual(evento["plataforma"], "tiktok")
        with self.assertRaises(ValueError):
            evento_de_mensaje("Ana", "Hola", "otra")

    def test_contraste_de_todos_los_colores_de_texto(self):
        colores = (*PALETA_NOMBRES, COLOR_YOUTUBE, COLOR_TIKTOK,
                   COLOR_DORADO, COLOR_CUERPO)
        for color in colores:
            with self.subTest(color=color):
                self.assertGreaterEqual(relacion_de_contraste(color, FONDO_PEOR), 4.5)

    def test_ningun_nombre_lleva_el_dorado_del_dinero(self):
        def tono(color):
            rojo, verde, azul = (
                int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
            return colorsys.rgb_to_hsv(rojo, verde, azul)[0] * 360
        for color in PALETA_NOMBRES:
            with self.subTest(color=color):
                self.assertGreater(abs(tono(color) - tono(COLOR_DORADO)), 12)

    def test_la_pagina_y_la_app_usan_los_mismos_colores_de_nombre(self):
        pagina = (Path(__file__).resolve().parent.parent
                  / "web" / "chat.html").read_text(encoding="utf-8")
        lista = re.search(r"var PALETA = \[(.*?)\];", pagina, re.S).group(1)
        self.assertEqual(
            tuple(re.findall(r"#[0-9A-F]{6}", lista)), PALETA_NOMBRES)

    def test_relacion_es_simetrica_y_esta_en_rango(self):
        relacion = relacion_de_contraste("#000000", "#FFFFFF")
        self.assertAlmostEqual(relacion, 21.0, places=6)
        self.assertEqual(relacion_de_contraste("#123456", "#123456"), 1.0)

    def test_va_al_chat_en_el_video_solo_para_mensajes_y_regalos(self):
        self.assertTrue(va_al_chat_en_el_video(TIPO_TEXTO))
        self.assertTrue(va_al_chat_en_el_video(TIPO_SUPERCHAT))
        self.assertTrue(va_al_chat_en_el_video(TIPO_STICKER))

    def test_los_avisos_del_directo_no_van_al_chat_en_el_video(self):
        for tipo in (TIPO_MIEMBRO, TIPO_ENTRADA, TIPO_SEGUIR,
                     TIPO_COMPARTIR, TIPO_COFRE, TIPO_ME_GUSTA,
                     TIPO_ENCUESTA, TIPO_ENCUESTA_FIN, TIPO_META,
                     TIPO_BATALLA, TIPO_BATALLA_FIN):
            with self.subTest(tipo=tipo):
                self.assertFalse(va_al_chat_en_el_video(tipo))
