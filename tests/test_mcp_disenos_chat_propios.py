# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP de los diseños propios del chat."""

import contextlib
import json
import tempfile
import unittest
from unittest import mock
from urllib.request import urlopen

from guyrapu.core import rutas_escena
from guyrapu.mcp import atender
from guyrapu.mcp import disenos_chat_mcp
from guyrapu.mcp import disenos_chat_propios_mcp
from guyrapu.mcp import familias_mcp
from guyrapu.mcp import herramientas
from guyrapu.obs import disenos_chat
from guyrapu.obs import disenos_chat_propios
from guyrapu.obs import obs_cliente
from guyrapu.obs import overlay_servidor
from tests.rutas_temporales import redirigir_rutas
from tests.test_overlay_servidor import (esperar_clientes, leer_evento,
                                         puerto_libre)

CONTEXTO = {"version": "1.0", "idioma": "es"}


def _atender(nombre, argumentos):
    return atender.atender(
        {"tool": nombre, "arguments": argumentos}, CONTEXTO,
        solo_mirar=lambda: False)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self._redirigir = redirigir_rutas(self.tmp.name)
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.ruta = rutas_escena.disenos_chat_propios()

    def _crear_propio(self, nombre="Azul", descripcion="Fondo azul",
                      base="tarjetas", valores=None):
        clave, motivo = disenos_chat_propios.crear(
            self.ruta, nombre, descripcion, base, valores or {})
        self.assertEqual(motivo, "")
        return clave

    def _guardados(self):
        return disenos_chat_propios.cargar(self.ruta)

    @contextlib.contextmanager
    def _en_vivo(self, diseno):
        servidor = overlay_servidor.OverlayServidor(
            puerto_libre(), pagina=b"pagina", diseno=diseno)
        servidor.iniciar()
        respuesta = None
        try:
            with mock.patch.object(overlay_servidor, "_INSTANCIA", servidor), \
                    mock.patch.object(overlay_servidor, "_DISENO", diseno):
                respuesta = urlopen(
                    f"http://127.0.0.1:{servidor.puerto}/eventos", timeout=3)
                esperar_clientes(servidor)
                yield servidor, respuesta
        finally:
            if respuesta is not None:
                respuesta.close()
            servidor.detener()


class TestRegistro(unittest.TestCase):
    def test_estan_en_el_registro_con_sus_anotaciones(self):
        nombres = [entrada["name"]
                   for entrada in disenos_chat_propios_mcp.REGISTRO]
        self.assertEqual(nombres, [
            "chat_design_list", "chat_design_create", "chat_design_set",
            "chat_design_rename", "chat_design_remove"])
        self.assertIs(familias_mcp.FAMILIAS[-1], disenos_chat_propios_mcp)
        self.assertIs(familias_mcp.FAMILIAS[-2], disenos_chat_mcp)
        for nombre in nombres:
            self.assertIn(nombre, atender.ATENDER)
            self.assertEqual(
                herramientas.buscar(nombre)["hilo"],
                herramientas.HILO_TRABAJO)
        self.assertEqual(
            herramientas.anotaciones(herramientas.buscar("chat_design_list")),
            {"readOnlyHint": True, "destructiveHint": False})
        self.assertEqual(
            herramientas.anotaciones(
                herramientas.buscar("chat_design_remove")),
            {"readOnlyHint": False, "destructiveHint": True})
        for nombre in ("chat_design_create", "chat_design_set",
                       "chat_design_rename"):
            self.assertEqual(
                herramientas.anotaciones(herramientas.buscar(nombre)),
                {"readOnlyHint": False, "destructiveHint": False})

    def test_el_esquema_de_valores_sale_del_registro(self):
        tipos = {"color": "string", "color_persona": "string",
                 "entero": "integer", "booleano": "boolean"}
        for nombre in ("chat_design_create", "chat_design_set",
                       "chat_design_preview"):
            with self.subTest(herramienta=nombre):
                esquema = herramientas.buscar(nombre)["input_schema"]
                valores = esquema["properties"]["values"]
                self.assertEqual(valores["type"], "object")
                self.assertEqual(set(valores["properties"]),
                                 {valor.nombre
                                  for valor in disenos_chat_propios.VALORES})
                for valor in disenos_chat_propios.VALORES:
                    propiedad = valores["properties"][valor.nombre]
                    self.assertEqual(propiedad["type"], tipos[valor.tipo])
                    if valor.minimo is not None:
                        self.assertEqual(propiedad["minimum"], valor.minimo)
                    if valor.maximo is not None:
                        self.assertEqual(propiedad["maximum"], valor.maximo)
                    if valor.opciones:
                        self.assertEqual(propiedad["enum"],
                                         list(valor.opciones))
        esquema = herramientas.buscar(
            "chat_design_create")["input_schema"]
        self.assertEqual(esquema["properties"]["base"]["enum"],
                         list(disenos_chat.CLAVES))

    def test_la_descripcion_de_set_reemplaza_todo_el_juego(self):
        descripcion = herramientas.buscar(
            "chat_design_set")["input_schema"]["properties"]["values"][
                "description"]
        self.assertIn("complete", descripcion)
        self.assertIn("replaces", descripcion)

    def test_las_recomendaciones_van_en_las_descripciones(self):
        recomendaciones = disenos_chat_propios_mcp.RECOMENDACIONES
        for nombre in ("chat_design_create", "chat_design_set",
                       "chat_design_preview"):
            with self.subTest(herramienta=nombre):
                self.assertIn(
                    recomendaciones,
                    herramientas.buscar(nombre)["description"])

    def test_p8_las_recomendaciones_dicen_lo_pedido(self):
        texto = disenos_chat_propios_mcp.RECOMENDACIONES.lower()
        for frase in ("4.5:1", "opacity 0", "outline", "at least 2",
                      "24", "more video", "recommendation", "wins",
                      "chat_design_preview", "capture", "where the messages",
                      "colors", "font size"):
            with self.subTest(frase=frase):
                self.assertIn(frase, texto)


class TestP1Listar(Base):
    def test_p1_lista_fabrica_y_propios_con_catalogo_vigente_y_texto(self):
        with mock.patch.object(overlay_servidor, "diseno_actual",
                               return_value="burbujas"):
            respuesta = _atender("chat_design_list", {})
        self.assertTrue(respuesta["ok"], respuesta)
        datos = json.loads(respuesta["parts"][0]["text"])
        self.assertEqual([d["key"] for d in datos["designs"]],
                         list(disenos_chat.CLAVES))
        for diseno, entrada in zip(disenos_chat.DISENOS, datos["designs"]):
            self.assertEqual(entrada["name"], diseno.nombre)
            self.assertEqual(entrada["description"], diseno.descripcion)
            self.assertNotIn("base", entrada)
            self.assertNotIn("values", entrada)
        self.assertEqual(datos["current"], "burbujas")
        catalogo = {entrada["name"]: entrada for entrada in datos["values"]}
        self.assertEqual(set(catalogo),
                         {valor.nombre
                          for valor in disenos_chat_propios.VALORES})
        self.assertEqual(catalogo["radio"],
                         {"name": "radio", "type": "entero",
                          "minimum": 0, "maximum": 40, "options": []})
        self.assertEqual(catalogo["color_nombre"]["type"], "color_persona")
        self.assertEqual(catalogo["color_nombre"]["options"], ["persona"])
        self.assertEqual(datos["recommendations"],
                         disenos_chat_propios_mcp.RECOMENDACIONES)

    def test_p1_los_propios_traen_base_y_valores_y_el_catalogo_crece(self):
        clave = self._crear_propio(valores={"radio": 20})
        with mock.patch.object(overlay_servidor, "diseno_actual",
                               return_value=clave):
            respuesta = _atender("chat_design_list", {})
        datos = json.loads(respuesta["parts"][0]["text"])
        propio = datos["designs"][-1]
        self.assertEqual(propio["key"], clave)
        self.assertEqual(propio["name"], "Azul")
        self.assertEqual(propio["description"], "Fondo azul")
        self.assertEqual(propio["base"], "tarjetas")
        self.assertEqual(propio["values"], {"radio": 20})
        self.assertEqual(datos["current"], clave)


class TestP2Crear(Base):
    def test_p2_crea_guarda_y_responde_clave_y_recomendaciones(self):
        respuesta = _atender("chat_design_create", {
            "name": "Azul", "description": "Fondo azul",
            "base": "tarjetas",
            "values": {"radio": 20, "color_texto": "#FFFFFF"}})
        self.assertTrue(respuesta["ok"], respuesta)
        datos = json.loads(respuesta["parts"][0]["text"])
        self.assertEqual(datos["key"], "propio-1")
        self.assertEqual(datos["recommendations"],
                         disenos_chat_propios_mcp.RECOMENDACIONES)
        guardados = self._guardados()
        self.assertEqual(len(guardados), 1)
        self.assertEqual(guardados[0], {
            "clave": "propio-1", "nombre": "Azul",
            "descripcion": "Fondo azul", "base": "tarjetas",
            "valores": {"radio": 20, "color_texto": "#FFFFFF"}})


class TestP3Cambiar(Base):
    def test_p3_cambia_valores_y_descripcion_y_redibuja_el_vigente(self):
        clave = self._crear_propio(
            valores={"radio": 8, "letra": 20})
        with self._en_vivo(clave) as (_servidor, respuesta):
            self.assertEqual(leer_evento(respuesta)["clave"], clave)
            resultado = _atender("chat_design_set", {
                "design": clave, "description": "Nueva",
                "values": {"radio": 30}})
            self.assertTrue(resultado["ok"], resultado)
            datos = json.loads(resultado["parts"][0]["text"])
            self.assertEqual(datos["recommendations"],
                             disenos_chat_propios_mcp.RECOMENDACIONES)
            evento = leer_evento(respuesta)
            self.assertEqual(evento["tipo"], "diseno")
            self.assertEqual(evento["clave"], clave)
            self.assertEqual(evento["variables"], {"--radio": "30px"})
            guardados = self._guardados()
            self.assertEqual(guardados[0]["valores"], {"radio": 30})
            self.assertEqual(guardados[0]["descripcion"], "Nueva")
            resultado = _atender("chat_design_set", {
                "design": clave, "values": {"radio": 12}})
            self.assertTrue(resultado["ok"], resultado)
            evento = leer_evento(respuesta)
            self.assertEqual(evento["variables"], {"--radio": "12px"})
            guardados = self._guardados()
            self.assertEqual(guardados[0]["valores"], {"radio": 12})
            self.assertEqual(guardados[0]["descripcion"], "Nueva")

    def test_p3_si_no_es_el_vigente_no_redibuja(self):
        clave = self._crear_propio()
        with mock.patch.object(overlay_servidor, "diseno_actual",
                               return_value="burbujas"), \
                mock.patch.object(overlay_servidor,
                                  "cambiar_diseno") as cambiar:
            respuesta = _atender("chat_design_set", {
                "design": clave, "values": {"radio": 5}})
        self.assertTrue(respuesta["ok"], respuesta)
        cambiar.assert_not_called()


class TestP4Renombrar(Base):
    def test_p4_cambia_el_nombre_sin_tocar_la_clave(self):
        clave = self._crear_propio(valores={"radio": 20})
        respuesta = _atender("chat_design_rename", {
            "design": clave, "name": "Celeste"})
        self.assertTrue(respuesta["ok"], respuesta)
        guardados = self._guardados()
        self.assertEqual(len(guardados), 1)
        self.assertEqual(guardados[0]["clave"], clave)
        self.assertEqual(guardados[0]["nombre"], "Celeste")
        self.assertEqual(guardados[0]["descripcion"], "Fondo azul")
        self.assertEqual(guardados[0]["valores"], {"radio": 20})


class TestP5Eliminar(Base):
    def test_p5_si_era_el_vigente_el_chat_pasa_a_tarjetas(self):
        clave = self._crear_propio(valores={"radio": 20})
        with self._en_vivo(clave) as (_servidor, respuesta):
            self.assertEqual(leer_evento(respuesta)["clave"], clave)
            resultado = _atender("chat_design_remove", {"design": clave})
            self.assertTrue(resultado["ok"], resultado)
            self.assertEqual(leer_evento(respuesta),
                             {"tipo": "diseno", "clave": "tarjetas"})
            self.assertEqual(overlay_servidor.diseno_actual(), "tarjetas")
        self.assertEqual(self._guardados(), [])

    def test_p5_si_no_era_el_vigente_no_cambia_el_chat(self):
        clave = self._crear_propio()
        with mock.patch.object(overlay_servidor, "diseno_actual",
                               return_value="tarjetas"), \
                mock.patch.object(overlay_servidor,
                                  "cambiar_diseno") as cambiar:
            respuesta = _atender("chat_design_remove", {"design": clave})
        self.assertTrue(respuesta["ok"], respuesta)
        cambiar.assert_not_called()
        self.assertEqual(self._guardados(), [])


class TestP7Rechazos(Base):
    def test_p7_guarda_blanco_sobre_blanco_con_letra_doce(self):
        respuesta = _atender("chat_design_create", {
            "name": "Blanco", "description": "Blanco sobre blanco",
            "base": "tarjetas",
            "values": {"color_texto": "#FFFFFF", "fondo": "#FFFFFF",
                       "opacidad_fondo": 100, "letra": 12}})
        self.assertTrue(respuesta["ok"], respuesta)
        self.assertEqual(self._guardados()[0]["valores"], {
            "color_texto": "#FFFFFF", "fondo": "#FFFFFF",
            "opacidad_fondo": 100, "letra": 12})

    def test_p7_los_motivos_del_dominio_llegan_tal_cual(self):
        _clave, motivo = disenos_chat_propios.crear(
            self.ruta, " ", "Desc", "tarjetas", {})
        respuesta = _atender("chat_design_create", {
            "name": " ", "description": "Desc", "base": "tarjetas",
            "values": {}})
        self.assertFalse(respuesta["ok"])
        self.assertEqual(respuesta["parts"][0]["text"], motivo)

        self._crear_propio("Azul")
        _clave, motivo = disenos_chat_propios.crear(
            self.ruta, "Azul", "Otra", "tarjetas", {})
        respuesta = _atender("chat_design_create", {
            "name": "Azul", "description": "Otra", "base": "tarjetas",
            "values": {}})
        self.assertFalse(respuesta["ok"])
        self.assertEqual(respuesta["parts"][0]["text"], motivo)

        _clave, motivo = disenos_chat_propios.crear(
            self.ruta, "Otro", "Desc", "tarjetas", {"radio": 99})
        respuesta = _atender("chat_design_create", {
            "name": "Otro", "description": "Desc", "base": "tarjetas",
            "values": {"radio": 99}})
        self.assertFalse(respuesta["ok"])
        self.assertEqual(respuesta["parts"][0]["text"], motivo)

        _clave, motivo = disenos_chat_propios.crear(
            self.ruta, "Otro", "Desc", "propio-1", {})
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            disenos_chat_propios_mcp.crear({
                "name": "Otro", "description": "Desc", "base": "propio-1",
                "values": {}}, {})
        self.assertEqual(str(contexto.exception), motivo)

        for nombre, argumentos, accion in (
                ("chat_design_set",
                 {"design": "propio-99", "values": {}},
                 lambda: disenos_chat_propios.cambiar(
                     self.ruta, "propio-99", {})),
                ("chat_design_rename",
                 {"design": "propio-99", "name": "Otro"},
                 lambda: disenos_chat_propios.renombrar(
                     self.ruta, "propio-99", "Otro")),
                ("chat_design_remove", {"design": "propio-99"},
                 lambda: disenos_chat_propios.eliminar(
                     self.ruta, "propio-99"))):
            with self.subTest(herramienta=nombre):
                motivo = accion()
                respuesta = _atender(nombre, argumentos)
                self.assertFalse(respuesta["ok"])
                self.assertEqual(respuesta["parts"][0]["text"], motivo)


if __name__ == "__main__":
    unittest.main()
