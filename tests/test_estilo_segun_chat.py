# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué estilo de aviso sigue al diseño del chat cuando nadie lo eligió."""

import tempfile
import unittest

from guyrapu.core import config, paths, rutas_escena
from guyrapu.obs import disenos_chat_propios, estilos_aviso, estilo_segun_chat
from tests.rutas_temporales import redirigir_rutas


def _propio(clave, base):
    return [{"clave": clave, "nombre": "Mío", "descripcion": "Mío",
             "base": base, "valores": {}}]


class TestResolver(unittest.TestCase):

    def _todos(self, valor):
        return {clave: valor for clave, _nombre in estilos_aviso.TIPOS}

    def test_p1_sin_marcas_cada_diseno_de_fabrica_usa_su_estilo(self):
        for diseno, esperado in (("tarjetas", "guyrapu"),
                                 ("subtitulos", "clasico"),
                                 ("burbujas", "tarjeta")):
            with self.subTest(diseno=diseno):
                self.assertEqual(
                    estilo_segun_chat.resolver({}, diseno),
                    self._todos(esperado))

    def test_p1_un_diseno_propio_usa_el_estilo_de_su_base(self):
        for base, esperado in (("tarjetas", "guyrapu"),
                               ("subtitulos", "clasico"),
                               ("burbujas", "tarjeta")):
            with self.subTest(base=base):
                self.assertEqual(
                    estilo_segun_chat.resolver(
                        {}, "propio-1", _propio("propio-1", base)),
                    self._todos(esperado))

    def test_p1_un_diseno_propio_que_ya_no_existe_vale_como_tarjetas(self):
        propios = _propio("propio-1", "burbujas")
        self.assertEqual(
            estilo_segun_chat.resolver({}, "propio-2", propios),
            self._todos("guyrapu"))

    def test_p3_respeta_lo_marcado_y_completa_solo_los_vacios(self):
        marcados = {
            "comando": "mio",
            "disparador": "clasico",
            "mensaje": "",
            "encuesta": "tarjeta",
            "meta": "",
            "pregunta": "alto_contraste",
        }
        self.assertEqual(estilo_segun_chat.resolver(marcados, "burbujas"), {
            "comando": "mio",
            "disparador": "clasico",
            "mensaje": "tarjeta",
            "encuesta": "tarjeta",
            "meta": "tarjeta",
            "pregunta": "alto_contraste",
        })


class TestPara(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        paths.config_ini().write_text(
            "[overlay]\ndiseno_chat = burbujas\n"
            "[sesion]\navisos_siguen_chat = true\n", encoding="utf-8")
        paths.estilos_avisos().write_text(
            '{"estilos": [], "por_tipo": {"comando": "banda"}}',
            encoding="utf-8")

    def test_lo_marcado_gana_sobre_el_diseno_del_chat(self):
        self.assertEqual(
            estilo_segun_chat.para("", "comando")["clave"], "banda")

    def test_sin_marca_sigue_al_diseno_del_chat(self):
        self.assertEqual(
            estilo_segun_chat.para("", "mensaje")["clave"], "tarjeta")

    def test_una_clave_elegida_se_respeta(self):
        self.assertEqual(
            estilo_segun_chat.para("clasico", "mensaje")["clave"], "clasico")

    def test_carga_los_estilos_del_usuario(self):
        estilos_aviso.guardar_estilos(paths.estilos_avisos(), [
            {"clave": "mio", "nombre": "Mío"}])
        self.assertEqual(
            estilo_segun_chat.para("mio", "mensaje")["clave"], "mio")


class TestPredeterminados(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _config(self, diseno):
        paths.config_ini().write_text(
            f"[overlay]\nactivo = false\ndiseno_chat = {diseno}\n"
            "[sesion]\navisos_siguen_chat = true\n",
            encoding="utf-8")

    def _marcar(self):
        paths.estilos_avisos().write_text(
            '{"estilos": [], "por_tipo": {"comando": "tarjeta"}}',
            encoding="utf-8")

    def test_p1_p3_p4_config_viejo_usa_clasico_y_conserva_lo_marcado(self):
        paths.config_ini().write_text(
            "[overlay]\nactivo = false\ndiseno_chat = burbujas\n",
            encoding="utf-8")
        self._marcar()
        esperado = {clave: "clasico"
                    for clave, _nombre in estilos_aviso.TIPOS}
        esperado["comando"] = "tarjeta"
        for _ in range(2):
            config.cargar_configuracion()
            self.assertEqual(estilo_segun_chat.predeterminados(), esperado)
        p = config._mk_parser()
        p.read(paths.config_ini(), encoding="utf-8")
        self.assertEqual(p.get("sesion", "avisos_siguen_chat"), "false")

    def test_p2_p3_p4_instalacion_nueva_usa_guyrapu_y_conserva_lo_marcado(self):
        self._marcar()
        esperado = {clave: "guyrapu"
                    for clave, _nombre in estilos_aviso.TIPOS}
        esperado["comando"] = "tarjeta"
        for _ in range(2):
            config.cargar_configuracion()
            self.assertEqual(estilo_segun_chat.predeterminados(), esperado)

    def test_archivo_legible_sin_clave_antes_de_completarse_da_clasico(self):
        paths.config_ini().write_text(
            "[overlay]\nactivo = false\ndiseno_chat = burbujas\n",
            encoding="utf-8")
        self.assertEqual(
            set(estilo_segun_chat.predeterminados().values()), {"clasico"})

    def test_p2_lee_el_diseno_guardado_con_el_chat_apagado(self):
        self._config("burbujas")
        resueltos = estilo_segun_chat.predeterminados()
        self.assertEqual(set(resueltos.values()), {"tarjeta"})

    def test_solo_lee_config_ini(self):
        self.assertEqual(
            set(estilo_segun_chat.predeterminados().values()), {"guyrapu"})
        self.assertFalse(paths.config_ini().exists())
        self._config("burbujas")
        antes = paths.config_ini().read_bytes()
        estilo_segun_chat.predeterminados()
        self.assertEqual(paths.config_ini().read_bytes(), antes)

    def test_un_config_ini_ilegible_vale_como_tarjetas(self):
        for contenido in (b"sin seccion\n", b"[overlay]\ndiseno_chat = \xff\n"):
            with self.subTest(contenido=contenido):
                paths.config_ini().write_bytes(contenido)
                self.assertEqual(
                    set(estilo_segun_chat.predeterminados().values()),
                    {"guyrapu"})

    def test_lee_los_marcados_los_disenos_propios_y_los_vacios(self):
        self._config("propio-1")
        clave, motivo = disenos_chat_propios.crear(
            rutas_escena.disenos_chat_propios(), "Mío", "Mío",
            "subtitulos", {})
        self.assertEqual(motivo, "")
        self.assertEqual(clave, "propio-1")
        ruta = paths.estilos_avisos()
        ruta.write_text(
            '{"estilos": [], "por_tipo": {"comando": "banda", '
            '"disparador": "clasico"}}', encoding="utf-8")
        resueltos = estilo_segun_chat.predeterminados()
        self.assertEqual(resueltos, {
            "comando": "banda",
            "disparador": "clasico",
            "mensaje": "clasico",
            "encuesta": "clasico",
            "meta": "clasico",
            "pregunta": "clasico",
        })


if __name__ == "__main__":
    unittest.main()
