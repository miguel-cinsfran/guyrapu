# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Avisos visibles: cableado de anunciar, foco, ratón, errores y preferencia.

Abre ventanas de wx. Se corre en la PC sin dueño.
"""

import queue
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import avisos_pantalla, config
from guyrapu.player import reproductor
from guyrapu.ui import (
    accesibilidad, aviso_visible, gui, gui_aplicar_preferencias,
    gui_regiones, recientes_inicio, tema)
from guyrapu.ui.skin import movimiento
from guyrapu.voice import sound_player
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir)


def _esperar(condicion, plazo=3.0):
    inicio = time.monotonic()
    while not condicion():
        if time.monotonic() - inicio >= plazo:
            return False
        wx.Yield()
        time.sleep(0.01)
    return True


def _correr_bucle(app, ms):
    """Los temporizadores de wx solo laten dentro de un bucle de eventos."""
    wx.CallLater(ms, app.ExitMainLoop)
    app.MainLoop()


def _avisos_de(ventana):
    return [hijo for hijo in ventana.GetChildren()
            if isinstance(hijo, aviso_visible.AvisoVisible)]


def _sin_vista(llamada):
    if "a_la_vista" in llamada.kwargs:
        return llamada.kwargs["a_la_vista"] is False
    return len(llamada.args) >= 3 and llamada.args[2] is False


class BaseAviso(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.ruta = Path(self.temporal.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        for objeto, nombre in (
                (recientes_inicio, "entradas_recientes"),
                (reproductor, "disponible")):
            parche = mock.patch.object(
                objeto, nombre,
                return_value=[] if nombre == "entradas_recientes" else True)
            parche.start()
            self.addCleanup(parche.stop)
        parche = mock.patch.object(gui.diagnostico, "crear_hilo")
        parche.start()
        self.addCleanup(parche.stop)
        parche = mock.patch.object(
            gui.VentanaPrincipal, "RegisterHotKey", return_value=True)
        parche.start()
        self.addCleanup(parche.stop)
        self.lector_anterior = accesibilidad._lector
        self.addCleanup(setattr, accesibilidad, "_lector", self.lector_anterior)
        self.addCleanup(aviso_visible.ocultar_todo)
        aviso_visible.ocultar_todo()

    def _ventana(self, **extra):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "avisos_pantalla": True,
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "tamanio_fuente_chat": 12,
        }
        configuracion.update(extra)
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100,
            esta_pausado=lambda: False)
        frame = gui.VentanaPrincipal(
            None, configuracion, queue.Queue(), stats, worker,
            threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame


class TestMostrarSinLector(BaseAviso):

    def test_p1_sin_lector_deja_aviso_visible_y_conserva_el_foco(self):
        frame = self._ventana()
        frame.txt_url.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), frame.txt_url)
        accesibilidad._lector = None
        accesibilidad.anunciar("Perfil guardado")
        self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
        aviso = _avisos_de(frame)[0]
        self.assertEqual(aviso._texto, "Perfil guardado")
        self.assertTrue(aviso.IsShown())
        self.assertIs(wx.Window.FindFocus(), frame.txt_url)

    def test_p2_con_lector_habla_y_braille_una_vez_y_muestra_sin_foco(self):
        class LectorFalso:
            def __init__(self):
                self.hablado = []
                self.interrupciones = []
                self.brailleado = []

            def speak(self, texto, interrupt=None):
                self.hablado.append(texto)
                self.interrupciones.append(interrupt)

            def braille(self, texto):
                self.brailleado.append(texto)

        lector = LectorFalso()
        frame = self._ventana()
        frame.txt_url.SetFocus()
        wx.Yield()
        accesibilidad._lector = lector
        accesibilidad.anunciar("Conéctate primero")
        self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
        aviso = _avisos_de(frame)[0]
        self.assertEqual(aviso._texto, "Conéctate primero")
        self.assertEqual(lector.hablado, ["Conéctate primero"])
        self.assertEqual(lector.interrupciones, [True])
        self.assertEqual(lector.brailleado, ["Conéctate primero"])
        self.assertEqual(aviso.GetName(), "")
        self.assertEqual(list(aviso.GetChildren()), [])
        self.assertFalse(aviso.AcceptsFocus())
        self.assertFalse(aviso.AcceptsFocusFromKeyboard())
        self.assertFalse(aviso.AcceptsFocusRecursively())
        self.assertIs(wx.Window.FindFocus(), frame.txt_url)

    def test_p3_el_clic_cierra_el_aviso(self):
        frame = self._ventana()
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad._lector = None
            accesibilidad.anunciar("Cierra con clic")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            aviso = _avisos_de(frame)[0]
            controlador = next(c for c in aviso_visible._CONTROLES
                               if c._ventana is frame)
            entrar = wx.MouseEvent(wx.wxEVT_ENTER_WINDOW)
            entrar.SetEventObject(aviso)
            aviso.GetEventHandler().ProcessEvent(entrar)
            self.assertTrue(
                controlador._bandeja.avisos(time.monotonic())[0].pausado)
            salir = wx.MouseEvent(wx.wxEVT_LEAVE_WINDOW)
            salir.SetEventObject(aviso)
            aviso.GetEventHandler().ProcessEvent(salir)
            self.assertFalse(
                controlador._bandeja.avisos(time.monotonic())[0].pausado)
            evento = wx.MouseEvent(wx.wxEVT_LEFT_DOWN)
            evento.SetEventObject(aviso)
            aviso.GetEventHandler().ProcessEvent(evento)
            self.assertTrue(_esperar(lambda: not _avisos_de(frame)))

    def test_p4_hasta_tres_el_mas_nuevo_abajo_y_renovar_no_duplica(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            for texto in ("uno", "dos", "tres", "cuatro"):
                accesibilidad.anunciar(texto)
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 3))
            avisos = sorted(_avisos_de(frame),
                            key=lambda panel: panel.GetPosition().y)
            self.assertEqual([a._texto for a in avisos],
                             ["dos", "tres", "cuatro"])
            antes = list(avisos)
            accesibilidad.anunciar("cuatro")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 3))
            despues = sorted(_avisos_de(frame),
                             key=lambda panel: panel.GetPosition().y)
            self.assertEqual([a.GetId() for a in despues],
                             [a.GetId() for a in antes])

    def test_p5_error_lleva_rojo_de_barra_e_icono(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Falló la conexión", error=True)
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            aviso = _avisos_de(frame)[0]
        self.assertTrue(aviso._error)
        self.assertGreater(aviso._ancho_icono, 0)
        self.assertEqual(aviso._colores()[3], wx.Colour(255, 143, 133))
        ancho, alto = aviso.GetSize()
        mapa = wx.Bitmap(ancho, alto, 24)
        memoria = wx.MemoryDC(mapa)
        memoria.SetBackground(wx.Brush(aviso.GetBackgroundColour()))
        memoria.Clear()
        gc = wx.GraphicsContext.Create(memoria)
        try:
            aviso._pintar(memoria, gc, wx.Size(ancho, alto))
        finally:
            del gc
            memoria.SelectObject(wx.NullBitmap)
        imagen = mapa.ConvertToImage()
        x_barra = aviso.FromDIP(2)
        pixel = (imagen.GetRed(x_barra, alto // 2),
                 imagen.GetGreen(x_barra, alto // 2),
                 imagen.GetBlue(x_barra, alto // 2))
        for canal, esperado in zip(pixel, (255, 143, 133)):
            self.assertLessEqual(abs(canal - esperado), 4)
        lado = aviso.FromDIP(18)
        ix = aviso.FromDIP(16)
        iy = (alto - lado) // 2
        colores_icono = {
            (imagen.GetRed(x, y), imagen.GetGreen(x, y), imagen.GetBlue(x, y))
            for x in range(ix, min(ancho, ix + lado))
            for y in range(iy, min(alto, iy + lado))}
        self.assertTrue(any(rojo > 180 and verde < 180
                            for rojo, verde, _azul in colores_icono))

    def test_p5_anunciar_con_sonido_marca_error_solo_si_el_sonido_lo_es(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(sound_player, "reproducir"), \
                mock.patch.object(movimiento, "activo", return_value=False):
            with mock.patch.object(
                    accesibilidad.wx, "CallAfter",
                    side_effect=lambda fn, *a, **k: fn(*a, **k)):
                accesibilidad.anunciar_con_sonido("Se cortó", "error")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            self.assertTrue(_avisos_de(frame)[0]._error)
            aviso_visible.ocultar_todo()
            with mock.patch.object(
                    accesibilidad.wx, "CallAfter",
                    side_effect=lambda fn, *a, **k: fn(*a, **k)):
                accesibilidad.anunciar_con_sonido("Listo", "listo")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            self.assertFalse(_avisos_de(frame)[0]._error)


class TestFocoYModal(BaseAviso):

    def test_modal_conserva_foco_y_muestra_en_la_ventana_del_cuadro(self):
        frame = self._ventana()
        dialogo = wx.Dialog(frame, title="Prueba")
        self.addCleanup(destruir, dialogo)
        boton = wx.Button(dialogo, label="Aceptar", name="Aceptar")
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(boton, 0)
        dialogo.SetSizer(sizer)
        dialogo.Fit()
        boton.SetDefault()
        capturado = {}

        def revisar():
            try:
                boton.SetFocus()
                wx.Yield()
                capturado["antes"] = wx.Window.FindFocus()
                accesibilidad._lector = None
                with mock.patch.object(movimiento, "activo", return_value=False):
                    accesibilidad.anunciar("Aviso dentro del modal")
                wx.Yield()
                capturado["despues"] = wx.Window.FindFocus()
                capturado["avisos"] = [a._texto for a in _avisos_de(dialogo)]
            finally:
                dialogo.EndModal(wx.ID_OK)

        wx.CallAfter(revisar)
        dialogo.ShowModal()
        self.assertEqual(capturado.get("antes"), boton)
        self.assertEqual(capturado.get("despues"), boton)
        self.assertEqual(capturado.get("avisos"),
                         ["Aviso dentro del modal"])

    def test_cerrar_la_ventana_con_aviso_a_la_vista_limpia_el_control(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Aviso antes de cerrar")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            controladores = [c for c in aviso_visible._CONTROLES
                             if c._ventana is frame]
            self.assertEqual(len(controladores), 1)
            controlador = controladores[0]
        destruir(frame)
        self.assertNotIn(controlador, aviso_visible._CONTROLES)
        self.assertFalse(controlador._reloj_animacion.IsRunning())
        self.assertIsNone(controlador._reloj_vencimiento)

    def test_un_evento_tardio_con_la_ventana_destruida_no_falla(self):
        ventana = wx.Dialog(None)
        controlador = aviso_visible._Controlador(ventana)
        ventana.Unbind(wx.EVT_WINDOW_DESTROY)
        destruir(ventana)
        self.assertFalse(ventana)
        controlador._al_cambio(wx.ActivateEvent())
        controlador._al_tamano(wx.SizeEvent(wx.Size(10, 10)))
        controlador._al_vencer()
        self.assertEqual(controlador._paneles, {})

    def test_hilo_primero_sin_consultar_ventanas(self):
        with mock.patch.object(aviso_visible.wx, "IsMainThread",
                               return_value=False), \
                mock.patch.object(aviso_visible, "ventana_en_uso") as ventana, \
                mock.patch.object(aviso_visible.wx, "CallAfter") as diferir:
            aviso_visible.mostrar("Hola")
        diferir.assert_called_once_with(
            aviso_visible.mostrar, "Hola", False)
        ventana.assert_not_called()
        with mock.patch.object(accesibilidad, "_lector", None), \
                mock.patch.object(accesibilidad.wx, "IsMainThread",
                                  return_value=False), \
                mock.patch.object(accesibilidad, "_mostrar_aviso") as aviso, \
                mock.patch.object(accesibilidad.wx, "CallAfter") as diferir, \
                mock.patch.object(accesibilidad.logger, "info"):
            accesibilidad.anunciar("Hola")
        diferir.assert_called_once_with(aviso, "Hola", False)
        aviso.assert_not_called()

    def test_en_la_principal_centra_en_el_contenido(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Centrado en el contenido")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            aviso = _avisos_de(frame)[0]
        columna = frame._riel.ancho_visible()
        self.assertTrue(frame._riel.contenedor.IsShown())
        ancho = frame.GetClientSize().width
        centro_aviso = aviso.GetPosition().x + aviso.GetSize().width / 2
        centro_contenido = columna + (ancho - columna) / 2
        self.assertAlmostEqual(centro_aviso, centro_contenido, delta=1)
        self.assertGreaterEqual(aviso.GetPosition().x, columna)

    def test_reloj_quieto_un_disparo_y_se_apaga_con_el_mouse_y_el_fondo(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False), \
                mock.patch.object(aviso_visible, "modo_de_ventana",
                                  return_value=avisos_pantalla.ACTIVO):
            aviso_visible.mostrar("Quieto")
            controlador = next(c for c in aviso_visible._CONTROLES
                               if c._ventana is frame)
            self.assertFalse(controlador._reloj_animacion.IsRunning())
            self.assertIsNotNone(controlador._reloj_vencimiento)
            self.assertTrue(controlador._reloj_vencimiento.IsRunning())
            with mock.patch.object(controlador, "_reubicar") as reubicar:
                aviso_visible.mostrar("Quieto")
            reubicar.assert_not_called()
            aviso = _avisos_de(frame)[0]
            entrar = wx.MouseEvent(wx.wxEVT_ENTER_WINDOW)
            entrar.SetEventObject(aviso)
            aviso.GetEventHandler().ProcessEvent(entrar)
            self.assertIsNone(controlador._reloj_vencimiento)
            self.assertFalse(controlador._reloj_animacion.IsRunning())
            salir = wx.MouseEvent(wx.wxEVT_LEAVE_WINDOW)
            salir.SetEventObject(aviso)
            aviso.GetEventHandler().ProcessEvent(salir)
            self.assertIsNotNone(controlador._reloj_vencimiento)
            with mock.patch.object(aviso_visible, "modo_de_ventana",
                                   return_value=avisos_pantalla.FONDO):
                controlador._al_cambio(SimpleNamespace(Skip=lambda: None))
            self.assertIsNone(controlador._reloj_vencimiento)
            self.assertFalse(controlador._reloj_animacion.IsRunning())

    def test_reloj_de_animacion_y_minimizada(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=True), \
                mock.patch.object(aviso_visible, "modo_de_ventana",
                                  return_value=avisos_pantalla.ACTIVO):
            aviso_visible.mostrar("Entrando")
            controlador = next(c for c in aviso_visible._CONTROLES
                               if c._ventana is frame)
            self.assertTrue(controlador._reloj_animacion.IsRunning())
            self.assertIsNone(controlador._reloj_vencimiento)
            _correr_bucle(self.app, 400)
            self.assertFalse(controlador._reloj_animacion.IsRunning())
            self.assertIsNotNone(controlador._reloj_vencimiento)
            with mock.patch.object(aviso_visible, "modo_de_ventana",
                                   return_value=avisos_pantalla.MINIMIZADA):
                controlador._al_cambio(SimpleNamespace(Skip=lambda: None))
            self.assertFalse(controlador._reloj_animacion.IsRunning())
            self.assertIsNotNone(controlador._reloj_vencimiento)
            self.assertTrue(controlador._reloj_vencimiento.IsRunning())

    def test_borde_rail_dim_siempre_y_region_redondeada(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Con borde")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            aviso = _avisos_de(frame)[0]
        self.assertEqual(aviso._colores()[2], tema._T.rail_dim)
        import ctypes
        from ctypes import wintypes
        gdi32 = ctypes.windll.gdi32
        user32 = ctypes.windll.user32
        gdi32.CreateRectRgn.argtypes = [ctypes.c_int] * 4
        gdi32.CreateRectRgn.restype = wintypes.HRGN
        user32.GetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN]
        user32.GetWindowRgn.restype = ctypes.c_int
        gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
        gdi32.DeleteObject.restype = wintypes.BOOL
        region = gdi32.CreateRectRgn(0, 0, 1, 1)
        try:
            self.assertNotEqual(
                user32.GetWindowRgn(aviso.GetHandle(), region), 0)
        finally:
            gdi32.DeleteObject(region)

    def test_anunciar_con_aviso_a_la_vista_no_tarda_mas_de_2ms(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Aviso estable")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            inicio = time.perf_counter()
            for _ in range(100):
                accesibilidad.anunciar("Aviso estable")
            promedio = (time.perf_counter() - inicio) / 100
        self.assertLess(promedio, 0.002)


class TestNoMuestraLoVisible(BaseAviso):

    def test_p6_pestana_region_guy_chat_y_bandera_no_se_ven(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Visible normal")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            aviso_visible.ocultar_todo()
            frame._conectado = True
            frame._mostrar_zona(True)
            frame._set_conectado_ui(True)
            wx.Yield()
            frame._ir_pestana(1)
            frame.nb.SetSelection(0)
            wx.Yield()
            gui_regiones.ir_region(frame, gui_regiones.REG_SECCIONES)
            frame._riel.guy._anunciar("Guy se acomoda")
            frame.lb_chat.Append("Ana: hola")
            frame._recientes.leer(1)
            accesibilidad.anunciar("No visible a pedido", a_la_vista=False)
            wx.Yield()
            self.assertEqual(_avisos_de(frame), [])

    def test_p6_reproductor_marca_fuera_de_pantalla_posicion_y_volumen(self):
        panel = reproductor.ReproductorPanel.__new__(
            reproductor.ReproductorPanel)
        panel._video_id = "video-cargado"
        panel._url_flujo = ""
        panel._listo = True
        panel._player = None
        panel._vol = 40
        panel.sld_vol = mock.Mock()
        from guyrapu.core import anuncio_ajuste
        with mock.patch.object(anuncio_ajuste, "COMPARTIDO",
                               anuncio_ajuste.AnuncioAjuste()), \
                mock.patch.object(reproductor, "anunciar") as avisar:
            panel.ajustar_volumen(+1)
        self.assertTrue(_sin_vista(avisar.call_args))
        self.assertEqual(avisar.call_args.args[0],
                         "Volumen del reproductor: 41 por ciento")

        from guyrapu.player.estado_relevo import EstadoRelevo
        from guyrapu.player.tarea_cache_video import EstadoCacheVideo
        panel._cache_video = EstadoCacheVideo()
        panel._estado_relevo = EstadoRelevo()
        panel._estado_busqueda = None
        panel._topologia_actual = lambda: "vod"
        panel._estado_vlc_actual = lambda: "playing"
        panel._lectura_cruda = lambda: 0
        panel._duracion_actual = lambda: 600_000
        panel._fijar_tiempo = mock.Mock()
        panel._timer = mock.Mock()
        with mock.patch.object(reproductor, "anunciar") as avisar, \
                mock.patch.object(reproductor.wx, "CallLater"):
            panel._marcar_destino(300_000)
        self.assertTrue(_sin_vista(avisar.call_args))
        self.assertIn("Moviendo a", avisar.call_args.args[0])

        panel.sld_pos = mock.Mock()
        panel._es_directo_actual = lambda: False
        bus = mock.Mock(pendiente=True, destino=300_000, confirmada=0,
                        candidato=None, generacion=1)
        bus.edad_ms = lambda _ahora: 10
        bus.observar = mock.Mock(return_value=("confirmado", 5_000))
        panel._estado_busqueda = bus
        with mock.patch.object(reproductor, "anunciar") as avisar:
            panel._evaluar_busqueda()
        self.assertTrue(_sin_vista(avisar.call_args))
        self.assertIn("Posición", avisar.call_args.args[0])


class TestNoEstorbaAlContenido(unittest.TestCase):
    """wx estira solo al hijo único de una ventana, y el aviso es otro hijo."""

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None, size=(800, 600))
        self.addCleanup(destruir, self.marco)
        self.contenido = wx.Panel(self.marco)

    def _avisar(self):
        aviso_visible._controlador_de(self.marco).mostrar("Hola", False)

    def test_un_aviso_antes_de_mostrarse_no_deja_la_ventana_vacia(self):
        self._avisar()
        self.marco.ShowWithoutActivating()
        wx.Yield()
        self.assertEqual(self.contenido.GetSize(), self.marco.GetClientSize())

    def test_con_un_aviso_a_la_vista_el_contenido_sigue_a_la_ventana(self):
        self.marco.ShowWithoutActivating()
        self._avisar()
        self.marco.SetSize((1000, 700))
        wx.Yield()
        self.assertEqual(self.contenido.GetSize(), self.marco.GetClientSize())


class TestPreferencia(BaseAviso):

    def test_p7_la_casilla_esta_en_general_encendida_y_se_alcanza_con_tab(self):
        dialogo = armar_preferencias({}, "General")
        self.addCleanup(destruir, dialogo)
        pagina = dialogo.pagina_general
        control = pagina.chk_avisos_pantalla
        self.assertEqual(control.GetLabel(), "Mostrar los avisos &en pantalla")
        self.assertEqual(control.GetName(), "Mostrar los avisos en pantalla")
        self.assertTrue(control.GetValue())
        self.assertTrue(control.IsEnabled())
        self.assertTrue(control.AcceptsFocusFromKeyboard())
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        pagina.chk_avisos_pantalla.SetFocus()
        wx.Yield()
        self.assertTrue(
            wx.Window.FindFocus().Navigate(wx.NavigationKeyEvent.IsForward))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), pagina.chk_avisos_cuadro)

    def test_p7_apagarla_oculta_el_aviso_en_el_momento(self):
        frame = self._ventana()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Se apaga en el momento")
            self.assertTrue(_esperar(lambda: len(_avisos_de(frame)) == 1))
            frame._config["avisos_pantalla"] = False
            gui_aplicar_preferencias._aplicar_interfaz_y_vista(frame)
            self.assertEqual(_avisos_de(frame), [])
            accesibilidad.anunciar("Tampoco este")
            wx.Yield()
            self.assertEqual(_avisos_de(frame), [])


if __name__ == "__main__":
    unittest.main()
