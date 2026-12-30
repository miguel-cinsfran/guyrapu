# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP de Interacción, con archivos reales."""

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

from guyrapu.capture import programados
from guyrapu.core import idioma, paths
from guyrapu.interaction import (comandos, comandos_guardados, disparadores,
                                 encuestas_guardadas, medios_guardados, metas,
                                 metas_guardadas)
from guyrapu.mcp import atender, herramientas
from guyrapu.obs import estilos_aviso as estilos
from tests.rutas_temporales import redirigir_rutas


FIELDS = {
    "command": (
        "aliases", "reply", "media", "destination", "permission", "people",
        "position", "wait_seconds", "wait_per_person_seconds", "style",
        "seconds", "active", "listed"),
    "alert": (
        "event", "minimum", "gift", "card", "media", "destination",
        "permission", "people", "wait_seconds", "wait_per_person_seconds",
        "style", "seconds", "active", "announce"),
    "message": (
        "text", "media", "destination", "minutes_min", "minutes_max",
        "messages_between", "style", "seconds", "active"),
    "poll": ("options", "seconds", "destination", "style", "announce"),
    "goal": (
        "counts", "target", "style", "celebration", "active", "on_video",
        "announce"),
}


def _json(respuesta):
    if not respuesta["ok"]:
        raise AssertionError(respuesta["parts"][0]["text"])
    return json.loads(respuesta["parts"][0]["text"])


class Base(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.abierta = False
        self.solo = False
        self.avisos = []
        self.recargas = []
        self._sembrar()

    def _sembrar(self):
        medios_guardados.guardar(paths.medios(), [{
            "nombre": "fuegos", "archivo": "fuegos.mp4", "tipo": "video",
            "duracion": 5}])
        propio = dict(estilos.FABRICA[0], clave="mi_estilo",
                      nombre="Mi estilo")
        estilos.guardar_estilos(paths.estilos_avisos(), [propio])

    def _recargar(self):
        self.recargas.append(programados.cargar(paths.mensajes_programados()))

    def _contexto(self):
        return {
            "avisar": self.avisos.append,
            "interaccion_abierta": lambda: self.abierta,
            "recargar_programador": self._recargar,
        }

    def _pedir(self, herramienta, argumentos):
        return atender.atender(
            {"tool": herramienta, "arguments": argumentos},
            self._contexto(), solo_mirar=lambda: self.solo)

    def _listar(self, tipo=None):
        argumentos = {} if tipo is None else {"type": tipo}
        return self._pedir("interaction_list", argumentos)

    def _set(self, tipo, nombre, fields, new_name=None):
        argumentos = {"type": tipo, "name": nombre, "fields": fields}
        if new_name is not None:
            argumentos["new_name"] = new_name
        return self._pedir("interaction_set", argumentos)

    def _remove(self, tipo, nombre):
        return self._pedir("interaction_remove",
                           {"type": tipo, "name": nombre})

    def _mal(self, respuesta):
        self.assertIs(respuesta["ok"], False, respuesta)
        return respuesta["parts"][0]["text"]

    def _archivo(self, tipo):
        return {
            "command": paths.comandos(),
            "alert": paths.disparadores(),
            "message": paths.mensajes_programados(),
            "poll": paths.encuestas(),
            "goal": paths.metas(),
        }[tipo]


class TestListar(Base):

    def test_p1_sin_tipo_cuenta_y_lista_medios_y_estilos(self):
        datos = _json(self._listar())
        self.assertEqual(set(datos["counts"]), set(FIELDS))
        self.assertEqual(datos["counts"]["command"], 2)
        self.assertEqual(datos["counts"]["goal"], 0)
        self.assertIn("fuegos", datos["media"])
        estilos_por_clave = {e["key"]: e["name"] for e in datos["styles"]}
        self.assertEqual(estilos_por_clave["mi_estilo"], "Mi estilo")
        self.assertIn("clasico", estilos_por_clave)

    def test_p1_con_tipo_da_los_campos_y_sus_valores_posibles(self):
        comandos_guardados.guardar(paths.comandos(), [{
            "nombre": "atajo", "respuesta": "Hola", "atajo": 3}])
        datos = _json(self._listar("command"))
        self.assertEqual(datos["type"], "command")
        self.assertEqual(set(datos["fields"]), set(FIELDS["command"]))
        for campo in FIELDS["command"]:
            self.assertIn("values", datos["fields"][campo])
        valores = {c: d["values"] for c, d in datos["fields"].items()}
        self.assertEqual(valores["destination"], ["video", "chat", "both"])
        self.assertEqual(valores["permission"],
                         ["all", "moderators", "list", "shortcut_only"])
        self.assertEqual(valores["position"], ["beginning", "anywhere"])
        self.assertIn("fuegos", valores["media"])
        self.assertIn("mi_estilo", valores["style"])
        self.assertEqual(datos["fields"]["seconds"]["minimum"], 3)
        self.assertEqual(datos["fields"]["seconds"]["maximum"], 60)
        self.assertEqual(datos["fields"]["wait_seconds"]["maximum"], 3600)
        atajo = next(i for i in datos["items"] if i["name"] == "atajo")
        self.assertIn("3", atajo["shortcut"])
        self.assertEqual(set(atajo), set(FIELDS["command"])
                         | {"name", "shortcut"})

        alerta = _json(self._listar("alert"))
        self.assertEqual(
            alerta["fields"]["event"]["values"],
            list(disparadores.EVENTOS_DE_ALERTA))
        self.assertEqual(alerta["fields"]["permission"]["values"],
                         ["all", "moderators", "list"])

        meta = _json(self._listar("goal"))
        self.assertEqual(meta["fields"]["counts"]["values"],
                         list(metas.QUE_CUENTA))
        self.assertEqual(meta["fields"]["target"]["minimum"], 1)
        self.assertEqual(meta["fields"]["target"]["maximum"], 1000000)

        encuesta = _json(self._listar("poll"))
        self.assertEqual(encuesta["fields"]["seconds"]["values"],
                         [30, 60, 120, 180, 300, 600, 900, 1800])

        mensaje = _json(self._listar("message"))
        self.assertEqual(mensaje["fields"]["minutes_min"]["minimum"], 5)
        self.assertEqual(mensaje["fields"]["minutes_min"]["maximum"], 240)
        self.assertEqual(mensaje["fields"]["messages_between"]["maximum"], 100)

    def test_p1_un_tipo_desconocido_dice_cuales_hay(self):
        texto = self._mal(self._listar("otro"))
        for clave in FIELDS:
            self.assertIn(clave, texto)


class TestCadaTipo(Base):

    def _casos(self):
        return {
            "command": {
                "name": "saludo",
                "fields": {
                    "aliases": ["hola", "hi"], "reply": "Hola {usuario}",
                    "media": "fuegos", "destination": "both",
                    "permission": "list", "people": ["Ana"],
                    "position": "anywhere", "wait_seconds": 7,
                    "wait_per_person_seconds": 20, "style": "mi_estilo",
                    "seconds": 12, "active": False, "listed": False},
                "cambio": ("reply", "Adiós {usuario}"),
                "invalido": "123", "reason": "cambiar",
                "error": "Un comando no puede llamarse solo con números.",
            },
            "alert": {
                "name": "alerta1",
                "fields": {
                    "event": "superchat", "minimum": 2.5,
                    "gift": "Rosa", "card": "Gracias {usuario}",
                    "media": "fuegos", "destination": "both",
                    "permission": "moderators", "people": ["Ana"],
                    "wait_seconds": 10, "wait_per_person_seconds": 40,
                    "style": "mi_estilo", "seconds": 15, "active": False,
                    "announce": True},
                "cambio": ("card", "Gracias {usuario}!"),
                "invalido": "", "reason": "cambiar",
                "error": "La alerta necesita un nombre.",
            },
            "message": {
                "name": "aviso",
                "fields": {
                    "text": "Sígueme", "media": "fuegos",
                    "destination": "both", "minutes_min": 7,
                    "minutes_max": 15, "messages_between": 3,
                    "style": "mi_estilo", "seconds": 20, "active": True},
                "cambio": ("text", "Sigue el canal"),
                "invalido": "", "reason": "cambiar",
                "error": "El mensaje necesita un nombre.",
            },
            "poll": {
                "name": "¿Te gusta?",
                "fields": {
                    "options": ["Sí", "No"], "seconds": 60,
                    "destination": "chat", "style": "mi_estilo",
                    "announce": False},
                "cambio": ("options", ["A", "B", "C"]),
                "invalido": "", "reason": "cambiar",
                "error": "La encuesta necesita una pregunta.",
            },
            "goal": {
                "name": "meta1",
                "fields": {
                    "counts": "seguidores", "target": 100,
                    "celebration": "fuegos", "style": "mi_estilo",
                    "active": False, "on_video": True, "announce": False},
                "cambio": ("target", 150),
                "invalido": "", "reason": "cambiar",
                "error": "La meta necesita un nombre.",
            },
        }

    def test_p2_p3_cada_tipo_crea_cambia_rechaza_y_elimina(self):
        for tipo, caso in self._casos().items():
            with self.subTest(tipo=tipo):
                self._probar_caso(tipo, caso)

    def _probar_caso(self, tipo, caso):
        nombre = caso["name"]
        creado = _json(self._set(tipo, nombre, caso["fields"]))
        self.assertEqual(creado["name"], nombre)
        self.assertEqual(set(creado), set(FIELDS[tipo]) | {"name"}
                         | ({"shortcut"} if tipo == "command" else set()))
        for campo, valor in caso["fields"].items():
            self.assertEqual(creado[campo], valor)
        self.assertTrue(any("agregó" in aviso and nombre in aviso
                            for aviso in self.avisos))

        campo, valor = caso["cambio"]
        cambiado = _json(self._set(tipo, nombre, {campo: valor}))
        self.assertEqual(cambiado[campo], valor)
        for clave, anterior in creado.items():
            if clave != campo:
                self.assertEqual(cambiado[clave], anterior)
        self.assertEqual(cambiado, next(
            item for item in _json(self._listar(tipo))["items"]
            if item["name"] == nombre))
        self.assertTrue(any("cambió" in aviso and nombre in aviso
                            for aviso in self.avisos))

        ruta = self._archivo(tipo)
        antes = ruta.read_bytes() if ruta.exists() else None
        texto = self._mal(self._set(tipo, caso["invalido"],
                                    caso["fields"]))
        self.assertEqual(texto, caso["error"])
        self.assertEqual(ruta.read_bytes() if ruta.exists() else None, antes)

        self.assertIs(self._remove(tipo, nombre)["ok"], True)
        self.assertNotIn(nombre, [
            item["name"] for item in _json(self._listar(tipo))["items"]])
        self.assertTrue(any("eliminó" in aviso and nombre in aviso
                            for aviso in self.avisos))

    def test_los_comandos_especiales_solo_cambian_lo_que_deja_su_cuadro(self):
        datos = _json(self._listar("command"))
        nombres = [item["name"] for item in datos["items"]]
        self.assertIn("commands", nombres)
        self.assertIn("music", nombres)
        cambiado = _json(self._set(
            "command", "music", {"reply": "Suena {titulo}"}))
        self.assertEqual(cambiado["reply"], "Suena {titulo}")
        texto = self._mal(self._set(
            "command", "commands", {"listed": False}))
        self.assertIn("listed", texto)
        for nombre in ("commands", "music"):
            texto = self._mal(self._remove("command", nombre))
            self.assertEqual(
                texto,
                "La lista de comandos no se puede eliminar ni duplicar")
        nombres = [item["name"] for item in _json(
            self._listar("command"))["items"]]
        self.assertIn("commands", nombres)
        self.assertIn("music", nombres)

    def test_cambiar_el_nombre_de_algo_que_no_existe_no_crea_otro(self):
        texto = self._mal(self._set("goal", "metta", {}, new_name="otra"))
        self.assertIn("metta", texto)
        self.assertFalse(self._archivo("goal").exists())
        self.assertEqual(self.avisos, [])

    def test_p6_un_mensaje_nuevo_nace_pausado_salvo_que_se_pida_activo(self):
        pausado = _json(self._set("message", "uno", {"text": "Hola"}))
        self.assertIs(pausado["active"], False)
        self.assertIn("paused", pausado.get("note", "").lower())
        activo = _json(self._set(
            "message", "dos", {"text": "Hola", "active": True}))
        self.assertIs(activo["active"], True)
        self.assertNotIn("paused", activo.get("note", "").lower())
        guardados = programados.cargar(paths.mensajes_programados())
        self.assertIs(guardados[0]["activo"], False)


class TestRechazos(Base):

    def test_p4_rechaza_campo_desconocido_tipo_equivocado_y_fuera_de_limites(self):
        ruta = self._archivo("goal")
        casos = (
            ({"desconocido": 1}, "desconocido", ("counts", "target")),
            ({"target": "50"}, "target", ("integer",)),
            ({"target": True}, "target", ("integer",)),
            ({"target": 1000001}, "target", ("1000000",)),
            ({"counts": "otro"}, "counts", tuple(metas.QUE_CUENTA)),
            ({"active": "no"}, "active", ("boolean",)),
        )
        for fields, campo, palabras in casos:
            with self.subTest(fields=fields):
                texto = self._mal(self._set("goal", "meta", fields))
                self.assertIn(campo, texto)
                for palabra in palabras:
                    self.assertIn(str(palabra), texto)
                self.assertFalse(ruta.exists())
        for tipo, nombre, fields, palabras in (
                ("command", "c1", {"reply": "Hola", "seconds": 61},
                 ("seconds", "60")),
                ("command", "c1", {"reply": "Hola", "wait_seconds": 3601},
                 ("wait_seconds", "3600")),
                ("message", "m1", {"text": "Hola", "minutes_max": 241},
                 ("minutes_max", "240")),
                ("message", "m1", {"text": "Hola", "seconds": 2},
                 ("seconds", "3"))):
            with self.subTest(tipo=tipo, fields=fields):
                texto = self._mal(self._set(tipo, nombre, fields))
                for palabra in palabras:
                    self.assertIn(palabra, texto)
                self.assertFalse(self._archivo(tipo).exists())

    def test_p4_usa_el_texto_del_validador_del_cuadro(self):
        casos = (
            ("alert", "a1", {"card": "Hola", "minimum": -1},
             "El mínimo no puede ser negativo."),
            ("message", "m1", {"text": "Hola", "minutes_min": 4},
             "El intervalo mínimo son 5 minutos."),
            ("message", "m1", {"text": "Hola", "minutes_min": 10,
                               "minutes_max": 5},
             "El intervalo máximo no puede ser menor que el mínimo."),
            ("poll", "p1", {"options": ["Solo una"]},
             "La encuesta necesita entre 2 y 9 opciones."),
            ("goal", "g1", {"target": 0},
             "El objetivo tiene que ser un número entero mayor que cero."),
            ("command", "c1", {"reply": "x" * 201, "destination": "chat"},
             "La respuesta tiene 201 caracteres y el máximo para el chat "
             "es 200."),
        )
        for tipo, nombre, fields, esperado in casos:
            with self.subTest(tipo=tipo, fields=fields):
                respuesta = self._set(tipo, nombre, fields)
                self.assertEqual(self._mal(respuesta), esperado)
                self.assertFalse(self._archivo(tipo).exists())

    def test_p4_rechaza_medio_o_estilo_que_no_existe_y_vacio_los_quita(self):
        creado = _json(self._set(
            "command", "saludo", {"reply": "Hola", "media": "fuegos",
                                  "style": "mi_estilo"}))
        self.assertEqual(creado["media"], "fuegos")
        self.assertEqual(creado["style"], "mi_estilo")
        ruta = self._archivo("command")
        antes = ruta.read_bytes()
        texto = self._mal(self._set(
            "command", "saludo", {"media": "no_existe"}))
        self.assertIn("no_existe", texto)
        self.assertIn("fuegos", texto)
        texto = self._mal(self._set(
            "command", "saludo", {"style": "no_existe"}))
        self.assertIn("no_existe", texto)
        self.assertIn("mi_estilo", texto)
        self.assertEqual(ruta.read_bytes(), antes)
        vacio = _json(self._set("command", "saludo", {"media": ""}))
        self.assertEqual(vacio["media"], "")
        vacio = _json(self._set("command", "saludo", {"style": ""}))
        self.assertEqual(vacio["style"], "")


class TestVentanaYSoloMirar(Base):

    def test_p5_con_la_ventana_abierta_no_deja_cambiar_y_listar_si(self):
        creada = self._set("goal", "meta1", {"target": 5})
        self.assertIs(creada["ok"], True)
        self.abierta = True
        antes = self._archivo("goal").read_bytes()
        texto = self._mal(self._set("goal", "meta1", {"target": 10}))
        self.assertIn("close", texto.lower())
        texto = self._mal(self._remove("goal", "meta1"))
        self.assertIn("close", texto.lower())
        self.assertEqual(self._archivo("goal").read_bytes(), antes)
        self.assertIs(self._listar()["ok"], True)
        self.assertIs(self._listar("goal")["ok"], True)

    def test_p8_con_solo_mirar_lista_y_nada_mas(self):
        self.assertIs(self._set("goal", "meta1", {"target": 5})["ok"], True)
        self.solo = True
        self.assertIs(self._listar()["ok"], True)
        self.assertIs(self._listar("goal")["ok"], True)
        for herramienta, argumentos in (
                ("interaction_set", {
                    "type": "goal", "name": "meta1", "fields": {"target": 9}}),
                ("interaction_remove", {"type": "goal", "name": "meta1"})):
            with self.subTest(herramienta=herramienta):
                respuesta = self._pedir(herramienta, argumentos)
                self.assertIs(respuesta["ok"], False)
                self.assertEqual(respuesta["parts"][0]["text"],
                                 atender.SOLO_MIRAR)

    def test_p7_lo_cambiado_de_mensajes_recarga_el_programador(self):
        self._set("message", "aviso", {"text": "Primero"})
        self.assertEqual(len(self.recargas), 1)
        self.assertEqual(self.recargas[-1][0]["texto"], "Primero")
        self._set("message", "aviso", {"text": "Segundo"})
        self.assertEqual(self.recargas[-1][0]["texto"], "Segundo")
        self._remove("message", "aviso")
        self.assertEqual(self.recargas[-1], [])
        self._set("goal", "meta1", {"target": 5})
        self.assertEqual(len(self.recargas), 3)

    def test_la_tabla_declara_cada_campo_guardado_o_lo_omite_con_motivo(self):
        from guyrapu.mcp import interaccion_tipos

        guardados = {
            "command": [c.name for c in dataclasses.fields(comandos.Comando)],
            "alert": [
                c.name for c in dataclasses.fields(disparadores.Disparador)],
            "message": list(programados.VALORES_POR_DEFECTO),
            "poll": list(encuestas_guardadas.normalizar({})),
            "goal": list(metas_guardadas.desde_meta(
                metas_guardadas.a_meta({}))),
        }
        for entrada in interaccion_tipos.TIPOS:
            with self.subTest(tipo=entrada.clave):
                declarados = {entrada.nombre_clave}
                declarados.update(campo.clave for campo in entrada.campos)
                declarados.update(entrada.omitidos)
                self.assertEqual(set(guardados[entrada.clave]) - declarados,
                                 set())
                for motivo in entrada.omitidos.values():
                    self.assertTrue(motivo.strip())
                guardadas = set(guardados[entrada.clave])
                for campo in entrada.campos:
                    self.assertIn(campo.clave, guardadas)

    def test_las_descripciones_dicen_lo_necesario_y_remove_es_destructiva(self):
        lista = herramientas.buscar("interaction_list")
        crear = herramientas.buscar("interaction_set")
        quitar = herramientas.buscar("interaction_remove")
        self.assertIn("interaction_list", crear["description"])
        self.assertIn("interaction_list", quitar["description"])
        texto = crear["description"].lower()
        for palabra in ("chat", "public", "paused"):
            self.assertIn(palabra, texto)
        self.assertEqual(
            herramientas.anotaciones(quitar),
            {"readOnlyHint": False, "destructiveHint": True})
        self.assertEqual(
            herramientas.anotaciones(crear),
            {"readOnlyHint": False, "destructiveHint": False})
        self.assertEqual(
            herramientas.anotaciones(lista),
            {"readOnlyHint": True, "destructiveHint": False})
        self.assertTrue(lista["description"].strip())
        for entrada in (lista, crear, quitar):
            self.assertEqual(entrada["hilo"], herramientas.HILO_INTERFAZ)


if __name__ == "__main__":
    unittest.main()
