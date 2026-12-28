# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Motivos del catálogo de sonidos y nombre del fin de la cola de música."""

import unittest
from pathlib import Path

from babel.messages import pofile

from guyrapu.core import eventos_sonido, motivos_sonido, sonidos_fabrica
from guyrapu.core import sonidos_ini

RAIZ = Path(__file__).resolve().parent.parent
PO_INGLES = RAIZ / "idiomas" / "en" / "LC_MESSAGES" / "guyrapu.po"

MOTIVOS = (
    "sin_texto", "llega_solo", "error", "fin_de_espera",
    "en_espera", "estado", "opcional",
)


def _problemas(motivos, claves):
    """Lo que impide que `motivos` describa el catálogo, en texto."""
    problemas = []
    por_clave = {}
    for motivo, eventos in motivos.items():
        if motivo not in MOTIVOS:
            problemas.append(f"motivo desconocido: {motivo}")
        for clave in eventos:
            if clave not in claves:
                problemas.append(f"{clave} no está en el catálogo")
            por_clave.setdefault(clave, []).append(motivo)
    for clave in claves:
        if clave not in por_clave:
            problemas.append(f"{clave} no tiene motivo")
    for clave, suyos in por_clave.items():
        if len(suyos) > 1:
            problemas.append(f"{clave} tiene más de un motivo: {suyos}")
    return problemas


class TestMotivos(unittest.TestCase):
    def test_catalogo_real_sin_problemas(self):
        self.assertEqual(
            _problemas(motivos_sonido.MOTIVOS, set(eventos_sonido.EVENTOS)),
            [])

    def test_detecta_las_cuatro_fallas(self):
        claves = {"uno", "dos", "tres", "cuatro"}
        casos = {
            "sin motivo": {"sin_texto": ("uno", "dos")},
            "más de uno": {"sin_texto": tuple(claves), "error": ("uno",)},
            "motivo desconocido": {"sin_texto": tuple(claves), "otro": ()},
            "clave ajena": {"sin_texto": tuple(claves) + ("ajena",)},
        }
        for caso, motivos in casos.items():
            with self.subTest(caso=caso):
                self.assertNotEqual(_problemas(motivos, claves), [])


class TestEventosDeLoQueSaleEnElVideo(unittest.TestCase):
    NUEVOS = {
        "video_pausa": ("Cola del vídeo en pausa", "pausa", "desactivado"),
        "video_reanudar": ("Cola del vídeo reanudada", "reanudar",
                           "activado"),
        "video_silenciar": ("Medios silenciados", "pausa", "desactivado"),
        "video_audio": ("Medios activados", "reanudar", "activado"),
        "video_panico": ("Modo pánico activado", "reanudar", "activado"),
        "video_panico_fin": ("Modo pánico desactivado", "pausa",
                             "desactivado"),
        "mensajes_automaticos_activados": (
            "Mensajes automáticos activados", "reanudar", "activado"),
        "mensajes_automaticos_desactivados": (
            "Mensajes automáticos desactivados", "pausa", "desactivado"),
    }

    def test_cada_uno_tiene_su_nombre_su_sonido_y_su_motivo(self):
        catalogo = {evento.clave: evento
                    for evento in eventos_sonido.CATALOGO}
        for clave, (nombre, sonido, familia) in self.NUEVOS.items():
            with self.subTest(clave=clave):
                self.assertIn(clave, catalogo)
                self.assertEqual(eventos_sonido.NOMBRES[clave], nombre)
                self.assertEqual(eventos_sonido.SONIDOS[clave], sonido)
                self.assertEqual(catalogo[clave].familia, familia)
                self.assertEqual(
                    motivos_sonido.MOTIVO_POR_CLAVE[clave], "estado")


class TestEventosDeComandosEnPausa(unittest.TestCase):
    NUEVOS = {
        "comandos_pausa": ("Comandos en pausa", "pausa", "desactivado"),
        "comandos_reanudar": ("Comandos reanudados", "reanudar", "activado"),
    }

    def test_cada_uno_tiene_su_nombre_su_sonido_y_su_motivo(self):
        catalogo = {evento.clave: evento
                    for evento in eventos_sonido.CATALOGO}
        for clave, (nombre, sonido, familia) in self.NUEVOS.items():
            with self.subTest(clave=clave):
                self.assertIn(clave, catalogo)
                self.assertEqual(eventos_sonido.NOMBRES[clave], nombre)
                self.assertEqual(eventos_sonido.SONIDOS[clave], sonido)
                self.assertEqual(catalogo[clave].familia, familia)
                self.assertEqual(
                    motivos_sonido.MOTIVO_POR_CLAVE[clave], "estado")


class TestCierreDeEncuestaPorTiempo(unittest.TestCase):
    def test_usa_el_aviso_y_llega_solo(self):
        self.assertEqual(eventos_sonido.NOMBRES["encuesta_cerrada"],
                         "Encuesta cerrada por tiempo")
        self.assertEqual(eventos_sonido.SONIDOS["encuesta_cerrada"], "aviso")
        self.assertEqual(
            motivos_sonido.MOTIVO_POR_CLAVE["encuesta_cerrada"], "llega_solo")


class TestMetaCumplidaDelDirecto(unittest.TestCase):
    def test_usa_el_aviso_y_llega_solo(self):
        self.assertEqual(eventos_sonido.NOMBRES["meta_cumplida"],
                         "Meta cumplida del directo")
        self.assertEqual(eventos_sonido.SONIDOS["meta_cumplida"], "aviso")
        self.assertEqual(
            motivos_sonido.MOTIVO_POR_CLAVE["meta_cumplida"], "llega_solo")


class TestColaDePreguntasLlena(unittest.TestCase):
    def test_usa_el_aviso_y_llega_solo(self):
        self.assertEqual(eventos_sonido.NOMBRES["preguntas_llena"],
                         "Cola de preguntas llena")
        self.assertEqual(eventos_sonido.SONIDOS["preguntas_llena"], "aviso")
        self.assertEqual(
            motivos_sonido.MOTIVO_POR_CLAVE["preguntas_llena"], "llega_solo")


class TestPedidoDeMusicaRechazado(unittest.TestCase):
    def test_usa_el_aviso_y_llega_solo(self):
        self.assertEqual(eventos_sonido.NOMBRES["pedido_musica_rechazado"],
                         "Pedido de música no agregado")
        self.assertEqual(eventos_sonido.SONIDOS["pedido_musica_rechazado"],
                         "aviso")
        catalogo = {evento.clave: evento
                    for evento in eventos_sonido.CATALOGO}
        self.assertEqual(catalogo["pedido_musica_rechazado"].familia,
                         "advertencia")
        self.assertEqual(
            motivos_sonido.MOTIVO_POR_CLAVE["pedido_musica_rechazado"],
            "llega_solo")


class TestAvisosDelDirecto(unittest.TestCase):
    NUEVOS = {
        "encuesta_por_terminar": ("Encuesta por terminar", "aviso",
                                  "advertencia", "llega_solo"),
        "encuesta_ganadora": ("Cambio de opción ganadora", "aviso",
                              "advertencia", "llega_solo"),
        "meta_avance": ("Avance de una meta", "aviso", "advertencia",
                        "llega_solo"),
        "alerta_en_video": ("Alerta en el vídeo", "aviso", "advertencia",
                            "opcional"),
    }

    def test_cada_uno_tiene_su_nombre_su_sonido_su_familia_y_su_motivo(self):
        catalogo = {evento.clave: evento
                    for evento in eventos_sonido.CATALOGO}
        for clave, (nombre, sonido, familia, motivo) in self.NUEVOS.items():
            with self.subTest(clave=clave):
                self.assertIn(clave, catalogo)
                self.assertEqual(eventos_sonido.NOMBRES[clave], nombre)
                self.assertEqual(eventos_sonido.SONIDOS[clave], sonido)
                self.assertEqual(catalogo[clave].familia, familia)
                self.assertEqual(
                    motivos_sonido.MOTIVO_POR_CLAVE[clave], motivo)


class TestOpcionales(unittest.TestCase):
    def test_musica_tema_y_musica_fin_son_opcionales(self):
        for clave in ("musica_tema", "musica_fin"):
            self.assertEqual(motivos_sonido.MOTIVO_POR_CLAVE[clave], "opcional")

    def test_ningun_otro_evento_es_opcional(self):
        self.assertEqual(
            {clave for clave, motivo in motivos_sonido.MOTIVO_POR_CLAVE.items()
             if motivo == "opcional"},
             {"musica_tema", "musica_fin", "alerta_en_video"})


class TestOpcionalesCallados(unittest.TestCase):
    """Las dos plantillas de sounds.ini callan los sonidos opcionales."""

    def _plantillas(self):
        return {
            "sounds.ini de la raíz": (RAIZ / "sounds.ini").read_text(
                encoding="utf-8"),
            "texto de respaldo": sonidos_fabrica.TEXTO_FABRICA,
        }

    def test_musica_tema_y_musica_fin_vienen_callados(self):
        for nombre, texto in self._plantillas().items():
            callados = sonidos_ini.silenciados(texto)
            for clave in ("musica_tema", "musica_fin"):
                with self.subTest(plantilla=nombre, clave=clave):
                    self.assertIn(clave, callados)

    def test_todo_opcional_viene_callado(self):
        for nombre, texto in self._plantillas().items():
            callados = sonidos_ini.silenciados(texto)
            for clave in motivos_sonido.MOTIVOS["opcional"]:
                with self.subTest(plantilla=nombre, clave=clave):
                    self.assertIn(clave, callados)


class TestFamiliaGuy(unittest.TestCase):
    GUY = (
        ("guy_campana", "Campanada de Guy", "Guy's bell call"),
        ("guy_martillo", "Martilleo de Guy", "Guy's hammering"),
        ("guy_aleteo", "Aleteo de Guy", "Guy's flapping"),
        ("guy_plumas", "Plumas de Guy", "Guy's feathers"),
        ("guy_fruta", "Bocado de Guy", "Guy's bite"),
        ("guy_bostezo", "Bostezo de Guy", "Guy's yawn"),
        ("guy_risa", "Risa de Guy", "Guy's laugh"),
        ("guy_trino", "Trino de Guy", "Guy's chirp"),
        ("guy_gran_campanada", "Gran campanada de Guy",
         "Guy's great bell call"),
        ("guy_eco", "Eco de Guy", "Guy's echo"),
        ("guy_despegue", "Despegue de Guy", "Guy's takeoff"),
        ("guy_afinar", "Afinación de Guy", "Guy's tuning"),
        ("guy_coro", "Coro de Guy", "Guy's choir"),
        ("guy_capa", "Capa de Guy", "Guy's cape"),
        ("guy_semilla", "Semilla de Guy", "Guy's seed"),
        ("guy_terere", "Tereré de Guy", "Guy's tereré"),
        ("guy_arpa", "Arpa de Guy", "Guy's harp"),
        ("guy_trueno", "Trueno cerca de Guy", "Thunder near Guy"),
        ("guy_gota", "Gota sobre Guy", "Drop on Guy"),
        ("guy_estornudo", "Estornudo de Guy", "Guy's sneeze"),
        ("guy_crujido", "Crujido de la rama de Guy",
         "Guy's branch creaking"),
        ("guy_ronquido", "Ronquido de Guy", "Guy's snore"),
        ("guy_vuelo", "Vuelo de Guy", "Guy's flight"),
        ("guy_subida", "Subida de Guy", "Guy's climb"),
        ("guy_aprendiz", "Aprendiz de Guy", "Guy's apprentice"),
        ("guy_visita", "Visita de Guy", "Guy's visitor"),
    )

    def test_es_la_ultima_familia_con_sus_veintiseis_eventos_propios(self):
        self.assertEqual(eventos_sonido.FAMILIAS[-1], ("guy", "Guy"))
        claves = [clave for clave, _nombre, _ingles in self.GUY]
        self.assertEqual([evento.clave for evento in eventos_sonido.CATALOGO[-26:]],
                         claves)
        catalogo = {evento.clave: evento for evento in eventos_sonido.CATALOGO}
        for clave, nombre, _ingles in self.GUY:
            with self.subTest(clave=clave):
                self.assertEqual(eventos_sonido.NOMBRES[clave], nombre)
                self.assertEqual(catalogo[clave].familia, "guy")
                self.assertIsNone(catalogo[clave].sonido)
                self.assertNotIn(clave, eventos_sonido.SONIDOS)
                self.assertEqual(
                    motivos_sonido.MOTIVO_POR_CLAVE[clave], "sin_texto")

    def test_los_nombres_y_la_familia_estan_en_ingles(self):
        with PO_INGLES.open("rb") as archivo:
            catalogo = pofile.read_po(archivo)
        self.assertEqual(catalogo.get("Guy").string, "Guy")
        self.assertIn("pájaro campana",
                      " ".join(catalogo.get("Guy").auto_comments))
        for _clave, nombre, ingles in self.GUY:
            with self.subTest(nombre=nombre):
                self.assertEqual(catalogo.get(nombre).string, ingles)

    def test_los_once_vienen_encendidos_de_fabrica(self):
        plantillas = (
            (RAIZ / "sounds.ini").read_text(encoding="utf-8"),
            sonidos_fabrica.TEXTO_FABRICA,
        )
        for texto in plantillas:
            callados = sonidos_ini.silenciados(texto)
            for clave, _nombre, _ingles in self.GUY:
                with self.subTest(clave=clave):
                    self.assertNotIn(clave, callados)

    def test_cada_uno_se_calla_solo(self):
        plantilla = (RAIZ / "sounds.ini").read_text(encoding="utf-8")
        for clave, _nombre, _ingles in self.GUY:
            with self.subTest(clave=clave):
                callado = sonidos_ini.con_silenciados(
                    plantilla, {clave}, eventos_sonido.EVENTOS)
                self.assertEqual(sonidos_ini.silenciados(callado), {clave})

    def test_cada_familia_de_vida_tiene_su_evento_en_el_catalogo(self):
        from guyrapu.ui.guy import vida
        for familia in sorted(set(vida.FAMILIA_DE_SONIDO.values())):
            with self.subTest(familia=familia):
                self.assertIn(f"guy_{familia}", eventos_sonido.EVENTOS)


class TestNombre(unittest.TestCase):
    def test_musica_fin_se_llama_fin_de_la_cola_de_musica(self):
        self.assertEqual(eventos_sonido.NOMBRES["musica_fin"],
                         "Fin de la cola de música")

    def test_en_ingles_se_traduce(self):
        with PO_INGLES.open("rb") as archivo:
            catalogo = pofile.read_po(archivo)
        self.assertIsNone(catalogo.get("Canción terminada"))
        self.assertEqual(catalogo.get("Fin de la cola de música").string,
                         "End of the music queue")


if __name__ == "__main__":
    unittest.main()
