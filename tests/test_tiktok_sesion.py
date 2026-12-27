# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la sesión de TikTok del perfil de Edge, sin abrir ventanas."""

import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _winapi

from guyrapu.capture import tiktok_sesion
from guyrapu.capture.tiktok_edge import ORIGEN
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.core import rutas_tiktok
from tests.rutas_temporales import redirigir_rutas


class ParadaDePrueba(threading.Event):
    """Avisa cuando alguien espera sobre ella, para no adivinar tiempos."""

    def __init__(self):
        super().__init__()
        self.esperando = threading.Event()

    def wait(self, timeout=None):
        self.esperando.set()
        return super().wait(timeout)


class LockfileTomado:
    """Crea el lockfile tomado en exclusiva, como hace Edge mientras vive."""

    def __init__(self, perfil):
        self.perfil = Path(perfil)
        self.perfil.mkdir(parents=True, exist_ok=True)
        self.ruta = self.perfil / "lockfile"
        self.manejador = _winapi.CreateFile(
            str(self.ruta),
            _winapi.GENERIC_READ | _winapi.GENERIC_WRITE,
            0, 0, 2, 0x80, 0)

    def soltar(self, borrar=True):
        if self.manejador is not None:
            _winapi.CloseHandle(self.manejador)
            self.manejador = None
        if borrar:
            self.ruta.unlink(missing_ok=True)


class LanzadorFalso:
    """Simula la ventana visible de Edge con la vida de su lockfile."""

    def __init__(self, perfil, creada, cerrar, borrar):
        self.perfil = perfil
        self.creada = creada
        self.cerrar = cerrar
        self.borrar = borrar
        self.argumentos = []
        self.lock = None

    def __call__(self, argumentos, **kwargs):
        self.argumentos.append(list(argumentos))
        self.lock = LockfileTomado(self.perfil)
        self.creada.set()
        if self.borrar:
            threading.Thread(target=self._quitar, daemon=True).start()
        return object()

    def _quitar(self):
        self.cerrar.wait(5.0)
        if self.lock is not None:
            self.lock.soltar()

    def liberar(self):
        if self.lock is not None:
            self.lock.soltar()


class TestSesionTikTok(unittest.TestCase):

    def setUp(self):
        self._tmp = self.enterContext(tempfile.TemporaryDirectory())
        self._rutas = self.enterContext(redirigir_rutas(self._tmp))
        self.perfil = rutas_tiktok.perfil()

    def _correr_inicio(self, tiene_sesion, usuario="cuenta-uno",
                       identificador="1001"):
        creada = threading.Event()
        cerrar = threading.Event()
        lanzador = LanzadorFalso(self.perfil, creada, cerrar, borrar=True)
        self.addCleanup(lanzador.liberar)
        llamadas = []
        lock_inicial = LockfileTomado(self.perfil)
        self.addCleanup(lock_inicial.soltar)
        llamadas_compartido = []

        def cerrar_compartido_falso():
            llamadas_compartido.append(True)
            lock_inicial.soltar()

        class EdgeFalso:
            def __init__(self, perfil, origen):
                llamadas.append(("crear", Path(perfil), origen))

            def abrir(self):
                llamadas.append(("abrir",))

            def tiene_sesion(self):
                return tiene_sesion

            def usuario(self):
                return usuario

            def identificador(self):
                return identificador

            def cerrar(self):
                llamadas.append(("cerrar",))

        parada = ParadaDePrueba()
        resultado = []
        with mock.patch.object(tiktok_sesion, "ruta_edge",
                               return_value="C:\\Edge\\msedge.exe"), \
                mock.patch.object(tiktok_sesion.subprocess, "Popen",
                                  side_effect=lanzador), \
                mock.patch.object(tiktok_sesion, "EdgeInvisible",
                                  EdgeFalso), \
                mock.patch.object(
                    tiktok_sesion, "cerrar_compartido",
                    side_effect=cerrar_compartido_falso), \
                mock.patch(
                    "guyrapu.core.subprocesos.vincular_a_la_app") as vincular:
            hilo = threading.Thread(
                target=lambda: resultado.append(tiktok_sesion.iniciar(parada)))
            hilo.start()
            self.assertTrue(parada.esperando.wait(2.0))
            cerrar.set()
            hilo.join(3.0)
            self.assertFalse(hilo.is_alive())
            vincular.assert_not_called()
        return resultado, lanzador.argumentos, llamadas, llamadas_compartido

    def test_iniciar_espera_ventana_y_detecta_sesion(self):
        resultado, argumentos, llamadas, compartido = self._correr_inicio(
            True, "cuenta-uno")
        self.assertEqual(resultado, [True])
        self.assertEqual(compartido, [True])
        self.assertTrue(tiktok_sesion.hay_sesion())
        self.assertEqual(tiktok_sesion.usuario(), "cuenta-uno")
        self.assertEqual(tiktok_sesion.identificador(), "1001")
        self.assertIn(("abrir",), llamadas)
        self.assertIn(("cerrar",), llamadas)
        esperados = [
            "C:\\Edge\\msedge.exe",
            f"--user-data-dir={self.perfil}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-sync",
            "--disable-features=msImplicitSignin",
            "--new-window",
            f"{ORIGEN}/login",
        ]
        self.assertEqual(argumentos[0], esperados)
        self.assertNotIn("--headless=new", argumentos[0])
        self.assertFalse(any("--remote-debugging-port" in arg
                             for arg in argumentos[0]))

    def test_iniciar_sin_sesion_devuelve_false_y_no_marca(self):
        resultado, _argumentos, _llamadas, compartido = self._correr_inicio(
            False)
        self.assertEqual(resultado, [False])
        self.assertEqual(compartido, [True])
        self.assertFalse(tiktok_sesion.hay_sesion())
        self.assertEqual(tiktok_sesion.usuario(), "")
        self.assertEqual(tiktok_sesion.identificador(), "")

    def test_iniciar_sin_dato_de_usuario_sigue_habiendo_sesion(self):
        resultado, _argumentos, _llamadas, _compartido = self._correr_inicio(
            True, usuario="", identificador="")
        self.assertEqual(resultado, [True])
        self.assertTrue(tiktok_sesion.hay_sesion())
        self.assertEqual(tiktok_sesion.usuario(), "")
        self.assertEqual(tiktok_sesion.identificador(), "")

    def test_iniciar_se_corta_con_parada_sin_cerrar_ventana(self):
        creada = threading.Event()
        cerrar = threading.Event()
        lanzador = LanzadorFalso(self.perfil, creada, cerrar, borrar=False)
        self.addCleanup(lanzador.liberar)
        llamadas = []

        class EdgeFalso:
            def __init__(self, perfil, origen):
                llamadas.append(("crear", Path(perfil), origen))

        parada = ParadaDePrueba()
        resultado = []
        with mock.patch.object(tiktok_sesion, "ruta_edge",
                               return_value="C:\\Edge\\msedge.exe"), \
                mock.patch.object(tiktok_sesion.subprocess, "Popen",
                                  side_effect=lanzador), \
                mock.patch.object(tiktok_sesion, "EdgeInvisible",
                                  EdgeFalso), \
                mock.patch.object(
                    tiktok_sesion, "cerrar_compartido") as compartido:
            hilo = threading.Thread(
                target=lambda: resultado.append(tiktok_sesion.iniciar(parada)))
            hilo.start()
            self.assertTrue(parada.esperando.wait(2.0))
            parada.set()
            hilo.join(2.0)
            self.assertFalse(hilo.is_alive())
            compartido.assert_called_once()
        self.assertEqual(resultado, [False])
        self.assertTrue(tiktok_sesion.perfil_en_uso(self.perfil))

    def test_iniciar_vence_sin_ventana_con_pagina_no_cargo(self):
        self.perfil.mkdir(parents=True, exist_ok=True)
        (self.perfil / "lockfile").write_text("", encoding="utf-8")
        parada = ParadaDePrueba()
        resultado = []

        def correr():
            try:
                resultado.append(tiktok_sesion.iniciar(parada))
            except Exception as error:
                resultado.append(error)

        with mock.patch.object(
                tiktok_sesion, "ruta_edge",
                return_value="C:\\Edge\\msedge.exe"), \
                mock.patch.object(
                    tiktok_sesion.subprocess, "Popen",
                    return_value=object()), \
                mock.patch.object(
                    tiktok_sesion, "cerrar_compartido"), \
                mock.patch.object(
                    tiktok_sesion, "TOPE_APERTURA", 0.05, create=True), \
                mock.patch.object(
                    tiktok_sesion, "INTERVALO_ESPERA", 0.01, create=True):
            hilo = threading.Thread(target=correr)
            hilo.start()
            hilo.join(1.0)
            if hilo.is_alive():
                parada.set()
                hilo.join(2.0)
            self.assertFalse(hilo.is_alive())
        self.assertEqual(len(resultado), 1)
        self.assertIsInstance(resultado[0], ErrorEscritura)
        self.assertEqual(resultado[0].motivo, Motivo.PAGINA_NO_CARGO)

    def test_perfil_en_uso_distingue_vivo_de_huerfano(self):
        self.perfil.mkdir(parents=True, exist_ok=True)
        ruta = self.perfil / "lockfile"
        ruta.write_text("", encoding="utf-8")
        self.assertFalse(tiktok_sesion.perfil_en_uso(self.perfil))
        ruta.unlink()
        lock = LockfileTomado(self.perfil)
        self.addCleanup(lock.soltar)
        self.assertTrue(tiktok_sesion.perfil_en_uso(self.perfil))
        with self.assertRaises(PermissionError):
            with open(ruta, "rb"):
                pass

    def test_hay_sesion_mira_la_marca_sin_abrir_edge(self):
        self.assertFalse(tiktok_sesion.hay_sesion())
        self.assertEqual(tiktok_sesion.usuario(), "")
        self.assertEqual(tiktok_sesion.identificador(), "")
        tiktok_sesion.marcar_sesion("cuenta-uno", "1001")
        marca = self.perfil / tiktok_sesion.NOMBRE_MARCA
        self.assertTrue(marca.is_file())
        with mock.patch.object(tiktok_sesion, "EdgeInvisible",
                               side_effect=AssertionError("no debe abrir")):
            self.assertTrue(tiktok_sesion.hay_sesion())
            self.assertEqual(tiktok_sesion.usuario(), "cuenta-uno")
            self.assertEqual(tiktok_sesion.identificador(), "1001")

    def test_cerrar_borra_el_perfil_entero_y_la_sesion(self):
        self.perfil.mkdir(parents=True)
        (self.perfil / "archivo").write_text("dato", encoding="utf-8")
        tiktok_sesion.marcar_sesion("cuenta-uno", "1001")
        self.assertTrue(tiktok_sesion.hay_sesion())
        with mock.patch.object(tiktok_sesion, "cerrar_compartido") as compartido:
            tiktok_sesion.cerrar()
            compartido.assert_called_once()
        self.assertFalse(self.perfil.exists())
        self.assertFalse(tiktok_sesion.hay_sesion())
        self.assertEqual(tiktok_sesion.usuario(), "")
        self.assertEqual(tiktok_sesion.identificador(), "")

    def test_cerrar_cierra_el_compartido_antes_de_borrar_el_perfil(self):
        lock = LockfileTomado(self.perfil)
        self.addCleanup(lock.soltar)
        (self.perfil / "archivo").write_text("dato", encoding="utf-8")

        def cerrar_compartido_falso():
            lock.soltar()

        with mock.patch.object(
                tiktok_sesion, "cerrar_compartido",
                side_effect=cerrar_compartido_falso) as compartido:
            tiktok_sesion.cerrar()
            compartido.assert_called_once()
        self.assertFalse(self.perfil.exists())

    def test_cerrar_reintenta_y_borra_al_segundo_intento(self):
        self.perfil.mkdir(parents=True)
        (self.perfil / "archivo").write_text("dato", encoding="utf-8")
        tiktok_sesion.marcar_sesion("cuenta-uno", "1001")
        original = tiktok_sesion.shutil.rmtree
        llamadas = []

        def rmtree_falso(ruta):
            llamadas.append(ruta)
            if len(llamadas) == 1:
                raise PermissionError("todavía en uso")
            return original(ruta)

        with mock.patch.object(tiktok_sesion, "cerrar_compartido"), \
                mock.patch.object(
                    tiktok_sesion.shutil, "rmtree",
                    side_effect=rmtree_falso), \
                mock.patch.object(
                    tiktok_sesion, "INTERVALO_BORRADO", 0.01, create=True):
            tiktok_sesion.cerrar()
        self.assertEqual(len(llamadas), 2)
        self.assertFalse(self.perfil.exists())

    def test_cerrar_si_sigue_falla_perfil_en_uso_y_borra_marca(self):
        self.perfil.mkdir(parents=True)
        (self.perfil / "archivo").write_text("dato", encoding="utf-8")
        tiktok_sesion.marcar_sesion("cuenta-uno", "1001")
        with mock.patch.object(tiktok_sesion, "cerrar_compartido"), \
                mock.patch.object(
                    tiktok_sesion.shutil, "rmtree",
                    side_effect=PermissionError("todavía en uso")), \
                mock.patch.object(
                    tiktok_sesion, "TOPE_BORRADO", 0.0, create=True), \
                mock.patch.object(
                    tiktok_sesion, "INTERVALO_BORRADO", 0.0, create=True):
            with self.assertRaises(ErrorEscritura) as contexto:
                tiktok_sesion.cerrar()
        self.assertEqual(contexto.exception.motivo, Motivo.PERFIL_EN_USO)
        self.assertFalse(tiktok_sesion.hay_sesion())
        self.assertTrue((self.perfil / "archivo").exists())

    def test_cerrar_con_perfil_en_uso_no_borra_y_falla(self):
        lock = LockfileTomado(self.perfil)
        self.addCleanup(lock.soltar)
        (self.perfil / "archivo").write_text("dato", encoding="utf-8")
        with mock.patch.object(
                tiktok_sesion, "cerrar_compartido") as compartido:
            with self.assertRaises(ErrorEscritura) as contexto:
                tiktok_sesion.cerrar()
            compartido.assert_called_once()
        self.assertEqual(contexto.exception.motivo, Motivo.PERFIL_EN_USO)
        self.assertTrue((self.perfil / "archivo").is_file())

    def test_cerrar_sin_perfil_no_hace_nada(self):
        self.assertFalse(self.perfil.exists())
        with mock.patch.object(
                tiktok_sesion, "cerrar_compartido") as compartido:
            tiktok_sesion.cerrar()
            compartido.assert_called_once()
        self.assertFalse(self.perfil.exists())


if __name__ == "__main__":
    unittest.main()
