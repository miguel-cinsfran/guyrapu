# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo puro de qa/simulacro_redes_casos.py, sin ventanas ni Edge."""

import importlib.util
import unittest
from pathlib import Path

_RUTA = Path(__file__).resolve().parent.parent / "qa" / "simulacro_redes_casos.py"
_paquete = importlib.util.spec_from_file_location(
    "simulacro_redes_casos", _RUTA)
casos = importlib.util.module_from_spec(_paquete)
_paquete.loader.exec_module(casos)


def _datos(**cambios):
    datos = {
        "oido": [],
        "youtube": [],
        "tiktok": [],
        "tiktok_destino": "",
        "foco": True,
        "opciones": [],
        "envio_visible": False,
        "etiqueta_visible": False,
        "seleccion": None,
        "redes": [],
        "motivo": "",
        "vuelta": {},
        "cuadros": [],
        "lista": [],
        "lista_tras_propio": [],
        "lista_tras_ajeno": [],
        "motivo_tiktok": "",
    }
    datos.update(cambios)
    return datos


def _oido(*eventos):
    return list(eventos)


class TestLecturaDeLoAnotado(unittest.TestCase):

    def test_conserva_el_orden_y_distingue_anuncios_de_sonidos(self):
        oido = casos.leer_anotado([
            ("anuncio", "Hola"),
            ("sonido", "enviado"),
            ("anuncio", "Listo"),
        ])
        self.assertEqual(oido, (
            ("anuncio", "Hola"),
            ("sonido", "enviado"),
            ("anuncio", "Listo"),
        ))

    def test_vacio_es_tupla_vacia(self):
        self.assertEqual(casos.leer_anotado(None), ())
        self.assertEqual(casos.leer_anotado([]), ())

    def test_acepta_registros_con_clave_y_valor(self):
        self.assertEqual(casos.leer_anotado([
            {"clase": "anuncio", "valor": "Hola"}]),
            (("anuncio", "Hola"),))


class TestLeerTiktok(unittest.TestCase):

    def test_lee_textos_y_destino_de_los_pedidos(self):
        textos, destino = casos.leer_tiktok(
            [{"cuerpo": '{"content": "hola"}'},
             {"cuerpo": '{"content": "chau"}'}],
            [{"consulta": {"uniqueId": ["otro_directo"]}}])
        self.assertEqual(textos, ["hola", "chau"])
        self.assertEqual(destino, "otro_directo")

    def test_sin_pedidos_da_lista_vacia_y_destino_vacio(self):
        self.assertEqual(casos.leer_tiktok([], []), ([], ""))

    def test_cuerpo_que_no_es_json_se_salta(self):
        textos, destino = casos.leer_tiktok(
            [{"cuerpo": "roto"}, {"cuerpo": '{"content": "vale"}'}], [])
        self.assertEqual(textos, ["vale"])
        self.assertEqual(destino, "")


class TestAnotado(unittest.TestCase):

    def test_guardan_anuncios_y_sonidos_en_orden(self):
        anotado = casos.Anotado()
        anotado.anunciar("Hola")
        anotado.sonar("enviado")
        anotado.anunciar("Listo")
        self.assertEqual(casos.leer_anotado(anotado.registros()), (
            ("anuncio", "Hola"),
            ("sonido", "enviado"),
            ("anuncio", "Listo"),
        ))
        anotado.limpiar()
        self.assertEqual(anotado.registros(), [])

    def test_guardar_una_copia_no_deja_tocar_el_registro(self):
        anotado = casos.Anotado()
        copia = anotado.registros()
        copia.append(("anuncio", "otro"))
        self.assertEqual(anotado.registros(), [])


class TestCasoUno(unittest.TestCase):

    def _bien(self):
        return _datos(
            youtube=[casos.TEXTO_UNO],
            tiktok=[casos.TEXTO_UNO],
            oido=_oido(("sonido", "enviado"), ("anuncio", casos.CONFIRMACION_DOS)),
        )

    def test_una_entrada_escribe_en_las_dos_y_avisa_una_vez(self):
        self.assertTrue(casos.resultado_caso(1, self._bien())[0])

    def test_dos_avisos_de_confirmacion_fallan(self):
        datos = self._bien()
        datos["oido"].append(
            ("anuncio", casos.CONFIRMA_YOUTUBE))
        bien, detalle = casos.resultado_caso(1, datos)
        self.assertFalse(bien)
        self.assertIn("avisos", detalle)

    def test_foco_fuera_del_cuadro_falla(self):
        datos = self._bien()
        datos["foco"] = False
        bien, detalle = casos.resultado_caso(1, datos)
        self.assertFalse(bien)
        self.assertIn("foco", detalle)


class TestCasoDos(unittest.TestCase):

    def _bien(self):
        return _datos(
            youtube=[casos.TEXTO_UNO],
            tiktok=[casos.TEXTO_UNO],
            lista_tras_propio=[],
            lista_tras_ajeno=[
                "12:00 Otra Persona: " + casos.TEXTO_UNO],
        )

    def test_el_propio_no_vuelve_y_el_ajeno_si(self):
        self.assertTrue(casos.resultado_caso(2, self._bien())[0])

    def test_si_el_propio_vuelve_falla(self):
        datos = self._bien()
        datos["lista_tras_propio"] = [
            "12:00 " + casos.CUENTA + ": " + casos.TEXTO_UNO]
        bien, detalle = casos.resultado_caso(2, datos)
        self.assertFalse(bien)
        self.assertIn("propio", detalle)

    def test_si_el_ajeno_se_repite_falla(self):
        datos = self._bien()
        datos["lista_tras_ajeno"].append(
            "12:01 Otra Persona: " + casos.TEXTO_UNO)
        bien, detalle = casos.resultado_caso(2, datos)
        self.assertFalse(bien)
        self.assertIn("otra persona", detalle)


class TestCasoTres(unittest.TestCase):

    def _bien(self):
        vuelta = {
            "cuadro": casos.TEXTO_UNO,
            "redes": ["tiktok"],
            "seleccion": 2,
        }
        return _datos(
            youtube=[casos.TEXTO_UNO, casos.TEXTO_DOS],
            tiktok=[casos.TEXTO_UNO, casos.TEXTO_UNO, casos.TEXTO_DOS],
            vuelta=vuelta,
            oido=_oido(
                ("anuncio", casos.AVISO_RECHAZO),
                ("anuncio", casos.CONFIRMA_TIKTOK),
                ("anuncio", casos.CONFIRMACION_DOS),
            ),
            cuadros=[{"tecla": "intro"}],
        )

    def test_rechaza_vuelve_a_tiktok_reintenta_y_luego_va_a_las_dos(self):
        self.assertTrue(casos.resultado_caso(3, self._bien())[0])

    def test_reintento_que_tambien_va_a_youtube_falla(self):
        datos = self._bien()
        datos["youtube"] = [
            casos.TEXTO_UNO, casos.TEXTO_UNO, casos.TEXTO_DOS]
        bien, detalle = casos.resultado_caso(3, datos)
        self.assertFalse(bien)
        self.assertIn("YouTube", detalle)

    def test_aviso_sin_el_motivo_de_tiktok_falla(self):
        datos = self._bien()
        datos["oido"] = _oido(("anuncio", casos.CONFIRMA_YOUTUBE))
        bien, detalle = casos.resultado_caso(3, datos)
        self.assertFalse(bien)
        self.assertIn("TikTok", detalle)

    def test_volver_con_destino_youtube_falla(self):
        datos = self._bien()
        datos["vuelta"]["redes"] = ["youtube"]
        bien, detalle = casos.resultado_caso(3, datos)
        self.assertFalse(bien)
        self.assertIn("destino", detalle)

    def test_cuadro_sin_intro_falla(self):
        datos = self._bien()
        datos["cuadros"][0]["tecla"] = ""
        bien, detalle = casos.resultado_caso(3, datos)
        self.assertFalse(bien)
        self.assertIn("Intro", detalle)


class TestCasoCuatro(unittest.TestCase):

    def _bien(self):
        vuelta = {
            "cuadro": casos.TEXTO_UNO,
            "redes": ["youtube"],
            "seleccion": 1,
        }
        return _datos(
            youtube=[casos.TEXTO_UNO, casos.TEXTO_UNO, casos.TEXTO_DOS],
            tiktok=[casos.TEXTO_UNO, casos.TEXTO_DOS],
            vuelta=vuelta,
            oido=_oido(
                ("anuncio", casos.AVISO_FALLO_YOUTUBE),
                ("anuncio", casos.CONFIRMACION_DOS),
            ),
            cuadros=[{"tecla": "intro"}],
        )

    def test_youtube_falla_tiktok_sale_reintenta_solo_youtube_y_luego_las_dos(self):
        self.assertTrue(casos.resultado_caso(4, self._bien())[0])

    def test_reintento_que_tambien_va_a_tiktok_falla(self):
        datos = self._bien()
        datos["tiktok"] = [
            casos.TEXTO_UNO, casos.TEXTO_UNO, casos.TEXTO_DOS]
        bien, detalle = casos.resultado_caso(4, datos)
        self.assertFalse(bien)
        self.assertIn("TikTok", detalle)

    def test_aviso_sin_el_motivo_de_youtube_falla(self):
        datos = self._bien()
        datos["oido"] = _oido(("anuncio", casos.CONFIRMA_TIKTOK))
        bien, detalle = casos.resultado_caso(4, datos)
        self.assertFalse(bien)
        self.assertIn("YouTube", detalle)


class TestCasoCinco(unittest.TestCase):

    def _bien(self):
        vuelta = {
            "cuadro": casos.TEXTO_UNO,
            "redes": ["tiktok"],
            "seleccion": 2,
        }
        return _datos(
            youtube=[casos.TEXTO_UNO],
            tiktok=[casos.TEXTO_UNO],
            vuelta=vuelta,
            oido=_oido(("anuncio", casos.AVISO_NO_CONFIRMO)),
            cuadros=[{"tecla": "intro"}],
        )

    def test_no_confirma_pide_mirar_el_chat_y_no_reenvia(self):
        self.assertTrue(casos.resultado_caso(5, self._bien())[0])

    def test_si_se_reenvia_solo_falla(self):
        datos = self._bien()
        datos["tiktok"] = [casos.TEXTO_UNO, casos.TEXTO_UNO]
        bien, detalle = casos.resultado_caso(5, datos)
        self.assertFalse(bien)
        self.assertIn("reenv", detalle)

    def test_aviso_sin_pedir_mirar_el_chat_falla(self):
        datos = self._bien()
        datos["oido"] = _oido(("anuncio", casos.CONFIRMA_YOUTUBE))
        bien, detalle = casos.resultado_caso(5, datos)
        self.assertFalse(bien)
        self.assertIn("chat", detalle)


class TestCasoSeis(unittest.TestCase):

    def _bien(self):
        return _datos(
            opciones=["Todas las redes", "YouTube", casos.OPCION_TIKTOK],
            motivo_tiktok=casos.REASON_TIKTOK,
            youtube=[casos.TEXTO_UNO],
            tiktok=[],
            oido=[],
        )

    def test_vencida_sale_por_youtube_y_tiktok_dice_por_que(self):
        self.assertTrue(casos.resultado_caso(6, self._bien())[0])

    def test_si_tiktok_recibe_algo_falla(self):
        datos = self._bien()
        datos["tiktok"] = [casos.TEXTO_UNO]
        bien, detalle = casos.resultado_caso(6, datos)
        self.assertFalse(bien)
        self.assertIn("TikTok", detalle)

    def test_opcion_tiktok_sin_motivo_falla(self):
        datos = self._bien()
        datos["opciones"] = ["Todas las redes", "YouTube", "TikTok"]
        bien, detalle = casos.resultado_caso(6, datos)
        self.assertFalse(bien)
        self.assertIn("motivo", detalle)

    def test_motivo_de_tiktok_distinto_falla(self):
        datos = self._bien()
        datos["motivo_tiktok"] = "otro"
        bien, detalle = casos.resultado_caso(6, datos)
        self.assertFalse(bien)
        self.assertIn("motivo", detalle)


class TestCasoSiete(unittest.TestCase):

    def _bien(self):
        return _datos(
            youtube=[casos.TEXTO_UNO],
            tiktok=[casos.TEXTO_UNO],
            oido=_oido(
                ("sonido", "aviso"),
                ("anuncio", casos.AVISO_CUENTA),
                ("anuncio", "Aviso"),
                ("sonido", "enviado"),
                ("anuncio", casos.CONFIRMACION_DOS),
            ),
        )

    def test_avisa_una_vez_antes_del_primer_mensaje_y_sale_igual(self):
        self.assertTrue(casos.resultado_caso(7, self._bien())[0])

    def test_avisar_dos_veces_falla(self):
        datos = self._bien()
        datos["oido"].append(("anuncio", casos.AVISO_CUENTA))
        bien, detalle = casos.resultado_caso(7, datos)
        self.assertFalse(bien)
        self.assertIn("una vez", detalle)

    def test_avisar_despues_del_mensaje_falla(self):
        datos = self._bien()
        datos["oido"] = _oido(
            ("anuncio", casos.CONFIRMACION_DOS),
            ("anuncio", casos.AVISO_CUENTA),
        )
        bien, detalle = casos.resultado_caso(7, datos)
        self.assertFalse(bien)
        self.assertIn("antes", detalle)


class TestCasoOcho(unittest.TestCase):

    def _bien(self):
        return _datos(
            envio_visible=False,
            etiqueta_visible=False,
            redes=["tiktok"],
            youtube=[],
            tiktok=[casos.TEXTO_UNO],
            tiktok_destino=casos.DIRECTO_AJENO,
        )

    def test_sin_enviar_a_y_el_mensaje_llega_al_directo(self):
        self.assertTrue(casos.resultado_caso(8, self._bien())[0])

    def test_si_aparece_enviar_a_falla(self):
        datos = self._bien()
        datos["envio_visible"] = True
        bien, detalle = casos.resultado_caso(8, datos)
        self.assertFalse(bien)
        self.assertIn("Enviar a", detalle)

    def test_si_llega_a_otro_usuario_falla(self):
        datos = self._bien()
        datos["tiktok_destino"] = casos.CUENTA
        bien, detalle = casos.resultado_caso(8, datos)
        self.assertFalse(bien)
        self.assertIn("destino", detalle)


class TestCodigoDeSalida(unittest.TestCase):

    def test_todos_bien_da_cero(self):
        resultados = [(numero, True, "ok") for numero, _ in casos.CASOS]
        self.assertEqual(casos.codigo_salida(resultados), 0)

    def test_uno_mal_da_uno(self):
        resultados = [(1, True, "ok"), (2, False, "falló")]
        self.assertEqual(casos.codigo_salida(resultados), 1)

    def test_vacio_no_finge_que_pasaron_todos(self):
        self.assertEqual(casos.codigo_salida([]), 1)

    def test_linea_de_caso_dice_bien_o_mal_y_el_motivo(self):
        self.assertIn("bien", casos.linea_caso(1, True, "salió"))
        self.assertIn("mal", casos.linea_caso(1, False, "no salió"))


if __name__ == "__main__":
    unittest.main()
