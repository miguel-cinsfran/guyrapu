# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las entradas del carril para las ventanas del menú Ayuda.

No abren ventanas: comprueban la tabla, la preparación, los datos inventados
y que la vuelta reponga cada reemplazo aunque el recorrido falle.
"""

import contextlib
import unittest
from types import SimpleNamespace
from unittest import mock

from qa.nvda import preparaciones, recorrido, ventanas_app, ventanas_principal
from qa.nvda.recorrido import InstrumentoRoto

NOMBRES = ("preparar", "actualizacion")


def _entrada(nombre):
    return next(entrada for entrada in ventanas_app.VENTANAS
                if entrada["nombre"] == nombre)


class _Banco:
    """Ejecuta los estados de preparación como lo hace la sonda."""

    def pedir(self, op, **extra):
        if op == "llamar" and extra.get("metodo") == "carril_estado":
            ventanas_principal.carril_estado(None, extra["args"][0])
        return {"datos": {}}


class TestEntradasDeAyuda(unittest.TestCase):

    def test_la_tabla_tiene_las_dos_entradas_con_su_menu_titulo_y_primero(self):
        esperadas = {
            "preparar": (
                "Ayuda > Asistente de configuración inicial…",
                "Asistente de configuración inicial", "Leer chat"),
            "actualizacion": (
                "Ayuda > Buscar actualizaciones…", "Buscar actualizaciones",
                "Abrir página"),
        }
        for nombre, (menu, titulo, primero) in esperadas.items():
            with self.subTest(nombre=nombre):
                entrada = _entrada(nombre)
                self.assertEqual(entrada["menu"], menu)
                self.assertEqual(entrada["titulo"], titulo)
                self.assertEqual(entrada["primero"], primero)
        self.assertEqual(_entrada("actualizacion").get("valor_variable"),
                         ["Estado"])
        self.assertEqual(
            [entrada["nombre"] for entrada in ventanas_principal.VENTANAS
             if entrada["nombre"] in NOMBRES],
            list(NOMBRES))

    def test_la_validacion_acepta_la_preparacion_de_las_dos_entradas(self):
        for nombre in NOMBRES:
            with self.subTest(nombre=nombre):
                entrada = _entrada(nombre)
                self.assertEqual(entrada["preparar"][0]["clase"], "estado")
                self.assertEqual(entrada["deshacer"][0]["clase"], "estado")
                self.assertIn(entrada["preparar"][0]["nombre"],
                              ventanas_principal.ESTADOS)
                self.assertIn(entrada["deshacer"][0]["nombre"],
                              ventanas_principal.ESTADOS)
                preparaciones.validar(entrada)

    def test_preparar_recorre_cada_paso_con_siguiente_y_sale_con_escape(self):
        from qa.nvda import ventanas_ayuda

        entrada = _entrada("preparar")
        self.assertEqual(entrada["acciones"], [
            {"control": "Siguiente", "espera": "Paso 2 de 8"},
            {"control": "Siguiente", "espera": "Paso 3 de 8"},
            {"control": "Siguiente", "espera": "Paso 4 de 8"},
            {"control": "Siguiente", "espera": "Paso 5 de 8"},
            {"control": "Siguiente", "espera": "Paso 6 de 8"},
            {"control": "Siguiente", "espera": "Paso 7 de 8"},
            {"control": "Omitir", "espera": "Paso 8 de 8"},
            {"gesto": "escape",
             "espera": ventanas_ayuda.ESPERA_PRINCIPAL, "cierra": True},
        ])
        self.assertNotIn("Iniciar", repr(entrada["acciones"]))
        self.assertIn("Enlace del directo o vídeo",
                      entrada["acciones"][-1]["espera"])
        self.assertIsNone(recorrido.ventana_a_cerrar(entrada))

    def test_actualizacion_recorre_y_sale_sin_pulsar_la_accion(self):
        from qa.nvda import ventanas_ayuda

        entrada = _entrada("actualizacion")
        self.assertEqual(entrada["primero"], "Abrir página")
        self.assertEqual(entrada["acciones"], [
            {"gesto": "escape",
             "espera": ventanas_ayuda.ESPERA_PRINCIPAL, "cierra": True},
        ])
        self.assertNotIn("Descargar", repr(entrada["acciones"]))
        self.assertNotIn("Abrir página", repr(entrada["acciones"]))
        self.assertNotIn("Iniciar", repr(entrada["acciones"]))
        self.assertIn("Enlace del directo o vídeo",
                      entrada["acciones"][-1]["espera"])
        self.assertIsNone(recorrido.ventana_a_cerrar(entrada))

    def test_dos_corridas_de_preparar_dan_las_mismas_voces_sin_obs(self):
        from guyrapu.mcp import clientes_equipo
        from guyrapu.obs import obs_lanzador
        from guyrapu.ui import gui_aplicar_preferencias
        from guyrapu.voice import motores
        from qa.nvda import ventanas_ayuda

        entrada = _entrada("preparar")
        estado = entrada["preparar"][0]["nombre"]
        soltar = entrada["deshacer"][0]["nombre"]
        vistos = []
        for voces_pc, obs_pc in (
                (lambda *args, **kwargs: ["Ana", "Beto", "Cris"],
                 lambda: "C:/OBS/obs64.exe"),
                (lambda *args, **kwargs: [], lambda: "")):
            with (mock.patch.object(motores, "listar_voces", voces_pc),
                  mock.patch.object(obs_lanzador, "ruta_obs", obs_pc)):
                originales = (motores.listar_voces, obs_lanzador.ruta_obs,
                              gui_aplicar_preferencias.leer_ajuste)
                ventanas_principal.ESTADOS[estado](None)
                try:
                    marco = SimpleNamespace(
                        _config={"voz": "Voz de esta PC", "motor": "onecore"})
                    vistos.append((
                        motores.listar_voces("sapi"),
                        obs_lanzador.ruta_obs(),
                        tuple(gui_aplicar_preferencias.leer_ajuste(
                            marco, SimpleNamespace(en_memoria=clave))
                            for clave in sorted(
                                ventanas_ayuda.CONFIGURACION)),
                        tuple(clientes_equipo.presentes())))
                finally:
                    ventanas_principal.ESTADOS[soltar](None)
                self.assertIs(motores.listar_voces, originales[0])
                self.assertIs(obs_lanzador.ruta_obs, originales[1])
                self.assertIs(gui_aplicar_preferencias.leer_ajuste,
                              originales[2])
        self.assertEqual(vistos[0], vistos[1])
        self.assertEqual(vistos[0][0], list(ventanas_ayuda.VOCES))
        self.assertEqual(len(set(vistos[0][0])), 2)
        self.assertEqual(vistos[0][1], "")
        esperados = tuple(
            ventanas_ayuda.CONFIGURACION[clave]
            for clave in sorted(ventanas_ayuda.CONFIGURACION))
        self.assertEqual(vistos[0][2], esperados)
        self.assertEqual(vistos[0][3], ("claude_code",))

    def test_el_menu_de_actualizacion_recibe_el_paquete_inventado_sin_red(self):
        from guyrapu.core import novedades
        from guyrapu.ui import gui, gui_actualizar_app
        from qa.nvda import ventanas_ayuda

        entrada = _entrada("actualizacion")
        estado = entrada["preparar"][0]["nombre"]
        soltar = entrada["deshacer"][0]["nombre"]
        vistos = []

        def abrir_original(frame, paquete=None, al_arrancar=False):
            vistos.append((frame, paquete, al_arrancar))

        marco = object()
        with (mock.patch.object(gui_actualizar_app,
                                "abrir_ventana_actualizacion",
                                abrir_original),
              mock.patch.object(novedades, "consultar_con_novedades",
                                side_effect=AssertionError("salió a la red"))):
            ventanas_principal.ESTADOS[estado](None)
            try:
                gui.VentanaPrincipal._on_actualizar_app(marco, None)
            finally:
                ventanas_principal.ESTADOS[soltar](None)
            self.assertIs(gui_actualizar_app.abrir_ventana_actualizacion,
                          abrir_original)
            gui.VentanaPrincipal._on_actualizar_app(marco, None)
        self.assertEqual(vistos[0], (marco, ventanas_ayuda.PAQUETE, False))
        self.assertEqual(vistos[1], (marco, None, False))
        paquete = vistos[0][1]
        self.assertEqual(paquete.version, "99.0.0")
        self.assertEqual(len(paquete.notas.splitlines()), 3)

    def test_actualizacion_hace_fallar_la_descarga_sin_red_ni_firma(self):
        from guyrapu.core import actualizacion, firma_release, red
        from qa.nvda import ventanas_ayuda

        entrada = _entrada("actualizacion")
        estado = entrada["preparar"][0]["nombre"]
        soltar = entrada["deshacer"][0]["nombre"]
        original = actualizacion.descargar_paquete
        bloqueos = [
            mock.patch.object(red, "urlopen",
                              side_effect=AssertionError("salió a la red")),
            mock.patch.object(red, "pedir",
                              side_effect=AssertionError("salió a la red")),
            mock.patch.object(red, "descargar_archivo",
                              side_effect=AssertionError("descargó")),
            mock.patch.object(firma_release, "firma_valida",
                              side_effect=AssertionError("comprobó la firma")),
        ]
        with contextlib.ExitStack() as pila:
            for bloqueo in bloqueos:
                pila.enter_context(bloqueo)
            ventanas_principal.ESTADOS[estado](None)
            try:
                resultado = actualizacion.descargar_paquete(
                    ventanas_ayuda.PAQUETE.url_zip,
                    ventanas_ayuda.PAQUETE.url_firma,
                    "paquete-no-se-baja.zip")
            finally:
                ventanas_principal.ESTADOS[soltar](None)
        self.assertFalse(resultado.correcta)
        self.assertTrue(resultado.motivo)
        self.assertIs(actualizacion.descargar_paquete, original)

    def test_la_vuelta_repone_los_reemplazos_aunque_el_recorrido_falle(self):
        from guyrapu.core import actualizacion
        from guyrapu.mcp import clientes_equipo
        from guyrapu.obs import obs_lanzador
        from guyrapu.ui import gui_aplicar_preferencias, gui_actualizar_app
        from guyrapu.voice import motores

        for nombre in NOMBRES:
            with self.subTest(nombre=nombre):
                entrada = _entrada(nombre)
                antes = (
                    motores.listar_voces, obs_lanzador.ruta_obs,
                    gui_aplicar_preferencias.leer_ajuste,
                    gui_actualizar_app.abrir_ventana_actualizacion,
                    actualizacion.descargar_paquete,
                    clientes_equipo.presentes, clientes_equipo.estado,
                    clientes_equipo.agregar, clientes_equipo.quitar)
                with self.assertRaises(InstrumentoRoto):
                    with preparaciones.preparada(_Banco(), entrada):
                        raise InstrumentoRoto("falló el recorrido")
                despues = (
                    motores.listar_voces, obs_lanzador.ruta_obs,
                    gui_aplicar_preferencias.leer_ajuste,
                    gui_actualizar_app.abrir_ventana_actualizacion,
                    actualizacion.descargar_paquete,
                    clientes_equipo.presentes, clientes_equipo.estado,
                    clientes_equipo.agregar, clientes_equipo.quitar)
                for actual, esperado in zip(despues, antes):
                    self.assertIs(actual, esperado)


if __name__ == "__main__":
    unittest.main()
