# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del recorrido del asistente de perfiles, con un OBS de mentira.

No abre ventanas ni habla con OBS: el cliente guarda perfiles, perfil en uso
y ajustes, y la prueba del equipo se inyecta.
"""

import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import paths
from guyrapu.obs import ajustes_perfil, asistente_perfiles, obs_cliente


def _leer_basic(ruta):
    secciones = {}
    actual = None
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith((";", "#")):
            continue
        if limpia.startswith("[") and limpia.endswith("]"):
            actual = limpia[1:-1].strip()
            secciones[actual] = {}
            continue
        if actual is not None and "=" in linea:
            clave, valor = linea.split("=", 1)
            secciones[actual][clave.strip()] = valor.strip().replace(
                "\\\\", "\\")
    return secciones


def _entero(valor):
    try:
        return int(float(valor))
    except (TypeError, ValueError):
        return 0


class ClienteFalso:
    """Lo mínimo del WebSocket de OBS para crear, guardar y borrar perfiles."""

    def __init__(self, perfiles=("Casa", "Copia"), actual="Casa",
                 carpeta_perfiles=None):
        self.perfiles = list(perfiles)
        self.actual = actual
        self.carpeta_perfiles = carpeta_perfiles
        self._carpetas = {}
        self.video = {nombre: {"baseWidth": 1920, "baseHeight": 1080,
                               "outputWidth": 1280, "outputHeight": 720,
                               "fpsNumerator": 30, "fpsDenominator": 1}
                      for nombre in self.perfiles}
        self.parametros = {nombre: {} for nombre in self.perfiles}

    def _exigir(self, nombre):
        if nombre not in self.perfiles:
            raise obs_cliente.ObsError("No hay perfil " + nombre)
        return nombre

    def _carpeta_nueva(self, nombre):
        if self.carpeta_perfiles is None:
            return
        carpeta = self.carpeta_perfiles / nombre
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "basic.ini").write_bytes(
            b"\xef\xbb\xbf" + (
                "[General]\nName=" + nombre + "\n").encode("utf-8"))
        self._carpetas[nombre] = carpeta

    def sincronizar(self):
        """Copia al estado en memoria lo que quedó escrito en los archivos."""
        for nombre, carpeta in self._carpetas.items():
            basic = carpeta / "basic.ini"
            if not basic.is_file():
                continue
            secciones = _leer_basic(basic)
            self.parametros[nombre] = {
                (seccion, clave): valor
                for seccion, claves in secciones.items()
                for clave, valor in claves.items()}
            video = secciones.get("Video", {})
            self.video[nombre] = {
                "baseWidth": _entero(video.get("BaseCX")),
                "baseHeight": _entero(video.get("BaseCY")),
                "outputWidth": _entero(video.get("OutputCX")),
                "outputHeight": _entero(video.get("OutputCY")),
                "fpsNumerator": _entero(video.get("FPSNum")),
                "fpsDenominator": _entero(video.get("FPSDen")),
            }

    def pedir(self, tipo, datos=None, parada=None):
        datos = datos or {}
        if tipo in ("GetStreamStatus", "GetRecordStatus",
                    "GetReplayBufferStatus"):
            return {"responseData": {"outputActive": False}}
        if tipo == "GetProfileList":
            return {"responseData": {"profiles": list(self.perfiles),
                                     "currentProfileName": self.actual}}
        if tipo == "SetCurrentProfile":
            self.actual = self._exigir(datos["profileName"])
            return {"responseData": {}}
        if tipo == "CreateProfile":
            nombre = datos["profileName"]
            if nombre in self.perfiles:
                raise obs_cliente.ObsError("Ya existe " + nombre)
            self.perfiles.append(nombre)
            self.video[nombre] = {}
            self.parametros[nombre] = {}
            self._carpeta_nueva(nombre)
            return {"responseData": {}}
        if tipo == "RemoveProfile":
            nombre = self._exigir(datos["profileName"])
            if nombre == self.actual:
                raise obs_cliente.ObsError("En uso " + nombre)
            self.perfiles.remove(nombre)
            self.video.pop(nombre, None)
            self.parametros.pop(nombre, None)
            self._carpetas.pop(nombre, None)
            return {"responseData": {}}
        if tipo == "SetVideoSettings":
            self.video[self.actual] = dict(datos)
            return {"responseData": {}}
        if tipo == "SetProfileParameter":
            clave = (datos["parameterCategory"], datos["parameterName"])
            self.parametros[self.actual][clave] = datos["parameterValue"]
            return {"responseData": {}}
        if tipo == "GetProfileParameter":
            clave = (datos["parameterCategory"], datos["parameterName"])
            valor = self.parametros[self.actual].get(clave, "")
            return {"responseData": {"parameterValue": valor,
                                     "defaultParameterValue": valor}}
        if tipo == "GetStreamServiceSettings":
            return {"responseData": {
                "streamServiceType": "rtmp_custom",
                "streamServiceSettings": {"server": "", "key": ""}}}
        raise AssertionError("OBS falso no esperaba " + tipo)


def _prueba_que_aguanta(fps=24):
    def prueba(cliente, parada=None, disponibles=None):
        original = ajustes_perfil.valores_iniciales(False, "x264")
        aguantaron = replace(original, fps=fps)
        return SimpleNamespace(original=original, aguantaron=aguantaron,
                               ultimo=None, cancelada=False,
                               aguanta_tal_cual=False)
    return prueba


def _prueba_cancelada(parada):
    def prueba(cliente, parada=None, disponibles=None):
        parada.set()
        return SimpleNamespace(original=None, aguantaron=None, ultimo=None,
                               cancelada=True, aguanta_tal_cual=False)
    return prueba


class BaseAsistente(unittest.TestCase):

    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporal.cleanup)
        self.carpeta_perfiles = Path(self._temporal.name) / "profiles"
        self.carpeta_perfiles.mkdir()
        parche = mock.patch.object(
            paths, "carpeta_obs", return_value=self.carpeta_perfiles)
        parche.start()
        self.addCleanup(parche.stop)
        self.cliente = ClienteFalso(carpeta_perfiles=self.carpeta_perfiles)

    def _preparar(self, usos, probar=False, **extra):
        resultado = asistente_perfiles.preparar(
            self.cliente, usos, probar=probar,
            disponibles=("x264",), **extra)
        self.cliente.sincronizar()
        return resultado


class TestCreacion(BaseAsistente):

    def test_crea_solo_los_usos_marcados_con_nombres_libres(self):
        self.cliente.perfiles.append("Guyrapu horizontal")
        resultado = self._preparar(["perfil_horizontal"])
        self.assertEqual([perfil.nombre for perfil in resultado.perfiles],
                         ["Guyrapu horizontal 2"])
        self.assertIn("Guyrapu horizontal 2", self.cliente.perfiles)

    def test_no_toca_los_perfiles_que_ya_existian(self):
        self.cliente.parametros["Casa"] = {
            ("SimpleOutput", "VBitrate"): "4000"}
        self.cliente.video["Casa"] = {"baseWidth": 2560, "baseHeight": 1440,
                                      "outputWidth": 1920,
                                      "outputHeight": 1080,
                                      "fpsNumerator": 60,
                                      "fpsDenominator": 1}
        antes = {nombre: (dict(self.cliente.video[nombre]),
                          dict(self.cliente.parametros[nombre]))
                 for nombre in ("Casa", "Copia")}
        self._preparar(["perfil_horizontal", "perfil_vertical"])
        for nombre in ("Casa", "Copia"):
            self.assertEqual(
                (self.cliente.video[nombre],
                 self.cliente.parametros[nombre]), antes[nombre])

    def test_el_perfil_de_grabar_queda_horizontal_e_igual_al_lienzo(self):
        resultado = self._preparar(["perfil_grabar"])
        nombre = resultado.perfiles[0].nombre
        parametros = self.cliente.parametros[nombre]
        self.assertEqual(parametros[("SimpleOutput", "RecQuality")], "Small")
        self.assertEqual(parametros[("SimpleOutput", "RecFormat2")], "mkv")
        self.assertEqual(
            (self.cliente.video[nombre]["outputWidth"],
             self.cliente.video[nombre]["outputHeight"]),
            (self.cliente.video[nombre]["baseWidth"],
             self.cliente.video[nombre]["baseHeight"]))
        self.assertEqual(resultado.perfiles[0].ajustes.calidad_grabacion,
                         "Small")
        self.assertEqual(resultado.perfiles[0].ajustes.formato_grabacion,
                         "mkv")


class TestPruebaDelEquipo(BaseAsistente):

    def test_guarda_lo_que_aguanto(self):
        resultado = self._preparar(
            ["perfil_horizontal"], probar=True,
            prueba=_prueba_que_aguanta(fps=24))
        nombre = resultado.perfiles[0].nombre
        self.assertTrue(resultado.perfiles[0].probado)
        self.assertEqual(resultado.perfiles[0].ajustes.fps, 24)
        self.assertEqual(
            self.cliente.parametros[nombre][("SimpleOutput", "VBitrate")],
            "2500")
        self.assertIn("Fotogramas por segundo: 30 a 24.",
                      resultado.perfiles[0].cambios)


class TestCancelacion(BaseAsistente):

    def test_al_cancelar_elimina_lo_creado_y_vuelve_al_perfil_de_antes(self):
        parada = threading.Event()
        resultado = self._preparar(
            ["perfil_horizontal"], probar=True, parada=parada,
            prueba=_prueba_cancelada(parada))
        self.assertTrue(resultado.cancelada)
        self.assertEqual(resultado.perfiles, ())
        self.assertNotIn("Guyrapu horizontal", self.cliente.perfiles)
        self.assertEqual(self.cliente.actual, "Casa")


class TestResumen(unittest.TestCase):

    def test_p5_empieza_con_obs_preparado_y_un_dato_por_linea(self):
        ajustes = ajustes_perfil.valores_iniciales(True, "nvenc")
        perfil = asistente_perfiles.PerfilPreparado(
            "Guyrapu vertical", "perfil_vertical", ajustes,
            anterior="Perfil viejo", probado=True,
            cambios="Fotogramas por segundo: 30 a 24.")
        resultado = asistente_perfiles.ResultadoAsistente((perfil,))
        resumen = asistente_perfiles.lineas_resumen(
            resultado, tiktok_sin_restream=True)
        self.assertEqual(resumen.lineas[:10], (
            "OBS quedó preparado.",
            "Guyrapu vertical",
            "Para transmitir en vertical",
            "Codificador: Gráfica NVIDIA (NVENC)",
            "Preajuste: Equilibrado",
            "Fotogramas por segundo: 30",
            "Salida: 720 × 1280",
            "Prueba del equipo: Fotogramas por segundo: 30 a 24.",
            "Antes ese uso lo tenía «Perfil viejo».",
            "",
        ))
        self.assertIn("Falta hacer a mano:", resumen.lineas)
        self.assertIn("Editar ajustes", "\n".join(resumen))
        self.assertIn("Crear versión vertical", "\n".join(resumen))
        self.assertEqual(resumen.negritas, (0, 1, 10))

    def test_p5_dos_perfiles_uno_por_dato_y_falta_a_mano(self):
        horizontal = ajustes_perfil.valores_iniciales(False, "x264")
        vertical = ajustes_perfil.valores_iniciales(True, "x264")
        resultado = asistente_perfiles.ResultadoAsistente((
            asistente_perfiles.PerfilPreparado(
                "Casa horizontal", "perfil_horizontal", horizontal),
            asistente_perfiles.PerfilPreparado(
                "Casa vertical", "perfil_vertical", vertical),
        ))
        resumen = asistente_perfiles.lineas_resumen(
            resultado, tiktok_sin_restream=True)
        self.assertEqual(resumen.lineas, (
            "OBS quedó preparado.",
            "Casa horizontal",
            "Para transmitir en horizontal",
            "Codificador: Procesador (x264)",
            "Preajuste: Muy rápido",
            "Fotogramas por segundo: 30",
            "Salida: 1280 × 720",
            "",
            "Casa vertical",
            "Para transmitir en vertical",
            "Codificador: Procesador (x264)",
            "Preajuste: Muy rápido",
            "Fotogramas por segundo: 30",
            "Salida: 720 × 1280",
            "",
            "Falta hacer a mano:",
            "Para TikTok sin Restream, escribe el servidor y la clave en "
            "«Editar ajustes» del perfil «Casa vertical».",
            "Crea la versión vertical de las escenas con «Crear versión "
            "vertical».",
        ))
        self.assertEqual(resumen.negritas, (0, 1, 8, 15))

    def test_p5_grabar_suma_sus_datos_en_otra_linea(self):
        ajustes = replace(
            ajustes_perfil.valores_iniciales(False, "x264"),
            calidad_grabacion="Small", formato_grabacion="mkv")
        resultado = asistente_perfiles.ResultadoAsistente((
            asistente_perfiles.PerfilPreparado(
                "Casa grabación", "perfil_grabar", ajustes),
        ))
        resumen = asistente_perfiles.lineas_resumen(resultado)
        self.assertEqual(resumen.lineas, (
            "OBS quedó preparado.",
            "Casa grabación",
            "Para grabar",
            "Codificador: Procesador (x264)",
            "Preajuste: Muy rápido",
            "Fotogramas por segundo: 30",
            "Salida: 1280 × 720",
            "Grabación: formato MKV, calidad alta para archivo mediano",
        ))
        self.assertEqual(resumen.negritas, (0, 1))

    def test_p5_sin_perfiles_no_dice_que_quedo_preparado(self):
        resumen = asistente_perfiles.lineas_resumen(
            asistente_perfiles.ResultadoAsistente(()))
        self.assertEqual(resumen.lineas, ())
        self.assertEqual(resumen.negritas, ())


if __name__ == "__main__":
    unittest.main()
