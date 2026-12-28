# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras del estado del riel y del renglón de voz."""

import unittest

from guyrapu.ui import riel_estado
from guyrapu.ui.guy import vida


class TestEstado(unittest.TestCase):

    def test_cada_fila_de_estado(self):
        casos = (
            ((True, True, True, True, True), (vida.AL_AIRE, "En directo")),
            ((False, False, False, False, False),
             (vida.SIN_CONEXION, "Sin conexión")),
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
            (vida.SIN_CONEXION, "Sin conexión"),
            riel_estado.estado(False, True, True, True, False))
        # La pausa gana al silencio.
        self.assertEqual(
            (vida.EN_PAUSA, "Lectura en pausa"),
            riel_estado.estado(True, False, True, True, False))

    def test_nombre_del_estado_en_minuscula_salvo_sigla(self):
        self.assertEqual("sin conexión",
                         riel_estado.nombre_estado("Sin conexión"))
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
            "Voz: —, velocidad —",
            riel_estado.texto_voz("", None))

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
            ["Desconectado", "Voz: —, velocidad 0, volumen 100 %",
             "Cola: 0, leídos: 0", "Super Chats: 0"],
            riel_estado.textos_barra(marco))


if __name__ == "__main__":
    unittest.main()
