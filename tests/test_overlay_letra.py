# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la letra del panel de chat, en la página y en el servidor."""

import http.client
import re
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import rutas_letra
from guyrapu.obs import overlay_servidor
from guyrapu.obs.overlay_servidor import OverlayServidor

RAIZ = Path(__file__).resolve().parent.parent
CONTORNO_PAREJO = (
    "1.5px 0 0 #000, -1.5px 0 0 #000, 0 1.5px 0 #000, 0 -1.5px 0 #000, "
    "1px 1px 0 #000, -1px 1px 0 #000, 1px -1px 0 #000, -1px -1px 0 #000, "
    "0 2px 8px rgba(0,0,0,.6)"
)


def puerto_libre():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def pedir(puerto, ruta):
    conexion = http.client.HTTPConnection("127.0.0.1", puerto, timeout=3)
    try:
        conexion.request("GET", ruta)
        respuesta = conexion.getresponse()
        return (respuesta.status, dict(respuesta.getheaders()),
                respuesta.read())
    finally:
        conexion.close()


class PaginaLetraTests(unittest.TestCase):

    def setUp(self):
        self.html = (RAIZ / "web" / "chat.html").read_text(encoding="utf-8")

    def _bloque(self, clave):
        bloque = re.search(
            r'body\[data-diseno="' + clave + r'"\]\{(.*?)\}', self.html,
            re.S)
        self.assertIsNotNone(bloque, clave)
        return bloque.group(1)

    def _regla(self, selector):
        bloque = re.search(re.escape(selector) + r"\{([^}]*)\}", self.html)
        self.assertIsNotNone(bloque, selector)
        return bloque.group(1)

    def _valor(self, bloque, nombre):
        valor = re.search(
            r"(?:^|;|\n)\s*" + re.escape(nombre) + r"\s*:\s*([^;}\n]+)",
            bloque)
        self.assertIsNotNone(valor, nombre)
        return valor.group(1).strip()

    def test_las_dos_reglas_de_letra_nombran_archivos_que_existen(self):
        reglas = re.findall(r"@font-face\s*\{(.*?)\}", self.html, re.S)
        self.assertEqual(len(reglas), 2)
        familias, urls, pesos = set(), set(), {}
        for regla in reglas:
            familias.add(re.search(
                r'font-family\s*:\s*"([^"]+)"', regla).group(1))
            peso = re.search(r"font-weight\s*:\s*(\d+)", regla).group(1)
            url = re.search(
                r'src\s*:\s*url\("?([^")]+)"?\)', regla).group(1)
            self.assertTrue(url.startswith("../fonts/"))
            nombre = url[len("../fonts/"):]
            self.assertTrue((RAIZ / "fonts" / nombre).is_file(),
                            f"falta fonts/{nombre}")
            urls.add(nombre)
            pesos[peso] = nombre
        self.assertEqual(familias, {"Atkinson Hyperlegible Next"})
        self.assertEqual(set(pesos), {"400", "700"})
        self.assertEqual(urls, set(rutas_letra.ARCHIVOS_LETRA))

    def test_ningun_peso_de_la_pagina_es_distinto_de_400_o_700(self):
        pesos = re.findall(r"font-weight\s*:\s*([^;}\s]+)", self.html)
        self.assertTrue(pesos)
        for peso in pesos:
            with self.subTest(peso=peso):
                self.assertIn(peso, ("400", "700"))

    def test_la_letra_va_primero_y_windows_queda_de_respaldo(self):
        bloque = re.search(r"html,body\{([^}]*)\}", self.html).group(1)
        familia = re.search(r"font-family\s*:\s*([^;]+)", bloque).group(1)
        self.assertTrue(familia.strip().startswith(
            '"Atkinson Hyperlegible Next"'))
        self.assertIn('"Segoe UI Variable Text"', familia)

    def test_tarjetas_usa_los_tamanos_pedidos(self):
        bloque = self._bloque("tarjetas")
        self.assertEqual(self._valor(bloque, "--cuerpo"), "19px")
        self.assertEqual(self._valor(bloque, "--nombre"), "16px")
        self.assertEqual(self._valor(bloque, "--linea"), "1.3")
        self.assertEqual(
            self._valor(self._regla(".av"), "font-size"), "17px")

    def test_plataforma_es_gris_sin_recuadro_y_de_14(self):
        self.assertEqual(
            self._valor(self._bloque("tarjetas"), "--eti-letra"), "14px")
        regla = self._regla(".eti")
        self.assertRegex(
            regla, r"font-size\s*:\s*var\(--eti-letra(?:,14px)?\)")
        self.assertEqual(self._valor(regla, "font-weight"), "400")
        self.assertEqual(self._valor(regla, "color"), "#A9B8B8")
        self.assertNotIn("border", regla)
        self.assertNotIn("background", regla)
        self.assertRegex(regla, r"(?:^|;|\n)\s*padding\s*:\s*0")
        for nombre in ("--plat", "--plat-txt", "--yt-txt", "--tk-txt"):
            self.assertNotIn(nombre, self.html)

    def test_el_monto_de_un_superchat_mide_18_en_negrita_en_tarjetas(self):
        raiz = re.search(r":root\{(.*?)\}", self.html, re.S).group(1)
        self.assertEqual(self._valor(raiz, "--monto-letra"), "18px")
        regla = self._regla(".dona .monto")
        self.assertRegex(regla, r"font-size\s*:\s*var\(--monto-letra")
        self.assertEqual(self._valor(regla, "font-weight"), "700")

    def test_subtitulos_usa_26_y_contorno_parejo(self):
        bloque = self._bloque("subtitulos")
        self.assertEqual(self._valor(bloque, "--cuerpo"), "26px")
        self.assertEqual(self._valor(bloque, "--nombre"), "26px")
        self.assertEqual(self._valor(bloque, "--monto-letra"), "26px")
        for nombre in ("--nom-sombra", "--txt-sombra"):
            valor = " ".join(self._valor(bloque, nombre).split())
            self.assertEqual(valor, CONTORNO_PAREJO)
        self.assertNotIn("paint-order", self.html)
        self.assertNotIn("-webkit-text-stroke", self.html)

    def test_burbujas_mide_el_mensaje_20_y_el_nombre_16(self):
        bloque = self._bloque("burbujas")
        self.assertEqual(self._valor(bloque, "--cuerpo"), "20px")
        self.assertEqual(self._valor(bloque, "--nombre"), "16px")

    def test_la_pagina_sigue_oculta_y_fuera_del_tab(self):
        self.assertRegex(
            self.html, r'<ul id="chat" aria-hidden="true"[^>]*tabindex="-1"')
        self.assertNotIn("autofocus", self.html)

    def test_p5_un_propio_guardado_conserva_sus_tamanos(self):
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios as propios
        from tests.rutas_temporales import redirigir_rutas

        with tempfile.TemporaryDirectory() as tmp:
            with redirigir_rutas(tmp):
                ruta = rutas_escena.disenos_chat_propios()
                clave, motivo = propios.crear(
                    ruta, "Grande", "Grande", "tarjetas",
                    {"letra": 24, "letra_nombre": 20})
                self.assertEqual(motivo, "")
                self.assertIsNotNone(clave)
                guardado = propios.cargar(ruta)[0]
        variables = propios.variables_para(
            guardado["base"], guardado["valores"])
        self.assertEqual(variables["--cuerpo"], "24px")
        self.assertEqual(variables["--nombre"], "20px")
        self.assertIn("var(--cuerpo)", self.html)
        self.assertIn("var(--nombre)", self.html)
        self.assertNotIn("!important", self._bloque("tarjetas"))

    def test_el_color_de_la_plataforma_llega_a_cuatro_y_medio(self):
        from guyrapu.obs import disenos_chat, overlay_datos

        color = overlay_datos.COLOR_PLATAFORMA
        self.assertIn(color, self.html)
        for fondo in (overlay_datos.FONDO_PEOR,
                      disenos_chat.FONDO_SUPERCHAT_TARJETA):
            with self.subTest(fondo=fondo):
                self.assertGreaterEqual(
                    overlay_datos.relacion_de_contraste(color, fondo), 4.5)


class ServidorLetraTests(unittest.TestCase):

    def setUp(self):
        self.servidor = OverlayServidor(puerto_libre(), pagina=b"pagina")
        self.servidor.iniciar()

    def tearDown(self):
        self.servidor.detener()

    def test_los_dos_archivos_llegan_enteros_y_con_su_tipo(self):
        for nombre in rutas_letra.ARCHIVOS_LETRA:
            with self.subTest(nombre=nombre):
                estado, cabeceras, cuerpo = pedir(
                    self.servidor.puerto, f"/fonts/{nombre}")
                self.assertEqual(estado, 200)
                self.assertEqual(cabeceras.get("Content-Type"), "font/ttf")
                self.assertEqual(cabeceras.get("Cache-Control"),
                                 "max-age=86400")
                self.assertEqual(
                    cuerpo, (RAIZ / "fonts" / nombre).read_bytes())

    def test_los_nombres_ajenos_dan_404(self):
        for ruta in ("/fonts/otro.ttf", "/fonts/../config.ini",
                     "/fonts/OFL.txt"):
            with self.subTest(ruta=ruta):
                estado, _, _ = pedir(self.servidor.puerto, ruta)
                self.assertEqual(estado, 404)

    def test_sin_la_carpeta_de_letra_da_404_y_el_chat_sigue(self):
        with tempfile.TemporaryDirectory() as tmp:
            ausente = Path(tmp) / "fonts"
            with mock.patch.object(rutas_letra, "carpeta_letra",
                                   return_value=ausente):
                with self.assertLogs(overlay_servidor.logger,
                                     level="WARNING") as registros:
                    estado, _, _ = pedir(
                        self.servidor.puerto,
                        f"/fonts/{rutas_letra.ARCHIVOS_LETRA[0]}")
                self.assertEqual(estado, 404)
                self.assertTrue(registros.output)
                estado, _, cuerpo = pedir(self.servidor.puerto, "/chat")
                self.assertEqual((estado, cuerpo), (200, b"pagina"))

    def test_la_letra_se_lee_al_pedirla_no_al_encender(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp) / "fonts"
            with mock.patch.object(rutas_letra, "carpeta_letra",
                                   return_value=carpeta):
                servidor = OverlayServidor(puerto_libre(), pagina=b"pagina")
                servidor.iniciar()
                try:
                    carpeta.mkdir()
                    nombre = rutas_letra.ARCHIVOS_LETRA[0]
                    (carpeta / nombre).write_bytes(b"letra nueva")
                    estado, _, cuerpo = pedir(
                        servidor.puerto, f"/fonts/{nombre}")
                finally:
                    servidor.detener()
        self.assertEqual((estado, cuerpo), (200, b"letra nueva"))


if __name__ == "__main__":
    unittest.main()
