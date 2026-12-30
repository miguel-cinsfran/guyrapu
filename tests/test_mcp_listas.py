# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP de las listas con casillas."""

import json
import tempfile
import unittest
from pathlib import Path

from guyrapu.capture.componentes_estado import COMPONENTES
from guyrapu.core import idioma
from guyrapu.core.eventos_sonido import CATALOGO, FAMILIAS, NOMBRES
from guyrapu.mcp import atender
from guyrapu.mcp import herramientas
from guyrapu.mcp import listas_mcp
from tests.rutas_temporales import redirigir_rutas


def _(texto):
    return idioma._(texto)


class Acceso:
    """Doble de las listas: guarda qué claves están encendidas y los pedidos."""

    def __init__(self, sonidos=None, estado=None):
        self.estados = {
            "sounds": set(sonidos if sonidos is not None else ()),
            "status_f2": set(estado if estado is not None else ()),
        }
        self.aplicados = []
        self.fallo = None

    def leer(self, lista):
        return set(self.estados[lista])

    def aplicar(self, lista, cambios):
        self.aplicados.append((lista, dict(cambios)))
        if self.fallo is not None:
            raise ValueError(self.fallo)
        for clave, encendido in cambios.items():
            if encendido:
                self.estados[lista].add(clave)
            else:
                self.estados[lista].discard(clave)


class Base(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.avisos = []

    def _contexto(self, acceso, abiertas=False, avisar=True):
        return {
            "listas": lambda: acceso,
            "preferencias_abiertas": lambda: abiertas,
            "avisar": (self.avisos.append if avisar else None),
        }

    def _atender(self, herramienta, argumentos, acceso, *, abiertas=False,
                 cliente=None, solo=False):
        contexto = self._contexto(acceso, abiertas=abiertas)
        pedido = {"tool": herramienta, "arguments": argumentos}
        if cliente is not None:
            pedido["client"] = cliente
        return atender.atender(
            pedido, contexto, solo_mirar=lambda: solo)


class TestRegistro(unittest.TestCase):

    def test_van_en_el_hilo_de_la_interfaz_y_tienen_su_anotacion(self):
        for nombre, lectura in (("checklist_get", True),
                                ("checklist_set", False)):
            with self.subTest(herramienta=nombre):
                entrada = herramientas.buscar(nombre)
                self.assertIsNotNone(entrada)
                self.assertIs(entrada["lectura"], lectura)
                self.assertEqual(
                    entrada["hilo"], herramientas.HILO_INTERFAZ)
                self.assertIn(nombre, atender.ATENDER)
        self.assertEqual(
            herramientas.anotaciones(herramientas.buscar("checklist_set")),
            {"readOnlyHint": False, "destructiveHint": False})


class TestGet(Base):

    def test_p1_sounds_da_cada_evento_con_nombre_familia_y_estado(self):
        encendidos = {evento.clave for evento in CATALOGO} - {"copiar"}
        acceso = Acceso(sonidos=encendidos)
        respuesta = self._atender(
            "checklist_get", {"list": "sounds"}, acceso)
        self.assertIs(respuesta["ok"], True)
        lineas = respuesta["parts"][0]["text"].splitlines()
        self.assertEqual(len(lineas), len(CATALOGO))
        familias = dict(FAMILIAS)
        por_clave = {evento.clave: evento for evento in CATALOGO}
        self.assertIn(
            f"copiar: {_(NOMBRES['copiar'])} "
            f"({_(familias['completado'])}): off", lineas)
        listo = por_clave["listo"]
        self.assertIn(
            f"listo: {_(NOMBRES['listo'])} "
            f"({_(familias[listo.familia])}): on", lineas)
        self.assertEqual(acceso.aplicados, [])
        self.assertEqual(self.avisos, [])

    def test_p1_status_f2_da_cada_componente_sin_familia(self):
        acceso = Acceso(estado={"estado", "titulo"})
        respuesta = self._atender(
            "checklist_get", {"list": "status_f2"}, acceso)
        self.assertIs(respuesta["ok"], True)
        lineas = respuesta["parts"][0]["text"].splitlines()
        self.assertEqual(len(lineas), len(COMPONENTES))
        from guyrapu.capture.componentes_estado import etiqueta
        self.assertIn(
            f"estado: {etiqueta('estado')}: on", lineas)
        self.assertIn(
            f"canal: {etiqueta('canal')}: off", lineas)
        self.assertTrue(all("(" not in linea for linea in lineas))
        self.assertEqual(acceso.aplicados, [])

    def test_p1_lista_desconocida_o_faltante_dice_cuales_hay(self):
        acceso = Acceso()
        for argumentos in ({}, {"list": "otra"}):
            with self.subTest(argumentos=argumentos):
                respuesta = self._atender(
                    "checklist_get", argumentos, acceso)
                self.assertIs(respuesta["ok"], False)
                texto = respuesta["parts"][0]["text"]
                self.assertIn("sounds", texto)
                self.assertIn("status_f2", texto)


class TestSet(Base):

    def _accesos_completos(self):
        return Acceso(
            sonidos={evento.clave for evento in CATALOGO},
            estado=set(COMPONENTES))

    def test_p2_cambia_una_clave_y_rige_enseguida(self):
        acceso = self._accesos_completos()
        respuesta = self._atender(
            "checklist_set",
            {"list": "status_f2", "items": {"canal": False}}, acceso)
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(
            acceso.aplicados, [("status_f2", {"canal": False})])
        self.assertNotIn("canal", acceso.estados["status_f2"])
        lectura = self._atender(
            "checklist_get", {"list": "status_f2"}, acceso)
        self.assertIn(
            f"canal: {_(listas_mcp.etiqueta('canal'))}: off",
            lectura["parts"][0]["text"])
        self.assertEqual(self.avisos, [
            "Una aplicación de IA cambió lo que dice F2."])

    def test_p2_cambia_varias_claves_y_lo_que_ya_estaba_no_cuenta(self):
        acceso = self._accesos_completos()
        acceso.estados["sounds"].discard("copiar")
        respuesta = self._atender(
            "checklist_set",
            {"list": "sounds",
             "items": {"listo": False, "copiar": True, "error": True}},
            acceso)
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(acceso.aplicados, [
            ("sounds", {"listo": False, "copiar": True})])
        self.assertNotIn("listo", acceso.estados["sounds"])
        self.assertIn("copiar", acceso.estados["sounds"])
        self.assertEqual(self.avisos, [
            "Una aplicación de IA cambió qué sonidos suenan."])

    def test_p3_dice_que_cambio_y_el_pedido_exacto_para_deshacer(self):
        acceso = self._accesos_completos()
        acceso.estados["sounds"].discard("copiar")
        inicial = {lista: set(claves) for lista, claves in
                   acceso.estados.items()}
        respuesta = self._atender(
            "checklist_set",
            {"list": "sounds",
             "items": {"listo": False, "copiar": True}}, acceso)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("listo from on to off", texto)
        self.assertIn("copiar from off to on", texto)
        deshacer = json.loads(
            texto.split("with: ", 1)[1].rstrip("."))
        self.assertEqual(deshacer, {
            "list": "sounds",
            "items": {"listo": True, "copiar": False},
        })
        self.avisos.clear()
        vuelta = self._atender("checklist_set", deshacer, acceso)
        self.assertIs(vuelta["ok"], True)
        self.assertEqual(acceso.estados, inicial)
        self.assertEqual(len(acceso.aplicados), 2)

    def test_p3_deshacer_solo_trae_lo_que_cambio(self):
        acceso = self._accesos_completos()
        respuesta = self._atender(
            "checklist_set",
            {"list": "status_f2",
             "items": {"canal": False, "estado": True}}, acceso)
        deshacer = json.loads(
            respuesta["parts"][0]["text"].split(
                "with: ", 1)[1].rstrip("."))
        self.assertEqual(deshacer, {
            "list": "status_f2",
            "items": {"canal": True},
        })

    def test_p4_lo_que_ya_estaba_as_no_cambia_ni_escribe_ni_avisa(self):
        acceso = self._accesos_completos()
        respuesta = self._atender(
            "checklist_set",
            {"list": "sounds", "items": {"listo": True}}, acceso)
        self.assertIs(respuesta["ok"], True)
        self.assertIn("Nothing changed", respuesta["parts"][0]["text"])
        self.assertEqual(acceso.aplicados, [])
        self.assertEqual(self.avisos, [])

    def test_p4_con_preferencias_abierta_no_cambia_nada_y_lo_dice(self):
        acceso = self._accesos_completos()
        antes = set(acceso.estados["sounds"])
        respuesta = self._atender(
            "checklist_set",
            {"list": "sounds", "items": {"listo": False}},
            acceso, abiertas=True)
        self.assertIs(respuesta["ok"], False)
        self.assertIn("Preferences is open",
                      respuesta["parts"][0]["text"])
        self.assertEqual(acceso.aplicados, [])
        self.assertEqual(acceso.estados["sounds"], antes)
        self.assertEqual(self.avisos, [])

    def test_p5_clave_que_no_existe_no_cambia_tampoco_las_otras(self):
        acceso = self._accesos_completos()
        antes = {lista: set(claves) for lista, claves in
                 acceso.estados.items()}
        respuesta = self._atender(
            "checklist_set",
            {"list": "sounds",
             "items": {"listo": False, "no_existe": False}},
            acceso)
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("no_existe", texto)
        self.assertIn("checklist_get", texto)
        self.assertEqual(acceso.aplicados, [])
        self.assertEqual(acceso.estados, antes)
        self.assertEqual(self.avisos, [])

    def test_p6_el_aviso_dice_el_nombre_del_cliente(self):
        acceso = self._accesos_completos()
        self._atender(
            "checklist_set",
            {"list": "sounds", "items": {"listo": False}},
            acceso, cliente="claude-code")
        self.assertEqual(self.avisos, [
            "Claude Code cambió qué sonidos suenan."])
        self.avisos.clear()
        self._atender(
            "checklist_set",
            {"list": "status_f2", "items": {"canal": False}},
            acceso, cliente="claude-code")
        self.assertEqual(self.avisos, [
            "Claude Code cambió lo que dice F2."])

    def test_items_invalidos_no_cambian_nada(self):
        acceso = self._accesos_completos()
        antes = set(acceso.estados["sounds"])
        for items in ({}, "listo", {"listo": "false"}, {"": False}):
            with self.subTest(items=items):
                respuesta = self._atender(
                    "checklist_set",
                    {"list": "sounds", "items": items}, acceso)
                self.assertIs(respuesta["ok"], False)
        self.assertEqual(acceso.aplicados, [])
        self.assertEqual(acceso.estados["sounds"], antes)
        self.assertEqual(self.avisos, [])

    def test_fallo_al_escribir_responde_el_motivo_y_no_avisa(self):
        acceso = self._accesos_completos()
        acceso.fallo = "disk full"
        antes = set(acceso.estados["sounds"])
        respuesta = self._atender(
            "checklist_set",
            {"list": "sounds", "items": {"listo": False}}, acceso)
        self.assertIs(respuesta["ok"], False)
        self.assertIn("disk full", respuesta["parts"][0]["text"])
        self.assertEqual(acceso.estados["sounds"], antes)
        self.assertEqual(self.avisos, [])


if __name__ == "__main__":
    unittest.main()
