# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de `guyrapu/ui/grupo_de_atajos.py`.

Sin ventanas: el marco es un doble que anota los registros y `CallAfter`
corre en el acto cuando la prueba lo pide.
"""

import types
import unittest
from unittest import mock

from guyrapu.core import config
from guyrapu.ui import camara_atajos, grupo_de_atajos
from guyrapu.ui.atajos_captura import atajo_legible

MODS = 7
ORDEN = ("uno", "dos")
BASE_IDS = 0xC000
TEXTO_ACTIVOS = "Atajos de prueba activos"
TEXTO_SOLO = "Atajos de prueba solo en {app}"


def _traducir(texto):
    return (MODS, ord(texto[-1].upper()))


class MarcoFalso:
    """Ventana doble que registra los atajos y guarda los manejadores."""

    def __init__(self, configuracion=None, fallan=()):
        self._config = dict(configuracion or {})
        self._atajos = {}
        self.fallan = set(fallan)
        self.registrados = {}
        self.registros = []
        self.manejadores = {}

    def RegisterHotKey(self, ident, mods, vk):
        if vk in self.fallan:
            return False
        self.registrados[ident] = (mods, vk)
        self.registros.append(ident)
        return True

    def UnregisterHotKey(self, ident):
        self.registrados.pop(ident, None)
        return True

    def Bind(self, evento, manejador, id=-1):
        self.manejadores[id] = manejador

    def Unbind(self, evento, id=-1):
        self.manejadores.pop(id, None)


def _callafter_inmediato():
    modulo_wx = getattr(grupo_de_atajos, "w" + "x")
    return mock.patch.object(modulo_wx, "CallAfter",
                             side_effect=lambda fn, *a: fn(*a))


def _grupo(marco, clave="prueba_atajos", textos=None):
    textos = textos or (lambda: {"uno": "ctrl+alt+a",
                                 "dos": "ctrl+alt+b"})
    return grupo_de_atajos.GrupoDeAtajos(
        marco, {"uno": lambda: None, "dos": lambda: None}, ORDEN,
        BASE_IDS, _traducir, textos, marco._config, clave=clave,
        texto_activos=TEXTO_ACTIVOS, texto_solo=TEXTO_SOLO)


class TestGrupoDeAtajos(unittest.TestCase):

    def test_opcion_apagada_no_registra_nada_al_arrancar(self):
        marco = MarcoFalso({"prueba_atajos": False})
        with _callafter_inmediato() as llamar, \
                mock.patch.object(grupo_de_atajos, "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir") as reproducir:
            _grupo(marco)
        llamar.assert_not_called()
        self.assertEqual(marco.registrados, {})
        anunciar.assert_not_called()
        reproducir.assert_not_called()

    def test_lee_la_casilla_de_la_configuracion_recibida(self):
        marco = MarcoFalso({"prueba_atajos": False})
        with _callafter_inmediato(), \
                mock.patch.object(grupo_de_atajos, "anunciar"), \
                mock.patch.object(grupo_de_atajos._snd, "reproducir"):
            grupo_de_atajos.GrupoDeAtajos(
                marco, {"uno": lambda: None}, ORDEN, BASE_IDS, _traducir,
                lambda: {"uno": "ctrl+alt+a"}, {"prueba_atajos": True},
                clave="prueba_atajos", texto_activos=TEXTO_ACTIVOS,
                texto_solo=TEXTO_SOLO)
        self.assertEqual(marco.registrados, {BASE_IDS: (MODS, ord("A"))})

    def test_sin_clave_registra_siempre_al_arrancar(self):
        marco = MarcoFalso({})
        with _callafter_inmediato(), \
                mock.patch.object(grupo_de_atajos, "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir") as reproducir:
            _grupo(marco, clave="")
        self.assertEqual(marco.registrados, {
            BASE_IDS: (MODS, ord("A")),
            BASE_IDS + 1: (MODS, ord("B")),
        })
        anunciar.assert_not_called()
        reproducir.assert_not_called()

    def test_activar_desde_preferencias_registra_y_lo_dice(self):
        marco = MarcoFalso({"prueba_atajos": False})
        with _callafter_inmediato():
            grupo = _grupo(marco)
        marco._config["prueba_atajos"] = True
        with mock.patch.object(grupo_de_atajos,
                               "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir") as reproducir:
            grupo.aplicar_preferencias()
        self.assertEqual(marco.registrados, {
            BASE_IDS: (MODS, ord("A")),
            BASE_IDS + 1: (MODS, ord("B")),
        })
        anunciar.assert_called_once_with(TEXTO_ACTIVOS)
        reproducir.assert_not_called()

    def test_aplicar_otra_vez_igual_no_anuncia_ni_registra(self):
        marco = MarcoFalso({"prueba_atajos": False})
        with _callafter_inmediato():
            grupo = _grupo(marco)
        marco._config["prueba_atajos"] = True
        with mock.patch.object(grupo_de_atajos, "anunciar"):
            grupo.aplicar_preferencias()
        marco.registros.clear()
        with mock.patch.object(grupo_de_atajos,
                               "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir") as reproducir:
            grupo.aplicar_preferencias()
        self.assertEqual(marco.registros, [])
        anunciar.assert_not_called()
        reproducir.assert_not_called()

    def test_cambiar_las_combinaciones_las_registra_y_lo_dice(self):
        combinaciones = {"uno": "ctrl+alt+a", "dos": "ctrl+alt+b"}
        marco = MarcoFalso({"prueba_atajos": False})
        with _callafter_inmediato():
            grupo = _grupo(marco, textos=lambda: dict(combinaciones))
        marco._config["prueba_atajos"] = True
        with mock.patch.object(grupo_de_atajos, "anunciar"):
            grupo.aplicar_preferencias()
        combinaciones["uno"] = "ctrl+alt+c"
        with mock.patch.object(grupo_de_atajos,
                               "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir"):
            grupo.aplicar_preferencias()
        self.assertEqual(marco.registrados, {
            BASE_IDS: (MODS, ord("C")),
            BASE_IDS + 1: (MODS, ord("B")),
        })
        anunciar.assert_called_once_with(TEXTO_ACTIVOS)

    def test_desactivar_desde_preferencias_suelta_y_anuncia(self):
        marco = MarcoFalso({"prueba_atajos": True})
        with _callafter_inmediato():
            grupo = _grupo(marco)
        self.assertEqual(len(marco.registrados), 2)
        marco._config["prueba_atajos"] = False
        with mock.patch.object(grupo_de_atajos,
                               "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir") as reproducir:
            grupo.aplicar_preferencias()
        self.assertEqual(marco.registrados, {})
        anunciar.assert_called_once_with(
            TEXTO_SOLO.format(app=config.APP_NAME))
        reproducir.assert_not_called()

    def test_combinacion_ocupada_avisa_una_vez(self):
        marco = MarcoFalso({"prueba_atajos": True},
                           fallan={ord("A"), ord("B")})
        with _callafter_inmediato(), \
                mock.patch.object(grupo_de_atajos,
                                  "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir") as reproducir:
            _grupo(marco)
        self.assertEqual(anunciar.call_count, 1)
        texto = anunciar.call_args.args[0]
        self.assertIn(atajo_legible("ctrl+alt+a"), texto)
        self.assertIn(atajo_legible("ctrl+alt+b"), texto)
        self.assertIn("otra aplicación", texto)
        reproducir.assert_called_once_with("atajos_ocupados")

    def test_textos_de_la_ventana_saca_los_guardados(self):
        ventana = types.SimpleNamespace(_atajos={
            "uno": types.SimpleNamespace(texto="ctrl+alt+a"),
            "dos": "ctrl+alt+b",
            "tres": types.SimpleNamespace(texto=""),
        })
        self.assertEqual(
            grupo_de_atajos.textos_de_la_ventana(
                ventana, ("uno", "dos", "tres", "cuatro")),
            {"uno": "ctrl+alt+a", "dos": "ctrl+alt+b"})

    def test_camara_con_la_opcion_apagada_no_registra_al_arrancar(self):
        marco = MarcoFalso({"camara_atajos_globales": False})
        marco._atajos = {
            "anunciar_encuadre":
                types.SimpleNamespace(texto="ctrl+f3"),
            "avisos_encuadre":
                types.SimpleNamespace(texto="ctrl+shift+f3"),
            "camara_visible":
                types.SimpleNamespace(texto="alt+f3"),
        }
        with _callafter_inmediato(), \
                mock.patch.object(grupo_de_atajos, "anunciar"), \
                mock.patch.object(grupo_de_atajos._snd, "reproducir"):
            atajos = camara_atajos.CamaraAtajos(marco)
        self.assertEqual(marco.registrados, {})
        self.assertFalse(atajos._globales.activos)


if __name__ == "__main__":
    unittest.main()
