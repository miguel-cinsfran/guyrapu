# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras del estado del riel y del renglón de voz."""

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.downloads import descargas
from guyrapu.ui import riel_estado
from guyrapu.ui.guy import vida


class TestEstado(unittest.TestCase):

    def test_cada_fila_de_estado(self):
        casos = (
            ((True, True, True, True, True), (vida.AL_AIRE, "En directo")),
            ((False, False, False, False, False),
             (vida.SIN_CONEXION, "Desconectado")),
            ((True, True, True, False, False),
             (vida.EN_PAUSA, "Lectura en pausa")),
            ((True, True, False, True, False),
             (vida.EN_PAUSA, "Lectura silenciada")),
            ((True, True, False, False, False),
             (vida.LEYENDO, "Leyendo el chat")),
            ((True, False, False, False, False),
             (vida.LEYENDO, "Vídeo conectado")),
        )
        for argumentos, esperado in casos:
            with self.subTest(argumentos=argumentos):
                self.assertEqual(riel_estado.estado(*argumentos), esperado)

    def test_el_orden_de_las_filas_manda(self):
        # Transmitir gana a sin conexión y a pausa.
        self.assertEqual(
            (vida.AL_AIRE, "En directo"),
            riel_estado.estado(False, False, True, True, True))
        # Sin conexión gana a pausa y a silencio.
        self.assertEqual(
            (vida.SIN_CONEXION, "Desconectado"),
            riel_estado.estado(False, True, True, True, False))
        # La pausa gana al silencio.
        self.assertEqual(
            (vida.EN_PAUSA, "Lectura en pausa"),
            riel_estado.estado(True, False, True, True, False))

    def test_conectando_va_despues_de_transmitir_y_antes_de_desconectado(self):
        self.assertEqual(
            (vida.SIN_CONEXION, "Conectando"),
            riel_estado.estado(False, False, False, False, False, True))
        self.assertEqual(
            (vida.AL_AIRE, "En directo"),
            riel_estado.estado(False, True, True, True, True, True))
        self.assertEqual(
            (vida.SIN_CONEXION, "Conectando"),
            riel_estado.estado(False, True, True, True, False, True))
        self.assertEqual(
            (vida.SIN_CONEXION, "Desconectado"),
            riel_estado.estado(False, False, False, False, False))

    def test_nombre_del_estado_en_minuscula_salvo_sigla(self):
        self.assertEqual("desconectado",
                         riel_estado.nombre_estado("Desconectado"))
        self.assertEqual("en directo",
                         riel_estado.nombre_estado("En directo"))
        self.assertEqual("OBS conectado",
                         riel_estado.nombre_estado("OBS conectado"))
        self.assertEqual("", riel_estado.nombre_estado(""))

    def test_segundo_renglon_con_nombre_y_velocidad(self):
        self.assertEqual(
            "Voz: Ana, velocidad 45",
            riel_estado.texto_voz("Ana", 45))
        self.assertEqual(
            "Voz: Ana, velocidad —",
            riel_estado.texto_voz("Ana", None))
        self.assertEqual(
            "Sin voz elegida",
            riel_estado.texto_voz("", None))
        self.assertEqual(
            "Sin voz elegida",
            riel_estado.texto_voz("—", 0))

    def test_recorta_con_puntos_suspensivos_si_no_entra(self):
        medir = lambda texto: len(texto)
        self.assertEqual("Voz: Ana",
                         riel_estado.ajustar_texto("Voz: Ana", medir, 20))
        self.assertEqual("Voz:...",
                         riel_estado.ajustar_texto("Voz: Ana larga", medir, 8))
        self.assertEqual("...",
                         riel_estado.ajustar_texto("Voz: Ana larga", medir, 3))

    def test_textos_de_la_barra_conservan_su_orden(self):
        from types import SimpleNamespace
        marco = SimpleNamespace(
            _worker=SimpleNamespace(get_rate=lambda: 0,
                                    get_volume=lambda: 100),
            _cola=SimpleNamespace(qsize=lambda: 0),
            _stats=SimpleNamespace(leidos=0),
            _conectado=False, _titulo_stream="", _voz_nombre="—",
            _config={"silenciar_lectura": False,
                     "mostrar_total_superchats": True},
            _formato_total_sc=lambda: "Super Chats: 0")
        self.assertEqual(
            ["Desconectado", "Sin voz elegida",
             "Cola: 0, leídos: 0", "Super Chats: 0"],
            riel_estado.textos_barra(marco))

    def test_conectando_llega_a_la_columna_y_a_la_barra(self):
        marco = SimpleNamespace(
            _worker=SimpleNamespace(get_rate=lambda: 0,
                                    get_volume=lambda: 100,
                                    esta_pausado=lambda: False),
            _cola=SimpleNamespace(qsize=lambda: 0),
            _stats=SimpleNamespace(leidos=0),
            _conectado=False, _conectando=True, _titulo_stream="",
            _voz_nombre="—",
            _config={"silenciar_lectura": False,
                     "mostrar_total_superchats": True},
            _formato_total_sc=lambda: "Super Chats: 0")
        self.assertEqual(
            riel_estado.situacion(marco), (vida.SIN_CONEXION, "Conectando"))
        self.assertEqual(riel_estado.textos_barra(marco)[0], "Conectando")


class TestActividad(unittest.TestCase):

    def test_musica_sonando_solo_con_tema_activo_y_sin_pausa(self):
        activa = SimpleNamespace(actual=object(), pausado=False,
                                 terminado=False)
        self.assertTrue(riel_estado.musica_sonando(activa))
        for estado in (None,
                       SimpleNamespace(actual=None, pausado=False,
                                       terminado=False),
                       SimpleNamespace(actual=object(), pausado=True,
                                       terminado=False),
                       SimpleNamespace(actual=object(), pausado=False,
                                       terminado=True)):
            with self.subTest(estado=estado):
                self.assertFalse(riel_estado.musica_sonando(estado))

    def test_obs_trabaja_si_transmite_o_graba(self):
        transmite = SimpleNamespace(
            transmision={"outputActive": True}, grabacion={})
        graba = SimpleNamespace(
            transmision={"outputActive": False},
            grabacion={"outputActive": True})
        quieto = SimpleNamespace(
            transmision={"outputActive": False},
            grabacion={"outputActive": False})
        self.assertTrue(riel_estado.obs_trabajando(True, None))
        self.assertTrue(riel_estado.obs_trabajando(False, transmite))
        self.assertTrue(riel_estado.obs_trabajando(False, graba))
        self.assertFalse(riel_estado.obs_trabajando(False, quieto))
        self.assertFalse(riel_estado.obs_trabajando(False, None))

    def test_descarga_en_curso_solo_con_descargando(self):
        self.assertTrue(riel_estado.descarga_en_curso([
            SimpleNamespace(estado="descargando")]))
        self.assertFalse(riel_estado.descarga_en_curso([
            SimpleNamespace(estado="en_cola")]))
        self.assertFalse(riel_estado.descarga_en_curso([
            SimpleNamespace(estado="completado")]))
        self.assertFalse(riel_estado.descarga_en_curso([]))
        self.assertFalse(riel_estado.descarga_en_curso(None))

    def test_activos_lee_lo_que_ya_esta_en_memoria(self):
        musica = SimpleNamespace(estado=lambda: SimpleNamespace(
            actual=object(), pausado=False, terminado=False))
        vigilante = SimpleNamespace(estado=lambda: SimpleNamespace(
            transmision={"outputActive": False},
            grabacion={"outputActive": True}))
        marco = SimpleNamespace(_musica=musica, _obs_vigilante=vigilante)
        manejador = SimpleNamespace(
            lista=lambda: [SimpleNamespace(estado="descargando")])
        with mock.patch.object(descargas, "_gestor_unico", manejador):
            self.assertEqual(
                {"music-notes", "broadcast", "download-simple"},
                riel_estado.activos(marco, False))
        with mock.patch.object(descargas, "_gestor_unico", None):
            self.assertEqual({"music-notes", "broadcast"},
                             riel_estado.activos(marco, True))
            self.assertEqual(set(), riel_estado.activos(
                SimpleNamespace(), False))

    def test_activos_no_crea_el_gestor_ni_pregunta_a_obs(self):
        marco = SimpleNamespace()
        with mock.patch.object(descargas, "_gestor_unico", None), \
                mock.patch.object(descargas, "gestor",
                                  side_effect=AssertionError("no se pide")):
            self.assertEqual(set(), riel_estado.activos(marco, False))


if __name__ == "__main__":
    unittest.main()
