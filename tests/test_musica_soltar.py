# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de soltar archivos y pegarlos (Ctrl+V) en la ventana de música.

Abren ventanas reales: se corren en un escritorio aparte, nunca en la sesión de trabajo.
"""

import contextlib
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.music.biblioteca import Biblioteca
from guyrapu.ui import musica_ventana
from guyrapu.ui.musica_cola import ColaMusica
from tests.test_musica_ventana import ControlFalso
from tests.ventanas_prueba import app_de_prueba, destruir


def _esperar(condicion, plazo=5.0) -> bool:
    """Procesa eventos de wx hasta que se cumpla la condición o venza el plazo."""
    limite = time.monotonic() + plazo
    while time.monotonic() < limite:
        wx.Yield()
        if condicion():
            return True
        time.sleep(0.01)
    wx.Yield()
    return condicion()


class ControlSueltos(ControlFalso):
    """Control de prueba que anota lo que le llega desde la ventana."""

    # La lectura real de los temas es la de la cola: así se prueba el camino
    # entero, con la biblioteca de verdad por debajo.
    temas_de_archivos = ColaMusica.temas_de_archivos

    def __init__(self, bloqueo=None):
        super().__init__()
        self.agregados = []
        self.sin_audio = 0
        self.hilos = []
        self.hilo_que_agrega = None
        self.terminado = False
        self._bloqueo = bloqueo

    def agregar_al_final(self, temas):
        self.hilo_que_agrega = threading.current_thread()
        self.agregados.append(tuple(temas))

    def avisar_sin_audio(self):
        self.sin_audio += 1

    def _leer_hasta_bloqueo(self):
        self.hilos.append(threading.current_thread())
        if self._bloqueo is not None:
            self._bloqueo.wait(5)
        self.terminado = True


def _temas_de_archivos_bloqueable(self, rutas, biblioteca=None):
    self._leer_hasta_bloqueo()
    return ColaMusica.temas_de_archivos(self, rutas, biblioteca)


class ControlConBloqueo(ControlSueltos):
    temas_de_archivos = _temas_de_archivos_bloqueable


class ControlRoto(ControlSueltos):
    """Una lectura que falla entera, como si la carpeta no se pudiera leer."""

    def temas_de_archivos(self, rutas, biblioteca=None):
        raise RuntimeError("lectura rota")


class TestLecturaDeArchivos(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        self.archivos = [self.raiz / f"{n}.wav" for n in ("a", "b", "c")]
        for archivo in self.archivos:
            archivo.write_bytes(b"x")

    def tearDown(self):
        self.tmp.cleanup()

    def test_un_archivo_que_falla_se_saltea_y_los_demas_llegan(self):
        lectura = Biblioteca.tema_de

        def falla_el_del_medio(biblioteca, ruta):
            if Path(ruta).name == "b.wav":
                raise OSError("archivo bloqueado")
            return lectura(biblioteca, ruta)

        with mock.patch.object(Biblioteca, "tema_de", falla_el_del_medio):
            temas = ColaMusica().temas_de_archivos(self.archivos)
        self.assertEqual([tema.origen for tema in temas], [
            str(self.archivos[0].resolve()), str(self.archivos[2].resolve())])


@contextlib.contextmanager
def portapapeles_con(objeto):
    """Pone ese objeto en el portapapeles y devuelve el texto que había antes."""
    anterior = _texto_del_portapapeles()
    if not wx.TheClipboard.Open():
        raise AssertionError("No se pudo abrir el portapapeles")
    try:
        wx.TheClipboard.Clear()
        wx.TheClipboard.SetData(objeto)
    finally:
        wx.TheClipboard.Close()
    try:
        yield
    finally:
        wx.TheClipboard.Open()
        try:
            wx.TheClipboard.Clear()
            if anterior is not None:
                wx.TheClipboard.SetData(wx.TextDataObject(anterior))
        finally:
            wx.TheClipboard.Close()


def _texto_del_portapapeles():
    if not wx.TheClipboard.Open():
        return None
    try:
        datos = wx.TextDataObject()
        if wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_TEXT)):
            if wx.TheClipboard.GetData(datos):
                return datos.GetText()
        return None
    finally:
        wx.TheClipboard.Close()


def _archivos_en_portapapeles(rutas):
    datos = wx.FileDataObject()
    for ruta in rutas:
        datos.AddFile(str(ruta))
    return datos


def _texto_en_portapapeles(texto):
    return wx.TextDataObject(texto)


def _ctrl_v(ventana):
    evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    evento.SetKeyCode(ord("V"))
    evento.SetControlDown(True)
    ventana.ProcessEvent(evento)
    return evento


class TestSoltarEnVentanaMusica(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        (self.raiz / "Rock").mkdir()
        (self.raiz / "Rock" / "zeta.mp3").write_bytes(b"x")
        (self.raiz / "Rock" / "Alfa.flac").write_bytes(b"x")
        (self.raiz / "Rock" / "Sub").mkdir()
        (self.raiz / "Rock" / "Sub" / "beta.ogg").write_bytes(b"x")
        (self.raiz / "uno.wav").write_bytes(b"x")
        (self.raiz / "dos.m4a").write_bytes(b"x")
        (self.raiz / "notas.txt").write_text("no es audio", encoding="utf-8")
        self.control = ControlSueltos()
        self.ventana = musica_ventana.VentanaMusica(None, self.control)
        self.ventana.Show()
        wx.Yield()

    def tearDown(self):
        destruir(self.ventana)
        self.tmp.cleanup()

    def _origenes(self, *rutas):
        return tuple(str(Path(r).resolve()) for r in rutas)

    def _origenes_agregados(self):
        return tuple(tema.origen for temas in self.control.agregados
                     for tema in temas)

    def test_soltar_archivos_los_agrega_al_final_en_el_orden_de_llegada(self):
        uno, dos = self.raiz / "uno.wav", self.raiz / "Rock" / "zeta.mp3"
        destino = self.ventana.GetDropTarget()
        destino.OnDropFiles(0, 0, [str(dos), str(uno)])
        self.assertTrue(_esperar(lambda: self.control.agregados))
        self.assertEqual(self._origenes_agregados(),
                         self._origenes(dos, uno))

    def test_cada_parte_de_la_ventana_acepta_lo_soltado(self):
        controles = (self.ventana, self.ventana.lb_temas, self.ventana.lb_cola,
                     self.ventana.btn_cola, self.ventana.txt_buscar,
                     self.ventana.btn_cerrar)
        for control in controles:
            with self.subTest(control=control.GetName()):
                self.assertIsNotNone(control.GetDropTarget())

    def test_soltar_sobre_una_lista_agrega_igual(self):
        uno = self.raiz / "uno.wav"
        self.ventana.lb_temas.GetDropTarget().OnDropFiles(0, 0, [str(uno)])
        self.assertTrue(_esperar(lambda: self.control.agregados))
        self.assertEqual(self._origenes_agregados(), self._origenes(uno))

    def test_carpeta_soltada_agrega_su_audio_y_el_de_subcarpetas_por_ruta(self):
        carpeta = self.raiz / "Rock"
        self.ventana.GetDropTarget().OnDropFiles(0, 0, [str(carpeta)])
        self.assertTrue(_esperar(lambda: self.control.agregados))
        self.assertEqual(self._origenes_agregados(), self._origenes(
            carpeta / "Alfa.flac", carpeta / "Sub" / "beta.ogg",
            carpeta / "zeta.mp3"))

    def test_sin_audio_avisa_y_la_cola_no_cambia(self):
        self.ventana.GetDropTarget().OnDropFiles(
            0, 0, [str(self.raiz / "notas.txt")])
        self.assertTrue(_esperar(lambda: self.control.sin_audio))
        self.assertEqual(self.control.agregados, [])

    def test_muchos_archivos_dan_un_solo_agregado(self):
        archivos = [str(self.raiz / "uno.wav"), str(self.raiz / "dos.m4a"),
                    str(self.raiz / "Rock" / "zeta.mp3")]
        self.ventana.GetDropTarget().OnDropFiles(0, 0, archivos)
        self.assertTrue(_esperar(lambda: self.control.agregados))
        wx.Yield()
        self.assertEqual(len(self.control.agregados), 1)
        self.assertEqual(len(self.control.agregados[0]), 3)

    def test_pegar_archivos_con_ctrl_v_con_el_foco_en_una_lista(self):
        uno = self.raiz / "uno.wav"
        self.ventana.lb_temas.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), self.ventana.lb_temas)
        with portapapeles_con(_archivos_en_portapapeles([uno])):
            _ctrl_v(self.ventana)
        self.assertTrue(_esperar(lambda: self.control.agregados))
        self.assertEqual(self._origenes_agregados(), self._origenes(uno))

    def test_pegar_archivos_con_ctrl_v_con_el_foco_en_un_boton(self):
        uno = self.raiz / "uno.wav"
        self.ventana.btn_cola.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), self.ventana.btn_cola)
        with portapapeles_con(_archivos_en_portapapeles([uno])):
            _ctrl_v(self.ventana)
        self.assertTrue(_esperar(lambda: self.control.agregados))
        self.assertEqual(self._origenes_agregados(), self._origenes(uno))

    def test_ctrl_v_con_texto_no_hace_nada_y_deja_pasar_la_tecla(self):
        self.ventana.lb_temas.SetFocus()
        wx.Yield()
        with portapapeles_con(_texto_en_portapapeles("hola")):
            evento = _ctrl_v(self.ventana)
        wx.Yield()
        self.assertEqual(self.control.agregados, [])
        self.assertEqual(self.control.sin_audio, 0)
        self.assertTrue(evento.GetSkipped())

    def test_ctrl_v_en_un_campo_de_escribir_sigue_pegando_texto(self):
        uno = self.raiz / "uno.wav"
        self.ventana.txt_buscar.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), self.ventana.txt_buscar)
        with portapapeles_con(_archivos_en_portapapeles([uno])):
            evento = _ctrl_v(self.ventana)
        wx.Yield()
        self.assertEqual(self.control.agregados, [])
        self.assertTrue(evento.GetSkipped())

    def _reabrir(self, control):
        destruir(self.ventana)
        self.control = control
        self.ventana = musica_ventana.VentanaMusica(None, self.control)
        self.ventana.Show()
        wx.Yield()

    def test_soltar_no_espera_a_que_se_lean_los_temas(self):
        bloqueo = threading.Event()
        self._reabrir(ControlConBloqueo(bloqueo))
        self.ventana.GetDropTarget().OnDropFiles(
            0, 0, [str(self.raiz / "uno.wav")])
        self.assertFalse(self.control.terminado)
        bloqueo.set()
        self.assertTrue(_esperar(lambda: self.control.agregados))
        self.assertIsNot(self.control.hilos[0], threading.main_thread())
        self.assertIs(self.control.hilo_que_agrega, threading.main_thread())

    def test_si_la_lectura_falla_entera_se_avisa_sin_audio(self):
        self._reabrir(ControlRoto())
        self.ventana.GetDropTarget().OnDropFiles(
            0, 0, [str(self.raiz / "uno.wav")])
        self.assertTrue(_esperar(lambda: self.control.sin_audio))
        self.assertEqual(self.control.agregados, [])

    def test_cerrar_la_ventana_mientras_se_leen_no_pierde_las_canciones(self):
        bloqueo = threading.Event()
        self._reabrir(ControlConBloqueo(bloqueo))
        uno = self.raiz / "uno.wav"
        self.ventana.GetDropTarget().OnDropFiles(0, 0, [str(uno)])
        destruir(self.ventana)
        self.ventana = None
        bloqueo.set()
        self.assertTrue(_esperar(lambda: self.control.agregados))
        self.assertEqual(self._origenes_agregados(), self._origenes(uno))


if __name__ == "__main__":
    unittest.main()
