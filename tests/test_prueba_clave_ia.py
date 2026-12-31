# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la comprobación de clave de IA compartida, sin ventanas."""

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.ai import opciones_ia
from guyrapu.ai import consulta
from guyrapu.ui import prueba_clave_ia


class _Boton:
    def __init__(self):
        self.etiqueta = "Compro&bar clave"

    def SetLabel(self, texto):
        self.etiqueta = texto


class _Espera:
    def __init__(self):
        self.veces = []

    def empezar(self):
        self.veces.append("empezar")

    def terminar(self, sonido):
        self.veces.append(("terminar", sonido))


class _Seccion:
    def __init__(self, clave="clave-valida", revisa=True):
        self.clave = clave
        self.revisa = revisa
        self.revisados = []

    def clave_para_probar(self):
        return self.clave

    def revisar_para_probar(self, clave):
        self.revisados.append(clave)
        return self.revisa


class _Hilo:
    def __init__(self, target, nombre):
        self.target = target
        self.nombre = nombre
        self.iniciado = False

    def start(self):
        self.iniciado = True


class TestPruebaClaveIA(unittest.TestCase):

    def _prueba(self, seccion=None, anuncios=None):
        self.boton = _Boton()
        self.espera = _Espera()
        self.anuncios = anuncios if anuncios is not None else []
        self.ajustes = SimpleNamespace(
            proveedor="gemini", modelo="modelo-uno", direccion="",
            tiempo_espera=12)
        self.prueba = prueba_clave_ia.PruebaClaveIA(
            object(), self.boton, "Compro&bar clave", self.espera,
            seccion or _Seccion(),
            lambda: self.ajustes, lambda: {},
            anunciar=self.anuncios.append)
        return self.prueba

    def _hilo_que_guarda(self):
        creados = []

        def crear(target, nombre):
            hilo = _Hilo(target, nombre)
            creados.append(hilo)
            return hilo

        return creados, mock.patch.object(
            prueba_clave_ia.diagnostico, "crear_hilo",
            side_effect=crear)

    def test_bien_usa_el_pedido_la_espera_el_sonido_y_anuncia(self):
        prueba = self._prueba()
        creados, parche = self._hilo_que_guarda()
        with parche, mock.patch.object(
                prueba_clave_ia.envio_ia, "enviar",
                return_value=mock.Mock()) as enviar, \
                mock.patch.object(
                    prueba_clave_ia.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(
                    prueba_clave_ia._snd, "reproducir") as sonar:
            prueba.probar()
            self.assertEqual(creados[0].nombre, "ProbarClaveIA")
            self.assertTrue(creados[0].iniciado)
            self.assertEqual(self.boton.etiqueta,
                             "Compro&bar clave (probando la clave)")
            self.assertEqual(self.espera.veces, ["empezar"])
            creados[0].target()
        enviar.assert_called_once()
        self.assertEqual(enviar.call_args.args[1], "clave-valida")
        self.assertEqual(enviar.call_args.args[2], 12)
        sonar.assert_called_once_with("listo")
        self.assertEqual(self.espera.veces,
                         ["empezar", ("terminar", None)])
        self.assertEqual(
            self.anuncios[-1],
            opciones_ia.TEXTO_PRUEBA_BIEN.format(modelo="modelo-uno"))
        self.assertEqual(self.boton.etiqueta, "Compro&bar clave")

    def test_mal_suena_error_y_anuncia_la_frase(self):
        prueba = self._prueba()
        creados, parche = self._hilo_que_guarda()
        with parche, mock.patch.object(
                prueba_clave_ia.envio_ia, "enviar",
                side_effect=OSError("sin red")), \
                mock.patch.object(
                    prueba_clave_ia.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(
                    prueba_clave_ia._snd, "reproducir") as sonar:
            prueba.probar()
            creados[0].target()
        sonar.assert_called_once_with("ia_error")
        self.assertEqual(self.anuncios[-1],
                         consulta.texto_de_error(OSError("sin red")))
        self.assertEqual(self.boton.etiqueta, "Compro&bar clave")

    def test_revisar_falso_no_sale_a_la_red_ni_cambia_el_boton(self):
        seccion = _Seccion(revisa=False)
        prueba = self._prueba(seccion)
        with mock.patch.object(
                prueba_clave_ia.diagnostico, "crear_hilo") as crear:
            prueba.probar()
        crear.assert_not_called()
        self.assertEqual(seccion.revisados, ["clave-valida"])
        self.assertEqual(self.boton.etiqueta, "Compro&bar clave")
        self.assertEqual(self.espera.veces, [])

    def test_pulsar_mientras_prueba_anuncia_y_no_repite(self):
        prueba = self._prueba()
        creados, parche = self._hilo_que_guarda()
        with parche, mock.patch.object(
                prueba_clave_ia.wx, "CallAfter"):
            prueba.probar()
            prueba.probar()
        self.assertEqual(len(creados), 1)
        self.assertIn("Probando la clave.", self.anuncios)
        self.assertEqual(self.boton.etiqueta,
                         "Compro&bar clave (probando la clave)")

    def test_invalidar_ignora_el_resultado_de_la_ventana_cerrada(self):
        prueba = self._prueba()
        creados, parche = self._hilo_que_guarda()
        with parche, mock.patch.object(
                prueba_clave_ia.envio_ia, "enviar",
                return_value=mock.Mock()), \
                mock.patch.object(
                    prueba_clave_ia.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(
                    prueba_clave_ia._snd, "reproducir") as sonar:
            prueba.probar()
            prueba.invalidar()
            creados[0].target()
        sonar.assert_not_called()
        self.assertEqual(self.anuncios, [opciones_ia.TEXTO_PROBANDO])


if __name__ == "__main__":
    unittest.main()
