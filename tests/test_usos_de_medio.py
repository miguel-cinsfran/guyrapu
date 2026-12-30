# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Colecciones de Interacción que apuntan a un medio por su nombre."""

import os
import tempfile
import unittest
from unittest import mock

from guyrapu.capture import programados
from guyrapu.core import paths
from guyrapu.interaction import (
    comandos_guardados, disparadores_guardados, metas_guardadas,
    usos_de_medio)
from tests.rutas_temporales import redirigir_rutas


class TestUsos(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        paths.carpeta_datos().mkdir(parents=True, exist_ok=True)

    def _usos(self, nombre):
        comandos_guardados.guardar(paths.comandos(), [
            {"nombre": "saludo", "medio": nombre},
            {"nombre": "risa", "medio": nombre},
            {"nombre": "otro", "medio": "Otra"}])
        disparadores_guardados.guardar(paths.disparadores(), [
            {"nombre": "alerta", "evento": "regalo", "medio": nombre}])
        programados.guardar(paths.mensajes_programados(), [
            {"nombre": "aviso", "texto": "Hola", "medio": nombre}])
        metas_guardadas.guardar(paths.metas(), [
            {"nombre": "meta", "festejo": nombre}])

    def _campos(self):
        return {
            "comandos": {
                comando["nombre"]: comando["medio"]
                for comando in comandos_guardados.cargar(paths.comandos())
                if comando["nombre"] in ("saludo", "risa", "otro")},
            "disparadores": {
                disparador["nombre"]: disparador["medio"]
                for disparador in disparadores_guardados.cargar(
                    paths.disparadores())},
            "mensajes": {
                mensaje["nombre"]: mensaje["medio"]
                for mensaje in programados.cargar(
                    paths.mensajes_programados())},
            "metas": {
                meta["nombre"]: meta["festejo"]
                for meta in metas_guardadas.cargar(paths.metas())},
        }

    def test_contar_suma_los_cuatro_tipos_por_nombre_exacto(self):
        comandos_guardados.guardar(paths.comandos(), [
            {"nombre": "uno", "medio": " Risa "},
            {"nombre": "dos", "medio": "risa"}])
        disparadores_guardados.guardar(paths.disparadores(), [
            {"nombre": "alerta", "evento": "regalo", "medio": "Risa"}])
        programados.guardar(paths.mensajes_programados(), [
            {"nombre": "aviso", "texto": "Hola", "medio": "Risa"}])
        metas_guardadas.guardar(paths.metas(), [
            {"nombre": "meta", "festejo": "Risa"}])
        self.assertEqual(usos_de_medio.contar("Risa"), 4)
        self.assertEqual(usos_de_medio.contar(" Risa "), 4)
        self.assertEqual(usos_de_medio.contar("risa"), 1)
        self.assertEqual(usos_de_medio.contar(""), 0)

    def test_renombrar_cambia_los_cuatro_tipos_y_la_vuelta_restaura(self):
        self._usos("Risa")
        self.assertEqual(usos_de_medio.contar("Risa"), 5)
        cambiadas = usos_de_medio.renombrar("Risa", "Sonrisa")
        self.assertEqual(set(cambiadas),
                         {"comandos", "disparadores", "mensajes", "metas"})
        self.assertEqual(self._campos(), {
            "comandos": {"saludo": "Sonrisa", "risa": "Sonrisa",
                         "otro": "Otra"},
            "disparadores": {"alerta": "Sonrisa"},
            "mensajes": {"aviso": "Sonrisa"},
            "metas": {"meta": "Sonrisa"}})
        self.assertEqual(usos_de_medio.contar("Risa"), 0)
        self.assertEqual(usos_de_medio.contar("Sonrisa"), 5)
        vuelta = usos_de_medio.renombrar("Sonrisa", "Risa")
        self.assertEqual(set(vuelta),
                         {"comandos", "disparadores", "mensajes", "metas"})
        self.assertEqual(self._campos(), {
            "comandos": {"saludo": "Risa", "risa": "Risa", "otro": "Otra"},
            "disparadores": {"alerta": "Risa"},
            "mensajes": {"aviso": "Risa"},
            "metas": {"meta": "Risa"}})

    def test_renombrar_no_escribe_los_archivos_sin_usos(self):
        comandos_guardados.guardar(paths.comandos(), [
            {"nombre": "saludo", "medio": "Risa"}])
        disparadores_guardados.guardar(paths.disparadores(), [
            {"nombre": "alerta", "evento": "regalo", "medio": "Otra"}])
        programados.guardar(paths.mensajes_programados(), [
            {"nombre": "aviso", "texto": "Hola", "medio": "Otra"}])
        metas_guardadas.guardar(paths.metas(), [
            {"nombre": "meta", "festejo": "Otra"}])
        sin_usos = [paths.disparadores(), paths.mensajes_programados(),
                    paths.metas()]
        for ruta in sin_usos:
            os.utime(ruta, (1_000_000_000, 1_000_000_000))
        antes = {ruta: (ruta.stat().st_mtime_ns, ruta.read_bytes())
                 for ruta in sin_usos}
        cambiadas = usos_de_medio.renombrar("Risa", "Sonrisa")
        self.assertEqual(cambiadas, ["comandos"])
        for ruta in sin_usos:
            self.assertEqual(
                (ruta.stat().st_mtime_ns, ruta.read_bytes()), antes[ruta])

    def test_una_coleccion_que_falla_no_frena_a_las_demas_y_se_registra(self):
        self._usos("Risa")
        with mock.patch.object(disparadores_guardados, "cargar",
                               side_effect=OSError("sin permiso")), \
                mock.patch.object(usos_de_medio.logger, "exception") as log:
            self.assertEqual(usos_de_medio.contar("Risa"), 4)
        self.assertTrue(log.called)
        with mock.patch.object(comandos_guardados, "guardar",
                               side_effect=OSError("disco lleno")), \
                mock.patch.object(usos_de_medio.logger, "exception") as log:
            cambiadas = usos_de_medio.renombrar("Risa", "Sonrisa")
        self.assertEqual(set(cambiadas),
                         {"disparadores", "mensajes", "metas"})
        self.assertTrue(log.called)
        self.assertEqual(self._campos()["comandos"],
                         {"saludo": "Risa", "risa": "Risa", "otro": "Otra"})
        self.assertEqual(self._campos()["metas"], {"meta": "Sonrisa"})


if __name__ == "__main__":
    unittest.main()
