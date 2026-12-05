# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del complemento del fondo: estado, instalación y eliminación.

Nunca escriben en las carpetas reales de OBS: siempre reciben una carpeta
base temporal y un zip armado acá, con la descarga reemplazada por un doble.
"""

import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from guyrapu.core import red
from guyrapu.obs import complemento_fondo
from guyrapu.obs.complemento_fondo import Version

CON_RED = os.environ.get("GUYRAPU_PRUEBAS_CON_RED") == "1"

PREFIJO = "obs-studio/plugins/obs-backgroundremoval/"
DLL = PREFIJO + "bin/64bit/obs-backgroundremoval.dll"
LOGO = PREFIJO + "data/logo.png"
RAIZ_INSTALL = "INSTALL.html"
NOMBRE_DLL = "obs-backgroundremoval.dll"


def _zip(datos=None, extra=()) -> bytes:
    contenido = datos if datos is not None else {
        DLL: b"dll del complemento",
        LOGO: b"logo",
        RAIZ_INSTALL: b"<html></html>",
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archivo:
        for nombre, valor in contenido.items():
            archivo.writestr(nombre, valor)
        for nombre in extra:
            archivo.writestr(nombre, b"fuera")
    return buffer.getvalue()


def _version(datos, url="https://ejemplo.com/complemento.zip"):
    return Version("2.0.0-beta.0", url, len(datos),
                   hashlib.sha256(datos).hexdigest())


class BaseComplemento(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.base = self.raiz / "programdata" / "obs-studio" / "plugins"
        self.base_vieja = (self.raiz / "programfiles" / "obs-studio"
                           / "obs-plugins" / "64bit")

    def _destino(self):
        return self.base / "obs-backgroundremoval"

    def _instalar_con_doble(self, datos, version=None, cancelar=False,
                            error=None, base=None, base_vieja=None):
        def doble(url, destino, aviso=None, cancelar=None):
            if error is not None:
                raise error
            if cancelar_flag:
                raise red.DescargaCancelada
            Path(destino).write_bytes(datos)
        cancelar_flag = cancelar
        version = version or _version(datos)
        with mock.patch.object(complemento_fondo, "VERSION", version), \
                mock.patch.object(complemento_fondo.red, "descargar_archivo",
                                  doble):
            return complemento_fondo.instalar(
                base=base or self.base,
                base_vieja=base_vieja or self.base_vieja)

    def _propio(self, version="2.0.0-beta.0"):
        destino = self._destino()
        (destino / "bin" / "64bit").mkdir(parents=True)
        (destino / "bin" / "64bit" / NOMBRE_DLL).write_bytes(b"dll")
        (destino / complemento_fondo._FICHA).write_text(
            json.dumps({"version": version, "sha256": "abc"}),
            encoding="utf-8")
        return destino


class TestEstado(BaseComplemento):

    def test_sin_instalar(self):
        estado = complemento_fondo.estado(
            base=self.base, base_vieja=self.base_vieja)
        self.assertEqual(estado.situacion, complemento_fondo.NINGUNO)
        self.assertFalse(estado.instalado)
        self.assertTrue(estado.frase)

    def test_instalado_por_guyrapu_con_su_version(self):
        self._propio(version="2.0.0-beta.0")
        estado = complemento_fondo.estado(
            base=self.base, base_vieja=self.base_vieja)
        self.assertEqual(estado.situacion, complemento_fondo.PROPIO)
        self.assertTrue(estado.instalado)
        self.assertEqual(estado.version, "2.0.0-beta.0")
        self.assertIn("Guyrapu", estado.frase)

    def test_instalado_por_otro_camino_sin_ficha(self):
        destino = self._destino()
        (destino / "bin").mkdir(parents=True)
        estado = complemento_fondo.estado(
            base=self.base, base_vieja=self.base_vieja)
        self.assertEqual(estado.situacion, complemento_fondo.AJENO)
        self.assertTrue(estado.instalado)
        self.assertIn("otro camino", estado.frase)

    def test_instalado_por_otro_camino_en_la_ruta_vieja(self):
        self.base_vieja.mkdir(parents=True)
        (self.base_vieja / NOMBRE_DLL).write_bytes(b"dll")
        estado = complemento_fondo.estado(
            base=self.base, base_vieja=self.base_vieja)
        self.assertEqual(estado.situacion, complemento_fondo.AJENO)


class TestInstalar(BaseComplemento):

    def test_instala_el_complemento_y_deja_su_ficha(self):
        datos = _zip()
        resultado = self._instalar_con_doble(datos)
        self.assertTrue(resultado.correcta, resultado.frase)
        destino = self._destino()
        self.assertEqual(
            (destino / "bin" / "64bit" / NOMBRE_DLL).read_bytes(),
            b"dll del complemento")
        ficha = json.loads((destino / complemento_fondo._FICHA)
                           .read_text(encoding="utf-8"))
        self.assertEqual(ficha["version"], "2.0.0-beta.0")
        self.assertEqual(ficha["sha256"], hashlib.sha256(datos).hexdigest())
        self.assertFalse((destino / "INSTALL.html").exists())
        self.assertIn("cerrar", resultado.frase.lower())
        self.assertIn("volver a abrir", resultado.frase.lower())

    def test_reemplaza_una_instalacion_anterior_de_guyrapu(self):
        destino = self._propio(version="1.4.1")
        (destino / "viejo.txt").write_text("viejo", encoding="utf-8")
        resultado = self._instalar_con_doble(_zip())
        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertFalse((destino / "viejo.txt").exists())
        ficha = json.loads((destino / complemento_fondo._FICHA)
                           .read_text(encoding="utf-8"))
        self.assertEqual(ficha["version"], "2.0.0-beta.0")

    def test_con_la_suma_distinta_no_deja_nada(self):
        datos = _zip()
        version = Version("2.0.0-beta.0", "https://ejemplo.com/c.zip",
                          len(datos), "0" * 64)
        resultado = self._instalar_con_doble(datos, version=version)
        self.assertFalse(resultado.correcta)
        self.assertIn("suma", resultado.frase.lower())
        self.assertFalse(self._destino().exists())
        self.assertFalse(any(self._restos()))

    def test_con_el_tamano_distinto_no_deja_nada(self):
        datos = _zip()
        version = _version(datos)._replace(bytes=len(datos) + 1)
        resultado = self._instalar_con_doble(datos, version=version)
        self.assertFalse(resultado.correcta)
        self.assertIn("tamaño", resultado.frase.lower())
        self.assertFalse(self._destino().exists())
        self.assertFalse(any(self._restos()))

    def test_al_cancelar_no_deja_nada(self):
        resultado = self._instalar_con_doble(_zip(), cancelar=True)
        self.assertFalse(resultado.correcta)
        self.assertTrue(resultado.cancelada)
        self.assertIn("cancelada", resultado.frase.lower())
        self.assertFalse(self._destino().exists())
        self.assertFalse(any(self._restos()))

    def test_una_entrada_con_puntos_suspensivos_se_rechaza(self):
        malicioso = PREFIJO + "../../evil.txt"
        datos = _zip(extra=(malicioso,))
        resultado = self._instalar_con_doble(datos)
        self.assertFalse(resultado.correcta)
        self.assertFalse(self._destino().exists())
        self.assertFalse((self.raiz / "evil.txt").exists())
        self.assertFalse(any(self._restos()))

    def test_sin_conexion_lo_dice(self):
        resultado = self._instalar_con_doble(
            b"", error=OSError("sin red"))
        self.assertFalse(resultado.correcta)
        self.assertIn("conexión", resultado.frase.lower())
        self.assertFalse(self._destino().exists())
        self.assertFalse(any(self._restos()))

    def test_si_ya_estaba_no_baja_nada(self):
        self._propio(version="2.0.0-beta.0")
        with mock.patch.object(
                complemento_fondo.red, "descargar_archivo") as descargar:
            resultado = complemento_fondo.instalar(
                base=self.base, base_vieja=self.base_vieja)
        descargar.assert_not_called()
        self.assertTrue(resultado.correcta)
        self.assertIn("ya estaba", resultado.frase.lower())

    def _restos(self):
        if not self.base.is_dir():
            return []
        return [ruta for ruta in self.base.iterdir() if ruta.name.startswith(".")]


class TestOtroCamino(BaseComplemento):

    def test_no_escribe_sobre_una_instalacion_ajena(self):
        destino = self._destino()
        (destino / "bin").mkdir(parents=True)
        (destino / "bin" / "ajeno.dll").write_bytes(b"ajeno")
        resultado = self._instalar_con_doble(_zip())
        self.assertFalse(resultado.correcta)
        self.assertIn("otro camino", resultado.frase.lower())
        self.assertFalse((destino / complemento_fondo._FICHA).exists())
        self.assertEqual((destino / "bin" / "ajeno.dll").read_bytes(),
                         b"ajeno")


class TestDesinstalar(BaseComplemento):

    def test_borra_una_instalacion_de_guyrapu(self):
        destino = self._propio()
        resultado = complemento_fondo.desinstalar(
            base=self.base, base_vieja=self.base_vieja)
        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertFalse(destino.exists())
        self.assertIn("elimin", resultado.frase.lower())

    def test_no_borra_una_instalacion_ajena(self):
        destino = self._destino()
        (destino / "bin").mkdir(parents=True)
        resultado = complemento_fondo.desinstalar(
            base=self.base, base_vieja=self.base_vieja)
        self.assertFalse(resultado.correcta)
        self.assertTrue(destino.exists())
        self.assertIn("otro camino", resultado.frase.lower())

    def test_sin_instalar_no_falla(self):
        resultado = complemento_fondo.desinstalar(
            base=self.base, base_vieja=self.base_vieja)
        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertIn("no está instalado", resultado.frase.lower())


class TestFrases(BaseComplemento):

    def test_cada_resultado_trae_su_frase(self):
        frases = [
            complemento_fondo.estado(
                base=self.base, base_vieja=self.base_vieja).frase,
            self._instalar_con_doble(_zip()).frase,
            self._instalar_con_doble(_zip(), cancelar=True).frase,
            complemento_fondo.desinstalar(
                base=self.base, base_vieja=self.base_vieja).frase,
        ]
        for frase in frases:
            with self.subTest(frase=frase):
                self.assertTrue(frase.strip())
                self.assertTrue(frase[0].isupper(), frase)
                self.assertTrue(frase.endswith("."), frase)

    def test_las_frases_de_cada_caso_son_distintas(self):
        datos = _zip()
        sin_conexion = self._instalar_con_doble(b"", error=OSError()).frase
        suma = self._instalar_con_doble(
            datos, version=_version(datos)._replace(sha256="0" * 64)).frase
        cancelada = self._instalar_con_doble(datos, cancelar=True).frase
        base_ajena = self.raiz / "ajena" / "obs-studio" / "plugins"
        (base_ajena / "obs-backgroundremoval" / "bin").mkdir(parents=True)
        ajeno = self._instalar_con_doble(
            datos, base=base_ajena,
            base_vieja=self.raiz / "ajena_vieja").frase
        propias = {sin_conexion, suma, cancelada, ajeno}
        self.assertEqual(len(propias), 4)


class TestDescargaReal(BaseComplemento):
    """Baja el zip publicado y lo instala en una carpeta temporal."""

    @unittest.skipUnless(
        CON_RED, "necesita internet: GUYRAPU_PRUEBAS_CON_RED=1")
    def test_baja_instala_y_deja_el_dll_con_la_ficha(self):
        resultado = complemento_fondo.instalar(
            base=self.base, base_vieja=self.base_vieja)
        self.assertTrue(resultado.correcta, resultado.frase)
        destino = self._destino()
        dll = destino / "bin" / "64bit" / NOMBRE_DLL
        self.assertTrue(dll.is_file(), dll)
        self.assertGreater(dll.stat().st_size, 0)
        ficha = json.loads((destino / complemento_fondo._FICHA)
                           .read_text(encoding="utf-8"))
        self.assertEqual(ficha["version"], complemento_fondo.VERSION.etiqueta)
        self.assertEqual(ficha["sha256"], complemento_fondo.VERSION.sha256)


if __name__ == "__main__":
    unittest.main()
