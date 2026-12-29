# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del reproductor de sonidos sin usar el backend real."""

import itertools
import queue
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

from guyrapu.core.tomas_sonido import Selector
from guyrapu.voice import sound_player


def _crear_wav(ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"\0\0" * 80)


class PruebasBarridoAlias(unittest.TestCase):
    """El barrido cierra un alias cuando MCI dice que terminó, no a los 5 s:
    un tema de usuario largo se cortaba a mitad."""

    def test_alias_vencido_solo_si_dejo_de_sonar_o_supero_el_tope(self):
        self.assertFalse(sound_player._alias_vencido(6.0, "playing"))
        self.assertTrue(sound_player._alias_vencido(0.2, "stopped"))
        self.assertTrue(sound_player._alias_vencido(0.2, ""))   # MCI no contesta
        self.assertTrue(sound_player._alias_vencido(
            sound_player._TTL_ALIAS_SEG + 1, "playing"))

    def test_barrido_cierra_solo_los_alias_que_terminaron(self):
        modos = {"ytcsnd1": "playing", "ytcsnd2": "stopped"}
        enviados = []

        def mci(cmd, buf, n, cb):
            enviados.append(cmd)
            if cmd.startswith("status "):
                buf.value = modos[cmd.split()[1]]
            return 0
        winmm = mock.Mock()
        winmm.mciSendStringW.side_effect = mci
        activos = {"ytcsnd1": time.monotonic(), "ytcsnd2": time.monotonic()}
        with mock.patch.object(sound_player, "_winmm", winmm), \
                mock.patch.object(sound_player, "_alias_activos", activos):
            sound_player._barrer_alias()
            self.assertEqual(set(sound_player._alias_activos), {"ytcsnd1"})
        self.assertIn("close ytcsnd2", enviados)
        self.assertNotIn("close ytcsnd1", enviados)

    def test_barrido_cierra_por_tope_aunque_mci_diga_que_suena(self):
        def mci(cmd, buf, n, cb):
            if cmd.startswith("status "):
                buf.value = "playing"
            return 0
        winmm = mock.Mock()
        winmm.mciSendStringW.side_effect = mci
        activos = {"ytcsnd1": time.monotonic() - sound_player._TTL_ALIAS_SEG - 1}
        with mock.patch.object(sound_player, "_winmm", winmm), \
                mock.patch.object(sound_player, "_alias_activos", activos):
            sound_player._barrer_alias()
            self.assertEqual(sound_player._alias_activos, {})


class PruebasSoundPlayer(unittest.TestCase):
    def setUp(self):
        parches = (
            mock.patch.object(sound_player, "_eventos", {}),
            mock.patch.object(sound_player, "_volumen", 0.7),
            mock.patch.object(sound_player, "_activo", True),
            mock.patch.object(sound_player, "_silenciado_usuario", False),
            mock.patch.object(sound_player, "_backend_winmm", False),
            mock.patch.object(sound_player, "_init_backend"),
            mock.patch.object(sound_player, "_iniciar_hilo_sonido"),
            mock.patch.object(sound_player, "_hilo_sonido", None),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def test_cargar_desactivado_silencia(self):
        sound_player.cargar({"activar": False})

        self.assertTrue(sound_player.esta_silenciado())

    def test_cargar_activo_con_eventos_no_silencia(self):
        sound_player.cargar({"activar": True, "eventos": {"mensaje": Path("mensaje.wav")}})

        self.assertFalse(sound_player.esta_silenciado())

    def test_cargar_recorta_el_volumen(self):
        sound_player.cargar({"volumen": 5})
        self.assertEqual(sound_player._volumen, 1.0)

        sound_player.cargar({"volumen": -3})
        self.assertEqual(sound_player._volumen, 0.0)

    def test_cargar_descarta_eventos_vacios(self):
        ruta = Path("mensaje.wav")
        sound_player.cargar({"eventos": {"mensaje": ruta, "vacio": "", "nulo": None}})

        self.assertEqual(sound_player._eventos, {"mensaje": ruta})

    def test_silenciar_todo_impide_llegar_al_backend(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            ruta = Path(directorio) / "mensaje.wav"
            ruta.touch()
            sound_player.cargar({"eventos": {"mensaje": ruta}})
            sound_player.silenciar_todo(True)
            with mock.patch.object(sound_player, "_reproducir_winmm") as winmm, \
                    mock.patch.object(sound_player, "_reproducir_fallback") as fallback:
                sound_player.reproducir("mensaje")

        winmm.assert_not_called()
        fallback.assert_not_called()

    def test_reproducir_evento_desconocido_no_llama_al_backend(self):
        with mock.patch.object(sound_player, "_reproducir_winmm") as winmm, \
                mock.patch.object(sound_player, "_reproducir_fallback") as fallback:
            sound_player.reproducir("inexistente")

        winmm.assert_not_called()
        fallback.assert_not_called()

    def test_reproducir_archivo_ausente_no_llama_al_backend(self):
        sound_player.cargar({"eventos": {"mensaje": Path("no-existe.wav")}})
        with mock.patch.object(sound_player, "_reproducir_winmm") as winmm, \
                mock.patch.object(sound_player, "_reproducir_fallback") as fallback:
            sound_player.reproducir("mensaje")

        winmm.assert_not_called()
        fallback.assert_not_called()

    def test_reproducir_archivo_existente_llama_al_backend(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            ruta = Path(directorio) / "mensaje.wav"
            ruta.touch()
            sound_player.cargar({"eventos": {"mensaje": ruta}})
            with mock.patch.object(sound_player, "_reproducir_fallback") as fallback:
                sound_player.reproducir("mensaje")

        fallback.assert_called_once_with(ruta)

    def test_reproducir_evento_conocido_anota_su_nombre(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            ruta = Path(directorio) / "mensaje.wav"
            ruta.touch()
            sound_player.cargar({"eventos": {"mensaje": ruta}})
            with mock.patch.object(sound_player, "_reproducir_fallback"), \
                    self.assertLogs(sound_player.logger, level="DEBUG") as registro:
                sound_player.reproducir("mensaje")

        self.assertEqual(registro.output, ["DEBUG:guyrapu.sound_player:SONIDO evento=mensaje"])

    def test_reproducir_silenciado_anota_que_se_omitio(self):
        sound_player.silenciar_todo(True)
        with self.assertLogs(sound_player.logger, level="DEBUG") as registro:
            sound_player.reproducir("mensaje")

        self.assertEqual(
            registro.output,
            ["DEBUG:guyrapu.sound_player:SONIDO evento=mensaje omitido=silenciado"])

    def test_reproducir_desactivado_anota_que_se_omitio(self):
        with mock.patch.object(sound_player, "_activo", False), \
                self.assertLogs(sound_player.logger, level="DEBUG") as registro:
            sound_player.reproducir("mensaje")

        self.assertEqual(
            registro.output,
            ["DEBUG:guyrapu.sound_player:SONIDO evento=mensaje omitido=inactivo"])

    def test_reproducir_evento_sin_archivo_anota_que_se_omitio(self):
        with self.assertLogs(sound_player.logger, level="DEBUG") as registro:
            sound_player.reproducir("inexistente")

        self.assertEqual(
            registro.output,
            ["DEBUG:guyrapu.sound_player:SONIDO evento=inexistente omitido=sin_archivo"])

    def test_cerrar_sin_haber_cargado_no_lanza(self):
        sound_player.cerrar()


class PruebasReproducirArchivo(unittest.TestCase):
    def setUp(self):
        try:
            while True:
                sound_player._cola_sonidos.get_nowait()
        except queue.Empty:
            pass
        parches = (
            mock.patch.object(sound_player, "_volumen", 0.7),
            mock.patch.object(sound_player, "_activo", True),
            mock.patch.object(sound_player, "_silenciado_usuario", False),
            mock.patch.object(sound_player, "_backend_winmm", True),
            mock.patch.object(sound_player, "_iniciar_hilo_sonido"),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(self._drenar)

    def _drenar(self):
        try:
            while True:
                sound_player._cola_sonidos.get_nowait()
        except queue.Empty:
            pass

    def test_encola_la_ruta_sin_tocar_disco(self):
        ruta = Path("no-existe.wav")
        sound_player.reproducir_archivo(ruta)
        self.assertEqual(sound_player._cola_sonidos.qsize(), 1)
        self.assertEqual(sound_player._cola_sonidos.get_nowait(), (ruta, 1.0))

    def test_silenciado_no_encola(self):
        sound_player.silenciar_todo(True)
        with mock.patch.object(sound_player, "_iniciar_hilo_sonido") as iniciar:
            sound_player.reproducir_archivo(Path("mensaje.wav"))
        iniciar.assert_not_called()
        self.assertTrue(sound_player._cola_sonidos.empty())
        sound_player.silenciar_todo(False)

    def test_desactivado_no_encola(self):
        with mock.patch.object(sound_player, "_activo", False), \
                mock.patch.object(sound_player, "_iniciar_hilo_sonido") as iniciar:
            sound_player.reproducir_archivo(Path("mensaje.wav"))
        iniciar.assert_not_called()
        self.assertTrue(sound_player._cola_sonidos.empty())


class PruebasHiloSonido(unittest.TestCase):
    """`reproducir` no ejecuta nada en el hilo que llama: todo MCI
    (abrir, reproducir, barrer, cerrar) vive en el hilo de sonido."""

    def setUp(self):
        sound_player.cerrar()
        self._drenar()
        self.llamadas = []
        llamadas = self.llamadas

        def mci(cmd, buf, n, cb):
            llamadas.append((cmd, threading.current_thread().name))
            if cmd.startswith("status "):
                buf.value = "stopped"
            return 0
        winmm = mock.Mock()
        winmm.mciSendStringW.side_effect = mci
        parches = (
            mock.patch.object(sound_player, "_eventos",
                              {"mensaje": Path("mensaje.wav")}),
            mock.patch.object(sound_player, "_volumen", 0.7),
            mock.patch.object(sound_player, "_activo", True),
            mock.patch.object(sound_player, "_silenciado_usuario", False),
            mock.patch.object(sound_player, "_backend_winmm", True),
            mock.patch.object(sound_player, "_winmm", winmm),
            mock.patch.object(sound_player, "_alias_activos", {}),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(sound_player.cerrar)
        self.addCleanup(self._drenar)

    def _drenar(self):
        try:
            while True:
                sound_player._cola_sonidos.get_nowait()
        except queue.Empty:
            pass

    def _esperar(self, condicion, segundos=2.0):
        limite = time.monotonic() + segundos
        while not condicion():
            if time.monotonic() > limite:
                break
            time.sleep(0.02)
        self.assertTrue(condicion())

    def test_reproducir_vuelve_sin_mci_en_el_hilo_que_llama(self):
        with mock.patch.object(sound_player, "_iniciar_hilo_sonido"):
            sound_player.reproducir("mensaje")

        self.assertEqual(self.llamadas, [])
        self.assertEqual(sound_player._cola_sonidos.qsize(), 1)

    def test_hilo_abre_y_reproduce_lo_encolado(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            ruta = Path(directorio) / "mensaje.wav"
            ruta.touch()
            with mock.patch.object(sound_player, "_eventos",
                                   {"mensaje": ruta}):
                sound_player._iniciar_hilo_sonido()
                sound_player.reproducir("mensaje")
                self._esperar(lambda: any(
                    cmd.startswith('open "') for cmd, _ in self.llamadas))

        aperturas = [(cmd, hilo) for cmd, hilo in self.llamadas
                     if cmd.startswith('open "')]
        self.assertTrue(aperturas)
        for _, hilo in aperturas:
            self.assertEqual(hilo, "Sonidos")

    def test_cola_llena_descarta_el_quinto_en_silencio(self):
        with mock.patch.object(sound_player, "_iniciar_hilo_sonido"):
            for _ in range(sound_player._MAX_PENDIENTES + 1):
                sound_player.reproducir("mensaje")

        self.assertEqual(sound_player._cola_sonidos.qsize(),
                         sound_player._MAX_PENDIENTES)
        self.assertEqual(self.llamadas, [])

    def test_archivo_inexistente_no_llega_a_mci(self):
        with mock.patch.object(sound_player, "_iniciar_hilo_sonido"), \
                mock.patch.object(sound_player, "_eventos",
                                   {"mensaje": Path("no-existe.wav")}):
            sound_player.reproducir("mensaje")
            # Se encola sin comprobar nada en el hilo que llama...
            self.assertEqual(sound_player._cola_sonidos.qsize(), 1)
            # ...y el hilo de sonido lo descarta sin tocar MCI.
            sound_player._reproducir_en_hilo(
                sound_player._cola_sonidos.get_nowait())

        self.assertEqual(self.llamadas, [])

    def test_cerrar_cierra_los_alias_y_termina_el_hilo(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            ruta = Path(directorio) / "mensaje.wav"
            ruta.touch()
            with mock.patch.object(sound_player, "_eventos",
                                   {"mensaje": ruta}):
                sound_player._iniciar_hilo_sonido()
                hilo = sound_player._hilo_sonido
                sound_player.reproducir("mensaje")
                self._esperar(lambda: any(
                    cmd.startswith('open "') for cmd, _ in self.llamadas))
                sound_player.cerrar()

        self.assertFalse(hilo.is_alive())
        self.assertEqual(sound_player._alias_activos, {})
        self.assertTrue(any(cmd.startswith("close ")
                            for cmd, _ in self.llamadas))

    def test_silenciado_no_encola_nada(self):
        sound_player.silenciar_todo(True)
        with mock.patch.object(sound_player, "_iniciar_hilo_sonido") as iniciar:
            sound_player.reproducir("mensaje")

        iniciar.assert_not_called()
        self.assertTrue(sound_player._cola_sonidos.empty())
        self.assertEqual(self.llamadas, [])

    def test_sin_sonido_ni_alias_el_hilo_no_barre(self):
        with mock.patch.object(sound_player, "_barrer_alias") as barrer:
            sound_player._iniciar_hilo_sonido()
            time.sleep(0.7)
        self.assertEqual(barrer.call_count, 0)

    def test_con_alias_abierto_el_hilo_lo_cierra(self):
        sound_player._alias_activos["ytcsnd1"] = time.monotonic()
        sound_player._iniciar_hilo_sonido()
        self._esperar(lambda: sound_player._alias_activos == {}, 1.5)

    def test_un_sonido_con_el_hilo_dormido_empieza_en_el_momento(self):
        sound_player._iniciar_hilo_sonido()
        time.sleep(0.55)
        listo = threading.Event()
        with mock.patch.object(
                sound_player, "_reproducir_en_hilo",
                side_effect=lambda _elemento: listo.set()):
            inicio = time.perf_counter()
            sound_player._encolar(Path("mensaje.wav"))
            self.assertTrue(listo.wait(0.2))
        self.assertLess(time.perf_counter() - inicio, 0.2)

    def test_cerrar_con_el_hilo_dormido_vuelve_en_menos_de_200_ms(self):
        sound_player._iniciar_hilo_sonido()
        time.sleep(0.05)
        inicio = time.perf_counter()
        sound_player.cerrar()
        self.assertLess(time.perf_counter() - inicio, 0.2)
        self.assertFalse(sound_player._hilo_sonido.is_alive())


class PruebasTomasAlReproducir(unittest.TestCase):
    def setUp(self):
        self._drenar()
        parches = (
            mock.patch.object(sound_player, "_init_backend"),
            mock.patch.object(sound_player, "_iniciar_hilo_sonido"),
            mock.patch.object(sound_player, "_hilo_sonido", None),
            mock.patch.object(sound_player, "_backend_winmm", True),
            mock.patch.object(sound_player, "_volumen", 0.7),
            mock.patch.object(sound_player, "_activo", True),
            mock.patch.object(sound_player, "_silenciado_usuario", False),
            mock.patch.object(sound_player, "_tomas", {}),
            mock.patch.object(sound_player, "_selector", Selector()),
            mock.patch.object(sound_player, "_ultimo_sonido", None),
            mock.patch.object(sound_player, "_alias_activos", {}),
            mock.patch.object(sound_player, "_alias_contador",
                               itertools.count(1)),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(self._drenar)

    def _drenar(self):
        try:
            while True:
                sound_player._cola_sonidos.get_nowait()
        except queue.Empty:
            pass

    def test_varias_tomas_suenan_todas_sin_repetir_seguida(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            carpeta = Path(directorio) / "sounds" / "themes" / "suave"
            base = carpeta / "mensaje.wav"
            _crear_wav(base)
            _crear_wav(carpeta / "mensaje_2.wav")
            _crear_wav(carpeta / "mensaje_3.wav")
            sound_player.cargar({
                "activar": True, "volumen": 0.7,
                "eventos": {"mensaje": base},
            })
            encoladas = []
            for _ in range(50):
                sound_player.reproducir("mensaje")
                ruta, _nivel = sound_player._cola_sonidos.get_nowait()
                encoladas.append(ruta)

        self.assertEqual(set(encoladas), {
            base,
            carpeta / "mensaje_2.wav",
            carpeta / "mensaje_3.wav",
        })
        for anterior, actual in zip(encoladas, encoladas[1:]):
            self.assertNotEqual(anterior, actual)

    def test_una_sola_toma_suena_igual_que_hoy(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = (Path(directorio) / "sounds" / "themes" / "suave"
                    / "mensaje.wav")
            _crear_wav(base)
            sound_player.cargar({
                "activar": True, "volumen": 0.7,
                "eventos": {"mensaje": base},
            })
            for _ in range(5):
                sound_player.reproducir("mensaje")
                self.assertEqual(sound_player._cola_sonidos.get_nowait(),
                                 (base, 1.0))

    def test_archivo_propio_ignora_la_toma_extra_de_al_lado(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = Path(directorio) / "mio.wav"
            _crear_wav(base)
            _crear_wav(base.with_name("mio_2.wav"))
            sound_player.cargar({
                "activar": True, "volumen": 0.7,
                "eventos": {"mensaje": base},
            })
            for _ in range(10):
                sound_player.reproducir("mensaje")
                ruta, _nivel = sound_player._cola_sonidos.get_nowait()
                self.assertEqual(ruta, base)

    def _setaudio_de_reproducir(self, nivel=None):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = (Path(directorio) / "sounds" / "themes" / "suave"
                    / "mensaje.wav")
            _crear_wav(base)
            sound_player.cargar({
                "activar": True, "volumen": 0.7,
                "eventos": {"mensaje": base},
            })
            if nivel is None:
                sound_player.reproducir("mensaje")
            else:
                sound_player.reproducir("mensaje", nivel=nivel)
            elemento = sound_player._cola_sonidos.get_nowait()
            enviados = []

            def mci(cmd):
                enviados.append(cmd)
                return 0

            with mock.patch.object(sound_player, "_mci", side_effect=mci):
                sound_player._reproducir_en_hilo(elemento)
        return [cmd for cmd in enviados if cmd.startswith("setaudio")]

    def test_sin_nivel_suena_al_volumen_elegido(self):
        self.assertEqual(self._setaudio_de_reproducir(),
                         ["setaudio ytcsnd1 volume to 700"])

    def test_nivel_medio_suena_a_la_mitad(self):
        self.assertEqual(self._setaudio_de_reproducir(nivel=0.5),
                         ["setaudio ytcsnd1 volume to 350"])

    def test_nivel_se_limita_entre_cero_y_uno(self):
        self.assertEqual(self._setaudio_de_reproducir(nivel=3),
                         ["setaudio ytcsnd1 volume to 700"])
        self._drenar()
        self.assertEqual(self._setaudio_de_reproducir(nivel=-2),
                         ["setaudio ytcsnd2 volume to 0"])


class PruebasSegundosDesdeUltimo(unittest.TestCase):
    def setUp(self):
        self._drenar()
        parches = (
            mock.patch.object(sound_player, "_init_backend"),
            mock.patch.object(sound_player, "_iniciar_hilo_sonido"),
            mock.patch.object(sound_player, "_hilo_sonido", None),
            mock.patch.object(sound_player, "_backend_winmm", True),
            mock.patch.object(sound_player, "_volumen", 0.7),
            mock.patch.object(sound_player, "_activo", True),
            mock.patch.object(sound_player, "_silenciado_usuario", False),
            mock.patch.object(sound_player, "_tomas", {}),
            mock.patch.object(sound_player, "_selector", Selector()),
            mock.patch.object(sound_player, "_ultimo_sonido", None),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(self._drenar)

    def _drenar(self):
        try:
            while True:
                sound_player._cola_sonidos.get_nowait()
        except queue.Empty:
            pass

    def test_sin_sonidos_es_infinito(self):
        self.assertEqual(sound_player.segundos_desde_ultimo(),
                         float("inf"))

    def test_cuenta_desde_el_ultimo_sea_evento_o_archivo(self):
        ruta = Path("cualquiera.wav")
        sound_player.cargar({
            "activar": True, "volumen": 0.7, "eventos": {"mensaje": ruta}})
        reloj = [100.0]
        with mock.patch.object(sound_player.time, "monotonic",
                               side_effect=lambda: reloj[0]):
            sound_player.reproducir("mensaje")
            reloj[0] = 103.5
            self.assertEqual(sound_player.segundos_desde_ultimo(), 3.5)
            sound_player.reproducir_archivo(ruta)
            reloj[0] = 105.5
            self.assertEqual(sound_player.segundos_desde_ultimo(), 2.0)

    def test_no_cuenta_silenciado_sin_archivo_ni_cola_llena(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = (Path(directorio) / "sounds" / "themes" / "suave"
                    / "mensaje.wav")
            _crear_wav(base)
            sound_player.cargar({
                "activar": True, "volumen": 0.7,
                "eventos": {"mensaje": base},
            })
            sound_player.silenciar_todo(True)
            sound_player.reproducir("mensaje")
            sound_player.silenciar_todo(False)
            sound_player.reproducir("inexistente")
            for _ in range(sound_player._MAX_PENDIENTES):
                sound_player._cola_sonidos.put_nowait((Path("x.wav"), 1.0))
            sound_player.reproducir("mensaje")
            self.assertEqual(sound_player.segundos_desde_ultimo(),
                             float("inf"))


class PruebasOyente(unittest.TestCase):
    """El oyente único recibe cada evento pedido, antes de mirar silencios."""

    def setUp(self):
        sound_player.escuchar(None)
        self.addCleanup(sound_player.escuchar, None)
        parches = (
            mock.patch.object(sound_player, "_eventos",
                              {"mensaje": Path("no-existe.wav"),
                               "guy_campana": Path("no-existe.wav")}),
            mock.patch.object(sound_player, "_tomas", {}),
            mock.patch.object(sound_player, "_selector", Selector()),
            mock.patch.object(sound_player, "_volumen", 0.7),
            mock.patch.object(sound_player, "_activo", True),
            mock.patch.object(sound_player, "_silenciado_usuario", False),
            mock.patch.object(sound_player, "_backend_winmm", False),
            mock.patch.object(sound_player, "_init_backend"),
            mock.patch.object(sound_player, "_iniciar_hilo_sonido"),
            mock.patch.object(sound_player, "_hilo_sonido", None),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def test_avisa_el_nombre_aunque_este_silenciado(self):
        recibidos = []
        sound_player.escuchar(recibidos.append)
        sound_player.silenciar_todo(True)
        sound_player.reproducir("mensaje")
        sound_player.silenciar_todo(False)
        sound_player.reproducir("mensaje")
        self.assertEqual(["mensaje", "mensaje"], recibidos)

    def test_no_avisa_los_sonidos_de_guy(self):
        recibidos = []
        sound_player.escuchar(recibidos.append)
        sound_player.reproducir("guy_campana")
        self.assertEqual([], recibidos)

    def test_escuchar_none_quita_el_oyente(self):
        recibidos = []
        sound_player.escuchar(recibidos.append)
        sound_player.escuchar(None)
        sound_player.reproducir("mensaje")
        self.assertEqual([], recibidos)

    def test_un_oyente_que_lanza_no_impide_el_sonido(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            ruta = Path(directorio) / "mensaje.wav"
            ruta.touch()
            sound_player.cargar({"eventos": {"mensaje": ruta}})

            def oyente(_evento):
                raise RuntimeError("falló el oyente")
            sound_player.escuchar(oyente)
            with mock.patch.object(sound_player, "_reproducir_fallback") as fallback:
                sound_player.reproducir("mensaje")
        fallback.assert_called_once_with(ruta)

    def test_avisa_desde_otro_hilo(self):
        recibidos = []

        def hilo():
            sound_player.reproducir("mensaje")
        sound_player.escuchar(recibidos.append)
        obrero = threading.Thread(target=hilo)
        obrero.start()
        obrero.join(2.0)
        self.assertEqual(["mensaje"], recibidos)


if __name__ == "__main__":
    unittest.main()
