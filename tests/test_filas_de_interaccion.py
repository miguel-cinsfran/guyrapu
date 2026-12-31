# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las ocho listas de Interacción dibujan la fila de su elemento.

Abre ventanas.
"""

import contextlib
import tempfile
import unittest
from unittest import mock

import wx

from guyrapu.capture import programados
from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.interaction import (
    comandos_guardados, descripcion_comando, descripcion_disparador,
    descripcion_meta, disparadores_guardados, encuestas_guardadas,
    medios, medios_guardados, metas_guardadas, preguntas)
from guyrapu.interaction.evento import desde_entrante
from guyrapu.obs import estilos_aviso
from guyrapu.ui import (
    comandos_ventana, disparadores_ventana, encuestas_ventana,
    estilos_ventana, fila_interaccion, medios_ventana,
    mensajes_automaticos_ventana, metas_ventana, paleta,
    panel_de_coleccion, preguntas_en_vivo, preguntas_ventana, tema)
from guyrapu.ui.skin import filas
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _comando(nombre="A", **cambios):
    datos = {
        "nombre": nombre, "alias": [], "respuesta": "Hola", "medio": "",
        "destino": "video", "permiso": "todos", "nombres": [],
        "espera_general": 5.0, "espera_persona": 30.0, "activo": True,
        "estilo": "clasico", "segundos": 8,
    }
    datos.update(cambios)
    return datos


def _disparador(nombre="A", **cambios):
    datos = {
        "nombre": nombre, "cuando": "evento", "evento": "superchat",
        "minimo": None, "medio": "", "tarjeta": "", "estilo": "clasico",
        "segundos": 8, "permiso": "todos", "nombres": [],
        "espera_general": 5.0, "espera_persona": 30.0, "activo": True,
    }
    datos.update(cambios)
    return datos


def _mensaje(nombre="A", **cambios):
    datos = {
        "nombre": nombre, "texto": nombre, "medio": "",
        "minutos_min": 10, "minutos_max": 10, "activo": True,
        "proximo": 0.0, "destino": "chat", "estilo": "clasico",
        "segundos_pantalla": 10, "mensajes_entre": 0,
    }
    datos.update(cambios)
    return datos


def _encuesta(pregunta="A", **cambios):
    datos = {
        "pregunta": pregunta, "nombre": pregunta,
        "opciones": ["uno", "dos"], "segundos": 120,
        "destino": "video", "estilo": "clasico", "avisar": True,
    }
    datos.update(cambios)
    return datos


def _meta(nombre="A", **cambios):
    datos = {
        "nombre": nombre, "que_cuenta": "me_gusta", "objetivo": 100,
        "estilo": "", "festejo": "", "activa": True,
    }
    datos.update(cambios)
    return datos


def _medio(nombre="A", **cambios):
    datos = {
        "nombre": nombre, "descripcion": "", "tipo": "sonido",
        "archivo": nombre + ".wav", "duracion": 3,
    }
    datos.update(cambios)
    return datos


def _estilo(nombre="Mío", clave="mio"):
    return dict(estilos_aviso.FABRICA[0], nombre=nombre, clave=clave)


class MarcoMensajes(wx.Frame):
    def __init__(self):
        super().__init__(None)
        self._config = {"programados_activo": False}
        self.mi_programados_activo = mock.Mock()
        self.programador = mock.Mock()


class BasePaneles(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        inmediato = mock.patch.object(
            preguntas_ventana.wx, "CallAfter",
            side_effect=lambda funcion, *a, **k: funcion(*a, **k))
        inmediato.start()
        self.addCleanup(inmediato.stop)

    def _marco(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        return marco

    def _panel(self, tipo, con_datos=True):
        if tipo == "comandos":
            if con_datos:
                comandos_guardados.guardar(paths.comandos(), [
                    _comando("uno", atajo=2),
                    _comando("dos", activo=False, medio="fuego")])
            else:
                comandos_guardados.guardar(paths.comandos(), [])
            panel = comandos_ventana.PanelComandos(self._marco())
        elif tipo == "disparadores":
            if con_datos:
                disparadores_guardados.guardar(paths.disparadores(), [
                    _disparador("uno"),
                    _disparador("dos", activo=False, minimo=5)])
            else:
                disparadores_guardados.guardar(paths.disparadores(), [])
            panel = disparadores_ventana.PanelDisparadores(self._marco())
        elif tipo == "mensajes":
            if con_datos:
                programados.guardar(paths.mensajes_programados(), [
                    _mensaje("uno"),
                    _mensaje("dos", activo=False, texto="hola\nmundo")])
            else:
                programados.guardar(paths.mensajes_programados(), [])
            padre = MarcoMensajes()
            self.addCleanup(destruir, padre)
            panel = mensajes_automaticos_ventana.PanelMensajesAutomaticos(
                self._marco(), padre)
        elif tipo == "encuestas":
            if con_datos:
                encuestas_guardadas.guardar(paths.encuestas(), [
                    _encuesta("uno"), _encuesta("dos")])
            else:
                encuestas_guardadas.guardar(paths.encuestas(), [])
            panel = encuestas_ventana.PanelEncuestas(self._marco())
        elif tipo == "preguntas":
            marco = self._marco()
            if con_datos:
                self._sembrar_preguntas(marco)
            panel = preguntas_ventana.PanelPreguntas(marco, marco)
        elif tipo == "metas":
            if con_datos:
                metas_guardadas.guardar(paths.metas(), [
                    _meta("uno"), _meta("dos", activa=False)])
            else:
                metas_guardadas.guardar(paths.metas(), [])
            panel = metas_ventana.PanelMetas(self._marco())
        elif tipo == "medios":
            if con_datos:
                sembrados = [_medio("uno"),
                             _medio("dos", tipo="imagen", duracion=0)]
                medios_guardados.guardar(paths.medios(), sembrados)
                # El panel quita al activarse los medios sin archivo.
                carpeta = paths.carpeta_medios()
                carpeta.mkdir(parents=True, exist_ok=True)
                for medio in sembrados:
                    (carpeta / medio["archivo"]).touch()
            else:
                medios_guardados.guardar(paths.medios(), [])
            panel = medios_ventana.PanelMedios(self._marco())
        elif tipo == "estilos":
            estilos_aviso.guardar_estilos(
                paths.estilos_avisos(),
                [_estilo("Mío"), _estilo("Otro", "otro")]
                if con_datos else [])
            panel = estilos_ventana.PanelEstilos(self._marco())
        self.addCleanup(destruir, panel)
        return panel

    def _sembrar_preguntas(self, marco):
        preguntas_en_vivo.pendientes(marco)
        for autor, texto in (("Ana", "!pregunta ¿Primera?"),
                             ("Beto", "!pregunta ¿Segunda?")):
            invocacion = preguntas.leer(texto)
            marco._preguntas_en_vivo.cola.agregar(
                desde_entrante(autor, texto, "texto", "", autor[0], "",
                               "youtube"),
                invocacion.argumentos, [], 1.0)

    def _tipos(self):
        return ("comandos", "disparadores", "mensajes", "encuestas",
                "preguntas", "metas", "medios", "estilos")

    def _fila_esperada(self, tipo, panel, indice):
        if tipo == "comandos":
            if not 0 <= indice < len(panel._elementos):
                return None
            return fila_interaccion.comando(
                comandos_guardados.a_comando(panel._elementos[indice]))
        if tipo == "disparadores":
            if not 0 <= indice < len(panel._elementos):
                return None
            return fila_interaccion.disparador(
                disparadores_guardados.a_disparador(
                    panel._elementos[indice]))
        if tipo == "mensajes":
            if not 0 <= indice < len(panel._elementos):
                return None
            return fila_interaccion.mensaje(panel._elementos[indice])
        if tipo == "encuestas":
            if not 0 <= indice < len(panel._elementos):
                return None
            return fila_interaccion.encuesta(panel._elementos[indice])
        if tipo == "preguntas":
            if not 0 <= indice < len(panel._preguntas):
                return None
            return fila_interaccion.pregunta(panel._preguntas[indice])
        if tipo == "metas":
            if not 0 <= indice < len(panel._elementos):
                return None
            return fila_interaccion.meta(
                metas_guardadas.a_meta(panel._elementos[indice]))
        if tipo == "medios":
            if not 0 <= indice < len(panel._elementos):
                return None
            return fila_interaccion.medio(panel._elementos[indice])
        estilos = estilos_aviso.todos(panel._usuario)
        if not 0 <= indice < len(estilos):
            return None
        return fila_interaccion.estilo(
            estilos[indice], indice < len(estilos_aviso.FABRICA),
            panel._resueltos)

    def _texto_esperado(self, tipo, panel, indice):
        if tipo == "comandos":
            return descripcion_comando.fila(
                comandos_guardados.a_comando(panel._elementos[indice]))
        if tipo == "disparadores":
            return descripcion_disparador.fila(
                disparadores_guardados.a_disparador(
                    panel._elementos[indice]))
        if tipo == "mensajes":
            return programados.describir_mensaje(panel._elementos[indice])
        if tipo == "encuestas":
            return encuestas_guardadas.fila(panel._elementos[indice])
        if tipo == "preguntas":
            return preguntas_ventana.fila(panel._preguntas[indice])
        if tipo == "metas":
            return descripcion_meta.fila(
                metas_guardadas.a_meta(panel._elementos[indice]))
        if tipo == "medios":
            return medios.fila(panel._elementos[indice])
        estilos = estilos_aviso.todos(panel._usuario)
        return panel.fila(estilos[indice],
                          indice < len(estilos_aviso.FABRICA))


class TestFilasDibujadas(BasePaneles):

    def test_p1_cada_lista_tiene_su_funcion_de_fila(self):
        for tipo in self._tipos():
            with self.subTest(lista=tipo):
                panel = self._panel(tipo)
                funcion = filas.funcion(panel.lista)
                self.assertIsNotNone(funcion)
                self.assertTrue(filas.titulo_negrita(panel.lista))
                for indice in range(panel.lista.GetCount()):
                    self.assertEqual(
                        funcion(indice),
                        self._fila_esperada(tipo, panel, indice))

    def test_p4_cada_texto_de_la_lista_sigue_siendo_el_de_hoy(self):
        for tipo in self._tipos():
            with self.subTest(lista=tipo):
                panel = self._panel(tipo)
                for indice in range(panel.lista.GetCount()):
                    self.assertEqual(
                        panel.lista.GetString(indice),
                        self._texto_esperado(tipo, panel, indice))

    def test_p5_pausar_actualiza_la_fila_dibujada(self):
        for tipo in ("comandos", "disparadores", "mensajes", "metas"):
            with self.subTest(lista=tipo):
                panel = self._panel(tipo)
                panel.lista.SetSelection(0)
                with mock.patch.object(panel_de_coleccion, "anunciar"):
                    panel.pausar()
                funcion = filas.funcion(panel.lista)
                self.assertEqual(funcion(0), self._fila_esperada(
                    tipo, panel, 0))
                self.assertEqual(funcion(0).nota, _("Pausado"))
                self.assertEqual(panel.lista.GetString(0),
                                 self._texto_esperado(tipo, panel, 0))

    def test_p5_eliminar_el_primero_actualiza_la_fila_dibujada(self):
        with contextlib.ExitStack() as pila:
            pila.enter_context(mock.patch.object(
                panel_de_coleccion.confirmar, "preguntar", return_value=True))
            pila.enter_context(mock.patch.object(
                panel_de_coleccion, "anunciar"))
            for modulo in (preguntas_ventana, estilos_ventana):
                pila.enter_context(mock.patch.object(modulo, "anunciar"))
            for tipo in self._tipos():
                with self.subTest(lista=tipo):
                    panel = self._panel(tipo)
                    funcion = filas.funcion(panel.lista)
                    indice = (len(estilos_aviso.FABRICA)
                              if tipo == "estilos" else 0)
                    siguiente = funcion(indice + 1)
                    panel.lista.SetSelection(indice)
                    eliminar = (getattr(panel, "eliminar", None)
                                or panel._eliminar)
                    eliminar()
                    self.assertEqual(funcion(indice), siguiente)
                    self.assertEqual(panel.lista.GetString(indice),
                                     self._texto_esperado(
                                         tipo, panel, indice))

    def test_lista_vacia_y_fuera_de_rango_devuelven_none(self):
        for tipo in ("disparadores", "mensajes", "encuestas",
                     "preguntas", "metas", "medios"):
            with self.subTest(lista=tipo):
                panel = self._panel(tipo, con_datos=False)
                self.assertEqual(panel.lista.GetCount(), 1)
                funcion = filas.funcion(panel.lista)
                self.assertIsNone(funcion(0))
                self.assertIsNone(funcion(1))
        for tipo in self._tipos():
            with self.subTest(fuera=tipo):
                panel = self._panel(tipo)
                funcion = filas.funcion(panel.lista)
                self.assertIsNone(funcion(panel.lista.GetCount()))
                self.assertIsNone(funcion(-1))

    def test_p6_con_contraste_alto_no_se_aplica_la_skin(self):
        for tipo in self._tipos():
            with self.subTest(lista=tipo):
                panel = self._panel(tipo)
                with mock.patch.object(tema, "ALTO_CONTRASTE", True):
                    paleta.pintar_ventana(panel)
                self.assertFalse(getattr(panel.lista, "_vestido", False))
                self.assertIsNone(
                    getattr(panel.lista, "_pintar_skin", None))

    def test_sin_contraste_alto_las_listas_no_tienen_barra_horizontal(self):
        for tipo in self._tipos():
            with self.subTest(lista=tipo):
                with mock.patch.object(tema, "ALTO_CONTRASTE", False):
                    panel = self._panel(tipo)
                self.assertFalse(
                    panel.lista.GetWindowStyleFlag() & wx.LB_HSCROLL)


if __name__ == "__main__":
    unittest.main()
