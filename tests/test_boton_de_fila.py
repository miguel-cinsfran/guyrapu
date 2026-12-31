# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El botón de tres puntos del chat, dibujado en la fila y con el mouse."""

import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.config import TIPO_TEXTO
from guyrapu.ui import chat_acciones, chat_vacio, paleta, tema
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.lista_chat import MensajeChat, texto_fila
from guyrapu.ui.skin import boton_de_fila, filas, lienzo
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


def _registro(numero, autor, texto):
    return MensajeChat("youtube", autor, str(numero), texto, "10:00:00",
                       TIPO_TEXTO, "")


def _rect(lista, indice):
    from guyrapu.ui.skin import listas
    rect = listas._rect_fila(lista, indice)
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def _pantalla_en_fila(lista, indice):
    x, y, ancho, alto = _rect(lista, indice)
    return lista.ClientToScreen(wx.Point(x + 12, y + alto // 2))


def _color(imagen, color, zona=None):
    buscado = (color.Red(), color.Green(), color.Blue())
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if pixel == buscado:
                return True
    return False


def _color_cerca(imagen, color, tolerancia, zona=None):
    buscado = (color.Red(), color.Green(), color.Blue())
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if all(abs(a - b) <= tolerancia
                   for a, b in zip(pixel, buscado)):
                return True
    return False


class _Base(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _chat(self, registros=None, tamano=(480, 280)):
        if registros is None:
            registros = (
                ("Ana", "hola"),
                ("Beto", "buen directo"),
                ("Cris", "gracias por venir"),
            )
        dialogo = wx.Dialog(None, title="Chat con botón", size=tamano,
                            name="DialogoBotonFila")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelBotonFila")
        vs = wx.BoxSizer(wx.VERTICAL)
        lista = wx.ListBox(panel, style=filas.estilo(), name="Chat")
        tema.poner_fuente_de_lista(lista, 12)
        control = ControladorChat(
            lista, 500, activo=lambda: True,
            autor_oculto=lambda autor: False, formatear=texto_fila,
            al_superchat=mock.Mock(), config={})
        with mock.patch("guyrapu.ui.chat_vivo._snd.reproducir"):
            for numero, (autor, texto) in enumerate(registros, start=1):
                control._procesar(_registro(numero, autor, texto))
        dialogo.sesion = SimpleNamespace(live_chat_id="")
        acciones = chat_acciones.AccionesChat(
            lista, control, mock.Mock(), {},
            lambda: SimpleNamespace(enlace_directo=""), dialogo)
        lista.Bind(wx.EVT_KEY_DOWN, acciones._on_chat_key)
        lista.Bind(wx.EVT_CONTEXT_MENU, acciones._on_chat_menu)
        acciones.poner_boton()
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(externo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()
        return dialogo, lista, control, acciones

    def _capturar(self, lista, raton=None):
        ancho, alto = lista.GetSize()
        bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
        dc = wx.MemoryDC(bitmap)
        dc.SetBackground(wx.Brush(lienzo.fondo_de(lista)))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        posicion = raton if raton is not None else wx.Point(-10000, -10000)
        with mock.patch.object(
                wx, "GetMousePosition", return_value=posicion):
            lista._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return bitmap.ConvertToImage()

    def _indice_esperado(self, lista, punto):
        cliente = lista.GetClientSize()
        if not (0 <= punto.x < cliente.x and 0 <= punto.y < cliente.y):
            return None
        for indice in range(lista.GetCount()):
            _x, y, _ancho, alto = _rect(lista, indice)
            if y <= punto.y < y + alto:
                return indice
        return None


class TestBotonDeFila(_Base):

    def test_p5_el_boton_va_al_derecha_y_centrado_en_la_fila(self):
        _dialogo, lista, _control, _acciones = self._chat()
        self.assertEqual(list(lista.GetChildren()), [])
        self.assertEqual(lista.GetName(), "Chat")
        boton = boton_de_fila.de(lista)
        self.assertIsNotNone(boton)
        raton = _pantalla_en_fila(lista, 1)
        imagen = self._capturar(lista, raton)
        self.assertEqual(boton.indice(), 1)
        caja = boton.rect()
        _x, y, _ancho, alto = _rect(lista, 1)
        d = lista.FromDIP
        cliente = lista.GetClientSize()
        self.assertEqual(caja.x, cliente.width - d(8) - d(28))
        self.assertEqual(caja.width, d(28))
        self.assertEqual(caja.height, d(28))
        self.assertEqual(caja.y, y + (alto - d(28)) // 2)
        self.assertTrue(_color(imagen, _T.surface,
                               (caja.x, caja.y, caja.x + caja.width,
                                caja.y + caja.height)))
        self.assertTrue(_color_cerca(
            imagen, _T.edge, 20,
            (caja.x, caja.y, caja.x + caja.width,
             caja.y + caja.height)))
        self.assertTrue(_color_cerca(
            imagen, _T.text, 40,
            (caja.x, caja.y, caja.x + caja.width,
             caja.y + caja.height)))

    def test_p5_con_el_mouse_sobre_el_boton_el_fondo_es_soft(self):
        _dialogo, lista, _control, _acciones = self._chat()
        boton = boton_de_fila.de(lista)
        raton = _pantalla_en_fila(lista, 1)
        self._capturar(lista, raton)
        caja = boton.rect()
        centro = wx.Point(caja.x + caja.width // 2,
                          caja.y + caja.height // 2)
        punto = lista.ClientToScreen(centro)
        imagen = self._capturar(lista, punto)
        self.assertTrue(_color(
            imagen, _T.soft,
            (caja.x + 2, caja.y + 2, caja.x + caja.width - 2,
             caja.y + caja.height - 2)))

    def test_p5_al_pulsar_elige_la_fila_y_abre_el_menu_junto_al_boton(self):
        _dialogo, lista, _control, _acciones = self._chat()
        lista.SetSelection(0)
        boton = boton_de_fila.de(lista)
        self._capturar(lista, _pantalla_en_fila(lista, 1))
        caja = boton.rect()
        punto_cliente = wx.Point(
            caja.x + caja.width // 2, caja.y + caja.height // 2)
        visto = {}

        def popup(menu, *args):
            visto["seleccion"] = lista.GetSelection()
            visto["boton"] = boton.indice()
            visto["posicion"] = args[0] if args else wx.DefaultPosition
            visto["etiquetas"] = [
                item.GetItemLabelText() for item in menu.GetMenuItems()]
            return True

        evento = wx.MouseEvent(wx.wxEVT_LEFT_DOWN)
        evento.SetEventObject(lista)
        evento.SetPosition(punto_cliente)
        evento.SetLeftDown(True)
        pantalla = lista.ClientToScreen(punto_cliente)
        with mock.patch.object(lista, "PopupMenu", side_effect=popup), \
                mock.patch.object(
                    wx, "GetMousePosition", return_value=pantalla):
            lista.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(lista.GetSelection(), 1)
        self.assertEqual(visto["seleccion"], 1)
        self.assertEqual(visto["boton"], 1)
        self.assertNotEqual(visto["posicion"], wx.DefaultPosition)
        self.assertIsInstance(visto["posicion"], wx.Point)
        self.assertTrue(any("Beto" in etiqueta
                            for etiqueta in visto["etiquetas"]))
        self.assertEqual(boton.indice(), 1)

    def test_p6_sacar_el_mouse_deja_el_boton_en_ninguna_fila(self):
        _dialogo, lista, _control, _acciones = self._chat()
        boton = boton_de_fila.de(lista)
        self._capturar(lista, _pantalla_en_fila(lista, 1))
        self.assertEqual(boton.indice(), 1)
        evento = wx.MouseEvent(wx.wxEVT_LEAVE_WINDOW)
        evento.SetEventObject(lista)
        lista.GetEventHandler().ProcessEvent(evento)
        self.assertIsNone(boton.indice())

    def test_p6_la_fila_vacia_no_tiene_boton(self):
        dialogo, lista, _control, _acciones = self._chat(registros=())
        chat_vacio.poner_linea_vacia(lista)
        dialogo.Layout()
        wx.Yield()
        boton = boton_de_fila.de(lista)
        raton = _pantalla_en_fila(lista, 0)
        self._capturar(lista, raton)
        self.assertIsNone(boton.indice())
        self.assertFalse(boton.visible_en(0))

    def test_p6_con_la_lista_desplazada_y_al_agregar_mensajes(self):
        registros = tuple(("Autor", f"mensaje {numero}")
                          for numero in range(30))
        _dialogo, lista, control, _acciones = self._chat(
            registros, tamano=(480, 240))
        boton = boton_de_fila.de(lista)
        self.assertGreater(lista.GetCount(), 12)
        lista.SetFirstItem(10)
        wx.Yield()
        indice = lista.GetTopItem() + 1
        raton = _pantalla_en_fila(lista, indice)
        self._capturar(lista, raton)
        self.assertEqual(boton.indice(), indice)
        _x, y, _ancho, alto = _rect(lista, indice)
        self.assertEqual(boton.rect().y,
                         y + (alto - lista.FromDIP(28)) // 2)
        lista.SetFirstItem(18)
        wx.Yield()
        indice_despues = lista.GetTopItem() + 1
        raton = _pantalla_en_fila(lista, indice_despues)
        self._capturar(lista, raton)
        self.assertEqual(boton.indice(), indice_despues)
        cliente = lista.ScreenToClient(raton)
        with mock.patch("guyrapu.ui.chat_vivo._snd.reproducir"):
            control._pendientes = [_registro(31, "Nuevo", "último mensaje")]
            with mock.patch("guyrapu.ui.chat_vivo.wx.Window.FindFocus",
                            return_value=None):
                control.volcar()
        self._capturar(lista, raton)
        esperado = self._indice_esperado(lista, cliente)
        self.assertEqual(boton.indice(), esperado)
        if esperado is not None:
            _x, y, _ancho, alto = _rect(lista, esperado)
            self.assertEqual(boton.rect().y,
                             y + (alto - lista.FromDIP(28)) // 2)

    def test_solo_repinta_la_fila_que_pierde_y_la_que_gana(self):
        _dialogo, lista, _control, _acciones = self._chat()
        boton = boton_de_fila.de(lista)
        raton = _pantalla_en_fila(lista, 0)
        self._capturar(lista, raton)
        self.assertEqual(boton.indice(), 0)
        refrescadas = []

        def anotar(rect, *args, **kwargs):
            refrescadas.append((rect.y, rect.height))

        movimiento = wx.MouseEvent(wx.wxEVT_MOTION)
        movimiento.SetEventObject(lista)
        punto = lista.ScreenToClient(_pantalla_en_fila(lista, 1))
        movimiento.SetPosition(punto)
        with mock.patch.object(lista, "RefreshRect", side_effect=anotar):
            lista.GetEventHandler().ProcessEvent(movimiento)
        self.assertEqual(len(refrescadas), 2)
        y0 = _rect(lista, 0)[1]
        y1 = _rect(lista, 1)[1]
        self.assertEqual({y for y, _alto in refrescadas}, {y0, y1})

    def test_alto_contraste_no_dibuja_el_boton_y_el_clic_derecho_anda(self):
        dialogo, lista, _control, _acciones = self._chat()
        boton = boton_de_fila.de(lista)
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            self._capturar(lista, _pantalla_en_fila(lista, 1))
            self.assertIsNone(boton.indice())
            self.assertFalse(boton.visible_en(1))
            evento = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
            evento.SetEventObject(lista)
            x, y, _ancho, alto = _rect(lista, 2)
            evento.SetPosition(lista.ClientToScreen(
                wx.Point(x + 12, y + alto // 2)))
            with mock.patch.object(lista, "PopupMenu") as popup:
                lista.GetEventHandler().ProcessEvent(evento)
            popup.assert_called_once()
            self.assertEqual(lista.GetSelection(), 2)


if __name__ == "__main__":
    unittest.main()
