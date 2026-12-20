# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los diseños propios del chat en el vídeo."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import paths, rutas_escena


def _ruta(tmp):
    return Path(tmp) / "disenos_chat_propios.json"


def _crear(ruta, nombre="Azul", descripcion="Fondo azul con letra clara",
           base="tarjetas", valores=None):
    from guyrapu.obs import disenos_chat_propios as propios
    return propios.crear(ruta, nombre, descripcion, base, valores or {})


class TestTablaDeValores(unittest.TestCase):

    def test_p1_la_tabla_declara_cada_valor_su_tipo_y_su_variable(self):
        from guyrapu.obs import disenos_chat_propios as propios

        nombres = [valor.nombre for valor in propios.VALORES]
        self.assertEqual(nombres, [
            "fondo", "opacidad_fondo", "radio", "letra", "letra_nombre",
            "color_texto", "color_nombre", "contorno", "color_contorno",
            "inicial", "plataforma", "sombra_caja", "color_destacado",
            "fondo_destacado"])
        por_nombre = {valor.nombre: valor for valor in propios.VALORES}
        self.assertEqual(por_nombre["radio"].tipo, "entero")
        self.assertEqual((por_nombre["radio"].minimo,
                          por_nombre["radio"].maximo), (0, 40))
        self.assertEqual(por_nombre["letra"].variables, ("--cuerpo",))
        self.assertEqual(por_nombre["color_nombre"].opciones, ("persona",))
        self.assertEqual(por_nombre["contorno"].variables,
                         ("--txt-sombra", "--nom-sombra"))
        self.assertEqual(propios.VARIABLES, (
            "--msg-fondo", "--radio", "--cuerpo", "--nombre", "--txt-color",
            "--nom-color", "--txt-sombra", "--nom-sombra", "--av-display",
            "--msg-columnas", "--eti-display", "--msg-sombra", "--oro",
            "--dona-fondo"))


class TestFronteraDelArchivo(unittest.TestCase):

    def test_p2_la_ruta_cuelga_de_la_carpeta_de_datos(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            with mock.patch.object(paths, "carpeta_datos", return_value=datos):
                self.assertEqual(rutas_escena.disenos_chat_propios(),
                                 datos / "disenos_chat_propios.json")

    def test_p2_un_archivo_que_no_existe_da_la_lista_vacia(self):
        from guyrapu.obs import disenos_chat_propios as propios

        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(propios.cargar(_ruta(tmp)), [])

    def test_p2_un_archivo_roto_da_lista_vacia_y_deja_registro(self):
        from guyrapu.obs import disenos_chat_propios as propios

        with tempfile.TemporaryDirectory() as tmp:
            ruta = _ruta(tmp)
            ruta.write_text("{ esto no es json", encoding="utf-8")
            with self.assertLogs(diagnosticos_logger(), level="WARNING") as registros:
                self.assertEqual(propios.cargar(ruta), [])
            self.assertTrue(registros.output)
            self.assertEqual(ruta.read_text(encoding="utf-8"),
                             "{ esto no es json")

    def test_p2_guardar_recargar_desde_disco_devuelve_lo_mismo(self):
        from guyrapu.obs import disenos_chat_propios as propios

        with tempfile.TemporaryDirectory() as tmp:
            ruta = _ruta(tmp)
            clave, motivo = _crear(ruta, valores={"radio": 20,
                                                  "color_texto": "#FFFFFF"})
            self.assertEqual(motivo, "")
            self.assertTrue(clave.startswith("propio-"))
            recargados = propios.cargar(ruta)
            self.assertEqual(len(recargados), 1)
            self.assertEqual(recargados[0]["valores"],
                             {"radio": 20, "color_texto": "#FFFFFF"})
            self.assertEqual(recargados[0]["nombre"], "Azul")
            self.assertEqual(recargados[0]["base"], "tarjetas")
            self.assertTrue(recargados[0]["descripcion"])


def diagnosticos_logger():
    from guyrapu.obs import disenos_chat_propios as propios
    return propios.logger


class TestCrear(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = _ruta(self.tmp.name)

    def test_p3_nombre_vacio(self):
        clave, motivo = _crear(self.ruta, nombre="   ")
        self.assertIsNone(clave)
        self.assertIn("nombre", motivo)

    def test_p3_descripcion_vacia(self):
        clave, motivo = _crear(self.ruta, descripcion="")
        self.assertIsNone(clave)
        self.assertIn("descripción", motivo)

    def test_p3_nombre_repetido_ignora_mayusculas_y_cuenta_los_de_fabrica(self):
        _crear(self.ruta, nombre="Azul")
        clave, motivo = _crear(self.ruta, nombre="  aZuL ")
        self.assertIsNone(clave)
        self.assertIn("Azul", motivo)
        clave, motivo = _crear(self.ruta, nombre="Tarjetas")
        self.assertIsNone(clave)
        self.assertIn("Tarjetas", motivo)

    def test_p3_base_que_no_es_de_fabrica(self):
        clave, motivo = _crear(self.ruta, base="propio-1")
        self.assertIsNone(clave)
        self.assertIn("base", motivo)

    def test_p3_valor_desconocido(self):
        clave, motivo = _crear(self.ruta, valores={"no_existe": 1})
        self.assertIsNone(clave)
        self.assertIn("no_existe", motivo)

    def test_p3_valor_fuera_de_rango_y_de_tipo(self):
        for valores in ({"radio": 41}, {"radio": -1}, {"radio": 3.5},
                        {"inicial": "si"}, {"fondo": "blanco"}):
            with self.subTest(valores=valores):
                clave, motivo = _crear(self.ruta, valores=valores)
                self.assertIsNone(clave)
                self.assertTrue(motivo)

    def test_p3_no_rechaza_por_contraste(self):
        clave, motivo = _crear(
            self.ruta, valores={"color_texto": "#FFFFFF",
                                "fondo": "#FFFFFF", "opacidad_fondo": 100})
        self.assertEqual(motivo, "")
        self.assertTrue(clave)

    def test_p4_la_clave_es_estable_y_no_se_reutiliza(self):
        primera, _ = _crear(self.ruta, nombre="Uno")
        segunda, _ = _crear(self.ruta, nombre="Dos")
        self.assertNotEqual(primera, segunda)
        from guyrapu.obs import disenos_chat_propios as propios
        self.assertEqual(propios.renombrar(self.ruta, primera, "Otro"), "")
        guardados = propios.cargar(self.ruta)
        self.assertEqual([d["clave"] for d in guardados], [primera, segunda])
        self.assertEqual(guardados[0]["nombre"], "Otro")
        self.assertEqual(propios.eliminar(self.ruta, primera), "")
        tercera, _ = _crear(self.ruta, nombre="Tres")
        self.assertNotIn(tercera, (primera, segunda))


class TestCambiarYEliminar(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = _ruta(self.tmp.name)
        self.clave, _ = _crear(self.ruta)

    def test_p3_cambiar_rechaza_valor_ma_y_acepta_los_demas(self):
        from guyrapu.obs import disenos_chat_propios as propios

        self.assertTrue(propios.cambiar(self.ruta, self.clave,
                                        {"letra": 49}))
        self.assertEqual(propios.cambiar(self.ruta, self.clave,
                                        {"letra": 18}), "")
        guardados = propios.cargar(self.ruta)
        self.assertEqual(guardados[0]["valores"], {"letra": 18})

    def test_p3_renombrar_rechaza_nombre_vacio_y_repetido(self):
        from guyrapu.obs import disenos_chat_propios as propios

        self.assertIn("nombre", propios.renombrar(self.ruta, self.clave, ""))
        self.assertIn("Burbujas", propios.renombrar(
            self.ruta, self.clave, "Burbujas"))

    def test_p9_cambiar_acepta_descripcion_opcional_y_no_acepta_vacia(self):
        from guyrapu.obs import disenos_chat_propios as propios

        self.assertEqual(propios.cambiar(
            self.ruta, self.clave, {"letra": 18}, "Primera"), "")
        self.assertEqual(
            propios.cargar(self.ruta)[0]["descripcion"], "Primera")
        self.assertEqual(propios.cambiar(
            self.ruta, self.clave, {"letra": 20}), "")
        self.assertEqual(
            propios.cargar(self.ruta)[0]["descripcion"], "Primera")
        motivo = propios.cambiar(
            self.ruta, self.clave, {"letra": 22}, "   ")
        self.assertIn("descripción", motivo)
        guardados = propios.cargar(self.ruta)
        self.assertEqual(guardados[0]["descripcion"], "Primera")
        self.assertEqual(guardados[0]["valores"], {"letra": 20})
        self.assertEqual(propios.cambiar(
            self.ruta, self.clave, {"letra": 22}, "Última"), "")
        self.assertEqual(
            propios.cargar(self.ruta)[0]["descripcion"], "Última")

    def test_p3_clave_inexistente_en_cambiar_renombrar_y_eliminar(self):
        from guyrapu.obs import disenos_chat_propios as propios

        for accion in (lambda: propios.cambiar(self.ruta, "propio-99", {}),
                       lambda: propios.renombrar(self.ruta, "propio-99", "Otro"),
                       lambda: propios.eliminar(self.ruta, "propio-99")):
            with self.subTest(accion=accion):
                motivo = accion()
                self.assertTrue(motivo)
                self.assertIn("clave", motivo)

    def test_p4_eliminar_no_toca_los_demas(self):
        from guyrapu.obs import disenos_chat_propios as propios

        otra, _ = _crear(self.ruta, nombre="Otro")
        self.assertEqual(propios.eliminar(self.ruta, self.clave), "")
        self.assertEqual([d["clave"] for d in propios.cargar(self.ruta)],
                         [otra])


class TestVariablesDeLaPagina(unittest.TestCase):

    def test_p6_fondo_y_opacidad_van_juntos_como_rgba(self):
        from guyrapu.obs import disenos_chat_propios as propios

        variables = propios.variables_para("tarjetas", {
            "fondo": "#1A2022", "opacidad_fondo": 50})
        self.assertEqual(variables["--msg-fondo"], "rgba(26, 32, 34, 0.5)")

    def test_p6_el_complemento_sale_de_la_base(self):
        from guyrapu.obs import disenos_chat_propios as propios

        self.assertIn("255, 255, 255", propios.variables_para(
            "burbujas", {"opacidad_fondo": 80})["--msg-fondo"])
        self.assertIn("26, 32, 34", propios.variables_para(
            "tarjetas", {"opacidad_fondo": 80})["--msg-fondo"])
        self.assertTrue(propios.variables_para(
            "subtitulos", {"fondo": "#FFFFFF"})["--msg-fondo"].endswith(", 0)"))

    def test_p6_color_persona_quita_la_variable_y_el_contorno_va_a_las_dos(self):
        from guyrapu.obs import disenos_chat_propios as propios

        variables = propios.variables_para("tarjetas", {
            "color_nombre": "persona", "contorno": 2,
            "color_contorno": "#000000"})
        self.assertNotIn("--nom-color", variables)
        self.assertEqual(variables["--txt-sombra"], variables["--nom-sombra"])
        self.assertEqual(variables["--txt-sombra"].count("#000000"), 8)
        self.assertEqual(propios.variables_para(
            "tarjetas", {"contorno": 0, "color_contorno": "#000000"})
            ["--txt-sombra"], "none")

    def test_p6_cada_variable_que_sale_esta_en_la_lista_cerrada(self):
        from guyrapu.obs import disenos_chat_propios as propios

        valores = {valor.nombre: None for valor in propios.VALORES}
        valores.update({"fondo": "#123456", "opacidad_fondo": 50,
                        "radio": 8, "letra": 20, "letra_nombre": 14,
                        "color_texto": "#FFFFFF", "color_nombre": "#ABCDEF",
                        "contorno": 1, "color_contorno": "#000000",
                        "inicial": True, "plataforma": False,
                        "sombra_caja": True, "color_destacado": "#E0AE4E",
                        "fondo_destacado": "#123456"})
        variables = propios.variables_para("tarjetas", valores)
        self.assertTrue(set(variables).issubset(set(propios.VARIABLES)))
        self.assertEqual(variables["--radio"], "8px")
        self.assertEqual(variables["--cuerpo"], "20px")
        self.assertEqual(variables["--av-display"], "grid")
        self.assertEqual(variables["--msg-columnas"], "36px 1fr")
        self.assertEqual(variables["--eti-display"], "none")


if __name__ == "__main__":
    unittest.main()
