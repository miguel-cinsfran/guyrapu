# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de cuándo una ventana abierta sirve para la entrada siguiente."""

import unittest

from qa.nvda import ventana_abierta, ventanas_app


class TestPuedeReutilizar(unittest.TestCase):

    def _pagina(self, **extra):
        return {
            "nombre": "pagina",
            "menu": "Herramientas > Preferencias",
            "titulo": "Preferencias",
            "primero": "General",
            "pagina": "Una",
            "paginas": ("Una", "Dos", "Tres"),
            **extra,
        }

    def test_dos_paginas_de_la_misma_ventana_se_reutilizan(self):
        una = self._pagina(nombre="una")
        otra = self._pagina(nombre="otra", pagina="Dos")
        self.assertTrue(ventana_abierta.puede_reutilizar(una, otra))

    def test_una_accion_sin_cierre_no_impide_reutilizar(self):
        una = self._pagina(acciones=[{"control": "Cerrar sesión"}])
        otra = self._pagina(nombre="otra", pagina="Dos")
        self.assertTrue(ventana_abierta.puede_reutilizar(una, otra))

    def test_no_se_reutiliza_ante_la_duda_ni_sin_pagina(self):
        base = self._pagina()
        self.assertFalse(ventana_abierta.puede_reutilizar(None, base))
        self.assertFalse(ventana_abierta.puede_reutilizar(base, None))
        sin_pagina = {clave: valor for clave, valor in base.items()
                      if clave != "pagina"}
        self.assertFalse(
            ventana_abierta.puede_reutilizar(base, sin_pagina))
        self.assertFalse(
            ventana_abierta.puede_reutilizar(sin_pagina, base))
        cambios = {
            "menu": "Otro > Menú",
            "titulo": "Otra ventana",
            "paginas": ("Una", "Dos"),
            "pulsar": "Agregar",
            "titulo_menu": "Otra ventana",
            "contestar_cuadro": "Continuar",
            "anuncio_inicial": True,
            "preparar": [],
            "deshacer": [],
            "acciones": [{"gesto": "alt+c", "cierra": True}],
        }
        for clave, valor in cambios.items():
            with self.subTest(clave=clave):
                cambiada = self._pagina(**{clave: valor})
                self.assertFalse(
                    ventana_abierta.puede_reutilizar(base, cambiada))
                self.assertFalse(
                    ventana_abierta.puede_reutilizar(cambiada, base))

    def test_las_paginas_reales_que_se_comparten_estan_nombradas(self):
        entradas = ventanas_app.VENTANAS
        compartidas = [
            (anterior["nombre"], siguiente["nombre"])
            for anterior, siguiente in zip(entradas, entradas[1:])
            if ventana_abierta.puede_reutilizar(anterior, siguiente)]
        self.assertEqual(compartidas, [
            ("palabras", "encuestas"),
            ("encuestas", "preguntas"),
            ("preguntas", "medios"),
            ("preferencias_interfaz", "preferencias_guy"),
            ("preferencias_guy", "preferencias_sonidos"),
            ("preferencias_sonidos", "preferencias_atajos"),
            ("preferencias_atajos", "preferencias_voces"),
            ("preferencias_voces", "preferencias_lectura"),
            ("preferencias_lectura", "preferencias_cola_de_lectura"),
            ("preferencias_cola_de_lectura",
             "preferencias_eventos_del_directo"),
            ("preferencias_eventos_del_directo", "preferencias_filtros"),
            ("preferencias_filtros", "preferencias_estado_f2"),
            ("preferencias_estado_f2", "preferencias_conexion"),
            ("preferencias_conexion", "preferencias_youtube"),
            ("preferencias_youtube", "preferencias_tiktok"),
            ("preferencias_tiktok", "preferencias_inteligencia_artificial"),
            ("preferencias_obs", "preferencias_camara"),
            ("preferencias_camara", "preferencias_reproductor"),
            ("preferencias_reproductor", "preferencias_musica"),
            ("preferencias_musica", "preferencias_descargas"),
        ])


class TestVentanaAbierta(unittest.TestCase):

    def test_recuerda_la_entrada_abierta_y_cuenta_reutilizaciones(self):
        una = {"nombre": "una", "menu": "M", "titulo": "T",
               "pagina": "A", "paginas": ["A", "B"]}
        otra = {**una, "nombre": "otra", "pagina": "B"}
        estado = ventana_abierta.VentanaAbierta()
        self.assertFalse(estado.disponible(una))
        estado.anotar(una)
        self.assertTrue(estado.disponible(otra))
        estado.contar_reutilizacion()
        estado.anotar(otra)
        self.assertEqual(estado.soltar(), otra)
        self.assertIsNone(estado.soltar())
        self.assertFalse(estado.disponible(otra))
        self.assertEqual(estado.reutilizadas, 1)


if __name__ == "__main__":
    unittest.main()
