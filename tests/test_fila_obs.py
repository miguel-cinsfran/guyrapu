# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila dibujada de las listas del Panel de OBS, sin wx."""

import shutil
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from guyrapu.core import idioma
from guyrapu.obs import filtros_microfono
from guyrapu.obs.obs_escena import FilaFuente
from guyrapu.obs import obs_escena
from guyrapu.ui import fila_obs
from guyrapu.ui.skin.filas import Fila
from scripts import traducciones


@contextmanager
def _en_ingles():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        destino = traducciones.ruta_po(carpeta, "en")
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(traducciones.ruta_po(
            traducciones.CARPETA_IDIOMAS, "en"), destino)
        traducciones.compilar(carpeta_idiomas=carpeta)
        idioma.instalar("en", carpeta)
        try:
            yield
        finally:
            idioma._reiniciar()


def _filtro(tipo, activo=True, **ajustes):
    return {"filterKind": tipo, "filterEnabled": activo,
            "filterSettings": ajustes}


class TestEscena(unittest.TestCase):

    def test_p1_p2_la_escena_al_aire_lleva_su_nota_en_acento(self):
        self.assertEqual(
            fila_obs.escena("Juego", 3, True),
            Fila("Juego", "3 fuentes", "", "", "acento", "Escena actual"))

    def test_p1_p2_sin_los_datos_optativos(self):
        self.assertEqual(
            fila_obs.escena("Charla", 0, False), Fila("Charla", "sin fuentes"))
        self.assertEqual(
            fila_obs.escena("Charla", 0, True),
            Fila("Charla", "sin fuentes", "", "", "acento", "Escena actual"))
        self.assertEqual(
            fila_obs.escena("Juego", 1), Fila("Juego", "1 fuente"))


class TestFuente(unittest.TestCase):

    def test_p1_el_detalle_va_debajo_del_nombre(self):
        fila = FilaFuente(
            "Cámara", "Cámara, cámara, oculta", False, False,
            tipo="cámara", detalle="cámara, oculta")
        self.assertEqual(fila_obs.fuente(fila), Fila("Cámara", "cámara, oculta"))

    def test_p1_sin_detalle_el_campo_es_vacio(self):
        fila = FilaFuente("Juego", "Juego", True, False)
        self.assertEqual(fila.detalle, "")
        self.assertEqual(fila_obs.fuente(fila), Fila("Juego", ""))

    def test_el_detalle_sale_de_las_mismas_partes_que_el_texto(self):
        elementos = [
            {"sceneItemId": 1, "sourceName": "Captura", "sceneItemIndex": 0,
             "sceneItemEnabled": False,
             "sceneItemLocked": True,
             "sceneItemTransform": {
                 "positionX": 10, "positionY": 10, "width": 0, "height": 0,
                 "alignment": 5}},
            {"sceneItemId": 2, "sourceName": "Juego", "sceneItemIndex": 1,
             "sceneItemEnabled": True,
             "sceneItemTransform": {
                 "positionX": 800, "positionY": 450, "width": 1600,
                 "height": 900, "alignment": 0}},
        ]
        juego, captura = obs_escena.filas_de_escena(
            elementos, 1600, 900,
            {"Captura": "captura de ventana", "Juego": "imagen"},
            al_aire=False)
        self.assertEqual(
            captura.detalle,
            "captura de ventana, oculta, posición bloqueada")
        self.assertEqual(captura.texto, "Captura, " + captura.detalle)
        self.assertEqual(juego.detalle, "imagen, en todo el vídeo, visible")
        self.assertEqual(juego.texto, "Juego, " + juego.detalle)


class TestAudio(unittest.TestCase):

    def test_p3_una_fuente_silenciada_lleva_su_nota_sin_tono(self):
        filtros = (_filtro(filtros_microfono.TIPO_RUIDO),
                   _filtro(filtros_microfono.TIPO_GANANCIA, db=6))
        self.assertEqual(
            fila_obs.audio("Mic/Aux", True, filtros),
            Fila("Mic/Aux", "eliminación de ruido, ganancia +6 dB",
                 "", "", "", "Silenciada"))

    def test_p1_p3_activa_no_dibuja_nota_y_muestra_los_filtros(self):
        self.assertEqual(
            fila_obs.audio("Mic/Aux", False, ()),
            Fila("Mic/Aux", "sin filtros"))
        self.assertEqual(
            fila_obs.audio("Mic/Aux", False,
                           (_filtro("filter_desconocido"),)),
            Fila("Mic/Aux", "y 1 filtro más"))


class TestPerfil(unittest.TestCase):

    def test_p1_p2_en_uso_lleva_su_nota_en_acento_y_sus_usos(self):
        self.assertEqual(
            fila_obs.perfil(
                "Casa", True, ["perfil_horizontal", "perfil_grabar"]),
            Fila("Casa", "para transmitir en horizontal y para grabar",
                 "", "", "acento", "En uso"))

    def test_p1_p2_sin_los_datos_optativos(self):
        self.assertEqual(fila_obs.perfil("Dos", False, []), Fila("Dos", ""))
        self.assertEqual(
            fila_obs.perfil("Dos", False, ["perfil_grabar"]),
            Fila("Dos", "para grabar"))
        self.assertEqual(
            fila_obs.perfil("Casa", True, []),
            Fila("Casa", "", "", "", "acento", "En uso"))


class TestTextosEnIngles(unittest.TestCase):

    def test_p2_p3_las_notas_nuevas_se_traducen(self):
        with _en_ingles():
            self.assertEqual(
                fila_obs.escena("Juego", 3, True).nota, "Current scene")
            self.assertEqual(
                fila_obs.audio("Mic/Aux", True, ()).nota, "Muted")
            self.assertEqual(
                fila_obs.perfil("Casa", True, []).nota, "In use")


if __name__ == "__main__":
    unittest.main()
