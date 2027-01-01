# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las frases de General de OBS, sin wx."""

import unittest

from guyrapu.obs import estado_panel, obs_general


TODAS = {
    "cpuUsage": 12.6,
    "outputSkippedFrames": 3,
    "outputTotalFrames": 100,
    "renderSkippedFrames": 5,
    "renderTotalFrames": 200,
    "availableDiskSpace": 2048,
}
SANA = dict(TODAS, availableDiskSpace=80 * 1024)


def _textos(filas):
    return [fila.texto for fila in filas]


class TestLineasDeGeneral(unittest.TestCase):

    def test_con_todos_los_datos(self):
        self.assertEqual(obs_general.lineas("TikTok", TODAS), [
            obs_general.FilaGeneral(
                "Conectado con OBS. Perfil: TikTok.",
                "Perfil", "TikTok", False),
            obs_general.FilaGeneral(
                "Uso de CPU: 13 %.", "Uso de CPU", "13 %", False),
            obs_general.FilaGeneral(
                "Fotogramas omitidos por retraso en la codificación: "
                "3 de 100.",
                "Fotogramas omitidos", "3 de 100", False),
            obs_general.FilaGeneral(
                "Fotogramas perdidos por retraso de procesamiento: "
                "5 de 200.",
                "Fotogramas perdidos", "5 de 200", False),
            obs_general.FilaGeneral(
                "Espacio en disco disponible: 2,0 GB, queda poco espacio.",
                "Espacio en disco", "2,0 GB, queda poco espacio", True),
        ])

    def test_sin_perfil_no_escribe_su_linea(self):
        lineas = obs_general.lineas("", TODAS)
        self.assertNotIn("Conectado con OBS. Perfil: .", _textos(lineas))
        self.assertFalse(any(texto.startswith("Conectado con OBS")
                             for texto in _textos(lineas)))

    def test_sin_cpu_no_escribe_su_linea(self):
        datos = dict(TODAS)
        del datos["cpuUsage"]
        lineas = obs_general.lineas("TikTok", datos)
        self.assertFalse(any(texto.startswith("Uso de CPU")
                             for texto in _textos(lineas)))

    def test_sin_los_fotogramas_de_codificacion_no_escribe_su_linea(self):
        for clave in ("outputSkippedFrames", "outputTotalFrames"):
            with self.subTest(clave=clave):
                datos = dict(TODAS)
                del datos[clave]
                lineas = obs_general.lineas("TikTok", datos)
                self.assertFalse(any(texto.startswith("Fotogramas omitidos")
                                     for texto in _textos(lineas)))

    def test_sin_los_fotogramas_de_procesamiento_no_escribe_su_linea(self):
        for clave in ("renderSkippedFrames", "renderTotalFrames"):
            with self.subTest(clave=clave):
                datos = dict(TODAS)
                del datos[clave]
                lineas = obs_general.lineas("TikTok", datos)
                self.assertFalse(any(texto.startswith("Fotogramas perdidos")
                                     for texto in _textos(lineas)))

    def test_sin_espacio_en_disco_no_escribe_su_linea(self):
        datos = dict(TODAS)
        del datos["availableDiskSpace"]
        lineas = obs_general.lineas("TikTok", datos)
        self.assertFalse(any(texto.startswith("Espacio en disco")
                             for texto in _textos(lineas)))

    def test_el_cpu_se_redondea_a_entero(self):
        for valor, esperado in ((12.4, "12"), (12.6, "13"), (0, "0")):
            with self.subTest(valor=valor):
                datos = dict(TODAS)
                datos["cpuUsage"] = valor
                lineas = obs_general.lineas("TikTok", datos)
                self.assertIn("Uso de CPU: {valor} %.".format(valor=esperado),
                              _textos(lineas))

    def test_sin_estadisticas_solo_queda_el_perfil(self):
        self.assertEqual(obs_general.lineas("TikTok", {}), [
            obs_general.FilaGeneral(
                "Conectado con OBS. Perfil: TikTok.",
                "Perfil", "TikTok", False),
        ])

    def test_el_disco_pide_atencion_solo_bajo_cinco_gb(self):
        for megas, atencion in ((4 * 1024, True), (5 * 1024 - 1, True),
                                (5 * 1024, False), (80 * 1024, False)):
            with self.subTest(megas=megas):
                datos = dict(TODAS, availableDiskSpace=megas)
                fila = obs_general.lineas("TikTok", datos)[-1]
                self.assertEqual(fila.nombre, "Espacio en disco")
                self.assertEqual(fila.atencion, atencion)


def _estado(destino="TikTok", transmision=None, grabacion=None,
            escena="Principal", microfono="Mic/Aux", silenciado=False,
            problemas=()):
    return estado_panel.resumir(
        destino, transmision or {"outputActive": False, "outputDuration": 0},
        grabacion or {"outputActive": False, "outputPaused": False,
                      "outputTimecode": "00:00:00.000"},
        escena, microfono, silenciado, problemas)


class TestResumenDeGeneral(unittest.TestCase):
    """El estado de General reúne la transmisión, la escena y el equipo."""

    def test_con_transmision_activa_empieza_por_su_titular(self):
        estado = _estado(transmision={"outputActive": True,
                                      "outputDuration": 61})
        resultado = obs_general.resumen(estado, "TikTok", SANA)
        self.assertEqual(resultado[0].texto,
                         "Transmisión a TikTok activa desde hace 1 min")
        self.assertEqual(resultado[0].nombre, "Transmisión")
        self.assertEqual(resultado[0].valor, "En directo en TikTok: 1 min")
        textos = _textos(resultado)
        self.assertIn("Escena actual: Principal", textos)
        self.assertIn("Micrófono Mic/Aux: activado", textos)
        self.assertIn("Grabación: detenida", textos)
        self.assertIn("Conectado con OBS. Perfil: TikTok.", textos)

    def test_con_un_problema_de_revision_lo_encabeza(self):
        estado = _estado(problemas=("El micrófono está silenciado.",))
        resultado = obs_general.resumen(estado, "TikTok", SANA)
        self.assertEqual(
            resultado[0].texto,
            "Revisa antes de transmitir: El micrófono está silenciado.")
        self.assertTrue(resultado[0].atencion)

    def test_sin_destino_pide_elegirlo(self):
        estado = _estado(destino="")
        resultado = obs_general.resumen(estado, "", SANA)
        self.assertEqual(resultado[0].texto, "Elige a dónde transmitir")
        self.assertTrue(resultado[0].atencion)

    def test_con_grabacion_en_pausa_lo_dice_en_sus_lineas(self):
        estado = _estado(grabacion={
            "outputActive": True, "outputPaused": True,
            "outputTimecode": "00:02:03.500"})
        self.assertIn("Grabación: en pausa, 00:02:03",
                      _textos(obs_general.resumen(estado, "TikTok", SANA)))

    def test_sin_estadisticas_queda_el_estado_y_el_perfil(self):
        estado = _estado()
        self.assertEqual(obs_general.resumen(estado, "TikTok", {}), [
            obs_general.FilaGeneral(
                "Preparado para transmitir a TikTok", "Transmisión",
                "Preparado para transmitir a TikTok", False),
            obs_general.FilaGeneral(
                "Escena actual: Principal", "Escena", "Principal", False),
            obs_general.FilaGeneral(
                "Micrófono Mic/Aux: activado", "Micrófono",
                "Mic/Aux: activado", False),
            obs_general.FilaGeneral(
                "Grabación: detenida", "Grabación", "detenida", False),
            obs_general.FilaGeneral(
                "Conectado con OBS. Perfil: TikTok.", "Perfil",
                "TikTok", False),
        ])

    def test_el_disco_casi_lleno_pasa_adelante_sin_cambiar_el_resto(self):
        estado = _estado()
        resultado = obs_general.resumen(estado, "TikTok", TODAS)
        self.assertEqual(_textos(resultado), [
            "Espacio en disco disponible: 2,0 GB, queda poco espacio.",
            "Preparado para transmitir a TikTok",
            "Escena actual: Principal",
            "Micrófono Mic/Aux: activado",
            "Grabación: detenida",
            "Conectado con OBS. Perfil: TikTok.",
            "Uso de CPU: 13 %.",
            "Fotogramas omitidos por retraso en la codificación: 3 de 100.",
            "Fotogramas perdidos por retraso de procesamiento: 5 de 200.",
        ])
        self.assertTrue(resultado[0].atencion)
        self.assertEqual((resultado[0].nombre, resultado[0].valor),
                         ("Espacio en disco", "2,0 GB, queda poco espacio"))
        self.assertFalse(any(fila.atencion for fila in resultado[1:]))

    def test_las_filas_que_piden_atencion_conservan_su_orden_relativo(self):
        estado = _estado(destino="", problemas=("Un problema.",))
        resultado = obs_general.resumen(estado, "TikTok", TODAS)
        self.assertEqual([fila.nombre for fila in resultado[:2]],
                         ["Transmisión", "Espacio en disco"])
        self.assertEqual([fila.atencion for fila in resultado[:2]],
                         [True, True])
        self.assertFalse(any(fila.atencion for fila in resultado[2:]))

    def test_ningun_dato_aparece_dos_veces(self):
        estado = _estado(transmision={"outputActive": True,
                                      "outputDuration": 61})
        resultado = _textos(obs_general.resumen(estado, "TikTok", SANA))
        self.assertEqual(len(resultado), len(set(resultado)))


class TestDiscoConPocoEspacio(unittest.TestCase):

    def test_cuando_queda_poco_el_aviso_va_en_la_fila(self):
        fila = obs_general.lineas("TikTok", TODAS)[-1]
        self.assertEqual(
            fila.texto,
            "Espacio en disco disponible: 2,0 GB, queda poco espacio.")
        self.assertEqual(fila.valor, "2,0 GB, queda poco espacio")
        self.assertTrue(fila.atencion)


if __name__ == "__main__":
    unittest.main()
