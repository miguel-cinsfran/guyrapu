# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las láminas pintadas de Guy."""
import datetime
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui.guy import boton as modulo_boton
from guyrapu.ui.guy import figura, laminas, vida, visitas
from tests.ventanas_prueba import app_de_prueba, destruir


def _limpiar():
    laminas._escaladas.clear()
    laminas._mapas.clear()
    laminas._plumas.clear()
    laminas._flores.clear()
    laminas._fallidas.clear()
    figura._cuerpos.clear()
    visitas._vistos.clear()


def _copia_sin(nombre):
    temporal = tempfile.TemporaryDirectory()
    carpeta = Path(temporal.name) / "imagenes"
    carpeta.mkdir()
    for archivo in laminas.CARPETA.iterdir():
        if archivo.name != nombre:
            shutil.copy2(archivo, carpeta / archivo.name)
    return temporal, carpeta


class _CazadorWx(wx.Log):
    """Recoge los avisos de wx para que no abran un cuadro modal."""

    def __init__(self):
        super().__init__()
        self.mensajes = []

    def DoLogRecord(self, level, msg, info):
        self.mensajes.append(msg)


class TestLaminas(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app_de_prueba()

    def setUp(self):
        _limpiar()
        self.cazador = _CazadorWx()
        anterior = wx.Log.SetActiveTarget(self.cazador)
        self.addCleanup(wx.Log.SetActiveTarget, anterior)

    def _boton(self, situacion, texto="estado"):
        ventana = wx.Frame(None)
        self.addCleanup(destruir, ventana)
        boton = modulo_boton.BotonGuy(
            ventana, "#0A3634", anunciar=lambda _texto: None,
            reloj=lambda: datetime.time(12, 0))
        self.addCleanup(destruir, boton)
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=False):
            boton.poner_estado(texto, situacion)
        return boton

    def _sin_dialogo(self):
        wx.Yield()
        self.assertFalse(
            [ventana for ventana in wx.GetTopLevelWindows()
             if isinstance(ventana, wx.Dialog)])
        self.assertFalse(self.cazador.mensajes,
                         f"wx avisó: {self.cazador.mensajes!r}")

    def test_la_lista_declara_toda_la_carpeta_y_nada_mas(self):
        nombres = set(laminas.NOMBRES)
        self.assertEqual(len(nombres), len(laminas.NOMBRES))
        en_carpeta = {p.stem for p in laminas.CARPETA.iterdir()
                      if p.is_file()}
        self.assertEqual(nombres, en_carpeta)
        self.assertEqual(39, len(nombres))

    def test_si_falta_una_lamina_la_escena_se_dibuja_y_avisa_una_vez(self):
        temporal, carpeta = _copia_sin("sol.webp")
        with temporal, mock.patch.object(laminas, "CARPETA", carpeta):
            with self.assertLogs(level="WARNING") as registros:
                boton = self._boton(vida.AL_AIRE, "al aire")
                mapa = boton._dibujar_mapa(236, 330)
                self._sin_dialogo()
                self.assertTrue(any(k[0] == "baja_rosa_dia"
                                    for k in laminas._mapas))
                laminas.mapa("sol", 2.0)
                transparente = laminas._escalada("sol", 1.0)
            self.assertEqual((236, 330),
                             (mapa.GetWidth(), mapa.GetHeight()))
            avisos = [r for r in registros.records if "sol" in r.getMessage()]
            self.assertEqual(1, len(avisos))
            self.assertIn("sol", avisos[0].getMessage())
            self.assertIn(":", avisos[0].getMessage())
            self.assertEqual((248, 248), (transparente.GetWidth(),
                                          transparente.GetHeight()))
            self.assertEqual(0, sum(transparente.GetAlpha()))

    def test_si_una_lamina_no_se_lee_la_escena_se_dibuja_y_avisa_una_vez(self):
        for contenido in (b"", b"esto no es una imagen"):
            with self.subTest(contenido=contenido):
                _limpiar()
                temporal, carpeta = _copia_sin("plumon_0.webp")
                with temporal:
                    (carpeta / "plumon_0.webp").write_bytes(contenido)
                    with mock.patch.object(laminas, "CARPETA", carpeta):
                        with self.assertLogs(level="WARNING") as registros:
                            boton = self._boton(
                                vida.LEYENDO, "leyendo el chat")
                            mapa = boton._dibujar_mapa(236, 330)
                            self._sin_dialogo()
                        self.assertEqual((236, 330),
                                         (mapa.GetWidth(), mapa.GetHeight()))
                        avisos = [r for r in registros.records
                                  if "plumon_0" in r.getMessage()]
                        self.assertEqual(1, len(avisos))
                        self.assertIn("plumon_0", avisos[0].getMessage())
                        self.assertTrue(any(k[0] == "tierra_rosa_dia"
                                            for k in laminas._mapas))
                        transparente = laminas._escaladas["plumon_0"]
                        self.assertEqual((32, 38), (transparente.GetWidth(),
                                                    transparente.GetHeight()))
                        self.assertEqual(0, sum(transparente.GetAlpha()))

    def test_la_flor_se_da_al_tamano_pedido_y_se_lee_una_vez_por_tamano(self):
        with mock.patch.object(laminas, "_leer", wraps=laminas._leer) as leer:
            flor = laminas.flor(48)
            otra = laminas.flor(48)
            grande = laminas.flor(64)
        self.assertEqual((48, 48), (flor.GetWidth(), flor.GetHeight()))
        self.assertIs(flor, otra)
        self.assertEqual((64, 64), (grande.GetWidth(), grande.GetHeight()))
        self.assertEqual(["flor_rosa", "flor_rosa"],
                         [llamada.args[0] for llamada in leer.call_args_list])

    def test_pedir_la_flor_no_suelta_las_laminas_del_paisaje(self):
        mapa = laminas.mapa("baja_rosa_dia", 1.0)
        escaladas = dict(laminas._escaladas)
        mapas = dict(laminas._mapas)
        with mock.patch.object(laminas, "_leer", wraps=laminas._leer) as leer:
            flor = laminas.flor(48)
        self.assertIsNotNone(flor)
        self.assertEqual(["flor_rosa"],
                         [llamada.args[0] for llamada in leer.call_args_list])
        self.assertEqual(set(escaladas), set(laminas._escaladas))
        self.assertEqual(set(mapas), set(laminas._mapas))
        self.assertIs(mapa, laminas.mapa("baja_rosa_dia", 1.0))
        self.assertIs(escaladas["baja_rosa_dia"],
                      laminas._escaladas["baja_rosa_dia"])
        self.assertNotIn("flor_rosa", laminas._escaladas)

    def test_si_la_flor_no_se_lee_devuelve_none_y_avisa_una_vez(self):
        temporal, carpeta = _copia_sin("flor_rosa.webp")
        with temporal, mock.patch.object(laminas, "CARPETA", carpeta):
            with self.assertLogs(level="WARNING") as registros:
                self.assertIsNone(laminas.flor(48))
                self.assertIsNone(laminas.flor(48))
            self._sin_dialogo()
        avisos = [r for r in registros.records if "flor_rosa" in r.getMessage()]
        self.assertEqual(1, len(avisos))


if __name__ == "__main__":
    unittest.main()
