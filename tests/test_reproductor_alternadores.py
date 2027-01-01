# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Botón, menú y comando para mostrar u ocultar el vídeo del reproductor."""

import configparser
import tempfile
import time
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.player import motor_vlc, reproductor
from guyrapu.player.busqueda_video import EstadoBusqueda
from guyrapu.player.estado_relevo import EstadoRelevo
from guyrapu.player.tarea_cache_video import EstadoCacheVideo
from guyrapu.ui import gui, reproductor_alternadores
from tests.rutas_temporales import redirigir_rutas


class _BotonFalso:
    def __init__(self, etiqueta=""):
        self._etiqueta = etiqueta
        self._nombre = etiqueta

    def SetLabel(self, texto):
        self._etiqueta = texto

    def GetLabel(self):
        return self._etiqueta

    def SetName(self, texto):
        self._nombre = texto

    def GetName(self):
        return self._nombre

    def SetBitmap(self, _bmp):
        pass

    def SetBackgroundColour(self, _color):
        pass

    def SetForegroundColour(self, _color):
        pass

    def Refresh(self, *_args):
        pass


class _CasillaFalsa:
    def __init__(self):
        self.marcada = False

    def Check(self, valor):
        self.marcada = bool(valor)

    def IsChecked(self):
        return self.marcada


class _Medio:
    def __init__(self, url):
        self.url = url
        self.opciones = []

    def add_option(self, opcion):
        self.opciones.append(opcion)


class _Instancia:
    def __init__(self):
        self.medios = []

    def media_new(self, url):
        medio = _Medio(url)
        self.medios.append(medio)
        return medio


class _Player:
    def __init__(self, estado="playing"):
        self.estado = estado
        self.medio = None
        self.tiempo = None
        self.pausa = None
        self.reproducciones = 0
        self._arrancado = False

    def set_media(self, medio):
        self.medio = medio
        self.tiempo = None
        self._arrancado = False

    def play(self):
        self.reproducciones += 1
        self._arrancado = True

    def set_time(self, ms):
        if not self._arrancado:
            return
        self.tiempo = ms

    def set_pause(self, valor):
        self.pausa = valor

    def get_state(self):
        return SimpleNamespace(name=self.estado)

    def get_time(self):
        return self.tiempo or 0

    def get_length(self):
        return 120_000

    def audio_set_volume(self, _vol):
        pass

    def audio_set_mute(self, _muted):
        pass


VOD = {"is_live": False, "duration": 180, "formats": [
    {"url": "https://video.example/v", "height": 720, "vcodec": "avc",
     "acodec": "opus"},
    {"url": "https://audio.example/a", "vcodec": "none", "acodec": "mp4a",
     "abr": 128},
]}

DIVIDIDO = {"is_live": False, "duration": 180, "formats": [
    {"url": "https://video.example/v", "height": 720, "vcodec": "avc",
     "acodec": "none"},
    {"url": "https://audio.example/a", "vcodec": "none", "acodec": "mp4a",
     "abr": 128},
]}


class BaseAlternadores(unittest.TestCase):

    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.carpeta = Path(self.temporal.name)
        rutas = redirigir_rutas(self.carpeta)
        rutas.__enter__()
        self.addCleanup(rutas.__exit__, None, None, None)
        parche = mock.patch.object(gui, "RUTA_CONFIG", None)
        parche.start()
        self.addCleanup(parche.stop)

    def _panel(self, solo_audio=False, *, info=None, video_id="vid12345678",
               url_flujo="", pausado=False, estado="playing",
               posicion=0):
        (self.carpeta / "config.ini").write_text(
            "[ui]\nreproductor_solo_audio = "
            + ("true" if solo_audio else "false") + "\n",
            encoding="utf-8")
        panel = reproductor.ReproductorPanel.__new__(
            reproductor.ReproductorPanel)
        panel._config = {"reproductor_solo_audio": solo_audio}
        panel._solo_audio = solo_audio
        panel._listo = True
        panel._video_id = video_id
        panel._url_flujo = url_flujo
        panel._info = info
        panel._calidad_sel = None
        panel._audio_local = None
        panel._tiene_esclavo = False
        panel._cache_video = EstadoCacheVideo()
        panel._estado_relevo = EstadoRelevo()
        panel._estado_busqueda = EstadoBusqueda(confirmada=posicion)
        panel._estado_inicio = reproductor.EstadoInicioReproduccion()
        panel._intencion_reproducir = not pausado
        panel._vol = 80
        panel._muted = False
        panel._gen = 0
        panel._cargando = False
        panel._timer = mock.Mock()
        panel._timer_progreso = mock.Mock()
        panel._fijar_estado = mock.Mock()
        panel._mostrar_pausa = mock.Mock()
        panel.lbl_tiempo = mock.Mock()
        panel.sld_pos = mock.Mock()
        panel._error_carga = mock.Mock()
        panel._descargar_video_cache = mock.Mock()
        panel._asegurar_player = mock.Mock(return_value=True)
        panel._inst = _Instancia()
        panel._player = _Player(estado=estado)
        panel.btn_toggle_video = _BotonFalso(
            "Ocultar vídeo" if not solo_audio else "Mostrar vídeo")
        panel.btn_toggle_botones = _BotonFalso("Ocultar botones del reproductor")
        panel._botones_visibles = True
        self.casilla = _CasillaFalsa()
        panel._marco = SimpleNamespace(
            mi_rep_video=self.casilla, _config=panel._config)
        return panel

    def _leer_clave(self):
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser.get("ui", "reproductor_solo_audio")


class TestAlternarVideo(BaseAlternadores):

    def test_boton_casilla_anuncio_y_clave_cambian_juntos(self):
        panel = self._panel(solo_audio=False)
        self.casilla.marcada = True
        with mock.patch.object(reproductor_alternadores, "anunciar") as anunciar:
            reproductor_alternadores.alternar_video(panel)
        self.assertTrue(panel._solo_audio)
        self.assertEqual(panel.btn_toggle_video.GetLabel(), "Mostrar vídeo")
        self.assertEqual(panel.btn_toggle_video.GetName(), "Mostrar vídeo")
        self.assertFalse(self.casilla.IsChecked())
        self.assertEqual(self._leer_clave(), "true")
        self.assertEqual(panel._config["reproductor_solo_audio"], True)
        anunciar.assert_called_once_with("Vídeo oculto")
        with mock.patch.object(reproductor_alternadores, "anunciar") as anunciar:
            reproductor_alternadores.alternar_video(panel)
        self.assertFalse(panel._solo_audio)
        self.assertEqual(panel.btn_toggle_video.GetLabel(), "Ocultar vídeo")
        self.assertEqual(panel.btn_toggle_video.GetName(), "Ocultar vídeo")
        self.assertTrue(self.casilla.IsChecked())
        self.assertEqual(self._leer_clave(), "false")
        anunciar.assert_called_once_with("Vídeo visible")

    def test_sin_medio_solo_cambia_lo_de_la_proxima_vez(self):
        panel = self._panel(solo_audio=False, info=None, video_id="")
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"):
            reproductor_alternadores.alternar_video(panel)
        self.assertTrue(panel._solo_audio)
        self.assertEqual(panel._inst.medios, [])
        self.assertEqual(panel._player.reproducciones, 0)

    def test_grabado_en_marcha_conserva_posicion_sin_releer(self):
        panel = self._panel(solo_audio=False, info=VOD, posicion=42_000)
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"):
            reproductor_alternadores.alternar_video(panel)
        self.assertTrue(panel._solo_audio)
        self.assertEqual(len(panel._inst.medios), 1)
        medio = panel._inst.medios[0]
        self.assertEqual(medio.url, "https://audio.example/a")
        self.assertIn(":no-video", medio.opciones)
        self.assertEqual(panel._player.tiempo, 42_000)
        self.assertIsNone(panel._player.pausa)
        self.assertEqual(panel._player.reproducciones, 1)
        self.assertIs(panel._player.medio, medio)

    def test_grabado_en_pausa_sigue_en_pausa_en_la_misma_posicion(self):
        panel = self._panel(solo_audio=False, info=VOD, pausado=True,
                            estado="paused", posicion=42_000)
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"):
            reproductor_alternadores.alternar_video(panel)
        self.assertTrue(panel._solo_audio)
        self.assertEqual(panel._player.tiempo, 42_000)
        self.assertEqual(panel._player.pausa, 1)
        self.assertEqual(panel._player.reproducciones, 1)
        self.assertFalse(panel._intencion_reproducir)
        panel._mostrar_pausa.assert_called_with(False)
        estado = panel._fijar_estado.call_args[0][0]
        self.assertIn("Pausa", estado)
        self.assertNotIn("Detenido", estado)
        self.assertNotIn("Cargando", estado)
        self.assertIn("0:42", panel.lbl_tiempo.SetLabel.call_args[0][0])
        self.assertEqual(panel._estado_busqueda.confirmada, 42_000)
        self.assertFalse(panel._estado_busqueda.pendiente)

    def test_directo_de_youtube_sigue_en_directo(self):
        info = {"is_live": True, "url": "https://directo.example/live"}
        panel = self._panel(solo_audio=False, info=info, video_id="live1234567",
                            posicion=99_000)
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"):
            reproductor_alternadores.alternar_video(panel)
        self.assertTrue(panel._solo_audio)
        medio = panel._inst.medios[-1]
        self.assertEqual(medio.url, "https://directo.example/live")
        self.assertIn(":no-video", medio.opciones)
        self.assertIsNone(panel._player.tiempo)
        self.assertEqual(panel._player.reproducciones, 1)

    def test_flujo_de_tiktok_sigue_en_directo(self):
        url = "https://flujo.example/live.flv"
        panel = self._panel(solo_audio=False, info=None, video_id="",
                            url_flujo=url)
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"):
            reproductor_alternadores.alternar_video(panel)
        self.assertTrue(panel._solo_audio)
        self.assertEqual(len(panel._inst.medios), 1)
        medio = panel._inst.medios[0]
        self.assertEqual(medio.url, url)
        self.assertIn(":no-video", medio.opciones)
        self.assertIsNone(panel._player.tiempo)

    def test_al_encender_el_video_descarga_la_cache_del_grabado(self):
        panel = self._panel(solo_audio=True, info=VOD, posicion=12_000)
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"):
            reproductor_alternadores.alternar_video(panel)
        self.assertFalse(panel._solo_audio)
        medio = panel._inst.medios[-1]
        self.assertEqual(medio.url, "https://video.example/v")
        self.assertNotIn(":no-video", medio.opciones)
        self.assertEqual(panel._player.tiempo, 12_000)
        panel._descargar_video_cache.assert_called_once_with(
            "vid12345678", panel._gen)

    def test_dos_pulsaciones_seguidas_vale_la_ultima(self):
        panel = self._panel(solo_audio=False, info=VOD, posicion=5_000)
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"):
            reproductor_alternadores.alternar_video(panel)
            primera_gen = panel._gen
            reproductor_alternadores.alternar_video(panel)
        self.assertFalse(panel._solo_audio)
        self.assertEqual(panel.btn_toggle_video.GetLabel(), "Ocultar vídeo")
        self.assertEqual(self._leer_clave(), "false")
        self.assertGreater(panel._gen, primera_gen)
        ultimo = panel._inst.medios[-1]
        self.assertEqual(ultimo.url, "https://video.example/v")
        self.assertNotIn(":no-video", ultimo.opciones)
        panel._descargar_video_cache.assert_called_once_with(
            "vid12345678", panel._gen)

    def test_grabado_detenido_solo_cambia_la_preferencia(self):
        panel = self._panel(solo_audio=False, info=VOD, pausado=True,
                            estado="stopped", posicion=42_000)
        self._alternar_detenido_sin_rearmar(panel)

    def test_directo_de_youtube_detenido_solo_cambia_la_preferencia(self):
        info = {"is_live": True, "url": "https://directo.example/live"}
        panel = self._panel(solo_audio=False, info=info,
                            video_id="live1234567", pausado=True,
                            estado="stopped", posicion=99_000)
        self._alternar_detenido_sin_rearmar(panel)

    def test_flujo_de_tiktok_detenido_solo_cambia_la_preferencia(self):
        panel = self._panel(solo_audio=False, info=None, video_id="",
                            url_flujo="https://flujo.example/live.flv",
                            pausado=True, estado="stopped")
        self._alternar_detenido_sin_rearmar(panel)

    def _alternar_detenido_sin_rearmar(self, panel):
        casilla = panel._marco.mi_rep_video
        casilla.Check(True)
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar") as anunciar:
            reproductor_alternadores.alternar_video(panel)
        self.assertTrue(panel._solo_audio)
        self.assertEqual(panel.btn_toggle_video.GetLabel(), "Mostrar vídeo")
        self.assertEqual(panel.btn_toggle_video.GetName(), "Mostrar vídeo")
        self.assertFalse(casilla.IsChecked())
        self.assertEqual(self._leer_clave(), "true")
        self.assertTrue(panel._config["reproductor_solo_audio"])
        anunciar.assert_called_once_with("Vídeo oculto")
        self.assertEqual(panel._inst.medios, [])
        self.assertIsNone(panel._player.medio)
        self.assertEqual(panel._player.reproducciones, 0)
        self.assertIsNone(panel._player.tiempo)
        self.assertIsNone(panel._player.pausa)
        panel._fijar_estado.assert_not_called()
        panel._mostrar_pausa.assert_not_called()
        panel._descargar_video_cache.assert_not_called()

    def test_grabado_por_relevo_en_pausa_reanuda_en_la_posicion(self):
        panel = self._panel(solo_audio=True, info=DIVIDIDO, pausado=True,
                            estado="paused", posicion=42_000)

        def hilo_sincrono(target, _nombre):
            hilo = mock.Mock()
            hilo.start.side_effect = target
            return hilo

        relevo = mock.Mock()
        relevo.iniciar.return_value = "tcp://127.0.0.1:5555"
        relevo.esperar_listo.return_value = True
        relevo.activo.return_value = True
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"), \
                mock.patch.object(reproductor.diagnostico, "crear_hilo",
                                  side_effect=hilo_sincrono), \
                mock.patch.object(reproductor.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)), \
                mock.patch.object(reproductor.relevo_ffmpeg, "RelevoFfmpeg",
                                  return_value=relevo) as clase:
            reproductor_alternadores.alternar_video(panel)
            self.assertTrue(panel._estado_relevo.vod_por_relevo)
            self.assertEqual(panel._estado_relevo.vod_destino_en_pausa,
                             42_000)
            self.assertFalse(panel._intencion_reproducir)
            self.assertEqual(panel._player.reproducciones, 0)
            self.assertIsNone(panel._player.pausa)
            panel._mostrar_pausa.assert_called_with(False)
            self.assertIn("Pausa", panel._fijar_estado.call_args[0][0])
            panel.cargar = mock.Mock(
                side_effect=AssertionError("no debe recargar"))
            with mock.patch.object(reproductor, "anunciar"):
                panel._toggle_play()
            clase.assert_called_once_with(
                "https://video.example/v", "https://audio.example/a",
                inicio_ms=42_000)
            panel.cargar.assert_not_called()
            self.assertEqual(panel._player.reproducciones, 1)
            self.assertEqual(panel._estado_relevo.vod_base_ms, 42_000)


@unittest.skipUnless(motor_vlc.disponible(), "libVLC no está disponible")
class TestRearmePausaVlcReal(BaseAlternadores):

    def test_grabado_en_pausa_se_rearma_y_reanuda_cerca_de_42_s(self):
        if not motor_vlc.cargar():
            self.skipTest("no se pudo cargar libVLC en esta máquina")
        instancia = motor_vlc.instancia()
        if instancia is None:
            self.skipTest("no se pudo crear la instancia de libVLC")
        ruta = self.carpeta / "silencio.wav"
        with wave.open(str(ruta), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(8000)
            wav.writeframes(b"\x00\x00" * (8000 * 90))
        player = instancia.media_player_new()
        self.addCleanup(player.release)
        panel = self._panel(solo_audio=False, pausado=True, estado="paused",
                            posicion=42_000)
        panel._inst = instancia
        panel._player = player
        panel._info = {"is_live": False, "duration": 90, "formats": [{
            "url": str(ruta), "height": 720, "vcodec": "avc",
            "acodec": "pcm_s16le"}]}
        panel._vol = 0
        panel._muted = True
        panel._timer = mock.Mock()
        panel._imagen_visible = None
        panel.btn_play = _BotonFalso("Pausar")
        panel._ic_pause = mock.Mock()
        panel._ic_play = mock.Mock()
        panel._mostrar_pausa = lambda reproduciendo: (
            reproductor.ReproductorPanel._mostrar_pausa(panel, reproduciendo))
        panel.cargar = mock.Mock(side_effect=AssertionError("no recarga"))
        player.audio_set_volume(0)
        player.set_media(instancia.media_new(str(ruta)))
        player.play()
        limite = time.monotonic() + 5
        while time.monotonic() < limite \
                and panel._estado_vlc_actual() != "playing":
            time.sleep(0.02)
        player.set_time(42_000)
        player.set_pause(1)
        limite = time.monotonic() + 5
        while time.monotonic() < limite \
                and panel._estado_vlc_actual() != "paused":
            time.sleep(0.02)
        self.assertEqual(panel._estado_vlc_actual(), "paused")
        with mock.patch.object(reproductor, "_info_video",
                               side_effect=AssertionError("no lee de nuevo")), \
                mock.patch.object(reproductor_alternadores, "anunciar"), \
                mock.patch.object(reproductor, "anunciar"), \
                mock.patch("guyrapu.voice.sound_player.reproducir"):
            reproductor_alternadores.alternar_video(panel)
            self.assertFalse(panel._intencion_reproducir)
            self.assertEqual(panel.btn_play.GetLabel(), "Reproducir")
            self.assertIn("Pausa", panel._fijar_estado.call_args[0][0])
            limite = time.monotonic() + 5
            while time.monotonic() < limite \
                    and panel._estado_vlc_actual() != "paused":
                time.sleep(0.02)
            self.assertEqual(panel._estado_vlc_actual(), "paused")
            panel._toggle_play()
            self.assertFalse(panel.cargar.called)
            limite = time.monotonic() + 5
            tiempo = -1
            while time.monotonic() < limite:
                tiempo = int(player.get_time() or 0)
                if tiempo >= 39_000:
                    break
                time.sleep(0.05)
        self.assertGreater(tiempo, 39_000, tiempo)
        self.assertLess(tiempo, 50_000, tiempo)


if __name__ == "__main__":
    unittest.main()
