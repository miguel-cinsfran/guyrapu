# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Acomodo de la ventana principal, botón principal y ancho estrecho.

Abre ventanas.
"""

import queue
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.player import reproductor
from guyrapu.ui import (
    acomodo_principal, gui, gui_construccion, recientes_inicio, tema)
from guyrapu.ui.skin import letra
from guyrapu.ui.tema import _T
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

RECIENTES = [{
    "plataforma": "youtube", "clave": "abcdefghijk",
    "url": "https://www.youtube.com/watch?v=abcdefghijk",
    "titulo": "Charla", "canal": "Miguel",
    "fecha": "2026-12-27T20:00:00", "directo": False,
}]


def _controles(raiz):
    pendientes = [raiz]
    resultado = []
    while pendientes:
        control = pendientes.pop()
        resultado.append(control)
        pendientes.extend(reversed(control.GetChildren()))
    return resultado


def _avisos_de(ventana):
    from guyrapu.ui import aviso_visible
    return [hijo for hijo in ventana.GetChildren()
            if isinstance(hijo, aviso_visible.AvisoVisible)]


class TestAcomodoPrincipal(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = mock.patch.object(recientes_inicio, "entradas_recientes",
                                   return_value=RECIENTES)
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
        with redirigir_rutas(self.temporal.name), \
                mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        gui.wx.Yield()
        return frame

    @staticmethod
    def _conectar(frame):
        frame._conectado = True
        frame._mostrar_zona(True)
        frame._set_conectado_ui(True)
        gui.wx.Yield()

    @staticmethod
    def _desconectar(frame):
        frame._conectado = False
        frame._mostrar_zona(False)
        frame._set_conectado_ui(False)
        gui.wx.Yield()

    @staticmethod
    def _visibles(raiz):
        def visible(control):
            while control is not None and control is not raiz:
                if not control.IsShown():
                    return False
                control = control.GetParent()
            return True
        return [(control.GetName(), control.GetClassName())
                for control in _controles(raiz)
                if control is not raiz and visible(control)]

    def test_p1_titulo_y_ayuda_nuevos(self):
        frame = self._ventana()
        titulo = frame._titulo_enlace
        self.assertEqual(titulo.GetLabel(), "Conectar a un directo o vídeo")
        self.assertEqual(titulo.GetForegroundColour(), _T.text)
        fuente = titulo.GetFont()
        esperada = letra.fuente(24, True)
        self.assertAlmostEqual(fuente.GetFractionalPointSize(),
                               esperada.GetFractionalPointSize(), places=1)
        self.assertEqual(fuente.GetWeight(), wx.FONTWEIGHT_BOLD)
        self.assertFalse(titulo.AcceptsFocus())
        self.assertEqual(frame.lbl_tipo.GetLabel(),
                         "Pega un enlace de YouTube o TikTok y pulsa Conectar.")

    def test_p2_bloque_centrado_de_520_con_recientes(self):
        frame = self._ventana()
        bloque = frame._acomodo.bloque
        self.assertEqual(bloque.GetMinSize().width, frame.FromDIP(520))
        panel = frame._panel_principal
        campo = rect_visible(frame.txt_url)
        self.assertEqual(campo.width, frame.FromDIP(520))
        centro_bloque = campo.x + campo.width / 2
        ancho_riel = frame._riel.ancho_visible()
        ancho_contenido = panel.GetClientSize().width - ancho_riel
        self.assertAlmostEqual(
            centro_bloque, ancho_riel + ancho_contenido / 2, delta=2)
        self.assertEqual(frame._titulo_enlace.GetPosition().x, campo.x)
        self.assertEqual(frame._titulo_enlace.GetPosition().y,
                         frame.FromDIP(76))
        caja = frame._inicio.caja
        self.assertTrue(caja.IsShown())
        self.assertEqual(caja.GetSize().width, frame.FromDIP(536))
        self.assertEqual(rect_visible(frame._inicio.lista).width,
                         rect_visible(frame.txt_url).width)
        botones_bottom = max(
            frame.btn_conectar.GetPosition().y +
            frame.btn_conectar.GetSize().height,
            frame._boton_directo.boton.GetPosition().y +
            frame._boton_directo.boton.GetSize().height)
        self.assertEqual(caja.GetPosition().y - botones_bottom,
                         frame.FromDIP(24))
        frame.SetSize((860, 700))
        gui.wx.Yield()
        campo = rect_visible(frame.txt_url)
        ancho_riel = frame._riel.ancho_visible()
        ancho_contenido = panel.GetClientSize().width - ancho_riel
        self.assertAlmostEqual(
            campo.x + campo.width / 2,
            ancho_riel + ancho_contenido / 2, delta=2)

    def test_p3_con_conexion_fila_y_reproductor_a_la_derecha(self):
        frame = self._ventana()
        frame.SetMaxSize((2000, 1000))
        frame.SetSize((1200, 700))
        gui.wx.Yield()
        self._conectar(frame)
        self.assertTrue(frame._titulo_enlace.IsShown())
        self.assertGreaterEqual(frame._titulo_enlace.GetPosition().y,
                                frame.FromDIP(12))
        campo = rect_visible(frame.txt_url)
        rotulo = rect_visible(frame._etiqueta_enlace)
        self.assertAlmostEqual(
            rotulo.y + rotulo.height / 2,
            campo.y + campo.height / 2, delta=2)
        self.assertLess(rotulo.x + rotulo.width, campo.x)
        self.assertGreater(campo.y,
                           frame._titulo_enlace.GetPosition().y)
        tipo = frame.lbl_tipo.GetRect()
        self.assertGreaterEqual(campo.width, frame.FromDIP(320))
        self.assertGreater(tipo.x, campo.x + campo.width)
        self.assertAlmostEqual(
            tipo.y + tipo.height / 2, campo.y + campo.height / 2, delta=2)
        self.assertIs(frame.nb.GetContainingSizer(),
                      frame._rep_panel.GetContainingSizer())
        self.assertLess(frame.nb.GetPosition().x,
                        frame._rep_panel.GetPosition().x)
        self.assertEqual(frame._rep_panel.GetSize().width,
                         frame.FromDIP(280))
        self.assertEqual(frame._rep_panel.GetSizer().GetMinSize().width,
                         frame.FromDIP(280))

    def test_p1_p2_p5_titulo_enlace_y_home_en_tres_anchos(self):
        frame = self._ventana()
        frame.SetMaxSize((2000, 1000))
        titulo = frame._titulo_enlace
        rotulo = frame._etiqueta_enlace
        fuente_inicio = letra.fuente(24, True)
        color_rotulo = rotulo.GetForegroundColour()
        panel = frame._panel_principal
        for ancho in (860, 1016, 1366):
            with self.subTest(ancho=ancho, estado="conectado"):
                frame.SetSize((ancho, 700))
                wx.Yield()
                self._conectar(frame)
                self.assertTrue(titulo.IsShown())
                self.assertEqual(titulo.GetLabel(), "Directo conectado")
                self.assertAlmostEqual(
                    titulo.GetFont().GetFractionalPointSize(),
                    letra.fuente(22, True).GetFractionalPointSize(),
                    places=1)
                self.assertEqual(titulo.GetFont().GetWeight(),
                                 wx.FONTWEIGHT_BOLD)
                if not tema.ALTO_CONTRASTE:
                    self.assertEqual(titulo.GetForegroundColour(), _T.text)
                    self.assertEqual(rotulo.GetForegroundColour(), _T.dim)
                self.assertNotEqual(rotulo.GetFont().GetWeight(),
                                    wx.FONTWEIGHT_BOLD)
                self.assertEqual(frame.btn_conectar.GetLabel(),
                                 "&Desconectar")
                caja_titulo = titulo.GetRect()
                caja_boton = frame.btn_conectar.GetRect()
                self.assertGreater(caja_boton.x, caja_titulo.x)
                self.assertLess(abs(
                    (caja_boton.y + caja_boton.height / 2)
                    - (caja_titulo.y + caja_titulo.height / 2)), 12)
                self.assertLessEqual(caja_boton.x + caja_boton.width,
                                     panel.GetClientSize().width)
                campo = rect_visible(frame.txt_url)
                caja_rotulo = rect_visible(rotulo)
                self.assertGreater(caja_rotulo.y, caja_titulo.y)
                self.assertAlmostEqual(
                    caja_rotulo.y + caja_rotulo.height / 2,
                    campo.y + campo.height / 2, delta=2)
                self.assertLessEqual(caja_rotulo.x + caja_rotulo.width,
                                     campo.x)
                self.assertLessEqual(campo.x + campo.width,
                                     panel.GetClientSize().width)
                tipo = frame.lbl_tipo.GetRect()
                if abs((tipo.y + tipo.height / 2)
                       - (campo.y + campo.height / 2)) <= 2:
                    self.assertGreater(tipo.x, campo.x + campo.width)
                    self.assertGreaterEqual(campo.width, frame.FromDIP(320))
                else:
                    self.assertGreater(tipo.y, campo.y + campo.height)
            with self.subTest(ancho=ancho, estado="desconectado"):
                self._desconectar(frame)
                self.assertTrue(titulo.IsShown())
                self.assertEqual(titulo.GetLabel(),
                                 "Conectar a un directo o vídeo")
                self.assertEqual(
                    titulo.GetFont().GetFractionalPointSize(),
                    fuente_inicio.GetFractionalPointSize())
                self.assertEqual(titulo.GetFont().GetWeight(),
                                 wx.FONTWEIGHT_BOLD)
                self.assertEqual(frame.btn_conectar.GetLabel(), "&Conectar")
                campo = rect_visible(frame.txt_url)
                self.assertEqual(titulo.GetPosition().x, campo.x)
                self.assertEqual(titulo.GetPosition().y, frame.FromDIP(76))
                self.assertEqual(rotulo.GetForegroundColour(), color_rotulo)
                self.assertEqual(rotulo.GetFont().GetWeight(),
                                 wx.FONTWEIGHT_BOLD)
            with self.subTest(ancho=ancho, estado="de_nuevo_conectado"):
                self._conectar(frame)
                self.assertEqual(titulo.GetLabel(), "Directo conectado")
                self.assertEqual(frame.btn_conectar.GetLabel(),
                                 "&Desconectar")

    def test_p6_con_directo_el_rotulo_tiene_la_letra_de_los_demas(self):
        frame = self._ventana()
        frame.SetMaxSize((2000, 1000))
        frame.SetSize((1200, 700))
        gui.wx.Yield()
        self._conectar(frame)
        for ancho in (1200, 860):
            with self.subTest(ancho=ancho):
                frame.SetSize((ancho, 700))
                gui.wx.Yield()
                rotulo = frame._etiqueta_enlace.GetFont()
                otro = frame.lbl_tipo.GetFont()
                self.assertEqual(rotulo.GetFaceName(), otro.GetFaceName())
                self.assertAlmostEqual(
                    rotulo.GetFractionalPointSize(),
                    otro.GetFractionalPointSize(), places=1)

    def test_la_ayuda_se_parte_antes_del_borde_con_y_sin_columna(self):
        frame = self._ventana()
        self._conectar(frame)
        for ancho in (1016, 860):
            with self.subTest(ancho=ancho):
                frame.SetSize((ancho, 700))
                wx.Yield()
                zona = frame._panel_principal.GetClientSize().width
                zona -= frame._riel.ancho_visible()
                self.assertEqual(
                    zona - frame.FromDIP(40), frame._acomodo.ancho_texto())

    def test_p4_conectar_desconectar_y_conectar_no_pierde_ni_repite(self):
        frame = self._ventana()
        panel = frame._panel_principal
        antes_ids = [id(control) for control in _controles(panel)]
        visibles_sin = self._visibles(panel)
        self.assertTrue(frame._titulo_enlace.IsShown())
        self._conectar(frame)
        self.assertTrue(frame._titulo_enlace.IsShown())
        self.assertEqual(frame._titulo_enlace.GetLabel(),
                         "Directo conectado")
        visibles_con = self._visibles(panel)
        self.assertNotEqual(visibles_sin, visibles_con)
        self._desconectar(frame)
        self.assertTrue(frame._titulo_enlace.IsShown())
        self.assertEqual(frame._titulo_enlace.GetLabel(),
                         "Conectar a un directo o vídeo")
        self.assertEqual(self._visibles(panel), visibles_sin)
        self._conectar(frame)
        self.assertTrue(frame._titulo_enlace.IsShown())
        self.assertEqual(frame._titulo_enlace.GetLabel(),
                         "Directo conectado")
        self.assertEqual(self._visibles(panel), visibles_con)
        self.assertEqual([id(control) for control in _controles(panel)],
                         antes_ids)

    def test_p7_un_solo_boton_principal_en_cada_estado(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste dibuja Windows")
        frame = self._ventana()
        conectar = frame.btn_conectar
        enviar = frame._panel_redactar.boton
        directo = frame._boton_directo.boton
        self.assertEqual(conectar.GetBackgroundColour(), _T.primary)
        self.assertEqual(conectar.GetForegroundColour(), _T.primary_t)
        self.assertEqual(enviar.GetBackgroundColour(), _T.btn)
        self.assertEqual(enviar.GetForegroundColour(), _T.btn_t)
        self.assertEqual(directo.GetBackgroundColour(), _T.btn)
        self._conectar(frame)
        self.assertEqual(conectar.GetLabel(), "&Desconectar")
        self.assertEqual(conectar.GetBackgroundColour(), _T.btn)
        self.assertEqual(conectar.GetForegroundColour(), _T.btn_t)
        self.assertEqual(enviar.GetBackgroundColour(), _T.primary)
        self.assertEqual(enviar.GetForegroundColour(), _T.primary_t)
        self._desconectar(frame)
        self.assertEqual(conectar.GetLabel(), "&Conectar")
        self.assertEqual(conectar.GetBackgroundColour(), _T.primary)
        self.assertEqual(conectar.GetForegroundColour(), _T.primary_t)
        self.assertEqual(enviar.GetBackgroundColour(), _T.btn)
        self.assertEqual(enviar.GetForegroundColour(), _T.btn_t)

    def _botones_reproductor(self, frame):
        panel = frame._rep_panel
        return (panel.btn_play, panel.btn_retro, panel.btn_avanz,
                panel.btn_stop, panel.btn_mute, panel.btn_fs)

    def test_p10_columna_de_220_en_860_y_1016_y_de_280_en_1200(self):
        frame = self._ventana()
        self._conectar(frame)
        panel = frame._rep_panel
        for ancho in (860, 1016):
            with self.subTest(ancho=ancho):
                frame.SetSize((ancho, 700))
                gui.wx.Yield()
                self._conectar(frame)
                self.assertEqual(panel.GetSize().width, frame.FromDIP(220))
                self.assertEqual(tuple(panel._video.GetMinSize()),
                                 (frame.FromDIP(220), frame.FromDIP(124)))
                filas = [boton.GetPosition().y
                         for boton in self._botones_reproductor(frame)]
                self.assertEqual(len(set(filas)), 2)
                self.assertEqual(
                    [filas.count(y) for y in sorted(set(filas))], [3, 3])
        frame.SetMaxSize((2000, 1000))
        frame.SetSize((1200, 700))
        gui.wx.Yield()
        self.assertEqual(panel.GetSize().width, frame.FromDIP(280))
        self.assertEqual(tuple(panel._video.GetMinSize()),
                         (frame.FromDIP(280), frame.FromDIP(158)))
        filas = [boton.GetPosition().y
                 for boton in self._botones_reproductor(frame)]
        self.assertEqual(len(set(filas)), 1)

    def test_p1_p2_video_nace_oculto_y_la_columna_se_reacomoda_una_vez(self):
        frame = self._ventana()
        frame.SetMaxSize((2000, 1000))
        frame.SetSize((1200, 700))
        gui.wx.Yield()
        self._conectar(frame)
        panel = frame._rep_panel
        self.assertFalse(panel._video.IsShown())
        alto_oculto = frame._zona.GetSizer().CalcMin().height
        with mock.patch.object(panel, "Layout", wraps=panel.Layout) as layout:
            acomodo_principal.mostrar_video(panel, True)
            self.assertTrue(panel._video.IsShown())
            self.assertEqual(layout.call_count, 1)
            acomodo_principal.mostrar_video(panel, True)
            self.assertEqual(layout.call_count, 1)
        self.assertGreater(frame._zona.GetSizer().CalcMin().height, alto_oculto)

    def test_boton_de_video_siempre_visible_y_en_su_orden_de_tab(self):
        frame = self._ventana()
        self._conectar(frame)
        panel = frame._rep_panel
        video = panel.btn_toggle_video
        botones = panel.btn_toggle_botones
        self.assertEqual(video.GetLabel(), "Mostrar vídeo")
        self.assertEqual(video.GetName(), "Mostrar vídeo")
        hijos = list(panel.GetChildren())
        self.assertGreater(hijos.index(video), hijos.index(panel.lbl_estado))
        self.assertLess(hijos.index(video), hijos.index(botones))
        panel.set_botones_visibles(False)
        wx.Yield()
        self.assertTrue(video.IsShown())
        self.assertFalse(panel.btn_play.IsShown())
        panel.set_botones_visibles(True)
        wx.Yield()
        self.assertEqual(video.GetLabel(), "Mostrar vídeo")

    def test_p6_aviso_en_pantalla_no_tapa_el_titulo_sin_conexion(self):
        from guyrapu.ui import accesibilidad, aviso_visible
        from guyrapu.ui.skin import movimiento

        frame = self._ventana()
        self.addCleanup(setattr, accesibilidad, "_lector",
                        accesibilidad._lector)
        self.addCleanup(aviso_visible.ocultar_todo)
        aviso_visible.ocultar_todo()
        accesibilidad._lector = None
        with mock.patch.object(movimiento, "activo", return_value=False):
            accesibilidad.anunciar("Sin conexión")
            fin = time.monotonic() + 3.0
            while not _avisos_de(frame) and time.monotonic() < fin:
                wx.Yield()
                time.sleep(0.01)
            self.assertEqual(len(_avisos_de(frame)), 1)
            aviso = _avisos_de(frame)[0]
        self.assertEqual(aviso.GetPosition().y, frame.FromDIP(12))
        self.assertLessEqual(aviso.GetScreenRect().bottom,
                             frame._titulo_enlace.GetScreenRect().top)

    def test_p6_el_bloque_sin_conexion_baja_sin_cortarse_al_minimo(self):
        frame = self._ventana()
        frame.SetClientSize(frame.GetMinClientSize())
        wx.Yield()
        panel = frame._panel_principal
        caja = panel.GetScreenRect()
        for control in _controles(panel):
            if control is panel:
                continue
            actual, visible = control, True
            while actual is not None and actual is not panel:
                if not actual.IsShown():
                    visible = False
                    break
                actual = actual.GetParent()
            if not visible:
                continue
            rect = control.GetScreenRect()
            nombre = control.GetName()
            self.assertGreaterEqual(rect.x, caja.x, nombre)
            self.assertGreaterEqual(rect.y, caja.y, nombre)
            self.assertLessEqual(rect.x + rect.width, caja.x + caja.width,
                                 nombre)
            self.assertLessEqual(rect.y + rect.height, caja.y + caja.height,
                                 nombre)

    def test_los_dos_alternadores_van_juntos_y_se_apilan_en_angosto(self):
        frame = self._ventana()
        frame.SetMaxSize((2000, 1000))
        frame.SetSize((1200, 700))
        gui.wx.Yield()
        self._conectar(frame)
        panel = frame._rep_panel
        video = panel.btn_toggle_video
        botones = panel.btn_toggle_botones
        self.assertIs(video.GetContainingSizer(), botones.GetContainingSizer())
        self.assertEqual(video.GetPosition().y, botones.GetPosition().y)
        self.assertEqual(
            botones.GetPosition().x - (video.GetPosition().x +
                                       video.GetSize().width),
            frame.FromDIP(8))
        frame.SetSize((860, 700))
        gui.wx.Yield()
        self._conectar(frame)
        self.assertEqual(video.GetPosition().x, botones.GetPosition().x)
        self.assertEqual(
            botones.GetPosition().y - (video.GetPosition().y +
                                       video.GetSize().height),
            frame.FromDIP(8))

    def test_p8_barra_estado_con_cuatro_campos_y_letra_de_la_app(self):
        frame = self._ventana()
        self.assertEqual(frame.sb.GetFieldsCount(), 4)
        self.assertEqual(frame.sb.GetStatusText(0), "Desconectado")
        self.assertEqual(frame.sb.GetStatusText(1), "Sin voz elegida")
        self.assertEqual(frame.sb.GetStatusText(2), "Cola: 0, leídos: 0")
        self.assertEqual(frame.sb.GetStatusText(3), "Super Chats: 0")
        if not tema.ALTO_CONTRASTE:
            esperada = letra.fuente(15)
            self.assertEqual(frame.sb.GetFont().GetFaceName(),
                             esperada.GetFaceName())
            self.assertAlmostEqual(
                frame.sb.GetFont().GetFractionalPointSize(),
                esperada.GetFractionalPointSize(), places=1)

    def test_p9_pinta_con_el_aspecto_propio(self):
        frame = self._ventana()
        self.assertTrue(getattr(frame._panel_principal, "_medido", False))
        self.assertTrue(getattr(frame.txt_url, "_medido", False))
        self.assertTrue(getattr(frame.btn_conectar, "_vestido", False))
        self.assertEqual(frame.GetBackgroundColour(), _T.bg)

    def test_p1_en_tamano_de_fabrica_con_directo_se_ven_seis_mensajes(self):
        frame = self._ventana()
        frame.SetMaxSize((2000, 1000))
        self._conectar(frame)
        frame.SetSize((gui.ANCHO_DEFECTO, gui.ALTO_DEFECTO))
        gui.wx.Yield()
        frame.Layout()
        gui.wx.Yield()
        gui_construccion.fijar_tipo(frame, "Directo: leyendo el chat.")
        gui.wx.Yield()
        for numero in range(12):
            frame.lb_chat.Append(f"Autor {numero}: mensaje de prueba")
        gui.wx.Yield()
        self.assertGreaterEqual(frame.lb_chat.GetCountPerPage(), 6)

    def test_p2_el_tipo_va_a_la_derecha_o_debajo_segun_el_campo(self):
        frame = self._ventana()
        frame.SetMaxSize((2000, 1000))
        frame.SetSize((1366, 700))
        gui.wx.Yield()
        self._conectar(frame)
        gui_construccion.fijar_tipo(frame, "Directo de YouTube")
        gui.wx.Yield()
        campo = rect_visible(frame.txt_url)
        tipo = frame.lbl_tipo.GetRect()
        self.assertGreaterEqual(campo.width, frame.FromDIP(320))
        self.assertGreater(tipo.x, campo.x + campo.width)
        self.assertAlmostEqual(
            tipo.y + tipo.height / 2, campo.y + campo.height / 2, delta=2)
        largo = ("Directo de TikTok de @rolon_100: leyendo el chat con "
                 "mensajes muy largos que no entran en la fila.")
        gui_construccion.fijar_tipo(frame, largo)
        gui.wx.Yield()
        campo = rect_visible(frame.txt_url)
        self.assertGreater(frame.lbl_tipo.GetPosition().y,
                           campo.y + campo.height)
        medio = "Directo de TikTok de @rolon_100: leyendo el chat"
        gui_construccion.fijar_tipo(frame, medio)
        gui.wx.Yield()
        campo = rect_visible(frame.txt_url)
        tipo = frame.lbl_tipo.GetRect()
        self.assertGreaterEqual(campo.width, frame.FromDIP(320))
        self.assertGreater(tipo.x, campo.x + campo.width)
        frame.SetSize((860, 700))
        gui.wx.Yield()
        campo = rect_visible(frame.txt_url)
        self.assertGreater(frame.lbl_tipo.GetPosition().y,
                           campo.y + campo.height)
        frame.SetSize((1366, 700))
        gui.wx.Yield()
        campo = rect_visible(frame.txt_url)
        tipo = frame.lbl_tipo.GetRect()
        self.assertGreaterEqual(campo.width, frame.FromDIP(320))
        self.assertGreater(tipo.x, campo.x + campo.width)
        self.assertAlmostEqual(
            tipo.y + tipo.height / 2, campo.y + campo.height / 2, delta=2)

    @staticmethod
    def _tiene_color(bitmap, color):
        imagen = bitmap.ConvertToImage()
        buscado = (color.Red(), color.Green(), color.Blue())
        for y in range(imagen.GetHeight()):
            for x in range(imagen.GetWidth()):
                if (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                        imagen.GetBlue(x, y)) == buscado:
                    return True
        return False

    def test_p4_reproducir_principal_solo_mientras_reproduce(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste dibuja Windows")
        frame = self._ventana()
        panel = frame._rep_panel
        self.assertEqual(panel.btn_play.GetBackgroundColour(), _T.btn)
        self.assertEqual(panel.btn_play.GetForegroundColour(), _T.btn_t)
        self.assertEqual(panel.btn_play.GetName(), "Reproducir")
        self.assertEqual(panel.btn_play.GetToolTipText(),
                         "Reproducir o pausar")
        self.assertEqual(panel.lbl_estado.GetForegroundColour(), _T.dim)
        self.assertTrue(self._tiene_color(panel._ic_play, _T.btn_t))
        self.assertTrue(self._tiene_color(panel._ic_pause, _T.primary_t))
        for boton in (panel.btn_retro, panel.btn_avanz, panel.btn_stop,
                      panel.btn_mute, panel.btn_fs):
            self.assertEqual(boton.GetBackgroundColour(), _T.btn)
        panel._mostrar_pausa(True)
        self.assertEqual(panel.btn_play.GetBackgroundColour(), _T.primary)
        self.assertEqual(panel.btn_play.GetForegroundColour(), _T.primary_t)
        self.assertEqual(panel.btn_play.GetLabel(), "Pausar")
        self.assertEqual(panel.btn_play.GetName(), "Reproducir")
        self.assertEqual(panel.btn_play.GetToolTipText(),
                         "Reproducir o pausar")
        self.assertTrue(
            self._tiene_color(panel.btn_play.GetBitmap(), _T.primary_t))
        panel._mostrar_pausa(False)
        self.assertEqual(panel.btn_play.GetBackgroundColour(), _T.btn)
        self.assertEqual(panel.btn_play.GetForegroundColour(), _T.btn_t)
        self.assertEqual(panel.btn_play.GetLabel(), "Reproducir")
        self.assertTrue(
            self._tiene_color(panel.btn_play.GetBitmap(), _T.btn_t))


if __name__ == "__main__":
    unittest.main()
