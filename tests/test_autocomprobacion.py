# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la autocomprobación del paquete armado."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from babel.messages import catalog, pofile

from scripts import traducciones
from guyrapu.core import autocomprobacion
from guyrapu.core import paths


RAIZ = Path(__file__).resolve().parents[1]


class TestComprobar(unittest.TestCase):

    def test_una_pieza_que_falla_no_frena_las_demas(self):
        corridas = []

        def pasa():
            corridas.append("pasa")

        def falla():
            corridas.append("falla")
            raise ImportError("x")

        def pasa_dos():
            corridas.append("pasa_dos")

        piezas = (("Uno", pasa), ("Dos", falla), ("Tres", pasa_dos))
        resultados = autocomprobacion.comprobar(piezas)

        self.assertEqual(corridas, ["pasa", "falla", "pasa_dos"])
        self.assertEqual(resultados, [
            ("Uno", None),
            ("Dos", "ImportError: x"),
            ("Tres", None),
        ])


class TestLineas(unittest.TestCase):

    def test_ok_y_falla(self):
        self.assertEqual(
            autocomprobacion.lineas(
                [("wxPython", None), ("Prism", "ImportError: x")]),
            ["OK wxPython", "FALLA Prism: ImportError: x"])


class TestPrincipal(unittest.TestCase):

    def test_todo_ok_devuelve_cero_y_escribe_las_lineas(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "r.txt"
            with mock.patch.object(
                    autocomprobacion, "comprobar",
                    return_value=[("wxPython", None), ("VLC", None)]):
                codigo = autocomprobacion.principal([str(destino)])
            self.assertEqual(codigo, 0)
            self.assertEqual(destino.read_text(encoding="utf-8"),
                             "OK wxPython\nOK VLC\n")

    def test_una_falla_devuelve_uno_y_escribe_las_lineas(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "r.txt"
            with mock.patch.object(
                    autocomprobacion, "comprobar",
                    return_value=[("wxPython", None),
                                  ("Prism", "ImportError: x")]):
                codigo = autocomprobacion.principal([str(destino)])
            self.assertEqual(codigo, 1)
            self.assertEqual(destino.read_text(encoding="utf-8"),
                             "OK wxPython\nFALLA Prism: ImportError: x\n")

    def test_ruta_en_carpeta_inexistente_devuelve_dos(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "no-existe" / "r.txt"
            with mock.patch.object(
                    autocomprobacion, "comprobar",
                    return_value=[("wxPython", None)]):
                codigo = autocomprobacion.principal([str(destino)])
            self.assertEqual(codigo, 2)


class TestPiezaIdiomas(unittest.TestCase):
    """La pieza Idiomas carga cada catálogo compilado, sin red de fallback."""

    def _pieza(self):
        piezas = dict(autocomprobacion.PIEZAS)
        self.assertIn("Idiomas", piezas)
        return piezas["Idiomas"]

    def test_sin_catalogos_da_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(paths, "carpeta_idiomas",
                                   return_value=Path(tmp)):
                resultados = autocomprobacion.comprobar(
                    [("Idiomas", self._pieza())])
        self.assertEqual(resultados, [("Idiomas", None)])

    def test_mo_bueno_compilado_da_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            idiomas = Path(tmp)
            destino = idiomas / "en" / "LC_MESSAGES"
            destino.mkdir(parents=True)
            catalogo = catalog.Catalog(locale="en", domain="guyrapu")
            catalogo.add("Guardado", string="Saved")
            with (destino / "guyrapu.po").open("wb") as salida:
                pofile.write_po(salida, catalogo)
            compilados = traducciones.compilar(idiomas)
            self.assertEqual(len(compilados), 1)
            with mock.patch.object(paths, "carpeta_idiomas",
                                   return_value=idiomas):
                resultados = autocomprobacion.comprobar(
                    [("Idiomas", self._pieza())])
        self.assertEqual(resultados, [("Idiomas", None)])

    def test_mo_basura_da_falla(self):
        with tempfile.TemporaryDirectory() as tmp:
            idiomas = Path(tmp)
            destino = idiomas / "en" / "LC_MESSAGES"
            destino.mkdir(parents=True)
            (destino / "guyrapu.mo").write_bytes(
                b"esto no es un catalogo gettext")
            with mock.patch.object(paths, "carpeta_idiomas",
                                   return_value=idiomas):
                resultados = autocomprobacion.comprobar(
                    [("Idiomas", self._pieza())])
        self.assertEqual(len(resultados), 1)
        nombre, error = resultados[0]
        self.assertEqual(nombre, "Idiomas")
        self.assertIsNotNone(error)


class TestPiezaLaminas(unittest.TestCase):
    """La pieza Láminas abre cada lámina declarada y nombra la que falte."""

    def _pieza(self):
        piezas = dict(autocomprobacion.PIEZAS)
        self.assertIn("Láminas", piezas)
        return piezas["Láminas"]

    def test_las_laminas_reales_dan_ok(self):
        resultados = autocomprobacion.comprobar(
            [("Láminas", self._pieza())])
        self.assertEqual(resultados, [("Láminas", None)])

    def test_sin_una_lamina_nombra_la_que_falta(self):
        from guyrapu.ui.guy import laminas
        with mock.patch.object(laminas, "NOMBRES",
                               (*laminas.NOMBRES, "no_existe")):
            resultados = autocomprobacion.comprobar(
                [("Láminas", self._pieza())])
        self.assertEqual(len(resultados), 1)
        nombre, error = resultados[0]
        self.assertEqual(nombre, "Láminas")
        self.assertIn("FileNotFoundError", error)
        self.assertIn("no_existe", error)


class TestPiezaTraduccionDelChat(unittest.TestCase):
    """La pieza Traducción del chat lee la tabla junto al módulo de idiomas."""

    def _pieza(self):
        piezas = dict(autocomprobacion.PIEZAS)
        self.assertIn("Traducción del chat", piezas)
        return piezas["Traducción del chat"]

    def test_tabla_real_da_ok(self):
        resultados = autocomprobacion.comprobar(
            [("Traducción del chat", self._pieza())])
        self.assertEqual(resultados, [("Traducción del chat", None)])

    def test_tabla_inexistente_da_falla(self):
        from guyrapu.translation import idiomas
        with tempfile.TemporaryDirectory() as tmp:
            faltante = Path(tmp) / "no-existe.json"
            with mock.patch.object(idiomas, "_RUTA", faltante), \
                    mock.patch.object(idiomas, "_TABLA", None):
                resultados = autocomprobacion.comprobar(
                    [("Traducción del chat", self._pieza())])
        self.assertEqual(len(resultados), 1)
        nombre, error = resultados[0]
        self.assertEqual(nombre, "Traducción del chat")
        self.assertIsNotNone(error)
        self.assertIn("FileNotFoundError", error)


class TestPiezaDetectorRostros(unittest.TestCase):
    """La pieza Detector de rostros corre YuNet de verdad, sin ventanas."""

    def _pieza(self):
        piezas = dict(autocomprobacion.PIEZAS)
        self.assertIn("Detector de rostros", piezas)
        return piezas["Detector de rostros"]

    def test_imagen_gris_da_ok(self):
        resultados = autocomprobacion.comprobar(
            [("Detector de rostros", self._pieza())])
        self.assertEqual(resultados, [("Detector de rostros", None)])

    def test_sin_modelo_da_falla(self):
        with tempfile.TemporaryDirectory() as tmp:
            faltante = Path(tmp) / "no-existe.onnx"
            with mock.patch.object(paths, "modelo_rostros",
                                   return_value=faltante):
                resultados = autocomprobacion.comprobar(
                    [("Detector de rostros", self._pieza())])
        self.assertEqual(len(resultados), 1)
        nombre, error = resultados[0]
        self.assertEqual(nombre, "Detector de rostros")
        self.assertIsNotNone(error)


class TestPiezasDeVoz(unittest.TestCase):

    def _resultado(self, nombre):
        piezas = dict(autocomprobacion.PIEZAS)
        return autocomprobacion.comprobar([(nombre, piezas[nombre])])[0][1]

    def test_piper_sin_los_datos_de_espeak_da_falla(self):
        with mock.patch("piper.phonemize_espeak.EspeakPhonemizer.phonemize",
                        return_value=[]):
            self.assertIn("RuntimeError", self._resultado("Piper"))

    def test_phonon_sin_avx2_da_falla_sin_cargar_la_biblioteca(self):
        # Cargarla en un procesador sin AVX2 cierra el programa.
        from guyrapu.voice.proveedores import phonon
        with mock.patch.object(phonon, "_admite_avx2", return_value=False), \
                mock.patch.object(phonon, "_ptts") as cargar:
            self.assertIn("RuntimeError", self._resultado("Phonon"))
        cargar.assert_not_called()


class TestPiezaApiGoogle(unittest.TestCase):

    def test_google_disponible_falso_hace_fallar_la_pieza(self):
        piezas = dict(autocomprobacion.PIEZAS)
        self.assertIn("API de Google", piezas)
        with mock.patch("guyrapu.youtube.youtube_api.google_disponible",
                        return_value=False):
            resultados = autocomprobacion.comprobar(
                [("API de Google", piezas["API de Google"])])
        self.assertEqual(len(resultados), 1)
        nombre, error = resultados[0]
        self.assertEqual(nombre, "API de Google")
        self.assertIsNotNone(error)


class TestPiezas(unittest.TestCase):

    def test_los_nombres_en_orden(self):
        self.assertEqual(
            [nombre for nombre, _ in autocomprobacion.PIEZAS],
            ["wxPython", "Prism", "pytchat", "TikTokLive", "API de Google",
             "yt-dlp", "VLC", "Idiomas", "Láminas",
             "Traducción del chat", "Detector de rostros", "Piper", "Phonon",
             "Salida de audio", "Firma de actualizaciones"])


class TestPiezasReales(unittest.TestCase):
    """Corre las piezas de verdad en este .venv, sin abrir ventana alguna."""

    def test_las_piezas_criticas_cargan(self):
        resultados = dict(autocomprobacion.comprobar())
        for nombre in ("pytchat", "TikTokLive", "API de Google", "yt-dlp",
                       "Prism"):
            self.assertIsNone(resultados[nombre],
                              f"{nombre}: {resultados[nombre]}")
        self.assertIn("wxPython", resultados)
        self.assertIn("VLC", resultados)


class TestCorridaRealDeMain(unittest.TestCase):
    """Lanza `main.py --autocomprobar` de verdad, en un subproceso."""

    def test_escribe_trece_ok_y_sale_cero(self):
        destino_data = RAIZ / "data"
        habia_data = destino_data.exists()
        with tempfile.TemporaryDirectory() as tmp:
            archivo = Path(tmp) / "autocomp.txt"
            resultado = subprocess.run(
                [sys.executable, str(RAIZ / "main.py"), "--autocomprobar",
                 str(archivo)],
                cwd=str(RAIZ), capture_output=True, timeout=120)
            self.assertEqual(
                resultado.returncode, 0,
                resultado.stderr.decode("utf-8", "replace"))
            lineas = archivo.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lineas, [
            "OK wxPython",
            "OK Prism",
            "OK pytchat",
            "OK TikTokLive",
            "OK API de Google",
            "OK yt-dlp",
            "OK VLC",
            "OK Idiomas",
            "OK Láminas",
            "OK Traducción del chat",
            "OK Detector de rostros",
            "OK Piper",
            "OK Phonon",
            "OK Salida de audio",
            "OK Firma de actualizaciones",
        ])
        if not habia_data:
            self.assertFalse(destino_data.exists())


class TestConstruirLlevaDetector(unittest.TestCase):
    """construir.bat junta OpenCV y frena si el modelo no viaja."""

    def _texto(self):
        return (RAIZ / "construir.bat").read_text(encoding="utf-8")

    def test_paquete_junta_opencv_con_numpy(self):
        texto = self._texto()
        self.assertIn("--collect-all cv2", texto)
        self.assertNotIn("--exclude-module numpy", texto)

    def test_paquete_copia_modelos_y_frena_sin_onnx(self):
        texto = self._texto()
        self.assertIn('robocopy "modelos" "%OUT%\\modelos"', texto)
        self.assertIn(
            '"%OUT%\\modelos\\face_detection_yunet_2023mar.onnx"', texto)


class TestConstruirLlevaTablaDeIdiomas(unittest.TestCase):
    """construir.bat manda la tabla de nombres de idiomas al paquete."""

    def _texto(self):
        return (RAIZ / "construir.bat").read_text(encoding="utf-8")

    def test_paquete_copia_la_tabla_junto_al_modulo(self):
        self.assertIn(
            '--add-data "%~dp0guyrapu\\translation\\'
            'nombres_idiomas.json;guyrapu/translation"',
            self._texto())


class TestConstruirLlevaLaminas(unittest.TestCase):
    """construir.bat manda la carpeta de láminas al paquete."""

    def _texto(self):
        return (RAIZ / "construir.bat").read_text(encoding="utf-8")

    def test_paquete_copia_las_laminas_junto_al_modulo(self):
        self.assertIn(
            '--add-data "%~dp0guyrapu\\ui\\guy\\imagenes;'
            'guyrapu/ui/guy/imagenes"', self._texto())


if __name__ == "__main__":
    unittest.main()


class TestMetadatosDelEjecutable(unittest.TestCase):
    """scripts/version_exe.py escribe los campos que pide Windows."""

    def test_el_archivo_generado_lleva_los_campos_de_la_app(self):
        from scripts import version_exe
        from guyrapu.core import config
        from guyrapu.core.version_legible import version_legible
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "version.txt"
            version_exe.escribir(ruta)
            texto = ruta.read_text(encoding="utf-8")
        campos = {
            "ProductName": "Guyrapu",
            "FileDescription": "Guyrapu",
            "CompanyName": "Miguel Ángel Insfrán Caballero",
            "LegalCopyright": ("Copyright (C) 2026 Miguel Ángel Insfrán "
                               "Caballero. GPL-3.0 con condiciones adicionales."),
            "OriginalFilename": "Guyrapu.exe",
            "ProductVersion": version_legible(config.APP_VERSION),
            "FileVersion": "3.0.0.0",
        }
        for nombre, valor in campos.items():
            self.assertIn(f"StringStruct('{nombre}', {valor!r})", texto)
