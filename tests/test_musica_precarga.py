# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la preparación de la canción siguiente (`precarga.py`)."""

import time
import unittest
from unittest import mock

from guyrapu.music import enlaces, precarga
from guyrapu.music.coordinador import Coordinador
from guyrapu.music.modelo import Tema
from guyrapu.ui.gui_musica import ControlMusica
from tests import test_gui_musica as musica_falsa


class _AdaptadorFalso:
    """Adaptador mínimo para un `Coordinador` real."""

    def __init__(self):
        self.llamadas = []

    def cargar(self, tema, ficha):
        self.llamadas.append(("cargar", tema.origen, ficha))

    def pausar(self):
        self.llamadas.append(("pausar",))

    def reanudar(self):
        self.llamadas.append(("reanudar",))

    def detener(self):
        self.llamadas.append(("detener",))

    def volumen(self, valor):
        self.llamadas.append(("volumen", valor))

    def tiempo_ms(self):
        return None

    def ir_a(self, ms):
        self.llamadas.append(("ir_a", ms))


class _ControlFalso:
    """Lo que `precarga.armar` necesita de `ControlMusica`."""

    def __init__(self, coordinador):
        self._coordinador = coordinador

    def estado(self):
        return self._coordinador.estado()


class _TemporizadorFalso:
    def __init__(self, ms, funcion):
        self.ms = ms
        self.funcion = funcion
        self.vivo = True

    def Stop(self):
        self.vivo = False


class _ProgramadorFalso:
    """Acumula los temporizadores y los dispara a mano."""

    def __init__(self):
        self.temporizadores = []

    def __call__(self, ms, funcion):
        temporizador = _TemporizadorFalso(ms, funcion)
        self.temporizadores.append(temporizador)
        return temporizador

    def ultimo(self):
        return self.temporizadores[-1]

    def vivos(self):
        return [t for t in self.temporizadores if t.vivo]

    def disparar(self, temporizador=None):
        temporizador = temporizador or self.ultimo()
        if not temporizador.vivo:
            return
        temporizador.vivo = False
        temporizador.funcion()


class _HiloInmediato:
    def __init__(self, target, args):
        self._target = target
        self._args = args

    def start(self):
        self._target(*self._args)


class _HiloDiferido:
    def __init__(self, target, args):
        self._target = target
        self._args = args

    def start(self):
        pass

    def correr(self):
        self._target(*self._args)


def _crear_hilo_inmediato(target, nombre, *, args=(), daemon=True):
    return _HiloInmediato(target, args)


def _tema_link(video_id):
    return Tema(f"https://www.youtube.com/watch?v={video_id}", video_id)


def _info_audio(video_id):
    url = (f"https://r1.googlevideo.com/videoplayback?expire="
           f"{int(time.time()) + 6 * 3600}&id={video_id}")
    return {"duration": 240, "formats": [
        {"vcodec": "none", "acodec": "mp4a", "url": url,
         "language_preference": 10},
    ]}


class TestPreparacion(unittest.TestCase):

    def setUp(self):
        for video_id in ("prec-uno", "prec-dos", "prec-tres"):
            enlaces.CACHE.olvidar(video_id)
            self.addCleanup(enlaces.CACHE.olvidar, video_id)

    def test_p1_al_vencer_la_espera_guarda_la_direccion_de_la_siguiente(self):
        info = _info_audio("prec-dos")
        url = info["formats"][0]["url"]
        programador = _ProgramadorFalso()
        coordinador = Coordinador(_AdaptadorFalso())
        control = _ControlFalso(coordinador)
        with mock.patch.object(enlaces, "_info_video",
                               return_value=info) as info_video, \
                mock.patch.object(precarga.diagnostico, "crear_hilo",
                                  _crear_hilo_inmediato):
            objeto = precarga.armar(control, programador)
            coordinador.reproducir_lista(
                [_tema_link("prec-uno"), _tema_link("prec-dos")])
            objeto.revisar()
            self.assertEqual(programador.ultimo().ms, 20_000)
            programador.disparar()
        info_video.assert_called_once_with("prec-dos")
        self.assertEqual(enlaces.CACHE.buscar("prec-dos", time.time()), url)

    def test_p1_no_pide_si_la_direccion_ya_esta_guardada(self):
        info = _info_audio("prec-dos")
        url = info["formats"][0]["url"]
        enlaces.CACHE.guardar("prec-dos", url, 240)
        programador = _ProgramadorFalso()
        coordinador = Coordinador(_AdaptadorFalso())
        control = _ControlFalso(coordinador)
        with mock.patch.object(precarga.diagnostico, "crear_hilo") as hilo, \
                mock.patch.object(enlaces, "_info_video") as info_video:
            objeto = precarga.armar(control, programador)
            coordinador.reproducir_lista(
                [_tema_link("prec-uno"), _tema_link("prec-dos")])
            objeto.revisar()
            programador.disparar()
        hilo.assert_not_called()
        info_video.assert_not_called()

    def test_p2_al_llegar_se_usa_la_guardada_sin_pedirla_otra_vez(self):
        info = _info_audio("prec-dos")
        url = info["formats"][0]["url"]
        programador = _ProgramadorFalso()
        coordinador = Coordinador(_AdaptadorFalso())
        control = _ControlFalso(coordinador)
        with mock.patch.object(enlaces, "_info_video",
                               return_value=info) as info_video, \
                mock.patch.object(precarga.diagnostico, "crear_hilo",
                                  _crear_hilo_inmediato):
            objeto = precarga.armar(control, programador)
            coordinador.reproducir_lista(
                [_tema_link("prec-uno"), _tema_link("prec-dos")])
            objeto.revisar()
            programador.disparar()
            direccion, del_cache = enlaces.url_audio_con_cache(
                "https://www.youtube.com/watch?v=prec-dos")
        self.assertEqual((direccion, del_cache), (url, True))
        info_video.assert_called_once_with("prec-dos")

    def test_p3_cambiar_de_cancion_antes_cancela_la_espera_anterior(self):
        programador = _ProgramadorFalso()
        pedidos = []
        actual = {"tema": Tema("C:/musica/a.mp3", "A")}
        objeto = precarga.Precarga(
            lambda: _tema_link("prec-dos"), pedidos.append, programador,
            actual=lambda: actual["tema"])
        objeto.revisar()
        viejo = programador.ultimo()
        actual["tema"] = Tema("C:/musica/b.mp3", "B")
        objeto.revisar()
        self.assertFalse(viejo.vivo)
        self.assertEqual(len(programador.vivos()), 1)
        self.assertIsNot(programador.ultimo(), viejo)
        programador.disparar(viejo)
        self.assertEqual(pedidos, [])

    def test_p4_sin_siguiente_conocida_o_con_archivo_no_pide_nada(self):
        local = Tema("C:/musica/a.mp3", "A")
        casos = (
            ("fin", lambda: None),
            ("archivo", lambda: Tema("C:/musica/b.mp3", "B")),
        )
        for nombre, siguiente in casos:
            with self.subTest(caso=nombre), \
                    mock.patch.object(precarga.diagnostico,
                                      "crear_hilo") as hilo:
                programador = _ProgramadorFalso()
                pedidos = []
                objeto = precarga.Precarga(
                    siguiente, pedidos.append, programador,
                    actual=lambda: local)
                objeto.revisar()
                programador.disparar()
                hilo.assert_not_called()
                self.assertEqual(pedidos, [])

    def test_p5_un_fallo_no_avisa_no_reintenta_ni_frena(self):
        programador = _ProgramadorFalso()
        pedidos = []
        actual = {"tema": Tema("C:/musica/a.mp3", "A")}

        def pedir(tema):
            pedidos.append(tema.origen)
            raise RuntimeError("fallo simulado")

        with mock.patch.object(precarga.diagnostico, "crear_hilo",
                               _crear_hilo_inmediato):
            objeto = precarga.Precarga(
                lambda: _tema_link("prec-dos"), pedir, programador,
                actual=lambda: actual["tema"])
            objeto.revisar()
            programador.disparar()
            self.assertEqual(pedidos, [_tema_link("prec-dos").origen])
            self.assertEqual(len(programador.temporizadores), 1)
            self.assertEqual(programador.vivos(), [])
            actual["tema"] = Tema("C:/musica/b.mp3", "B")
            objeto.revisar()
            self.assertEqual(len(programador.vivos()), 1)

    def test_p5_al_llegar_la_cancion_se_pide_como_hoy(self):
        info = _info_audio("prec-dos")
        url = info["formats"][0]["url"]
        programador = _ProgramadorFalso()
        coordinador = Coordinador(_AdaptadorFalso())
        control = _ControlFalso(coordinador)
        with mock.patch.object(
                enlaces, "_info_video",
                side_effect=[enlaces.ErrorEnlace("fallo"), info]) as info_video, \
                mock.patch.object(precarga.diagnostico, "crear_hilo",
                                  _crear_hilo_inmediato):
            objeto = precarga.armar(control, programador)
            coordinador.reproducir_lista(
                [_tema_link("prec-uno"), _tema_link("prec-dos")])
            objeto.revisar()
            programador.disparar()
            self.assertIsNone(enlaces.CACHE.buscar("prec-dos", time.time()))
            direccion, del_cache = enlaces.url_audio_con_cache(
                "https://www.youtube.com/watch?v=prec-dos")
        self.assertEqual((direccion, del_cache), (url, False))
        self.assertEqual(info_video.call_count, 2)

    def test_una_preparacion_a_la_vez(self):
        programador = _ProgramadorFalso()
        pedidos = []
        actual = {"tema": Tema("C:/musica/a.mp3", "A")}
        creados = []

        def crear_hilo(target, nombre, *, args=(), daemon=True):
            hilo = _HiloDiferido(target, args)
            creados.append(hilo)
            return hilo

        with mock.patch.object(precarga.diagnostico, "crear_hilo", crear_hilo):
            objeto = precarga.Precarga(
                lambda: _tema_link("prec-dos"), pedidos.append, programador,
                actual=lambda: actual["tema"])
            objeto.revisar()
            programador.disparar()
            actual["tema"] = Tema("C:/musica/b.mp3", "B")
            objeto.revisar()
            programador.disparar()
            self.assertEqual(len(creados), 1)
            self.assertEqual(pedidos, [])
            creados[0].correr()
        self.assertEqual(pedidos, [_tema_link("prec-dos")])

    def test_cambios_que_no_son_de_cancion_no_reinician_la_espera(self):
        programador = _ProgramadorFalso()
        coordinador = Coordinador(_AdaptadorFalso())
        control = _ControlFalso(coordinador)
        objeto = precarga.armar(control, programador)
        self.addCleanup(objeto.cerrar)
        coordinador.reproducir_lista(
            [_tema_link("prec-uno"), _tema_link("prec-dos")])
        objeto.revisar()
        temporizador = programador.ultimo()
        coordinador.fijar_volumen(40)
        coordinador.alternar_pausa()
        coordinador.fijar_aleatorio(True)
        objeto.revisar()
        self.assertTrue(temporizador.vivo)
        self.assertEqual(programador.vivos(), [temporizador])

    def test_al_vencer_pregunta_cual_sigue_en_ese_momento(self):
        programador = _ProgramadorFalso()
        pedidos = []
        siguiente = {"tema": _tema_link("prec-dos")}
        objeto = precarga.Precarga(
            lambda: siguiente["tema"], pedidos.append, programador,
            actual=lambda: Tema("C:/musica/a.mp3", "A"))
        objeto.revisar()
        siguiente["tema"] = _tema_link("prec-tres")
        with mock.patch.object(precarga.diagnostico, "crear_hilo",
                               _crear_hilo_inmediato):
            programador.disparar()
        self.assertEqual(pedidos, [_tema_link("prec-tres")])

    def test_p7_al_cerrar_cancela_la_espera_pendiente(self):
        programador = _ProgramadorFalso()
        pedidos = []
        objeto = precarga.Precarga(
            lambda: _tema_link("prec-dos"), pedidos.append, programador,
            actual=lambda: Tema("C:/musica/a.mp3", "A"))
        objeto.revisar()
        temporizador = programador.ultimo()
        objeto.cerrar()
        self.assertFalse(temporizador.vivo)
        self.assertEqual(programador.vivos(), [])
        programador.disparar(temporizador)
        self.assertEqual(pedidos, [])

    def test_p7_el_hilo_de_preparar_es_daemon(self):
        programador = _ProgramadorFalso()
        creados = []

        def crear_hilo(target, nombre, *, args=(), daemon=True):
            creados.append((nombre, daemon))
            return _HiloDiferido(target, args)

        objeto = precarga.Precarga(
            lambda: _tema_link("prec-dos"), lambda _tema: None, programador,
            actual=lambda: Tema("C:/musica/a.mp3", "A"))
        with mock.patch.object(precarga.diagnostico, "crear_hilo", crear_hilo):
            objeto.revisar()
            programador.disparar()
        self.assertEqual(creados, [("musica-precarga", True)])


class TestEnLaMusicaDeLaApp(unittest.TestCase):
    """La espera la mueve `ControlMusica`, no solo quien la llama a mano."""

    def test_empieza_con_la_cancion_se_renueva_al_cambiar_y_muere_al_cerrar(self):
        with musica_falsa._entorno() as env:
            control = ControlMusica(musica_falsa._frame())

            def esperas():
                return [t for t in env.programador.temporizadores
                        if t.vivo and t.ms == precarga.ESPERA_MS]

            self.assertEqual(esperas(), [])
            control._asegurar_motor(
                lambda: control._coordinador.reproducir_lista(
                    [_tema_link("prec-uno"), _tema_link("prec-dos")]))
            primera = esperas()
            self.assertEqual(len(primera), 1)
            control._al_cambiar(control._coordinador.siguiente())
            segunda = esperas()
            self.assertEqual(len(segunda), 1)
            self.assertIsNot(segunda[0], primera[0])
            control.cerrar()
            self.assertEqual(esperas(), [])


if __name__ == "__main__":
    unittest.main()
