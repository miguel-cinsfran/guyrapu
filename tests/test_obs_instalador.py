# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del instalador de OBS con descarga, permiso y búsqueda sustituidos."""

import contextlib
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import ejecutar_elevado
from guyrapu.core import red
from guyrapu.obs import obs_instalador
from guyrapu.obs import obs_primera_configuracion

ESPACIO = 4 * 1024 ** 3


def _version(datos):
    return obs_instalador.Version(
        "33.0.3", "https://ejemplo.com/OBS-Studio-33.0.3-Windows-x64-Installer.exe",
        len(datos), hashlib.sha256(datos).hexdigest())


class TestVersion(unittest.TestCase):

    def test_version_fija_medida(self):
        self.assertEqual(obs_instalador.VERSION.etiqueta, "33.0.3")
        self.assertEqual(
            obs_instalador.VERSION.url,
            "https://github.com/obsproject/obs-studio/releases/download/"
            "33.0.3/OBS-Studio-33.0.3-Windows-x64-Installer.exe")
        self.assertEqual(obs_instalador.VERSION.bytes, 193809816)
        self.assertEqual(
            obs_instalador.VERSION.sha256,
            "700be33c01468c2a1e43820bbcc49ba914f570f0f82250022bb680fba43b2a67")


class BaseInstalador(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.descarga = self.raiz / "data" / "instalador-obs"
        self.datos = b"instalador de prueba"
        self.version = _version(self.datos)
        self.ruta_obs = str(self.raiz / "Program Files" / "obs-studio"
                            / "bin" / "64bit" / "obs64.exe")

    def _correr(self, *, datos=None, version=None, descargar_error=None,
                cancelar_al_descargar=False, escritura_parcial=False,
                ejecutar_resultado=0, ejecutar_error=None, ejecutar=None,
                ruta_antes="", ruta_despues=None, preparar=None,
                obs_abierto=False, libre=None, al_pedir_permiso=None,
                aviso=None, cancelar=None, env=None):
        datos = self.datos if datos is None else datos
        version = version or self.version
        if ruta_despues is None:
            ruta_despues = self.ruta_obs
        if libre is None:
            libre = lambda ruta: ESPACIO
        if preparar is None:
            preparar = obs_primera_configuracion.Resultado(
                True, "La configuración inicial de OBS quedó lista.")
        rutas = iter((ruta_antes, ruta_despues))

        def buscar():
            try:
                return next(rutas)
            except StopIteration:
                return ruta_despues

        def descargar_doble(url, destino, aviso=None, cancelar=None):
            if cancelar_al_descargar:
                Path(destino).write_bytes(datos[:2])
                raise red.DescargaCancelada
            if descargar_error is not None:
                if escritura_parcial:
                    Path(destino).write_bytes(datos[:2])
                raise descargar_error
            Path(destino).write_bytes(datos)

        def ejecutar_doble(ruta, argumentos, espera):
            if ejecutar_error is not None:
                raise ejecutar_error
            return ejecutar_resultado

        with contextlib.ExitStack() as pila:
            if env:
                pila.enter_context(mock.patch.dict(os.environ, env))
            pila.enter_context(mock.patch.object(
                obs_instalador, "VERSION", version))
            pila.enter_context(mock.patch.object(
                obs_instalador.rutas_complementos, "carpeta_instalador_obs",
                return_value=self.descarga))
            pila.enter_context(mock.patch.object(
                obs_instalador.shutil, "disk_usage",
                side_effect=lambda ruta: SimpleNamespace(free=libre(ruta))))
            pila.enter_context(mock.patch.object(
                obs_instalador.obs_lanzador, "ruta_obs", side_effect=buscar))
            pila.enter_context(mock.patch.object(
                obs_instalador.obs_activacion, "obs_esta_en_ejecucion",
                return_value=obs_abierto))
            preparar_mock = pila.enter_context(mock.patch.object(
                obs_instalador.obs_primera_configuracion, "preparar",
                return_value=preparar))
            descargar_mock = pila.enter_context(mock.patch.object(
                obs_instalador.red, "descargar_archivo",
                side_effect=descargar_doble))
            ejecutar_mock = pila.enter_context(mock.patch.object(
                obs_instalador.ejecutar_elevado, "ejecutar",
                side_effect=ejecutar or ejecutar_doble))
            resultado = obs_instalador.instalar(
                aviso=aviso, cancelar=cancelar,
                al_pedir_permiso=al_pedir_permiso)
        return SimpleNamespace(
            resultado=resultado, descargar=descargar_mock,
            ejecutar=ejecutar_mock, preparar=preparar_mock)

    def _assert_sin_descarga(self):
        restos = list(self.descarga.iterdir()) if self.descarga.is_dir() else []
        self.assertEqual(restos, [])


class TestInstalar(BaseInstalador):

    def test_instala_en_silencio_y_prepara_configuracion(self):
        orden = []

        def al_pedir():
            orden.append("permiso")

        def ejecutar_con_orden(ruta, argumentos, espera):
            orden.append("ejecutar")
            return 0

        aviso = lambda porcentaje: None
        cancelar = lambda: False
        corrida = self._correr(ejecutar=ejecutar_con_orden,
                               al_pedir_permiso=al_pedir, aviso=aviso,
                               cancelar=cancelar)

        resultado = corrida.resultado
        self.assertTrue(resultado.correcta, resultado.frase)
        self.assertEqual(resultado.motivo, obs_instalador.INSTALADO)
        self.assertEqual(orden, ["permiso", "ejecutar"])
        self.assertEqual(corrida.descargar.call_count, 1)
        self.assertEqual(corrida.descargar.call_args.args[0],
                         self.version.url)
        destino = Path(corrida.descargar.call_args.args[1])
        self.assertEqual(destino.parent, self.descarga)
        self.assertEqual(corrida.descargar.call_args.kwargs,
                         {"aviso": aviso, "cancelar": cancelar})
        self.assertEqual(corrida.ejecutar.call_args.args,
                         (destino, "/S", 15 * 60))
        corrida.preparar.assert_called_once_with()
        self._assert_sin_descarga()

    @unittest.skipUnless(os.name == "nt", "la retención es de Windows")
    def test_mientras_instala_nadie_puede_cambiar_lo_comprobado(self):
        def ejecutar(ruta, argumentos, espera):
            with self.assertRaises(PermissionError):
                open(ruta, "ab").close()
            return 0

        corrida = self._correr(ejecutar=ejecutar)

        self.assertTrue(corrida.resultado.correcta, corrida.resultado.frase)
        corrida.ejecutar.assert_called_once()

    def test_con_la_suma_mala_no_abre_el_instalador(self):
        permiso = mock.Mock()
        version = self.version._replace(sha256="0" * 64)
        corrida = self._correr(version=version, al_pedir_permiso=permiso)

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.NO_COINCIDE)
        self.assertIn("suma", corrida.resultado.frase.lower())
        corrida.ejecutar.assert_not_called()
        permiso.assert_not_called()
        corrida.preparar.assert_not_called()
        self._assert_sin_descarga()

    def test_con_el_tamano_malo_no_abre_el_instalador(self):
        version = self.version._replace(bytes=len(self.datos) + 1)
        corrida = self._correr(version=version)

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.NO_COINCIDE)
        self.assertIn("tamaño", corrida.resultado.frase.lower())
        corrida.ejecutar.assert_not_called()
        self._assert_sin_descarga()

    def test_permiso_rechazado_lo_dice_y_no_deja_nada(self):
        permiso = mock.Mock()
        corrida = self._correr(
            ejecutar_error=ejecutar_elevado.PermisoRechazado("rechazado"),
            al_pedir_permiso=permiso)

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.SIN_PERMISO)
        self.assertIn("permisos", corrida.resultado.frase.lower())
        permiso.assert_called_once_with()
        corrida.preparar.assert_not_called()
        self._assert_sin_descarga()

    def test_sin_conexion_lo_dice(self):
        corrida = self._correr(
            descargar_error=OSError("sin red"), escritura_parcial=True)

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo,
                         obs_instalador.SIN_CONEXION)
        self.assertIn("conexión", corrida.resultado.frase.lower())
        corrida.ejecutar.assert_not_called()
        self._assert_sin_descarga()

    def test_cancelado_lo_dice(self):
        corrida = self._correr(cancelar_al_descargar=True)

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.CANCELADO)
        self.assertIn("cancelada", corrida.resultado.frase.lower())
        corrida.ejecutar.assert_not_called()
        self._assert_sin_descarga()

    def test_sin_espacio_en_la_descarga_no_baja(self):
        corrida = self._correr(libre=lambda ruta: 0)

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.SIN_ESPACIO)
        corrida.descargar.assert_not_called()
        self._assert_sin_descarga()

    def test_sin_espacio_en_la_unidad_de_programas_no_baja(self):
        corrida = self._correr(
            env={"ProgramFiles": "Z:\\Program Files"},
            libre=lambda ruta: 0 if str(ruta).upper().startswith("Z") else ESPACIO)

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.SIN_ESPACIO)
        corrida.descargar.assert_not_called()
        self._assert_sin_descarga()

    def test_si_ya_estaba_no_baja_nada(self):
        corrida = self._correr(ruta_antes=self.ruta_obs)

        self.assertTrue(corrida.resultado.correcta, corrida.resultado.frase)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.YA_ESTABA)
        corrida.descargar.assert_not_called()
        corrida.ejecutar.assert_not_called()
        corrida.preparar.assert_called_once_with()
        self._assert_sin_descarga()

    def test_si_ya_estaba_con_obs_abierto_no_toca_configuracion(self):
        corrida = self._correr(ruta_antes=self.ruta_obs, obs_abierto=True)

        self.assertTrue(corrida.resultado.correcta, corrida.resultado.frase)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.YA_ESTABA)
        self.assertIn("abierto", corrida.resultado.frase.lower())
        corrida.descargar.assert_not_called()
        corrida.preparar.assert_not_called()
        self._assert_sin_descarga()

    def test_si_obs_no_aparece_despues_no_dice_que_termino_bien(self):
        corrida = self._correr(ruta_antes="", ruta_despues="")

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.FALLO)
        self.assertTrue(corrida.resultado.frase.strip())
        corrida.preparar.assert_not_called()
        self._assert_sin_descarga()

    def test_si_tarda_demasiado_devuelve_fallo(self):
        corrida = self._correr(
            ejecutar_error=ejecutar_elevado.TiempoAgotado("tarde"))

        self.assertFalse(corrida.resultado.correcta)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.FALLO)
        self.assertTrue(corrida.resultado.frase.strip())
        corrida.preparar.assert_not_called()
        self._assert_sin_descarga()

    def test_instalacion_bien_y_configuracion_mal_lo_dice(self):
        fallo = obs_primera_configuracion.Resultado(
            False, "No se pudo preparar la configuración de OBS.")
        corrida = self._correr(preparar=fallo)

        self.assertTrue(corrida.resultado.correcta, corrida.resultado.frase)
        self.assertEqual(corrida.resultado.motivo, obs_instalador.INSTALADO)
        self.assertIn("configuración", corrida.resultado.frase.lower())
        self.assertIn("OBS", corrida.resultado.frase)
        self._assert_sin_descarga()

    def test_el_codigo_de_salida_va_al_registro(self):
        with self.assertLogs(obs_instalador.logger, level="INFO") as registro:
            corrida = self._correr(ejecutar_resultado=7)

        self.assertTrue(corrida.resultado.correcta, corrida.resultado.frase)
        self.assertTrue(any("7" in linea for linea in registro.output),
                        registro.output)


if __name__ == "__main__":
    unittest.main()
