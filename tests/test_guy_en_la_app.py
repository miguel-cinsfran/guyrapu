# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la unión de Guy con la ventana principal, sin abrir ventanas."""

from contextlib import contextmanager
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.core.config import TIPO_SUPERCHAT, TIPO_TEXTO
from guyrapu.core.tomas_sonido import Selector
from guyrapu.ui import guy_en_la_app as modulo
from guyrapu.voice import sound_player


class RitmoFalso:

    def __init__(self):
        self.app = []

    def sono_la_app(self, ahora):
        self.app.append(ahora)


class GuyFalso:

    def __init__(self):
        self.reacciones = []
        self.ritmo = RitmoFalso()

    def reaccionar(self, suceso, ahora=None):
        self.reacciones.append((suceso, ahora))


class AmbienteFalso:

    def __init__(self):
        self.llamadas = []
        self.atenuado = []

    def poner(self, momento, nivel):
        self.llamadas.append(("poner", momento, nivel))

    def callar(self):
        self.llamadas.append(("callar",))

    def atenuar(self, si):
        self.atenuado.append(si)

    def cerrar(self):
        self.llamadas.append(("cerrar",))


class VentanaFalsa:

    def __init__(self):
        self._alive = True
        self.shown = True
        self.iconizada = False
        self.activa = True
        self.otras = []
        self._obs_transmitiendo = False
        self._supervisor = None
        self._obs_vigilante = None
        self._conectado = True
        self._worker = SimpleNamespace(hablando=lambda: False)
        self._musica = SimpleNamespace(estado=lambda: None)
        self._rep_panel = SimpleNamespace(
            _intencion_reproducir=False,
            _estado_vlc_actual=lambda: "stopped")

    def IsShown(self):
        return self.shown

    def IsIconized(self):
        return self.iconizada

    def IsActive(self):
        return self.activa


class VigilanteFalso:

    def __init__(self, transmision=None, grabacion=None, error=None):
        self.transmision = transmision or {}
        self.grabacion = grabacion or {}
        self.error = error

    def estado(self):
        if self.error is not None:
            raise self.error
        return SimpleNamespace(transmision=self.transmision,
                               grabacion=self.grabacion, escena="")


class VentanaAbierta:
    def __init__(self, mostrada=True):
        self.mostrada = mostrada

    def IsShown(self):
        return self.mostrada


class MusicaSonando:
    def __init__(self, pausado=False, terminado=False):
        self._estado = SimpleNamespace(actual=object(), pausado=pausado,
                                       terminado=terminado)

    def estado(self):
        return self._estado


def _registro(tipo=TIPO_TEXTO, autor="Ana", plataforma="youtube"):
    return SimpleNamespace(tipo=tipo, autor=autor, plataforma=plataforma,
                           identificador="")


class BaseGuy(unittest.TestCase):

    def setUp(self):
        self._parches = []
        for nombre, valor in (("_oyente", None),
                              ("_silenciado_usuario", False),
                              ("_activo", True)):
            parche = mock.patch.object(sound_player, nombre, valor)
            parche.start()
            self._parches.append(parche)
        parche = mock.patch.object(
            modulo.wx, "CallAfter",
            side_effect=lambda funcion, *args, **kwargs: funcion(
                *args, **kwargs))
        parche.start()
        self._parches.append(parche)
        self.addCleanup(self._soltar)

    def _soltar(self):
        sound_player.escuchar(None)
        for parche in reversed(self._parches):
            parche.stop()

    @contextmanager
    def _coord(self, frame=None, guy=None, **opciones):
        frame = frame or VentanaFalsa()
        guy = guy or GuyFalso()
        with mock.patch.object(
                modulo.wx, "GetTopLevelWindows",
                side_effect=lambda: [frame] + list(frame.otras)):
            coord = modulo.GuyEnLaApp(frame, guy, **opciones)
            try:
                yield frame, guy, coord
            finally:
                coord.cerrar()

    def _sonidos(self):
        directorio = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(directorio.cleanup)
        ruta = Path(directorio.name) / "evento.wav"
        ruta.touch()
        eventos = {
            "conectado": ruta, "al_aire": ruta,
            "regalo_chico": ruta, "regalo_mediano": ruta,
            "regalo_grande": ruta, "superchat": ruta,
            "seguir": ruta, "nuevo_miembro": ruta,
            "chat_cortado": ruta, "restream_sin_senal": ruta,
            "chat_reconectado": ruta, "restream_senal_vuelve": ruta,
            "fin_directo": ruta, "directo_finalizado": ruta,
            "desconectado": ruta,
        }
        parches = (
            mock.patch.object(sound_player, "_eventos", eventos),
            mock.patch.object(sound_player, "_tomas", {}),
            mock.patch.object(sound_player, "_selector", Selector()),
            mock.patch.object(sound_player, "_backend_winmm", False),
            mock.patch.object(sound_player, "_ultimo_sonido", None),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        parche = mock.patch.object(sound_player, "_reproducir_fallback")
        fallback = parche.start()
        self.addCleanup(parche.stop)
        return fallback


class TestP1SonidoPorSuCuenta(BaseGuy):

    def test_suena_solo_con_todo_en_orden(self):
        with self._coord() as (frame, _guy, coord):
            self.assertTrue(coord.puede_sonar_solo())
            frame.otras.append(VentanaAbierta(mostrada=False))
            self.assertTrue(coord.puede_sonar_solo())

    def test_cada_causa_de_silencio_lo_calla(self):
        causas = (
            ("ventana_inactiva",
             lambda f, c: setattr(f, "activa", False)),
            ("ventana_oculta",
             lambda f, c: setattr(f, "shown", False)),
            ("ventana_minimizada",
             lambda f, c: setattr(f, "iconizada", True)),
            ("otra_ventana",
             lambda f, c: f.otras.append(VentanaAbierta())),
            ("transmitiendo_app",
             lambda f, c: setattr(f, "_obs_transmitiendo", True)),
            ("supervisor",
             lambda f, c: setattr(f, "_supervisor", object())),
            ("transmitiendo_obs",
             lambda f, c: setattr(f, "_obs_vigilante", VigilanteFalso(
                 transmision={"outputActive": True}))),
            ("grabando_obs",
             lambda f, c: setattr(f, "_obs_vigilante", VigilanteFalso(
                 grabacion={"outputActive": True}))),
            ("silenciado_f7",
             lambda f, c: sound_player.silenciar_todo(True)),
            ("sonidos_apagados",
             lambda f, c: setattr(sound_player, "_activo", False)),
            ("musica",
             lambda f, c: setattr(f, "_musica", MusicaSonando())),
            ("video_reproduciendo",
             lambda f, c: setattr(
                 f._rep_panel, "_intencion_reproducir", True)),
            ("video_vlc",
             lambda f, c: setattr(
                 f._rep_panel, "_estado_vlc_actual",
                 lambda: "playing")),
            ("voz_hablando",
             lambda f, c: setattr(
                 f, "_worker", SimpleNamespace(hablando=lambda: True))),
            ("opcion_apagada",
             lambda f, c: c.cambiar_opciones(sonidos_solos=False)),
        )
        for nombre, romper in causas:
            with self.subTest(causa=nombre):
                sound_player.silenciar_todo(False)
                sound_player._activo = True
                with self._coord() as (frame, _guy, coord):
                    self.assertTrue(coord.puede_sonar_solo())
                    romper(frame, coord)
                    self.assertFalse(coord.puede_sonar_solo())

    def test_musica_en_pausa_no_calla(self):
        with self._coord() as (frame, _guy, coord):
            frame._musica = MusicaSonando(pausado=True)
            self.assertTrue(coord.puede_sonar_solo())
            frame._musica = MusicaSonando(terminado=True)
            self.assertTrue(coord.puede_sonar_solo())

    def test_un_error_al_leer_obs_calla_todo(self):
        frame = VentanaFalsa()
        frame._obs_vigilante = VigilanteFalso(error=RuntimeError("OBS caído"))
        with self._coord(frame=frame) as (_f, _guy, coord):
            self.assertFalse(coord.puede_sonar_solo())
            with mock.patch.object(modulo.logger, "debug"):
                self.assertEqual((True, True), coord._obs_activo())


class TestP2Reacciones(BaseGuy):

    def test_reacciona_a_cada_evento_pidiendo_el_sonido_de_verdad(self):
        esperados = {
            "conectado": "conectado",
            "al_aire": "al_aire",
            "regalo_chico": "regalo",
            "regalo_mediano": "regalo",
            "regalo_grande": "regalo",
            "superchat": "regalo",
            "seguir": "seguidor",
            "nuevo_miembro": "miembro",
            "chat_cortado": "corte",
            "restream_sin_senal": "corte",
            "chat_reconectado": "vuelta",
            "restream_senal_vuelve": "vuelta",
            "fin_directo": "fin",
            "directo_finalizado": "fin",
        }
        fallback = self._sonidos()
        with self._coord() as (_frame, guy, _coord):
            for evento, suceso in esperados.items():
                with self.subTest(evento=evento):
                    antes = len(guy.ritmo.app)
                    sound_player.reproducir(evento)
                    self.assertEqual(suceso, guy.reacciones[-1][0])
                    self.assertEqual(antes + 1, len(guy.ritmo.app))
        self.assertEqual(fallback.call_count, len(esperados))

    def test_con_f7_silenciado_reacciona_pero_no_calla_a_guy(self):
        self._sonidos()
        sound_player.silenciar_todo(True)
        with self._coord() as (_frame, guy, _coord):
            sound_player.reproducir("al_aire")
            self.assertEqual("al_aire", guy.reacciones[-1][0])
            self.assertEqual([], guy.ritmo.app)
        sound_player.silenciar_todo(False)

    def test_los_sonidos_de_guy_no_le_llegan(self):
        self._sonidos()
        with self._coord() as (_frame, guy, _coord):
            sound_player.reproducir("guy_campana")
            self.assertEqual([], guy.reacciones)
            self.assertEqual([], guy.ritmo.app)


class TestP3P4Cuenta(BaseGuy):

    def test_chat_callado_avisa_una_vez_y_un_mensaje_lo_reinicia(self):
        reloj = [100.0]
        with self._coord(reloj=lambda: reloj[0]) as (_frame, guy, coord):
            coord._procesar_sonido("conectado", False)
            guy.reacciones.clear()
            reloj[0] = 399.0
            coord.poner_al_dia()
            self.assertEqual([], guy.reacciones)
            reloj[0] = 400.0
            coord.poner_al_dia()
            self.assertEqual([("callado", 400.0)], guy.reacciones)
            reloj[0] = 401.0
            coord.poner_al_dia()
            self.assertEqual(1, len(guy.reacciones))
            coord.registrar_mensaje(_registro(autor="Ana"))
            reloj[0] = 700.0
            coord.poner_al_dia()
            self.assertEqual(1, len(guy.reacciones))
            reloj[0] = 701.0
            coord.poner_al_dia()
            self.assertEqual(2, len(guy.reacciones))

    def test_cuenta_personas_regalos_y_minutos(self):
        reloj = [100.0]
        with self._coord(reloj=lambda: reloj[0]) as (_frame, _guy, coord):
            coord._procesar_sonido("conectado", False)
            coord.registrar_mensaje(_registro(autor="Ana"))
            coord.registrar_mensaje(_registro(autor="Ana"))
            coord.registrar_mensaje(_registro(autor="Beto"))
            coord.registrar_mensaje(_registro(tipo=TIPO_SUPERCHAT,
                                              autor="Carla"))
            reloj[0] = 100.0 + 25 * 60
            self.assertEqual(
                {"mensajes": 3, "personas": 2, "regalos": 1, "minutos": 25},
                coord.datos())

    def test_chat_reconectado_no_reinicia_la_cuenta(self):
        reloj = [100.0]
        with self._coord(reloj=lambda: reloj[0]) as (_frame, _guy, coord):
            coord._procesar_sonido("conectado", False)
            coord.registrar_mensaje(_registro(autor="Ana"))
            coord._procesar_sonido("chat_reconectado", False)
            self.assertEqual(1, coord.datos()["mensajes"])
            coord._procesar_sonido("conectado", False)
            self.assertEqual(0, coord.datos()["mensajes"])

    def test_el_fin_de_sesion_con_el_sonido_de_verdad_cierra_la_cuenta(self):
        self._sonidos()
        for evento in ("desconectado", "fin_directo",
                       "directo_finalizado"):
            with self.subTest(evento=evento):
                reloj = [100.0]
                with self._coord(reloj=lambda: reloj[0]) as (frame, guy,
                                                             coord):
                    frame._conectado = True
                    sound_player.reproducir("conectado")
                    coord.registrar_mensaje(_registro(autor="Ana"))
                    reloj[0] = 400.0
                    sound_player.reproducir(evento)
                    guy.reacciones.clear()
                    reloj[0] = 1000.0
                    coord.poner_al_dia()
                    self.assertEqual([], guy.reacciones)
                    self.assertEqual(5, coord.datos()["minutos"])
                    reloj[0] = 1200.0
                    sound_player.reproducir("conectado")
                    self.assertEqual(0, coord.datos()["mensajes"])
                    self.assertEqual(0, coord.datos()["minutos"])

    def test_sin_conexion_segun_la_ventana_no_avisa_callado(self):
        reloj = [100.0]
        with self._coord(reloj=lambda: reloj[0]) as (frame, guy, coord):
            coord._procesar_sonido("conectado", False)
            guy.reacciones.clear()
            frame._conectado = False
            reloj[0] = 400.0
            coord.poner_al_dia()
            self.assertEqual([], guy.reacciones)

    def test_riel_conecta_datos_voz_y_sonido_al_tocar(self):
        from guyrapu.ui import riel
        with self._coord() as (_frame, guy, coord):
            coordinador = riel.Riel.__new__(riel.Riel)
            coordinador._guy_app = coord
            self.assertEqual(coord.datos(), coordinador._datos_guy())
            self.assertTrue(coordinador._puede_sonar_solo())
            self.assertFalse(coordinador._hablando())
            with mock.patch.object(riel, "_snd") as sonido:
                coordinador._sonar_al_tocar("campana")
            sonido.reproducir.assert_called_once_with("guy_campana")
            coord.cambiar_opciones(sonidos_al_tocar=False)
            with mock.patch.object(riel, "_snd") as sonido:
                coordinador._sonar_al_tocar("campana")
            sonido.reproducir.assert_not_called()


class TestP6P7Ambiente(BaseGuy):

    def _hora(self, hora):
        return lambda: hora[0]

    def test_p7_opcion_apagada_no_abre_salida_de_audio(self):
        with self._coord() as (_frame, _guy, coord):
            self.assertFalse(coord.opciones.ambiente)
            self.assertEqual(0.5, coord.opciones.volumen_ambiente)
            self.assertTrue(coord.opciones.sonidos_solos)
            self.assertTrue(coord.opciones.sonidos_al_tocar)
            with mock.patch(
                    "guyrapu.voice.ambiente.Ambiente",
                    side_effect=AssertionError("se abrió el ambiente")):
                for _ in range(10):
                    coord.poner_al_dia()
            coord.cerrar()

    def test_p6_ambiente_llena_y_no_repite_poner_en_diez_segundos(self):
        from datetime import time as hora
        reloj = [100.0]
        momento = [hora(12, 0)]
        llamadas = []
        ambiente = AmbienteFalso()

        def crear():
            llamadas.append(1)
            return ambiente

        with self._coord(
                crear_ambiente=crear, reloj=lambda: reloj[0],
                hora=lambda: momento[0],
                opciones=modulo.OpcionesGuy(ambiente=True)
        ) as (_frame, _guy, coord):
            for _ in range(10):
                coord.poner_al_dia()
                reloj[0] += 1.0
            self.assertEqual([("poner", "dia", 0.5)], ambiente.llamadas)
            momento[0] = hora(20, 0)
            coord.poner_al_dia()
            self.assertEqual(2, len(ambiente.llamadas))
            self.assertEqual(("poner", "noche", 0.5),
                             ambiente.llamadas[-1])
            coord.cambiar_opciones(volumen_ambiente=0.3)
            self.assertEqual(("poner", "noche", 0.3),
                             ambiente.llamadas[-1])
            self.assertEqual(3, len(ambiente.llamadas))
            self.assertEqual(1, len(llamadas))

    def test_p6_baja_mientras_habla_la_voz(self):
        from datetime import time as hora
        with self._coord(
                hora=lambda: hora(12, 0), crear_ambiente=AmbienteFalso,
                opciones=modulo.OpcionesGuy(ambiente=True)
        ) as (frame, _guy, coord):
            coord.poner_al_dia()
            ambiente = coord._ambiente
            frame._worker = SimpleNamespace(hablando=lambda: True)
            coord.poner_al_dia()
            self.assertEqual([True], ambiente.atenuado)
            frame._worker = SimpleNamespace(hablando=lambda: False)
            coord.poner_al_dia()
            self.assertEqual([True, False], ambiente.atenuado)

    def test_p6_se_calla_con_el_fundido_al_transmitir_o_grabar(self):
        from datetime import time as hora
        for causa, vigilante in (
                ("transmitir", VigilanteFalso(
                    transmision={"outputActive": True})),
                ("grabar", VigilanteFalso(
                    grabacion={"outputActive": True}))):
            with self.subTest(causa=causa):
                with self._coord(
                        hora=lambda: hora(12, 0),
                        crear_ambiente=AmbienteFalso,
                        opciones=modulo.OpcionesGuy(ambiente=True)
                ) as (frame, _guy, coord):
                    coord.poner_al_dia()
                    ambiente = coord._ambiente
                    frame._obs_vigilante = vigilante
                    coord.poner_al_dia()
                    coord.poner_al_dia()
                    self.assertEqual([("poner", "dia", 0.5), ("callar",)],
                                     ambiente.llamadas)

    def test_p6_la_regla_calla_por_cada_causa(self):
        from datetime import time as hora
        causas = (
            ("sonidos_silenciados",
             lambda f, c: sound_player.silenciar_todo(True)),
            ("musica", lambda f, c: setattr(f, "_musica", MusicaSonando())),
            ("video", lambda f, c: setattr(
                f._rep_panel, "_intencion_reproducir", True)),
            ("segundo_plano",
             lambda f, c: setattr(f, "activa", False)),
            ("apagada", lambda f, c: c.cambiar_opciones(ambiente=False)),
        )
        for nombre, romper in causas:
            with self.subTest(causa=nombre):
                sound_player.silenciar_todo(False)
                with self._coord(
                        hora=lambda: hora(12, 0),
                        crear_ambiente=AmbienteFalso,
                        opciones=modulo.OpcionesGuy(ambiente=True)
                ) as (frame, _guy, coord):
                    coord.poner_al_dia()
                    ambiente = coord._ambiente
                    romper(frame, coord)
                    coord.poner_al_dia()
                    self.assertEqual(("callar",), ambiente.llamadas[-1])

    def test_p6_un_error_al_leer_obs_calla_el_ambiente(self):
        from datetime import time as hora
        with self._coord(
                hora=lambda: hora(12, 0), crear_ambiente=AmbienteFalso,
                opciones=modulo.OpcionesGuy(ambiente=True)
        ) as (frame, _guy, coord):
            coord.poner_al_dia()
            ambiente = coord._ambiente
            frame._obs_vigilante = VigilanteFalso(error=RuntimeError("OBS"))
            with mock.patch.object(modulo.logger, "debug"):
                coord.poner_al_dia()
            self.assertEqual(("callar",), ambiente.llamadas[-1])
            self.assertFalse(coord.puede_sonar_solo())

    def test_p6_al_cerrar_se_cierra_el_ambiente_y_el_oyente(self):
        from datetime import time as hora
        with self._coord(
                hora=lambda: hora(12, 0), crear_ambiente=AmbienteFalso,
                opciones=modulo.OpcionesGuy(ambiente=True)
        ) as (_frame, guy, coord):
            coord.poner_al_dia()
            ambiente = coord._ambiente
            coord.cerrar()
            self.assertIn(("cerrar",), ambiente.llamadas)
            sound_player.reproducir("al_aire")
            self.assertEqual([], guy.reacciones)

    def test_p7_el_ambiente_no_depende_de_mostrar_a_guy(self):
        from datetime import time as hora
        with self._coord(
                hora=lambda: hora(12, 0), crear_ambiente=AmbienteFalso,
                opciones=modulo.OpcionesGuy(ambiente=True, mostrar=False)
        ) as (_frame, _guy, coord):
            coord.poner_al_dia()
            self.assertIsNotNone(coord._ambiente)
            self.assertEqual([("poner", "dia", 0.5)],
                             coord._ambiente.llamadas)


class TestMedidorCuadroLento(unittest.TestCase):

    def test_avisa_una_sola_vez_al_promediar_por_encima_del_umbral(self):
        from guyrapu.ui.guy import medidor
        medidor_cuadro = medidor.Medidor()
        for _ in range(medidor.MUESTRAS_LENTO - 1):
            self.assertFalse(medidor_cuadro.medir(medidor.UMBRAL_LENTO_MS + 1))
        self.assertTrue(medidor_cuadro.medir(medidor.UMBRAL_LENTO_MS + 1))
        self.assertFalse(medidor_cuadro.medir(medidor.UMBRAL_LENTO_MS + 1))

    def test_no_avisa_si_el_promedio_no_pasa_del_umbral(self):
        from guyrapu.ui.guy import medidor
        medidor_cuadro = medidor.Medidor()
        for _ in range(medidor.MUESTRAS_LENTO):
            self.assertFalse(medidor_cuadro.medir(medidor.UMBRAL_LENTO_MS))


class TestP5AnuncioPorSuCuenta(BaseGuy):

    def _causas(self):
        return (
            ("ventana_inactiva",
             lambda f, c: setattr(f, "activa", False)),
            ("ventana_oculta",
             lambda f, c: setattr(f, "shown", False)),
            ("ventana_minimizada",
             lambda f, c: setattr(f, "iconizada", True)),
            ("otra_ventana",
             lambda f, c: f.otras.append(VentanaAbierta())),
            ("transmitiendo_app",
             lambda f, c: setattr(f, "_obs_transmitiendo", True)),
            ("supervisor",
             lambda f, c: setattr(f, "_supervisor", object())),
            ("transmitiendo_obs",
             lambda f, c: setattr(f, "_obs_vigilante", VigilanteFalso(
                 transmision={"outputActive": True}))),
            ("grabando_obs",
             lambda f, c: setattr(f, "_obs_vigilante", VigilanteFalso(
                 grabacion={"outputActive": True}))),
            ("silenciado_f7",
             lambda f, c: sound_player.silenciar_todo(True)),
            ("sonidos_apagados",
             lambda f, c: setattr(sound_player, "_activo", False)),
            ("musica",
             lambda f, c: setattr(f, "_musica", MusicaSonando())),
            ("video_reproduciendo",
             lambda f, c: setattr(
                 f._rep_panel, "_intencion_reproducir", True)),
            ("video_vlc",
             lambda f, c: setattr(
                 f._rep_panel, "_estado_vlc_actual", lambda: "playing")),
            ("voz_hablando",
             lambda f, c: setattr(
                 f, "_worker", SimpleNamespace(hablando=lambda: True))),
            ("opcion_apagada",
             lambda f, c: c.cambiar_opciones(anunciar=False)),
        )

    def test_p5_anuncia_aunque_los_sonidos_esten_en_ninguno(self):
        with self._coord(
                opciones=modulo.OpcionesGuy(
                    anunciar=True, sonidos_solos=False,
                    sonidos_al_tocar=False)) as (_frame, _guy, coord):
            self.assertFalse(coord.puede_sonar_solo())
            self.assertTrue(coord.puede_anunciar_solo())

    def test_p5_cada_causa_de_silencio_lo_calla(self):
        for nombre, romper in self._causas():
            with self.subTest(causa=nombre):
                sound_player.silenciar_todo(False)
                sound_player._activo = True
                with self._coord(
                        opciones=modulo.OpcionesGuy(
                            anunciar=True, sonidos_solos=False,
                            sonidos_al_tocar=False)) as (frame, _guy, coord):
                    self.assertTrue(coord.puede_anunciar_solo())
                    romper(frame, coord)
                    self.assertFalse(coord.puede_anunciar_solo())
                    coord.cambiar_opciones(anunciar=True)


class TestP8ArranqueYAplicacion(BaseGuy):

    def test_p8_opciones_desde_config_traduce_todo(self):
        opciones = modulo.opciones_desde_config({
            "guy_mostrar": False,
            "guy_movimientos": "al_tocar",
            "guy_sonidos": "ninguno",
            "guy_anunciar": True,
            "guy_ambiente": True,
            "guy_volumen_ambiente": 30,
        })
        self.assertEqual(modulo.OpcionesGuy(
            mostrar=False, movimiento="al_tocar", sonidos_solos=False,
            sonidos_al_tocar=False, anunciar=True, ambiente=True,
            volumen_ambiente=0.3), opciones)

    def test_p8_aplicar_cambios_lleva_las_opciones_a_guy(self):
        from guyrapu.ui import gui_aplicar_preferencias
        frame = mock.Mock()
        frame._config = {
            "motor": "sapi", "voz": "Voz A", "atajos_raw": {},
            "guy_mostrar": False, "guy_movimientos": "ninguno",
            "guy_sonidos": "al_tocar", "guy_anunciar": True,
            "guy_ambiente": True, "guy_volumen_ambiente": 80,
        }
        frame._worker.motor_activo.return_value = "sapi"
        frame._worker.salida_voz = ""
        frame._voces_menu = []
        frame._conectado = False
        gui_aplicar_preferencias.aplicar_cambios(frame, anunciar=False)
        frame._riel.aplicar_opciones.assert_called_once_with(
            modulo.OpcionesGuy(
                mostrar=False, movimiento="ninguno", sonidos_solos=False,
                sonidos_al_tocar=True, anunciar=True, ambiente=True,
                volumen_ambiente=0.8))


class TestPuntos7Y8(unittest.TestCase):

    def setUp(self):
        from tests.ventanas_prueba import app_de_prueba, destruir
        self.app = app_de_prueba()
        import wx
        from guyrapu.ui.guy import boton as modulo_boton
        self.wx = wx
        self.modulo_boton = modulo_boton
        self.ventana = wx.Frame(None, size=(320, 600))
        self.addCleanup(destruir, self.ventana)
        self.anuncios = []
        self.sonidos = []

    def _boton(self, **extra):
        import datetime
        from guyrapu.ui.guy import vida
        kwargs = dict(anunciar=self.anuncios.append,
                      sonar=self.sonidos.append, movimiento=vida.TODO,
                      reloj=lambda: datetime.time(12, 0))
        kwargs.update(extra)
        boton = self.modulo_boton.BotonGuy(self.ventana, "#0A3634", **kwargs)
        self.addCleanup(self._destruir_boton, boton)
        self.ventana.Show()
        boton.Show()
        self.wx.Yield()
        return boton

    @staticmethod
    def _destruir_boton(boton):
        from tests.ventanas_prueba import destruir
        destruir(boton)

    @staticmethod
    def _pulsar(boton):
        import wx
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)

    def test_p7_movimiento_ninguno_no_calla_el_sonido_al_activarlo(self):
        from guyrapu.ui.guy import vida
        boton = self._boton(movimiento=vida.NINGUNO)
        self._pulsar(boton)
        self.assertIsNone(boton._gesto)
        self.assertEqual(1, len(self.anuncios))
        self.assertEqual(["campana"], self.sonidos)

    def test_p7_sin_sonidos_no_quita_los_movimientos(self):
        from guyrapu.ui.guy import vida
        boton = self._boton(sonar=None)
        with mock.patch.object(
                self.modulo_boton, "_animaciones_activas",
                return_value=True), \
                mock.patch.object(self.modulo_boton, "time") as reloj:
            reloj.monotonic.return_value = 1000.0
            boton.poner_estado("leyendo el chat", vida.LEYENDO)
        self.assertEqual("cantar_alto", boton._gesto)

    def test_p8_con_al_tocar_o_ninguno_no_hay_gestos_ni_anuncios_solos(self):
        from guyrapu.ui.guy import vida
        for modo in (vida.AL_TOCAR, vida.NINGUNO):
            with self.subTest(modo=modo):
                self.anuncios.clear()
                self.sonidos.clear()
                boton = self._boton(
                    movimiento=modo, puede_anunciar_solo=lambda: True)
                with mock.patch.object(boton._vida, "esperar") as esperar:
                    boton._proxima_espera = 0.0
                    boton._al_ocio(None)
                esperar.assert_not_called()
                self.assertEqual([], self.anuncios)
                self.assertEqual([], self.sonidos)
                self.assertIsNone(boton._gesto)

    def test_p5_anuncia_el_gesto_solo_con_el_texto_de_gesto(self):
        from guyrapu.ui.guy import textos
        with mock.patch.object(
                self.modulo_boton, "_animaciones_activas",
                return_value=True), \
                mock.patch.object(self.modulo_boton, "time") as reloj:
            reloj.monotonic.return_value = 1000.0
            reloj.perf_counter.return_value = 1000.0
            boton = self._boton(
                puede_sonar_solo=lambda: False,
                puede_anunciar_solo=lambda: True)
            boton._proxima_espera = 1000.0
            boton._proximo_parpadeo = 2000.0
            boton._fin_parpadeo = None
            with mock.patch.object(
                    boton._vida, "esperar",
                    return_value=("ladear", 12.0)):
                boton._al_ocio(None)
        self.assertEqual(1, len(self.anuncios))
        self.assertIn(self.anuncios[0], textos.TEXTOS["ladear"])
        self.assertEqual([], self.sonidos)

    def test_p5_no_anuncia_parpadeos_ni_reacciones(self):
        with mock.patch.object(
                self.modulo_boton, "_animaciones_activas",
                return_value=True), \
                mock.patch.object(self.modulo_boton, "time") as reloj:
            reloj.monotonic.return_value = 1000.0
            reloj.perf_counter.return_value = 1000.0
            boton = self._boton(
                puede_sonar_solo=lambda: False,
                puede_anunciar_solo=lambda: True)
            boton._proxima_espera = 2000.0
            boton._proximo_parpadeo = 1000.0
            boton._fin_parpadeo = None
            boton._al_ocio(None)
            self.assertTrue(boton._parpadeando)
            boton.reaccionar("regalo", 1000.0)
        self.assertEqual([], self.anuncios)
        self.assertEqual([], self.sonidos)


if __name__ == "__main__":
    unittest.main()
