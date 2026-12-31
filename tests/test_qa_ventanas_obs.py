# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la lógica pura de la auditoría de las ventanas de OBS.

Solo cubren lo que no necesita la sonda: la comparación de pestañas, los
esperados que faltan en el orden de Tab y la espera de la carga inicial. La
auditoría real de las ventanas la corre el banco.
"""

import importlib.util
import unittest
from pathlib import Path
from unittest import mock

_QA = Path(__file__).resolve().parent.parent / "qa"
_RUTA = _QA / "ventanas_obs.py"
_paquete = importlib.util.spec_from_file_location("ventanas_obs_qa", _RUTA)
ventanas_obs = importlib.util.module_from_spec(_paquete)
_paquete.loader.exec_module(ventanas_obs)


class _Resultado:
    def __init__(self):
        self.fallos = []
        self.notas = []
        self.sin_probar = []

    def no_probado(self, texto):
        self.sin_probar.append(texto)

    def fallo(self, texto):
        self.fallos.append(texto)

    def nota(self, texto):
        self.notas.append(texto)


class _Aplicacion:
    def arbol(self, ventana=None):
        return []


class _AplicacionDePestanas:
    def __init__(self, actual=0):
        self.actual = actual
        self.teclas_llamadas = []

    def pedir(self, op, **_extra):
        if op == "pestanas":
            return {"datos": {"actual": self.actual}}
        return {"datos": {}}

    def esperar_ventana(self, _titulo, segundos=0):
        return {"titulo": "Panel de OBS", "visible": True}

    def teclas(self, *pasos):
        self.teclas_llamadas.append(pasos)
        if pasos == (("tab", ["ctrl"]),):
            self.actual += 1


def _con_obs_en(ruta):
    return mock.patch("guyrapu.obs.obs_lanzador.ruta_obs", return_value=ruta)


class TestAbrirPanel(unittest.TestCase):

    def test_sin_obs_queda_sin_probar_y_no_manda_teclas(self):
        app = _AplicacionDePestanas()
        res = _Resultado()
        with _con_obs_en(""):
            self.assertFalse(ventanas_obs._abrir_panel(app, res))
        self.assertEqual(app.teclas_llamadas, [])
        self.assertEqual(res.fallos, [])
        self.assertIn("no hay OBS instalado", res.sin_probar[0])

    @_con_obs_en("obs64.exe")
    def test_abre_con_ctrl_mayus_o_y_llega_con_ctrl_tab(self, _ruta):
        app = _AplicacionDePestanas()
        res = _Resultado()
        self.assertTrue(ventanas_obs._abrir_panel(app, res))
        self.assertEqual(app.teclas_llamadas,
                         [(("o", ["ctrl", "shift"]),)])
        self.assertTrue(ventanas_obs._ir_a_pestana(
            app, res, ventanas_obs.PESTANA_GRABACION))
        self.assertEqual(app.teclas_llamadas[-4:],
                         [(("tab", ["ctrl"]),)] * 4)
        self.assertEqual(app.actual, ventanas_obs.PESTANA_GRABACION)
        self.assertEqual(res.fallos, [])


class TestDescuadreDePestanas(unittest.TestCase):

    def test_las_seis_en_orden_no_descuidran(self):
        self.assertIsNone(ventanas_obs.descuadre_de_pestanas(
            ["General", "Escena", "Transmisión", "Audio", "Grabación",
             "Perfiles"]))

    def test_una_pestana_de_mas_es_fallo_y_la_nombra(self):
        texto = ventanas_obs.descuadre_de_pestanas(
            ["General", "Escena", "Transmisión", "Audio", "Grabación",
             "Perfiles", "Filtros"])
        self.assertIsNotNone(texto)
        self.assertIn("Filtros", texto)

    def test_una_pestana_de_menos_es_fallo(self):
        texto = ventanas_obs.descuadre_de_pestanas(
            ["General", "Escena", "Transmisión", "Audio"])
        self.assertIsNotNone(texto)

    def test_el_orden_cambiado_es_fallo_y_lo_muestra(self):
        texto = ventanas_obs.descuadre_de_pestanas(
            ["Escena", "General", "Transmisión", "Audio", "Grabación",
             "Perfiles"])
        self.assertIsNotNone(texto)
        self.assertIn("Escena", texto)

    def test_ignora_mayusculas_y_espacios(self):
        self.assertIsNone(ventanas_obs.descuadre_de_pestanas(
            [" general ", "Escena", "transmisión", "AUDIO", "Grabación",
             "Perfiles"]))


class TestFaltanEnTab(unittest.TestCase):

    def test_lo_que_esta_no_falta(self):
        orden = ["Choice: &Escena", "Button: Cambiar escena"]
        self.assertEqual(
            ventanas_obs.faltan_en_tab(("Escena", "Cambiar escena"), orden),
            [])

    def test_la_marca_de_mnemonico_no_esconde_el_esperado(self):
        orden = ["Choice: &Escena", "Button: &Fuente"]
        self.assertEqual(
            ventanas_obs.faltan_en_tab(("Escena", "Fuente"), orden), [])

    def test_la_marca_de_mnemonico_en_medio_tampoco_lo_esconde(self):
        orden = ["Button: Cambiar e&scena"]
        self.assertEqual(
            ventanas_obs.faltan_en_tab(("Cambiar escena",), orden), [])

    def test_lo_que_no_esta_se_informa_por_su_nombre(self):
        self.assertEqual(
            ventanas_obs.faltan_en_tab(
                ("Escena", "Audio"), ["Choice: &Escena"]),
            ["Audio"])


class TestOrdenDeTransmision(unittest.TestCase):

    def test_los_cuatro_botones_estan_en_orden(self):
        self.assertIsNone(ventanas_obs.orden_de_transmision([
            "Button: Transmitir en directo",
            "Button: Probar equipo…",
            "Button: Probar conexión…",
            "Button: Restream…"]))

    def test_el_recorrido_circular_sigue_en_orden(self):
        self.assertIsNone(ventanas_obs.orden_de_transmision([
            "Button: Probar equipo…",
            "Button: Probar conexión…",
            "Button: Restream…",
            "Button: Transmitir en directo"]))

    def test_el_orden_cambiado_es_fallo_y_lo_muestra(self):
        texto = ventanas_obs.orden_de_transmision([
            "Button: Transmitir en directo",
            "Button: Probar conexión…",
            "Button: Probar equipo…",
            "Button: Restream…"])
        self.assertIsNotNone(texto)
        self.assertIn("probar conexión…", texto)

    def test_la_marca_de_mnemonico_no_cambia_el_orden(self):
        self.assertIsNone(ventanas_obs.orden_de_transmision([
            "Button: Transm&itir en directo",
            "Button: Probar e&quipo…", "Button: Probar co&nexión…",
            "Button: Re&stream…"]))


class TestEsperadosDePestana(unittest.TestCase):

    def test_cada_pestana_suma_cerrar(self):
        for nombre in ventanas_obs.PESTANAS_OBS:
            esperados = ventanas_obs.esperados_de_pestana(nombre)
            self.assertIn("Cerrar", esperados)
            self.assertNotIn("Ayuda", esperados)

    def test_transmision_pide_sus_controles(self):
        esperados = ventanas_obs.esperados_de_pestana("Transmisión")
        self.assertNotIn("Transmitir a", esperados)
        self.assertNotIn("Usuario de TikTok", esperados)
        self.assertIn("Transmitir en directo", esperados)
        self.assertIn("Probar equipo…", esperados)
        self.assertIn("Probar conexión…", esperados)
        self.assertIn("Restream…", esperados)
        self.assertNotIn("Estado", esperados)
        self.assertNotIn("Actualizar estado", esperados)
        self.assertNotIn("Escena…", esperados)
        self.assertNotIn("Grabación…", esperados)
        self.assertNotIn("Mostrar OBS", esperados)

    def test_escena_pide_agregar_fuente(self):
        esperados = ventanas_obs.esperados_de_pestana("Escena")
        self.assertIn("Agregar fuente", esperados)

    def test_audio_pide_sus_fuentes_y_acciones(self):
        esperados = ventanas_obs.esperados_de_pestana("Audio")
        self.assertEqual(esperados, (
            "Fuentes de audio", "Silenciar", "Escuchar",
            "Elegir micrófono", "Probar nivel", "Filtros", "Cerrar"))

    def test_grabacion_pide_sus_botones_y_su_lista(self):
        esperados = ventanas_obs.esperados_de_pestana("Grabación")
        self.assertIn("Iniciar grabación", esperados)
        self.assertIn("Grabaciones y clips", esperados)
        self.assertNotIn("Estado", esperados)
        self.assertNotIn("Actualizar estado", esperados)
        self.assertNotIn("Escena…", esperados)
        self.assertNotIn("Grabaciones…", esperados)

    def test_perfiles_pide_su_lista_y_sus_acciones(self):
        esperados = ventanas_obs.esperados_de_pestana("Perfiles")
        for nombre in ("Perfiles de OBS", "Usar este perfil",
                       "Editar ajustes…", "Nuevo…", "Más acciones",
                       "Eliminar", "Cerrar"):
            with self.subTest(nombre=nombre):
                self.assertIn(nombre, esperados)

    def test_general_pide_estado_actualizar_mostrar_y_cerrar_obs(self):
        esperados = ventanas_obs.esperados_de_pestana("General")
        for nombre in ("Estado", "Actualizar estado", "Mostrar OBS",
                       "Cerrar OBS"):
            with self.subTest(nombre=nombre):
                self.assertIn(nombre, esperados)
        for nombre in ("Probar equipo…", "Probar conexión…"):
            with self.subTest(nombre=nombre):
                self.assertNotIn(nombre, esperados)

    def test_transmision_pide_probar_la_conexion(self):
        self.assertIn("Probar conexión…",
                      ventanas_obs.esperados_de_pestana("Transmisión"))
        self.assertNotIn("Probar conexión…",
                         ventanas_obs.esperados_de_pestana("General"))


class TestEsperarHabilitado(unittest.TestCase):

    def test_si_no_se_habilita_nombra_el_control(self):
        res = _Resultado()
        sin_habilitar = lambda controles, nombres: list(nombres)
        self.assertFalse(ventanas_obs.esperar_habilitado(
            _Aplicacion(), sin_habilitar, "Cambiar escena", 0.0, res))
        self.assertTrue(res.fallos)
        self.assertIn("Cambiar escena", res.fallos[0])
        self.assertIn("no se habilitó", res.fallos[0])

    def test_si_se_habilita_no_hay_fallo(self):
        res = _Resultado()
        habilitado = lambda controles, nombres: []
        self.assertTrue(ventanas_obs.esperar_habilitado(
            _Aplicacion(), habilitado, "Cambiar escena", 0.0, res))
        self.assertEqual(res.fallos, [])


if __name__ == "__main__":
    unittest.main()
