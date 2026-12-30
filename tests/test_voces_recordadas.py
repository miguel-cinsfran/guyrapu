# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la memoria de voces de los motores de Windows."""

import ast
import unittest
from pathlib import Path

from guyrapu.voice import voces_recordadas

_RAIZ = {
    "sapi": r"Microsoft\Speech",
    "onecore": r"Microsoft\Speech_OneCore",
}
_HIVES = (("HKLM", "SOFTWARE"), ("HKCU", "Software"))


class _RegistroFalso:
    """Registro en memoria con las tres lecturas que usa el módulo."""

    def __init__(self):
        self.claves = {}
        self.errores = {}

    def poner(self, hive, ruta, subclaves=(), valores=(), tiempo=1):
        self.claves[(hive, ruta.casefold())] = {
            "subclaves": list(subclaves),
            "valores": list(valores),
            "tiempo": tiempo,
        }

    def quitar(self, hive, ruta):
        self.claves.pop((hive, ruta.casefold()), None)

    def error(self, hive, ruta, exc):
        self.errores[(hive, ruta.casefold())] = exc

    def _leer(self, hive, ruta):
        clave = (hive, ruta.casefold())
        if clave in self.errores:
            raise self.errores[clave]
        try:
            return self.claves[clave]
        except KeyError as exc:
            raise FileNotFoundError(ruta) from exc

    def subclaves(self, hive, ruta):
        return list(self._leer(hive, ruta)["subclaves"])

    def tiempo(self, hive, ruta):
        return self._leer(hive, ruta)["tiempo"]

    def valores(self, hive, ruta):
        return list(self._leer(hive, ruta)["valores"])


def _poner_instalacion(registro, motor="sapi", voces=("Voz A", "Voz B"),
                       predeterminada="Voz A", tiempo=10):
    raiz = _RAIZ[motor]
    for hive, prefijo in _HIVES:
        base = f"{prefijo}\\{raiz}\\Voices"
        registro.poner(hive, base, valores=())
        registro.poner(hive, base + "\\Tokens", subclaves=voces,
                       tiempo=tiempo)
        for indice, voz in enumerate(voces):
            registro.poner(hive, base + "\\Tokens\\" + voz,
                           tiempo=tiempo + indice)
    if predeterminada is not None:
        base = f"Software\\{raiz}\\Voices"
        registro.poner("HKCU", base, valores=[
            ("DefaultTokenId", predeterminada, 1)])


class TestVocesRecordadas(unittest.TestCase):

    def setUp(self):
        with voces_recordadas._candado:
            voces_recordadas._memoria.clear()
        self.registro = _RegistroFalso()
        _poner_instalacion(self.registro)
        self.respuesta = ["Voz B", "Voz A"]
        self.llamadas = 0

    def _preguntar(self):
        def preguntar():
            self.llamadas += 1
            return list(self.respuesta)
        return preguntar

    def test_dos_llamadas_sin_cambio_preguntan_una_vez(self):
        for motor in ("sapi", "onecore"):
            with self.subTest(motor=motor):
                with voces_recordadas._candado:
                    voces_recordadas._memoria.clear()
                self.llamadas = 0
                _poner_instalacion(self.registro, motor=motor)
                primera = voces_recordadas.listar(
                    motor, self._preguntar(), self.registro)
                segunda = voces_recordadas.listar(
                    motor, self._preguntar(), self.registro)
                self.assertEqual(primera, ["Voz B", "Voz A"])
                self.assertEqual(segunda, ["Voz B", "Voz A"])
                self.assertEqual(self.llamadas, 1)

    def test_recuerda_por_motor(self):
        _poner_instalacion(self.registro, motor="onecore")
        self.assertEqual(
            voces_recordadas.listar("sapi", self._preguntar(), self.registro),
            self.respuesta)
        self.assertEqual(self.llamadas, 1)
        self.assertEqual(
            voces_recordadas.listar("onecore", self._preguntar(),
                                    self.registro),
            self.respuesta)
        self.assertEqual(self.llamadas, 2)
        voces_recordadas.listar("sapi", self._preguntar(), self.registro)
        voces_recordadas.listar("onecore", self._preguntar(), self.registro)
        self.assertEqual(self.llamadas, 2)

    def test_voz_nueva_cambia_la_lista(self):
        voces_recordadas.listar("sapi", self._preguntar(), self.registro)
        _poner_instalacion(self.registro, voces=("Voz A", "Voz B", "Voz C"),
                           tiempo=20)
        self.respuesta = ["Voz A", "Voz B", "Voz C"]
        nueva = voces_recordadas.listar(
            "sapi", self._preguntar(), self.registro)
        self.assertEqual(nueva, ["Voz A", "Voz B", "Voz C"])
        self.assertEqual(self.llamadas, 2)

    def test_voz_eliminada_cambia_la_lista(self):
        voces_recordadas.listar("sapi", self._preguntar(), self.registro)
        _poner_instalacion(self.registro, voces=("Voz A",), tiempo=20)
        self.respuesta = ["Voz A"]
        nueva = voces_recordadas.listar(
            "sapi", self._preguntar(), self.registro)
        self.assertEqual(nueva, ["Voz A"])
        self.assertEqual(self.llamadas, 2)

    def test_predeterminada_distinta_pregunta_de_nuevo(self):
        voces_recordadas.listar("sapi", self._preguntar(), self.registro)
        base = "Software\\Microsoft\\Speech\\Voices"
        self.registro.poner("HKCU", base, valores=[
            ("DefaultTokenId", "Voz B", 1)])
        voces_recordadas.listar("sapi", self._preguntar(), self.registro)
        self.assertEqual(self.llamadas, 2)

    def test_enumerador_presente_pregunta_siempre(self):
        for hive, prefijo in _HIVES:
            with self.subTest(hive=hive):
                with voces_recordadas._candado:
                    voces_recordadas._memoria.clear()
                registro = _RegistroFalso()
                _poner_instalacion(registro)
                base = f"{prefijo}\\Microsoft\\Speech\\Voices"
                registro.poner(hive, base + "\\TokenEnums",
                               subclaves=["VocesNaturales"])
                self.llamadas = 0
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                self.assertEqual(self.llamadas, 2)

    def test_clave_ausente_no_impide_recordar(self):
        for quitar in ("default", "tokens"):
            with self.subTest(quitar=quitar):
                with voces_recordadas._candado:
                    voces_recordadas._memoria.clear()
                registro = _RegistroFalso()
                _poner_instalacion(registro)
                if quitar == "default":
                    registro.quitar("HKCU", "Software\\Microsoft\\Speech\\Voices")
                else:
                    registro.quitar("HKLM", "SOFTWARE\\Microsoft\\Speech\\Voices\\Tokens")
                self.llamadas = 0
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                self.assertEqual(self.llamadas, 1)

    def test_error_de_permiso_no_se_recuerda(self):
        rutas = (
            ("HKLM", "SOFTWARE\\Microsoft\\Speech\\Voices"),
            ("HKLM", "SOFTWARE\\Microsoft\\Speech\\Voices\\Tokens"),
            ("HKLM", "SOFTWARE\\Microsoft\\Speech\\Voices\\TokenEnums"),
        )
        for hive, ruta in rutas:
            with self.subTest(ruta=ruta):
                with voces_recordadas._candado:
                    voces_recordadas._memoria.clear()
                registro = _RegistroFalso()
                _poner_instalacion(registro)
                registro.error(hive, ruta, PermissionError(ruta))
                self.llamadas = 0
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                self.assertEqual(self.llamadas, 2)
                registro.errores.clear()
                _poner_instalacion(registro)
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                self.assertEqual(self.llamadas, 3)
                voces_recordadas.listar("sapi", self._preguntar(), registro)
                self.assertEqual(self.llamadas, 3)

    def test_lista_vacia_no_se_recuerda(self):
        self.respuesta = []
        self.assertEqual(
            voces_recordadas.listar("sapi", self._preguntar(), self.registro),
            [])
        self.assertEqual(self.llamadas, 1)
        self.respuesta = ["Voz B", "Voz A"]
        self.assertEqual(
            voces_recordadas.listar("sapi", self._preguntar(), self.registro),
            ["Voz B", "Voz A"])
        self.assertEqual(self.llamadas, 2)
        voces_recordadas.listar("sapi", self._preguntar(), self.registro)
        self.assertEqual(self.llamadas, 2)

    def test_fallo_de_preguntar_no_se_recuerda(self):
        def falla():
            self.llamadas += 1
            raise RuntimeError("falla de prueba")

        with self.assertRaises(RuntimeError):
            voces_recordadas.listar("sapi", falla, self.registro)
        self.assertEqual(self.llamadas, 1)
        self.assertEqual(
            voces_recordadas.listar("sapi", self._preguntar(), self.registro),
            ["Voz B", "Voz A"])
        self.assertEqual(self.llamadas, 2)
        voces_recordadas.listar("sapi", self._preguntar(), self.registro)
        self.assertEqual(self.llamadas, 2)

    def test_cambiar_la_devuelta_no_altera_la_recordada(self):
        primera = voces_recordadas.listar(
            "sapi", self._preguntar(), self.registro)
        primera.append("Intrusa")
        segunda = voces_recordadas.listar(
            "sapi", self._preguntar(), self.registro)
        self.assertEqual(segunda, ["Voz B", "Voz A"])
        self.assertEqual(self.llamadas, 1)

    def test_huellas_reales_seguidas_iguales(self):
        for motor in ("sapi", "onecore"):
            with self.subTest(motor=motor):
                primera = voces_recordadas.huella(motor)
                segunda = voces_recordadas.huella(motor)
                if primera is None:
                    self.skipTest(f"{motor} no tiene huella en esta máquina")
                self.assertEqual(primera, segunda)

    def test_winreg_se_importa_al_usarse(self):
        ruta = Path(voces_recordadas.__file__)
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        for nodo in arbol.body:
            if isinstance(nodo, ast.Import):
                for alias in nodo.names:
                    self.assertNotEqual(alias.name, "winreg")
            if isinstance(nodo, ast.ImportFrom):
                self.assertNotEqual(nodo.module, "winreg")


if __name__ == "__main__":
    unittest.main()
