# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que leen y cambian ajustes de Guyrapu."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import categorias_preferencias
from guyrapu.core import idioma
from guyrapu.mcp import ajustes_mcp
from guyrapu.mcp import atender as modulo_atender
from guyrapu.ui import gui_aplicar_preferencias
from tests.rutas_temporales import redirigir_rutas


def _entrada(clave):
    seccion, nombre = clave.split(".", 1)
    return cat.ajuste(seccion, nombre)


class Aplicador:
    """Doble que cambia la config en memoria y anota el pedido."""

    def __init__(self, config):
        self.config = config
        self.llamadas = []

    def __call__(self, entrada, texto):
        anterior = self.config.get(entrada.en_memoria, cat.fabrica(entrada))
        self.config[entrada.en_memoria] = cat.convertir(entrada, texto)
        self.llamadas.append((entrada.seccion, entrada.clave, texto))
        return anterior


def _contexto(config, aplicador=None, abiertas=False, avisos=None):
    def leer(entrada):
        return config.get(entrada.en_memoria, cat.fabrica(entrada))

    def no_aplicar(_entrada, _texto):
        raise AssertionError("no debía aplicarse")

    return {
        "idioma": "es",
        "leer_ajuste": leer,
        "aplicar_ajuste": aplicador or no_aplicar,
        "preferencias_abiertas": lambda: abiertas,
        "avisar": (avisos.append if avisos is not None else None),
        "config": lambda: config,
    }


def _listar(argumentos, contexto):
    partes = ajustes_mcp.listar(argumentos, contexto)
    return json.loads(partes[0]["text"])


def _valor_valido(entrada):
    if entrada.tipo is bool:
        return "true"
    if entrada.opciones:
        return entrada.opciones[0]
    if entrada.tipo is str:
        return "texto"
    return str(entrada.minimo if entrada.minimo is not None else 0)


class TestListar(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.config = {"tamanio_fuente_chat": 16, "mostrar_metadatos": True}

    def test_p1_estan_todos_agrupados_en_el_orden_de_preferencias(self):
        grupos = _listar({}, _contexto(self.config))["categories"]
        categorias = [grupo["category"] for grupo in grupos]
        orden = [_(c) for c in categorias_preferencias.CATEGORIAS]
        posiciones = [orden.index(categoria) for categoria in categorias]
        self.assertEqual(posiciones, sorted(posiciones))
        claves = [ajuste["key"] for grupo in grupos
                  for ajuste in grupo["settings"]]
        self.assertEqual(len(claves), len(cat.AJUSTES))
        self.assertEqual(set(claves), {
            f"{a.seccion}.{a.clave}" for a in cat.AJUSTES})

    def test_p1_cada_ajuste_trae_sus_datos(self):
        grupos = _listar({}, _contexto(self.config))["categories"]
        ajustes = {ajuste["key"]: ajuste for grupo in grupos
                   for ajuste in grupo["settings"]}
        fuente = ajustes["ui.tamanio_fuente_chat"]
        self.assertEqual(fuente["label"], "Tamaño de letra del chat")
        self.assertEqual(fuente["category"], _("Interfaz"))
        self.assertEqual(fuente["type"], "integer")
        self.assertEqual(fuente["range"], [8, 24])
        self.assertEqual(fuente["current"], "16")
        self.assertEqual(fuente["factory"], "12")
        casilla = ajustes["ui.mostrar_metadatos"]
        self.assertEqual(casilla["type"], "boolean")
        self.assertEqual(casilla["values"], ["true", "false"])
        self.assertEqual(casilla["current"], "true")
        opcion = ajustes["musica.repetir"]
        self.assertEqual(opcion["type"], "string")
        self.assertEqual(opcion["values"], list(_entrada(
            "musica.repetir").opciones))

    def test_p1_con_category_filtra_solo_esa(self):
        grupos = _listar({"category": _("Interfaz")},
                         _contexto(self.config))["categories"]
        self.assertEqual([grupo["category"] for grupo in grupos],
                         [_("Interfaz")])
        self.assertEqual(
            {ajuste["key"] for ajuste in grupos[0]["settings"]},
            {f"{a.seccion}.{a.clave}" for a in cat.AJUSTES
             if a.categoria == categorias_preferencias.INTERFAZ})

    def test_p1_los_ajustes_no_cambiables_lo_dicen(self):
        ajustes = {ajuste["key"]: ajuste
                   for grupo in _listar({}, _contexto(self.config))["categories"]
                   for ajuste in grupo["settings"]}
        self.assertIs(ajustes["ui.idioma"]["changeable"], False)
        self.assertIs(ajustes["mcp.activo"]["changeable"], False)
        self.assertNotIn("changeable", ajustes["ui.tamanio_fuente_chat"])

    def test_p2_las_categorias_sin_ajustes_se_nombran_con_nota(self):
        respuesta = _listar({}, _contexto(self.config))
        esperadas = [_(c) for c in (
            categorias_preferencias.SONIDOS,
            categorias_preferencias.ATAJOS,
            categorias_preferencias.VOCES,
            categorias_preferencias.FILTROS,
            categorias_preferencias.ESTADO,
            categorias_preferencias.YOUTUBE,
            categorias_preferencias.INTELIGENCIA_ARTIFICIAL,
            categorias_preferencias.CAMARA,
            categorias_preferencias.DESCARGAS,
        )]
        self.assertEqual(respuesta["not_available"], esperadas)
        nota = respuesta["not_available_note"]
        self.assertIn(_("Preferences"), nota)
        self.assertIn("AI", nota)
        self.assertIn("read", nota)
        self.assertIn("change", nota)

    def test_p3_al_pedir_una_categoria_sin_catalogo_lo_explica(self):
        respuesta = _listar({"category": _("Voces")}, _contexto(self.config))
        self.assertEqual(respuesta["categories"], [])
        self.assertEqual(respuesta["not_available"], [_("Voces")])
        nota = respuesta["not_available_note"]
        self.assertIn(_("Voces"), nota)
        self.assertIn(_("Preferences"), nota)

    def test_p4_changeable_coincide_con_lo_que_settings_set_rechaza(self):
        filas = {f["key"]: f
                 for g in _listar({}, _contexto(self.config))["categories"]
                 for f in g["settings"]}
        for entrada in cat.AJUSTES:
            clave = f"{entrada.seccion}.{entrada.clave}"
            config = {}
            with self.subTest(clave=clave):
                try:
                    ajustes_mcp.cambiar(
                        {"key": clave, "value": _valor_valido(entrada)},
                        _contexto(config, aplicador=Aplicador(config)))
                except ValueError:
                    rechazado = True
                else:
                    rechazado = False
                self.assertEqual(
                    filas[clave].get("changeable", True) is False, rechazado)


class TestCambiar(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.config = {"tamanio_fuente_chat": 16}
        self.aplicador = Aplicador(self.config)
        self.avisos = []
        self.contexto = _contexto(
            self.config, aplicador=self.aplicador, avisos=self.avisos)

    def _cambiar(self, clave, valor, cliente=None):
        contexto = self.contexto
        if cliente is not None:
            contexto = {**contexto, "client": cliente}
        return ajustes_mcp.cambiar(
            {"key": clave, "value": valor}, contexto)

    def test_p2_cambia_un_ajuste_valido(self):
        partes = self._cambiar("ui.tamanio_fuente_chat", "18")
        self.assertEqual(self.aplicador.llamadas, [
            ("ui", "tamanio_fuente_chat", "18")])
        self.assertEqual(self.config["tamanio_fuente_chat"], 18)
        self.assertIsInstance(partes, list)

    def test_p2_rechaza_fuera_de_rango_diciendo_que_se_acepta(self):
        with self.assertRaises(ValueError) as contexto:
            self._cambiar("ui.tamanio_fuente_chat", "30")
        self.assertIn("8", str(contexto.exception))
        self.assertIn("24", str(contexto.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p2_rechaza_un_booleano_que_no_es_true_ni_false(self):
        with self.assertRaises(ValueError) as contexto:
            self._cambiar("ui.mostrar_metadatos", "quizas")
        self.assertIn("true or false", str(contexto.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p2_rechaza_un_valor_que_no_esta_entre_los_permitidos(self):
        with self.assertRaises(ValueError) as contexto:
            self._cambiar("musica.repetir", "siempre")
        for valor in _entrada("musica.repetir").opciones:
            self.assertIn(valor, str(contexto.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p2_rechaza_una_clave_que_no_existe(self):
        with self.assertRaises(ValueError):
            self._cambiar("ui.no_existe", "1")

    def test_el_texto_libre_se_rechaza_porque_se_cambia_en_preferencias(self):
        with self.assertRaises(ValueError) as contexto:
            self._cambiar("ui.idioma", "en")
        self.assertIn("Preferences", str(contexto.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p4_las_dos_casillas_de_aplicaciones_de_ia_se_rechazan(self):
        for clave in ("mcp.activo", "mcp.solo_mirar"):
            with self.subTest(clave=clave):
                with self.assertRaises(ValueError) as contexto:
                    self._cambiar(clave, "false")
                self.assertIn("Preferences", str(contexto.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p4_la_categoria_entera_se_rechaza_aunque_la_clave_sea_nueva(self):
        nueva = cat.Ajuste(
            "mcp", "futuro", "mcp_futuro", bool,
            rotulo="Algo", categoria=categorias_preferencias.APLICACIONES_DE_IA)
        with mock.patch.object(ajustes_mcp.catalogo_ajustes, "AJUSTES",
                               cat.AJUSTES + (nueva,)):
            with self.assertRaises(ValueError) as contexto:
                self._cambiar("mcp.futuro", "true")
        self.assertIn("Preferences", str(contexto.exception))

    def test_p4_el_consentimiento_y_las_credenciales_se_rechazan(self):
        nuevas = (
            cat.Ajuste("ia", "privacidad_aceptada", "privacidad_aceptada",
                       bool, rotulo="Privacidad",
                       categoria=categorias_preferencias.INTELIGENCIA_ARTIFICIAL),
            cat.Ajuste("x", "clave_api", "clave_api", str,
                       rotulo="Clave", categoria=categorias_preferencias.GENERAL),
        )
        for entrada in nuevas:
            with self.subTest(clave=f"{entrada.seccion}.{entrada.clave}"):
                with mock.patch.object(ajustes_mcp.catalogo_ajustes, "AJUSTES",
                                       cat.AJUSTES + (entrada,)):
                    with self.assertRaises(ValueError) as contexto:
                        self._cambiar(
                            f"{entrada.seccion}.{entrada.clave}", "x")
                self.assertIn("Preferences", str(contexto.exception))

    def test_p5_con_preferencias_abierto_se_rechaza(self):
        contexto = _contexto(self.config, aplicador=self.aplicador,
                             abiertas=True)
        with self.assertRaises(ValueError) as error:
            ajustes_mcp.cambiar(
                {"key": "ui.tamanio_fuente_chat", "value": "18"}, contexto)
        self.assertIn("Preferences is open", str(error.exception))
        self.assertEqual([], self.aplicador.llamadas)

    def test_p7_trae_el_anterior_para_volverlo_a_poner(self):
        partes = self._cambiar("ui.tamanio_fuente_chat", "18")
        texto = partes[0]["text"]
        self.assertIn("16", texto)
        self.assertIn(
            '{"key": "ui.tamanio_fuente_chat", "value": "16"}', texto)
        self.assertNotIn("restart", texto.lower())

    def test_p7_avisa_cuando_el_ajuste_se_aplica_al_reiniciar(self):
        self.config["registro_detallado"] = True
        partes = self._cambiar("diagnostico.registro_detallado", "false")
        self.assertIn("restart", partes[0]["text"].lower())

    def test_p7_avisa_el_puerto_si_el_panel_esta_activo(self):
        self.config.update(overlay_puerto=8730, overlay_activo=True)
        partes = self._cambiar("overlay.puerto", "9000")
        self.assertIn("chat panel", partes[0]["text"].lower())

    def test_p7_no_avisa_el_puerto_si_el_panel_esta_apagado(self):
        self.config.update(overlay_puerto=8730, overlay_activo=False)
        partes = self._cambiar("overlay.puerto", "9000")
        self.assertNotIn("chat panel", partes[0]["text"].lower())

    def test_p8_el_usuario_oye_el_cambio_con_el_rotulo_y_la_categoria(self):
        self._cambiar("ui.tamanio_fuente_chat", "18")
        self.assertEqual(self.avisos, [
            "Una aplicación de IA cambió Tamaño de letra del chat, en "
            "Interfaz, a 18."])

    def test_el_aviso_empieza_con_el_nombre_del_cliente(self):
        self._cambiar("ui.tamanio_fuente_chat", "18",
                      cliente="claude-code")
        self.assertEqual(self.avisos, [
            "Claude Code cambió Tamaño de letra del chat, en "
            "Interfaz, a 18."])

    def test_p8_una_casilla_se_dice_con_si_o_no(self):
        self.config["mostrar_metadatos"] = True
        self._cambiar("ui.mostrar_metadatos", "false")
        self.assertEqual(self.avisos, [
            "Una aplicación de IA cambió Mostrar pestaña de información del "
            "vídeo, en Interfaz, a no."])

    def test_si_el_valor_ya_era_ese_no_aplica_ni_avisa(self):
        partes = self._cambiar("ui.tamanio_fuente_chat", "16")
        self.assertEqual([], self.aplicador.llamadas)
        self.assertEqual([], self.avisos)
        self.assertIn("already", partes[0]["text"])


class TestAplicador(unittest.TestCase):
    """El aplicador real escribe el ini, actualiza la memoria y aplica."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.datos = Path(self._tmp.name)
        (self.datos / "config.ini").write_text(
            "[ui]\ntamanio_fuente_chat = 16\n", encoding="utf-8")
        self._redirigir = redirigir_rutas(self.datos)
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_p3_escribe_el_ini_actualiza_la_memoria_y_aplica_en_caliente(self):
        frame = SimpleNamespace(_config={"tamanio_fuente_chat": 16})
        with mock.patch.object(
                gui_aplicar_preferencias, "aplicar_cambios") as aplicar:
            anterior = gui_aplicar_preferencias.aplicar_ajuste(
                frame, _entrada("ui.tamanio_fuente_chat"), "18")
        self.assertEqual(anterior, 16)
        self.assertEqual(frame._config["tamanio_fuente_chat"], 18)
        self.assertIn("tamanio_fuente_chat = 18",
                      (self.datos / "config.ini").read_text(encoding="utf-8"))
        aplicar.assert_called_once_with(frame)


class TestSoloMirar(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.config = {"tamanio_fuente_chat": 16}

    def _atender(self, pedido, solo):
        return modulo_atender.atender(
            pedido, _contexto(self.config, aplicador=Aplicador(self.config)),
            solo_mirar=lambda: solo)

    def test_p6_con_solo_mirar_settings_set_se_rechaza(self):
        respuesta = self._atender(
            {"tool": "settings_set",
             "arguments": {"key": "ui.tamanio_fuente_chat", "value": "18"}},
            solo=True)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], modulo_atender.SOLO_MIRAR)

    def test_p6_con_solo_mirar_settings_list_anda(self):
        respuesta = self._atender(
            {"tool": "settings_list", "arguments": {}}, solo=True)
        self.assertIs(respuesta["ok"], True)


def _(texto):
    return idioma._(texto)


if __name__ == "__main__":
    unittest.main()
