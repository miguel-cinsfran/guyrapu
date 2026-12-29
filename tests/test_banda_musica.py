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
    def __init__(self, estado=None, tiempo=0):
        self.estado_actual = estado
        self.tiempo = tiempo
        self.llamadas = []
        self.al_pulsar = None

    def estado(self):
        return self.estado_actual

    def tiempo_ms(self):
        return self.tiempo

    def _pulsar(self, accion):
        self.llamadas.append(accion)
        if self.al_pulsar is not None:
            self.al_pulsar(self)

    def anterior(self):
        self._pulsar("anterior")

    def reproducir_o_pausar(self):
        self._pulsar("reproducir_o_pausar")

    def siguiente(self):
        self._pulsar("siguiente")


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestBandaMusicaReal(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, estado=None, tiempo=0, mostrar=False):
        control = ControlBanda(estado, tiempo)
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

    def test_alto_y_los_tres_mandos_en_su_sitio(self):
        marco, banda, _control = self._crear(_estado())
        self.assertEqual(banda.GetName(), "BandaMusica")
        self.assertEqual(banda._icono_nombre, "music-notes")
        self.assertGreaterEqual(banda.GetMinSize().height, banda.FromDIP(88))
        marco.Layout()
        botones = (banda.btn_anterior, banda.btn_reproducir,
                   banda.btn_siguiente)
        anchos = (40, 48, 40)
        for boton, ancho in zip(botones, anchos):
            self.assertEqual(boton.GetSize().width, banda.FromDIP(ancho))
            self.assertEqual(boton.GetSize().height, banda.FromDIP(ancho))
            centro = boton.GetPosition().y + boton.GetSize().height // 2
            self.assertAlmostEqual(
                centro, banda.GetClientSize().height // 2, delta=1)
        self.assertEqual(
            banda.btn_reproducir.GetPosition().x
            - (banda.btn_anterior.GetPosition().x
               + banda.btn_anterior.GetSize().width), banda.FromDIP(8))
        self.assertEqual(
            banda.btn_siguiente.GetPosition().x
            - (banda.btn_reproducir.GetPosition().x
               + banda.btn_reproducir.GetSize().width), banda.FromDIP(8))
        self.assertEqual(
            banda.btn_siguiente.GetPosition().x
            + banda.btn_siguiente.GetSize().width,
            banda.GetClientSize().width - banda.FromDIP(190))

    def test_el_titulo_y_el_detalle_se_cortan_antes_del_primer_mando(self):
        estado = _estado(_tema(titulo="Título muy largo " * 10))
        _marco, banda, _control = self._crear(estado)
        banda.SetSize((860, 88))
        banda._ajustar_textos()
        for texto in (banda._titular, banda._detalle):
            self.assertLessEqual(
                texto.GetRect().GetRight(),
                banda.btn_anterior.GetPosition().x)

    def test_p2_los_tres_mandos_llaman_al_control_y_tienen_su_nombre(self):
        _marco, banda, control = self._crear(_estado())
        esperados = (
            (banda.btn_anterior, "Canción anterior", "anterior"),
            (banda.btn_reproducir, "Reproducir o pausar",
             "reproducir_o_pausar"),
            (banda.btn_siguiente, "Siguiente canción", "siguiente"),
        )
        for boton, nombre, llamada in esperados:
            with self.subTest(nombre=nombre):
                self.assertEqual(boton.GetName(), nombre)
                self.assertEqual(boton.GetLabel(), nombre)
                self.assertEqual(boton.GetToolTipText(), nombre)
                self._pulsar(boton)
                self.assertIn(llamada, control.llamadas)
        self.assertEqual(
            [llamada for llamada in control.llamadas],
            ["anterior", "reproducir_o_pausar", "siguiente"])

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
        timers = [valor for valor in vars(banda).values()
                  if isinstance(valor, wx.Timer)]
        self.assertEqual(len(timers), 1)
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
        evento = mock.Mock()
        banda._al_destruir(evento)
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

    def test_con_tab_se_llega_a_los_tres_mandos_y_no_a_la_banda(self):
        # En un wx.Frame, `Navigate` no mueve el foco: hace falta un diálogo.
        dialogo = wx.Dialog(None)
        self.addCleanup(destruir, dialogo)
        antes = wx.Button(dialogo, label="antes")
        banda = BandaMusica(dialogo, ControlBanda(_estado(), 0))
        dialogo.Show()
        antes.SetFocus()
        paradas = []
        for _vez in range(4):
            wx.Window.FindFocus().Navigate(wx.NavigationKeyEvent.IsForward)
            paradas.append(wx.Window.FindFocus())
        self.assertEqual(paradas, [
            banda.btn_anterior, banda.btn_reproducir, banda.btn_siguiente,
            antes])

    def test_con_alto_contraste_los_mandos_son_botones_nativos_con_texto(
            self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            marco, banda, _control = self._crear(_estado())
            marco.Layout()
            for boton, texto in (
                    (banda.btn_anterior, "Canción anterior"),
                    (banda.btn_reproducir, "Reproducir o pausar"),
                    (banda.btn_siguiente, "Siguiente canción")):
                self.assertFalse(hasattr(boton, "_pintar_skin"))
                self.assertEqual(boton.GetLabel(), texto)
                self.assertGreaterEqual(
                    boton.GetSize().width, boton.GetBestSize().width)


if __name__ == "__main__":
    unittest.main()
