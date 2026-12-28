# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las filas dibujadas de las listas de Restream, sin interfaz."""

import shutil
import tempfile
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from guyrapu.core import idioma
from guyrapu.restream import eventos
from guyrapu.restream.api import Canal
from guyrapu.restream.perfiles import Perfil
from guyrapu.ui import fila_restream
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


def _segundos(anio, mes, dia, hora, minuto, segundo=0):
    return datetime(anio, mes, dia, hora, minuto, segundo,
                    tzinfo=timezone.utc).timestamp()


def _evento(**cambios):
    datos = dict(
        id="fa2f5c54-4de5-4118-a4b0-925c648c49d6",
        estado="upcoming",
        titulo="Charla",
        descripcion="Una charla",
        programado=_segundos(2026, 11, 5, 20, 30),
        empezado=None,
        terminado=None,
        destinos=(),
    )
    datos.update(cambios)
    return eventos.Evento(**datos)


def _perfil(**cambios):
    datos = dict(nombre="Canal", canales=(1,), orientacion="horizontal",
                 youtube=False, chat="", directo={})
    datos.update(cambios)
    return Perfil(**datos)


class TestDestino(unittest.TestCase):

    def test_p2_activo_nombre_plataforma_y_sin_nota(self):
        canal = Canal(1, 67, "TikTok", "uno", "", True)
        self.assertEqual(
            fila_restream.destino(canal),
            Fila("uno", "TikTok", "", "", "", ""))

    def test_p2_desactivado_lleva_nota_sin_tono(self):
        canal = Canal(2, 5, "YouTube", "dos", "", False)
        self.assertEqual(
            fila_restream.destino(canal),
            Fila("dos", "YouTube", "", "", "", "Desactivado"))


class TestEvento(unittest.TestCase):

    def test_p3_proximos_programado_y_sin_programar(self):
        self.assertEqual(
            fila_restream.evento(
                _evento(), eventos.TIPO_PROXIMOS, zona=timezone.utc),
            Fila("Charla", "Programado para 05/11/2026 20:30"))
        self.assertEqual(
            fila_restream.evento(
                _evento(programado=None), eventos.TIPO_PROXIMOS,
                zona=timezone.utc),
            Fila("Charla", "Sin programar"))

    def test_p3_en_directo_desde_la_hora_y_sin_hora_con_tono(self):
        self.assertEqual(
            fila_restream.evento(
                _evento(estado="live", programado=None,
                        empezado=_segundos(2026, 11, 5, 20, 30)),
                eventos.TIPO_EN_DIRECTO, zona=timezone.utc),
            Fila("Charla", "En directo desde 20:30", "", "", "acento"))
        self.assertEqual(
            fila_restream.evento(
                _evento(estado="live", programado=None, empezado=None),
                eventos.TIPO_EN_DIRECTO, zona=timezone.utc),
            Fila("Charla", "En directo", "", "", "acento"))

    def test_p3_pasado_duracion_y_fecha_a_la_derecha(self):
        evento = _evento(
            estado="finished", programado=None,
            empezado=_segundos(2026, 11, 5, 20, 30),
            terminado=_segundos(2026, 11, 5, 21, 32, 5))
        self.assertEqual(
            fila_restream.evento(
                evento, eventos.TIPO_HISTORIAL, zona=timezone.utc),
            Fila("Charla", "Duró 1 hora, 2 minutos y 5 segundos",
                 "05/11/2026 20:30"))


class TestPerfil(unittest.TestCase):

    def test_p4_con_destinos_conocidos_youtube_y_orientacion(self):
        self.assertEqual(
            fila_restream.perfil(
                _perfil(canales=(1,), youtube=True), {1: "TikTok: uno"},
                True),
            Fila("Canal", "TikTok: uno, YouTube", "horizontal"))

    def test_p4_sin_destinos_lo_dice_sin_nota(self):
        self.assertEqual(
            fila_restream.perfil(_perfil(canales=()), {}, True),
            Fila("Canal", "Sin destinos", "horizontal"))

    def test_p4_un_destino_faltante_lleva_su_nota(self):
        self.assertEqual(
            fila_restream.perfil(
                _perfil(canales=(1, 2)), {1: "TikTok: uno"}, True),
            Fila("Canal", "TikTok: uno", "horizontal", "", "",
                 "Falta un destino"))

    def test_p4_varios_destinos_faltantes_los_cuenta(self):
        self.assertEqual(
            fila_restream.perfil(
                _perfil(canales=(1, 2, 3)), {1: "TikTok: uno"}, True),
            Fila("Canal", "TikTok: uno", "horizontal", "", "",
                 "Faltan 2 destinos"))

    def test_p4_canales_sin_conocer_con_leidos_en_falso_deja_el_detalle_vacio(
            self):
        self.assertEqual(
            fila_restream.perfil(
                _perfil(canales=(1, 2)), {}, False),
            Fila("Canal", "", "horizontal"))

    def test_p4_canales_sin_conocer_con_leidos_en_verdad_cuenta_faltantes(
            self):
        self.assertEqual(
            fila_restream.perfil(
                _perfil(canales=(1, 2)), {}, True),
            Fila("Canal", "", "horizontal", "", "",
                 "Faltan 2 destinos"))

    def test_p4_orientacion_vertical_y_ambas(self):
        self.assertEqual(
            fila_restream.perfil(
                _perfil(orientacion="vertical"), {}, False).derecha,
            "vertical")
        self.assertEqual(
            fila_restream.perfil(
                _perfil(orientacion="ambas"), {}, False).derecha,
            "horizontal y vertical a la vez")


class TestTextosEnIngles(unittest.TestCase):

    def test_p2_p3_p4_los_textos_nuevos_se_traducen(self):
        with _en_ingles():
            canal = Canal(2, 5, "YouTube", "dos", "", False)
            self.assertEqual(
                fila_restream.destino(canal).nota, "Off")
            self.assertEqual(
                fila_restream.evento(
                    _evento(programado=None), eventos.TIPO_PROXIMOS).detalle,
                "Not scheduled")
            self.assertEqual(
                fila_restream.evento(
                    _evento(), eventos.TIPO_PROXIMOS,
                    zona=timezone.utc).detalle,
                "Scheduled for 05/11/2026 20:30")
            self.assertEqual(
                fila_restream.evento(
                    _evento(estado="live", programado=None,
                            empezado=_segundos(2026, 11, 5, 20, 30)),
                    eventos.TIPO_EN_DIRECTO,
                    zona=timezone.utc).detalle,
                "Live since 20:30")
            self.assertEqual(
                fila_restream.evento(
                    _evento(estado="live", programado=None, empezado=None),
                    eventos.TIPO_EN_DIRECTO).detalle,
                "Live")
            self.assertEqual(
                fila_restream.evento(
                    _evento(estado="finished", programado=None,
                            empezado=_segundos(2026, 11, 5, 20, 30),
                            terminado=_segundos(2026, 11, 5, 21, 32, 5)),
                    eventos.TIPO_HISTORIAL,
                    zona=timezone.utc).detalle,
                "Lasted 1 hour, 2 minutes and 5 seconds")
            self.assertEqual(
                fila_restream.perfil(
                    _perfil(canales=()), {}, True).detalle,
                "No destinations")
            self.assertEqual(
                fila_restream.perfil(
                    _perfil(canales=(1, 2)), {1: "TikTok: uno"},
                    True).nota,
                "One destination is missing")
            self.assertEqual(
                fila_restream.perfil(
                    _perfil(canales=(1, 2, 3)), {1: "TikTok: uno"},
                    True).nota,
                "2 destinations are missing")


if __name__ == "__main__":
    unittest.main()
