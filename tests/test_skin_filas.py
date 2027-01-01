# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del dibujo de filas de dos renglones sobre ventanas reales."""

import ctypes
import queue
import threading
import unittest
from contextlib import ExitStack
from ctypes import wintypes
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.config import TIPO_MIEMBRO, TIPO_SUPERCHAT, TIPO_TEXTO
from guyrapu.core.tipos_mensaje import VARIANTE_REGALO
from guyrapu.player import reproductor
from guyrapu.ui import chat_vacio, gui, lista_acciones, paleta, tema
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.lista_chat import MensajeChat, texto_fila
from guyrapu.ui.lista_ctrl import ListaCtrlComoListBox
from guyrapu.ui.skin import (
    barritas, boton_de_fila, encendido, filas, letra, listas)
from guyrapu.ui.skin.filas import Fila
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir
from tests.dobles import capturar as _capturar

WINEVENTPROC = ctypes.WINFUNCTYPE(
    None, ctypes.c_void_p, wintypes.DWORD, wintypes.HWND, wintypes.LONG,
    wintypes.LONG, wintypes.DWORD, wintypes.DWORD)


def _mezcla(a, b, t):
    return tuple(int(round(x + (y - x) * t))
                 for x, y in zip(_rgb(a), _rgb(b)))


class _TimerConLatido:
    def __init__(self, lista, manejador):
        self.lista = lista
        self.manejador = manejador
        self.ms = None
        self.corriendo = False

    def Start(self, ms):
        self.ms = ms
        self.corriendo = True

    def Stop(self):
        self.corriendo = False

    def IsRunning(self):
        return self.corriendo

    def latir(self):
        self.manejador()


def _registro_chat(numero=0, tipo=TIPO_TEXTO, texto=None, monto=""):
    return MensajeChat(
        "youtube", "Ana", str(numero),
        f"mensaje {numero}" if texto is None else texto,
        "12:00:00", tipo, monto)


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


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
                       tamano=(420, 260), puntos=12, negrita=False,
                       compacta=False, columna=None):
        dialogo = wx.Dialog(None, title="Lista", size=tamano,
                            name="DialogoListaFilas")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelListaFilas")
        vs = wx.BoxSizer(wx.VERTICAL)
        lista = wx.ListBox(panel, choices=textos, style=estilo,
                           name="Lista")
        tema.poner_fuente_de_lista(lista, puntos)
        if funcion is not None:
            if columna is not None:
                filas.poner(lista, funcion, negrita=negrita,
                            compacta=compacta, columna=columna)
            else:
                filas.poner(lista, funcion, negrita=negrita,
                            compacta=compacta)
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

    def test_el_titulo_va_en_negrita_si_la_lista_lo_pide(self):
        for pedir in (True, False):
            with self.subTest(negrita=pedir):
                dialogo, _panel, lista = self._dialogo_lista(
                    ["Solo título, 12:00"],
                    lambda indice: Fila("Solo título", "", "12:00"),
                    negrita=pedir)
                self._vestir(dialogo)
                with mock.patch.object(
                        letra, "fuente_en_puntos",
                        wraps=letra.fuente_en_puntos) as fuente:
                    _capturar(lista)
                llamadas = [llamada.args for llamada in
                            fuente.call_args_list if len(llamada.args) > 1]
                self.assertEqual(
                    any(negrita for _puntos, negrita in llamadas), pedir)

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

    def test_tono_error_pinta_el_icono_en_rojo_y_conserva_el_contraste(
            self):
        def contraste(a, b):
            def lum(color):
                return (0.2126 * color.Red() + 0.7152 * color.Green()
                        + 0.0722 * color.Blue()) / 255.0

            def lineal(valor):
                return (valor / 12.92 if valor <= 0.03928
                        else ((valor + 0.055) / 1.055) ** 2.4)
            return (max(lineal(lum(a)), lineal(lum(b))) + 0.05) / (
                min(lineal(lum(a)), lineal(lum(b))) + 0.05)

        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                dialogo, _panel, lista = self._dialogo_lista(
                    ["Error: Falló, 20:15:03"],
                    lambda indice: Fila(
                        "Error: Falló", "", "20:15:03", "warning", "error"))
                self._vestir(dialogo)
                lista.SetSelection(0)
                self._vestir(dialogo)
                imagen = _capturar(lista)
                alto = _alto_item(lista)
                self.assertTrue(_tiene_color(
                    imagen, _T.red, 10,
                    (0, 0, imagen.GetWidth() // 3, alto)))
                self.assertTrue(_tiene_color(
                    imagen, _T.text, 40,
                    (0, 0, imagen.GetWidth() - 110, alto)))
                self.assertTrue(_tiene_color(
                    imagen, _T.dim, 20,
                    (imagen.GetWidth() - 110, 0,
                     imagen.GetWidth(), alto)))
                self.assertGreaterEqual(contraste(_T.red, _T.chosen), 3.0)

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

    def test_detalle_entra_dice_si_el_mensaje_entra_entero(self):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana: hola, 12:00"],
            lambda indice: Fila("Ana", "hola", "12:00"))
        self._vestir(dialogo)
        dc = wx.ClientDC(lista)
        try:
            tamano = lista.GetClientSize()
            self.assertTrue(filas.detalle_entra(
                lista, dc, Fila("Ana", "hola", "12:00"), tamano))
            self.assertFalse(filas.detalle_entra(
                lista, dc, Fila("Ana", "hola " * 200, "12:00"), tamano))
            self.assertFalse(filas.detalle_entra(
                lista, dc, Fila("Ana", "hola " * 20, "12:00"), tamano,
                lista.FromDIP(80)))
        finally:
            del dc
        with mock.patch.object(
                filas, "detalle_entra",
                wraps=filas.detalle_entra) as entra:
            _capturar(lista)
        self.assertTrue(entra.called)

    def test_sangria_corre_el_texto_de_los_dos_renglones(self):
        sangria = {"px": 0}
        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana: hola, 12:00"],
            lambda indice: Fila("Ana", "hola", sangria=sangria["px"]))
        self._vestir(dialogo)
        alto = _alto_item(lista)
        ancho = lista.GetClientSize().x
        zonas = ((0, 0, ancho, alto // 2), (0, alto // 2, ancho, alto))

        def izquierdas():
            imagen = _capturar(lista)
            return [_caja_color(imagen, _T.text, 40, zona)[0] for zona in zonas]

        sin_sangria = izquierdas()
        sangria["px"] = 24
        con_sangria = izquierdas()
        for antes, despues in zip(sin_sangria, con_sangria):
            self.assertAlmostEqual(despues - antes, lista.FromDIP(24), delta=2)

    def test_detalle_entra_cuenta_la_sangria(self):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana: hola, 12:00"],
            lambda indice: Fila("Ana", "hola"))
        self._vestir(dialogo)
        dc = wx.ClientDC(lista)
        try:
            tamano = lista.GetClientSize()
            detalle = "hola " * 4
            dc.SetFont(filas._fuente(lista, 0))
            fin = lista.FromDIP(14) + dc.GetTextExtent(detalle).x + 2
            self.assertTrue(filas.detalle_entra(
                lista, dc, Fila("Ana", detalle), tamano, fin))
            self.assertFalse(filas.detalle_entra(
                lista, dc, Fila("Ana", detalle, sangria=24), tamano, fin))
        finally:
            del dc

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


class TestEncendidoEnLista(_Base):

    def _control(self, lista, reloj):
        return ControladorChat(
            lista, 500, activo=lambda: True,
            autor_oculto=lambda autor: False,
            formatear=texto_fila, al_superchat=mock.Mock(),
            reloj=lambda: reloj[0])

    def _parches(self):
        pila = ExitStack()
        pila.enter_context(
            mock.patch.object(encendido, "_temporizador", _TimerConLatido))
        pila.enter_context(
            mock.patch.object(encendido.movimiento, "activo",
                              return_value=True))
        pila.enter_context(
            mock.patch.object(tema, "ALTO_CONTRASTE", False))
        pila.enter_context(
            mock.patch("guyrapu.ui.chat_vivo._snd.reproducir"))
        return pila

    def test_p1_la_fila_nueva_se_ve_soft_y_se_apaga_en_600_ms(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], tamano=(640, 400))
        ahora = [100.0]
        with self._parches():
            control = self._control(lista, ahora)
            self._vestir(dialogo)
            control._procesar(_registro_chat(0, texto="hola"))
            imagen0 = _capturar(lista)
            self.assertTrue(_tiene_color(imagen0, _T.soft))
            ahora[0] = 100.3
            imagen300 = _capturar(lista)
            esperado = wx.Colour(*_mezcla(_T.field, _T.soft, 0.25))
            self.assertTrue(_tiene_color(imagen300, esperado))
            self.assertFalse(_tiene_color(imagen300, _T.soft))
            ahora[0] = 100.7
            imagen700 = _capturar(lista)
            self.assertFalse(_tiene_color(imagen700, _T.soft))
            self.assertFalse(_tiene_color(imagen700, esperado))

    def test_p2_fila_con_tono_y_elegida_se_ven_como_hoy(self):
        claves = [object(), object()]

        def fila(indice):
            if indice == 0:
                return Fila("Ana", "gracias", "12:00", "coin", "dinero",
                            "$5")
            return Fila("Beto", "hola", "12:01")

        dialogo, _panel, lista = self._dialogo_lista(
            ["uno", "dos"], fila, tamano=(420, 220))
        with self._parches():
            self._vestir(dialogo)
            enc = encendido.Encendido(
                lista, lambda indice: claves[indice],
                reloj=lambda: 100.0)
            lista.SetSelection(1)
            self.assertTrue(enc.encender(claves[0]))
            self.assertTrue(enc.encender(claves[1]))
            imagen = _capturar(lista)
            self.assertTrue(_tiene_color(imagen, _T.money))
            self.assertTrue(_tiene_color(imagen, _T.chosen))
            self.assertFalse(_tiene_color(imagen, _T.soft))
            self.assertFalse(_tiene_color(
                imagen, wx.Colour(*_mezcla(_T.field, _T.soft, 1.0))))

    def test_p3_p6_pinta_solo_la_fila_encendida_y_mide_cpu(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], tamano=(640, 400))
        ahora = [100.0]
        with self._parches():
            control = self._control(lista, ahora)
            for numero in range(19):
                control._procesar(_registro_chat(numero))
            self._vestir(dialogo)
            lista.Update()
            wx.Yield()
            control._pendientes = [_registro_chat(19)]
            control.volcar()
            lista.SetFirstItem(lista.GetCount() - 1)
            lista.Update()
            wx.Yield()
            self.assertEqual(control.encendido.cuanto(19), 1.0)
            timer = control.encendido._timer
            dibujadas = []
            original = listas._pintar_fila_lista

            def contar(w, dc, gc, tamano, indice, casillas, rect):
                dibujadas.append(indice)
                return original(w, dc, gc, tamano, indice, casillas, rect)

            with mock.patch.object(listas, "_pintar_fila_lista", contar):
                for paso in range(1, 11):
                    ahora[0] = 100.0 + paso * 0.06
                    timer.latir()
                    lista.Update()
                    wx.Yield()
            self.assertEqual(dibujadas, [19] * 10)
            self.assertEqual(control.encendido.cuanto(19), 0.0)
            self.assertFalse(timer.IsRunning())

    def test_volcar_enciende_reconstruir_no_y_reubicar_tras_borrar(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], tamano=(640, 400))
        ahora = [100.0]
        with self._parches():
            control = self._control(lista, ahora)
            self._vestir(dialogo)
            control._pendientes = [_registro_chat(0, texto="nueva")]
            control.volcar()
            self.assertEqual(control.encendido.cuanto(0), 1.0)
            control.reconstruir()
            self.assertEqual(control.encendido.cuanto(0), 0.0)
            with mock.patch.object(encendido.movimiento, "activo",
                                   return_value=False):
                for numero in range(500):
                    control._procesar(_registro_chat(100 + numero))
            self.assertEqual(lista.GetCount(), 500)
            control._pendientes = [_registro_chat(700, texto="ultima")]
            control.volcar()
            self.assertEqual(lista.GetCount(), 500)
            self.assertEqual(control.encendido.cuanto(499), 1.0)
            self.assertEqual(control.encendido.cuanto(0), 0.0)

    def test_la_lista_destruida_no_deja_el_temporizador_vivo(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], tamano=(400, 300))
        ahora = [100.0]
        with self._parches():
            control = self._control(lista, ahora)
            self._vestir(dialogo)
            control._procesar(_registro_chat(0))
            timer = control.encendido._timer
            self.assertTrue(timer.IsRunning())
            dialogo.Destroy()
            wx.SafeYield()
            self.assertFalse(timer.IsRunning())
            self.assertIsNone(control.encendido._timer)

    def test_encender_y_apagar_no_emite_eventos_de_accesibilidad(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], tamano=(500, 300))
        ahora = [100.0]
        with self._parches():
            control = self._control(lista, ahora)
            control._procesar(_registro_chat(0, texto="viejo"))
            self._vestir(dialogo)
            lista.SetSelection(0)
            lista.SetFocus()
            wx.Yield()
            antes_foco = wx.Window.FindFocus()
            antes_sel = lista.GetSelection()
            antes = [lista.GetString(i) for i in range(lista.GetCount())]
            eventos = []
            usuario = ctypes.WinDLL("user32", use_last_error=True)
            usuario.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
            usuario.GetAncestor.restype = wintypes.HWND
            usuario.SetWinEventHook.argtypes = [
                wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                WINEVENTPROC, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
            usuario.SetWinEventHook.restype = ctypes.c_void_p
            usuario.UnhookWinEvent.argtypes = [ctypes.c_void_p]
            usuario.UnhookWinEvent.restype = wintypes.BOOL

            def al_evento(_hook, evento, hwnd, _obj, _hijo, _hilo, _hora):
                if evento not in (0x8005, 0x8006, 0x800C) or not hwnd:
                    return
                if usuario.GetAncestor(hwnd, 2) != dialogo.GetHandle():
                    return
                eventos.append(evento)

            callback = WINEVENTPROC(al_evento)
            hook = usuario.SetWinEventHook(
                0x8005, 0x800C, None, callback, 0, 0, 0)
            self.assertTrue(hook)
            try:
                control._pendientes = [
                    _registro_chat(1, texto="nuevo")]
                control.volcar()
                timer = control.encendido._timer
                for paso in range(1, 11):
                    ahora[0] = 100.0 + paso * 0.06
                    timer.latir()
                    lista.Update()
                    wx.Yield()
                    self.assertEqual(eventos, [])
                for _vuelta in range(5):
                    wx.Yield()
            finally:
                usuario.UnhookWinEvent(hook)
            self.assertEqual(eventos, [])
            self.assertIs(wx.Window.FindFocus(), antes_foco)
            self.assertEqual(lista.GetSelection(), antes_sel)
            self.assertEqual(
                [lista.GetString(i) for i in range(lista.GetCount())],
                antes + ["Ana: nuevo, 12:00:00"])


class TestListasVacias(_Base):

    def test_p8_chat_vacio_es_texto_de_ayuda_partido_en_renglones(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], lambda indice: None, tamano=(260, 300))
        chat_vacio.poner_linea_vacia(lista)
        self._vestir(dialogo)
        self.assertEqual(lista.GetSelection(), 0)
        self.assertTrue(lista.explica_vacio())
        imagen = _capturar(lista)
        self.assertFalse(_tiene_color(imagen, _T.chosen))
        self.assertFalse(_tiene_color(imagen, _T.accent))
        self.assertTrue(_tiene_color(imagen, _T.text, 40))
        self.assertTrue(_tiene_color(imagen, _T.dim, 40))
        chat_vacio.sacar_linea_vacia(lista)
        lista.Append("Un mensaje real")
        lista.SetSelection(0)
        self.assertFalse(lista.explica_vacio())
        imagen2 = _capturar(lista)
        self.assertTrue(_tiene_color(imagen2, _T.chosen))
        self.assertTrue(_tiene_color(imagen2, _T.accent))

    def test_la_lista_vacia_no_pide_barra_horizontal(self):
        dialogo, _panel, lista = self._dialogo_lista(
            [], estilo=wx.LB_SINGLE | wx.LB_HSCROLL, tamano=(220, 240))
        vacia = lista_acciones.ListaConVacio(lista, "Texto de ayuda " * 12)
        vacia.fijar([])

        def ancho():
            # wx mide el ancho de las filas en la pausa, no al agregarlas.
            wx.Yield()
            bucle = wx.GUIEventLoop()
            with wx.EventLoopActivator(bucle):
                bucle.ProcessIdle()
            return listas._enviar(lista, 0x193, 0, None)

        self._vestir(dialogo)
        self.assertEqual(ancho(), 0)
        self.assertLess(lista.GetEffectiveMinSize().width, 220)
        vacia.fijar(["Una fila real y larga " * 12])
        self.assertGreater(ancho(), lista.GetClientSize().width)
        vacia.fijar([])
        self.assertEqual(ancho(), 0)
        vacia.poner_al_dia(["a"], ["Una fila real y larga " * 12])
        self.assertGreater(ancho(), lista.GetClientSize().width)
        vacia.poner_al_dia([], [])
        self.assertEqual(ancho(), 0)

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
        imagen = _capturar(tabla)
        self.assertFalse(_tiene_color(imagen, _T.chosen))
        self.assertFalse(_tiene_color(imagen, _T.accent))
        caja_titulo = _caja_color(
            imagen, _T.text, 25,
            (0, rect.y, imagen.GetWidth(), imagen.GetHeight()))
        self.assertIsNotNone(caja_titulo)
        caja_detalle = _caja_color(
            imagen, _T.dim, 40,
            (0, caja_titulo[3] + 1, imagen.GetWidth(), imagen.GetHeight()))
        self.assertIsNotNone(caja_detalle)
        self.assertGreater(
            caja_detalle[2] - caja_detalle[0],
            (imagen.GetWidth() - 2 * tabla.FromDIP(48)) // 2)
        centro = (caja_titulo[0] + caja_titulo[2]) / 2
        self.assertLess(abs(centro - imagen.GetWidth() / 2), 8)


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


class TestBarrasEnCola(_Base):

    def _dialogo_cola(self, textos, funcion):
        dialogo = wx.Dialog(None, title="Cola", size=(460, 240),
                            name="DialogoColaBarras")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelColaBarras")
        vs = wx.BoxSizer(wx.VERTICAL)
        tabla = ListaCtrlComoListBox(
            panel, varias=True, name="Cola de reproducción")
        for texto in textos:
            tabla.Append(texto)
        filas.poner(tabla, funcion, negrita=True)
        vs.Add(tabla, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        return dialogo, tabla

    def _barras_visibles(self, imagen, tabla, alto_fila, indice=0):
        rect = tabla.GetItemRect(indice)
        d = tabla.FromDIP
        lado = d(16)
        ancho = d(3)
        hueco = d(2)
        total = 3 * ancho + 2 * hueco
        inicio = d(14) + (lado - total) // 2
        alturas = []
        for i in range(3):
            x0 = inicio + i * (ancho + hueco)
            ys = []
            for x in range(x0, x0 + ancho):
                for y in range(rect.y, rect.y + rect.height):
                    pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                             imagen.GetBlue(x, y))
                    if _cerca(pixel, _T.accent, 25):
                        ys.append(y)
            alturas.append(max(ys) - min(ys) + 1 if ys else 0)
        return tuple(alturas)

    def test_p1_la_fila_que_suena_dibuja_tres_barras_que_cambian(self):
        estado = ["barras"]
        dialogo, tabla = self._dialogo_cola(
            ["1. Tema"], lambda indice: Fila(
                "1. Tema", "Ana", "3:00", estado[indice], "acento",
                "Sonando"))
        with mock.patch.object(barritas.movimiento, "activo",
                               return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self._vestir(dialogo)
            alto = tabla.GetItemRect(0).height
            imagen = _capturar(tabla)
            alturas = self._barras_visibles(imagen, tabla, alto)
            self.assertTrue(all(altura > 0 for altura in alturas), alturas)
            obj = tabla._barritas
            ahora = [0.0]
            obj._reloj = lambda: ahora[0]
            primera = self._barras_visibles(_capturar(tabla), tabla, alto)
            ahora[0] = 0.45
            segunda = self._barras_visibles(_capturar(tabla), tabla, alto)
            self.assertNotEqual(primera, segunda)

    def test_p2_el_reloj_corre_con_una_fila_que_suena_y_se_detiene_en_pausa(
            self):
        estado = ["barras", "pause"]
        dialogo, tabla = self._dialogo_cola(
            ["1. Uno", "2. Dos"], lambda indice: Fila(
                f"{indice + 1}. Tema {indice}", "Ana", "3:00",
                estado[indice], "acento", "Sonando"))
        with mock.patch.object(barritas.movimiento, "activo",
                               return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self._vestir(dialogo)
            _capturar(tabla)
            obj = tabla._barritas
            self.assertIsNotNone(obj._timer)
            self.assertTrue(obj._timer.IsRunning())
            estado[0] = "pause"
            with mock.patch.object(
                    filas.iconos_fila, "icono",
                    wraps=filas.iconos_fila.icono) as icono:
                _capturar(tabla)
                self.assertTrue(any(
                    llamada.args[0] == "pause"
                    for llamada in icono.call_args_list))
            self.assertFalse(obj._timer.IsRunning())
            estado[0] = "barras"
            _capturar(tabla)
            self.assertTrue(obj._timer.IsRunning())

    def test_p2_el_reloj_se_frena_con_la_fila_fuera_de_la_vista(self):
        estado = ["barras"] + ["pause"] * 29
        dialogo, tabla = self._dialogo_cola(
            [f"{i + 1}. Tema" for i in range(30)],
            lambda indice: Fila(
                f"{indice + 1}. Tema", "Ana", "3:00", estado[indice],
                "acento", "Sonando"))
        with mock.patch.object(barritas.movimiento, "activo",
                               return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self._vestir(dialogo)
            tabla.EnsureVisible(0)
            _capturar(tabla)
            obj = tabla._barritas
            timer = obj._timer
            self.assertTrue(timer.IsRunning())
            tabla.EnsureVisible(29)
            tabla.Update()
            wx.Yield()
            _capturar(tabla)
            self.assertGreater(tabla.GetTopItem(), 0)
            obj._al_tiempo()
            self.assertFalse(timer.IsRunning())

    def test_p3_animaciones_apagadas_o_contraste_alto_dan_barras_quietas(
            self):
        for nombre, activo, contraste in (
                ("animaciones", False, False),
                ("contraste", True, True)):
            with self.subTest(nombre=nombre):
                estado = ["barras"]
                dialogo, tabla = self._dialogo_cola(
                    ["1. Tema"], lambda indice: Fila(
                        "1. Tema", "Ana", "3:00", estado[indice],
                        "acento", "Sonando"))
                with mock.patch.object(tema, "ALTO_CONTRASTE", False):
                    self._vestir(dialogo)
                alto = tabla.GetItemRect(0).height
                if contraste:
                    parche = mock.patch.object(
                        tema, "ALTO_CONTRASTE", True)
                else:
                    parche = mock.patch.object(
                        barritas.movimiento, "activo", return_value=activo)
                with parche:
                    imagen = _capturar(tabla)
                    alturas = self._barras_visibles(imagen, tabla, alto)
                    self.assertTrue(all(altura > 0 for altura in alturas),
                                    alturas)
                    self.assertEqual(len(set(alturas)), 3, alturas)
                    obj = getattr(tabla, "_barritas", None)
                    self.assertTrue(
                        obj is None or obj._timer is None
                        or not obj._timer.IsRunning())

    def test_p4_cada_cuadro_repinta_solo_el_cuadrado_del_icono(self):
        estado = ["barras"]
        dialogo, tabla = self._dialogo_cola(
            ["1. Tema"], lambda indice: Fila(
                "1. Tema", "Ana", "3:00", estado[indice], "acento",
                "Sonando"))
        with mock.patch.object(barritas.movimiento, "activo",
                               return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self._vestir(dialogo)
            _capturar(tabla)
            obj = tabla._barritas
            rect = obj._rect
            lado = tabla.FromDIP(16)
            self.assertEqual((rect.width, rect.height), (lado, lado))
            self.assertEqual(rect.left, tabla.FromDIP(14))
            fila = tabla.GetItemRect(0)
            self.assertLess(rect.width, tabla.GetClientSize().width)
            self.assertLess(rect.height, fila.height)
            self.assertTrue(fila.y <= rect.top <= fila.y + fila.height)

    def test_p5_vaciar_y_cerrar_la_ventana_detienen_el_reloj(self):
        estado = ["barras"]
        dialogo, tabla = self._dialogo_cola(
            ["1. Tema"], lambda indice: Fila(
                "1. Tema", "Ana", "3:00", estado[indice], "acento",
                "Sonando") if indice < len(estado) else None)
        with mock.patch.object(barritas.movimiento, "activo",
                               return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self._vestir(dialogo)
            _capturar(tabla)
            obj = tabla._barritas
            timer = obj._timer
            self.assertTrue(timer.IsRunning())
            estado.clear()
            tabla.Clear()
            tabla.Append("La cola está vacía.")
            tabla.Update()
            wx.Yield()
            _capturar(tabla)
            obj._al_tiempo()
            self.assertFalse(timer.IsRunning())
            estado.append("barras")
            dialogo2, tabla2 = self._dialogo_cola(
                ["1. Tema"], lambda indice: Fila(
                    "1. Tema", "Ana", "3:00", estado[indice], "acento",
                    "Sonando") if indice < len(estado) else None)
            self._vestir(dialogo2)
            _capturar(tabla2)
            obj2 = tabla2._barritas
            timer2 = obj2._timer
            self.assertTrue(timer2.IsRunning())
            dialogo2.Destroy()
            wx.SafeYield()
            self.assertFalse(timer2.IsRunning())
            self.assertIsNone(obj2._timer)

    def test_p7_el_texto_el_nombre_y_la_seleccion_no_cambian_ni_avisa(self):
        estado = ["barras", "barras"]
        dialogo, tabla = self._dialogo_cola(
            ["1. Uno", "2. Dos"], lambda indice: Fila(
                f"{indice + 1}. Tema {indice}", "Ana", "3:00",
                estado[indice], "acento", "Sonando"))
        with mock.patch.object(barritas.movimiento, "activo",
                               return_value=True), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False):
            self._vestir(dialogo)
            tabla.SetSelection(1)
            _capturar(tabla)
            obj = tabla._barritas
            antes = [tabla.GetString(i) for i in range(tabla.GetCount())]
            with mock.patch("guyrapu.ui.accesibilidad.anunciar") as aviso:
                obj._al_tiempo()
                obj._al_tiempo()
            self.assertEqual(
                [tabla.GetString(i) for i in range(tabla.GetCount())], antes)
            self.assertEqual(tabla.GetName(), "Cola de reproducción")
            self.assertEqual(tabla.GetSelections(), [1])
            aviso.assert_not_called()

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


class TestFilasCompactas(_Base):

    def test_la_fila_compacta_va_en_un_renglon_con_nombre_negrita(self):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Escena larga, escena actual, 3 fuentes"],
            lambda indice: Fila("Escena larga", "3 fuentes", "", "",
                                "acento", "Escena actual"),
            tamano=(640, 220), compacta=True)
        self._vestir(dialogo)
        lista.SetSelection(wx.NOT_FOUND)
        with mock.patch.object(
                letra, "fuente_en_puntos",
                wraps=letra.fuente_en_puntos) as fuente:
            imagen = _capturar(lista)
        alto = _alto_item(lista)
        llamadas = [llamada.args for llamada in fuente.call_args_list
                    if len(llamada.args) > 1]
        self.assertTrue(any(negrita for _puntos, negrita in llamadas))
        caja_acento = _caja_color(
            imagen, _T.accent, 10,
            (0, 0, imagen.GetWidth(), alto))
        caja_gris = _caja_color(
            imagen, _T.dim, 30,
            (0, 0, imagen.GetWidth(), alto))
        self.assertIsNotNone(caja_acento)
        self.assertIsNotNone(caja_gris)
        centro_acento = (caja_acento[1] + caja_acento[3]) / 2
        centro_gris = (caja_gris[1] + caja_gris[3]) / 2
        self.assertLess(abs(centro_acento - centro_gris), 6)

    def test_p4_la_lista_compacta_conserva_el_alto_de_hoy(self):
        dialogo, _panel, compacta = self._dialogo_lista(
            ["Uno, detalle, nota"],
            lambda indice: Fila("Uno", "detalle", "", "", "", "nota"),
            compacta=True)
        self._vestir(dialogo)
        plano_dialogo, _panel2, plana = self._dialogo_lista(
            ["Uno, detalle, nota"])
        self._vestir(plano_dialogo)
        self.assertEqual(_alto_item(compacta), _alto_item(plana))
        self.assertEqual(
            compacta.GetClientSize().height // _alto_item(compacta),
            plana.GetClientSize().height // _alto_item(plana))

    def test_se_acorta_primero_el_detalle_y_despues_el_principal(
            self):
        principal = "Principal con un nombre larguísimo para la lista"
        detalle = "Un detalle larguísimo que no entra en el renglón"
        nota = "Nota"
        derecha = "12:00"
        for ancho, acorta_principal in ((600, False), (150, True)):
            with self.subTest(ancho=ancho):
                dialogo, _panel, lista = self._dialogo_lista(
                    ["texto de la lista"],
                    lambda indice: Fila(principal, detalle, derecha, "",
                                        "acento", nota),
                    tamano=(ancho, 220), compacta=True)
                self._vestir(dialogo)
                original = filas._acortar
                llamadas = []

                def acortar(dc, texto, espacio):
                    resultado = original(dc, texto, espacio)
                    llamadas.append((texto, espacio, resultado))
                    return resultado

                with mock.patch.object(filas, "_acortar", acortar):
                    _capturar(lista)
                textos = [llamada[0] for llamada in llamadas]
                self.assertEqual(textos, [detalle, principal])
                self.assertNotIn(nota, textos)
                self.assertNotIn(derecha, textos)
                resultado_detalle = llamadas[0][2]
                resultado_principal = llamadas[1][2]
                self.assertNotEqual(resultado_detalle, detalle)
                if acorta_principal:
                    self.assertNotEqual(resultado_principal, principal)
                else:
                    self.assertEqual(resultado_principal, principal)

    def test_columna_alinea_nombre_y_valor_con_y_sin_icono(self):
        dibujadas = (
            Fila("Uno", "Valor", "", "warning"),
            Fila("Uno", "Valor"),
        )
        dialogo, _panel, lista = self._dialogo_lista(
            ["uno", "dos"], lambda indice: dibujadas[indice],
            tamano=(420, 220), compacta=True, columna=220)
        self._vestir(dialogo)
        lista.SetSelection(wx.NOT_FOUND)
        imagen = _capturar(lista)
        alto = _alto_item(lista)
        d = lista.FromDIP
        cajas = []
        for indice in range(2):
            y0 = indice * alto
            y1 = y0 + alto
            nombre = _caja_color(imagen, _T.text, 40, (0, y0, d(200), y1))
            valor = _caja_color(
                imagen, _T.text, 40, (d(200), y0, imagen.GetWidth(), y1))
            self.assertIsNotNone(nombre)
            self.assertIsNotNone(valor)
            cajas.append((nombre, valor))
        for indice in (0, 1):
            y0 = indice * alto
            for caja, referencia in zip(cajas[indice], cajas[0]):
                self.assertEqual(caja[0], referencia[0])
                self.assertEqual(caja[1] - y0, referencia[1])
        self.assertLessEqual(abs(cajas[0][0][0] - d(36)), d(6))
        self.assertLessEqual(abs(cajas[0][1][0] - d(220)), d(6))

    def test_columna_nombre_largo_corre_el_valor_doce_y_corta_el_detalle(
            self):
        nombre = "Nombre larguísimo que no entra antes de la columna"
        detalle = "Valor que tampoco entra entero en lo que queda"
        dialogo, _panel, lista = self._dialogo_lista(
            ["texto"], lambda indice: Fila(nombre, detalle),
            tamano=(520, 220), compacta=True, columna=220)
        self._vestir(dialogo)
        original = filas._acortar
        llamadas = []

        def acortar(dc, texto, espacio):
            resultado = original(dc, texto, espacio)
            llamadas.append((texto, espacio, resultado))
            return resultado

        with mock.patch.object(filas, "_acortar", acortar):
            _capturar(lista)
        self.assertEqual([llamada[0] for llamada in llamadas],
                         [nombre, detalle])
        d = lista.FromDIP
        dc = wx.ClientDC(lista)
        try:
            dc.SetFont(filas._fuente(lista, 1, True))
            ancho_nombre = dc.GetTextExtent(nombre).x
        finally:
            del dc
        nacimiento = d(14) + d(16) + d(6)
        x_detalle = nacimiento + ancho_nombre + d(12)
        fin = lista.GetClientSize().width - d(12)
        self.assertEqual(llamadas[1][1], fin - x_detalle)
        self.assertNotEqual(llamadas[1][2], detalle)
        self.assertTrue(llamadas[1][2].endswith(("...", "…")))

    def test_sin_columna_el_dibujo_es_el_mismo_byte_a_byte(self):
        dibujada = Fila("Uno", "detalle", "12:00", "", "acento", "nota")
        dialogo, _panel, lista = self._dialogo_lista(
            ["texto"], lambda indice: dibujada, tamano=(520, 220),
            compacta=True)
        self._vestir(dialogo)
        lista.SetSelection(wx.NOT_FOUND)
        with mock.patch.object(
                filas, "_pintar_en_columna",
                side_effect=AssertionError("no debe usar columna")) as en_columna:
            imagen = _capturar(lista)
        en_columna.assert_not_called()
        dialogo2, _panel2, lista2 = self._dialogo_lista(
            ["texto"], lambda indice: dibujada, tamano=(520, 220),
            compacta=True, columna=0)
        self._vestir(dialogo2)
        lista2.SetSelection(wx.NOT_FOUND)
        imagen2 = _capturar(lista2)
        self.assertEqual(bytes(imagen.GetData()), bytes(imagen2.GetData()))

    def test_sin_compacta_la_lista_conserva_su_alto(self):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Uno, detalle, nota"],
            lambda indice: Fila("Uno", "detalle", "", "", "", "nota"))
        self._vestir(dialogo)
        self.assertFalse(filas.compacta(lista))
        self.assertEqual(_alto_item(lista), filas.alto(lista))
        plano_dialogo, _panel2, plana = self._dialogo_lista(["Uno"])
        self._vestir(plano_dialogo)
        self.assertGreater(_alto_item(lista), _alto_item(plana))


class TestFilasTabla(_Base):

    def _dialogo_tabla(self, textos, funcion=None, tamano=(420, 260),
                       varias=True):
        dialogo = wx.Dialog(None, title="Tabla", size=tamano,
                            name="DialogoTablaFilas")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelTablaFilas")
        vs = wx.BoxSizer(wx.VERTICAL)
        tabla = ListaCtrlComoListBox(panel, varias=varias, name="Tabla")
        for texto in textos:
            tabla.Append(texto)
        if funcion is not None:
            filas.poner(tabla, funcion)
        vs.Add(tabla, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        return dialogo, panel, tabla

    def test_p1_la_tabla_dibuja_titulo_arriba_y_detalle_abajo(self):
        dialogo, _panel, tabla = self._dialogo_tabla(
            ["Uno, Ana, 3:42"],
            lambda indice: Fila("Uno", "Ana", "3:42"))
        self._vestir(dialogo)
        alto = tabla.GetItemRect(0).height
        self.assertGreater(alto, 2 * tabla.GetCharHeight())
        imagen = _capturar(tabla)
        mitad = alto // 2
        self.assertTrue(_tiene_color(
            imagen, _T.text, 40, (0, 0, imagen.GetWidth(), mitad)))
        self.assertTrue(_tiene_color(
            imagen, _T.text, 40, (0, mitad, imagen.GetWidth(), alto)))
        self.assertEqual(tabla.GetString(0), "Uno, Ana, 3:42")

    def test_p2_la_marca_y_la_nota_van_en_el_color_de_acento(self):
        def fila(indice):
            if indice == 0:
                return Fila("1. Uno", "Ana", "3:42", "barras", "acento",
                            "Sonando")
            return Fila("2. Dos", "Beto", "1:01", "pause", "acento",
                        "En pausa")

        dialogo, _panel, tabla = self._dialogo_tabla(
            ["Sonando: 1. Uno, Ana, 3:42", "En pausa: 2. Dos, Beto, 1:01"],
            fila, tamano=(460, 220))
        self._vestir(dialogo)
        imagen = _capturar(tabla)
        for indice in (0, 1):
            rect = tabla.GetItemRect(indice)
            self.assertTrue(
                _tiene_color(imagen, _T.accent, 10,
                             (0, rect.y, imagen.GetWidth(),
                              rect.y + rect.height)),
                f"fila {indice} sin acento")

    def test_p5_dos_filas_elegidas_se_ven_elegidas_por_pixeles(self):
        llamadas = []

        def fila(indice):
            llamadas.append(indice)
            return Fila(f"Tema {indice}", f"Artista {indice}", "3:00")

        dialogo, _panel, tabla = self._dialogo_tabla(
            ["Tema 0, Artista 0, 3:00", "Tema 1, Artista 1, 3:00",
             "Tema 2, Artista 2, 3:00"], fila)
        self._vestir(dialogo)
        tabla.Select(0)
        tabla.Select(2)
        self.assertEqual(tabla.GetSelections(), [0, 2])
        del llamadas[:]
        imagen = _capturar(tabla)
        self.assertTrue({0, 2}.issubset(set(llamadas)))
        rects = [tabla.GetItemRect(i) for i in range(3)]
        for indice in (0, 2):
            rect = rects[indice]
            self.assertTrue(_tiene_color(
                imagen, _T.chosen, 0,
                (0, rect.y, imagen.GetWidth(), rect.y + rect.height)),
                f"fila {indice} sin fondo elegido")
            self.assertTrue(_tiene_color(
                imagen, _T.accent, 0,
                (tabla.FromDIP(5), rect.y, tabla.FromDIP(9),
                 rect.y + rect.height)),
                f"fila {indice} sin barra de elegida")
        rect = rects[1]
        self.assertFalse(_tiene_color(
            imagen, _T.chosen, 0,
            (0, rect.y, imagen.GetWidth(), rect.y + rect.height)))

    def test_design7_con_5000_filas_solo_se_arman_las_de_la_vista(self):
        llamadas = []

        def fila(indice):
            llamadas.append(indice)
            return Fila(f"Tema {indice}", "Artista", "3:00")

        textos = [f"Tema {indice}, Artista, 3:00" for indice in range(5000)]
        dialogo, _panel, tabla = self._dialogo_tabla(
            textos, fila, tamano=(420, 260))
        self._vestir(dialogo)
        del llamadas[:]
        _capturar(tabla)
        self.assertGreater(len(llamadas), 0)
        self.assertLessEqual(len(llamadas), 40)
        self.assertLess(max(llamadas), 40)


class TestBotonEnLaFila(_Base):

    def _con_boton(self, fila=None):
        dialogo, _panel, lista = self._dialogo_lista(
            ["Ana: hola, 12:00"], fila or (lambda indice: Fila(
                "Ana", "hola", "12:00")))
        boton = boton_de_fila.poner(lista, lambda _boton: None)
        self._vestir(dialogo)
        rect = listas._rect_fila(lista, 0)
        raton = lista.ClientToScreen(
            wx.Point(20, (rect.top + rect.bottom) // 2))
        return dialogo, lista, boton, raton

    def test_p5_la_fila_con_boton_no_dibuja_la_hora_y_acorta_el_texto(self):
        _dialogo, lista, boton, raton = self._con_boton(
            lambda indice: Fila("Ana", "hola", "12:00"))
        with (
            mock.patch.object(wx, "GetMousePosition", return_value=raton),
            mock.patch.object(
                filas, "_derecha", wraps=filas._derecha) as derecha,
            mock.patch.object(
                filas, "_primera", wraps=filas._primera) as primera,
            mock.patch.object(
                filas, "_detalle", wraps=filas._detalle) as detalle,
        ):
            _capturar(lista)
        self.assertEqual(boton.indice(), 0)
        derecha.assert_not_called()
        esperado = boton.rect().x - lista.FromDIP(8)
        self.assertEqual(primera.call_args.args[5], esperado)
        self.assertEqual(detalle.call_args.args[-1], esperado)

    def test_p5_colores_del_boton_y_fondo_soft_sobre_el_boton(self):
        _dialogo, lista, boton, raton = self._con_boton()
        with mock.patch.object(wx, "GetMousePosition", return_value=raton):
            imagen = _capturar(lista)
        caja = boton.rect()
        zona = (caja.x, caja.y, caja.x + caja.width, caja.y + caja.height)
        self.assertTrue(_tiene_color(imagen, _T.surface, 0, zona))
        self.assertTrue(_tiene_color(imagen, _T.edge, 20, zona))
        self.assertTrue(_tiene_color(imagen, _T.text, 40, zona))
        centro = wx.Point(caja.x + caja.width // 2,
                          caja.y + caja.height // 2)
        raton_boton = lista.ClientToScreen(centro)
        with mock.patch.object(wx, "GetMousePosition",
                               return_value=raton_boton):
            imagen_boton = _capturar(lista)
        self.assertTrue(_tiene_color(
            imagen_boton, _T.soft, 0,
            (caja.x + 2, caja.y + 2, caja.x + caja.width - 2,
             caja.y + caja.height - 2)))

    def test_p5_el_monto_y_los_puntos_suspensivos_no_pasan_el_limite(self):
        dibujadas = (
            Fila("Eva", "gracias", "12:00", "coin", "dinero",
                 "$123.456.789.012.345.678.901.234.567.890"),
            Fila("Dani", "Un mensaje muy largo que no entra en la fila y "
                 "se corta con puntos suspensivos antes del botón " * 3,
                 "12:00"),
        )
        dialogo, _panel, lista = self._dialogo_lista(
            ["uno", "dos"], lambda indice: dibujadas[indice],
            tamano=(240, 200))
        boton = boton_de_fila.poner(lista, lambda _boton: None)
        self._vestir(dialogo)
        lista.SetSelection(wx.NOT_FOUND)
        for indice in range(len(dibujadas)):
            rect = listas._rect_fila(lista, indice)
            punto = wx.Point(20, (rect.top + rect.bottom) // 2)
            pantalla = lista.ClientToScreen(punto)
            with mock.patch.object(
                    wx, "GetMousePosition", return_value=pantalla):
                imagen = _capturar(lista)
            self.assertEqual(boton.indice(), indice)
            caja = boton.rect()
            limite = boton.limite_texto(
                lista, rect, lista.GetClientSize())
            color_fondo = (_T.money if dibujadas[indice].tono == "dinero"
                           else _T.field)
            fondo = (color_fondo.Red(), color_fondo.Green(),
                     color_fondo.Blue())
            for y in range(rect.top + 2, rect.bottom - 2):
                for x in range(limite, caja.x):
                    pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                             imagen.GetBlue(x, y))
                    self.assertEqual(
                        pixel, fondo,
                        f"fila {indice} dibujó fuera del límite en x={x}")

    def test_p5_alto_contraste_no_dibuja_el_boton(self):
        dialogo, lista, boton, raton = self._con_boton()
        with (
            mock.patch.object(tema, "ALTO_CONTRASTE", True),
            mock.patch.object(
                wx, "GetMousePosition", return_value=raton),
        ):
            lista.RefreshRect(lista.GetClientRect(), False)
            wx.Yield()
            imagen = _capturar(lista)
        self.assertIsNone(boton.indice())
        caja = listas._rect_fila(lista, 0)
        self.assertFalse(_tiene_color(
            imagen, _T.surface, 0,
            (0, caja.top, imagen.GetWidth(), caja.bottom)))


if __name__ == "__main__":
    unittest.main()
