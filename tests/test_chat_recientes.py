# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de LecturaRecientes, sin ventanas salvo la clase real.

`TestLecturaRecientes` usa lista y globales falsos y no abre nada: se corre
acá. `TestRegistroRealRecientes` registra de verdad en Windows con una
ventana oculta.
"""

import unittest
from unittest import mock

import wx

from tests.pseudo_prueba import con_pseudo
from guyrapu.core.atajos import ATAJOS_FIJOS_DEFAULTS
from guyrapu.core.config import APP_NAME
from guyrapu.core.idioma import _
from guyrapu.ui import (
    atajos_globales, chat_acciones, chat_recientes, chat_vacio, gui,
    grupo_de_atajos)
from guyrapu.ui.atajos_globales import AtajosGlobales, combinacion_ctrl_mayus
from guyrapu.ui.gui_menu import FILTROS
from guyrapu.voice.cola_tts import ColaTTS
from tests.ventanas_prueba import app_de_prueba


class _ListaFalsa:
    def __init__(self, filas):
        self._filas = list(filas)

    def GetCount(self):
        return len(self._filas)

    def GetString(self, i):
        return self._filas[i]


class _GlobalesFalsos:
    def __init__(self, *args, **kwargs):
        self.activaciones = []
        self.desactivaciones = 0
        self.fallidos = []
        self._activos = False

    @property
    def activos(self):
        return self._activos

    def activar(self, textos):
        self.activaciones.append(dict(textos))
        self._activos = True
        return list(self.fallidos)

    def desactivar(self):
        self.desactivaciones += 1
        self._activos = False


class _VentanaGlobales:
    """Doble de ventana que anota los registros y guarda los manejadores."""

    def __init__(self):
        self.registrados = {}
        self.manejadores = {}

    def RegisterHotKey(self, ident, mods, vk):
        self.registrados[ident] = (mods, vk)
        return True

    def UnregisterHotKey(self, ident):
        self.registrados.pop(ident, None)
        return True

    def Bind(self, _evento, manejador, id=-1):
        self.manejadores[id] = manejador

    def Unbind(self, _evento, id=-1):
        self.manejadores.pop(id, None)


class _ChatFalso:
    def __init__(self):
        self.filtro = None
        self.reconstrucciones = 0

    def reconstruir(self):
        self.reconstrucciones += 1


class _ItemFalso:
    def __init__(self):
        self.marcado = False

    def Check(self, valor):
        self.marcado = valor


def _recientes(config, filas=(), cola=None, acciones=None):
    with mock.patch.object(atajos_globales, "AtajosGlobales",
                           _GlobalesFalsos):
        lector = chat_recientes.LecturaRecientes(
            mock.Mock(), _ListaFalsa(filas), dict(config), cola, acciones)
    return lector


def _textos_globales():
    return {accion: ATAJOS_FIJOS_DEFAULTS[accion]
            for accion in chat_recientes.ORDEN_GLOBALES}


class TestLecturaRecientes(unittest.TestCase):

    def test_leer_anuncia_la_fila_correcta(self):
        lector = _recientes({}, ["primero", "segundo", "último"])
        with mock.patch.object(gui, "anunciar") as anunciar:
            lector.leer(1)
        anunciar.assert_called_once_with("último", a_la_vista=False)

    def test_leer_con_menos_filas_avisa_cuantas_hay(self):
        lector = _recientes({}, ["solo uno"])
        with mock.patch.object(gui, "anunciar") as anunciar:
            lector.leer(5)
        anunciar.assert_called_once_with("El chat tiene 1 mensaje.", a_la_vista=False)

    def test_leer_sin_mensajes_avisa_que_no_hay(self):
        lector = _recientes({})
        with mock.patch.object(gui, "anunciar") as anunciar:
            lector.leer(1)
        anunciar.assert_called_once_with("Todavía no hay mensajes en el chat.", a_la_vista=False)

    def test_la_linea_de_vacio_no_cuenta_como_mensaje(self):
        for texto in (_(chat_vacio.VACIO_CHAT),
                      _(chat_vacio.VACIO_CHAT_CONECTADO)):
            with self.subTest(texto=texto):
                lector = _recientes({}, [texto])
                with mock.patch.object(gui, "anunciar") as anunciar:
                    lector.leer(1)
                    lector.leer(2)
                self.assertEqual(
                    [llamada.args[0] for llamada in anunciar.call_args_list],
                    ["Todavía no hay mensajes en el chat."] * 2)

    def test_con_voz_adelanta_en_la_cola_y_no_anuncia(self):
        cola = ColaTTS()
        cola.put({"texto_tts": "en espera", "autor": "otro"})
        lector = _recientes({"lectura_recientes": "voz"},
                            ["primero", "segundo", "último"], cola)
        with mock.patch.object(gui, "anunciar") as anunciar:
            lector.leer(1)
        anunciar.assert_not_called()
        self.assertEqual(cola.get(),
                         {"texto_tts": "último", "autor": ""})
        self.assertEqual(cola.get()["texto_tts"], "en espera")

    def test_con_lector_anuncia_y_no_toca_la_cola(self):
        cola = mock.Mock()
        lector = _recientes({"lectura_recientes": "lector"},
                            ["primero", "último"], cola)
        with mock.patch.object(gui, "anunciar") as anunciar:
            lector.leer(1)
        anunciar.assert_called_once_with("último", a_la_vista=False)
        cola.adelantar.assert_not_called()

    def test_con_voz_sin_cola_anuncia(self):
        lector = _recientes({"lectura_recientes": "voz"},
                            ["primero", "último"])
        with mock.patch.object(gui, "anunciar") as anunciar:
            lector.leer(1)
        anunciar.assert_called_once_with("último", a_la_vista=False)

    def test_aplicar_con_preferencia_encendida_activa_y_anuncia(self):
        lector = _recientes({"lectura_atajos_globales": True})
        with mock.patch.object(grupo_de_atajos, "anunciar") as anunciar:
            lector.aplicar_preferencias()
        self.assertEqual(lector._globales.activaciones, [_textos_globales()])
        anunciar.assert_called_once_with(chat_recientes.TEXTO_ACTIVOS)

    def test_aplicar_con_preferencia_apagada_suelta_y_anuncia(self):
        lector = _recientes({"lectura_atajos_globales": True})
        lector._globales._activos = True
        lector.config["lectura_atajos_globales"] = False
        with mock.patch.object(grupo_de_atajos, "anunciar") as anunciar:
            lector.aplicar_preferencias()
        anunciar.assert_called_once_with(
            _(chat_recientes.TEXTO_SOLO).format(app=APP_NAME))

    def test_aplicar_no_repite_si_ya_esta_activo(self):
        lector = _recientes({"lectura_atajos_globales": True})
        lector._globales._activos = True
        lector._globales_atajos = lector._textos()
        with mock.patch.object(grupo_de_atajos, "anunciar") as anunciar:
            lector.aplicar_preferencias()
        self.assertEqual(lector._globales.activaciones, [])
        anunciar.assert_not_called()

    def test_fallo_al_activar_anuncia_con_sonido(self):
        lector = _recientes({"lectura_atajos_globales": True})
        lector._globales.fallidos = ["Ctrl+Mayús+1"]
        with mock.patch.object(grupo_de_atajos, "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos._snd,
                                  "reproducir") as sonar:
            lector.aplicar_preferencias()
        anunciar.assert_called_once()
        self.assertIn("Ctrl+Mayús+1", anunciar.call_args.args[0])
        sonar.assert_called_once_with("atajos_ocupados")

    def test_cerrar_suelta_y_nunca_lanza(self):
        lector = _recientes({})
        lector.cerrar()
        self.assertEqual(lector._globales.desactivaciones, 1)
        with mock.patch.object(lector._globales, "desactivar",
                               side_effect=Exception("caído")):
            lector.cerrar()

    def test_no_lee_atributos_privados_ajenos(self):
        import ast
        from pathlib import Path
        arbol = ast.parse((Path(chat_recientes.__file__)).read_text(
            encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, ast.ClassDef) or nodo.name != "LecturaRecientes":
                continue
            for sub in ast.walk(nodo):
                if (isinstance(sub, ast.Attribute)
                        and isinstance(sub.value, ast.Name)
                        and sub.value.id in ("ventana", "lista")
                        and sub.attr.startswith("_")):
                    self.fail(f"lee privado ajeno: {sub.value.id}.{sub.attr}")


class TestPasoFiltro(unittest.TestCase):

    def test_siguiente_y_anterior(self):
        self.assertEqual(chat_acciones.paso_filtro(1, 1, 5), 2)
        self.assertEqual(chat_acciones.paso_filtro(1, -1, 5), 0)

    def test_da_la_vuelta_en_los_dos_extremos(self):
        self.assertEqual(chat_acciones.paso_filtro(4, 1, 5), 0)
        self.assertEqual(chat_acciones.paso_filtro(0, -1, 5), 4)

    def test_dar_una_vuelta_completa_vuelve_al_mismo(self):
        for indice in range(5):
            with self.subTest(indice=indice):
                self.assertEqual(chat_acciones.paso_filtro(indice, 5, 5),
                                 indice)
                self.assertEqual(chat_acciones.paso_filtro(indice, -5, 5),
                                 indice)


class TestAtajosDelFiltro(unittest.TestCase):

    def _acciones(self):
        chat = _ChatFalso()
        acciones = chat_acciones.AccionesChat(
            _ListaFalsa(["mensaje"] * 7), chat, None, {}, lambda: None, None)
        acciones.fi_items = [_ItemFalso() for _ in FILTROS]
        return acciones, chat

    @staticmethod
    def _traducir(texto):
        mods = wx.MOD_CONTROL | wx.MOD_SHIFT
        return [(mods, 0xDB if texto.endswith("sc0c") else 0xDD)]

    def _manejador(self, ventana, accion):
        ident = (chat_recientes.BASE_IDS
                 + chat_recientes.ORDEN_GLOBALES.index(accion))
        return ventana.manejadores[ident]

    def test_el_atajo_siguiente_cambia_marca_guarda_y_anuncia(self):
        acciones, chat = self._acciones()
        ventana = _VentanaGlobales()
        config = {"lectura_atajos_globales": True}
        with mock.patch.object(atajos_globales, "combinacion_ctrl_mayus",
                               side_effect=self._traducir), \
                mock.patch.object(chat_acciones, "guardar_opcion") as guardar, \
                mock.patch.object(chat_acciones, "anunciar") as anunciar, \
                mock.patch.object(grupo_de_atajos.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            lector = chat_recientes.LecturaRecientes(
                ventana, _ListaFalsa([]), config, None, acciones)
            lector.activar_arranque()
            self._manejador(ventana, "chat_filtro_siguiente")(mock.Mock())
        self.assertEqual(chat.filtro, FILTROS[1][1])
        self.assertEqual(chat.reconstrucciones, 1)
        self.assertTrue(acciones.fi_items[1].marcado)
        self.assertEqual(guardar.call_args.args[1:],
                         ("ui", "filtro_activo", "texto"))
        anunciar.assert_called_once_with("Filtro: Solo texto. 7 mensajes")

    def test_el_atajo_anterior_da_la_vuelta_en_el_primero(self):
        acciones, chat = self._acciones()
        ventana = _VentanaGlobales()
        with mock.patch.object(atajos_globales, "combinacion_ctrl_mayus",
                               side_effect=self._traducir), \
                mock.patch.object(chat_acciones, "guardar_opcion"), \
                mock.patch.object(chat_acciones, "anunciar"), \
                mock.patch.object(grupo_de_atajos.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            lector = chat_recientes.LecturaRecientes(
                ventana, _ListaFalsa([]),
                {"lectura_atajos_globales": True}, None, acciones)
            lector.activar_arranque()
            self._manejador(ventana, "chat_filtro_anterior")(mock.Mock())
        self.assertEqual(chat.filtro, FILTROS[-1][1])

    def test_con_la_casilla_apagada_no_registra_los_del_filtro(self):
        ventana = _VentanaGlobales()
        chat_recientes.LecturaRecientes(
            ventana, _ListaFalsa([]), {}, None)
        self.assertEqual(ventana.registrados, {})


class TestPseudoTextos(unittest.TestCase):
    """Bajo pseudotraducción, cada frase al usuario sale marcada."""

    def test_avisos_de_atajos_salen_marcados(self):
        with con_pseudo():
            encendido = _recientes({"lectura_atajos_globales": True})
            with mock.patch.object(grupo_de_atajos,
                                   "anunciar") as anunciar_on:
                encendido.aplicar_preferencias()
            apagado = _recientes({"lectura_atajos_globales": True})
            apagado._globales._activos = True
            apagado.config["lectura_atajos_globales"] = False
            with mock.patch.object(grupo_de_atajos,
                                   "anunciar") as anunciar_off:
                apagado.aplicar_preferencias()
            marcados = [_(chat_recientes.TEXTO_ACTIVOS),
                        _(chat_recientes.TEXTO_SOLO).format(app=APP_NAME)]
        for llamar in (anunciar_on, anunciar_off):
            llamar.assert_called_once()
            self.assertTrue(llamar.call_args.args[0].startswith("[¡"),
                            llamar.call_args.args[0])
        self.assertIn(APP_NAME, anunciar_off.call_args.args[0])
        for texto in marcados:
            with self.subTest(texto=texto):
                self.assertTrue(texto.startswith("[¡"), texto)


class TestRegistroRealRecientes(unittest.TestCase):
    """Registra de verdad los diez fijos y los suelta. Abre ventanas."""

    def setUp(self):
        import wx
        from tests.ventanas_prueba import destruir
        self.app = app_de_prueba()
        self.frame = wx.Frame(None)
        self.addCleanup(destruir, self.frame)
        self.otro = wx.Frame(None)
        self.addCleanup(destruir, self.otro)

    def test_registra_y_suelta_de_verdad(self):
        import wx
        acciones = {accion: (lambda: None)
                    for accion in chat_recientes.ORDEN}
        textos = {accion: ATAJOS_FIJOS_DEFAULTS[accion]
                  for accion in chat_recientes.ORDEN}
        globales = AtajosGlobales(
            self.frame, acciones, orden=chat_recientes.ORDEN,
            base_ids=chat_recientes.BASE_IDS, traducir=combinacion_ctrl_mayus)
        self.addCleanup(globales.desactivar)
        fallidos = globales.activar(textos)
        if fallidos:
            self.skipTest("combinaciones tomadas por otro programa: "
                          + ", ".join(fallidos))
        self.assertTrue(globales.activos)
        for indice, accion in enumerate(chat_recientes.ORDEN):
            mods, vk = combinacion_ctrl_mayus(textos[accion])
            self.assertFalse(self.otro.RegisterHotKey(
                chat_recientes.BASE_IDS + indice, mods, vk))
        globales.desactivar()
        self.assertFalse(globales.activos)
        for indice, accion in enumerate(chat_recientes.ORDEN):
            mods, vk = combinacion_ctrl_mayus(textos[accion])
            self.assertTrue(self.otro.RegisterHotKey(
                chat_recientes.BASE_IDS + indice, mods, vk))
            self.otro.UnregisterHotKey(chat_recientes.BASE_IDS + indice)


if __name__ == "__main__":
    unittest.main()
