# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El clic derecho elige la fila señalada y abre su menú en todas las listas."""

import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.obs.obs_escena import FilaFuente
from guyrapu.restream import eventos as eventos_restream
from guyrapu.restream.api import Canal
from guyrapu.ui import (
    escena_menu_fuente, escena_pagina_audio, escena_pagina_fuentes,
    restream_menus, restream_pagina_destinos, restream_pagina_eventos)
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.skin import listas
from tests.ventanas_prueba import app_de_prueba, destruir


FUENTES = (
    FilaFuente("Cámara", "Cámara, visible", True, False, tipo="cámara"),
    FilaFuente("Juego", "Juego, visible", True, False, tipo="captura"),
    FilaFuente("Chat", "Chat, visible", True, False, tipo="navegador"),
)
AUDIO = (
    ("Mic/Aux", False, ()),
    ("Juego", False, ()),
    ("Música", True, ()),
)


class _Operaciones:

    en_vuelo = False
    cerrando = False

    def puede_correr(self, necesita_conexion=True):
        return True

    def en_hilo(self, funcion, al_terminar=None):
        resultado = funcion()
        if al_terminar is not None:
            al_terminar(resultado)


class _GestorAudio:

    def __init__(self, datos=AUDIO):
        self._datos = tuple(datos)
        self._silencios = {nombre: silenciada
                           for nombre, silenciada, _filtros in self._datos}

    def fuentes_audio(self, parada=None):
        return tuple(nombre for nombre, _s, _f in self._datos)

    def silenciada(self, fuente, parada=None):
        return bool(self._silencios.get(fuente, False))

    def alternar_silencio(self, fuente, parada=None):
        self._silencios[fuente] = not self._silencios.get(fuente, False)
        return self._silencios[fuente]


def _canal(identificador, nombre):
    return Canal(identificador, 67, "YouTube", nombre, "https://a", True)


def _evento(identificador, titulo):
    return eventos_restream.Evento(
        id=identificador, estado="upcoming", titulo=titulo,
        descripcion="Descripción de " + titulo, programado=1800000000.0,
        empezado=None, terminado=None, destinos=())


def _rect_lista(lista, indice):
    if isinstance(lista, wx.ListCtrl):
        rect = lista.GetItemRect(indice)
        return rect.x, rect.y, rect.width, rect.height
    rect = listas._rect_fila(lista, indice)
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def _evento_en(lista, indice):
    x, y, ancho, alto = _rect_lista(lista, indice)
    punto = wx.Point(max(4, min(x + 20, x + ancho - 4)), y + alto // 2)
    pantalla = lista.ClientToScreen(punto)
    evento = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
    evento.SetEventObject(lista)
    evento.SetPosition(pantalla)
    return evento


def _evento_debajo(lista):
    x, y, ancho, alto = _rect_lista(lista, lista.GetCount() - 1)
    cliente = lista.GetClientSize()
    y2 = min(cliente.height - 1, y + alto + 3)
    punto = wx.Point(max(4, min(x + 20, cliente.width - 4)), y2)
    pantalla = lista.ClientToScreen(punto)
    evento = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
    evento.SetEventObject(lista)
    evento.SetPosition(pantalla)
    return evento


class _Base(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _mostrar(self, marco):
        marco.ShowWithoutActivating()
        marco.Layout()
        wx.Yield()

    def _ventana(self, control):
        marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(control, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        self._mostrar(marco)
        return marco


class TestClicDerechoEnLasListas(_Base):

    def _casos(self):
        casos = []

        marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        lista = wx.ListBox(panel, style=wx.LB_SINGLE, name="Acciones")
        pieza = ListaConAcciones(
            lista,
            (Accion("marcar", "&Marcar", lambda: None, varios=True,
                    motivo_indices=lambda indices: "Fila " + str(indices)),),
            "Sin elementos.")
        pieza.fijar(["Ana", "Beto", "Cris"])
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        self._mostrar(marco)
        casos.append({
            "nombre": "ListaConAcciones",
            "lista": lista,
            "seleccion": pieza.indices,
            "extra": {},
            "menu_ok": lambda etiquetas, extra: any(
                "fila [2]" in etiqueta.lower() for etiqueta in etiquetas),
        })

        marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        pagina = escena_pagina_fuentes.PaginaFuentes(
            panel, SimpleNamespace(_config={}), object(), _Operaciones(),
            object(), lambda: "Principal")
        pagina.cargar(FUENTES, FUENTES[0].nombre)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(pagina, 1, wx.EXPAND)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        self._mostrar(marco)
        extra = {}
        real = escena_menu_fuente.menu_de_fuente

        def envolver(fila, acciones, extra=extra, real=real):
            extra["fila"] = fila
            return real(fila, acciones)
        parche = mock.patch.object(
            escena_menu_fuente, "menu_de_fuente", side_effect=envolver)
        parche.start()
        self.addCleanup(parche.stop)
        casos.append({
            "nombre": "Fuentes",
            "lista": pagina.lst_fuentes,
            "seleccion": lambda pagina=pagina: [pagina.lista_vacia.indice()],
            "extra": extra,
            "menu_ok": lambda etiquetas, datos, pagina=pagina: (
                datos.get("fila") is FUENTES[2]
                and pagina._fila() is FUENTES[2]),
        })

        marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        pagina = escena_pagina_audio.PaginaAudio(
            panel, SimpleNamespace(_config={"obs_microfono": "Mic/Aux"}),
            _GestorAudio(), _Operaciones())
        pagina._poner_filas(AUDIO, "Mic/Aux")
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(pagina, 1, wx.EXPAND)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        self._mostrar(marco)
        casos.append({
            "nombre": "Audio",
            "lista": pagina.lst_audio,
            "seleccion": lambda pagina=pagina: [pagina.lista_vacia.indice()],
            "extra": {},
            "menu_ok": lambda etiquetas, extra, pagina=pagina: (
                pagina.fuente() == "Música"
                and pagina.chk_silenciar.GetValue() is True),
        })

        marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        canales = (_canal(1, "uno"), _canal(2, "dos"), _canal(3, "tres"))
        pagina = restream_pagina_destinos.PaginaDestinos(
            panel, lambda: None, lambda: None, lambda: None,
            esta_conectada=lambda: True)
        pagina.mostrar(canales)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(pagina, 1, wx.EXPAND)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        self._mostrar(marco)
        extra = {}
        real = restream_menus.menu_destino

        def envolver_destino(destino, acciones, extra=extra, real=real):
            extra["destino"] = destino
            return real(destino, acciones)
        parche = mock.patch.object(
            restream_menus, "menu_destino", side_effect=envolver_destino)
        parche.start()
        self.addCleanup(parche.stop)
        casos.append({
            "nombre": "Destinos",
            "lista": pagina.lista,
            "seleccion": lambda pagina=pagina: [pagina.lista.GetSelection()],
            "extra": extra,
            "menu_ok": lambda etiquetas, datos, pagina=pagina, canales=canales: (
                datos.get("destino") is canales[2]
                and pagina.seleccionado() is canales[2]),
        })

        marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        eventos = (_evento("e1", "Primero"), _evento("e2", "Segundo"),
                   _evento("e3", "Tercero"))
        pagina = restream_pagina_eventos.PaginaEventos(
            panel, lambda tipo: [], None, lambda: {}, lambda: True)
        pagina._eventos_listos(eventos, pagina._tipo)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(pagina, 1, wx.EXPAND)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        self._mostrar(marco)
        casos.append({
            "nombre": "Eventos",
            "lista": pagina.lista,
            "seleccion": lambda pagina=pagina: [pagina.lista.GetSelection()],
            "extra": {},
            "menu_ok": lambda etiquetas, extra, pagina=pagina, eventos=eventos: (
                pagina.seleccionado() is eventos[2]
                and "Tercero" in pagina.detalle.GetValue()),
        })
        return casos

    def _capturar_popup(self, lista, accion):
        capturado = {"etiquetas": [], "veces": 0}

        def falso(menu, *args, **kwargs):
            capturado["veces"] += 1
            capturado["etiquetas"] = [
                item.GetItemLabelText() for item in menu.GetMenuItems()]
            return True

        with mock.patch.object(lista, "PopupMenu", side_effect=falso):
            accion()
        return capturado

    def test_p1_el_clic_derecho_elige_la_fila_senalada_y_abre_su_menu(self):
        for caso in self._casos():
            with self.subTest(lista=caso["nombre"]):
                lista = caso["lista"]
                lista.SetSelection(0)
                capturado = self._capturar_popup(
                    lista, lambda: lista.ProcessEvent(_evento_en(lista, 2)))
                self.assertEqual(caso["seleccion"](), [2])
                self.assertEqual(capturado["veces"], 1)
                self.assertTrue(caso["menu_ok"](
                    capturado["etiquetas"], caso["extra"]), caso["nombre"])

    def test_p3_el_clic_derecho_debajo_de_la_ultima_fila_no_cambia(self):
        for caso in self._casos():
            with self.subTest(lista=caso["nombre"]):
                lista = caso["lista"]
                lista.SetSelection(0)
                self._capturar_popup(
                    lista, lambda: lista.ProcessEvent(_evento_debajo(lista)))
                self.assertEqual(caso["seleccion"](), [0])

    def test_p4_teclado_abre_el_menu_de_lo_elegido(self):
        for nombre, codigo, mayusculas in (
                ("aplicaciones", wx.WXK_WINDOWS_MENU, False),
                ("mayus+f10", wx.WXK_F10, True)):
            for caso in self._casos():
                lista = caso["lista"]
                with self.subTest(lista=caso["nombre"], tecla=nombre):
                    lista.SetSelection(1)
                    antes = caso["seleccion"]()
                    capturado = {"veces": 0}

                    def falso(menu, *args, **kwargs):
                        capturado["veces"] += 1
                        return True

                    evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
                    evento.SetEventObject(lista)
                    evento.KeyCode = codigo
                    if mayusculas:
                        evento.SetShiftDown(True)
                    with mock.patch.object(
                            lista, "PopupMenu", side_effect=falso):
                        lista.GetEventHandler().ProcessEvent(evento)
                    self.assertEqual(capturado["veces"], 1)
                    self.assertEqual(caso["seleccion"](), antes)


class TestUnEventoPorClicDerecho(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None, size=(480, 360))
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.marco.SetSizer(wx.BoxSizer(wx.VERTICAL))
        self.marco.GetSizer().Add(self.panel, 1, wx.EXPAND)

    def _probar(self, lista, pieza, evento, escuchar):
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(lista, 1, wx.EXPAND)
        self.panel.SetSizer(vs)
        pieza.fijar(["Ana", "Beto", "Cris"], 0)
        self.marco.ShowWithoutActivating()
        self.marco.Layout()
        wx.Yield()
        vistos = []
        lista.Bind(escuchar, lambda evento: vistos.append(
            lista.GetSelection() if hasattr(lista, "GetSelection")
            else lista.GetFirstSelected()))
        with mock.patch.object(lista, "PopupMenu"):
            lista.ProcessEvent(evento(lista, 2))
        self.assertEqual(vistos, [2])
        with mock.patch.object(lista, "PopupMenu"):
            lista.ProcessEvent(evento(lista, 2))
        self.assertEqual(vistos, [2])
        with mock.patch.object(lista, "PopupMenu"):
            lista.ProcessEvent(evento(lista, 1))
        self.assertEqual(vistos, [2, 1])

    def test_p1_un_solo_evento_en_listbox(self):
        lista = wx.ListBox(self.panel, style=wx.LB_SINGLE, name="Lista")
        pieza = ListaConAcciones(
            lista, (Accion("ver", "&Ver", lambda: None),),
            "Sin elementos.")
        self._probar(lista, pieza, _evento_en, wx.EVT_LISTBOX)

    def test_p1_un_solo_evento_en_listctrl(self):
        control = wx.ListCtrl(
            self.panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL, name="Lista")
        control.InsertColumn(0, "Nombre", width=200)
        lista = control
        pieza = ListaConAcciones(
            control, (Accion("ver", "&Ver", lambda: None),),
            "Sin elementos.")
        self._probar(lista, pieza, _evento_en, wx.EVT_LIST_ITEM_SELECTED)


class TestCargaAlElegirConElEvento(unittest.TestCase):
    """Elegir por código avisa lo mismo que un clic izquierdo."""

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None, size=(480, 360))
        self.addCleanup(destruir, self.marco)
        self.lista = wx.ListBox(
            self.marco, style=wx.LB_SINGLE, name="Lista")
        self.pieza = ListaConAcciones(
            self.lista, (Accion("ver", "&Ver", lambda: None),),
            "Sin elementos.")
        self.pieza.fijar(["Ana", "Beto", "Cris"])
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(self.lista, 1, wx.EXPAND)
        self.marco.SetSizer(vs)
        self.marco.ShowWithoutActivating()
        self.marco.Layout()
        wx.Yield()
        self.vistos = []
        self.lista.Bind(
            wx.EVT_LISTBOX,
            lambda evento: self.vistos.append(self.lista.GetSelection()))

    def test_el_clic_derecho_manda_el_evento_de_seleccion(self):
        self.lista.SetSelection(0)
        del self.vistos[:]
        with mock.patch.object(self.lista, "PopupMenu"):
            self.lista.ProcessEvent(_evento_en(self.lista, 2))
        self.assertEqual(self.lista.GetSelection(), 2)
        self.assertEqual(self.vistos, [2])



if __name__ == "__main__":
    unittest.main()
