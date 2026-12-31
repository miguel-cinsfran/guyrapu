# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Resolver y usar la voz de una fila de Administrar voces.

Pruebas de lógica: no abren ventanas.
"""

import configparser
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import config, voces_disponibles
from guyrapu.core.lista_voces import FilaVoz
from guyrapu.ui import abrir_ventanas, gui_aplicar_preferencias, usar_voz
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas


def _paquete(proveedor="piper", nombre="Piper Ana", voces=("Ana",),
             identificador="piper-ana"):
    return {
        "id": identificador, "tipo": "voz", "proveedor": proveedor,
        "nombre": nombre, "idioma": "es-ES", "version": 1,
        "guyrapu_minima": "0.0.1", "licencia": "CC BY 4.0",
        "licencia_url": "https://ejemplo.test/licencia",
        "origen": "prueba",
        "voces": [{"nombre": voz, "idioma": "es-ES"} for voz in voces],
        "archivos": [{"url": "https://ejemplo.test/voz.bin", "bytes": 10,
                      "sha256": "a" * 64, "ruta": "voz.bin"}],
    }


def _entrada(paquete=None, instalado=True):
    paquete = paquete or _paquete()
    fichas = [dict(paquete, instalado="2026-11-14T12:00:00-03:00")] \
        if instalado else []
    return voces_disponibles.reunir([paquete], fichas)[0]


def _fila(paquete=None, instalado=True, indice=0):
    return FilaVoz("", _entrada(paquete, instalado), indice)


class TestResolver(unittest.TestCase):

    def setUp(self):
        self.parche = mock.patch.object(motores, "listar_voces")
        self.listar = self.parche.start()
        self.addCleanup(self.parche.stop)
        self.parche_motivo = mock.patch.object(
            motores, "motivo_no_disponible", return_value="")
        self.motivo = self.parche_motivo.start()
        self.addCleanup(self.parche_motivo.stop)

    def test_resuelve_el_nombre_que_da_el_motor(self):
        self.listar.return_value = ["Ana, español (España)"]
        fila = _fila()
        self.assertEqual(
            usar_voz.resolver(fila.paquete, fila.indice),
            ("piper", "Ana, español (España)", ""))

    def test_la_voz_natural_usa_el_motor_sapi(self):
        paquete = _paquete("naturales", "Dalia", ("Dalia",), "natural.dalia")
        self.listar.side_effect = lambda motor: (
            ["Dalia, femenina, español (México)"]
            if motor == "sapi" else [])
        fila = FilaVoz("", _entrada(paquete), 0)
        self.assertEqual(
            usar_voz.resolver(fila.paquete, fila.indice),
            ("sapi", "Dalia, femenina, español (México)", ""))
        self.listar.assert_called_once_with("sapi")

    def test_sin_instalar_dice_el_nombre_del_paquete(self):
        fila = _fila(instalado=False)
        self.assertEqual(
            usar_voz.resolver(fila.paquete, fila.indice),
            ("", "", "Piper Ana no está instalado."))
        self.listar.assert_not_called()

    def test_instalada_sin_la_voz_en_el_motor_lo_dice(self):
        self.listar.return_value = ["Otra voz, español (España)"]
        fila = _fila()
        self.assertEqual(
            usar_voz.resolver(fila.paquete, fila.indice),
            ("", "", "No se encontró Ana entre las voces del motor."))

    def test_motor_que_no_sirve_da_su_motivo_y_no_lista(self):
        self.motivo.side_effect = lambda motor: (
            "El procesador de este equipo no admite las voces de Phonon."
            if motor == "phonon" else "")
        fila = _fila(_paquete("phonon", "Phonon español", ("Noa",), "phonon-es"))
        self.assertEqual(
            usar_voz.resolver(fila.paquete, fila.indice),
            ("", "", "El procesador de este equipo no admite las voces de "
                     "Phonon."))
        self.listar.assert_not_called()


class TestObjetivoEspera(unittest.TestCase):

    def setUp(self):
        self.motivo = mock.patch.object(
            motores, "motivo_no_disponible", return_value="").start()
        self.addCleanup(mock.patch.stopall)

    def test_un_paquete_instalado_ofrece_su_voz_elegida(self):
        paquete = _paquete("phonon", "Phonon español", ("Noa", "Marc"),
                           "phonon-es")
        fila = FilaVoz("", _entrada(paquete), 1)
        self.assertEqual(
            usar_voz.objetivo_espera([_entrada(paquete)], "instalar", fila),
            ("phonon-es", 1))

    def test_dos_paquetes_actualizar_o_motor_que_no_sirve_no_ofrecen(self):
        paquete = _entrada()
        fila = FilaVoz("", paquete, 0)
        self.assertIsNone(
            usar_voz.objetivo_espera([paquete, paquete], "instalar", fila))
        self.assertIsNone(
            usar_voz.objetivo_espera([paquete], "actualizar", fila))
        self.motivo.return_value = "No sirve."
        self.assertIsNone(usar_voz.objetivo_espera(
            [paquete], "instalar", fila))


class TestComando(unittest.TestCase):

    def setUp(self):
        self.listar = mock.patch.object(
            motores, "listar_voces",
            return_value=["Ana, español (España)"]).start()
        self.addCleanup(mock.patch.stopall)

    def _usar(self, filas, al_usar=None, texto_vacio=""):
        al_usar = al_usar or mock.Mock(return_value="Voz principal: Ana")
        with mock.patch.object(usar_voz, "anunciar") as anunciar, \
                mock.patch.object(usar_voz._snd, "reproducir") as sonar:
            resultado = usar_voz.usar(
                filas, al_usar, texto_vacio=texto_vacio)
        return resultado, al_usar, anunciar, sonar

    def test_usa_la_voz_anuncia_una_vez_y_suena_listo(self):
        resultado, al_usar, anunciar, sonar = self._usar([_fila()])
        self.assertTrue(resultado)
        al_usar.assert_called_once_with("piper", "Ana, español (España)")
        anunciar.assert_called_once_with("Voz principal: Ana")
        sonar.assert_called_once_with("listo")

    def test_varias_ninguna_o_no_instalada_no_llaman_a_al_usar(self):
        casos = (
            ([_fila(), _fila()], "", "Elige un solo elemento para esta acción."),
            ([], "Aquí aparecen las voces.", "Aquí aparecen las voces."),
            ([_fila(instalado=False)], "",
             "Piper Ana no está instalado."),
        )
        for filas, vacio, esperado in casos:
            with self.subTest(esperado=esperado):
                resultado, al_usar, anunciar, sonar = self._usar(
                    filas, texto_vacio=vacio)
                self.assertFalse(resultado)
                al_usar.assert_not_called()
                anunciar.assert_called_once_with(esperado)
                sonar.assert_called_once_with("error")


class TestGuardarDesdeElMenu(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self.frame = SimpleNamespace(
            _config={"motor": "sapi", "voz": "Voz vieja"})

    def _ini(self):
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(self.ruta / "config.ini", encoding="utf-8")
        return parser

    def test_guarda_motor_y_voz_y_aplica_una_vez(self):
        with mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios") as aplicar:
            texto = abrir_ventanas.al_usar_voz(
                self.frame, "piper", "Ana, español (España)")
        self.assertEqual(texto, "Voz principal: Ana, español (España)")
        ini = self._ini()
        self.assertEqual(ini.get("voz", "motor"), "piper")
        self.assertEqual(ini.get("voz", "voz"), "Ana, español (España)")
        self.assertEqual(self.frame._config["motor"], "piper")
        self.assertEqual(self.frame._config["voz"], "Ana, español (España)")
        aplicar.assert_called_once_with(self.frame, anunciar=False)

    def test_si_no_guarda_aplica_avisa_y_suena_error(self):
        with mock.patch.object(
                config, "guardar_opciones", return_value=False), \
                mock.patch.object(
                    gui_aplicar_preferencias, "aplicar_cambios") as aplicar, \
                mock.patch.object(
                    motores, "listar_voces",
                    return_value=["Ana, español (España)"]), \
                mock.patch.object(usar_voz, "anunciar") as anunciar, \
                mock.patch.object(usar_voz._snd, "reproducir") as sonar:
            usar_voz.usar(
                [_fila()],
                lambda motor, voz: abrir_ventanas.al_usar_voz(
                    self.frame, motor, voz))
        self.assertEqual(self.frame._config["motor"], "piper")
        self.assertEqual(self.frame._config["voz"], "Ana, español (España)")
        aplicar.assert_called_once_with(self.frame, anunciar=False)
        anunciar.assert_called_once_with(
            "Las preferencias se aplicaron, pero no se pudieron guardar en el "
            "disco. Se perderán al cerrar la aplicación.")
        sonar.assert_called_once_with("error")


if __name__ == "__main__":
    unittest.main()
