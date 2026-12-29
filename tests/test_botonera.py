# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La botonera común de las listas con acciones.

Abre ventanas.
"""

import ast
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui import botonera
from guyrapu.ui.lista_pura import Accion
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir

PAGINAS = (
    "comandos_ventana.py", "disparadores_ventana.py", "encuestas_ventana.py",
    "estilos_ventana.py", "medios_ventana.py",
    "mensajes_automaticos_ventana.py", "metas_ventana.py",
    "palabras_bloqueadas_ventana.py", "preguntas_ventana.py",
    "obs_pagina_perfiles.py",
)
PAGINAS_INTERACCION = PAGINAS[:9]


def _usa_botonera(ruta):
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.ImportFrom):
            continue
        if nodo.module == "guyrapu.ui.botonera":
            return True
        if nodo.module == "guyrapu.ui" and any(
                nombre.name == "botonera" for nombre in nodo.names):
            return True
    return False


def _usa_armar_pagina(ruta):
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if (isinstance(nodo, ast.Attribute) and nodo.attr == "armar_pagina"
                and isinstance(nodo.value, ast.Name)
                and nodo.value.id == "botonera"):
            return True
    return False


class TestBotonera(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.addCleanup(destruir, self.panel)

    def _medir(self, fila, ancho=360):
        contenido = wx.BoxSizer(wx.VERTICAL)
        contenido.Add(fila, 0, wx.EXPAND)
        self.panel.SetSizer(contenido)
        exterior = wx.BoxSizer(wx.VERTICAL)
        exterior.Add(self.panel, 1, wx.EXPAND)
        self.marco.SetSizer(exterior)
        self.marco.SetClientSize((ancho, 300))
        self.marco.Show()
        self.addCleanup(self.marco.Hide)
        self.marco.SendSizeEvent()
        self.marco.Layout()

    def test_los_botones_son_iguales_y_forman_columnas(self):
        etiquetas = ["A", "BBBB", "CC", "DDDDDDDD", "EEEEEE"]
        acciones = [Accion(str(indice), texto, lambda: None)
                    for indice, texto in enumerate(etiquetas)]
        fila = botonera.armar(self.panel, acciones, mock.Mock())
        self._medir(fila)
        botones = [hijo for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertEqual(len(botones), len(etiquetas))
        anchos = {boton.GetSize().width for boton in botones}
        self.assertEqual(len(anchos), 1)
        self.assertGreaterEqual(anchos.pop(), 96)
        filas = {}
        for boton in botones:
            filas.setdefault(boton.GetPosition().y, []).append(boton)
        self.assertGreaterEqual(len(filas), 2)
        primeros = []
        for en_fila in sorted(filas.values(),
                              key=lambda fila: fila[0].GetPosition().y):
            en_fila.sort(key=lambda boton: boton.GetPosition().x)
            if primeros:
                self.assertEqual(en_fila[0].GetPosition().x,
                                 primeros[0].GetPosition().x)
                self.assertEqual(
                    en_fila[0].GetPosition().y - (
                        primeros[-1].GetPosition().y
                        + primeros[-1].GetSize().height), 8)
            else:
                self.assertGreaterEqual(len(en_fila), 2)
            for anterior, siguiente in zip(en_fila, en_fila[1:]):
                self.assertEqual(
                    siguiente.GetPosition().x - (
                        anterior.GetPosition().x
                        + anterior.GetSize().width), 8)
            primeros = en_fila

    def test_el_ancho_sigue_al_boton_mas_ancho(self):
        etiquetas = ["A", "Un texto bastante más largo que los demás", "BB"]
        acciones = [Accion(str(indice), texto, lambda: None)
                    for indice, texto in enumerate(etiquetas)]
        fila = botonera.armar(self.panel, acciones, mock.Mock())
        self._medir(fila)
        botones = [hijo for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertEqual(len({boton.GetSize().width for boton in botones}), 1)
        self.assertGreater(botones[0].GetSize().width, 96)

    def test_boton_de_accion_nombra_ejecuta_y_pinta_solo_eliminar(self):
        lista = mock.Mock()
        eliminar = botonera.boton_de_accion(
            self.panel, lista, "E&liminar", "Eliminar", "eliminar")
        editar = botonera.boton_de_accion(
            self.panel, lista, "&Editar", "Editar", "editar")
        self.assertEqual(eliminar.GetName(), "Eliminar")
        self.assertEqual(editar.GetName(), "Editar")
        self.assertEqual(eliminar.GetForegroundColour(), _T.red)
        self.assertNotEqual(editar.GetForegroundColour(), _T.red)
        evento = wx.CommandEvent(wx.wxEVT_BUTTON, eliminar.GetId())
        eliminar.GetEventHandler().ProcessEvent(evento)
        lista.ejecutar.assert_called_once_with("eliminar")

    def test_boton_de_accion_dice_a_windows_su_nombre_y_no_su_etiqueta(self):
        from tests.test_nombre_msaa import _accesible
        boton = botonera.boton_de_accion(
            self.panel, mock.Mock(), "Pre&parar…", "Preparar perfiles…",
            "preparar")
        self.assertEqual("Preparar perfiles",
                         _accesible(boton.GetHandle()).accName(0).rstrip("…"))

    def test_las_diez_paginas_usan_la_botonera(self):
        raiz = Path(__file__).resolve().parent.parent
        for nombre in PAGINAS:
            self.assertTrue(
                _usa_botonera(raiz / "guyrapu" / "ui" / nombre),
                f"{nombre} no usa la botonera")

    def test_las_nueve_paginas_de_interaccion_usan_armar_pagina(self):
        raiz = Path(__file__).resolve().parent.parent
        for nombre in PAGINAS_INTERACCION:
            with self.subTest(pagina=nombre):
                self.assertTrue(
                    _usa_armar_pagina(raiz / "guyrapu" / "ui" / nombre),
                    f"{nombre} no usa armar_pagina")

    def _acciones(self):
        return [
            Accion("agregar", "A&gregar", lambda: None,
                   necesita_elemento=False),
            Accion("editar", "&Editar", lambda: None),
            Accion("pausar", "&Pausar o reanudar", lambda: None),
            Accion("duplicar", "&Duplicar", lambda: None),
            Accion("exportar", "Expo&rtar", lambda: None,
                   necesita_elemento=False),
            Accion("eliminar", "E&liminar", lambda: None),
        ]

    def test_armar_pagina_pone_en_orden_principal_y_eliminar_aparte(self):
        fila = botonera.armar_pagina(
            self.panel, self._acciones(), mock.Mock(),
            ("agregar", "editar", "pausar"))
        self._medir(fila, ancho=900)
        botones = [hijo for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertEqual(
            [boton.GetLabel() for boton in botones],
            ["A&gregar", "&Editar", "&Pausar o reanudar",
             "Más accio&nes", "E&liminar"])
        self.assertEqual(botones[-2].GetName(), "Más acciones")
        self.assertEqual(bototes_principal(botones[0]), True)
        self.assertEqual(botones[0].GetBackgroundColour(), _T.primary)
        self.assertEqual(botones[0].GetForegroundColour(), _T.primary_t)
        self.assertEqual(botones[-1].GetBackgroundColour(), _T.btn)
        self.assertEqual(botones[-1].GetForegroundColour(), _T.red)
        self.assertEqual(
            botones[-1].GetPosition().x
            - (botones[-2].GetPosition().x + botones[-2].GetSize().width),
            24)
        for anterior, siguiente in zip(botones[:-2], botones[1:-1]):
            self.assertEqual(
                siguiente.GetPosition().x
                - (anterior.GetPosition().x + anterior.GetSize().width), 8)

    def test_armar_pagina_cada_boton_mide_su_texto_con_minimo(self):
        fila = botonera.armar_pagina(
            self.panel, self._acciones(), mock.Mock(),
            ("agregar", "pausar"))
        self._medir(fila, ancho=900)
        botones = {boton.GetLabel(): boton for boton in self.panel.GetChildren()
                   if isinstance(boton, wx.Button)}
        self.assertGreaterEqual(botones["A&gregar"].GetSize().width, 96)
        self.assertGreater(botones["&Pausar o reanudar"].GetSize().width,
                           botones["A&gregar"].GetSize().width)
        mas = botones["Más accio&nes"]
        sin_marca = wx.Button(self.panel, label="Más accio&nes")
        self.addCleanup(destruir, sin_marca)
        self.assertGreaterEqual(
            mas.GetMinSize().width,
            max(96, sin_marca.GetBestSize().width + mas.FromDIP(16)))

    def test_armar_pagina_al_angostar_pasa_sin_sangria(self):
        fila = botonera.armar_pagina(
            self.panel, self._acciones(), mock.Mock(),
            ("agregar", "editar", "pausar"))
        self._medir(fila, ancho=260)
        botones = [hijo for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        filas = {}
        for boton in botones:
            filas.setdefault(boton.GetPosition().y, []).append(boton)
        self.assertGreaterEqual(len(filas), 2)
        y_primero = min(filas)
        x_primero = min(boton.GetPosition().x for boton in filas[y_primero])
        for y, en_fila in filas.items():
            with self.subTest(y=y):
                self.assertEqual(
                    min(boton.GetPosition().x for boton in en_fila),
                    x_primero)

    def test_armar_pagina_sin_mas_acciones_cuando_todo_tiene_boton(self):
        acciones = [
            Accion("agregar", "A&gregar", lambda: None,
                   necesita_elemento=False),
            Accion("editar", "&Editar", lambda: None),
            Accion("eliminar", "E&liminar", lambda: None),
        ]
        botonera.armar_pagina(self.panel, acciones, mock.Mock(),
                              ("agregar", "editar"))
        botones = [hijo for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertEqual([boton.GetLabel() for boton in botones],
                         ["A&gregar", "&Editar", "E&liminar"])

    def test_armar_pagina_mas_acciones_abre_las_que_no_tienen_boton(self):
        lista = mock.Mock()
        botonera.armar_pagina(self.panel, self._acciones(), lista,
                              ("agregar", "editar", "pausar"))
        botones = {boton.GetLabel(): boton for boton in self.panel.GetChildren()
                   if isinstance(boton, wx.Button)}
        mas = botones["Más accio&nes"]
        self.assertTrue(getattr(mas, "_abre_menu", False))
        evento = wx.CommandEvent(wx.wxEVT_BUTTON, mas.GetId())
        evento.SetEventObject(mas)
        mas.GetEventHandler().ProcessEvent(evento)
        lista.abrir_mas.assert_called_once_with(
            mas, ("duplicar", "exportar"))

    def test_solo_mas_acciones_se_lee_como_boton_de_menu(self):
        from guyrapu.core import nombre_msaa
        from tests.test_nombre_msaa import _accesible
        botonera.armar_pagina(self.panel, self._acciones(), mock.Mock(),
                              ("agregar", "editar", "pausar"))
        de_menu = [boton.GetName() for boton in self.panel.GetChildren()
                   if isinstance(boton, wx.Button)
                   and _accesible(boton.GetHandle()).accRole(0)
                   == nombre_msaa.ROLE_SYSTEM_BUTTONMENU]
        self.assertEqual(["Más acciones"], de_menu)

    def test_armar_pagina_ata_los_aceleradores_del_menu(self):
        lista = mock.Mock()
        botonera.armar_pagina(self.panel, self._acciones(), lista,
                              ("agregar", "editar", "pausar"))
        self.assertTrue(self.panel.GetAcceleratorTable().IsOk())
        self.assertTrue(self.panel._tabla_aceleradores.IsOk())
        self.assertEqual(set(self.panel._aceleradores),
                         {"duplicar", "exportar"})
        for clave, codigo in self.panel._aceleradores.items():
            with self.subTest(clave=clave):
                lista.ejecutar.reset_mock()
                evento = wx.CommandEvent(wx.EVT_MENU.typeId, codigo)
                self.panel.GetEventHandler().ProcessEvent(evento)
                lista.ejecutar.assert_called_once_with(clave)


def bototes_principal(boton):
    return (boton.GetBackgroundColour() == _T.primary
            and boton.GetForegroundColour() == _T.primary_t)


if __name__ == "__main__":
    unittest.main()
