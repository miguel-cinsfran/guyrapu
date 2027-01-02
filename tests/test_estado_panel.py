# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del resumen del estado de OBS para el panel, sin wx."""

import unittest

from guyrapu.obs import estado_panel


def _resumir(**cambios):
    datos = {
        "destino": "YouTube",
        "transmision": {"outputActive": False, "outputDuration": 0},
        "grabacion": {"outputActive": False, "outputPaused": False,
                      "outputTimecode": "00:00:00.000"},
        "escena": "Principal",
        "microfono": "Mic/Aux",
        "silenciado": False,
        "problemas": (),
    }
    datos.update(cambios)
    return estado_panel.resumir(**datos)


class TestTitular(unittest.TestCase):

    def test_listo_para_transmitir(self):
        estado = _resumir()
        self.assertEqual(estado.titular, "Preparado para transmitir a YouTube")
        self.assertEqual(estado.tono, "listo")

    def test_sin_destino_pide_elegirlo(self):
        estado = _resumir(destino="")
        self.assertEqual(estado.titular, "Elige a dónde transmitir")
        self.assertEqual(estado.tono, "listo")

    def test_transmitiendo_con_la_duracion_de_obs(self):
        estado = _resumir(
            destino="TikTok",
            transmision={"outputActive": True, "outputDuration": 30})
        self.assertEqual(
            estado.titular,
            "Transmisión a TikTok activa desde hace menos de un minuto")
        self.assertEqual(estado.tono, "activo")

    def test_transmitiendo_sin_destino_no_deja_un_hueco(self):
        estado = _resumir(
            destino="",
            transmision={"outputActive": True, "outputDuration": 61})
        self.assertEqual(estado.titular, "Transmisión activa desde hace 1 min")

    def test_transmitiendo_reutiliza_la_duracion_de_obs_estado(self):
        estado = _resumir(
            transmision={"outputActive": True, "outputDuration": 61})
        self.assertEqual(
            estado.titular,
            "Transmisión a YouTube activa desde hace 1 min")

    def test_con_problemas_muestra_el_primero_con_tono_aviso(self):
        estado = _resumir(problemas=("El micrófono Mic/Aux está silenciado.",
                                     "La escena no tiene fuentes visibles."))
        self.assertEqual(
            estado.titular,
            "Revisa antes de transmitir: El micrófono Mic/Aux está silenciado.")
        self.assertEqual(estado.tono, "aviso")

    def test_transmitir_manda_sobre_los_problemas(self):
        estado = _resumir(
            transmision={"outputActive": True, "outputDuration": 0},
            problemas=("Un problema.",))
        self.assertEqual(estado.tono, "activo")
        self.assertTrue(estado.titular.startswith("Transmisión a YouTube activa"))

    def test_sin_destino_no_hay_problemas(self):
        estado = _resumir(destino="", problemas=("Un problema.",))
        self.assertEqual(estado.titular, "Elige a dónde transmitir")

    def test_en_directo_corto_con_destino_y_sin_destino(self):
        estado = _resumir(
            destino="YouTube",
            transmision={"outputActive": True, "outputDuration": 4360})
        self.assertEqual(estado.titular,
                         "Transmisión a YouTube activa desde hace 1 h 12 min")
        self.assertEqual(estado.en_directo,
                         "En directo en YouTube: 1 h 12 min")
        sin = _resumir(
            destino="",
            transmision={"outputActive": True, "outputDuration": 61})
        self.assertEqual(sin.en_directo, "En directo: 1 min")
        self.assertEqual(_resumir().en_directo, "")

    def test_en_directo_no_cuenta_en_la_comparacion_ni_en_el_repr(self):
        uno = estado_panel.EstadoPanel(
            titular="x", tono="activo", lineas=(), en_directo="uno")
        otro = estado_panel.EstadoPanel(
            titular="x", tono="activo", lineas=(), en_directo="otro")
        self.assertEqual(uno, otro)
        self.assertEqual(repr(uno), repr(otro))
        self.assertNotIn("uno", repr(uno))

    def test_titular_con_duracion_pone_al_dia_en_directo(self):
        estado = _resumir(
            destino="YouTube",
            transmision={"outputActive": True, "outputDuration": 30})
        nuevo = estado_panel.titular_con_duracion(
            estado, {"outputActive": True}, 4360)
        self.assertEqual(nuevo.titular,
                         "Transmisión a YouTube activa desde hace 1 h 12 min")
        self.assertEqual(nuevo.en_directo,
                         "En directo en YouTube: 1 h 12 min")


class TestLineas(unittest.TestCase):

    def test_lineas_completas_en_orden(self):
        estado = _resumir()
        self.assertEqual(estado.lineas, (
            "Escena actual: Principal",
            "Micrófono Mic/Aux: activado",
            "Grabación: detenida",
        ))

    def test_microfono_silenciado(self):
        estado = _resumir(silenciado=True)
        self.assertIn("Micrófono Mic/Aux: silenciado", estado.lineas)

    def test_sin_microfono_se_omite_la_linea(self):
        estado = _resumir(microfono="")
        self.assertEqual(estado.lineas, (
            "Escena actual: Principal",
            "Grabación: detenida",
        ))

    def test_sin_escena_se_omite_la_linea(self):
        estado = _resumir(escena="")
        self.assertEqual(estado.lineas, (
            "Micrófono Mic/Aux: activado",
            "Grabación: detenida",
        ))

    def test_grabacion_en_curso_con_tiempo(self):
        estado = _resumir(
            grabacion={"outputActive": True, "outputPaused": False,
                       "outputTimecode": "00:01:02.500"})
        self.assertIn("Grabación: en curso, 00:01:02", estado.lineas)

    def test_grabacion_en_pausa_con_tiempo(self):
        estado = _resumir(
            grabacion={"outputActive": True, "outputPaused": True,
                       "outputTimecode": "00:02:03.500"})
        self.assertIn("Grabación: en pausa, 00:02:03", estado.lineas)


class TestFranja(unittest.TestCase):

    def test_transmitiendo_da_su_simbolo_titular_y_detalle(self):
        transmision = {"outputActive": True, "outputDuration": 30}
        estado = _resumir(transmision=transmision)
        self.assertEqual(estado_panel.franja(estado, transmision, True), (
            estado_panel.SIMBOLO_TRANSMITIENDO,
            "En directo en YouTube: menos de un minuto",
            "Micrófono activado. Grabación detenida. Escena: Principal"))

    def test_sin_transmitir_da_su_simbolo_y_titular(self):
        self.assertEqual(
            estado_panel.franja(_resumir(), {"outputActive": False}, True)[:2],
            (estado_panel.SIMBOLO_SIN_TRANSMITIR, "Sin transmitir"))

    def test_algo_que_revisar_da_su_simbolo_y_titular_de_resumir(self):
        estado = _resumir(problemas=("El micrófono Mic/Aux está silenciado.",))
        self.assertEqual(
            estado_panel.franja(estado, {"outputActive": False}, True)[:2],
            (estado_panel.SIMBOLO_AVISO,
             "Revisa antes de transmitir: El micrófono Mic/Aux está silenciado."))

    def test_sin_conexion_no_muestra_detalle(self):
        estado = _resumir()
        self.assertEqual(
            estado_panel.franja(estado, {"outputActive": False}, False),
            (estado_panel.SIMBOLO_SIN_CONEXION,
             "Sin conexión con OBS", ""))
        self.assertEqual(
            estado_panel.franja(None, None, False),
            (estado_panel.SIMBOLO_SIN_CONEXION,
             "Sin conexión con OBS", ""))

    def test_conectando_usa_el_mismo_simbolo_y_su_titular(self):
        self.assertEqual(
            estado_panel.franja(
                None, None, estado_panel.CONEXION_CONECTANDO),
            (estado_panel.SIMBOLO_SIN_CONEXION,
             "Conectando con OBS", ""))

    def test_texto_de_listas_sale_del_estado_de_conexion(self):
        self.assertEqual(
            estado_panel.texto_lista(estado_panel.CONEXION_CONECTANDO),
            "Conectando con OBS. Si estaba cerrado, puede tardar un poco.")
        self.assertEqual(
            estado_panel.texto_lista(estado_panel.CONEXION_SIN_CONEXION),
            "Sin conexión con OBS. Abre OBS y elige Conectar, en General.")
        self.assertIsNone(
            estado_panel.texto_lista(estado_panel.CONEXION_CONECTADO))

    def test_sin_microfono_el_detalle_lo_omite(self):
        estado = _resumir(microfono="", grabacion={
            "outputActive": True, "outputPaused": False,
            "outputTimecode": "00:01:02.500"})
        self.assertEqual(
            estado_panel.franja(estado, {"outputActive": False}, True)[2],
            "Grabación en curso, 00:01:02. Escena: Principal")

    def test_grabacion_en_pausa_aparece_en_el_detalle(self):
        estado = _resumir(grabacion={
            "outputActive": True, "outputPaused": True,
            "outputTimecode": "00:02:03.500"})
        self.assertEqual(
            estado_panel.franja(estado, {"outputActive": False}, True)[2],
            "Micrófono activado. Grabación en pausa, 00:02:03. "
            "Escena: Principal")

    def test_el_detalle_sin_sonido_dice_microfono_sin_sonido(self):
        estado = _resumir()
        self.assertEqual(
            estado_panel.franja(
                estado, {"outputActive": False}, True, sin_sonido=True)[2],
            "Micrófono sin sonido. Grabación detenida. Escena: Principal")

    def test_el_detalle_silenciado_dice_microfono_silenciado(self):
        estado = _resumir(silenciado=True)
        self.assertEqual(
            estado_panel.franja(
                estado, {"outputActive": False}, True, sin_sonido=True)[2],
            "Micrófono silenciado. Grabación detenida. Escena: Principal")

    def test_el_detalle_omite_la_escena_si_no_hay(self):
        estado = _resumir(escena="")
        self.assertEqual(
            estado_panel.franja(estado, {"outputActive": False}, True)[2],
            "Micrófono activado. Grabación detenida")


class TestTextoDeAviso(unittest.TestCase):

    def test_agrega_el_paso_cuando_el_motivo_no_lo_trae(self):
        self.assertEqual(
            estado_panel.texto_aviso("OBS no está disponible."),
            "OBS no está disponible. Abre OBS y elige Conectar.")
        self.assertEqual(
            estado_panel.texto_aviso("OBS no está disponible"),
            "OBS no está disponible. Abre OBS y elige Conectar.")

    def test_con_obs_conectado_el_motivo_queda_como_llego(self):
        motivo = "Ya existe una fuente con ese nombre en OBS."
        self.assertEqual(
            estado_panel.texto_aviso(motivo, conectado=True), motivo)

    def test_no_repite_el_paso_si_el_motivo_ya_trae_uno(self):
        self.assertEqual(
            estado_panel.texto_aviso(
                "OBS no está disponible. Abre OBS y elige Conectar."),
            "OBS no está disponible. Abre OBS y elige Conectar.")
        self.assertEqual(
            estado_panel.texto_aviso(
                "OBS is not available. Open OBS and choose Connect."),
            "OBS is not available. Open OBS and choose Connect.")

    def test_el_texto_fijo_sin_conexion_cambia_en_general_y_en_las_demas(self):
        self.assertEqual(
            estado_panel.TEXTO_SIN_CONEXION,
            "Sin conexión con OBS. Abre OBS y elige Conectar.")
        self.assertEqual(
            estado_panel.texto_lista(estado_panel.CONEXION_SIN_CONEXION),
            "Sin conexión con OBS. Abre OBS y elige Conectar, en General.")

    def test_p2_escenas_y_fuentes_dicen_su_propio_texto_sin_conexion(self):
        sin = estado_panel.CONEXION_SIN_CONEXION
        self.assertEqual(
            estado_panel.texto_lista(sin, estado_panel.LUGAR_ESCENAS),
            "No hay escenas. Abre OBS y elige Conectar.")
        self.assertEqual(
            estado_panel.texto_lista(sin, estado_panel.LUGAR_FUENTES),
            "No hay fuentes. Aparecen al conectar con OBS.")
        self.assertEqual(
            estado_panel.texto_lista(
                estado_panel.CONEXION_CONECTANDO, estado_panel.LUGAR_FUENTES),
            "Conectando con OBS. Si estaba cerrado, puede tardar un poco.")
        self.assertIsNone(estado_panel.texto_lista(
            estado_panel.CONEXION_CONECTADO, estado_panel.LUGAR_ESCENAS))

    def test_p5_general_sin_conexion_dice_que_no_hay_datos_de_obs(self):
        self.assertEqual(
            estado_panel.TEXTO_GENERAL_SIN_CONEXION,
            "No hay datos de OBS. Abre OBS y elige Conectar.")


class TestRotuloMicrofono(unittest.TestCase):

    def test_p7_con_el_rotulo_a_la_vista_el_detalle_no_nombra_el_microfono(
            self):
        estado = _resumir()
        self.assertEqual(
            estado_panel.franja(
                estado, {"outputActive": False}, True, rotulo_visible=True),
            (estado_panel.SIMBOLO_SIN_TRANSMITIR, "Sin transmitir",
             "Grabación detenida. Escena: Principal"))

    def test_p7_sin_el_rotulo_el_detalle_sigue_nombrando_el_microfono(self):
        estado = _resumir()
        self.assertEqual(
            estado_panel.franja(
                estado, {"outputActive": False}, True, rotulo_visible=False)[2],
            "Micrófono activado. Grabación detenida. Escena: Principal")

    def test_p7_el_rotulo_a_la_vista_tampoco_repite_el_silencio(self):
        estado = _resumir(silenciado=True)
        self.assertEqual(
            estado_panel.franja(
                estado, {"outputActive": False}, True,
                sin_sonido=True, rotulo_visible=True)[2],
            "Grabación detenida. Escena: Principal")


if __name__ == "__main__":
    unittest.main()
