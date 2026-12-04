# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del informe de problema que arma la herramienta MCP."""

import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from guyrapu.core import paths
from guyrapu.mcp import atender as modulo
from tests.rutas_temporales import redirigir_rutas

CONTEXTO = {"version": "1.2.3", "idioma": "es"}


def _detallada(momento, nivel, nombre, mensaje):
    return (
        f"{momento.strftime('%Y-%m-%d %H:%M:%S')}."
        f"{momento.microsecond // 1000:03d} {nivel:<8} MainThread "
        f"{nombre}: {mensaje}")


def _principal(momento, nivel, nombre, mensaje):
    return (
        f"{momento.strftime('%Y-%m-%d %H:%M:%S')}  {nivel:<8}  "
        f"{nombre} — {mensaje}")


class TestInforme(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def _escribir(self, ruta, lineas):
        Path(ruta).write_text("\n".join(lineas) + "\n", encoding="utf-8")

    def _reporte(self, argumentos=None):
        return modulo.atender(
            {"tool": "problem_report_get", "arguments": argumentos or {}},
            CONTEXTO, solo_mirar=lambda: False)["parts"][0]["text"]

    def test_p1_lleva_version_idioma_entorno_registro_y_fallos(self):
        ahora = datetime.now() - timedelta(seconds=2)
        self._escribir(paths.log_detallado(), [
            _detallada(ahora, "WARNING", "guyrapu.prueba", "algo falló")])
        self._escribir(paths.log_fallos(), [
            "=== INICIO Guyrapu v1.2.3 2026-12-04T21:30:00-03:00 ===",
            "Este archivo anota sucesos internos de Windows; muchos son "
            "inofensivos.",
            "ENTORNO inicio",
            "Windows: 10 22H2",
            "Memoria total: 16.00 GiB",
            "Placa de vídeo: Placa de prueba",
            "Versión de libVLC: 3.0.20",
            "Versión de yt-dlp: 2026.11.18",
            "Lector de pantalla activo: NVDA",
            "ENTORNO fin",
            "Fatal Python error: segmentation fault",
            "Thread 0x00007f8c (most recent call first):",
        ])
        texto = self._reporte()
        for esperado in (
                "Guyrapu report", "Version: 1.2.3",
                "Interface language: es", "Moment:",
                "Windows: 10 22H2", "Memoria total: 16.00 GiB",
                "Placa de vídeo: Placa de prueba",
                "Versión de libVLC: 3.0.20",
                "Versión de yt-dlp: 2026.11.18",
                "Lector de pantalla activo: NVDA",
                "algo falló",
                "Fatal Python error: segmentation fault",
                "Repository: miguel-cinsfran/guyrapu",
                "Label: desde-guyrapu"):
            with self.subTest(esperado=esperado):
                self.assertIn(esperado, texto)

    def test_p1_solo_toma_la_ultima_sesion_de_fallos(self):
        self._escribir(paths.log_fallos(), [
            "=== INICIO Guyrapu v1.2.3 2026-12-03T10:00:00-03:00 ===",
            "Este archivo anota sucesos internos de Windows.",
            "ENTORNO inicio",
            "ENTORNO fin",
            "fallo viejo",
            "=== INICIO Guyrapu v1.2.3 2026-12-04T10:00:00-03:00 ===",
            "Este archivo anota sucesos internos de Windows.",
            "ENTORNO inicio",
            "ENTORNO fin",
            "fallo nuevo",
        ])
        texto = self._reporte()
        self.assertIn("fallo nuevo", texto)
        self.assertNotIn("fallo viejo", texto)

    def test_p1_sin_entorno_toma_el_fallo_despues_de_la_cabecera(self):
        self._escribir(paths.log_fallos(), [
            "=== INICIO Guyrapu v1.2.3 2026-12-04T10:00:00-03:00 ===",
            "Este archivo anota sucesos internos de Windows.",
            "Fatal Python error: segmentation fault",
        ])
        texto = self._reporte()
        self.assertIn("Fatal Python error: segmentation fault", texto)
        self.assertNotIn("Este archivo anota", texto)

    def test_p2_usa_la_ultima_marca_y_su_ventana(self):
        marca_dt = datetime(2026, 12, 4, 21, 30, 0, 500000)
        marca = marca_dt.astimezone().isoformat(timespec="milliseconds")
        self._escribir(Path(str(paths.log_detallado()) + ".1"), [
            _detallada(marca_dt - timedelta(minutes=10), "WARNING",
                       "guyrapu.prueba", "fuera antes"),
            _detallada(marca_dt, "WARNING", "guyrapu.diagnostico",
                       f"INCIDENCIA usuario marca={marca}"),
        ])
        self._escribir(paths.log_detallado(), [
            _detallada(marca_dt - timedelta(minutes=2), "WARNING",
                       "guyrapu.prueba", "dentro"),
            _detallada(marca_dt + timedelta(minutes=2), "WARNING",
                       "guyrapu.prueba", "fuera despues"),
        ])
        texto = self._reporte()
        self.assertIn("dentro", texto)
        self.assertNotIn("fuera antes", texto)
        self.assertNotIn("fuera despues", texto)
        momento = next(linea for linea in texto.splitlines()
                       if linea.startswith("Moment:"))
        self.assertIn("21:30:00", momento)
        self.assertIn("last incident mark", momento)

    def test_p2_sin_marca_usa_ahora_y_el_registro_principal(self):
        ahora = datetime.now()
        self._escribir(paths.log_principal(), [
            _principal(ahora - timedelta(seconds=30), "WARNING",
                       "guyrapu.prueba", "linea reciente")])
        texto = self._reporte()
        self.assertIn("linea reciente", texto)
        momento = next(linea for linea in texto.splitlines()
                       if linea.startswith("Moment:"))
        self.assertIn("now", momento)
        self.assertNotIn("last incident mark", momento)

    def test_p2_con_now_ignora_la_marca(self):
        vieja = datetime(2020, 1, 1, 12, 0, 0)
        marca = vieja.astimezone().isoformat(timespec="milliseconds")
        ahora = datetime.now()
        self._escribir(paths.log_detallado(), [
            _detallada(vieja, "WARNING", "guyrapu.diagnostico",
                       f"INCIDENCIA usuario marca={marca}"),
            _detallada(ahora - timedelta(seconds=30), "WARNING",
                       "guyrapu.prueba", "linea de ahora"),
        ])
        texto = self._reporte({"around": "now"})
        self.assertIn("linea de ahora", texto)
        momento = next(linea for linea in texto.splitlines()
                       if linea.startswith("Moment:"))
        self.assertIn("now", momento)
        self.assertNotIn("INCIDENCIA", texto)

    def test_p3_no_sale_nada_del_usuario_ni_del_publico(self):
        ahora = datetime.now()
        perfil = os.environ.get("USERPROFILE") or str(Path.home())
        perfil_barra = perfil.replace("\\", "/")
        url = ("https://rr3---sn-xyz.googlevideo.com/videoplayback"
               "?ip=203.0.113.9&sig=firma")
        video = "dQw4w9WgXcQ"
        correo = "alguien@example.com"
        ip = "198.51.100.7"
        clave = "sk-" + "a" * 24
        espectador = "NombreDelEspectador"
        self._escribir(paths.log_detallado(), [
            _detallada(
                ahora, "WARNING", "guyrapu.prueba",
                f"ruta {perfil} y {perfil_barra} url {url} "
                f"video={video} correo {correo} ip {ip} clave {clave}"),
            _detallada(
                ahora, "WARNING", "guyrapu.accesibilidad",
                f"ANUNCIO {espectador} pregunta algo"),
            _detallada(
                ahora, "WARNING", "guyrapu.aviso_importante",
                f"{espectador} dijo algo"),
            _detallada(
                ahora, "WARNING", "guyrapu.relevo_ffmpeg",
                "RELEVO_FFMPEG pid=123: [https @ 1] "
                "https://rr3---sn-xyz.googlevideo.com/videoplayback"
                "?ip=203.0.113.9"),
        ])
        texto = self._reporte()
        for marcado in (perfil, perfil_barra, url, "ip=203.0.113.9",
                        f"video={video}", correo, ip, clave, espectador):
            with self.subTest(marcado=marcado):
                self.assertNotIn(marcado, texto)
        self.assertIn("%USERPROFILE%", texto)
        self.assertIn("[correo]", texto)
        self.assertIn("[tachado]", texto)

    def test_p3_tapa_la_carpeta_de_instalacion(self):
        ahora = datetime.now()
        instalacion = "C:\\Program Files\\GuyrapuPrueba"
        self._escribir(paths.log_detallado(), [
            _detallada(ahora, "WARNING", "guyrapu.prueba",
                       f"no se pudo leer {instalacion}")])
        with mock.patch.object(paths, "carpeta_instalacion",
                               return_value=Path(instalacion)):
            texto = self._reporte()
        self.assertNotIn(instalacion, texto)
        self.assertIn("<Guyrapu>", texto)

    def test_p3_tapa_primero_la_instalacion_dentro_del_usuario(self):
        ahora = datetime.now()
        perfil = os.environ.get("USERPROFILE") or str(Path.home())
        instalacion = Path(perfil) / "Desktop" / "Mi carpeta" / "Guyrapu"
        ruta = str(instalacion / "_internal" / "x.py")
        ruta_barra = ruta.replace("\\", "/")
        fuera = str(Path(perfil) / "Documents" / "otro.txt")
        self._escribir(paths.log_detallado(), [
            _detallada(ahora, "WARNING", "guyrapu.prueba",
                       f'File "{ruta}" y "{ruta_barra}" y {fuera}')])
        with mock.patch.object(paths, "carpeta_instalacion",
                               return_value=instalacion):
            texto = self._reporte()
        self.assertIn("<Guyrapu>\\_internal\\x.py", texto)
        self.assertIn("<Guyrapu>/_internal/x.py", texto)
        self.assertIn("%USERPROFILE%\\Documents\\otro.txt", texto)
        self.assertNotIn(perfil, texto)
        self.assertNotIn(str(instalacion), texto)

    def test_p4_el_tramo_no_pasa_de_40_kb_y_queda_lo_mas_cercano(self):
        ahora = datetime.now()
        lineas = []
        for numero in range(1200):
            lineas.append(_detallada(
                ahora - timedelta(minutes=4), "WARNING", "guyrapu.prueba",
                f"lejana {numero} " + "x" * 30))
        for numero in range(1200):
            lineas.append(_detallada(
                ahora, "WARNING", "guyrapu.prueba",
                f"cercana {numero} " + "x" * 30))
        self._escribir(paths.log_detallado(), lineas)
        texto = self._reporte()
        inicio = texto.index("Log (")
        fin = texto.index("Crashes this session:")
        cabecera, _, cuerpo = texto[inicio:fin].partition("\n")
        self.assertLessEqual(len(cuerpo.encode("utf-8")), 40 * 1024)
        self.assertRegex(cabecera, r"Log \(\d+ lines, [1-9]\d* left out\):")
        self.assertIn("cercana 0", texto)
        self.assertNotIn("lejana 0", texto)


if __name__ == "__main__":
    unittest.main()
