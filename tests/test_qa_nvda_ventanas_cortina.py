# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la entrada del carril para la cortina antes de transmitir.

No abren ventanas: comprueban la tabla, el efecto real de la cortina en la
pantalla, el OBS inventado, la vuelta atrás y que las fichas cierren la
pregunta encadenada.
"""

import ctypes
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import cortina_nvda
from guyrapu.obs import captura_cortina, conexion_corta
from guyrapu.ui import comando_directo, gui_elegir_destino
from qa.nvda import (
    dobles_cortina, fichas, preparaciones, recorrido, ventanas_app,
    ventanas_cortina, ventanas_principal)


def _entrada(nombre):
    return next(entrada for entrada in ventanas_app.VENTANAS
                if entrada["nombre"] == nombre)


def _admite_el_efecto():
    """Si Windows acepta volver a poner el efecto que ya tiene la pantalla.

    En la PC de la oficina (Windows 11 22631, Intel HD 530) lo rechaza con
    error 87 con cualquier matriz, medido el 01/01/2027.
    """
    biblioteca = dobles_cortina._magnificacion()
    if not biblioteca.MagInitialize():
        return False
    try:
        actual = dobles_cortina._EfectoDeColor()
        return (biblioteca.MagGetFullscreenColorEffect(ctypes.byref(actual))
                and biblioteca.MagSetFullscreenColorEffect(
                    ctypes.byref(actual)))
    finally:
        biblioteca.MagUninitialize()


def _exigir_el_efecto(prueba):
    if not _admite_el_efecto():
        prueba.skipTest("Windows no deja cambiar el color de esta pantalla")


class _BancoEstados:
    """Ejecuta los estados como lo hace la sonda, en este mismo proceso."""

    def __init__(self, ventana=None):
        self._ventana = ventana

    def pedir(self, op, **extra):
        if op == "llamar" and extra.get("metodo") == "carril_estado":
            ventanas_principal.carril_estado(
                self._ventana, extra["args"][0])
        return {"datos": {}}


class _BancoPreguntas:
    """Dos preguntas con el mismo título, una detrás de la otra."""

    def __init__(self):
        self.cerradas = 0
        self._visibles = [{
            "titulo": "Antes de transmitir", "visible": True}]

    def ventanas(self):
        return list(self._visibles)

    def pedir(self, op, **extra):
        if op == "cerrar_ventana":
            self.cerradas += 1
            if self.cerradas == 1:
                self._visibles = [{
                    "titulo": "Antes de transmitir", "visible": True}]
            else:
                self._visibles = []
        return {"ok": True}


class _Reloj:
    def __init__(self):
        self.ahora = 0.0

    def monotonic(self):
        return self.ahora

    def sleep(self, segundos):
        self.ahora += segundos


class TestEntrada(unittest.TestCase):

    def test_p1_la_entrada_esta_registrada_y_valida(self):
        entrada = _entrada("cortina_captura")
        self.assertEqual(entrada, ventanas_cortina.VENTANAS[0])
        self.assertEqual(entrada["menu"],
                         "Transmisión > Transmitir en directo…")
        self.assertEqual(entrada["titulo"], "Antes de transmitir")
        self.assertEqual(entrada["primero"], "Cambiar a Windows 10")
        self.assertTrue(entrada["anuncio_inicial"])
        self.assertEqual(
            entrada["preparar"],
            [{"clase": "estado", "nombre": dobles_cortina.ESTADO}])
        self.assertEqual(
            entrada["deshacer"],
            [{"clase": "estado", "nombre": dobles_cortina.SOLTAR}])
        self.assertIn(dobles_cortina.ESTADO, ventanas_principal.ESTADOS)
        self.assertIn(dobles_cortina.SOLTAR, ventanas_principal.ESTADOS)
        preparaciones.validar(entrada)
        cambiar, cancelar = entrada["acciones"]
        self.assertEqual(cambiar["control"], "Cambiar a Windows 10")
        self.assertEqual(cambiar["espera"],
                         "Método de captura cambiado a Windows 10")
        self.assertEqual(cancelar["gesto"], "escape")
        self.assertEqual(cancelar["espera"], "No se transmitió")
        self.assertTrue(cancelar["cierra"])
        self.assertIsNone(recorrido.ventana_a_cerrar(entrada))


class TestEstado(unittest.TestCase):

    def _poner(self, ventana=None):
        _exigir_el_efecto(self)
        dobles_cortina.poner(ventana)
        self.addCleanup(dobles_cortina.devolver)

    def test_p2_la_cortina_puesta_es_la_que_reconoce_la_app(self):
        self._poner()
        self.assertIs(cortina_nvda.cortina_puesta(), True)
        dobles_cortina.devolver()
        self.assertIs(cortina_nvda.cortina_puesta(), False)

    def test_p2_la_cortina_la_ven_dos_consultas_y_desde_un_hilo(self):
        self._poner()
        self.assertIs(cortina_nvda.cortina_puesta(), True)
        resultado = []

        def consultar():
            resultado.append(cortina_nvda.cortina_puesta())

        hilo = threading.Thread(target=consultar)
        hilo.start()
        hilo.join(10)
        self.assertFalse(hilo.is_alive())
        self.assertEqual(resultado, [True])

    def test_p2_si_poner_el_efecto_falla_el_estado_levanta_el_motivo(self):
        gestor = comando_directo.GestorPanelObs
        conexion = conexion_corta.abierta
        with mock.patch.object(
                dobles_cortina, "_poner_efecto",
                side_effect=RuntimeError("MagSetFullscreenColorEffect falló")):
            with self.assertRaisesRegex(RuntimeError,
                                        "MagSetFullscreenColorEffect falló"):
                dobles_cortina.poner()
        self.assertIs(comando_directo.GestorPanelObs, gestor)
        self.assertIs(conexion_corta.abierta, conexion)

    def test_p4_el_cambio_llega_al_obs_inventado_sin_transmitir_ni_grabar(
            self):
        ventana = SimpleNamespace(
            _comando_directo=SimpleNamespace(
                _supervisar=lambda *_args, **_kwargs: "real"))
        self._poner(ventana)
        with conexion_corta.abierta() as cliente:
            captura_cortina.cambiar(
                cliente, (dobles_cortina.NOMBRE_CAPTURA,))
        self.assertEqual(
            dobles_cortina.OBS.ajustes[dobles_cortina.NOMBRE_CAPTURA][
                "method"],
            2)
        tipos = [tipo for tipo, _datos in dobles_cortina.OBS.pedidos]
        self.assertIn("SetInputSettings", tipos)
        for prohibido in ("StartStream", "ToggleStream", "StartRecord",
                          "ToggleRecord"):
            self.assertNotIn(prohibido, tipos)
        self.assertFalse(
            ventana._comando_directo._supervisar("iniciar"))
        self.assertIn("iniciar", dobles_cortina.SUPERVISIONES)

    def test_p5_la_vuelta_repone_la_pantalla_el_gestor_y_la_conexion(self):
        gestor = comando_directo.GestorPanelObs
        conexion = conexion_corta.abierta
        pedir_destino = gui_elegir_destino.pedir_destino
        self._poner()
        self.assertIsNot(comando_directo.GestorPanelObs, gestor)
        self.assertIsNot(conexion_corta.abierta, conexion)
        dobles_cortina.devolver()
        dobles_cortina.devolver()
        self.assertIs(cortina_nvda.cortina_puesta(), False)
        self.assertIs(comando_directo.GestorPanelObs, gestor)
        self.assertIs(conexion_corta.abierta, conexion)
        self.assertIs(gui_elegir_destino.pedir_destino, pedir_destino)

    def test_p5_devolver_no_deja_el_proceso_vivo(self):
        _exigir_el_efecto(self)
        procesos = []
        lanzar = dobles_cortina.subprocess.Popen

        def anotar(*args, **kwargs):
            proceso = lanzar(*args, **kwargs)
            procesos.append(proceso)
            return proceso

        with mock.patch.object(dobles_cortina.subprocess, "Popen",
                               side_effect=anotar):
            dobles_cortina.poner()
            self.addCleanup(dobles_cortina.devolver)
            self.assertEqual(len(procesos), 1)
            self.assertIsNone(procesos[0].poll())
            dobles_cortina.devolver()
        self.assertEqual(procesos[0].poll(), 0)

    def test_p5_preparada_quita_la_cortina_si_falla_a_mitad(self):
        _exigir_el_efecto(self)
        gestor = comando_directo.GestorPanelObs
        conexion = conexion_corta.abierta
        entrada = _entrada("cortina_captura")
        with self.assertRaises(RuntimeError):
            with preparaciones.preparada(_BancoEstados(), entrada):
                self.assertIs(cortina_nvda.cortina_puesta(), True)
                raise RuntimeError("falla a mitad")
        self.assertIs(cortina_nvda.cortina_puesta(), False)
        self.assertIs(comando_directo.GestorPanelObs, gestor)
        self.assertIs(conexion_corta.abierta, conexion)


class TestFichas(unittest.TestCase):

    def test_cierra_la_pregunta_encadenada_con_el_mismo_titulo(self):
        banco = _BancoPreguntas()
        with mock.patch.object(fichas, "time", _Reloj()):
            fichas._cerrar_ventana(banco, "Antes de transmitir")
        self.assertEqual(banco.cerradas, 2)
        self.assertEqual(banco.ventanas(), [])


if __name__ == "__main__":
    unittest.main()
