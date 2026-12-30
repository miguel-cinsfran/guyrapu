# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la entrada del carril para el aviso de directo sin finalizar.

No abren ventanas: comprueban la tabla, la lectura de lo que dice NVDA al
abrir, la preparación y vuelta atrás sobre una carpeta temporal y el nombre
actual de la página Voces.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import paths
from guyrapu.ui import gui_cierre, gui_directo_huerfano
from guyrapu.youtube import fin_pendiente, finalizar_aparte
from qa.nvda import (
    dobles_cierre, preparaciones, recorrido, transcripcion, ventanas_app,
    ventanas_cierre, ventanas_principal)
from tests.rutas_temporales import redirigir_rutas

ESPERA = "Enlace del directo o vídeo"
MENSAJE = (
    "El directo de YouTube sigue abierto porque no hay conexión. "
    "Guyrapu lo finalizará solo cuando vuelva la conexión, aunque la "
    "aplicación esté cerrada.")


def _entrada(nombre):
    return next(entrada for entrada in ventanas_app.VENTANAS
                if entrada["nombre"] == nombre)


class _BancoEstados:
    """Ejecuta los estados como lo hace la sonda, en este mismo proceso."""

    def __init__(self, ventana):
        self._ventana = ventana

    def pedir(self, op, **extra):
        if op == "llamar" and extra.get("metodo") == "carril_estado":
            ventanas_principal.carril_estado(
                self._ventana, extra["args"][0])
        return {"datos": {}}


class TestEntrada(unittest.TestCase):

    def test_p1_abre_el_aviso_al_salir_y_el_foco_queda_en_aceptar(self):
        entrada = _entrada("directo_sin_finalizar")
        self.assertEqual(entrada["menu"], "Archivo > Salir")
        self.assertEqual(entrada["titulo"], "Directo sin finalizar")
        self.assertEqual(entrada["primero"], "Aceptar")
        self.assertEqual(
            entrada["preparar"],
            [{"clase": "estado", "nombre": dobles_cierre.ESTADO}])
        self.assertEqual(
            entrada["deshacer"],
            [{"clase": "estado", "nombre": dobles_cierre.SOLTAR}])
        self.assertIn(dobles_cierre.ESTADO, ventanas_principal.ESTADOS)
        self.assertIn(dobles_cierre.SOLTAR, ventanas_principal.ESTADOS)
        preparaciones.validar(entrada)
        accion = entrada["acciones"][-1]
        self.assertEqual(accion["control"], "Aceptar")
        self.assertEqual(accion["gesto"], "enter")
        self.assertEqual(accion["espera"], ESPERA)
        self.assertTrue(accion["cierra"])
        self.assertIsNone(recorrido.ventana_a_cerrar(entrada))

    def test_p1_lee_el_texto_entero_al_abrir_y_el_foco_en_aceptar(self):
        entrada = _entrada("directo_sin_finalizar")
        habla = {"tipo": "habla",
                 "texto": f"Directo sin finalizar diálogo {MENSAJE} "
                          "Aceptar botón Alt+a",
                 "partes": ["Directo sin finalizar", "diálogo", MENSAJE,
                            "Aceptar", "botón", "Alt+a"]}
        cliente = mock.Mock()
        cliente.foco_completo.return_value = {
            "foco": {"nombre": "Aceptar", "rol_nombre": "BUTTON"}}
        cliente.desde.return_value = [habla]
        orden = []

        def marcar():
            orden.append("marca")
            return 4

        def abrir(_banco, _entrada):
            orden.append("abrir")

        cliente.marca.side_effect = marcar
        with (
            mock.patch("qa.nvda.app._abrir_entrada", side_effect=abrir),
            mock.patch.object(recorrido, "_esperar_silencio"),
        ):
            apertura = ventanas_cierre.abrir(None, entrada, cliente)
        self.assertEqual(orden, ["marca", "abrir"])
        self.assertEqual(apertura["habla"], [habla])
        self.assertEqual(apertura["foco"]["nombre"], "Aceptar")
        self.assertIn(MENSAJE,
                      transcripcion.texto({"pasos": [apertura]}))
        with mock.patch.object(
                recorrido, "conducir",
                return_value={"pasos": [{"tecla": "tab"}]}):
            datos = ventanas_cierre.conducir(
                cliente, {"nombre": "directo_sin_finalizar"}, apertura)
        self.assertEqual(datos["pasos"][0], apertura)
        self.assertEqual(len(datos["pasos"]), 2)

    def test_las_demas_entradas_abren_como_siempre_sin_leer_apertura(self):
        entrada = _entrada("preferencias")
        cliente = mock.Mock()
        with mock.patch("qa.nvda.app._abrir_entrada") as abrir:
            self.assertIsNone(
                ventanas_cierre.abrir(None, entrada, cliente))
        cliente.marca.assert_not_called()
        abrir.assert_called_once_with(None, entrada)


class TestEstado(unittest.TestCase):

    def test_p2_prepara_y_deshace_sin_pendientes_ni_cierre_real(self):
        with tempfile.TemporaryDirectory() as base:
            with redirigir_rutas(Path(base)):
                self._correr_caso(False)
                self._correr_caso(True)

    def _correr_caso(self, falla):
        entrada = _entrada("directo_sin_finalizar")
        marco = SimpleNamespace(_apagando=False)
        original_apagar = gui_cierre.apagar
        original_consultar = gui_directo_huerfano._consultar
        lanzar = mock.Mock(side_effect=AssertionError("lanzó aparte"))
        youtube = mock.Mock(side_effect=AssertionError("llamó a YouTube"))
        preguntar = mock.Mock(side_effect=AssertionError("preguntó salida"))
        avisar = mock.Mock()
        evento = SimpleNamespace(CanVeto=lambda: True, Veto=lambda: None)
        with (
            mock.patch.object(finalizar_aparte, "lanzar", lanzar),
            mock.patch("urllib.request.urlopen", youtube),
            mock.patch.object(gui_cierre.confirmar, "preguntar", preguntar),
            mock.patch.object(gui_cierre.confirmar, "avisar", avisar),
        ):
            with (self.assertRaises(RuntimeError) if falla
                  else contextlib.nullcontext()):
                with preparaciones.preparada(
                        _BancoEstados(marco), entrada):
                    pendientes = fin_pendiente.leer(paths.fin_pendiente())
                    self.assertEqual(
                        [item["id"] for item in pendientes],
                        [dobles_cierre.ID_PENDIENTE])
                    self.assertIsNot(gui_cierre.apagar, original_apagar)
                    self.assertIsNot(gui_directo_huerfano._consultar,
                                     original_consultar)
                    self.assertTrue(marco._cerrar_sin_preguntar)
                    gui_directo_huerfano._consultar(marco)
                    if falla:
                        raise RuntimeError("falla en el medio")
                    gui_cierre.on_close(marco, evento)
                    avisar.assert_called_once_with(
                        marco, MENSAJE, "Directo sin finalizar", "Aceptar")
                    preguntar.assert_not_called()
                    lanzar.assert_not_called()
                    youtube.assert_not_called()
        self.assertEqual(fin_pendiente.leer(paths.fin_pendiente()), [])
        self.assertIs(gui_cierre.apagar, original_apagar)
        self.assertIs(gui_directo_huerfano._consultar, original_consultar)
        self.assertFalse(hasattr(marco, "_cerrar_sin_preguntar"))
        lanzar.assert_not_called()
        youtube.assert_not_called()


class TestPreferenciasVoces(unittest.TestCase):

    def test_p3_preferencias_voces_espera_motor_de_voz(self):
        entrada = _entrada("preferencias_voces")
        self.assertEqual(entrada["primero"], "Motor de voz")


if __name__ == "__main__":
    unittest.main()
