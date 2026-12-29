# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas sin ventanas de las reglas de la ficha y de la galería recorrida.

Las reglas reciben datos simples y devuelven un renglón por incumplimiento.
Las órdenes de la galería se prueban con el proceso hijo reemplazado.
"""

import contextlib
import io
import json
import unittest
from types import SimpleNamespace
from unittest import mock

from qa.nvda import fichas_galeria, reglas_ficha


def _parada(ident, nombre="Aceptar", fase="ida", rol=43):
    return {"id": ident, "nombre": nombre, "rol": rol, "estados": [],
            "atajo": "", "fase": fase}


def _control(ident, nombre="", etiqueta="", **cambios):
    datos = {
        "id": ident, "clase": "wxButton", "nombre": nombre,
        "etiqueta": etiqueta, "visible": True, "habilitado": True,
        "enfocable": True, "boton_opcion": False, "elegido": False,
        "grupo_opcion": "", "atajo": "",
    }
    datos.update(cambios)
    return datos


def _datos(paradas=(), controles=()):
    return {"muestra": "muestra", "pagina": "Pagina",
            "paradas": list(paradas), "controles": list(controles)}


class TestReglasFicha(unittest.TestCase):

    def test_p2_marca_la_parada_sin_nombre_accesible_y_nada_mas(self):
        datos = _datos(paradas=[
            _parada(5, nombre=""),
            _parada(6, nombre="Aceptar"),
            _parada(5, nombre="", fase="vuelta"),
            _parada(6, nombre="Aceptar", fase="vuelta"),
        ])
        hallazgos = reglas_ficha.sin_nombre(datos)
        self.assertEqual(len(hallazgos), 1)
        self.assertEqual(hallazgos[0]["regla"], "sin_nombre")
        self.assertEqual(hallazgos[0]["muestra"], "muestra")
        self.assertEqual(hallazgos[0]["pagina"], "Pagina")
        self.assertIn("5", hallazgos[0]["control"])

    def test_p3_marca_el_control_enfocable_que_no_se_alcanza_con_tab(self):
        controles = [
            _control(10, "Aceptar"),
            _control(11, "Perdido"),
            _control(12, "Oculto", visible=False),
            _control(13, "Apagado", habilitado=False),
            _control(14, "Sin foco", enfocable=False),
            _control(20, "Opción uno", boton_opcion=True, elegido=True,
                     grupo_opcion="p:1"),
            _control(21, "Opción dos", boton_opcion=True, elegido=False,
                     grupo_opcion="p:1"),
            _control(22, "Opciones", clase="wxRadioBox"),
        ]
        datos = _datos(paradas=[
            _parada(10, "Aceptar"),
            _parada(20, "Opción uno"),
        ], controles=controles)
        hallazgos = reglas_ficha.fuera_del_tab(datos)
        self.assertEqual(len(hallazgos), 1)
        self.assertEqual(hallazgos[0]["regla"], "fuera_del_tab")
        self.assertIn("Perdido", hallazgos[0]["control"])

    def test_p4_marca_la_vuelta_que_no_pasa_por_la_ida_al_reves(self):
        buena = _datos(paradas=[
            _parada(2, "B", "ida"), _parada(3, "C", "ida"),
            _parada(1, "A", "ida"),
            _parada(3, "C", "vuelta"), _parada(2, "B", "vuelta"),
            _parada(1, "A", "vuelta"),
        ])
        self.assertEqual(reglas_ficha.vuelta_distinta(buena), [])
        mala = _datos(paradas=[
            _parada(2, "B", "ida"), _parada(3, "C", "ida"),
            _parada(1, "A", "ida"),
            _parada(2, "B", "vuelta"), _parada(3, "C", "vuelta"),
            _parada(1, "A", "vuelta"),
        ])
        hallazgos = reglas_ficha.vuelta_distinta(mala)
        self.assertEqual(len(hallazgos), 1)
        self.assertEqual(hallazgos[0]["regla"], "vuelta_distinta")
        self.assertEqual(hallazgos[0]["pagina"], "Pagina")

    def test_p5_marca_dos_controles_con_la_misma_letra_y_nada_mas(self):
        controles = [
            _control(1, "Aceptar", "&Aceptar"),
            _control(2, "Agregar", "&Agregar"),
            _control(3, "Guardar", "&Guardar"),
            _control(4, "Oculto", "&Alta", visible=False),
            _control(5, "Apagado", "&Alta", habilitado=False),
        ]
        hallazgos = reglas_ficha.letra_repetida(_datos(controles=controles))
        self.assertEqual(len(hallazgos), 1)
        self.assertEqual(hallazgos[0]["regla"], "letra_repetida")
        self.assertIn("Aceptar", hallazgos[0]["control"])
        self.assertIn("Agregar", hallazgos[0]["control"])
        self.assertNotIn("Guardar", hallazgos[0]["control"])

    def test_p5_el_texto_fijo_y_el_atajo_msaa_cuentan_para_su_control(self):
        fijo = _datos(controles=[
            _control(1, clase="wxStaticText", etiqueta="&Abrir:"),
            _control(2, "Abrir", "Abrir"),
            _control(3, "Aceptar", "&Aceptar"),
        ])
        hallazgos = reglas_ficha.letra_repetida(fijo)
        self.assertEqual(len(hallazgos), 1)
        self.assertIn("Abrir", hallazgos[0]["control"])
        self.assertIn("Aceptar", hallazgos[0]["control"])
        self.assertNotIn("StaticText", hallazgos[0]["control"])
        atajo = _datos(controles=[
            _control(1, "Guardar", "Guardar", atajo="Alt+g"),
            _control(2, "Girar", "&Girar"),
        ])
        hallazgos = reglas_ficha.letra_repetida(atajo)
        self.assertEqual(len(hallazgos), 1)
        self.assertIn("Guardar", hallazgos[0]["control"])
        self.assertIn("Girar", hallazgos[0]["control"])
        solo = _datos(controles=[
            _control(1, "Guardar", "Guardar", atajo="Alt+g"),
            _control(2, "Listo", "&Listo"),
        ])
        self.assertEqual(reglas_ficha.letra_repetida(solo), [])

    def test_r6_marca_nombre_distinto_y_omite_los_casos_del_contrato(self):
        def parada(nombre, declarado, **extra):
            datos = {
                "id": 1, "nombre": nombre, "declarado": declarado,
                "rol": 42, "clase": "wxTextCtrl",
            }
            datos.update(extra)
            return datos

        def hallazgos(dato):
            return reglas_ficha.nombre_distinto(_datos(paradas=[dato]))

        self.assertEqual(len(hallazgos(parada("Iniciar", "Resumen"))), 1)
        self.assertEqual(hallazgos(parada("Aceptar", "&Aceptar:")), [])
        self.assertEqual(hallazgos(parada("Guardar", "guardar...")), [])
        self.assertEqual(hallazgos(parada(
            "Uno", "Lista", elegido={"nombre": "Uno", "rol": 34,
                                     "estados": []})), [])
        self.assertEqual(hallazgos(parada("Uno", "Lista", rol=34)), [])
        self.assertEqual(hallazgos(parada("Opción", "Grupo", rol=45)), [])
        self.assertEqual(hallazgos(parada(
            "Opción", "Grupo", clase="wxRadioButton")), [])
        for interno in ("button", "staticText", "radioButton", "panel"):
            self.assertEqual(hallazgos(parada("Aceptar", interno)), [])
        for ident in ("PanelPrincipal", "campoResumen", "PestanasRestream"):
            self.assertEqual(hallazgos(parada("Aceptar", ident)), [])

    def test_r7_nombre_distinto_solo_si_pierde_palabras_del_nombre_declarado(self):
        def parada(nombre, declarado):
            return {
                "id": 1, "nombre": nombre, "declarado": declarado,
                "rol": 42, "clase": "wxTextCtrl",
            }

        def hallazgos(nombre, declarado):
            return reglas_ficha.nombre_distinto(
                _datos(paradas=[parada(nombre, declarado)]))

        self.assertEqual(hallazgos(
            "Tamaño de letra del chat (8 a 24):",
            "Tamaño de letra del chat"), [])
        self.assertEqual(hallazgos(
            "Agrupar entradas durante (segundos):",
            "Agrupar entradas durante, en segundos"), [])
        self.assertEqual(hallazgos("Conectar", "Co&nectar"), [])
        self.assertEqual(len(hallazgos(
            "Ancho:", "Ancho en porcentaje del vídeo")), 1)
        self.assertEqual(len(hallazgos(
            "Clave de API:", "Clave de API de YouTube")), 1)

    def test_r7_un_boton_con_texto_vale_por_su_texto(self):
        def hallazgos(nombre):
            return reglas_ficha.nombre_distinto(_datos(paradas=[{
                "id": 1, "nombre": nombre, "declarado": "Conectar",
                "rol": 43, "clase": "wxButton"}]))

        self.assertEqual(hallazgos("Desconectar"), [])
        self.assertEqual(len(hallazgos("▶")), 1)

    def test_p6_marca_el_recorrido_que_no_vuelve_o_se_sale(self):
        hallazgo = reglas_ficha.fallo_recorrido(
            "musica", "General", "el foco salió de la ventana recorrida")
        self.assertEqual(hallazgo["regla"], "foco_trabado")
        self.assertEqual(hallazgo["muestra"], "musica")
        self.assertEqual(hallazgo["pagina"], "General")
        self.assertIn("salió", hallazgo["detalle"])
        linea = reglas_ficha.formatear(hallazgo)
        self.assertIn("musica", linea)
        self.assertIn("General", linea)
        self.assertIn("foco_trabado", linea)


class _Ejecutor:
    def __init__(self, max_workers=None):
        self.max_workers = max_workers
        self.usados.append(max_workers)

    usados = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def map(self, funcion, elementos):
        return [funcion(elemento) for elemento in elementos]


class TestFichasGaleria(unittest.TestCase):

    def _entradas(self, nombres):
        return [(nombre, "Clase", "variante", None) for nombre in nombres]

    def test_p1_recorre_todo_en_cuatro_procesos_y_termina_segun_haya_hallazgos(self):
        _Ejecutor.usados = []
        llamadas = []

        def recorrer(nombre):
            llamadas.append(nombre)
            return {"muestra": nombre, "paginas": [None],
                    "hallazgos": []}

        with mock.patch.object(fichas_galeria, "nombre_escritorio",
                               return_value="ytchat-pruebas"), \
                mock.patch.object(fichas_galeria, "elegir_muestras",
                                  return_value=self._entradas(["uno", "dos"])), \
                mock.patch.object(fichas_galeria, "ThreadPoolExecutor",
                                  _Ejecutor), \
                mock.patch.object(fichas_galeria, "_una_muestra",
                                  side_effect=recorrer), \
                contextlib.redirect_stdout(io.StringIO()) as salida:
            codigo = fichas_galeria.main([])
        self.assertEqual(codigo, 0)
        self.assertEqual(llamadas, ["uno", "dos"])
        self.assertEqual(_Ejecutor.usados, [4])
        self.assertIn("2 muestras", salida.getvalue())

        hallazgo = reglas_ficha.hallazgo(
            "uno", None, "Aceptar", "sin_nombre", "la parada no tiene nombre")
        with mock.patch.object(fichas_galeria, "nombre_escritorio",
                               return_value="ytchat-pruebas"), \
                mock.patch.object(fichas_galeria, "elegir_muestras",
                                  return_value=self._entradas(["uno"])), \
                mock.patch.object(fichas_galeria, "ThreadPoolExecutor",
                                  _Ejecutor), \
                mock.patch.object(
                    fichas_galeria, "_una_muestra",
                    return_value={"muestra": "uno", "paginas": [None],
                                  "hallazgos": [hallazgo]}), \
                contextlib.redirect_stdout(io.StringIO()) as salida:
            codigo = fichas_galeria.main([])
        self.assertEqual(codigo, 1)
        self.assertIn("sin_nombre", salida.getvalue())

    def test_p7_con_nombres_recorre_solo_esas_y_avisa_si_no_existe(self):
        llamadas = []

        def recorrer(nombre):
            llamadas.append(nombre)
            return {"muestra": nombre, "paginas": [None], "hallazgos": []}

        with mock.patch.object(fichas_galeria, "nombre_escritorio",
                               return_value="ytchat-pruebas"), \
                mock.patch.object(fichas_galeria, "ThreadPoolExecutor",
                                  _Ejecutor), \
                mock.patch.object(fichas_galeria, "_una_muestra",
                                  side_effect=recorrer), \
                contextlib.redirect_stdout(io.StringIO()):
            codigo = fichas_galeria.main(["musica", "ia"])
        self.assertEqual(codigo, 0)
        self.assertEqual(llamadas, ["musica", "ia"])

        with mock.patch.object(fichas_galeria, "nombre_escritorio",
                               return_value="ytchat-pruebas"), \
                mock.patch.object(fichas_galeria, "_una_muestra") as una, \
                contextlib.redirect_stderr(io.StringIO()) as error:
            codigo = fichas_galeria.main(["no_existe"])
        self.assertEqual(codigo, 2)
        una.assert_not_called()
        self.assertIn("no_existe", error.getvalue())

    def test_p6_una_muestra_que_falla_no_frena_a_la_siguiente(self):
        llamadas = []
        fallo = reglas_ficha.fallo_recorrido(
            "uno", None, "el foco salió de la ventana recorrida")

        def recorrer(nombre):
            llamadas.append(nombre)
            if nombre == "uno":
                return {"muestra": nombre, "paginas": [None],
                        "hallazgos": [fallo]}
            return {"muestra": nombre, "paginas": [None], "hallazgos": []}

        with mock.patch.object(fichas_galeria, "nombre_escritorio",
                               return_value="ytchat-pruebas"), \
                mock.patch.object(fichas_galeria, "elegir_muestras",
                                  return_value=self._entradas(["uno", "dos"])), \
                mock.patch.object(fichas_galeria, "ThreadPoolExecutor",
                                  _Ejecutor), \
                mock.patch.object(fichas_galeria, "_una_muestra",
                                  side_effect=recorrer), \
                contextlib.redirect_stdout(io.StringIO()) as salida:
            codigo = fichas_galeria.main([])
        self.assertEqual(codigo, 1)
        self.assertEqual(llamadas, ["uno", "dos"])
        self.assertIn("foco_trabado", salida.getvalue())

    def test_p8_no_deja_archivos_sueltos_y_usa_la_preparacion_aislada(self):
        respuesta = SimpleNamespace(
            stdout=json.dumps({"muestra": "musica", "paginas": [],
                               "hallazgos": []}),
            stderr="", returncode=0)
        with mock.patch.object(fichas_galeria.subprocess, "run",
                               return_value=respuesta) as correr:
            resultado = fichas_galeria._una_muestra("musica")
        self.assertEqual(resultado["muestra"], "musica")
        orden = correr.call_args.args[0]
        self.assertIn("-B", orden)
        entorno = correr.call_args.kwargs["env"]
        self.assertEqual(entorno.get("PYTHONDONTWRITEBYTECODE"), "1")

        from qa import galeria

        vistas = []
        ventana = object()
        app = object()

        def preparar(nombre, oscura, pila):
            vistas.append((nombre, oscura))
            return ventana, (nombre, "Clase", "variante", None), app

        with mock.patch.object(galeria, "_preparar_muestra", preparar), \
                mock.patch.object(
                    fichas_galeria, "recorrer_ventana",
                    return_value={"muestra": "musica", "paginas": [],
                                  "hallazgos": []}) as recorrer:
            resultado = fichas_galeria.recorrer_muestra("musica")
        self.assertEqual(vistas, [("musica", False)])
        self.assertEqual(resultado["muestra"], "musica")
        recorrer.assert_called_once_with(ventana, "musica")

    def test_el_hijo_habla_json_y_se_niega_en_el_escritorio_visible(self):
        with mock.patch.object(
                fichas_galeria, "recorrer_muestra",
                return_value={"muestra": "musica", "paginas": [None],
                              "hallazgos": []}), \
                contextlib.redirect_stdout(io.StringIO()) as salida:
            codigo = fichas_galeria._hijo("musica")
        self.assertEqual(codigo, 0)
        self.assertEqual(json.loads(salida.getvalue())["muestra"], "musica")

        with mock.patch.object(fichas_galeria, "nombre_escritorio",
                               return_value="Default"), \
                mock.patch.object(fichas_galeria, "_una_muestra") as una, \
                contextlib.redirect_stdout(io.StringIO()):
            codigo = fichas_galeria.main([])
        self.assertEqual(codigo, 2)
        una.assert_not_called()


if __name__ == "__main__":
    unittest.main()
