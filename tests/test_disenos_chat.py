# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los diseños del chat en el vídeo."""

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import catalogo_ajustes
from guyrapu.core import config
from guyrapu.core import config_predeterminada
from guyrapu.obs import overlay_datos
from tests.rutas_temporales import redirigir_rutas

RAIZ = Path(__file__).resolve().parent.parent

DESCRIPCIONES = {
    "tarjetas": (
        "Los mensajes nuevos entran por el borde inferior y suben. Cada uno "
        "va en una tarjeta oscura semitransparente con esquinas redondeadas. "
        "La tarjeta lleva un círculo de color con la inicial de quien "
        "escribe. Su nombre va en ese mismo color y el mensaje en blanco. "
        "Los Super Chats y los regalos se distinguen en dorado. Deja ver "
        "el vídeo detrás."),
    "subtitulos": (
        "Los mensajes van directamente sobre el vídeo, sin cajas. Van en "
        "letra blanca con un contorno oscuro, como los subtítulos de la "
        "televisión. El nombre de quien escribe va antes del mensaje, en "
        "color. Los Super Chats y los regalos se distinguen en dorado. Es "
        "el diseño que menos tapa y el más sobrio."),
    "burbujas": (
        "Los mensajes aparecen en burbujas blancas muy redondeadas, como en "
        "una aplicación de mensajería. Tienen letra más grande y texto "
        "oscuro. Cada burbuja lleva un círculo de color con la inicial de "
        "quien escribe. Su nombre va en un tono cálido oscuro. Los Super "
        "Chats y los regalos se distinguen en dorado. Se ve cercano y "
        "alegre, y es el que más llama la atención."),
}


class TestRegistroDeDisenos(unittest.TestCase):

    def test_declara_claves_en_orden_y_textos_exactos(self):
        from guyrapu.obs import disenos_chat

        self.assertEqual(
            [diseno.clave for diseno in disenos_chat.DISENOS],
            ["tarjetas", "subtitulos", "burbujas"])
        self.assertEqual(
            disenos_chat.CLAVES,
            ("tarjetas", "subtitulos", "burbujas"))
        nombres = {
            "tarjetas": "Tarjetas",
            "subtitulos": "Subtítulos",
            "burbujas": "Burbujas",
        }
        for diseno in disenos_chat.DISENOS:
            with self.subTest(clave=diseno.clave):
                self.assertEqual(diseno.nombre, nombres[diseno.clave])
                self.assertEqual(
                    diseno.descripcion, DESCRIPCIONES[diseno.clave])


class TestPaginaConBloquePorDiseno(unittest.TestCase):

    def _bloques(self, html):
        return re.findall(r'body\[data-diseno="([a-z]+)"\]\s*\{', html)

    def test_cada_clave_del_registro_tiene_su_bloque_y_ninguno_sobra(self):
        from guyrapu.obs import disenos_chat

        html = (RAIZ / "web" / "chat.html").read_text(encoding="utf-8")
        bloques = self._bloques(html)
        self.assertEqual(set(bloques), set(disenos_chat.CLAVES))
        self.assertEqual(len(bloques), len(set(bloques)))

    def test_ningun_bloque_declara_en_el_body_una_variable_con_var_quien(self):
        from guyrapu.obs import disenos_chat

        html = (RAIZ / "web" / "chat.html").read_text(encoding="utf-8")
        bloques = dict(re.findall(
            r'body\[data-diseno="([a-z]+)"\]\s*\{([^}]*)\}',
            html, re.S))
        self.assertEqual(set(bloques), set(disenos_chat.CLAVES))
        for clave, bloque in bloques.items():
            with self.subTest(clave=clave):
                self.assertNotRegex(
                    bloque, r"--[\w-]+\s*:[^;{}]*var\s*\(\s*--quien")


class TestAjusteDisenoChat(unittest.TestCase):

    def test_fabrica_tarjetas_y_catalogo_con_fuente_del_registro(self):
        from guyrapu.core import ajuste

        self.assertEqual(
            config_predeterminada.obtener("overlay", "diseno_chat"),
            "tarjetas")
        entrada = catalogo_ajustes.ajuste("overlay", "diseno_chat")
        self.assertIs(entrada.tipo, str)
        self.assertIsNone(entrada.opciones)
        self.assertEqual(entrada.fuente, ajuste.FUENTE_DISENOS_CHAT)

    def test_cargar_configuracion_guarda_la_clave_valida(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[overlay]\ndiseno_chat = burbujas\n", encoding="utf-8")
            with redirigir_rutas(tmp):
                cargada = config.cargar_configuracion()
        self.assertEqual(cargada["overlay_diseno_chat"], "burbujas")

    def test_clave_desconocida_se_lee_como_tarjetas(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[overlay]\ndiseno_chat = no_existe\n", encoding="utf-8")
            with redirigir_rutas(tmp):
                cargada = config.cargar_configuracion()
        self.assertEqual(cargada["overlay_diseno_chat"], "tarjetas")

    def test_config_vacia_lee_tarjetas(self):
        with tempfile.TemporaryDirectory() as tmp:
            with redirigir_rutas(tmp):
                cargada = config.cargar_configuracion()
        self.assertEqual(cargada["overlay_diseno_chat"], "tarjetas")

    def test_p5_una_clave_propia_guardada_se_lee_como_ella_misma(self):
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios as propios

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[overlay]\ndiseno_chat = propio-1\n", encoding="utf-8")
            with redirigir_rutas(tmp):
                clave, motivo = propios.crear(
                    rutas_escena.disenos_chat_propios(), "Azul", "Azul",
                    "tarjetas", {})
                self.assertEqual(motivo, "")
                self.assertEqual(clave, "propio-1")
                cargada = config.cargar_configuracion()
        self.assertEqual(cargada["overlay_diseno_chat"], "propio-1")

    def test_p5_un_propio_eliminado_se_lee_como_tarjetas(self):
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios as propios

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(
                "[overlay]\ndiseno_chat = propio-1\n", encoding="utf-8")
            with redirigir_rutas(tmp):
                propios.crear(rutas_escena.disenos_chat_propios(), "Azul",
                              "Azul", "tarjetas", {})
                propios.eliminar(rutas_escena.disenos_chat_propios(),
                                 "propio-1")
                cargada = config.cargar_configuracion()
        self.assertEqual(cargada["overlay_diseno_chat"], "tarjetas")

    def test_la_lista_unificada_recibe_los_propios_como_argumento(self):
        from guyrapu.obs import disenos_chat

        propios = [{"clave": "propio-3", "nombre": "Azul",
                    "descripcion": "Azul", "base": "burbujas",
                    "valores": {"radio": 8}}]
        unificados = disenos_chat.todos(propios)
        self.assertEqual([d.clave for d in unificados],
                         list(disenos_chat.CLAVES) + ["propio-3"])
        self.assertEqual(unificados[-1].base, "burbujas")
        self.assertEqual(unificados[-1].valores, {"radio": 8})
        self.assertEqual(disenos_chat.por_clave("propio-3", propios).nombre,
                         "Azul")


class TestAplicarDisenoEnCaliente(unittest.TestCase):

    def test_guardar_preferencias_avisa_el_diseno_nuevo_al_servidor(self):
        from guyrapu.obs import overlay_servidor
        from guyrapu.ui import gui_aplicar_preferencias

        frame = mock.Mock()
        frame._config = {"overlay_diseno_chat": "burbujas",
                         "atajos_raw": {}}
        frame._conectado = False
        frame._voz_idx = 0
        frame._voces_menu = []
        frame._worker.motor_activo.return_value = "sapi"
        with mock.patch.object(overlay_servidor, "cambiar_diseno") as cambiar, \
                mock.patch("guyrapu.ui.gui.anunciar"):
            gui_aplicar_preferencias.aplicar_cambios(frame, anunciar=False)
        cambiar.assert_called_once_with("burbujas")


class TestContrasteDeLosDisenos(unittest.TestCase):

    def test_los_pares_fijos_de_tarjetas_y_burbujas_llegan_a_cuatro_y_medio(self):
        from guyrapu.obs import disenos_chat

        for clave in ("tarjetas", "burbujas"):
            pares = disenos_chat.PARES_CONTRASTE[clave]
            self.assertTrue(pares)
            for texto, fondo in pares:
                with self.subTest(diseno=clave, texto=texto, fondo=fondo):
                    self.assertGreaterEqual(
                        overlay_datos.relacion_de_contraste(texto, fondo),
                        4.5)

    def test_la_caja_de_un_super_chat_es_opaca_y_es_la_que_se_mide(self):
        from guyrapu.obs import disenos_chat

        html = (RAIZ / "web" / "chat.html").read_text(encoding="utf-8")
        for clave, fondo in (
                ("tarjetas", disenos_chat.FONDO_SUPERCHAT_TARJETA),
                ("burbujas", disenos_chat.FONDO_SUPERCHAT_BURBUJA)):
            with self.subTest(diseno=clave):
                bloque = re.search(
                    r'body\[data-diseno="' + clave + r'"\]\{(.*?)\n\}',
                    html, re.S).group(1)
                self.assertEqual(
                    re.search(r"--dona-fondo:([^;]+);", bloque).group(1),
                    fondo)


class TestReglasDeLaPagina(unittest.TestCase):

    def setUp(self):
        self.html = (RAIZ / "web" / "chat.html").read_text(encoding="utf-8")

    def test_tarjetas_no_tiene_barra_ni_mayusculas_espaciadas(self):
        self.assertNotIn("::before", self.html)
        for selector in (".nom{", ".eti{"):
            bloque = re.search(
                re.escape(selector) + r"([^}]*)\}", self.html)
            self.assertIsNotNone(bloque, selector)
            contenido = bloque.group(1)
            self.assertNotIn("letter-spacing", contenido)
            self.assertNotIn("text-transform", contenido)

    def test_las_animaciones_se_apagan_con_movimiento_reducido(self):
        bloque = re.search(
            r"@media\s*\(\s*prefers-reduced-motion:\s*reduce\s*\)\s*"
            r"\{(.*?)\}", self.html, re.S)
        self.assertIsNotNone(bloque)
        self.assertRegex(bloque.group(1), r"animation\s*:\s*none")

    def test_el_monto_lleva_el_contorno_del_texto(self):
        bloque = re.search(r"\.dona \.monto\{([^}]*)\}", self.html)
        self.assertIsNotNone(bloque)
        self.assertRegex(bloque.group(1),
                         r"text-shadow\s*:\s*var\(--txt-sombra\)")

    def test_la_muestra_dibuja_sin_animacion_de_entrada(self):
        bloque = re.search(r"body\.muestra \.msg\{([^}]*)\}", self.html)
        self.assertIsNotNone(bloque)
        self.assertRegex(bloque.group(1), r"animation\s*:\s*none")

    def test_los_cuatro_ejemplos_se_declaran_una_sola_vez(self):
        self.assertEqual(self.html.count("Hola a todos, qué buen directo"), 1)
        self.assertEqual(self.html.count("Los mensajes largos se ven bien"), 1)
        bloque = re.search(r"var EJEMPLOS = \[(.*?)\];", self.html, re.S)
        self.assertIsNotNone(bloque)
        for autor in ("Ana", "Luis", "Carla", "Marcos"):
            with self.subTest(autor=autor):
                self.assertIn('autor: "' + autor + '"', bloque.group(1))
        self.assertEqual(bloque.group(1).count("autor:"), 4)

    def test_el_manejador_de_eventos_atiende_muestra(self):
        self.assertIn('ev.tipo === "muestra"', self.html)
        self.assertIn("empezarMuestra(ev.clave, ev.base, ev.variables)",
                      self.html)
        self.assertIn("terminarMuestra()", self.html)
        self.assertIn("estadoMuestra.llegados", self.html)
        self.assertIn("mostrarDiseno(estadoMuestra.diseno, "
                      "estadoMuestra.base, estadoMuestra.variables)",
                      self.html)

    def test_p6_la_pagina_aclara_las_variables_antes_de_poner_las_nuevas(self):
        self.assertLess(self.html.index("removeProperty"),
                        self.html.index("setProperty"))
        self.assertIn("VARIABLES_PROPIAS.indexOf(nombre) !== -1",
                      self.html)
        self.assertIn("document.body.setAttribute(\"data-diseno\", destino)",
                      self.html)
        self.assertIn("mostrarDiseno(ev.clave, ev.base, ev.variables)",
                      self.html)

    def test_p6_la_lista_cerrada_de_la_pagina_cubre_todas_las_variables(self):
        from guyrapu.obs import disenos_chat_propios as propios

        lista = re.search(r"var VARIABLES_PROPIAS = \[(.*?)\];",
                          self.html, re.S)
        self.assertIsNotNone(lista)
        encontradas = set(re.findall(r'"(--[\w-]+)"', lista.group(1)))
        self.assertEqual(encontradas, set(propios.VARIABLES))

    def test_al_reconectar_termina_la_vista_previa_propia(self):
        bloque = re.search(r"fuente\.onopen = function \(\) \{(.*?)\};",
                           self.html, re.S)
        self.assertIsNotNone(bloque)
        self.assertIn("terminarMuestra()", bloque.group(1))

    def test_ningun_texto_de_ejemplos_lleva_salto_de_linea(self):
        bloque = re.search(r"var EJEMPLOS = \[(.*?)\];", self.html, re.S)
        self.assertIsNotNone(bloque)
        textos = re.findall(r'texto: "([^"]*)"', bloque.group(1))
        self.assertEqual(len(textos), 4)
        for texto in textos:
            with self.subTest(texto=texto):
                self.assertNotIn("\\n", texto)
                self.assertNotIn("\n", texto)

    def test_muestra_dibuja_ejemplos_sin_conectarse_a_eventos(self):
        self.assertIn('parametros.get("muestra") === "1"', self.html)
        self.assertIn('parametros.get("diseno")', self.html)
        self.assertIn('parametros.get("fondo")', self.html)
        self.assertIn("fondo-claro", self.html)
        self.assertIn("fondo-oscuro", self.html)
        self.assertLess(self.html.index("if (muestra)"),
                        self.html.index("new EventSource"))
        for ejemplo in ("plataforma: \"youtube\"", "plataforma: \"tiktok\"",
                        "monto:", "Los mensajes largos"):
            self.assertIn(ejemplo, self.html)



class TestCapturasDelChatEnVideo(unittest.TestCase):

    def test_sin_edge_lo_dice_y_sale_con_codigo_dos(self):
        from qa import chat_video_capturas as capturas

        self.assertIsNone(capturas.encontrar_edge(()))
        with mock.patch.object(capturas, "encontrar_edge", return_value=None), \
                mock.patch("sys.stdout") as salida:
            codigo = capturas.main()
        self.assertEqual(codigo, 2)
        escrito = "".join(llamada.args[0] for llamada in salida.write.call_args_list
                          if llamada.args)
        self.assertIn("Microsoft Edge", escrito)

    def test_argumentos_y_carpeta_de_salida(self):
        import datetime
        from qa import chat_video_capturas as capturas

        carpeta = capturas.carpeta_de_salida(
            datetime.datetime(2026, 12, 19, 10, 30))
        self.assertEqual(carpeta.parent,
                         RAIZ / "qa" / "salida" / "chat_video")
        self.assertEqual(carpeta.name, "2026-12-19_10-30")
        argumentos = capturas.argumentos_de_edge(
            Path("msedge.exe"), Path("salida.png"), Path("perfil"),
            Path("marco.html"))
        self.assertIn("--headless=new", argumentos)
        self.assertIn("--user-data-dir=perfil", argumentos)
        self.assertIn("--allow-file-access-from-files", argumentos)
        ventana = next(arg for arg in argumentos
                       if arg.startswith("--window-size="))
        ancho, alto = (int(valor) for valor in
                       ventana.split("=", 1)[1].split(","))
        self.assertGreater(ancho, capturas.ANCHO)
        self.assertGreater(alto, capturas.ALTO)
        self.assertTrue(any(arg.endswith("marco.html") for arg in argumentos))

    def test_la_pagina_temporal_es_un_marco_de_480_por_720_sin_borde(self):
        from qa import chat_video_capturas as capturas

        html = capturas.pagina_de_marco("burbujas", "oscuro")
        for trozo in ("width:480px", "height:720px", "border:0",
                      "top:0", "left:0", "muestra=1", "diseno=burbujas",
                      "fondo=oscuro"):
            with self.subTest(trozo=trozo):
                self.assertIn(trozo, html)

    def test_recorta_la_captura_a_480_por_720(self):
        import wx
        from qa import chat_video_capturas as capturas

        wx.GetApp() or wx.AppConsole()
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "captura.png"
            imagen = wx.Image(capturas.ANCHO + 120, capturas.ALTO + 80)
            self.assertTrue(imagen.SaveFile(str(ruta), wx.BITMAP_TYPE_PNG))
            capturas.recortar_png(ruta)
            recortada = wx.Image(str(ruta), wx.BITMAP_TYPE_PNG)
            self.assertEqual(
                (recortada.GetWidth(), recortada.GetHeight()),
                (capturas.ANCHO, capturas.ALTO))


if __name__ == "__main__":
    unittest.main()
