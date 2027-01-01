# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las listas de Restream dibujan la fila de su elemento sin cambiar su texto.

Abre ventanas.
"""

import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import wx

from guyrapu.restream import eventos as eventos_restream
from guyrapu.restream import perfiles, resumen_cuenta
from guyrapu.restream.api import Canal
from guyrapu.restream.perfiles import Perfil
from guyrapu.ui import (
    fila_restream, paleta, restream_pagina_destinos,
    restream_pagina_eventos, restream_pagina_perfiles, tema)
from guyrapu.ui.skin import filas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


def _segundos(anio, mes, dia, hora, minuto):
    return datetime(anio, mes, dia, hora, minuto,
                    tzinfo=timezone.utc).timestamp()


def _evento(**cambios):
    datos = dict(
        id="fa2f5c54-4de5-4118-a4b0-925c648c49d6",
        estado="upcoming",
        titulo="Charla",
        descripcion="Una charla",
        programado=_segundos(2026, 11, 5, 20, 30),
        empezado=None,
        terminado=None,
        destinos=(),
    )
    datos.update(cambios)
    return eventos_restream.Evento(**datos)


def _perfil(nombre="Canal", **cambios):
    datos = dict(nombre=nombre, canales=(1,), orientacion="horizontal",
                 youtube=False, chat="", directo={})
    datos.update(cambios)
    return Perfil(**datos)


def _canal(identificador=1, plataforma="TikTok", nombre="uno",
           activo=True):
    return Canal(identificador, 67, plataforma, nombre, "", activo)


def _esperar(prueba, limite=5.0):
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        wx.Yield()
        if prueba():
            return True
        time.sleep(0.01)
    wx.Yield()
    return prueba()


def _lista(pagina):
    return getattr(pagina, "lista", None) or pagina.lista_perfiles


class BaseRestream(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.ruta = Path(self.temporal.name) / "perfiles_restream.json"

    def _marco(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        return marco

    def _destinos(self, canales=()):
        pagina = restream_pagina_destinos.PaginaDestinos(
            self._marco(), lambda: None, lambda: None, lambda: None,
            esta_conectada=lambda: True)
        self.addCleanup(destruir, pagina)
        pagina.mostrar(canales)
        return pagina

    def _eventos(self, eventos=(), leer_eventos=None):
        pagina = restream_pagina_eventos.PaginaEventos(
            self._marco(), leer_eventos or (lambda tipo: []), None,
            lambda: {}, lambda: True)
        self.addCleanup(destruir, pagina)
        pagina._eventos_listos(list(eventos), pagina._tipo)
        return pagina

    def _perfiles(self, guardados=(), nombres=None, leidos=True):
        nombres = ({1: "TikTok: uno", 2: "YouTube: dos"}
                   if nombres is None else nombres)
        perfiles.guardar(self.ruta, list(guardados))
        pagina = restream_pagina_perfiles.PaginaPerfiles(
            self._marco(), self.ruta, lambda: [],
            nombres_destinos=lambda: dict(nombres),
            destinos_leidos=lambda: leidos,
            esta_conectada=lambda: True)
        self.addCleanup(destruir, pagina)
        return pagina

    def _hueco_lista_botones(self, pagina, lista, boton):
        pagina.SetSize((700, 600))
        pendientes = [pagina]
        while pendientes:
            actual = pendientes.pop()
            if actual.GetSizer() is not None:
                actual.Layout()
            pendientes.extend(actual.GetChildren())
        return (rect_visible(boton).y
                - (rect_visible(lista).y + rect_visible(lista).height))


class TestFilasDibujadas(BaseRestream):

    def test_p1_cada_lista_tiene_su_funcion_en_negrita_y_su_fila(self):
        paginas = (
            ("destinos", self._destinos((_canal(),)),
             fila_restream.destino(_canal())),
            ("eventos", self._eventos((_evento(),)),
             fila_restream.evento(
                 _evento(), eventos_restream.TIPO_PROXIMOS)),
            ("perfiles", self._perfiles((_perfil(),)),
             fila_restream.perfil(
                 _perfil(), {1: "TikTok: uno", 2: "YouTube: dos"}, True)),
        )
        for nombre, pagina, esperada in paginas:
            with self.subTest(lista=nombre):
                lista = _lista(pagina)
                funcion = filas.funcion(lista)
                self.assertIsNotNone(funcion)
                self.assertTrue(filas.titulo_negrita(lista))
                for indice in range(lista.GetCount()):
                    self.assertEqual(funcion(indice), esperada)

    def test_p5_cada_fila_conserva_el_texto_de_hoy(self):
        destinos = restream_pagina_destinos
        canales = (_canal(), _canal(2, "YouTube", "dos", False))
        pagina = self._destinos(canales)
        for indice, canal in enumerate(canales):
            self.assertEqual(
                pagina.lista.GetString(indice),
                destinos.texto_de_destino(canal))

        eventos = (_evento(), _evento(programado=None))
        pagina = self._eventos(eventos)
        for indice, evento in enumerate(eventos):
            self.assertEqual(
                pagina.lista.GetString(indice),
                eventos_restream.fila(evento, pagina._tipo))

        perfiles_guardados = (
            _perfil("Canal"),
            _perfil("Sin destinos", canales=()),
            _perfil("Falta uno", canales=(1, 2)),
        )
        nombres = {1: "TikTok: uno"}
        pagina = self._perfiles(perfiles_guardados, nombres)
        for indice, perfil in enumerate(perfiles_guardados):
            self.assertEqual(
                pagina.lista_perfiles.GetString(indice),
                resumen_cuenta.fila_perfil(perfil, nombres, True))

    def test_p6_al_cambiar_el_tipo_de_evento_la_fila_muestra_los_nuevos(
            self):
        proximo = _evento()
        directo = _evento(
            id="0b6b1f7e-2f34-4d0a-9c11-4c3f7d2a5e10",
            estado="live", titulo="En vivo", programado=None,
            empezado=_segundos(2026, 11, 5, 20, 30))
        por_tipo = {
            eventos_restream.TIPO_PROXIMOS: [proximo],
            eventos_restream.TIPO_EN_DIRECTO: [directo],
        }
        pagina = self._eventos(
            leer_eventos=lambda tipo: list(por_tipo.get(tipo, ())))
        pagina.al_mostrarse()
        self.assertTrue(_esperar(lambda: pagina._eventos == [proximo]))
        funcion = filas.funcion(pagina.lista)
        self.assertEqual(
            funcion(0),
            fila_restream.evento(proximo, eventos_restream.TIPO_PROXIMOS))
        pagina.cho_mostrar.SetSelection(1)
        pagina._al_cambiar_mostrar(None)
        self.assertTrue(_esperar(
            lambda: pagina._eventos == [directo]
            and pagina.lista.GetString(0) == eventos_restream.fila(
                directo, eventos_restream.TIPO_EN_DIRECTO)))
        self.assertEqual(
            funcion(0),
            fila_restream.evento(
                directo, eventos_restream.TIPO_EN_DIRECTO))

    def test_p6_al_dejar_un_destino_apagado_la_fila_muestra_la_nota(self):
        canal = _canal(activo=True)
        pagina = self._destinos((canal,))
        funcion = filas.funcion(pagina.lista)
        self.assertEqual(funcion(0).nota, "")
        apagado = _canal(activo=False)
        pagina.mostrar((apagado,))
        self.assertEqual(funcion(0), fila_restream.destino(apagado))
        self.assertEqual(funcion(0).nota, "Desactivado")
        self.assertEqual(
            pagina.lista.GetString(0),
            restream_pagina_destinos.texto_de_destino(apagado))

    def test_p4_la_falta_de_un_destino_se_dibuja_solo_con_la_cuenta_leida(self):
        for leidos, nota in ((True, "Falta un destino"), (False, "")):
            with self.subTest(leidos=leidos):
                pagina = self._perfiles(
                    (_perfil(canales=(1, 9)),), leidos=leidos)
                funcion = filas.funcion(pagina.lista_perfiles)
                self.assertEqual(funcion(0).nota, nota)

    def test_p6_al_actualizar_los_perfiles_la_fila_muestra_los_nuevos(self):
        pagina = self._perfiles((_perfil("Canal"),))
        funcion = filas.funcion(pagina.lista_perfiles)
        self.assertEqual(funcion(0).principal, "Canal")
        perfiles.guardar(self.ruta, [_perfil("Nuevo", orientacion="vertical")])
        pagina.actualizar()
        self.assertEqual(
            funcion(0), fila_restream.perfil(
                _perfil("Nuevo", orientacion="vertical"),
                {1: "TikTok: uno", 2: "YouTube: dos"}, True))

    def test_p7_con_contraste_alto_no_se_aplica_la_skin(self):
        paginas = (self._destinos(), self._eventos(), self._perfiles())
        for pagina in paginas:
            with mock.patch.object(tema, "ALTO_CONTRASTE", True):
                paleta.pintar_ventana(pagina)
            lista = _lista(pagina)
            self.assertFalse(getattr(lista, "_vestido", False))
            self.assertIsNone(getattr(lista, "_pintar_skin", None))

    def test_p7_sin_contraste_alto_las_tres_listas_no_tienen_barra(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            paginas = (self._destinos(), self._eventos(), self._perfiles())
        for pagina in paginas:
            self.assertFalse(
                _lista(pagina).GetWindowStyleFlag() & wx.LB_HSCROLL)

    def test_p4_al_llenarse_muestra_el_detalle_del_primero(self):
        primero = _evento(titulo="Primero")
        segundo = _evento(
            id="0b6b1f7e-2f34-4d0a-9c11-4c3f7d2a5e10", titulo="Segundo")
        pagina = self._eventos((primero, segundo))
        self.assertIs(pagina.seleccionado(), primero)
        self.assertEqual(
            pagina.detalle.GetValue(),
            eventos_restream.detalle(primero, {}))

    def test_p5_hueco_de_doce_entre_la_lista_y_sus_botones(self):
        casos = (
            ("Destinos", self._destinos((_canal(),)), "btn_agregar"),
            ("Perfiles", self._perfiles((_perfil(),)), "btn_nuevo"),
        )
        for nombre, pagina, atributo in casos:
            with self.subTest(pagina=nombre):
                lista = _lista(pagina)
                self.assertEqual(
                    self._hueco_lista_botones(
                        pagina, lista, getattr(pagina, atributo)),
                    lista.FromDIP(12))

    def test_lista_vacia_y_fuera_de_rango_devuelven_none(self):
        paginas = (
            self._destinos(()),
            self._eventos(()),
            self._perfiles(()),
        )
        for pagina in paginas:
            lista = _lista(pagina)
            self.assertEqual(lista.GetCount(), 1)
            funcion = filas.funcion(lista)
            self.assertIsNone(funcion(0))
            self.assertIsNone(funcion(1))
            self.assertIsNone(funcion(-1))
        for pagina in (self._destinos((_canal(),)),
                       self._eventos((_evento(),)),
                       self._perfiles((_perfil(),))):
            lista = _lista(pagina)
            funcion = filas.funcion(lista)
            self.assertIsNone(funcion(lista.GetCount()))
            self.assertIsNone(funcion(-1))


if __name__ == "__main__":
    unittest.main()
