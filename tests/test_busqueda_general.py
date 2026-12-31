# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras del motor de búsqueda general, sin interfaz."""

import unittest

from guyrapu.core import idioma
from guyrapu.core.busqueda_general import (
    Resultado, agregar_reciente, buscar, escribir_recientes, inicio,
    leer_recientes, quitar_reciente)


def _resultado(nombre, lugar="Archivo", clave=None, disponible=True,
               estado="", tipo="comando"):
    return Resultado(
        clave=clave or f"{lugar}, {nombre}", nombre=nombre, lugar=lugar,
        atajo="", estado=estado, disponible=disponible, tipo=tipo)


class TestBuscarGeneral(unittest.TestCase):

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def test_p3_sin_mayusculas_ni_tildes(self):
        grabacion = _resultado("Grabación", "OBS")
        self.assertEqual(buscar([grabacion], "GRABACION"), [grabacion])

    def test_p3_exige_todas_las_palabras(self):
        entrada = _resultado("Silenciar micrófono de OBS", "OBS")
        self.assertEqual(
            buscar([entrada], "silenciar obs"), [entrada])
        self.assertEqual(buscar([entrada], "silenciar música"), [])

    def test_p3_mira_nombre_lugar_y_sinonimos(self):
        lectura = _resultado("Silenciar lectura", "Voz")
        volumen = _resultado("Volumen de la voz", "Preferencias, Voces")
        directo = _resultado("Transmitir en directo", "Transmisión")
        self.assertEqual(buscar([lectura], "mutear"), [lectura])
        self.assertEqual(buscar([lectura], "callar"), [lectura])
        self.assertEqual(buscar([volumen], "ajustes"), [volumen])
        self.assertEqual(buscar([volumen], "config"), [volumen])
        self.assertEqual(buscar([directo], "stream"), [directo])

    def test_p3_una_palabra_que_empieza_un_sinonimo_vale_por_su_termino(self):
        lectura = _resultado("Silenciar lectura", "Voz")
        directo = _resultado("Transmitir en directo", "Transmisión")
        self.assertEqual(buscar([lectura], "mut"), [lectura])
        self.assertEqual(buscar([directo], "strea"), [directo])

    def test_p3_varias_palabras_entre_nombre_lugar_y_sinonimo(self):
        lectura = _resultado("Silenciar micrófono de OBS", "OBS")
        self.assertEqual(buscar([lectura], "mutear obs"), [lectura])
        volumen = _resultado("Volumen de la voz", "Preferencias, Voces")
        self.assertEqual(buscar([volumen], "ajustes volumen"), [volumen])

    def test_p4_ordena_por_grupos(self):
        empieza = _resultado("Voz principal", "Voz")
        palabra = _resultado("Subir volumen de la voz", "Voz")
        resto = _resultado("Portavoz del canal", "Chat")
        lugar = _resultado("Audio", "Voz")
        entradas = [lugar, resto, palabra, empieza]
        self.assertEqual(
            buscar(entradas, "voz"),
            [empieza, palabra, resto, lugar])

    def test_p4_primero_lo_usado_y_despues_el_orden_de_los_menus(self):
        primero = _resultado("Velocidad de la voz", "Voz")
        segundo = _resultado("Volumen de la voz", "Voz")
        tercero = _resultado("Tono de la voz", "Voz")
        self.assertEqual(
            buscar([primero, segundo, tercero], "voz"),
            [primero, segundo, tercero])
        self.assertEqual(
            buscar([primero, segundo, tercero], "voz",
                   recientes=[tercero.clave, primero.clave]),
            [tercero, primero, segundo])

    def test_p4_lo_usado_va_primero_dentro_de_cada_grupo(self):
        empieza = _resultado("Voz principal", "Voz")
        palabra_uno = _resultado("Velocidad de la voz", "Voz")
        palabra_dos = _resultado("Volumen de la voz", "Voz")
        self.assertEqual(
            buscar([empieza, palabra_uno, palabra_dos], "voz",
                   recientes=[palabra_dos.clave]),
            [empieza, palabra_dos, palabra_uno])

    def test_p4_sin_texto_no_devuelve_nada(self):
        entrada = _resultado("Voz principal", "Voz")
        self.assertEqual(buscar([entrada], ""), [])
        self.assertEqual(buscar([entrada], "   "), [])

    def test_p5_un_comando_apagado_va_al_final_de_su_grupo(self):
        disponible = _resultado("Volumen de la voz", "Voz")
        apagado = _resultado(
            "Velocidad de la voz", "Voz", disponible=False,
            estado="Desactivado")
        empieza = _resultado("Voz principal", "Voz")
        self.assertEqual(
            buscar([apagado, disponible, empieza], "voz",
                   recientes=[apagado.clave]),
            [empieza, disponible, apagado])
        self.assertFalse(apagado.disponible)

    def test_p8_recordar_ultimos_ocho_sin_repetir(self):
        claves = [f"c{i}" for i in range(9)]
        recientes = []
        for clave in claves:
            recientes = agregar_reciente(recientes, clave)
        self.assertEqual(recientes, list(reversed(claves[1:])))
        self.assertEqual(len(recientes), 8)
        recientes = agregar_reciente(recientes, "c5")
        self.assertEqual(recientes[0], "c5")
        self.assertEqual(len(recientes), 8)
        self.assertEqual(recientes.count("c5"), 1)

    def test_p8_quitar_un_reciente(self):
        recientes = ["b", "a", "c"]
        self.assertEqual(quitar_reciente(recientes, "a"), ["b", "c"])
        self.assertEqual(agregar_reciente(recientes, "c"), ["c", "b", "a"])

    def test_p8_ida_y_vuelta_en_json(self):
        recientes = ["uno", "dos", "tres"]
        texto = escribir_recientes(recientes)
        self.assertEqual(leer_recientes(texto), recientes)

    def test_p8_un_valor_roto_o_ajeno_se_lee_como_vacio(self):
        for texto in ("{roto", "null", "{}", '"texto"'):
            with self.subTest(texto=texto):
                self.assertEqual(leer_recientes(texto), [])
        self.assertEqual(leer_recientes('["uno", 2, "uno", "dos"]'),
                         ["uno", "dos"])

    def test_p8_una_clave_guardada_que_ya_no_existe_se_saltea(self):
        entrada = _resultado("Volumen de la voz", "Voz")
        self.assertEqual(
            buscar([entrada], "voz",
                   recientes=["ya no existe", entrada.clave]), [entrada])
        self.assertEqual(
            inicio([entrada], recientes=["ya no existe"]), [])

    def test_p9_sin_usados_ofrece_los_cinco_iniciales(self):
        entradas = [_resultado("Uno", "Archivo"), _resultado("Dos", "Voz")]
        iniciales = ["Voz, Dos", "Archivo, Uno"]
        self.assertEqual(inicio(entradas, iniciales=iniciales),
                         [entradas[1], entradas[0]])

    def test_p9_con_usados_ofrece_los_usados_en_orden(self):
        entradas = [_resultado("Uno", "Archivo"), _resultado("Dos", "Voz")]
        self.assertEqual(
            inicio(entradas, recientes=["Voz, Dos", "Archivo, Uno"],
                   iniciales=["Archivo, Uno"]),
            [entradas[1], entradas[0]])


if __name__ == "__main__":
    unittest.main()
