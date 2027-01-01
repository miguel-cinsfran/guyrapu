# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del panel Buscar en Guyrapu con ventanas reales.

Abre ventanas. El motor de búsqueda está en `test_busqueda_general` y las
opciones en `test_busqueda_comandos`.
"""

import ctypes
import sys
import tempfile
import time
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import busqueda_general, config, idioma
from guyrapu.ui import (
    buscar_dibujo, buscar_medidas, buscar_ventana, busqueda_comandos, tema)
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

_QA = Path(__file__).resolve().parent.parent / "qa"
if str(_QA) not in sys.path:
    sys.path.insert(0, str(_QA))
from qa import captura_ventana  # noqa: E402


class _SinSkip:
    def Skip(self):
        pass


_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetWindowRect.restype = wintypes.BOOL
_USER32.GetClientRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetClientRect.restype = wintypes.BOOL
_USER32.ClientToScreen.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
_USER32.ClientToScreen.restype = wintypes.BOOL


def _descendientes(ventana):
    for hijo in ventana.GetChildren():
        yield hijo
        yield from _descendientes(hijo)


def _rect_cliente_en_ventana(ventana, control):
    rv = wintypes.RECT()
    _USER32.GetWindowRect(ventana.GetHandle(), ctypes.byref(rv))
    punto = wintypes.POINT(0, 0)
    _USER32.ClientToScreen(control.GetHandle(), ctypes.byref(punto))
    rect = wintypes.RECT()
    _USER32.GetClientRect(control.GetHandle(), ctypes.byref(rect))
    return (punto.x - rv.left, punto.y - rv.top,
            rect.right - rect.left, rect.bottom - rect.top)


def _cuentas_del_campo(imagen, ventana):
    campo = ventana.txt_buscar
    x0, y0, ancho_c, alto_c = _rect_cliente_en_ventana(ventana, campo)
    cuentas = {}
    for y in range(max(0, y0), min(imagen.GetHeight(), y0 + alto_c)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x0 + ancho_c)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            cuentas[pixel] = cuentas.get(pixel, 0) + 1
    return cuentas


def _capturar_ventana(ventana):
    captura_ventana.pintar_completo(
        ventana, (ventana, *_descendientes(ventana)))
    ancho, alto, rgb = captura_ventana._dibujar_ventana_a_rgb(ventana)
    return wx.Image(ancho, alto, bytes(rgb))


def _resultado(nombre, lugar="OBS", atajo="", estado="", disponible=True,
               tipo="comando", clave=None):
    return busqueda_general.Resultado(
        clave=clave or f"{lugar}, {nombre}", nombre=nombre, lugar=lugar,
        atajo=atajo, estado=estado, disponible=disponible, tipo=tipo)


class BaseBuscar(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self.addCleanup(buscar_ventana.cerrar)
        self.addCleanup(tema.usar_paleta, False)

    def _marco(self):
        frame = wx.Frame(None, title="Prueba buscar", size=(1016, 700))
        self.addCleanup(destruir, frame)
        barra = wx.MenuBar()
        archivo = wx.Menu()
        archivo.Append(wx.ID_ANY, "&Conectar")
        barra.Append(archivo, "&Archivo")
        trans = wx.Menu()
        trans.Append(wx.ID_ANY, "Transm&itir en directo…")
        barra.Append(trans, "&Transmisión")
        voz = wx.Menu()
        voz.Append(wx.ID_ANY, "&Administrar voces…")
        barra.Append(voz, "Vo&z")
        musica = wx.Menu()
        musica.Append(wx.ID_ANY, "&Elegir música…")
        barra.Append(musica, "&Música")
        herramientas = wx.Menu()
        herramientas.Append(wx.ID_ANY, "&Preferencias…")
        barra.Append(herramientas, "&Herramientas")
        obs = wx.Menu()
        self.item_grabar = obs.Append(wx.ID_ANY, "&Grabar\tAlt+Shift+G")
        self.item_silencio = obs.AppendCheckItem(
            wx.ID_ANY, "&Silenciar\tAlt+Shift+S")
        self.item_apagado = obs.Append(wx.ID_ANY, "&Apagado")
        self.item_apagado.Enable(False)
        barra.Append(obs, "&OBS")
        frame.SetMenuBar(barra)
        panel = wx.Panel(frame, name="PanelPrueba")
        self.entrada = wx.TextCtrl(panel, name="EntradaPrueba")
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.entrada, 0, wx.ALL, 8)
        panel.SetSizer(sizer)
        frame.ShowWithoutActivating()
        wx.Yield()
        self.entrada.SetFocus()
        wx.Yield()
        return frame

    def _ventana(self, frame=None, resultados=None):
        frame = frame or self._marco()
        ventana = buscar_ventana.abrir(frame)
        self.addCleanup(destruir, ventana)
        if resultados is not None:
            ventana._todos = list(resultados)
        wx.Yield()
        return frame, ventana

    def _filtrar(self, ventana, texto, resultados=None):
        if resultados is not None:
            ventana._todos = list(resultados)
        ventana.txt_buscar.ChangeValue(texto)
        ventana._filtrar()

    @staticmethod
    def _tecla(ventana, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        evento.SetEventObject(ventana)
        ventana.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    @staticmethod
    def _esperar(condicion, plazo=2.0):
        fin = time.monotonic() + plazo
        while time.monotonic() < fin:
            wx.Yield()
            if condicion():
                return True
            time.sleep(0.01)
        return False


class TestBuscarVentana(BaseBuscar):

    def _cuatro(self):
        return [
            _resultado("Grabar", "OBS", "Alt+Shift+G"),
            _resultado("Grabar clip", "OBS", "Alt+Shift+R", estado="Activado"),
            _resultado("Grabar pantalla", "OBS", "Alt+Shift+P",
                       disponible=False),
            _resultado("Grabar audio", "Preferencias, Música"),
        ]

    def test_p2_flechas_pasan_a_la_lista_y_cambian_el_elegido(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        ventana.txt_buscar.SetFocus()
        wx.Yield()
        self.assertEqual(ventana.lista_vacia.indice(), 0)
        self._tecla(ventana, wx.WXK_DOWN)
        self.assertEqual(ventana.lista_vacia.indice(), 1)
        self._tecla(ventana, wx.WXK_DOWN)
        self.assertEqual(ventana.lista_vacia.indice(), 2)
        self._tecla(ventana, wx.WXK_UP)
        self.assertEqual(ventana.lista_vacia.indice(), 1)
        for _ in range(6):
            self._tecla(ventana, wx.WXK_DOWN)
        self.assertEqual(ventana.lista_vacia.indice(), 3)
        for _ in range(6):
            self._tecla(ventana, wx.WXK_UP)
        self.assertEqual(ventana.lista_vacia.indice(), 0)
        self.assertIs(wx.Window.FindFocus(), ventana.lb_resultados)

    def test_p2_escribir_en_la_lista_sigue_en_el_campo(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        for codigo, texto in ((ord("ñ"), "grabñ"), (wx.WXK_BACK, "grab"),
                              (wx.WXK_SPACE, "grab ")):
            self._tecla(ventana, wx.WXK_DOWN)
            evento = wx.KeyEvent(wx.wxEVT_CHAR)
            evento.SetUnicodeKey(codigo)
            evento.SetEventObject(ventana.lb_resultados)
            ventana.lb_resultados.GetEventHandler().ProcessEvent(evento)
            wx.Yield()
            with self.subTest(texto=texto):
                self.assertEqual(ventana.txt_buscar.GetValue(), texto)
                self.assertIs(wx.Window.FindFocus(), ventana.txt_buscar)
                self.assertEqual(
                    ventana.txt_buscar.GetInsertionPoint(), len(texto))

    def test_p3_al_pasar_a_la_lista_se_cancela_el_resumen_pendiente(self):
        for codigo in (wx.WXK_DOWN, wx.WXK_TAB):
            _frame, ventana = self._ventana(resultados=self._cuatro())
            with self.subTest(codigo=codigo), mock.patch.object(
                    buscar_ventana.temporizador, "una_vez") as una:
                ventana.txt_buscar.SetFocus()
                ventana.txt_buscar.SetValue("grab")
                una.return_value.Stop.assert_not_called()
                self._tecla(ventana, codigo)
                self.assertFalse(ventana._cerrando)
                una.return_value.Stop.assert_called_once()
                self.assertIsNone(ventana._temporizador)
            buscar_ventana.cerrar()
            wx.Yield()

    def test_p2_re_pag_y_av_pag_saltan_de_a_siete_sin_dar_la_vuelta(self):
        resultados = [_resultado(f"Grabar {i:02d}", "OBS",
                                 clave=f"OBS, Grabar {i:02d}")
                      for i in range(20)]
        _frame, ventana = self._ventana(resultados=resultados)
        self._filtrar(ventana, "grab")
        self._tecla(ventana, wx.WXK_PAGEDOWN)
        self.assertEqual(ventana.lista_vacia.indice(), 7)
        self._tecla(ventana, wx.WXK_PAGEDOWN)
        self.assertEqual(ventana.lista_vacia.indice(), 14)
        self._tecla(ventana, wx.WXK_PAGEDOWN)
        self.assertEqual(ventana.lista_vacia.indice(), 19)
        self._tecla(ventana, wx.WXK_PAGEUP)
        self.assertEqual(ventana.lista_vacia.indice(), 12)
        self._tecla(ventana, wx.WXK_PAGEUP)
        self.assertEqual(ventana.lista_vacia.indice(), 5)
        self._tecla(ventana, wx.WXK_PAGEUP)
        self.assertEqual(ventana.lista_vacia.indice(), 0)

    def test_p2_tab_va_del_campo_a_la_lista_y_vuelve(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        ventana.Show()
        ventana.txt_buscar.SetFocus()
        wx.Yield()
        self._tecla(ventana, wx.WXK_TAB)
        self.assertIs(wx.Window.FindFocus(), ventana.lb_resultados)
        self._tecla(ventana, wx.WXK_TAB)
        self.assertIs(wx.Window.FindFocus(), ventana.txt_buscar)

    def test_p3_el_mouse_con_el_foco_en_el_campo_anuncia_nombre_lugar_estado_atajo_y_posicion(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        ventana.txt_buscar.SetFocus()
        with mock.patch.object(buscar_ventana, "anunciar") as anunciar:
            ventana._seleccionar(1)
        anunciar.assert_called_once()
        texto = anunciar.call_args.args[0]
        self.assertEqual(
            texto, "Grabar clip, OBS, Activado, Alt+Mayús+R, 2 de 4")
        self.assertIs(anunciar.call_args.kwargs["a_la_vista"], False)

    def test_p3_al_dejar_de_escribir_anuncia_cantidad_y_primero(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        with mock.patch.object(
                buscar_ventana.temporizador, "una_vez") as una, \
                mock.patch.object(buscar_ventana, "anunciar") as anunciar:
            ventana.txt_buscar.ChangeValue("grab")
            ventana._al_escribir(_SinSkip())
            self.assertEqual(una.call_args.args[1], 300)
            una.call_args.args[2]()
            anunciar.assert_called_once()
            texto = anunciar.call_args.args[0]
            self.assertIn("4 resultados", texto)
            self.assertIn("Grabar", texto)
            self.assertIs(anunciar.call_args.kwargs["a_la_vista"], False)

    def test_p3_sin_resultados_dice_la_frase_y_la_ayuda(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "zzz")
        self.assertEqual(ventana.lbl_titulo.GetLabel(), "")
        self.assertEqual(ventana.lb_resultados.GetString(0),
                         "No hay nada con «zzz». Prueba con otra palabra, "
                         "como voz, música o grabar.")
        with mock.patch.object(buscar_ventana, "anunciar") as anunciar:
            ventana._avisar_resumen()
        self.assertEqual(anunciar.call_args.args[0],
                         "No hay nada con «zzz»")
        self.assertIs(anunciar.call_args.kwargs["a_la_vista"], False)

    def test_p3_al_abrir_anuncia_titulo_y_primer_elemento_sin_interrumpir(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        with mock.patch.object(buscar_ventana, "anunciar") as anunciar:
            ventana._anunciar_apertura()
        self.assertIs(anunciar.call_args.kwargs["urgente"], False)
        self.assertIs(anunciar.call_args.kwargs["a_la_vista"], False)
        self.assertIn("4 resultados", anunciar.call_args.args[0])
        self.assertIn("Grabar", anunciar.call_args.args[0])

    def test_p4_intro_ejecuta_con_panel_cerrado_y_foco_devuelto(self):
        frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        visto = []

        def ejecutar(_frame, resultado):
            visto.append((ventana.IsShown(),
                          wx.Window.FindFocus() is self.entrada,
                          resultado.nombre))
            return True
        with mock.patch.object(busqueda_comandos, "ejecutar",
                               side_effect=ejecutar):
            self._tecla(ventana, wx.WXK_RETURN)
        self.assertEqual(visto, [(False, True, "Grabar")])

    def test_p4_intro_envia_el_comando_despues_de_cerrar_y_devolver_foco(self):
        frame = self._marco()
        visto = []
        ventana = None

        def al_elegir(_evento):
            visto.append((buscar_ventana._ABIERTA is None,
                          wx.Window.FindFocus() is self.entrada))
            self.app.ExitMainLoop()
        frame.Bind(wx.EVT_MENU, al_elegir, id=self.item_grabar.GetId())
        ventana = buscar_ventana.abrir(frame)
        self.addCleanup(destruir, ventana)
        self._filtrar(ventana, "grab")
        indice = next(i for i, r in enumerate(ventana._resultados)
                      if r.nombre == "Grabar")
        ventana.lb_resultados.SetSelection(indice)
        self._tecla(ventana, wx.WXK_RETURN)
        guardia = wx.CallLater(2000, self.app.ExitMainLoop)
        self.app.MainLoop()
        if guardia.IsRunning():
            guardia.Stop()
        self.assertEqual(visto, [(True, True)])

    def test_p4_no_disponible_avisa_con_sonido_y_no_cierra(self):
        frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        indice = next(i for i, r in enumerate(ventana._resultados)
                      if not r.disponible)
        ventana._seleccionar(indice)
        with mock.patch.object(buscar_ventana._snd, "reproducir") as sonar, \
                mock.patch.object(buscar_ventana, "anunciar") as anunciar, \
                mock.patch.object(busqueda_comandos, "ejecutar") as ejecutar:
            self._tecla(ventana, wx.WXK_RETURN)
        sonar.assert_called_once_with("aviso")
        self.assertEqual(anunciar.call_args.args[0], "No disponible ahora")
        ejecutar.assert_not_called()
        self.assertTrue(ventana.IsShown())

    def test_p5_escape_cierra_sin_ejecutar_y_devuelve_el_foco(self):
        frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        with mock.patch.object(busqueda_comandos, "ejecutar") as ejecutar:
            self._tecla(ventana, wx.WXK_ESCAPE)
        self.assertIsNone(buscar_ventana._ABIERTA)
        self.assertTrue(self._esperar(
            lambda: wx.Window.FindFocus() is self.entrada))
        ejecutar.assert_not_called()

    def test_p5_pasar_a_otra_ventana_cierra_sin_ejecutar_nada(self):
        frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        evento = mock.Mock()
        evento.GetEventType.return_value = wx.wxEVT_ACTIVATE
        evento.GetActive.return_value = False
        with mock.patch.object(buscar_ventana.wx, "CallAfter",
                               side_effect=lambda fn, *a: fn(*a)), \
                mock.patch.object(busqueda_comandos, "ejecutar") as ejecutar:
            ventana._al_ventana(evento)
        self.assertIsNone(buscar_ventana._ABIERTA)
        ejecutar.assert_not_called()

    def test_p6_vacio_muestra_lo_usado_hace_poco_y_suprimir_lo_quita(self):
        frame, ventana = self._ventana()
        todos = list(ventana._todos)
        primero = next(r for r in todos if r.nombre == "Preferencias")
        segundo = next(r for r in todos if r.nombre == "Conectar")
        busqueda_comandos.guardar_recientes(
            [primero.clave, segundo.clave], self.ruta / "config.ini")
        ventana._filtrar()
        self.assertEqual(ventana.lbl_titulo.GetLabel(), "Usado hace poco")
        self.assertEqual(ventana._resultados[0].clave, primero.clave)
        self.assertIn("Supr: eliminar de la lista", ventana.lbl_pie.GetLabel())
        with mock.patch.object(busqueda_comandos, "quitar",
                               wraps=busqueda_comandos.quitar):
            self._tecla(ventana, wx.WXK_DELETE)
        self.assertEqual(ventana._resultados[0].clave, segundo.clave)
        self.assertEqual(busqueda_comandos.cargar_recientes(
            self.ruta / "config.ini"), [segundo.clave])

    def test_p6_suprimir_no_quita_si_el_campo_tiene_texto(self):
        frame, ventana = self._ventana()
        primero = next(r for r in ventana._todos
                       if r.nombre == "Preferencias")
        busqueda_comandos.guardar_recientes(
            [primero.clave], self.ruta / "config.ini")
        self._filtrar(ventana, "grab")
        with mock.patch.object(busqueda_comandos, "quitar") as quitar:
            self._tecla(ventana, wx.WXK_DELETE)
        quitar.assert_not_called()

    def test_p6_sin_usados_muestra_los_de_empezar(self):
        frame, ventana = self._ventana()
        self.assertEqual(ventana.lbl_titulo.GetLabel(), "Para empezar")
        self.assertEqual(len(ventana._resultados), 5)
        self.assertNotIn("Supr: eliminar de la lista", ventana.lbl_pie.GetLabel())

    def test_p7_mouse_enciende_la_fila_y_un_clic_la_ejecuta(self):
        frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        ventana.Show()
        ventana.txt_buscar.SetFocus()
        wx.Yield()
        with mock.patch.object(ventana.lb_resultados, "HitTest",
                               return_value=2):
            evento = mock.Mock()
            evento.GetPosition.return_value = wx.Point(20, 120)
            evento.GetEventType.return_value = wx.wxEVT_MOTION
            with mock.patch.object(buscar_ventana, "anunciar"):
                ventana._al_mover_mouse(evento)
        self.assertEqual(ventana._hover, 2)
        self.assertEqual(ventana.lista_vacia.indice(), 2)
        with mock.patch.object(ventana.lb_resultados, "HitTest",
                               return_value=1), \
                mock.patch.object(busqueda_comandos, "ejecutar") as ejecutar:
            evento = mock.Mock()
            evento.GetPosition.return_value = wx.Point(20, 80)
            ventana._al_clic(evento)
        self.assertTrue(ejecutar.called)
        self.assertEqual(ejecutar.call_args.args[1].nombre, "Grabar clip")

    def test_p8_medidas_del_panel_y_alto_que_se_achica(self):
        frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        d = ventana.FromDIP
        self.assertEqual(ventana.GetSize().width, d(640))
        arriba = ventana.GetPosition().y
        alto_cuatro = ventana.GetSize().height
        self.assertEqual(ventana.lb_resultados.GetSize().height,
                         d(4 * buscar_dibujo.ALTO_FILA))
        self.assertEqual(ventana.lbl_titulo.GetFont().GetFractionalPointSize(),
                         buscar_dibujo.letra.fuente(15).GetFractionalPointSize())
        self.assertEqual(ventana.txt_buscar.GetHint(), "Buscar en Guyrapu")
        self.assertEqual(ventana.GetSize().width,
                         min(d(640), frame.GetClientSize().width
                             - 2 * d(buscar_dibujo.MARGEN_LATERAL)))
        self._filtrar(ventana, "grab", self._cuatro()[:2])
        self.assertLess(ventana.GetSize().height, alto_cuatro)
        self.assertEqual(ventana.GetPosition().y, arriba)
        area = buscar_medidas.pantalla_de(frame)
        self.assertLessEqual(
            ventana.GetPosition().y + ventana.GetSize().height,
            area.GetBottom())
        self.assertEqual(buscar_medidas.ancho_panel(d(600), d), d(552))
        self.assertEqual(buscar_medidas.ancho_panel(d(700), d), d(640))

    def test_p8_siete_filas_como_maximo(self):
        resultados = [_resultado(f"Grabar {i}", "OBS",
                                 clave=f"OBS, Grabar {i}")
                      for i in range(12)]
        _frame, ventana = self._ventana(resultados=resultados)
        self._filtrar(ventana, "grab")
        self.assertEqual(ventana.lb_resultados.GetSize().height,
                         ventana.FromDIP(7 * buscar_dibujo.ALTO_FILA))

    def test_p8_alto_contraste_no_pinta_nada_propio(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            _frame, ventana = self._ventana(resultados=self._cuatro())
            self._filtrar(ventana, "grab")
            self.assertFalse(hasattr(ventana._panel, "_pintar_skin"))
            self.assertFalse(hasattr(ventana.lb_resultados, "_pintar_skin"))
            self.assertFalse(ventana.txt_buscar.UseBackgroundColour())
            self.assertFalse(ventana.lb_resultados.UseBackgroundColour())
            self.assertEqual(ventana.lb_resultados.GetName(), "Resultados")

    def test_p8_colores_claro_oscuro_y_esquinas(self):
        tema.usar_paleta(False)
        self.assertEqual(buscar_dibujo.color_borde(), tema._T.edge)
        tema.usar_paleta(True)
        borde = buscar_dibujo.color_borde()
        self.assertEqual((borde.Red(), borde.Green(), borde.Blue()),
                         (0x4A, 0x60, 0x63))

    def test_p8_windows_11_aplica_forma_con_dwm(self):
        if not buscar_medidas.es_windows_11():
            self.skipTest("no es Windows 11")
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self.assertTrue(ventana._panel._borde_sistema)
        self.assertTrue(buscar_medidas.aplicar_forma(ventana))

    def test_p3_marcas_ignoran_tildes_y_mayusculas(self):
        self.assertEqual(
            buscar_dibujo.palabras_consulta("Grabación"),
            ["grabacion"])
        self.assertEqual(
            buscar_dibujo.marcas_de("Grabacion", ["grabación"]),
            [True] * 9)
        self.assertEqual(
            buscar_dibujo.marcas_de("Grabación", ["grabacion"]),
            [True] * 9)
        self.assertEqual(buscar_dibujo.marcas_de("Grabar", ["rab"]),
                         [False, True, True, True, False, False])

    def test_p3_consulta_vista_es_lista_normalizada(self):
        _frame, ventana = self._ventana(resultados=[
            _resultado("Grabacion", "OBS")])
        self._filtrar(ventana, "grabación")
        self.assertEqual(ventana.lb_resultados._consulta_vista,
                         ["grabacion"])
        with mock.patch.object(buscar_dibujo, "_dibujar_texto") as dibujar, \
                mock.patch.object(buscar_dibujo, "_dibujar_derecha",
                                  return_value=400), \
                mock.patch.object(buscar_dibujo.iconos_categorias,
                                  "dibujar"):
            rect = wx.Rect(0, 0, 500, 56)
            ventana.lb_resultados._resultados_vista = tuple(
                ventana._resultados)
            buscar_dibujo._pintar_fila(
                ventana.lb_resultados, mock.Mock(), mock.Mock(),
                wx.Size(500, 500), 0, rect)
        self.assertEqual(dibujar.call_args.args[4], ["grabacion"])

    def test_icono_sale_del_menu_o_de_la_categoria(self):
        opcion = _resultado("Guy", "Preferencias", tipo="opcion")
        self.assertEqual(buscar_dibujo.icono_de(opcion), "bird")
        comando = _resultado("Grabar", "OBS")
        self.assertEqual(buscar_dibujo.icono_de(comando), "broadcast")

    def test_icono_de_navegar_conserva_el_de_ver_y_ia_lleva_la_varita(self):
        self.assertEqual(
            buscar_dibujo.icono_de(_resultado("Región siguiente", "Navegar")),
            "app-window")
        self.assertEqual(
            buscar_dibujo.icono_de(_resultado(
                "Preguntar a la IA sobre la imagen…",
                "Inteligencia artificial")),
            "magic-wand")

    def test_icono_en_ingles_usa_rotulos_traducidos(self):
        from tests.letras_acceso import ingles
        with ingles():
            self.assertEqual(
                buscar_dibujo.icono_de(_resultado("Grabar", "OBS")),
                "broadcast")
            self.assertEqual(
                buscar_dibujo.icono_de(_resultado("Grabar", "File")),
                "plugs-connected")
            self.assertEqual(
                buscar_dibujo.icono_de(_resultado("Región siguiente",
                                                  "Navigate")),
                "app-window")
            self.assertEqual(
                buscar_dibujo.icono_de(_resultado("Preguntar a la IA",
                                                  "Artificial intelligence")),
                "magic-wand")

    def test_p3_lista_con_foco_no_anuncia_al_mover_con_flechas(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        ventana.Show()
        ventana.lb_resultados.SetFocus()
        wx.Yield()
        ventana.lb_resultados.SetSelection(1)
        with mock.patch.object(buscar_ventana, "anunciar") as anunciar:
            ventana._al_cambiar_lista(_SinSkip())
        anunciar.assert_not_called()
        ventana.txt_buscar.SetFocus()
        wx.Yield()
        ventana.lb_resultados.SetSelection(2)
        with mock.patch.object(buscar_ventana, "anunciar") as anunciar:
            ventana._al_cambiar_lista(_SinSkip())
        anunciar.assert_called_once()

    def test_p7_mouse_quieto_no_enciende_la_fila(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        ventana.Show()
        ventana.txt_buscar.SetFocus()
        wx.Yield()
        evento = mock.Mock()
        evento.GetEventType.return_value = wx.wxEVT_MOTION
        evento.GetPosition.return_value = wx.Point(20, 120)
        punto = ventana.lb_resultados.ClientToScreen(evento.GetPosition())
        ventana._ultimo_raton = punto
        with mock.patch.object(ventana.lb_resultados, "HitTest",
                               return_value=2):
            ventana._al_mover_mouse(evento)
        self.assertEqual(ventana._hover, -1)
        ventana._ultimo_raton = wx.Point(punto.x - 1, punto.y - 1)
        with mock.patch.object(ventana.lb_resultados, "HitTest",
                               return_value=2), \
                mock.patch.object(buscar_ventana, "anunciar"):
            ventana._al_mover_mouse(evento)
        self.assertEqual(ventana._hover, 2)

    def test_p8_vacio_empieza_a_28_del_borde(self):
        evento = mock.Mock()
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "zzz")
        ventana.lb_resultados._vacia_vista = True
        ventana.lb_resultados._vacio_frase = "No hay nada"
        ventana.lb_resultados._vacio_ayuda = "Prueba otra"
        dc = mock.Mock()
        dc.GetCharHeight.return_value = 20
        dc.GetTextExtent.return_value = (50, 20)
        with mock.patch.object(buscar_dibujo.laminas, "flor",
                               return_value=mock.Mock()) as flor:
            buscar_dibujo._dibujar_vacio(
                ventana.lb_resultados, dc, mock.Mock(),
                ventana.lb_resultados.GetClientSize())
        self.assertEqual(flor.call_args.args[0],
                         ventana.lb_resultados.FromDIP(
                             buscar_dibujo.FLOR))
        self.assertEqual(dc.DrawBitmap.call_args.args[2],
                         ventana.lb_resultados.FromDIP(
                             buscar_dibujo.VACIO_ARRIBA))

    def test_p8_cajas_de_teclas_7_a_los_lados_y_3_arriba_abajo(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self.assertEqual(buscar_dibujo.MARGEN_TECLA, 7)
        self.assertEqual(buscar_dibujo.MARGEN_TECLA_ALTO, 3)
        dc = mock.Mock()
        dc.GetCharHeight.return_value = 14
        dc.GetTextExtent.return_value = (30, 14)
        gc = mock.Mock()
        rect = wx.Rect(0, 0, 500, 56)
        resultado = _resultado("Grabar", "OBS", "Alt+Shift+G")
        with mock.patch.object(buscar_dibujo.lienzo, "redondo") as redondo:
            buscar_dibujo._dibujar_derecha(
                ventana.lb_resultados, dc, gc, rect, resultado,
                wx.Size(500, 500), tema._T.dim)
        llamada = redondo.call_args_list[0].args
        caja_alto = llamada[4]
        self.assertEqual(
            caja_alto, 14 + 2 * ventana.lb_resultados.FromDIP(3))
        self.assertEqual(llamada[2],
                         rect.top + (rect.height - caja_alto) // 2)

    def test_p8_pantalla_es_la_de_la_ventana_principal(self):
        frame = self._marco()
        with mock.patch.object(buscar_medidas.wx, "Display") as pantalla:
            pantalla.GetFromWindow.return_value = 1
            pantalla.return_value.GetClientArea.return_value = wx.Rect(
                10, 20, 800, 600)
            area = buscar_medidas.pantalla_de(frame)
        pantalla.GetFromWindow.assert_called_once_with(frame)
        pantalla.assert_called_with(1)
        self.assertEqual(area, wx.Rect(10, 20, 800, 600))

    def test_abrir_dos_veces_trae_al_frente_el_mismo_panel(self):
        frame = self._marco()
        from guyrapu.ui import riel_secciones
        self.assertTrue(callable(riel_secciones.secciones))
        primera = buscar_ventana.abrir(frame)
        self.addCleanup(destruir, primera)
        segunda = buscar_ventana.abrir(frame)
        self.assertIs(primera, segunda)

    def test_revision_atajo_legible_se_dice_y_se_dibuja_una_vez(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        with mock.patch.object(buscar_ventana, "atajo_legible",
                               wraps=buscar_ventana.atajo_legible) as legible:
            self._filtrar(ventana, "grab")
            convertidas = legible.call_count
        self.assertGreaterEqual(convertidas, 1)
        self.assertEqual(ventana.lb_resultados.GetString(0),
                         "Grabar, OBS, Alt+Mayús+G")
        self.assertEqual(ventana._todos[0].atajo, "Alt+Shift+G")
        ventana.txt_buscar.SetFocus()
        with mock.patch.object(buscar_ventana, "anunciar") as anunciar:
            ventana._seleccionar(1)
        self.assertEqual(
            anunciar.call_args.args[0],
            "Grabar clip, OBS, Activado, Alt+Mayús+R, 2 de 4")
        dc = mock.Mock()
        dc.GetCharHeight.return_value = 14
        dc.GetTextExtent.return_value = (30, 14)
        gc = mock.Mock()
        with mock.patch.object(buscar_dibujo.lienzo, "redondo"):
            buscar_dibujo._dibujar_derecha(
                ventana.lb_resultados, dc, gc, wx.Rect(0, 0, 500, 56),
                ventana._resultados[0], wx.Size(500, 500), tema._T.dim)
        self.assertEqual([c.args[0] for c in dc.DrawText.call_args_list],
                         ["Alt", "Mayús", "G"])
        self.assertEqual(legible.call_count, convertidas)
        from tests.letras_acceso import ingles
        with ingles():
            self._filtrar(ventana, "grab")
            self.assertEqual(ventana.lb_resultados.GetString(0),
                             "Grabar, OBS, Alt+Shift+G")

    def test_revision_medidas_hueco_pie_fila_y_campo_centrados(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        d = ventana.FromDIP
        lista = ventana.lb_resultados
        self.assertEqual(
            ventana._panel._pie_y,
            lista.GetPosition().y + lista.GetSize().height + d(8))
        self._filtrar(ventana, "zzz")
        self.assertEqual(
            ventana._panel._pie_y,
            lista.GetPosition().y + lista.GetSize().height)
        self._filtrar(ventana, "grab")
        with mock.patch.object(ventana.txt_buscar, "GetCharHeight",
                               return_value=d(25)):
            buscar_medidas.reubicar(ventana)
        self.assertEqual(ventana.txt_buscar.GetSize().height, d(25))
        self.assertEqual(ventana.txt_buscar.GetPosition().y,
                         (d(buscar_dibujo.ALTO_CAMPO) - d(25)) // 2)
        dc = mock.Mock()
        dc.GetCharHeight.return_value = 20
        dc.GetTextExtent.return_value = (80, 20)
        with mock.patch.object(wx.Control, "Ellipsize", return_value="OBS"), \
                mock.patch.object(buscar_dibujo, "_recortar_marcado",
                                  return_value=("Grabar", [False] * 6)):
            buscar_dibujo._dibujar_texto(
                lista, dc, wx.Rect(0, 100, 500, 56),
                _resultado("Grabar", "OBS"), [], 20, 400, tema._T.text,
                tema._T.dim)
        ys = [c.args[2] for c in dc.DrawText.call_args_list]
        self.assertEqual(ys, [100 + 8, 100 + 8 + 20])

    def test_revision_no_disponible_pie_sin_intro(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        self._filtrar(ventana, "grab")
        indice = next(i for i, r in enumerate(ventana._resultados)
                      if not r.disponible)
        ventana._seleccionar(indice)
        self.assertEqual(ventana.lbl_pie.GetLabel(), "Esc: cerrar")
        busqueda_comandos.guardar_recientes(["OBS, Grabar pantalla"])
        ventana.txt_buscar.ChangeValue("")
        ventana._filtrar()
        indice = next(i for i, r in enumerate(ventana._resultados)
                      if not r.disponible)
        ventana._seleccionar(indice)
        self.assertEqual(ventana.lbl_pie.GetLabel(),
                         "Supr: eliminar de la lista    Esc: cerrar")

    def test_revision_linea_bajo_campo_visible_en_todos_los_estados(self):
        _frame, ventana = self._ventana(resultados=self._cuatro())
        d = ventana.FromDIP
        linea = d(buscar_dibujo.ALTO_CAMPO)
        self._filtrar(ventana, "zzz")
        self.assertGreater(ventana.lb_resultados.GetPosition().y, linea)
        self._filtrar(ventana, "grab")
        self.assertGreater(ventana.lb_resultados.GetPosition().y, linea)
        self._filtrar(ventana, "")
        self.assertGreater(ventana.lb_resultados.GetPosition().y, linea)

    def test_revision_colores_de_fila_elegida_estado_y_lugar(self):
        resultados = [
            _resultado("Grabar", "OBS", "Alt+Shift+G", estado="Activado"),
            _resultado("Grabar clip", "OBS", "Alt+Shift+R",
                       estado="Desactivado"),
            _resultado("Grabar pantalla", "OBS", "Alt+Shift+P",
                       estado="Desactivado", disponible=False),
        ]
        _frame, ventana = self._ventana(resultados=resultados)
        self._filtrar(ventana, "grab")
        indice = {r.nombre: i for i, r in enumerate(ventana._resultados)}
        ok, clip, malo = (
            indice["Grabar"], indice["Grabar clip"],
            indice["Grabar pantalla"])

        def pintar(seleccion, cual):
            ventana.lb_resultados.SetSelection(seleccion)
            dc, gc = mock.Mock(), mock.Mock()
            dc.GetCharHeight.return_value = 14
            dc.GetTextExtent.return_value = (30, 14)
            with mock.patch.object(
                    buscar_dibujo.lienzo, "redondo") as redondo, \
                    mock.patch.object(buscar_dibujo, "_dibujar_icono"), \
                    mock.patch.object(
                        buscar_dibujo, "_dibujar_texto") as texto:
                buscar_dibujo._pintar_fila(
                    ventana.lb_resultados, dc, gc, wx.Size(500, 500),
                    cual, wx.Rect(0, 0, 500, 56))
            return redondo.call_args_list, texto.call_args, dc

        llamadas, texto, dc = pintar(malo, malo)
        rellenos = [c.args[6] for c in llamadas if c.args[6] is not None]
        self.assertEqual(rellenos[:2], [tema._T.soft, tema._T.dim])
        bordes = [c.args[7] for c in llamadas if c.args[6] is None]
        self.assertTrue(bordes)
        self.assertTrue(all(b == tema._T.dim for b in bordes))
        self.assertEqual(texto.args[7], tema._T.dim)
        self.assertEqual(texto.args[8], tema._T.dim)
        self.assertEqual(dc.SetTextForeground.call_args_list[-1].args[0],
                         tema._T.dim)

        llamadas, texto, dc = pintar(malo, ok)
        self.assertEqual(
            [c.args[6] for c in llamadas if c.args[6] is not None], [])
        bordes = [c.args[7] for c in llamadas if c.args[6] is None]
        self.assertTrue(bordes)
        self.assertTrue(all(
            b == buscar_dibujo.color_borde() for b in bordes))
        self.assertEqual(texto.args[7], tema._T.text)
        self.assertEqual(texto.args[8], tema._T.dim)
        self.assertEqual(
            [c.args[0] for c in dc.SetTextForeground.call_args_list],
            [tema._T.dim, tema._T.text])

        llamadas, texto, dc = pintar(ok, ok)
        rellenos = [c.args[6] for c in llamadas if c.args[6] is not None]
        self.assertEqual(rellenos[:2], [tema._T.chosen, tema._T.accent])
        bordes = [c.args[7] for c in llamadas if c.args[6] is None]
        self.assertTrue(bordes)
        self.assertTrue(all(b == tema._T.dim for b in bordes))
        self.assertEqual(texto.args[7], tema._T.text)
        self.assertEqual(texto.args[8], tema._T.dim)
        self.assertEqual(dc.SetTextForeground.call_args_list[-1].args[0],
                         tema._T.text)
        from guyrapu.obs import overlay_datos

        def hexa(color):
            return "#%02X%02X%02X" % (
                color.Red(), color.Green(), color.Blue())
        for oscura in (False, True):
            tema.usar_paleta(oscura)
            for fondo in (tema._T.soft, tema._T.chosen):
                self.assertGreaterEqual(
                    overlay_datos.relacion_de_contraste(
                        hexa(tema._T.dim), hexa(fondo)), 4.5)

    def test_revision_preferencias_comando_usa_gear_y_opciones_la_suya(self):
        comando = _resultado("Preferencias", "Herramientas", tipo="comando")
        self.assertEqual(buscar_dibujo.icono_de(comando), "gear")
        opcion = _resultado("Guy", "Preferencias", tipo="opcion")
        self.assertEqual(buscar_dibujo.icono_de(opcion), "bird")
        otra = _resultado(
            "Volumen de la voz", "Preferencias, Voces", tipo="opcion")
        self.assertEqual(buscar_dibujo.icono_de(otra), "user-sound")
        from tests.letras_acceso import ingles
        with ingles():
            self.assertEqual(
                buscar_dibujo.icono_de(
                    _resultado("Preferences", "Tools", tipo="comando")),
                "gear")

    def test_revision_iconos_interaccion_archivo_y_descarga(self):
        self.assertEqual(
            buscar_dibujo.icono_de(_resultado("Elegir", "Interacción")),
            "hand-waving")
        self.assertEqual(
            buscar_dibujo.icono_de(_resultado("Conectar", "Archivo")),
            "plugs-connected")
        self.assertEqual(
            buscar_dibujo.icono_de(
                _resultado("Descargar este vídeo", "Reproductor")),
            "download-simple")
        self.assertEqual(
            buscar_dibujo.icono_de(
                _resultado("Administrador de descargas", "Herramientas")),
            "download-simple")
        self.assertNotIn("hand-waving", buscar_dibujo.iconos_categorias.TRAZOS)
        dc, gc = mock.Mock(), mock.Mock()
        with mock.patch.object(buscar_dibujo.iconos_riel, "icono") as icono, \
                mock.patch.object(buscar_dibujo.iconos_categorias,
                                  "dibujar") as dibujar:
            buscar_dibujo._dibujar_icono(
                dc, gc, "hand-waving", 1, 2, 22, tema._T.dim)
        icono.assert_called_once_with("hand-waving", tema._T.dim, 22)
        dc.DrawBitmap.assert_called_once_with(icono.return_value, 1, 2, True)
        dibujar.assert_not_called()
        bmp = wx.Bitmap(32, 32)
        mdc = wx.MemoryDC(bmp)
        buscar_dibujo._dibujar_icono(
            mdc, wx.GraphicsContext.Create(mdc), "hand-waving",
            0, 0, 22, tema._T.dim)
        mdc.SelectObject(wx.NullBitmap)

    def test_revision_pista_del_campo_en_dim_claro_y_oscuro(self):
        from guyrapu.obs import overlay_datos
        from guyrapu.ui.tema import _T

        def hexa(color):
            return "#%02X%02X%02X" % color
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                _frame, ventana = self._ventana(resultados=self._cuatro())
                ventana.Show()
                wx.Yield()
                imagen = _capturar_ventana(ventana)
                cuentas = _cuentas_del_campo(imagen, ventana)
                campo = ventana.txt_buscar
                self.assertEqual(campo.GetName(), "Buscar en Guyrapu")
                self.assertEqual(campo.GetValue(), "")
                self.assertEqual(len(ventana._panel.GetChildren()), 4)
                campo.ChangeValue("G")
                campo.Refresh(False)
                wx.Yield()
                imagen_escrita = _capturar_ventana(ventana)
                cuentas_escrito = _cuentas_del_campo(
                    imagen_escrita, ventana)
                buscar_ventana.cerrar()
                wx.Yield()
                fondo = max(cuentas, key=cuentas.get)
                dim = (_T.dim.Red(), _T.dim.Green(), _T.dim.Blue())
                self.assertGreaterEqual(cuentas.get(dim, 0), 50)
                self.assertGreaterEqual(
                    overlay_datos.relacion_de_contraste(
                        hexa(dim), hexa(fondo)), 4.5)
                self.assertLess(cuentas_escrito.get(dim, 0), 20)

    def test_al_cerrar_se_destruye_y_la_proxima_vez_se_arma(self):
        frame = self._marco()
        primera = buscar_ventana.abrir(frame)
        self._tecla(primera, wx.WXK_ESCAPE)
        self.assertTrue(self._esperar(lambda: not primera))
        self.assertIsNone(buscar_ventana._ABIERTA)
        segunda = buscar_ventana.abrir(frame)
        self.addCleanup(destruir, segunda)
        self.assertIsNot(primera, segunda)
        self.assertTrue(segunda.IsShown())


if __name__ == "__main__":
    unittest.main()
