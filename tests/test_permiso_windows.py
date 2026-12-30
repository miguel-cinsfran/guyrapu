# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de si Windows bloquea la cámara o el micrófono. Sin ventanas."""

import sys
import unittest
import winreg

from guyrapu.obs import permiso_windows

CLAVE = (r"Software\Microsoft\Windows\CurrentVersion"
         r"\CapabilityAccessManager\ConsentStore")
POLITICA = r"SOFTWARE\Policies\Microsoft\Windows\AppPrivacy"

FRASE_CAMARA = (
    "Windows tiene bloqueada la cámara para las aplicaciones. Permite el "
    "acceso en Configuración de Windows, Privacidad, Cámara, y vuelve a intentarlo.")
FRASE_MICROFONO = (
    "Windows tiene bloqueado el micrófono para las aplicaciones. Permite el "
    "acceso en Configuración de Windows, Privacidad, Micrófono, y vuelve a "
    "intentarlo.")

DISPOSITIVOS = (
    ("camara", "webcam", "LetAppsAccessCamera"),
    ("microfono", "microphone", "LetAppsAccessMicrophone"),
)


def _claves(clave):
    base = CLAVE + "\\" + clave
    return (
        (winreg.HKEY_LOCAL_MACHINE, base),
        (winreg.HKEY_CURRENT_USER, base),
        (winreg.HKEY_CURRENT_USER, base + "\\NonPackaged"),
    )


def _registro(valores):
    def leer(raiz, clave, nombre):
        return valores.get((raiz, clave, nombre))
    return leer


class BloqueoTest(unittest.TestCase):
    def test_cada_clave_en_deny_por_separado_bloquea(self):
        for dispositivo, clave, _directiva in DISPOSITIVOS:
            for denegada in range(3):
                with self.subTest(dispositivo=dispositivo,
                                  clave=denegada):
                    valores = {}
                    for indice, (raiz, ruta) in enumerate(_claves(clave)):
                        valores[(raiz, ruta, "Value")] = (
                            "Deny" if indice == denegada else "Allow")
                    self.assertTrue(permiso_windows.bloqueado(
                        dispositivo, leer=_registro(valores)))

    def test_todas_en_allow_no_bloquea(self):
        for dispositivo, clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                valores = {(raiz, ruta, "Value"): "Allow"
                           for raiz, ruta in _claves(clave)}
                self.assertFalse(permiso_windows.bloqueado(
                    dispositivo, leer=_registro(valores)))

    def test_ninguna_clave_no_bloquea(self):
        for dispositivo, _clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                self.assertFalse(permiso_windows.bloqueado(
                    dispositivo, leer=_registro({})))

    def test_un_valor_desconocido_no_bloquea(self):
        for dispositivo, clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                valores = {(raiz, ruta, "Value"): "Preguntar"
                           for raiz, ruta in _claves(clave)}
                self.assertFalse(permiso_windows.bloqueado(
                    dispositivo, leer=_registro(valores)))

    def test_un_error_de_lectura_no_bloquea(self):
        def leer(raiz, clave, nombre):
            raise PermissionError("sin permiso")
        for dispositivo, _clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                self.assertFalse(permiso_windows.bloqueado(
                    dispositivo, leer=leer))

    def test_la_directiva_dos_bloquea_aunque_el_consentimiento_permita(self):
        for dispositivo, clave, directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                valores = {(raiz, ruta, "Value"): "Allow"
                           for raiz, ruta in _claves(clave)}
                valores[(winreg.HKEY_LOCAL_MACHINE, POLITICA,
                         directiva)] = 2
                self.assertTrue(permiso_windows.bloqueado(
                    dispositivo, leer=_registro(valores)))

    def test_la_directiva_con_otro_valor_no_bloquea(self):
        for dispositivo, clave, directiva in DISPOSITIVOS:
            for valor in (0, 1):
                with self.subTest(dispositivo=dispositivo, valor=valor):
                    valores = {(raiz, ruta, "Value"): "Allow"
                               for raiz, ruta in _claves(clave)}
                    valores[(winreg.HKEY_LOCAL_MACHINE, POLITICA,
                             directiva)] = valor
                    self.assertFalse(permiso_windows.bloqueado(
                        dispositivo, leer=_registro(valores)))


class FraseTest(unittest.TestCase):
    def _bloqueado(self, dispositivo, clave):
        valores = {(winreg.HKEY_CURRENT_USER,
                    CLAVE + "\\" + clave + "\\NonPackaged",
                    "Value"): "Deny"}
        return _registro(valores)

    def test_bloqueado_da_la_frase_de_su_dispositivo(self):
        for dispositivo, clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                esperada = (FRASE_CAMARA if dispositivo == "camara"
                            else FRASE_MICROFONO)
                self.assertEqual(
                    permiso_windows.frase(
                        dispositivo, leer=self._bloqueado(dispositivo, clave)),
                    esperada)

    def test_sin_bloqueo_da_vacio(self):
        for dispositivo, _clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                self.assertEqual(
                    permiso_windows.frase(
                        dispositivo, leer=_registro({})), "")

    def test_un_error_de_lectura_da_vacio(self):
        def leer(raiz, clave, nombre):
            raise OSError("sin acceso")
        for dispositivo, _clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                self.assertEqual(
                    permiso_windows.frase(dispositivo, leer=leer), "")


@unittest.skipUnless(sys.platform == "win32", "El registro solo existe en Windows")
class RegistroRealTest(unittest.TestCase):
    def test_lee_el_registro_real_y_devuelve_sin_fallar(self):
        for dispositivo, _clave, _directiva in DISPOSITIVOS:
            with self.subTest(dispositivo=dispositivo):
                self.assertIsInstance(
                    permiso_windows.bloqueado(dispositivo), bool)
                self.assertIsInstance(
                    permiso_windows.frase(dispositivo), str)


if __name__ == "__main__":
    unittest.main()
