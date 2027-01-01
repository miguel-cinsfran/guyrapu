# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la selección de ventanas por nombre, grupo y comodín."""

import contextlib
import io
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

from qa.nvda import correr, seleccion, ventanas_app


def _entrada(nombre, grupo=None):
    datos = {"nombre": nombre, "menu": "X > Y", "titulo": nombre,
             "primero": "Uno"}
    if grupo is not None:
        datos["grupo"] = grupo
    return datos


class TestGrupos(unittest.TestCase):

    def test_el_grupo_sale_del_nombre_cuando_no_se_declara(self):
        self.assertEqual(seleccion.grupo_de(_entrada("preferencias")),
                         "preferencias")
        self.assertEqual(seleccion.grupo_de(_entrada("preferencias_obs")),
                         "preferencias")
        self.assertEqual(seleccion.grupo_de(_entrada("interaccion")),
                         "ventanas")
        self.assertEqual(seleccion.grupo_de(
            _entrada("principal", "principal")), "principal")

    def test_las_entradas_de_hoy_derivan_su_grupo_sin_editarlas(self):
        for entrada in ventanas_app.VENTANAS:
            with self.subTest(entrada=entrada["nombre"]):
                if entrada["nombre"].startswith("principal"):
                    self.assertEqual(seleccion.grupo_de(entrada), "principal")
                    self.assertEqual(entrada.get("grupo"), "principal")
                else:
                    self.assertNotIn("grupo", entrada)
                    esperado = ("preferencias"
                                if entrada["nombre"].startswith(
                                    "preferencias") else "ventanas")
                    self.assertEqual(seleccion.grupo_de(entrada), esperado)


class TestSeleccion(unittest.TestCase):

    ENTRADAS = (
        _entrada("preferencias", None),
        _entrada("preferencias_interfaz"),
        _entrada("comandos"),
        _entrada("obs"),
        _entrada("principal", "principal"),
    )

    def _args(self, ventana=None, grupo=None, **extra):
        return SimpleNamespace(ventana=ventana, grupo=grupo, **extra)

    def test_sin_pedido_devuelve_todas_en_el_orden_de_la_tabla(self):
        elegidas = seleccion.elegir(self.ENTRADAS, self._args())
        self.assertEqual([e["nombre"] for e in elegidas],
                         ["preferencias", "preferencias_interfaz",
                          "comandos", "obs", "principal"])

    def test_por_nombre_respeta_el_orden_pedido(self):
        elegidas = seleccion.elegir(
            self.ENTRADAS, self._args(ventana=["obs", "comandos"]))
        self.assertEqual([e["nombre"] for e in elegidas],
                         ["obs", "comandos"])

    def test_por_grupo_uno_o_mas_y_sin_repetir(self):
        elegidas = seleccion.elegir(
            self.ENTRADAS,
            self._args(grupo=["preferencias", "principal", "preferencias"]))
        self.assertEqual([e["nombre"] for e in elegidas],
                         ["preferencias", "preferencias_interfaz",
                          "principal"])

    def test_por_comodin_sigue_el_orden_de_la_tabla(self):
        elegidas = seleccion.elegir(
            self.ENTRADAS, self._args(ventana=["preferencias_*"]))
        self.assertEqual([e["nombre"] for e in elegidas],
                         ["preferencias_interfaz"])

    def test_nombre_grupo_y_comodin_se_suman_sin_repetir(self):
        elegidas = seleccion.elegir(
            self.ENTRADAS,
            self._args(ventana=["obs", "comandos"],
                       grupo=["preferencias", "principal"]))
        self.assertEqual([e["nombre"] for e in elegidas],
                         ["obs", "comandos", "preferencias",
                          "preferencias_interfaz", "principal"])
        otras = seleccion.elegir(
            self.ENTRADAS,
            self._args(ventana=["obs", "preferencias"],
                       grupo=["ventanas"]))
        self.assertEqual([e["nombre"] for e in otras],
                         ["obs", "preferencias", "comandos"])

    def test_un_nombre_que_no_existe_dice_que_hay_parecido(self):
        with self.assertRaises(correr.InstrumentoRoto) as capturado:
            seleccion.elegir(self.ENTRADAS,
                             self._args(ventana=["preferencia"]))
        mensaje = str(capturado.exception)
        self.assertIn("preferencia", mensaje)
        self.assertIn("preferencias", mensaje)

    def test_un_comodin_que_no_coincide_dice_que_hay_parecido(self):
        with self.assertRaises(correr.InstrumentoRoto) as capturado:
            seleccion.elegir(self.ENTRADAS,
                             self._args(ventana=["preferencia_*"]))
        mensaje = str(capturado.exception)
        self.assertIn("preferencia_*", mensaje)
        self.assertIn("preferencias", mensaje)

    def test_un_grupo_que_no_existe_dice_que_hay_parecido(self):
        with self.assertRaises(correr.InstrumentoRoto) as capturado:
            seleccion.elegir(self.ENTRADAS,
                             self._args(grupo=["preferencia"]))
        mensaje = str(capturado.exception)
        self.assertIn("preferencia", mensaje)
        self.assertIn("preferencias", mensaje)


class TestLista(unittest.TestCase):

    def test_lista_imprime_nombre_y_grupo_sin_tablas_y_no_toca_la_app(self):
        salida = io.StringIO()
        with (
            mock.patch.object(correr, "ejecutar") as ejecutar,
            mock.patch.object(correr.nvda_local, "cerrar") as cerrar,
            contextlib.redirect_stdout(salida),
        ):
            codigo = correr.main(["--lista", "--grupo", "principal"])
        self.assertEqual(codigo, 0)
        self.assertEqual(
            salida.getvalue().splitlines(),
            ["principal: principal",
             "principal_youtube: principal",
             "principal_dos_redes: principal",
             "principal_comentarios_sin_clave: principal",
             "principal_comentarios: principal",
             "principal_comentarios_cerrados: principal",
             "principal_informacion: principal"])
        ejecutar.assert_not_called()
        cerrar.assert_not_called()

    def test_lista_corre_tambien_sin_prism_o_nvda(self):
        salida = io.StringIO()
        with (
            mock.patch.dict(sys.modules, {"prism": None}),
            mock.patch.object(correr, "ejecutar") as ejecutar,
            contextlib.redirect_stdout(salida),
        ):
            codigo = correr.main(["--lista", "--ventana", "principal"])
        self.assertEqual(codigo, 0)
        self.assertEqual(salida.getvalue().splitlines(),
                         ["principal: principal"])
        ejecutar.assert_not_called()

    def test_lista_sin_filtros_saca_todas_las_ventanas(self):
        salida = io.StringIO()
        with (mock.patch.object(correr, "ejecutar") as ejecutar,
              contextlib.redirect_stdout(salida)):
            codigo = correr.main(["--lista"])
        self.assertEqual(codigo, 0)
        lineas = salida.getvalue().splitlines()
        self.assertEqual(len(lineas), len(ventanas_app.VENTANAS))
        self.assertEqual(lineas[-11:], [
            "principal: principal",
            "principal_youtube: principal",
            "principal_dos_redes: principal",
            "principal_comentarios_sin_clave: principal",
            "principal_comentarios: principal",
            "principal_comentarios_cerrados: principal",
            "principal_informacion: principal",
            "chat_buscar: ventanas",
            "chat_participacion: ventanas",
            "directo_sin_finalizar: ventanas",
            "cortina_captura: ventanas"])
        self.assertNotIn("\t", salida.getvalue())
        ejecutar.assert_not_called()


class TestArgumentos(unittest.TestCase):

    def test_grupo_y_ventana_llegan_a_los_argumentos(self):
        with mock.patch.object(correr, "ejecutar", return_value=0) as ejecutar:
            codigo = correr.main(["--app", "--grupo", "principal",
                                  "preferencias", "--ventana", "obs"])
        self.assertEqual(codigo, 0)
        args = ejecutar.call_args.args[0]
        self.assertEqual(args.grupo, ["principal", "preferencias"])
        self.assertEqual(args.ventana, ["obs"])


if __name__ == "__main__":
    unittest.main()
