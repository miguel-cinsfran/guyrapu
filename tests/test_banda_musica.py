# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la banda de música, su texto y sus mandos."""

import unittest
from unittest import mock

from guyrapu.music.coordinador import Coordinador
from guyrapu.music.modelo import EstadoMusica, Tema
from guyrapu.ui import banda_musica, tema
from guyrapu.ui.musica_cola import ColaMusica

try:
    import wx
    from guyrapu.ui.banda_musica import BandaMusica
    from tests.ventanas_prueba import app_de_prueba, destruir
    _HAY_WX = True
except Exception:
    wx = None
    BandaMusica = None
    _HAY_WX = False


def _tema(titulo="Canción", artista="Ana", duracion_ms=187000):
    return Tema("C:/Musica/cancion.mp3", titulo, artista=artista,
                duracion_ms=duracion_ms)


def _estado(tema=None, posicion=0, pausado=False, terminado=False):
    tema = _tema() if tema is None else tema
    return EstadoMusica((tema,), posicion, pausado, terminado, 50, False)


class TestTextos(unittest.TestCase):
    """Lo que muestra la banda sale de una función pura."""

    def test_p1_sin_reproduccion_usa_la_frase_de_la_app(self):
        vacio = ("No hay música sonando", "", None)
        self.assertEqual(banda_musica.textos(None, None), vacio)
        self.assertEqual(
            banda_musica.textos(_estado(terminado=True), 1000), vacio)

    def test_p1_suena_con_titulo_artista_y_tiempo(self):
        titulo, detalle, avance = banda_musica.textos(
            _estado(), 72000)
        self.assertEqual(titulo, "Canción")
        self.assertEqual(detalle, "Ana, 1:12 de 3:07")
        self.assertAlmostEqual(avance, 72000 / 187000)

    def test_p1_en_pausa_el_detalle_empieza_con_en_pausa(self):
        _titulo, detalle, avance = banda_musica.textos(
            _estado(pausado=True), 72000)
        self.assertTrue(detalle.startswith("En pausa"), detalle)
        self.assertIn("1:12 de 3:07", detalle)
        self.assertAlmostEqual(avance, 72000 / 187000)

    def test_p4_sin_duracion_no_hay_barra_y_el_detalle_dice_solo_el_tiempo(
            self):
        tema = _tema(duracion_ms=0)
        _titulo, detalle, avance = banda_musica.textos(
            _estado(tema), 72000)
        self.assertEqual(detalle, "1:12")
        self.assertIsNone(avance)

    def test_p1_sin_artista_el_detalle_dice_solo_el_tiempo(self):
        tema = _tema(artista="")
        _titulo, detalle, avance = banda_musica.textos(
            _estado(tema), 72000)
        self.assertEqual(detalle, "1:12 de 3:07")
        self.assertAlmostEqual(avance, 72000 / 187000)

    def test_p4_sin_posicion_conocida_empieza_en_cero(self):
        _titulo, detalle, avance = banda_musica.textos(_estado(), None)
        self.assertEqual(detalle, "Ana, 0:00 de 3:07")
        self.assertEqual(avance, 0.0)

    def test_p4_el_avance_queda_entre_cero_y_uno(self):
        self.assertEqual(
            banda_musica.textos(_estado(), -5000)[2], 0.0)
        self.assertEqual(
            banda_musica.textos(_estado(), 999000)[2], 1.0)


class AdaptadorTiempo:
    def __init__(self):
        self.tiempo = None

    def tiempo_ms(self):
        return self.tiempo


class TestTiempoMusica(unittest.TestCase):
    """La posición del tema se pide por el transporte y por la cola."""

    def test_transporte_publica_el_tiempo_del_adaptador(self):
        adaptador = AdaptadorTiempo()
        coordinador = Coordinador(adaptador)
        self.assertIsNone(coordinador.tiempo_ms())
        adaptador.tiempo = 1234
        self.assertEqual(coordinador.tiempo_ms(), 1234)

    def test_cola_sin_motor_devuelve_none(self):
        class Cola(ColaMusica):
            _coordinador = None

        self.assertIsNone(Cola().tiempo_ms())

    def test_cola_con_motor_da_el_tiempo_del_coordinador(self):
        class Cola(ColaMusica):
            _coordinador = AdaptadorTiempo()

        Cola._coordinador.tiempo = 72000
        self.assertEqual(Cola().tiempo_ms(), 72000)


class ControlBanda:
    def __init__(self, estado=None, tiempo=0, aleatorio=False, repetir="no",
                 volumen=50, silenciada=False):
        self.estado_actual = estado
        self.tiempo = tiempo
        self.llamadas = []
        self.al_pulsar = None
        self._config = {
            "musica_aleatorio": bool(aleatorio),
            "musica_repetir": repetir,
            "musica_volumen": volumen,
        }
        self.silenciado = bool(silenciada)
        self.teclas = {}
        self.volumenes = []

    def estado(self):
        return self.estado_actual

    def tiempo_ms(self):
        return self.tiempo

    def silenciada(self):
        return self.silenciado

    def texto_atajo(self, accion):
        return self.teclas.get(accion, "")

    def _pulsar(self, accion):
        self.llamadas.append(accion)
        if self.al_pulsar is not None:
            self.al_pulsar(self)

    def alternar_aleatorio(self):
        self._config["musica_aleatorio"] = not self._config["musica_aleatorio"]
        self._pulsar("alternar_aleatorio")

    def ciclar_repetir(self):
        siguiente = {"no": "todo", "todo": "tema", "tema": "no"}
        self._config["musica_repetir"] = siguiente[
            self._config["musica_repetir"]]
        self._pulsar("ciclar_repetir")

    def anterior(self):
        self._pulsar("anterior")

    def reproducir_o_pausar(self):
        self._pulsar("reproducir_o_pausar")

    def siguiente(self):
        self._pulsar("siguiente")

    def fijar_volumen(self, valor):
        self.volumenes.append(valor)
        self._config["musica_volumen"] = valor


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestBandaMusicaReal(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, estado=None, tiempo=0, mostrar=False, control=None):
        control = control or ControlBanda(estado, tiempo)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = BandaMusica(marco, control)
        self.addCleanup(destruir, panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(panel, 0, wx.EXPAND)
        marco.SetSizer(caja)
        marco.SetClientSize((860, 88))
        marco.Layout()
        if mostrar:
            marco.Show()
            wx.Yield()
        return marco, panel, control

    def _pulsar(self, boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)

    def _capturar(self, boton):
        ancho, alto = boton.GetSize()
        bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
        dc = wx.MemoryDC(bitmap)
        dc.SetBackground(wx.Brush(
            boton.GetParent().GetBackgroundColour()))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        with mock.patch.object(
                wx, "GetMousePosition", return_value=wx.Point(-10000, -10000)):
            boton._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return bytes(bitmap.ConvertToImage().GetData())

    def test_p1_los_cinco_mandos_y_el_volumen_en_su_sitio(self):
        marco, banda, _control = self._crear(_estado())
        self.assertEqual(banda.GetName(), "BandaMusica")
        self.assertEqual(banda._icono_nombre, "music-notes")
        self.assertGreaterEqual(banda.GetMinSize().height, banda.FromDIP(88))
        marco.Layout()
        botones = (banda.btn_aleatorio, banda.btn_anterior,
                   banda.btn_reproducir, banda.btn_siguiente,
                   banda.btn_repetir)
        anchos = (36, 40, 48, 40, 36)
        for boton, ancho in zip(botones, anchos):
            self.assertEqual(boton.GetSize().width, banda.FromDIP(ancho))
            self.assertEqual(boton.GetSize().height, banda.FromDIP(ancho))
            centro = boton.GetPosition().y + boton.GetSize().height // 2
            self.assertAlmostEqual(
                centro, banda.GetClientSize().height // 2, delta=1)
        for izquierda, derecha in zip(botones, botones[1:]):
            self.assertEqual(
                derecha.GetPosition().x
                - (izquierda.GetPosition().x + izquierda.GetSize().width),
                banda.FromDIP(8))
        self.assertEqual(
            banda.btn_aleatorio.GetPosition().x,
            banda.GetClientSize().width - banda.FromDIP(400))
        panel = banda.volumen
        self.assertEqual(panel.GetPosition().x,
                         banda.btn_repetir.GetPosition().x
                         + banda.btn_repetir.GetSize().width
                         + banda.FromDIP(16))
        self.assertEqual(panel.GetSize().width, banda.FromDIP(132))
        self.assertEqual(panel.GetSize().height, banda.FromDIP(30))
        self.assertEqual(
            panel.GetPosition().x + panel.GetSize().width,
            banda.GetClientSize().width - banda.FromDIP(20))
        self.assertEqual(panel.deslizador.GetSize().width, banda.FromDIP(104))
        self.assertEqual(panel.deslizador.GetSize().height, banda.FromDIP(30))

    def test_el_titulo_y_el_detalle_se_cortan_antes_del_primer_mando(self):
        estado = _estado(_tema(titulo="Título muy largo " * 10))
        _marco, banda, _control = self._crear(estado)
        banda.SetSize((860, 88))
        banda.ajustar_textos()
        for texto in (banda._titular, banda._detalle):
            self.assertLessEqual(
                texto.GetRect().GetRight(),
                banda.btn_aleatorio.GetPosition().x)

    def test_p2_los_cinco_mandos_llaman_al_control_y_tienen_su_nombre(self):
        _marco, banda, control = self._crear(_estado())
        esperados = (
            (banda.btn_aleatorio, "Orden aleatorio: desactivado",
             "alternar_aleatorio"),
            (banda.btn_anterior, "Canción anterior", "anterior"),
            (banda.btn_reproducir, "Reproducir o pausar",
             "reproducir_o_pausar"),
            (banda.btn_siguiente, "Siguiente canción", "siguiente"),
            (banda.btn_repetir, "Repetir: no", "ciclar_repetir"),
        )
        for boton, nombre, llamada in esperados:
            with self.subTest(nombre=nombre):
                self.assertEqual(boton.GetName(), nombre)
                self.assertEqual(boton.GetLabel(), nombre)
                self.assertEqual(boton.GetToolTipText(), nombre)
                self._pulsar(boton)
                self.assertIn(llamada, control.llamadas)
        self.assertEqual(
            control.llamadas,
            ["alternar_aleatorio", "anterior", "reproducir_o_pausar",
             "siguiente", "ciclar_repetir"])

    def test_p2_el_globo_lleva_el_nombre_y_la_tecla(self):
        _marco, banda, control = self._crear(_estado())
        control.teclas = {
            "musica_aleatorio": "Ctrl+Alt+A",
            "musica_anterior": "Ctrl+Alt+Flecha izquierda",
            "musica_play": "Ctrl+Alt+Espacio",
            "musica_siguiente": "Ctrl+Alt+Flecha derecha",
            "musica_repetir": "Ctrl+Alt+R",
        }
        banda.refrescar()
        self.assertEqual(
            [b.GetToolTipText() for b in (
                banda.btn_aleatorio, banda.btn_anterior,
                banda.btn_reproducir, banda.btn_siguiente,
                banda.btn_repetir)],
            ["Orden aleatorio: desactivado (Ctrl+Alt+A)",
             "Canción anterior (Ctrl+Alt+Flecha izquierda)",
             "Reproducir o pausar (Ctrl+Alt+Espacio)",
             "Siguiente canción (Ctrl+Alt+Flecha derecha)",
             "Repetir: no (Ctrl+Alt+R)"])

    def test_p3_la_banda_refleja_el_estado_sin_reabrir(self):
        control = ControlBanda(_estado(), aleatorio=False, repetir="no")
        _marco, banda, _control = self._crear(control=control)
        control._config["musica_aleatorio"] = True
        control._config["musica_repetir"] = "tema"
        banda.refrescar()
        self.assertTrue(banda.btn_aleatorio.encendido)
        self.assertEqual(banda.btn_aleatorio.GetName(),
                         "Orden aleatorio: activado")
        self.assertTrue(banda.btn_repetir.encendido)
        self.assertEqual(banda.btn_repetir.simbolo, "repeat-once")
        self.assertEqual(banda.btn_repetir.GetName(),
                         "Repetir: esta canción")
        control._config["musica_repetir"] = "todo"
        banda.refrescar()
        self.assertEqual(banda.btn_repetir.simbolo, "repeat")
        self.assertEqual(banda.btn_repetir.GetName(),
                         "Repetir: toda la cola")
        control._config["musica_aleatorio"] = False
        control._config["musica_repetir"] = "no"
        banda.refrescar()
        self.assertFalse(banda.btn_aleatorio.encendido)
        self.assertEqual(banda.btn_aleatorio.GetName(),
                         "Orden aleatorio: desactivado")
        self.assertFalse(banda.btn_repetir.encendido)
        self.assertEqual(banda.btn_repetir.GetName(), "Repetir: no")

    def test_p3_el_boton_cambia_lo_mismo_y_su_nombre_no_se_anuncia(self):
        _marco, banda, control = self._crear(_estado())
        self._pulsar(banda.btn_aleatorio)
        self.assertTrue(control._config["musica_aleatorio"])
        self.assertEqual(control.llamadas, ["alternar_aleatorio"])
        banda.refrescar()
        self.assertEqual(banda.btn_aleatorio.GetName(),
                         "Orden aleatorio: activado")
        self._pulsar(banda.btn_repetir)
        self.assertEqual(control._config["musica_repetir"], "todo")
        self.assertEqual(control.llamadas,
                         ["alternar_aleatorio", "ciclar_repetir"])

    def _imagen_boton(self, boton):
        ancho, alto = boton.GetSize()
        bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
        dc = wx.MemoryDC(bitmap)
        dc.SetBackground(wx.Brush(tema._T.rail))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        with mock.patch.object(
                wx, "GetMousePosition",
                return_value=wx.Point(-10000, -10000)):
            boton._pintar_skin(dc, gc, wx.Size(max(1, ancho),
                                               max(1, alto)))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return bitmap.ConvertToImage()

    @staticmethod
    def _pixel(imagen, x, y):
        return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                imagen.GetBlue(x, y))

    @staticmethod
    def _colores(imagen):
        return {TestBandaMusicaReal._pixel(imagen, x, y)
                for y in range(imagen.GetHeight())
                for x in range(imagen.GetWidth())}

    def test_p3_apagado_rail_dim_y_encendido_color_y_punto_sin_relleno(self):
        control = ControlBanda(_estado(), aleatorio=False)
        _marco, banda, _control = self._crear(control=control)
        apagado = self._imagen_boton(banda.btn_aleatorio)
        dim = (tema._T.rail_dim.Red(), tema._T.rail_dim.Green(),
               tema._T.rail_dim.Blue())
        vivo = (0x5C, 0xCF, 0xC0)
        self.assertIn(dim, self._colores(apagado))
        self.assertNotIn(vivo, self._colores(apagado))
        self.assertEqual(self._pixel(apagado, 1, 1),
                         (tema._T.rail.Red(), tema._T.rail.Green(),
                          tema._T.rail.Blue()))
        control._config["musica_aleatorio"] = True
        banda.refrescar()
        encendido = self._imagen_boton(banda.btn_aleatorio)
        self.assertIn(vivo, self._colores(encendido))
        boton = banda.btn_aleatorio
        centro = (boton.GetSize().width // 2,
                  boton.GetSize().height - boton.FromDIP(3)
                  - boton.FromDIP(2))
        self.assertEqual(self._pixel(encendido, *centro), vivo)
        self.assertEqual(self._pixel(encendido, 1, 1),
                         (tema._T.rail.Red(), tema._T.rail.Green(),
                          tema._T.rail.Blue()))

    def test_p3_repetir_una_cancion_usa_el_icono_con_el_1(self):
        control = ControlBanda(_estado(), repetir="tema")
        _marco, banda, _control = self._crear(control=control)
        self.assertEqual(banda.btn_repetir.simbolo, "repeat-once")
        self.assertTrue(banda.btn_repetir.encendido)
        self.assertEqual(banda.btn_repetir.GetName(),
                         "Repetir: esta canción")
        con_uno = bytes(self._imagen_boton(banda.btn_repetir).GetData())
        control._config["musica_repetir"] = "todo"
        banda.refrescar()
        sin_uno = bytes(self._imagen_boton(banda.btn_repetir).GetData())
        self.assertNotEqual(con_uno, sin_uno)

    def test_p4_el_deslizador_fija_el_volumen_sin_avisar(self):
        control = ControlBanda(_estado(), volumen=40)
        _marco, banda, _control = self._crear(control=control)
        self.assertEqual(banda.volumen.deslizador.GetName(),
                         "Volumen de la música")
        self.assertEqual(banda.volumen.deslizador.GetLineSize(), 5)
        self.assertEqual(banda.volumen.deslizador.GetValue(), 40)
        banda.volumen.deslizador.SetValue(75)
        evento = wx.CommandEvent(
            wx.EVT_SLIDER.typeId, banda.volumen.deslizador.GetId())
        evento.SetEventObject(banda.volumen.deslizador)
        banda.volumen.deslizador.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(control.volumenes, [75])
        self.assertEqual(control._config["musica_volumen"], 75)
        self.assertEqual(control.llamadas, [])

    def test_p4_la_banda_refleja_el_volumen_y_el_silencio(self):
        control = ControlBanda(_estado(), volumen=40, silenciada=True)
        _marco, banda, _control = self._crear(control=control)
        self.assertEqual(banda.volumen.deslizador.GetValue(), 40)
        self.assertEqual(banda.volumen.simbolo, "speaker-slash")
        self.assertFalse(hasattr(banda.volumen, "SetFocus") and
                         banda.volumen.AcceptsFocus())
        control._config["musica_volumen"] = 65
        control.silenciado = False
        banda.refrescar()
        self.assertEqual(banda.volumen.deslizador.GetValue(), 65)
        self.assertEqual(banda.volumen.simbolo, "speaker-high")

    def test_p3_la_rama_solo_se_dibuja_si_el_titulo_tiene_280(self):
        _marco, banda, _control = self._crear(_estado())
        self.assertFalse(banda._debe_dibujar_rama(banda.FromDIP(860)))
        self.assertTrue(banda._debe_dibujar_rama(banda.FromDIP(960)))
        ancho = banda.FromDIP(960) - banda.FromDIP(80) - banda._reserva_derecha()
        self.assertGreaterEqual(ancho, banda.FromDIP(280))
        banda.SetSize((banda.FromDIP(860), banda.FromDIP(88)))
        banda.ajustar_textos()
        ancho = banda.GetClientSize().width - banda.FromDIP(80) - banda._reserva_derecha()
        self.assertGreaterEqual(ancho, banda.FromDIP(200))

    def test_p2_el_nombre_del_medio_no_cambia_con_el_estado(self):
        _marco, banda, control = self._crear(_estado())
        nombre = banda.btn_reproducir.GetName()
        for estado in (_estado(pausado=True), _estado(terminado=True),
                       None):
            control.estado_actual = estado
            banda.refrescar()
            self.assertEqual(banda.btn_reproducir.GetName(), nombre)
            self.assertEqual(banda.btn_reproducir.GetName(),
                             "Reproducir o pausar")

    def test_p3_el_del_medio_muestra_pausa_si_suena_y_reproducir_si_no(
            self):
        _marco, banda, control = self._crear(_estado())
        self.assertEqual(banda.btn_reproducir.simbolo, "pause")
        imagen_pausa = self._capturar(banda.btn_reproducir)
        control.estado_actual = _estado(pausado=True)
        banda.refrescar()
        self.assertEqual(banda.btn_reproducir.simbolo, "play")
        imagen_play = self._capturar(banda.btn_reproducir)
        self.assertNotEqual(imagen_pausa, imagen_play)
        control.estado_actual = _estado(terminado=True)
        banda.refrescar()
        self.assertEqual(banda.btn_reproducir.simbolo, "play")
        control.estado_actual = None
        banda.refrescar()
        self.assertEqual(banda.btn_reproducir.simbolo, "play")

    def test_p4_el_reloj_corre_solo_si_suena_y_la_ventana_esta_a_la_vista(
            self):
        marco, banda, control = self._crear(_estado(), mostrar=False)
        self.assertFalse(banda._timer.IsRunning())
        marco.Show()
        wx.Yield()
        self.assertTrue(banda._timer.IsRunning())
        control.tiempo = 72000
        banda._al_tiempo(None)
        self.assertIn("1:12", banda._detalle.GetName())
        control.estado_actual = _estado(pausado=True)
        banda.refrescar()
        self.assertFalse(banda._timer.IsRunning())
        control.estado_actual = _estado()
        banda.refrescar()
        self.assertTrue(banda._timer.IsRunning())
        marco.Hide()
        wx.Yield()
        self.assertFalse(banda._timer.IsRunning())
        marco.Show()
        wx.Yield()
        self.assertTrue(banda._timer.IsRunning())
        banda.detener()
        self.assertFalse(banda._timer.IsRunning())

    def test_p4_el_reloj_se_detiene_al_cerrar(self):
        marco, banda, _control = self._crear(_estado(), mostrar=True)
        self.assertTrue(banda._timer.IsRunning())
        banda.Destroy()
        wx.SafeYield()
        self.assertFalse(banda._timer.IsRunning())

    def test_p2_el_foco_se_queda_en_el_mando_al_cambiar_la_cancion(self):
        marco, banda, control = self._crear(
            _estado(_tema(titulo="Primera")), mostrar=True)

        def cambiar(c):
            c.estado_actual = _estado(_tema(titulo="Segunda"))
            banda.refrescar()

        control.al_pulsar = cambiar
        banda.btn_siguiente.SetFocus()
        self.assertIs(wx.Window.FindFocus(), banda.btn_siguiente)
        self._pulsar(banda.btn_siguiente)
        self.assertEqual(banda._titular.GetName(), "Segunda")
        self.assertIs(wx.Window.FindFocus(), banda.btn_siguiente)

    def _dialogo_con_banda(self):
        dialogo = wx.Dialog(None)
        self.addCleanup(destruir, dialogo)
        antes = wx.Button(dialogo, label="antes", name="antes")
        banda = BandaMusica(dialogo, ControlBanda(_estado(), 0))
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(antes, 0)
        caja.Add(banda, 0, wx.EXPAND)
        dialogo.SetSizer(caja)
        dialogo.SetClientSize((860, 160))
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        return dialogo, antes, banda

    def test_p2_una_parada_de_tab_para_los_cinco_y_otra_para_el_volumen(
            self):
        # En un wx.Frame, `Navigate` no mueve el foco: hace falta un diálogo.
        _dialogo, antes, banda = self._dialogo_con_banda()
        antes.SetFocus()
        wx.Yield()
        paradas = []
        for _vez in range(3):
            wx.Window.FindFocus().Navigate(wx.NavigationKeyEvent.IsForward)
            wx.Yield()
            paradas.append(wx.Window.FindFocus())
        self.assertEqual(paradas, [
            banda.btn_reproducir, banda.volumen.deslizador, antes])

    def test_p2_las_flechas_cambian_de_boton_y_el_tab_vuelve_al_usado(self):
        _dialogo, antes, banda = self._dialogo_con_banda()
        banda.btn_reproducir.SetFocus()
        wx.Yield()
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(wx.WXK_RIGHT)
        banda.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), banda.btn_siguiente)
        antes.SetFocus()
        wx.Yield()
        wx.Window.FindFocus().Navigate(wx.NavigationKeyEvent.IsForward)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), banda.btn_siguiente)
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(wx.WXK_LEFT)
        banda.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), banda.btn_reproducir)
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(wx.WXK_HOME)
        banda.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), banda.btn_aleatorio)

    def test_con_alto_contraste_los_mandos_son_botones_nativos_con_texto(
            self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            marco, banda, _control = self._crear(_estado())
            marco.Layout()
            for boton, texto in (
                    (banda.btn_aleatorio, "Orden aleatorio"),
                    (banda.btn_anterior, "Canción anterior"),
                    (banda.btn_reproducir, "Reproducir o pausar"),
                    (banda.btn_siguiente, "Siguiente canción"),
                    (banda.btn_repetir, "Repetir")):
                self.assertFalse(hasattr(boton, "_pintar_skin"))
                self.assertEqual(boton.GetLabel(), texto)
                self.assertGreaterEqual(
                    boton.GetSize().width, boton.GetBestSize().width)
                rect = boton.GetRect()
                self.assertTrue(banda.GetClientRect().Contains(rect))
            self.assertFalse(hasattr(
                banda.volumen.deslizador, "_pintar_skin"))
            self.assertFalse(hasattr(banda.volumen, "_pintar_skin"))
            self.assertEqual(
                banda.volumen.deslizador.GetName(), "Volumen de la música")
            rects = [boton.GetRect() for boton in banda._botones()]
            rects.append(banda.volumen.GetRect())
            for i, uno in enumerate(rects):
                for otro in rects[i + 1:]:
                    self.assertFalse(uno.Intersects(otro), (uno, otro))
            titulo = banda.GetClientSize().width - banda.FromDIP(80)
            titulo -= banda._reserva_derecha()
            self.assertGreaterEqual(titulo, banda.FromDIP(200))


if __name__ == "__main__":
    unittest.main()
