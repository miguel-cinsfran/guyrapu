# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la instalación de las voces naturales, sin descargas reales."""

import hashlib
import io
import os
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import ejecutar_elevado
from guyrapu.core import naturales_catalogo
from guyrapu.core import naturales_registro
from guyrapu.core import naturales_windows
from guyrapu.core import red
from guyrapu.core import rutas_actualizacion

ESPACIO = 4 * 1024 ** 3
URL_VOCES = "https://dl.nvdacn.com/NVDA-Addons/TTS/NaturalVoices/"


def _sha256(datos):
    return hashlib.sha256(datos).hexdigest()


def _zip_bytes(nombre="AppxManifest.xml", contenido=b"voz"):
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w") as archivo:
        archivo.writestr(nombre, contenido)
    return salida.getvalue()


class TestCatalogo(unittest.TestCase):

    def test_adaptador_fijado(self):
        self.assertEqual(
            naturales_catalogo.ADAPTADOR.url,
            "https://github.com/gexgd0419/NaturalVoiceSAPIAdapter/"
            "releases/download/v0.2.11/"
            "NaturalVoiceSAPIAdapter_v0.2.11_x86_x64.zip")
        self.assertEqual(naturales_catalogo.ADAPTADOR.bytes, 23055994)
        self.assertEqual(
            naturales_catalogo.ADAPTADOR.sha256,
            "01a0d38e4b42750af3cbd82a120215c83bea9a5b1ae133805e0f82819c911994")

    def test_las_cuatro_voces_fijadas(self):
        voces = naturales_catalogo.VOCES
        self.assertIsInstance(voces, tuple)
        self.assertEqual(
            [(v.nombre, v.carpeta, v.idioma, v.genero) for v in voces],
            [("Dalia", "Dalia", "es-MX", "femenina"),
             ("Jorge", "Jorge", "es-MX", "masculina"),
             ("Elvira", "Elvira", "es-ES", "femenina"),
             ("Álvaro", "Alvaro", "es-ES", "masculina")])
        esperadas = (
            ("MicrosoftWindows.Voice.es-MX.Dalia.1_1.0.3.0_x64__cw5n1h2txyewy.Msix",
             21017833,
             "5dead59a77b1446be75d88777e3288d8e785da3644971ebe76cb665a0de14ea1"),
            ("MicrosoftWindows.Voice.es-MX.Jorge.1_1.0.2.0_x64__cw5n1h2txyewy.Msix",
             21027412,
             "7b71e37acaf8be086e75c54c7f8aabb4f09d260b1ce4cd1421f465d1c9cfc76f"),
            ("MicrosoftWindows.Voice.es-ES.Elvira.1_1.0.3.0_x64__cw5n1h2txyewy.Msix",
             21376937,
             "b8ce6c52e83b7a031efa94b04a3056627097cdf7f7991b1d3a3dca1eb81e09fa"),
            ("MicrosoftWindows.Voice.es-ES.Alvaro.1_1.0.3.0_x64__cw5n1h2txyewy.Msix",
             21383248,
             "51fe4a9c5437423cbb37e5b9d245a0afb99d3d62697851fc176d88453fa5aa9f"),
        )
        for voz, (archivo, bytes_, sha) in zip(voces, esperadas):
            with self.subTest(voz=voz.nombre):
                self.assertEqual(voz.url, URL_VOCES + archivo)
                self.assertEqual(voz.bytes, bytes_)
                self.assertEqual(voz.sha256, sha)
        with self.assertRaises(AttributeError):
            naturales_catalogo.ADAPTADOR.url = "otra"


class BaseNaturales(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.programa = self.raiz / "Program Files" / "Guyrapu voces naturales"
        self.datos_programdata = self.raiz / "ProgramData"
        self.datos_programdata.mkdir()
        self.voces_raiz = (self.datos_programdata / "Guyrapu"
                           / "voces-naturales")
        self.adaptador_datos = b"adaptador de prueba 1446"
        self.adaptador = naturales_catalogo.Paquete(
            "https://ejemplo.com/NaturalVoiceSAPIAdapter.zip",
            len(self.adaptador_datos),
            _sha256(self.adaptador_datos))
        self.dalia_zip = _zip_bytes(contenido=b"Dalia")
        self.jorge_zip = _zip_bytes(contenido=b"Jorge")
        self.elvira_zip = _zip_bytes(contenido=b"Elvira")
        self.alvaro_zip = _zip_bytes(contenido=b"Alvaro")

        def voz(nombre, carpeta, idioma, genero, datos):
            return naturales_catalogo.Voz(
                nombre, carpeta, idioma, genero,
                f"https://ejemplo.com/{carpeta}.msix",
                len(datos), _sha256(datos))

        self.dalia = voz("Dalia", "Dalia", "es-MX", "femenina",
                         self.dalia_zip)
        self.jorge = voz("Jorge", "Jorge", "es-MX", "masculina",
                         self.jorge_zip)
        self.elvira = voz("Elvira", "Elvira", "es-ES", "femenina",
                          self.elvira_zip)
        self.alvaro = voz("Álvaro", "Alvaro", "es-ES", "masculina",
                          self.alvaro_zip)
        self.voces = (self.dalia, self.jorge, self.elvira, self.alvaro)
        self._descargar_por_url = {
            self.adaptador.url: self.adaptador_datos,
            self.dalia.url: self.dalia_zip,
            self.jorge.url: self.jorge_zip,
            self.elvira.url: self.elvira_zip,
            self.alvaro.url: self.alvaro_zip,
        }
        self._parchear(rutas_actualizacion, "carpeta_programa_voces_naturales",
                       lambda: self.programa)
        self._parchear(rutas_actualizacion, "carpeta_voces_naturales",
                       lambda: self.voces_raiz)
        self._parchear(naturales_catalogo, "ADAPTADOR", self.adaptador)
        self._parchear(naturales_catalogo, "VOCES", self.voces)
        self.espacio = mock.Mock(
            return_value=SimpleNamespace(free=ESPACIO))
        self._parchear(shutil, "disk_usage", self.espacio)
        self.descargar = mock.Mock(side_effect=self._descargar)
        self._parchear(red, "descargar_archivo", self.descargar)
        self.ejecutar = mock.Mock(return_value=0)
        self._parchear(ejecutar_elevado, "ejecutar", self.ejecutar)
        self.registrado = mock.Mock(return_value=None)
        self._parchear(naturales_registro, "adaptador_registrado",
                       self.registrado)
        self.escribir = mock.Mock()
        self._parchear(naturales_registro, "escribir", self.escribir)
        self.borrar = mock.Mock()
        self._parchear(naturales_registro, "borrar", self.borrar)
        self.permiso = mock.Mock()

    def _parchear(self, objeto, nombre, valor):
        p = mock.patch.object(objeto, nombre, valor)
        p.start()
        self.addCleanup(p.stop)

    def _descargar(self, url, destino, aviso=None, cancelar=None):
        datos = self._descargar_por_url[url]
        if isinstance(datos, Exception):
            raise datos
        Path(destino).write_bytes(datos)

    def _crear_voz(self, voz):
        carpeta = self.voces_raiz / voz.carpeta
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "AppxManifest.xml").write_bytes(b"instalada")
        return carpeta

    def _sin_carpetas(self):
        self.assertFalse(self.voces_raiz.exists())
        self.assertFalse((self.datos_programdata / "Guyrapu").exists())
        self.assertFalse(self.programa.exists())


class TestInstalar(BaseNaturales):

    def test_instala_adaptador_y_voces_con_un_solo_permiso(self):
        orden = []

        def al_pedir():
            orden.append("permiso")

        def ejecutar(ruta, argumentos, espera):
            orden.append("ejecutar")
            return 0

        self.permiso.side_effect = al_pedir
        self.ejecutar.side_effect = ejecutar
        resultado = naturales_windows.instalar(
            [self.dalia, self.alvaro], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.INSTALADO)
        self.assertEqual(orden, ["permiso", "ejecutar"])
        self.assertEqual(
            [c.args[0] for c in self.descargar.call_args_list],
            [self.adaptador.url, self.dalia.url, self.alvaro.url])
        self.assertEqual(self.permiso.call_count, 1)
        self.assertEqual(self.ejecutar.call_count, 1)
        for voz, contenido in ((self.dalia, b"Dalia"),
                               (self.alvaro, b"Alvaro")):
            with self.subTest(voz=voz.carpeta):
                self.assertEqual(
                    (self.voces_raiz / voz.carpeta
                     / "AppxManifest.xml").read_bytes(), contenido)
        self.assertFalse((self.voces_raiz / "Jorge").exists())
        self.escribir.assert_called_once_with(self.voces_raiz)
        self.assertFalse(
            any(self.voces_raiz.glob(".paso-*")), list(self.voces_raiz.iterdir()))

    def test_orden_elevada_usa_rutas_absolutas_de_systemroot(self):
        naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)
        ejecutable, argumentos, _espera = self.ejecutar.call_args.args
        raiz_windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        self.assertEqual(Path(ejecutable), raiz_windows / "System32" / "cmd.exe")
        self.assertTrue(argumentos.startswith('/d /s /c "'))
        self.assertIn(str(raiz_windows / "System32" / "tar.exe"), argumentos)
        self.assertIn(str(raiz_windows / "System32" / "regsvr32.exe"),
                      argumentos)
        self.assertIn(str(raiz_windows / "SysWOW64" / "regsvr32.exe"),
                      argumentos)
        self.assertIn(str(self.programa), argumentos)
        self.assertIn(str(self.programa / "x64"
                          / "NaturalVoiceSAPIAdapter.dll"), argumentos)
        self.assertIn(str(self.programa / "x86"
                          / "NaturalVoiceSAPIAdapter.dll"), argumentos)
        self.assertIn('mkdir "', argumentos)

    def test_orden_elevada_deshace_todo_si_falla_despues_de_mkdir(self):
        naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)
        _ejecutable, argumentos, _espera = self.ejecutar.call_args.args
        raiz_windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        reg64 = raiz_windows / "System32" / "regsvr32.exe"
        reg32 = raiz_windows / "SysWOW64" / "regsvr32.exe"
        dll64 = self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll"
        dll32 = self.programa / "x86" / "NaturalVoiceSAPIAdapter.dll"
        deshacer = (
            f'|| ("{reg64}" /s /u "{dll64}" & '
            f'"{reg32}" /s /u "{dll32}" & '
            f'rmdir /s /q "{self.programa}" & exit 1)')
        self.assertIn(deshacer, argumentos)

    def test_rechaza_caracteres_que_cmd_interpreta(self):
        for caracter in '&|<>^%"':
            with self.subTest(caracter=caracter):
                self.permiso.reset_mock()
                self.ejecutar.reset_mock()
                self.descargar.reset_mock()
                with mock.patch.object(
                        rutas_actualizacion,
                        "carpeta_programa_voces_naturales",
                        return_value=self.raiz / f"Program{caracter}Files"):
                    resultado = naturales_windows.instalar(
                        [self.dalia], al_pedir_permiso=self.permiso)
                self.assertFalse(resultado.correcta)
                self.assertEqual(resultado.motivo, naturales_windows.FALLO)
                self.permiso.assert_not_called()
                self.ejecutar.assert_not_called()
                self._sin_carpetas()

    def test_suma_voz_si_el_adaptador_ya_esta_no_pide_permiso(self):
        self.registrado.return_value = (
            self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll")
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.INSTALADO)
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self.assertEqual(
            [c.args[0] for c in self.descargar.call_args_list],
            [self.dalia.url])
        self.assertTrue(
            (self.voces_raiz / "Dalia" / "AppxManifest.xml").is_file())
        self.escribir.assert_called_once_with(self.voces_raiz)

    def test_voz_ya_instalada_no_baja_nada(self):
        self.registrado.return_value = (
            self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll")
        self._crear_voz(self.dalia)
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.YA_ESTABA)
        self.descargar.assert_not_called()
        self.ejecutar.assert_not_called()
        self.permiso.assert_not_called()

    def test_un_byte_cambiado_en_una_voz_no_pide_permiso_ni_deja_carpeta(self):
        original = self.dalia_zip
        self._descargar_por_url[self.dalia.url] = (
            bytes([original[0] ^ 1]) + original[1:])
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.NO_COINCIDE)
        self.assertIn("suma", resultado.frase.lower())
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self.escribir.assert_not_called()
        self._sin_carpetas()

    def test_tamano_distinto_no_pide_permiso_ni_deja_carpeta(self):
        self._descargar_por_url[self.dalia.url] = self.dalia_zip[:-1]
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.NO_COINCIDE)
        self.assertIn("tamaño", resultado.frase.lower())
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self._sin_carpetas()

    def test_permiso_rechazado_lo_dice_y_no_deja_nada(self):
        self.ejecutar.side_effect = ejecutar_elevado.PermisoRechazado("no")
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.SIN_PERMISO)
        self.assertIn("permisos", resultado.frase.lower())
        self.permiso.assert_called_once_with()
        self.escribir.assert_not_called()
        self._sin_carpetas()

    def test_cancelado_lo_dice_y_no_deja_nada(self):
        def descargar(url, destino, aviso=None, cancelar=None):
            Path(destino).write_bytes(b"parcial")
            raise red.DescargaCancelada

        self.descargar.side_effect = descargar
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.CANCELADO)
        self.assertIn("cancelada", resultado.frase.lower())
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self._sin_carpetas()

    def test_sin_conexion_lo_dice_y_no_deja_nada(self):
        def descargar(url, destino, aviso=None, cancelar=None):
            Path(destino).write_bytes(b"parcial")
            raise OSError("sin red")

        self.descargar.side_effect = descargar
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.SIN_CONEXION)
        self.assertIn("conexión", resultado.frase.lower())
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self._sin_carpetas()

    def test_sin_espacio_no_descarga_ni_deja_carpeta(self):
        self.espacio.return_value = SimpleNamespace(free=0)
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.SIN_ESPACIO)
        self.assertIn("espacio", resultado.frase.lower())
        self.descargar.assert_not_called()
        self.ejecutar.assert_not_called()
        self._sin_carpetas()

    def test_zip_con_entrada_fuera_de_carpeta_se_rechaza(self):
        datos = _zip_bytes("../fuera.txt", b"malo")
        voz_mala = self.dalia._replace(bytes=len(datos), sha256=_sha256(datos))
        self._descargar_por_url[voz_mala.url] = datos
        with mock.patch.object(naturales_catalogo, "VOCES", (voz_mala,)):
            resultado = naturales_windows.instalar(
                [voz_mala], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.FALLO)
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self.assertFalse((self.raiz / "fuera.txt").exists())
        self._sin_carpetas()

    def test_el_zip_del_adaptador_se_comprueba_retenido_y_sigue_retenido(self):
        original = naturales_windows._comprobar_archivo
        vistos = []

        def ejecutar(ruta, argumentos, espera):
            ruta_zip = next(
                Path(c.args[1]) for c in self.descargar.call_args_list
                if c.args[0] == self.adaptador.url)
            with self.assertRaises(PermissionError):
                with ruta_zip.open("ab"):
                    pass
            return 0

        self.ejecutar.side_effect = ejecutar

        def comprobar(archivo, paquete):
            if paquete.url == self.adaptador.url:
                ruta_zip = next(
                    Path(c.args[1]) for c in self.descargar.call_args_list
                    if c.args[0] == self.adaptador.url)
                try:
                    with ruta_zip.open("ab"):
                        vistos.append("libre")
                except PermissionError:
                    vistos.append("retenido")
            return original(archivo, paquete)

        with mock.patch.object(
                naturales_windows, "_comprobar_archivo", side_effect=comprobar):
            resultado = naturales_windows.instalar(
                [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(vistos, ["retenido"])

    def test_instalar_si_falla_con_carpeta_previa_dice_en_uso(self):
        self.programa.mkdir(parents=True)
        self.ejecutar.return_value = 1
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.EN_USO)
        self.assertEqual(
            resultado.frase,
            "El adaptador de las voces naturales está en uso. Reinicia el "
            "equipo y vuelve a intentarlo.")
        self.escribir.assert_not_called()
        self.assertFalse((self.voces_raiz / "Dalia").exists())

    def test_instalar_si_falla_sin_carpeta_previa_no_dice_en_uso(self):
        self.ejecutar.return_value = 1
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.FALLO)
        self.assertIn("error", resultado.frase.lower())
        self.assertNotEqual(resultado.motivo, naturales_windows.EN_USO)

    def test_adaptador_instalado_por_la_persona_no_se_toca(self):
        self.registrado.return_value = (
            self.raiz / "Program Files" / "Otro" / "x64"
            / "NaturalVoiceSAPIAdapter.dll")
        resultado = naturales_windows.instalar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.ADAPTADOR_AJENO)
        self.assertIn("adaptador", resultado.frase.lower())
        self.descargar.assert_not_called()
        self.ejecutar.assert_not_called()
        self.permiso.assert_not_called()
        self.escribir.assert_not_called()
        self._sin_carpetas()


class TestQuitar(BaseNaturales):

    def test_quitar_voz_sin_ser_ultima_no_pide_permiso(self):
        carpeta_dalia = self._crear_voz(self.dalia)
        carpeta_alvaro = self._crear_voz(self.alvaro)
        self.registrado.return_value = (
            self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll")
        resultado = naturales_windows.quitar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.ELIMINADO)
        self.assertFalse(carpeta_dalia.exists())
        self.assertTrue(carpeta_alvaro.is_dir())
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self.borrar.assert_not_called()

    def test_quitar_ultima_quita_adaptador_con_permiso_y_configuracion(self):
        self._crear_voz(self.dalia)
        self.programa.mkdir(parents=True)
        self.registrado.return_value = (
            self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll")
        resultado = naturales_windows.quitar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.ELIMINADO)
        self.permiso.assert_called_once_with()
        self.ejecutar.assert_called_once()
        ejecutable, argumentos, _espera = self.ejecutar.call_args.args
        raiz_windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        self.assertEqual(Path(ejecutable), raiz_windows / "System32" / "cmd.exe")
        self.assertEqual(argumentos.count("/s /u"), 2)
        self.assertIn("NaturalVoiceSAPIAdapter.dll", argumentos)
        self.assertIn("rmdir /s /q", argumentos)
        self.assertFalse((self.voces_raiz / "Dalia").exists())
        self.borrar.assert_called_once_with()

    def test_quitar_ultima_sin_permiso_no_queda_a_medias(self):
        carpeta = self._crear_voz(self.dalia)
        self.programa.mkdir(parents=True)
        self.registrado.return_value = (
            self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll")
        self.ejecutar.side_effect = ejecutar_elevado.PermisoRechazado("no")
        resultado = naturales_windows.quitar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertFalse(resultado.correcta)
        self.assertEqual(resultado.motivo, naturales_windows.SIN_PERMISO)
        self.assertTrue(carpeta.is_dir())
        self.borrar.assert_not_called()

    def test_quitar_ultima_con_carpeta_en_uso_informa_archivos_de_programa(self):
        self._crear_voz(self.dalia)
        self.programa.mkdir(parents=True)
        self.registrado.return_value = (
            self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll")

        def ejecutar(ruta, argumentos, espera):
            return 1

        self.ejecutar.side_effect = ejecutar
        resultado = naturales_windows.quitar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.ELIMINADO)
        self.assertEqual(
            resultado.frase,
            "Las voces naturales se eliminaron. Una parte del adaptador está "
            "en uso y sigue en la carpeta de la aplicación, «Guyrapu voces "
            "naturales».")
        self.borrar.assert_called_once_with()

    def test_quitar_ultima_con_adaptador_ajeno_no_toca_adaptador_ni_config(self):
        self._crear_voz(self.dalia)
        self.registrado.return_value = (
            self.raiz / "Program Files" / "Otro" / "x64"
            / "NaturalVoiceSAPIAdapter.dll")
        resultado = naturales_windows.quitar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.ELIMINADO)
        self.assertFalse((self.voces_raiz / "Dalia").exists())
        self.permiso.assert_not_called()
        self.ejecutar.assert_not_called()
        self.borrar.assert_not_called()

    def test_quitar_voz_no_instalada_no_hace_nada(self):
        resultado = naturales_windows.quitar(
            [self.dalia], al_pedir_permiso=self.permiso)

        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, naturales_windows.NO_ESTABA)
        self.ejecutar.assert_not_called()
        self.borrar.assert_not_called()


class TestListar(BaseNaturales):

    def test_listar_sin_red_ni_permisos(self):
        self.assertEqual(naturales_windows.listar(), [])
        self._crear_voz(self.elvira)
        self._crear_voz(self.dalia)
        resultado = naturales_windows.listar()

        self.assertEqual(resultado, [self.dalia, self.elvira])
        self.descargar.assert_not_called()
        self.ejecutar.assert_not_called()
        self.registrado.assert_not_called()


if __name__ == "__main__":
    unittest.main()
