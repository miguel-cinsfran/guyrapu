# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la descripción hablada de la escena al aire."""

import unittest

from tests.pseudo_prueba import con_pseudo
from guyrapu.obs import obs_escena


def elemento(identificador, nombre, indice, x=0, y=0, ancho=0, alto=0,
              alineacion=0, visible=True, bounds=None, bloqueada=False):
    transformacion = {"positionX": x, "positionY": y, "width": ancho,
                      "height": alto, "alignment": alineacion}
    if bounds is not None:
        transformacion.update(bounds)
    return {"sceneItemId": identificador, "sourceName": nombre,
            "sceneItemIndex": indice, "sceneItemEnabled": visible,
            "sceneItemLocked": bloqueada,
            "sceneItemTransform": transformacion}


LIENZO = (1600, 900)


class DescribirEscenaTest(unittest.TestCase):
    def test_escena_vacia(self):
        self.assertEqual(
            obs_escena.describir_escena("Juego", [], *LIENZO, {}),
            "Escena actual: Juego. Sin fuentes.")

    def test_escena_pedida_no_dice_actual(self):
        self.assertEqual(
            obs_escena.describir_escena("Juego", [], *LIENZO, {},
                                        actual=False),
            "Escena: Juego. Sin fuentes.")

    def test_escena_pedida_con_fuentes_no_dice_actual(self):
        frase = obs_escena.describir_escena(
            "Juego", [elemento(1, "Fondo", 0, 800, 450, 1600, 900, 0)],
            *LIENZO, {"Fondo": "imagen"}, actual=False)
        self.assertEqual(
            frase.splitlines()[0],
            "Escena: Juego. 1 fuente, del frente al fondo.")

    def test_una_sola_fuente_en_singular(self):
        frase = obs_escena.describir_escena(
            "Juego", [elemento(1, "Fondo", 0, 800, 450, 1600, 900, 0)],
            *LIENZO, {"Fondo": "imagen"})
        self.assertEqual(
            frase,
            "Escena actual: Juego. 1 fuente, del frente al fondo.\n"
            "1: Fondo, en todo el vídeo, imagen, visible.")

    def test_varias_fuentes_en_plural(self):
        frase = obs_escena.describir_escena(
            "Juego",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
             elemento(2, "Juego", 1, 800, 450, 1600, 900, 0)],
            *LIENZO, {"Panel": "navegador", "Juego": "captura de juego"})
        self.assertIn("2 fuentes, del frente al fondo.", frase.splitlines()[0])

    def test_ordena_de_adelante_hacia_atras_aunque_venga_al_reves(self):
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
             elemento(2, "Captura", 5, 800, 450, 1600, 900, 0)],
            *LIENZO, {"Panel": "navegador", "Captura": "captura de pantalla"})
        lineas = frase.splitlines()
        self.assertTrue(lineas[1].startswith("1: Captura,"))
        self.assertTrue(lineas[2].startswith("2: Panel,"))

    def test_caso_manu_panel_tapado_por_captura_completa(self):
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
             elemento(2, "Captura", 1, 800, 450, 1600, 900, 0)],
            *LIENZO, {"Panel": "navegador", "Captura": "captura de pantalla"})
        self.assertEqual(
            frase,
            "Escena actual: Principal. 2 fuentes, del frente al fondo.\n"
            "1: Captura, en todo el vídeo, captura de pantalla, visible.\n"
            "2: Panel, abajo a la izquierda, 29 por ciento del ancho, "
            "navegador, tapada entera por Captura.")

    def test_ocultas_no_dicen_tapada(self):
        casos = ((False, "oculta, abajo a la izquierda, "
                          "29 por ciento del ancho, navegador"),
                 (True, "abajo a la izquierda, 29 por ciento del ancho, "
                        "navegador, visible"))
        for panel_visible, final in casos:
            with self.subTest(final=final):
                frase = obs_escena.describir_escena(
                    "Principal",
                    [elemento(1, "Panel", 0, 32, 882, 460, 620, 9,
                              visible=panel_visible),
                     elemento(2, "Captura", 1, 800, 450, 1600, 900, 0,
                              visible=not panel_visible)],
                    *LIENZO, {"Panel": "navegador",
                              "Captura": "captura de pantalla"})
                self.assertIn(f"2: Panel, {final}.", frase)

    def test_tapa_leve_no_se_dice(self):
        # El frente cubre 200 por 100 de 460 por 620: 7 %, debajo del aviso.
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
             elemento(2, "Aviso", 1, 32, 262, 200, 100, 5)],
            *LIENZO, {"Panel": "navegador", "Aviso": "texto"})
        self.assertIn("2: Panel, abajo a la izquierda, "
                      "29 por ciento del ancho, navegador, visible.", frase)

    def test_nombra_a_la_que_mas_tapa(self):
        # A cubre la mitad izquierda (50 %), B una franja de arriba (30 %).
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
             elemento(2, "B", 1, 32, 262, 460, 186, 5),
             elemento(3, "A", 2, 32, 262, 230, 620, 5)],
            *LIENZO, {"Panel": "navegador", "A": "imagen", "B": "texto"})
        self.assertIn("tapada en parte por A, 50 por ciento", frase)

    def test_tapada_entera_en_el_borde_95(self):
        # El frente cubre 460 por 589 de 460 por 620: 95 % justo.
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
             elemento(2, "Aviso", 1, 32, 262, 460, 589, 5)],
            *LIENZO, {"Panel": "navegador", "Aviso": "texto"})
        self.assertIn("tapada entera por Aviso", frase)

    def test_tapada_en_parte_en_los_bordes_94_y_10(self):
        # El frente cubre 460 por 581 y 460 por 62 de 460 por 620.
        for alto, porcentaje in ((581, 94), (62, 10)):
            with self.subTest(porcentaje=porcentaje):
                frase = obs_escena.describir_escena(
                    "Principal",
                    [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
                     elemento(2, "Aviso", 1, 32, 262, 460, alto, 5)],
                    *LIENZO, {"Panel": "navegador", "Aviso": "texto"})
                self.assertIn(f"tapada en parte por Aviso, {porcentaje} "
                              "por ciento", frase)

    def test_tapada_en_parte_y_fuera_del_video(self):
        # A cubre la mitad izquierda del panel y el panel queda 16 % fuera.
        filas = obs_escena.filas_de_escena(
            [elemento(1, "Panel", 0, 32, 1000, 460, 620, 9),
             elemento(2, "A", 1, 32, 380, 230, 620, 5)],
            *LIENZO, {"Panel": "navegador", "A": "imagen"})
        self.assertEqual(
            filas[1].texto,
            "Panel, abajo a la izquierda, 29 por ciento del ancho, "
            "navegador, tapada en parte por A, 50 por ciento y fuera del "
            "vídeo: 16 por ciento")

    def test_parcialmente_fuera_de_la_imagen(self):
        # 200 de 800 píxeles a la derecha del lienzo: 25 % fuera.
        frase = obs_escena.describir_escena(
            "Principal", [elemento(1, "Juego", 0, 1400, 450, 800, 450, 0)],
            *LIENZO, {"Juego": "captura de juego"})
        self.assertEqual(
            frase,
            "Escena actual: Principal. 1 fuente, del frente al fondo.\n"
            "1: Juego, centro a la derecha, la mitad del vídeo, "
            "captura de juego, fuera del vídeo: 25 por ciento.")

    def test_sin_transformacion_no_rompe_el_resto(self):
        frase = obs_escena.describir_escena(
            "Principal",
            [{"sourceName": "Rota", "sceneItemIndex": 0},
             elemento(2, "Captura", 1, 800, 450, 1600, 900, 0)],
            *LIENZO, {"Rota": "imagen", "Captura": "captura de pantalla"})
        self.assertEqual(
            frase,
            "Escena actual: Principal. 2 fuentes, del frente al fondo.\n"
            "1: Captura, en todo el vídeo, captura de pantalla, visible.\n"
            "2: Rota, sin posición, imagen, visible.")

    def test_sin_tipo_no_deja_hueco(self):
        frase = obs_escena.describir_escena(
            "Principal", [elemento(1, "Rara", 0, 800, 450, 1600, 900, 0)],
            *LIENZO, {})
        self.assertIn("1: Rara, en todo el vídeo, visible.", frase)

    def test_con_bounds_activos_el_tamano_sale_de_ahi(self):
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Foto", 0, 800, 450, 3840, 2160, 0,
                      bounds={"boundsType": "OBS_BOUNDS_SCALE_INNER",
                              "boundsWidth": 1600, "boundsHeight": 900})],
            *LIENZO, {"Foto": "imagen"})
        self.assertIn("1: Foto, en todo el vídeo, imagen, visible.", frase)

    def test_una_oracion_por_linea(self):
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
              elemento(2, "Captura", 1, 800, 450, 1600, 900, 0)],
            *LIENZO, {"Panel": "navegador", "Captura": "captura de pantalla"})
        self.assertEqual(len(frase.splitlines()), 3)
        for linea in frase.splitlines():
            self.assertTrue(linea.endswith("."))


class SinImagenTest(unittest.TestCase):
    def test_una_fuente_visible_sin_imagen_no_da_posicion(self):
        transformacion = {
            "positionX": 0, "positionY": 0, "width": 0, "height": 0,
            "sourceWidth": 0, "sourceHeight": 0,
            "scaleX": 1, "scaleY": 1, "rotation": 0, "alignment": 5,
            "boundsType": "OBS_BOUNDS_SCALE_INNER", "boundsAlignment": 0,
            "boundsWidth": 1600, "boundsHeight": 900,
            "cropLeft": 0, "cropRight": 0, "cropTop": 0, "cropBottom": 0,
        }
        frase = obs_escena.describir_escena(
            "Principal",
            [{"sourceName": "Captura de ventana", "sceneItemIndex": 0,
              "sceneItemEnabled": True,
              "sceneItemTransform": transformacion}],
            *LIENZO, {"Captura de ventana": "captura de ventana"})
        self.assertEqual(
            frase,
            "Escena actual: Principal. 1 fuente, del frente al fondo.\n"
            "1: Captura de ventana, sin imagen.")

    def test_el_tamano_sale_del_rectangulo_que_dibuja_obs(self):
        transformacion = {
            "positionX": 0, "positionY": 0, "width": 800, "height": 600,
            "sourceWidth": 800, "sourceHeight": 600,
            "scaleX": 1, "scaleY": 1, "rotation": 0, "alignment": 5,
            "boundsType": "OBS_BOUNDS_SCALE_INNER", "boundsAlignment": 0,
            "boundsWidth": 1600, "boundsHeight": 900,
            "cropLeft": 0, "cropRight": 0, "cropTop": 0, "cropBottom": 0,
        }
        frase = obs_escena.describir_escena(
            "Principal",
            [{"sourceName": "Juego", "sceneItemIndex": 0,
              "sceneItemEnabled": True,
              "sceneItemTransform": transformacion}],
            *LIENZO, {"Juego": "captura de juego"})
        self.assertNotIn("en todo el vídeo", frase)
        self.assertIn("75 por ciento del ancho", frase)


class CapturaFueraDelAireTest(unittest.TestCase):
    def _sin_tamano(self, visible=True):
        transformacion = {
            "positionX": 0, "positionY": 0, "width": 0, "height": 0,
            "sourceWidth": 0, "sourceHeight": 0,
            "scaleX": 1, "scaleY": 1, "rotation": 0, "alignment": 5,
            "boundsType": "OBS_BOUNDS_SCALE_INNER", "boundsAlignment": 0,
            "boundsWidth": 1600, "boundsHeight": 900,
            "cropLeft": 0, "cropRight": 0, "cropTop": 0, "cropBottom": 0,
        }
        return {"sourceName": "Captura", "sceneItemIndex": 0,
                "sceneItemEnabled": visible,
                "sceneItemTransform": transformacion}

    def test_las_tres_capturas_fuera_del_aire_se_miden_al_pasar_al_aire(self):
        for tipo in ("captura de pantalla", "captura de ventana",
                     "captura de juego"):
            with self.subTest(tipo=tipo):
                filas = obs_escena.filas_de_escena(
                    [self._sin_tamano()], *LIENZO, {"Captura": tipo},
                    al_aire=False)
                self.assertEqual(
                    filas[0].texto,
                    f"Captura, {tipo}, sin medir, no está al aire")

    def test_una_captura_sin_tamano_al_aire_sigue_sin_mostrar_imagen(self):
        filas = obs_escena.filas_de_escena(
            [self._sin_tamano()], *LIENZO,
            {"Captura": "captura de pantalla"}, al_aire=True)
        self.assertEqual(
            filas[0].texto,
            "Captura, captura de pantalla, sin imagen")

    def test_una_imagen_sin_tamano_fuera_del_aire_sigue_como_hoy(self):
        filas = obs_escena.filas_de_escena(
            [self._sin_tamano()], *LIENZO, {"Captura": "imagen"},
            al_aire=False)
        self.assertEqual(filas[0].texto,
                         "Captura, imagen, sin imagen")

    def test_una_fuente_oculta_sin_tamano_sigue_diciendo_oculta(self):
        filas = obs_escena.filas_de_escena(
            [self._sin_tamano(visible=False)], *LIENZO,
            {"Captura": "captura de pantalla"})
        self.assertEqual(
            filas[0].texto,
            "Captura, captura de pantalla, oculta")

    def test_los_tipos_sin_dibujo_salen_de_tipos_obs(self):
        from guyrapu.obs import tipos_obs
        self.assertEqual(
            obs_escena._TIPOS_SIN_DIBUJO,
            tuple(tipos_obs.de_nombre(tipo).etiqueta
                  for tipo in tipos_obs.CAPTURAS))


class FilasDeEscenaTest(unittest.TestCase):
    def test_el_ejemplo_de_e3_sin_numero_ni_punto(self):
        elementos = [
            elemento(1, "Chat en el vídeo", 1, 1568, 882, 460, 620, 10,
                     bloqueada=True),
            elemento(2, "Cámara", 0, 800, 450, 1600, 900, 0),
        ]
        filas = obs_escena.filas_de_escena(
            elementos, *LIENZO,
            {"Chat en el vídeo": "navegador", "Cámara": "cámara"})
        self.assertEqual(
            [fila.texto for fila in filas],
            ["Chat en el vídeo, abajo a la derecha, "
             "29 por ciento del ancho, navegador, visible, posición bloqueada",
             "Cámara, en todo el vídeo, tapada en parte por "
             "Chat en el vídeo, 20 por ciento"])
        self.assertEqual([fila.nombre for fila in filas],
                         ["Chat en el vídeo", "Cámara"])

    def test_una_fuente_oculta_lo_dice(self):
        filas = obs_escena.filas_de_escena(
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9, visible=False)],
            *LIENZO, {"Panel": "navegador"})
        self.assertEqual(
            filas[0].texto,
            "Panel, oculta, abajo a la izquierda, "
            "29 por ciento del ancho, navegador")
        self.assertFalse(filas[0].visible)

    def test_una_fraccion_comun_se_dice_con_palabras(self):
        filas = obs_escena.filas_de_escena(
            [elemento(1, "Panel", 0, 0, 0, 400, 300, 5)],
            *LIENZO, {"Panel": "navegador"})
        self.assertEqual(filas[0].tamano, "un cuarto del vídeo")
        self.assertEqual(filas[0].tipo, "navegador")

    def test_el_recorte_cambia_el_tamano_y_la_posicion(self):
        transformacion = {
            "positionX": 1260, "positionY": 640,
            "width": 320, "height": 240,
            "sourceWidth": 640, "sourceHeight": 480,
            "scaleX": 0.5, "scaleY": 0.5, "rotation": 0, "alignment": 5,
            "boundsType": "OBS_BOUNDS_NONE", "boundsAlignment": 0,
            "boundsWidth": 0, "boundsHeight": 0,
            "cropLeft": 40, "cropRight": 40, "cropTop": 0, "cropBottom": 0,
        }
        filas = obs_escena.filas_de_escena(
            [{"sourceName": "Juego", "sceneItemIndex": 0,
              "sceneItemEnabled": True,
              "sceneItemTransform": transformacion}],
            *LIENZO, {"Juego": "captura de juego"})
        self.assertEqual(filas[0].tamano, "18 por ciento del ancho")
        self.assertIn("abajo a la derecha", filas[0].posicion)

    def test_fuera_de_las_fracciones_dice_el_porcentaje_del_ancho(self):
        filas = obs_escena.filas_de_escena(
            [elemento(1, "Panel", 0, 0, 0, 460, 620, 5)],
            *LIENZO, {"Panel": "navegador"})
        self.assertEqual(filas[0].tamano, "29 por ciento del ancho")

    def test_una_bloqueada_termina_en_bloqueada(self):
        filas = obs_escena.filas_de_escena(
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9, bloqueada=True)],
            *LIENZO, {"Panel": "navegador"})
        self.assertTrue(filas[0].texto.endswith(", posición bloqueada"))
        self.assertTrue(filas[0].bloqueada)

    def test_cada_linea_de_la_descripcion_es_la_fila_sin_bloqueo(self):
        elementos = [
            elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
            elemento(2, "Captura", 1, 800, 450, 1600, 900, 0),
            elemento(3, "Aviso", 2, 32, 262, 200, 100, 5, visible=False),
        ]
        tipos = {"Panel": "navegador", "Captura": "captura de pantalla",
                 "Aviso": "texto"}
        filas = obs_escena.filas_de_escena(elementos, *LIENZO, tipos)
        lineas = obs_escena.describir_escena(
            "Principal", elementos, *LIENZO, tipos).splitlines()
        self.assertEqual(len(lineas), len(filas) + 1)
        for numero, (linea, fila) in enumerate(zip(lineas[1:], filas), 1):
            with self.subTest(numero=numero):
                self.assertEqual(linea, f"{numero}: {fila.texto}.")


class ZonaCercanaTest(unittest.TestCase):
    def test_los_nueve_centros_dan_su_zona(self):
        casos = (
            ((90, 90, 120, 120), "superior-izquierda"),
            ((390, 90, 120, 120), "superior-centro"),
            ((690, 90, 120, 120), "superior-derecha"),
            ((90, 390, 120, 120), "centro-izquierda"),
            ((390, 390, 120, 120), "centro"),
            ((690, 390, 120, 120), "centro-derecha"),
            ((90, 690, 120, 120), "inferior-izquierda"),
            ((390, 690, 120, 120), "inferior-centro"),
            ((690, 690, 120, 120), "inferior-derecha"),
        )
        for rect, esperado in casos:
            with self.subTest(rect=rect):
                self.assertEqual(
                    obs_escena.zona_cercana(rect, 900, 900), esperado)

    def test_panel_grande_en_la_esquina_da_esa_esquina(self):
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 0, 0, 460, 620, 5)],
            1360, 768, {})
        self.assertIn(
            "1: Panel, arriba a la izquierda, "
            "un tercio del vídeo, visible.", frase)

    def test_la_esquina_no_decide_la_zona_sino_el_centro(self):
        # La esquina (200, 350) cae a la izquierda, el centro (300, 400)
        # al centro: si se usara la esquina daría centro-izquierda.
        self.assertEqual(
            obs_escena.zona_cercana((200, 350, 200, 100), 900, 900),
            "centro")

    def test_fuente_anclada_sigue_sin_cerca(self):
        frase = obs_escena.describir_escena(
            "Principal",
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9)],
            *LIENZO, {"Panel": "navegador"})
        self.assertIn("abajo a la izquierda", frase)
        self.assertNotIn("cerca", frase)


class TestPseudoTextos(unittest.TestCase):
    """Bajo pseudotraducción, cada frase al usuario sale marcada."""

    def test_escenas_salen_marcadas_y_conservan_los_datos(self):
        with con_pseudo():
            vacia = obs_escena.describir_escena("Juego", [], *LIENZO, {})
            llena = obs_escena.describir_escena(
                "Principal",
                [elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
                 elemento(2, "Captura", 1, 800, 450, 1600, 900, 0)],
                *LIENZO, {"Panel": "navegador", "Captura": "captura"})
        for frase in (vacia, llena):
            with self.subTest(frase=frase):
                self.assertTrue(frase.startswith("[¡"), frase)
        self.assertIn("Juego", vacia)
        self.assertIn("Principal", llena)
        self.assertIn("Panel", llena)
        self.assertIn("Captura", llena)


class TestPartesNuevasDeLaFuente(unittest.TestCase):
    """P2: posición y tamaño primero, después el tipo y al final lo que la tapa."""

    def test_fuente_tapada_empieza_por_posicion_y_tamano_y_termina_en_tipo_y_problema(self):
        elementos = [
            elemento(1, "Panel", 0, 32, 882, 460, 620, 9),
            elemento(2, "A", 1, 32, 262, 230, 620, 5),
        ]
        filas = obs_escena.filas_de_escena(
            elementos, *LIENZO, {"Panel": "navegador", "A": "imagen"})
        panel = filas[1]
        self.assertEqual(
            panel.texto,
            "Panel, abajo a la izquierda, 29 por ciento del ancho, "
            "navegador, tapada en parte por A, 50 por ciento")
        self.assertEqual(
            panel.detalle,
            "abajo a la izquierda, 29 por ciento del ancho, "
            "navegador, tapada en parte por A, 50 por ciento")

    def test_fuente_oculta_lleva_oculta_al_lado_del_nombre(self):
        filas = obs_escena.filas_de_escena(
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9, visible=False)],
            *LIENZO, {"Panel": "navegador"})
        panel = filas[0]
        self.assertEqual(
            panel.texto,
            "Panel, oculta, abajo a la izquierda, "
            "29 por ciento del ancho, navegador")
        self.assertEqual(
            panel.detalle,
            "abajo a la izquierda, 29 por ciento del ancho, navegador")

    def test_fuente_sin_problema_termina_en_visible_solo_en_el_texto(self):
        filas = obs_escena.filas_de_escena(
            [elemento(1, "Panel", 0, 32, 882, 460, 620, 9)],
            *LIENZO, {"Panel": "navegador"})
        panel = filas[0]
        self.assertEqual(
            panel.texto,
            "Panel, abajo a la izquierda, 29 por ciento del ancho, "
            "navegador, visible")
        self.assertEqual(
            panel.detalle,
            "abajo a la izquierda, 29 por ciento del ancho, navegador")


if __name__ == "__main__":
    unittest.main()
