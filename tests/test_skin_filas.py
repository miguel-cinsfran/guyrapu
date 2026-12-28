# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del dibujo de filas de dos renglones sobre ventanas reales."""

import queue
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.config import TIPO_MIEMBRO, TIPO_SUPERCHAT, TIPO_TEXTO
from guyrapu.core.tipos_mensaje import VARIANTE_REGALO
from guyrapu.player import reproductor
from guyrapu.ui import chat_vacio, gui, lista_acciones, paleta, tema
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.lista_chat import MensajeChat, texto_fila
from guyrapu.ui.skin import filas, lienzo, listas
from guyrapu.ui.skin.filas import Fila
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _capturar(control):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(lienzo.fondo_de(control)))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    control._pintar_skin(
        dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _cerca(pixel, color, tolerancia=0):
    buscado = _rgb(color)
    return all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado))


def _tiene_color(imagen, color, tolerancia=0, zona=None):
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if _cerca(pixel, color, tolerancia):
                return True
    return False


def _caja_color(imagen, color, tolerancia=0, zona=None):
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    xs, ys = [], []
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if _cerca(pixel, color, tolerancia):
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _alto_item(lista):
    return listas._enviar(lista, 0x1A1, 0, None)


class _Base(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo_lista(self, textos, funcion=None, estilo=wx.LB_SINGLE,
                       tamano=(420, 260), puntos=12):
        dialogo = wx.Dialog(None, title="Lista", size=tamano,
                            name="DialogoListaFilas")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelListaFilas")
        vs = wx.BoxSizer(wx.VERTICAL)
        lista = wx.ListBox(panel, choices=textos, style=estilo,
                           name="Lista")
        tema.poner_fuente_de_lista(lista, puntos)
        if funcion is not None:
            filas.poner(lista, funcion)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        return dialogo, panel, lista

    def _vestir(self, dialogo):
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()


class TestFilasChat(_Base):

    def test_p1_dibuja_nombre_arriba_y_mensaje_abajo(self):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana: hola, 12:00"],
            lambda indice: Fila("Ana", "hola", "12:00"))
        self._vestir(dialogo)
        alto = _alto_item(lista)
        self.assertGreater(alto, 2 * lista.GetCharHeight())
        imagen = _capturar(lista)
        mitad = alto // 2
        self.assertTrue(_tiene_color(imagen, _T.text, 40,
                                    (0, 0, imagen.GetWidth(), mitad)))
        self.assertTrue(_tiene_color(imagen, _T.text, 40,
                                    (0, mitad, imagen.GetWidth(), alto)))

    def test_p3_dinero_lleva_dorado_y_sin_tono_no(self):
        def fila(indice):
            if indice == 0:
                return Fila("Ana", "gracias", "12:00", "coin", "dinero",
                            "$5")
            return Fila("Beto", "hola", "12:01")

        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana: gracias, 12:00", "Beto: hola, 12:01"], fila)
        self._vestir(dialogo)
        imagen = _capturar(lista)
        self.assertTrue(_tiene_color(imagen, _T.money))
        self.assertTrue(_tiene_color(imagen, _T.money_mark))
        self.assertTrue(_tiene_color(imagen, _T.money_t, 20))

        dialogo2, _panel2, lista2 = self._dialogo_lista(
            ["Beto: hola, 12:01"],
            lambda indice: Fila("Beto", "hola", "12:01"))
        self._vestir(dialogo2)
        imagen2 = _capturar(lista2)
        self.assertFalse(_tiene_color(imagen2, _T.money))
        self.assertFalse(_tiene_color(imagen2, _T.money_mark))

    def test_p3_miembro_lleva_rosa_y_moderador_acento(self):
        def fila(indice):
            if indice == 0:
                return Fila("Ana", "", "12:00", "star", "miembro",
                            "Miembro nuevo")
            return Fila("Manu", "hola", "12:01", "shield", "acento",
                        "Moderador")

        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana: Miembro nuevo", "Manu: hola"], fila, tamano=(420, 260))
        self._vestir(dialogo)
        imagen = _capturar(lista)
        self.assertTrue(_tiene_color(imagen, _T.member))
        self.assertTrue(_tiene_color(imagen, _T.member_mark))
        self.assertTrue(_tiene_color(imagen, _T.accent, 10))

    def test_p4_sin_detalle_queda_centrado_en_el_alto(self):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana, 12:00"], lambda indice: Fila("Ana", "", "12:00"))
        self._vestir(dialogo)
        alto = _alto_item(lista)
        imagen = _capturar(lista)
        caja = _caja_color(imagen, _T.text, 40,
                           (0, 0, imagen.GetWidth() - 80, alto))
        self.assertIsNotNone(caja)
        centro = (caja[1] + caja[3]) / 2
        self.assertLess(abs(centro - alto / 2), 6)

    def test_p6_cambiar_la_letra_rehace_el_alto_de_la_fila(self):
        dialogo, panel, lista = self._dialogo_lista(
            ["Ana: hola, 12:00"],
            lambda indice: Fila("Ana", "hola", "12:00"))
        self._vestir(dialogo)
        alto12 = _alto_item(lista)
        marcos = len(panel._marcos)
        tema.poner_fuente_de_lista(lista, 18)
        alto18 = _alto_item(lista)
        self.assertGreater(alto18, alto12)
        self.assertEqual(lista.GetFont().GetPointSize(), 18)
        self.assertEqual(len(panel._marcos), marcos)

    def test_p9_el_texto_no_toca_la_barra_elegida(self):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Una fila cualquiera"])
        self._vestir(dialogo)
        lista.SetSelection(0)
        alto = _alto_item(lista)
        imagen = _capturar(lista)
        caja = _caja_color(imagen, _T.text, 40,
                           (0, 0, imagen.GetWidth(), alto))
        self.assertIsNotNone(caja)
        self.assertGreaterEqual(caja[0], lista.FromDIP(14) - 1)
        self.assertTrue(_tiene_color(
            imagen, _T.accent, 0,
            (lista.FromDIP(5), 0, lista.FromDIP(9), alto)))

    def test_p2_el_texto_de_la_lista_no_cambia_al_vestir(self):
        dialogo = wx.Dialog(None, title="Chat", size=(460, 360),
                            name="DialogoChatP2")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelChatP2")
        vs = wx.BoxSizer(wx.VERTICAL)
        lista = wx.ListBox(panel, style=filas.estilo(),
                           name="Chat del directo")
        tema.poner_fuente_de_lista(lista, 12)
        control = ControladorChat(
            lista, 500, activo=lambda: True,
            autor_oculto=lambda autor: False,
            formatear=texto_fila, al_superchat=mock.Mock())
        registros = (
            MensajeChat("youtube", "Ana", "1", "hola", "12:00:00",
                        TIPO_TEXTO, "", "moderador"),
            MensajeChat("youtube", "Beto", "2", "gracias", "12:01:00",
                        TIPO_SUPERCHAT, "$5"),
            MensajeChat("youtube", "Sofía", "3", "", "12:02:00",
                        TIPO_MIEMBRO, VARIANTE_REGALO),
        )
        with mock.patch(
                "guyrapu.ui.chat_vivo._snd.reproducir"):
            for registro in registros:
                control._procesar(registro)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        antes = [lista.GetString(i) for i in range(lista.GetCount())]
        self.assertEqual(len(antes), 3)
        paleta.pintar_ventana(dialogo)
        wx.Yield()
        despues = [lista.GetString(i) for i in range(lista.GetCount())]
        self.assertEqual(despues, antes)
        self.assertEqual(lista.GetName(), "Chat del directo")
        self.assertEqual(lista.GetCount(), len(antes))


class TestListasVacias(_Base):

    def test_p8_chat_vacio_es_texto_de_ayuda_partido_en_renglones(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], lambda indice: None, tamano=(220, 240))
        chat_vacio.poner_linea_vacia(lista)
        self._vestir(dialogo)
        self.assertEqual(lista.GetSelection(), 0)
        self.assertTrue(lista.explica_vacio())
        rect = listas._rect_fila(lista, 0)
        alto_texto = lista.GetCharHeight()
        imagen = _capturar(lista)
        self.assertFalse(_tiene_color(imagen, _T.chosen))
        self.assertFalse(_tiene_color(imagen, _T.accent))
        y1 = rect.top + lista.FromDIP(4) + alto_texto
        y2 = y1 + alto_texto
        self.assertTrue(_tiene_color(
            imagen, _T.dim, 60,
            (lista.FromDIP(14), y1, imagen.GetWidth() - 4, y2)))
        chat_vacio.sacar_linea_vacia(lista)
        lista.Append("Un mensaje real")
        lista.SetSelection(0)
        self.assertFalse(lista.explica_vacio())
        imagen2 = _capturar(lista)
        self.assertTrue(_tiene_color(imagen2, _T.chosen))
        self.assertTrue(_tiene_color(imagen2, _T.accent))

    def test_p8_tabla_parte_el_texto_a_todo_el_ancho(self):
        dialogo = wx.Dialog(None, title="Tabla", size=(360, 240),
                            name="DialogoTablaP8")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelTablaP8")
        vs = wx.BoxSizer(wx.VERTICAL)
        tabla = wx.ListCtrl(panel, style=wx.LC_REPORT, name="Tabla")
        tabla.InsertColumn(0, "Columna", width=60)
        texto = ("No hay mensajes en el chat. Aquí aparecen los mensajes "
                 "y avisos del directo a medida que llegan. Conecta un "
                 "directo para verlos.")
        vacio = lista_acciones.ListaConVacio(tabla, texto)
        vacio.fijar([])
        vs.Add(tabla, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        self._vestir(dialogo)
        rect = tabla.GetItemRect(0)
        alto_texto = tabla.GetCharHeight()
        imagen = _capturar(tabla)
        self.assertFalse(_tiene_color(imagen, _T.chosen))
        self.assertFalse(_tiene_color(imagen, _T.accent))
        y1 = rect.y + tabla.FromDIP(4) + alto_texto
        y2 = y1 + alto_texto
        self.assertTrue(_tiene_color(
            imagen, _T.dim, 60,
            (tabla.FromDIP(14), y1, imagen.GetWidth() - 4, y2)))
        self.assertTrue(_tiene_color(
            imagen, _T.dim, 60,
            (rect.x + 80, rect.y, imagen.GetWidth() - 4,
             rect.y + alto_texto)))


class TestFilasSeguras(_Base):

    def test_un_error_de_la_funcion_deja_el_dibujo_de_hoy_y_avisa_una_vez(self):
        def falla(indice):
            raise RuntimeError("sin fila")

        dialogo, _panel, lista = self._dialogo_lista(
            ["Uno", "Dos"], falla, tamano=(280, 220))
        self._vestir(dialogo)
        lista.SetSelection(0)
        with mock.patch.object(listas.logger, "warning") as aviso:
            imagen = _capturar(lista)
            _capturar(lista)
        self.assertEqual(aviso.call_count, 1)
        self.assertFalse(getattr(lista, "_skin_fallido", False))
        self.assertTrue(_tiene_color(imagen, _T.field))
        self.assertTrue(_tiene_color(imagen, _T.text, 40))
        self.assertTrue(_tiene_color(imagen, _T.chosen))


class TestVentanaChat(_Base):

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "tamanio_fuente_chat": 12,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
        with mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        return frame

    def test_p7_el_chat_no_tiene_barra_horizontal_y_limita_su_ancho(self):
        frame = self._ventana()
        self.assertTrue(frame.lb_chat.GetWindowStyleFlag() & wx.LB_SINGLE)
        self.assertFalse(frame.lb_chat.GetWindowStyleFlag() & wx.LB_HSCROLL)
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            self.assertTrue(filas.estilo() & wx.LB_HSCROLL)
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self.assertFalse(filas.estilo() & wx.LB_HSCROLL)
        dialogo, _panel, lista = self._dialogo_lista(
            ["Un texto larguísimo " * 30],
            lambda indice: Fila("Un texto larguísimo"))
        self._vestir(dialogo)
        self.assertLessEqual(lista.GetMinSize().width, 2)


if __name__ == "__main__":
    unittest.main()
