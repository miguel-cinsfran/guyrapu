# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana Escena sin conectar con OBS."""

import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from threading import Thread as HiloReal
from unittest import mock

import wx

from guyrapu.core.idioma import _
from guyrapu.obs import (
    catalogo_disenos, disenos_escena, disenos_fabrica, disenos_guardados,
    disposiciones_propias, fuentes_obs, obs_capas, obs_cliente,
    obs_disposicion, orden_unica, tipos_fuente)
from guyrapu.obs.obs_escena import FilaFuente
from guyrapu.ui import cuadro_edicion
from guyrapu.ui import escena_acciones_fuente
from guyrapu.ui import escena_agregar_fuente
from guyrapu.ui import escena_disenos
from guyrapu.ui import escena_edicion_fuente
from guyrapu.ui import escena_menu_fuente
from guyrapu.ui import escena_captura_ventana
from guyrapu.ui import escena_pagina_audio
from guyrapu.ui import escena_pagina_escena
from guyrapu.ui import escena_pagina_fuentes
from guyrapu.ui import escena_version_vertical
from guyrapu.ui import escena_propiedades
from guyrapu.ui import escena_tamano
from guyrapu.ui import formulario
from guyrapu.ui import gui_grabaciones
from guyrapu.ui import obs_ventana
from guyrapu.ui import gui_microfono
from guyrapu.ui import lista_acciones
from guyrapu.ui import mover_con_flechas
from guyrapu.ui import obs_pagina_perfiles
from guyrapu.ui import operaciones_obs
from guyrapu.ui import tema
from guyrapu.ui.skin import vacio
from tests.rutas_temporales import redirigir_rutas
from tests.test_gui_transmision import (
    Evento, EventoTecla, GestorFalso, HiloInmediato)
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

TEXTO_VACIO_FUENTES = (
    "No hay fuentes en esta escena. Aquí aparecen las fuentes de la escena "
    "elegida en OBS. Usa Agregar fuente… para agregar una.")


def _items_del_menu(menu):
    for item in menu.GetMenuItems():
        submenu = item.GetSubMenu()
        if submenu is not None:
            yield from _items_del_menu(submenu)
        elif item.GetItemLabelText():
            yield item


class PrincipalFalsa:

    def __init__(self, preferido="Mic/Aux"):
        self._config = {"obs_microfono": preferido}


class GestorConexion(GestorFalso):

    def __init__(self, conectado=False):
        super().__init__()
        self._conectado = conectado
        self.veces_conectar = 0

    @property
    def conectado(self):
        return self._conectado

    def conectar(self):
        self.veces_conectar += 1
        self._conectado = True

    def escenas(self):
        if not self._conectado:
            raise RuntimeError("not connected")
        return super().escenas()


class GestorConCapas(GestorFalso):

    def __init__(self):
        super().__init__()
        self.orden = ["Cámara", "Chat en el vídeo", "Juego"]
        self.escenas_por_nombre = {
            "Principal": self.orden,
            "Juego": ["Captura"],
        }
        self.peticiones = []
        self.fallo_peticion = None

    def escenas(self):
        return tuple(self.escenas_por_nombre)

    def escena_al_aire(self):
        return self.escena_resultante

    def poner_escena_al_aire(self, escena, parada=None):
        self.llamadas.append(("poner_escena_al_aire", escena))
        self.escena_resultante = escena
        return escena

    def fuentes(self, escena):
        return tuple(self.escenas_por_nombre.get(escena, ()))

    def usar_ventana(self, escena, valor, parada=None, nombre=""):
        self.llamadas.append(("usar_ventana", escena, valor))
        return "Ahora se captura Champions, de juego.exe."

    def elementos(self, escena, parada=None):
        return [{"sceneItemId": indice + 1, "sourceName": nombre,
                 "sceneItemIndex": indice, "sceneItemEnabled": True,
                 "sceneItemTransform": {
                     "positionX": 32, "positionY": 18, "alignment": 5,
                     "scaleX": 1, "scaleY": 1}}
                for indice, nombre in enumerate(self.fuentes(escena))]

    def _pedir(self, tipo, datos=None, parada=None):
        if self.fallo_peticion is not None:
            raise self.fallo_peticion
        datos = datos or {}
        self.peticiones.append((tipo, dict(datos)))
        if tipo == "CreateScene":
            self.escenas_por_nombre.setdefault(datos["sceneName"], [])
            return {}
        if tipo == "SetSceneName":
            return self._pedir_set_scene_name(datos)
        if tipo == "RemoveScene":
            return self._pedir_remove_scene(datos)
        if tipo == "GetSceneItemList":
            return {"sceneItems": self.elementos(datos["sceneName"], parada)}
        if tipo == "GetInputList":
            return {"inputs": [{"inputName": "Chat en el vídeo",
                                "inputKind": "browser_source"}]}
        if tipo == "DuplicateSceneItem":
            return self._pedir_duplicate(datos)
        return {}

    def _pedir_set_scene_name(self, datos):
        antes = datos["sceneName"]
        nombre = datos["newSceneName"]
        self.escenas_por_nombre[nombre] = self.escenas_por_nombre.pop(antes)
        if self.escena_resultante == antes:
            self.escena_resultante = nombre
        return {}

    def _pedir_remove_scene(self, datos):
        nombre = datos["sceneName"]
        self.escenas_por_nombre.pop(nombre, None)
        if self.escena_resultante == nombre and self.escenas_por_nombre:
            self.escena_resultante = next(iter(self.escenas_por_nombre))
        return {}

    def _pedir_duplicate(self, datos):
        origen = self.escenas_por_nombre.get(datos["sceneName"], [])
        destino = self.escenas_por_nombre.setdefault(
            datos["destinationSceneName"], [])
        indice = datos["sceneItemId"] - 1
        if not 0 <= indice < len(origen):
            return {}
        destino.append(origen[indice])
        return {"sceneItemId": len(destino)}

    def redimensionar(self, escena, ancho, alto, *, fuente=""):
        super().redimensionar(escena, ancho, alto, fuente=fuente)
        self.snap_nuevo = replace(self.snap, ancho=ancho, alto=alto)
        self.snap = self.snap_nuevo

    def mover_capa(self, escena, movimiento, parada=None, *, fuente=""):
        self._llamar("mover_capa", (escena, movimiento), {"fuente": fuente})
        total = len(self.orden)
        elementos = [
            {"sceneItemId": indice, "sourceName": nombre,
             "sceneItemIndex": total - 1 - indice}
            for indice, nombre in enumerate(self.orden)]
        movio = obs_capas.mover(
            lambda *args: None, elementos, escena, fuente, movimiento, parada)
        frase = obs_capas.frase_de_movimiento(
            elementos, fuente, movimiento, movio)
        if movio:
            indice = self.orden.index(fuente)
            destino = obs_capas.indice_destino(
                elementos, fuente, movimiento)
            self.orden.pop(indice)
            self.orden.insert(total - 1 - destino, fuente)
        return movio, frase


class GestorReconecta(GestorConCapas):

    def __init__(self):
        super().__init__()
        self._conectado = False
        self.intentos = 0

    @property
    def conectado(self):
        return self._conectado

    def conectar(self):
        self.intentos += 1
        if self.intentos == 1:
            raise obs_cliente.ObsError("OBS no está disponible")
        self._conectado = True


def _asegurar_obs(probar_conexion, al_anunciar=None, parada=None):
    return probar_conexion()


class TestVentanaObs(unittest.TestCase):

    # Las pruebas de solo lectura comparten una ventana armada una sola vez.
    COMPARTIDAS = frozenset({
        "test_titulo_y_pestanas",
        "test_eliminar_pregunta_con_eliminar_y_cancelar",
        "test_cada_accion_de_la_lista_llama_a_su_metodo",
        "test_las_teclas_de_la_lista_dan_sus_acciones",
        "test_el_menu_de_la_fuente_tiene_sus_acciones_en_orden",
        "test_el_menu_muestra_el_fondo_de_la_camara",
        "test_el_menu_de_otra_fuente_no_muestra_el_fondo",
        "test_el_submenu_ordenar_no_repite_letras_de_acceso",
        "test_capturar_ventana_sin_ventana_elegida_dice_lo_de_siempre",
        "test_el_cuadro_capturar_ventana_abre_con_la_capturada_elegida",
        "test_escape_cancela_el_cuadro_de_ventana",
        "test_el_cuadro_de_pantalla_vacio_avisa_y_deja_habilitado_aceptar",
        "test_el_cuadro_de_juego_oculta_la_ventana_y_enfoca_el_modo",
        "test_el_cuadro_de_juego_sin_ventanas_deja_habilitado_aceptar",
        "test_el_cuadro_de_texto_abre_con_72_y_su_rango",
        "test_el_cuadro_de_archivo_avisa_si_no_existe_y_no_cierra",
        "test_el_cuadro_de_pagina_tiene_su_campo_y_orden_de_tab",
        "test_el_cuadro_de_pagina_devuelve_la_direccion",
        "test_el_cuadro_de_pagina_avisa_si_no_es_enlace_ni_archivo",
        "test_nombres_accesibles",
        "test_orden_de_tab_de_cada_pestana",
        "test_cuadro_tamano_abre_con_el_comun_actual",
        "test_cuadro_tamano_personalizado_abre_con_el_porcentaje_actual",
        "test_elegir_personalizado_muestra_ancho",
        "test_desmarcar_mantener_proporcion_muestra_alto",
        "test_elegir_la_mitad_del_video_devuelve_su_porcentaje",
        "test_aceptar_en_el_cuadro_devuelve_los_porcentajes",
        "test_aceptar_con_un_lugar_devuelve_el_anclaje",
        "test_cancelar_en_el_cuadro_no_devuelve_tamano",
        "test_escape_cierra_el_cuadro_sin_tamano",
        "test_eliminar_pregunta_con_cancelar_por_defecto",
        "test_cada_accion_del_menu_de_transformar_llama_a_la_suya",
        "test_el_menu_muestra_los_atajos_de_cada_accion",
        "test_el_submenu_transformar_tiene_tres_separadores",
        "test_el_submenu_transformar_no_repite_letras_de_acceso",
        "test_el_pie_solo_tiene_cerrar",
        "test_diseno_de_las_listas_de_escena_y_fuentes",
        "test_botones_de_escena_y_fuentes_en_una_fila",
    })

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        carpeta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(carpeta.cleanup)
        parche_rutas = redirigir_rutas(Path(carpeta.name))
        parche_rutas.__enter__()
        cls.addClassCleanup(parche_rutas.__exit__, None, None, None)
        cls.anuncios = []
        cls.categorias = []
        cls.sonar = mock.Mock()

        def anunciar(texto, categoria=""):
            cls.anuncios.append(texto)
            cls.categorias.append(categoria)

        def avisar(texto, sonido=None, *, error=False):
            anunciar(texto)
            if sonido:
                cls.sonar.reproducir(sonido)

        cls.asegurar = mock.Mock(side_effect=_asegurar_obs)
        parches = [
            mock.patch.object(threading, "Thread", HiloInmediato),
            # Con hilos inmediatos el servidor real no vuelve de serve_forever.
            mock.patch.object(escena_pagina_fuentes.chat_en_video.overlay_servidor,
                              "esta_encendido", return_value=True),
            mock.patch.object(obs_ventana.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(obs_ventana.obs_lanzador, "asegurar_obs",
                              cls.asegurar),
            mock.patch.object(obs_ventana, "anunciar", anunciar),
            mock.patch.object(escena_pagina_escena, "anunciar", anunciar),
            mock.patch.object(escena_pagina_fuentes, "anunciar", anunciar),
            mock.patch.object(escena_agregar_fuente, "anunciar", anunciar),
            mock.patch.object(escena_acciones_fuente, "anunciar", anunciar),
            mock.patch.object(escena_edicion_fuente, "anunciar", anunciar),
            mock.patch.object(lista_acciones, "anunciar", anunciar),
            mock.patch.object(cuadro_edicion, "anunciar", anunciar),
            mock.patch.object(gui_microfono, "anunciar", anunciar),
            mock.patch.object(mover_con_flechas, "anunciar", anunciar),
            mock.patch.object(operaciones_obs, "anunciar", anunciar),
            mock.patch.object(operaciones_obs, "avisar", avisar),
            mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                              return_value=[]),
            mock.patch.object(gui_microfono, "abrir_microfono_obs"),
        ]
        for parche in parches:
            parche.start()
            cls.addClassCleanup(parche.stop)
        cls.principal = PrincipalFalsa()
        cls.gestor = GestorConCapas()
        cls.dialogo = obs_ventana.VentanaObs(
            None, cls.principal, gestor=cls.gestor)
        cls.anuncios.clear()
        cls.categorias.clear()
        cls.asegurar.reset_mock()

    @classmethod
    def tearDownClass(cls):
        destruir(cls.dialogo)
        del cls.dialogo
        del cls.gestor
        del cls.principal
        del cls.asegurar
        del cls.sonar
        del cls.categorias
        del cls.anuncios
        del cls.app

    def setUp(self):
        if self._testMethodName in self.COMPARTIDAS:
            self.principal = type(self).principal
            self.gestor = type(self).gestor
            self.anuncios = type(self).anuncios
            self.categorias = type(self).categorias
            self.sonar = type(self).sonar
            self.asegurar = type(self).asegurar
            self.dialogo = type(self).dialogo
            self.anuncios.clear()
            self.categorias.clear()
            self.asegurar.reset_mock()
            return
        self.app = app_de_prueba()
        self._aislar_rutas()
        self.anuncios = []
        self.categorias = []

        self.sonar = mock.Mock()

        def anunciar(texto, categoria=""):
            self.anuncios.append(texto)
            self.categorias.append(categoria)

        def avisar(texto, sonido=None, *, error=False):
            anunciar(texto)
            if sonido:
                self.sonar.reproducir(sonido)

        self.asegurar = mock.Mock(side_effect=_asegurar_obs)
        self.parches = [
            mock.patch.object(threading, "Thread", HiloInmediato),
            # Con hilos inmediatos el servidor real no vuelve de serve_forever.
            mock.patch.object(escena_pagina_fuentes.chat_en_video.overlay_servidor,
                              "esta_encendido", return_value=True),
            mock.patch.object(obs_ventana.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(obs_ventana.obs_lanzador, "asegurar_obs",
                              self.asegurar),
            mock.patch.object(obs_ventana, "anunciar", anunciar),
            mock.patch.object(escena_pagina_escena, "anunciar", anunciar),
            mock.patch.object(escena_pagina_fuentes, "anunciar", anunciar),
            mock.patch.object(escena_agregar_fuente, "anunciar", anunciar),
            mock.patch.object(escena_acciones_fuente, "anunciar", anunciar),
            mock.patch.object(escena_edicion_fuente, "anunciar", anunciar),
            mock.patch.object(lista_acciones, "anunciar", anunciar),
            mock.patch.object(cuadro_edicion, "anunciar", anunciar),
            mock.patch.object(gui_microfono, "anunciar", anunciar),
            mock.patch.object(mover_con_flechas, "anunciar", anunciar),
            mock.patch.object(operaciones_obs, "anunciar", anunciar),
            mock.patch.object(operaciones_obs, "avisar", avisar),
            mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                              return_value=[]),
            mock.patch.object(gui_microfono, "abrir_microfono_obs"),
        ]
        for parche in self.parches:
            parche.start()
        self.principal = PrincipalFalsa()
        self.gestor = GestorConCapas()
        self.dialogo = self._crear()
        self.anuncios.clear()
        self.categorias.clear()
        self.asegurar.reset_mock()

    def tearDown(self):
        if self._testMethodName in self.COMPARTIDAS:
            return
        for parche in reversed(self.parches):
            parche.stop()

    def _crear(self, gestor=None):
        dialogo = obs_ventana.VentanaObs(
            None, self.principal, gestor=self.gestor if gestor is None else gestor)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _pulsar(self, boton):
        boton.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))

    def _aislar_rutas(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        parche = redirigir_rutas(Path(carpeta.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _disposicion_de_foto(self):
        transformacion = {
            "positionX": 500, "positionY": 400, "alignment": 5,
            "rotation": 0, "scaleX": 1, "scaleY": 1,
            "boundsType": "OBS_BOUNDS_NONE", "boundsAlignment": 0,
            "boundsWidth": 0, "boundsHeight": 0, "cropLeft": 0,
            "cropRight": 0, "cropTop": 0, "cropBottom": 0}
        return {
            "escena": "Principal", "ancho": 1600, "alto": 900,
            "fuentes": [
                {"nombre": "Juego",
                 "foto": {"transformacion": transformacion, "completa": True,
                          "ancho": 400, "alto": 300, "visible": True,
                          "bloqueada": False, "capa": 0}},
                {"nombre": "Fantasma",
                 "foto": {"transformacion": transformacion, "completa": True,
                          "ancho": 400, "alto": 300, "visible": True,
                          "bloqueada": False, "capa": 0}}]}

    def _elegir(self, lista):
        lista.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHOICE.typeId, lista.GetId()))

    def _elegir_escena(self, pagina, nombre):
        indice = next(i for i, (escena, _cantidad)
                      in enumerate(pagina._escenas) if escena == nombre)
        pagina.lst_escenas.SetSelection(indice)
        pagina.lst_escenas.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_LISTBOX.typeId,
                            pagina.lst_escenas.GetId()))

    def _marcar(self, casilla, valor):
        casilla.SetValue(valor)
        casilla.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHECKBOX.typeId, casilla.GetId()))

    def _elegir_fuente(self, pagina, nombre):
        indice = next(i for i, fila in enumerate(pagina._filas)
                      if fila.nombre == nombre)
        pagina.lst_fuentes.SetSelection(indice)

    def _elegir_en_mas(self, pagina, etiqueta):
        elegido = False

        def falso_popup(menu, _posicion=None):
            nonlocal elegido
            for item in _items_del_menu(menu):
                if item.GetItemLabelText() == etiqueta:
                    elegido = True
                    item.GetMenu().ProcessEvent(
                        wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId()))

        with mock.patch.object(pagina.btn_mas, "PopupMenu", falso_popup):
            self._pulsar(pagina.btn_mas)
        self.assertTrue(elegido, etiqueta)

    def _abrir_menu_de_fuente(self, pagina, al_elegir=None, marcada=None):
        etiquetas = []

        def falso_popup(menu, _posicion=None):
            for item in _items_del_menu(menu):
                etiqueta = item.GetItemLabelText()
                etiquetas.append(etiqueta)
                if etiqueta == al_elegir:
                    evento = wx.CommandEvent(
                        wx.EVT_MENU.typeId, item.GetId())
                    if marcada is not None:
                        evento.SetInt(1 if marcada else 0)
                    item.GetMenu().ProcessEvent(evento)

        with mock.patch.object(pagina.lst_fuentes, "PopupMenu", falso_popup):
            pagina._mostrar_menu_fuente(pagina.lst_fuentes)
        return etiquetas

    def _menu_de_escena(self, pagina, al_elegir=None):
        etiquetas = []
        textos = []
        menu = pagina._lista._construir_menu()
        try:
            for item in _items_del_menu(menu):
                etiquetas.append(item.GetItemLabelText())
                textos.append(item.GetItemLabel())
                if item.GetItemLabelText() == al_elegir:
                    item.GetMenu().ProcessEvent(
                        wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId()))
        finally:
            menu.Destroy()
        return etiquetas, textos

    def _dialogo_de_nombre(self, valores, modulo=escena_pagina_escena):
        creados = []

        class PedirTexto:

            def __init__(self, padre, titulo, rotulo, inicial="", *,
                         accion, validar=None, nota=""):
                self.padre = padre
                self.titulo = titulo
                self.rotulo = rotulo
                self.inicial = inicial
                self.accion = accion
                self.validar = validar
                self.nota = nota
                self.intentos = []
                creados.append(self)

            def resolver(self):
                for valor in valores:
                    error = self.validar(valor) if self.validar else ""
                    self.intentos.append((valor, error))
                    if not error:
                        return valor
                return None

        def fabrica(*args, **kwargs):
            return PedirTexto(*args, **kwargs).resolver()

        return mock.patch.object(modulo, "pedir_texto", fabrica), creados

    def _abrir_menu_agregar(self, pagina, al_elegir=None):
        etiquetas = []

        def falso_popup(menu, _posicion=None):
            for item in _items_del_menu(menu):
                etiqueta = item.GetItemLabelText()
                etiquetas.append(etiqueta)
                if etiqueta == al_elegir:
                    item.GetMenu().ProcessEvent(
                        wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId()))

        with mock.patch.object(pagina.btn_agregar, "PopupMenu", falso_popup):
            self._pulsar(pagina.btn_agregar)
        return etiquetas

    @staticmethod
    def _modal_con_seleccion(indice):
        def mostrar(dialogo):
            dialogo.cho_ventana.SetSelection(indice)
            with mock.patch.object(dialogo, "EndModal"):
                dialogo._al_aceptar(None)
            return wx.ID_OK if dialogo.datos() else wx.ID_CANCEL
        return mostrar

    def _cuadro_tamano(self, porcentaje_ancho=29, porcentaje_alto=69):
        dialogo = escena_tamano.TamanoFuenteDialog(
            self.dialogo, porcentaje_ancho, porcentaje_alto)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _nombres(self, ventana):
        nombres = []
        for hijo in ventana.GetChildren():
            if isinstance(hijo, (wx.Choice, wx.TextCtrl, wx.Button,
                                 wx.CheckBox, wx.SpinCtrl, wx.ListBox)):
                nombres.append(hijo.GetName())
            nombres.extend(self._nombres(hijo))
        return nombres

    def test_titulo_y_pestanas(self):
        self.assertEqual(self.dialogo.GetTitle(), "Panel de OBS")
        self.assertEqual(
            [self.dialogo.nb.GetPageText(i)
             for i in range(self.dialogo.nb.GetPageCount())],
            ["General", "Escena", "Transmisión", "Audio", "Grabación",
             "Perfiles"])

    def test_al_abrir_la_escena_al_aire_la_lista_de_fuentes(self):
        self.anuncios.clear()
        dialogo = self._crear()
        pagina = dialogo._pagina_escena
        self.assertEqual(pagina.escena(), "Principal")
        self.assertFalse(hasattr(pagina, "txt_descripcion"))
        self.assertEqual(
            pagina.lst_escenas.GetStrings(),
            ["Principal, escena actual, 3 fuentes", "Juego, 1 fuente"])
        self.assertEqual(dialogo._pagina_fuentes.lst_fuentes.GetStrings(),
                         ["Cámara", "Chat en el vídeo", "Juego"])
        self.assertTrue(any(a.startswith("Escena: Principal.")
                            for a in self.anuncios))
        self.assertIs(dialogo.FindFocus(), pagina.lst_escenas)

    def test_la_escena_al_aire_es_la_elegida(self):
        self.gestor.escena_resultante = "Juego"
        dialogo = self._crear()
        self.assertEqual(dialogo._pagina_escena.escena(), "Juego")
        self.assertEqual(dialogo._pagina_fuentes.lst_fuentes.GetStrings(),
                         ["Captura"])
        self.assertEqual(dialogo._pagina_fuentes.fuente(), "Captura")

    def test_al_abrir_llama_al_asegurador_de_obs(self):
        self._crear()
        self.asegurar.assert_called_once()
        self.assertTrue(callable(self.asegurar.call_args.args[0]))
        self.assertTrue(callable(self.asegurar.call_args.kwargs["al_anunciar"]))

    def test_sin_conexion_conecta_antes_de_leer_aunque_obs_ya_corra(self):
        gestor = GestorConexion(conectado=False)
        with mock.patch.object(obs_ventana.obs_lanzador, "asegurar_obs",
                               return_value=False) as asegurar:
            dialogo = self._crear(gestor=gestor)
        asegurar.assert_called_once()
        self.assertEqual(gestor.veces_conectar, 1)
        self.assertTrue(gestor.conectado)
        self.assertEqual(dialogo._pagina_fuentes.lst_fuentes.GetStrings(),
                         ["Cámara", "Chat en el vídeo", "Juego"])

    def _cuatro_listas(self, dialogo):
        return (
            dialogo._pagina_escena.lst_escenas,
            dialogo._pagina_fuentes.lst_fuentes,
            dialogo._pagina_audio.lst_audio,
            dialogo._pagina_perfiles.lista,
        )

    def test_sin_conexion_las_cuatro_listas_dicen_que_abra_obs(self):
        dialogo = self._crear(gestor=GestorReconecta())
        avisos = (
            _("No hay escenas. Abre OBS y elige Conectar."),
            _("No hay fuentes. Aparecen al conectar con OBS."),
            _("Sin conexión con OBS. Abre OBS y elige Conectar, en General."),
            _("Sin conexión con OBS. Abre OBS y elige Conectar, en General."),
        )
        for lista, aviso in zip(self._cuatro_listas(dialogo), avisos):
            with self.subTest(lista=lista.GetName()):
                self.assertEqual(lista.GetStrings(), [aviso])
                self.assertEqual(lista.GetSelection(), 0)
        boton = dialogo._pagina_general.btn_actualizar
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()), "Conectar")
        self.assertNotIn("(", boton.GetLabel())
        self.assertEqual(boton.GetName(), "Conectar")

    def test_p1_sin_conexion_escena_ofrece_conectar_en_el_lugar_de_cambiar(self):
        dialogo = self._crear(gestor=GestorReconecta())
        pagina = dialogo._pagina_escena
        self.assertTrue(pagina.btn_conectar.IsShown())
        self.assertFalse(pagina.btn_cambiar.IsShown())
        self.assertEqual(
            wx.Control.RemoveMnemonics(pagina.btn_conectar.GetLabel()),
            "Conectar")
        self.assertEqual(pagina.btn_conectar.GetName(), "Conectar")

    def test_p1_conectar_desde_escena_conecta_una_vez_y_el_foco_pasa_a_cambiar(
            self):
        gestor = GestorReconecta()
        dialogo = self._crear(gestor=gestor)
        pagina = dialogo._pagina_escena
        pagina.btn_conectar.SetFocus()
        self.assertIs(dialogo.FindFocus(), pagina.btn_conectar)
        with mock.patch.object(obs_ventana, "anunciar_con_sonido"):
            self._pulsar(pagina.btn_conectar)
        self.assertEqual(gestor.intentos, 2)
        self.assertTrue(gestor.conectado)
        self.assertTrue(pagina.btn_cambiar.IsShown())
        self.assertFalse(pagina.btn_conectar.IsShown())
        self.assertIs(dialogo.FindFocus(), pagina.btn_cambiar)

    def test_p1_con_conexion_escena_muestra_cambiar_y_no_conectar(self):
        dialogo = self._crear()
        pagina = dialogo._pagina_escena
        self.assertTrue(pagina.btn_cambiar.IsShown())
        self.assertFalse(pagina.btn_conectar.IsShown())

    def test_p3_sin_conexion_los_botones_de_escena_dicen_el_motivo(self):
        dialogo = self._crear(gestor=GestorReconecta())
        botones = (dialogo._pagina_escena.btn_agregar,
                   dialogo._pagina_fuentes.btn_agregar,
                   dialogo._pagina_fuentes.btn_diseno,
                   dialogo._pagina_fuentes.btn_mas)
        for boton in botones:
            with self.subTest(boton=boton.GetName()):
                self.assertIn("sin conexión con OBS", boton.GetLabel())

    def test_p3_mas_acciones_sin_conexion_no_abre_el_menu_y_dice_el_motivo(self):
        dialogo = self._crear(gestor=GestorReconecta())
        boton = dialogo._pagina_fuentes.btn_mas
        with mock.patch.object(
                escena_pagina_fuentes.menu_de_fila, "abrir_en_boton") as abrir:
            self._pulsar(boton)
        abrir.assert_not_called()
        self.assertIn(_("OBS no está conectado."), self.anuncios)

    def test_p3_con_conexion_los_botones_no_llevan_el_motivo(self):
        dialogo = self._crear()
        self.assertNotIn("Sin conexión", dialogo._pagina_fuentes.btn_mas.GetLabel())
        self.assertNotIn("Sin conexión", dialogo._pagina_fuentes.btn_agregar.GetLabel())

    def test_conectar_conecta_carga_todo_y_conserva_el_foco(self):
        gestor = GestorReconecta()
        dialogo = self._crear(gestor=gestor)
        boton = dialogo._pagina_general.btn_actualizar
        self.asegurar.reset_mock()
        boton.SetFocus()
        self.assertIs(dialogo.FindFocus(), boton)
        with mock.patch.object(
                obs_ventana, "anunciar_con_sonido") as con_sonido:
            self._pulsar(boton)
        self.assertEqual(gestor.intentos, 2)
        self.asegurar.assert_called_once()
        self.assertIs(dialogo.FindFocus(), boton)
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()), "Actualizar estado")
        self.assertEqual(boton.GetName(), "Actualizar estado")
        con_sonido.assert_called_once_with("Conectado con OBS.", "listo")
        self.assertEqual(
            dialogo._pagina_escena.lst_escenas.GetStrings(),
            ["Principal, escena actual, 3 fuentes", "Juego, 1 fuente"])
        self.assertEqual(
            dialogo._pagina_fuentes.lst_fuentes.GetStrings(),
            ["Cámara", "Chat en el vídeo", "Juego"])
        self.assertEqual(
            dialogo._pagina_fuentes.lst_fuentes.GetStringSelection(),
            "Chat en el vídeo")
        self.assertEqual(
            dialogo._pagina_audio.lst_audio.GetStrings(),
            [_(escena_pagina_audio.VACIO)])
        self.assertEqual(
            dialogo._pagina_perfiles.lista.GetStrings(),
            [_(obs_pagina_perfiles.VACIO)])

    def test_f5_sin_conexion_conecta_como_el_boton(self):
        gestor = GestorReconecta()
        dialogo = self._crear(gestor=gestor)
        boton = dialogo._pagina_general.btn_actualizar
        with mock.patch.object(
                obs_ventana, "anunciar_con_sonido") as con_sonido:
            dialogo._al_tecla(EventoTecla(wx.WXK_F5))
        self.assertEqual(gestor.intentos, 2)
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()), "Actualizar estado")
        con_sonido.assert_called_once_with("Conectado con OBS.", "listo")
        self.assertEqual(
            dialogo._pagina_escena.lst_escenas.GetStrings(),
            ["Principal, escena actual, 3 fuentes", "Juego, 1 fuente"])

    def test_f5_con_conexion_actualiza_el_estado_como_el_boton(self):
        self.anuncios.clear()
        self.dialogo._al_tecla(EventoTecla(wx.WXK_F5))
        self.assertTrue(any("Escena actual: Principal" in anuncio
                            for anuncio in self.anuncios))

    def test_si_se_cae_la_conexion_las_listas_llenas_no_cambian(self):
        dialogo = self.dialogo
        self._elegir_escena(dialogo._pagina_escena, "Juego")
        self._elegir_fuente(dialogo._pagina_fuentes, "Captura")
        dialogo._pagina_audio._poner_filas(
            (("Mic/Aux", False, ()), ("Música", True, ())), "Música")
        dialogo._pagina_perfiles.fijar(["Uno", "Dos"], "Dos")
        antes = [
            (lista.GetStrings(), lista.GetSelection())
            for lista in self._cuatro_listas(dialogo)]
        self.gestor.fallo = True
        dialogo._operaciones._terminar(None, None)
        despues = [
            (lista.GetStrings(), lista.GetSelection())
            for lista in self._cuatro_listas(dialogo)]
        self.assertEqual(despues, antes)

    def test_con_la_conexion_abierta_no_reconecta(self):
        gestor = GestorConexion(conectado=True)
        with mock.patch.object(obs_ventana.obs_lanzador, "asegurar_obs",
                               return_value=False) as asegurar:
            dialogo = self._crear(gestor=gestor)
        asegurar.assert_called_once()
        self.assertEqual(gestor.veces_conectar, 0)
        self.assertEqual(dialogo._pagina_escena.escena(), "Principal")

    def test_elegir_otra_escena_recarga_sin_cambiarla_al_aire(self):
        self.gestor.poner_escena_al_aire = mock.Mock()
        self.anuncios.clear()
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Juego")
        self.gestor.poner_escena_al_aire.assert_not_called()
        self.assertEqual(
            self.dialogo._pagina_fuentes.lst_fuentes.GetStrings(),
            ["Captura"])
        self.assertEqual(
            self.anuncios,
            ["Escena: Juego. 1 fuente, de adelante hacia atrás."])

    def test_cambiar_escena_la_cambia_al_aire_y_anuncia(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Juego")
        self._pulsar(pagina.btn_cambiar)
        self.assertIn(("poner_escena_al_aire", "Juego"),
                      self.gestor.llamadas)
        self.assertIn("Escena actual: Juego", self.anuncios)
        self.assertEqual(
            pagina.lst_escenas.GetStrings(),
            ["Principal, 3 fuentes", "Juego, escena actual, 1 fuente"])

    def test_cambiar_escena_a_la_actual_avisa_y_no_hace_nada(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Principal")
        self._pulsar(pagina.btn_cambiar)
        self.assertNotIn(
            ("poner_escena_al_aire", "Principal"), self.gestor.llamadas)
        self.assertIn(
            "Principal ya es la escena actual.", self.anuncios)

    def test_agregar_escena_pide_el_nombre_y_la_deja_elegida(self):
        pagina = self.dialogo._pagina_escena
        with mock.patch.object(pagina, "_pedir_nombre",
                               return_value="Charla"):
            self._pulsar(pagina.btn_agregar)
        self.assertIn(("CreateScene", {"sceneName": "Charla"}),
                      self.gestor.peticiones)
        self.assertIn("Escena Charla agregada.", self.anuncios)
        self.assertEqual(pagina.escena(), "Charla")
        self.assertIn("Charla, sin fuentes", pagina.lst_escenas.GetStrings())
        self.assertEqual(self.gestor.escena_resultante, "Principal")
        self.assertIs(self.dialogo.FindFocus(), pagina.lst_escenas)

    def test_agregar_escena_propone_el_primer_numero_libre(self):
        pagina = self.dialogo._pagina_escena
        parche, creados = self._dialogo_de_nombre(["Escena 1"])
        with parche:
            self._pulsar(pagina.btn_agregar)
        self.assertEqual(creados[0].rotulo, "&Nombre de la escena:")
        self.assertEqual(creados[0].titulo, "Agregar escena")
        self.assertEqual(creados[0].inicial, "Escena 1")
        self.assertEqual(creados[0].accion, "&Crear")

    def test_cambiar_nombre_relee_con_la_escena_elegida(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Juego")
        with mock.patch.object(pagina, "_pedir_nombre",
                               return_value="Charla"):
            pagina._cambiar_nombre()
        self.assertIn(("SetSceneName", {"sceneName": "Juego",
                                        "newSceneName": "Charla"}),
                      self.gestor.peticiones)
        self.assertIn("Escena Juego cambiada a Charla.", self.anuncios)
        self.assertEqual(pagina.escena(), "Charla")
        self.assertIn("Charla, 1 fuente", pagina.lst_escenas.GetStrings())
        self.assertIs(self.dialogo.FindFocus(), pagina.lst_escenas)

    def test_cambiar_nombre_abre_con_el_nombre_actual(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Juego")
        parche, creados = self._dialogo_de_nombre(["Juego"])
        with parche:
            pagina._cambiar_nombre()
        self.assertEqual(creados[0].rotulo, "&Nombre de la escena:")
        self.assertEqual(creados[0].titulo, "Cambiar nombre")
        self.assertEqual(creados[0].inicial, "Juego")
        self.assertEqual(creados[0].accion, "Cambiar &nombre")

    def test_duplicar_crea_la_copia_con_las_mismas_fuentes(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Principal")
        pagina._duplicar()
        self.assertEqual(
            self.gestor.escenas_por_nombre["Principal - copia"],
            ["Cámara", "Chat en el vídeo", "Juego"])
        self.assertEqual(pagina.escena(), "Principal - copia")
        self.assertIn("Escena Principal - copia agregada.", self.anuncios)
        self.assertIn("Principal - copia, 3 fuentes",
                      pagina.lst_escenas.GetStrings())

    def test_eliminar_pregunta_y_deja_la_siguiente_elegida(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Juego")
        with mock.patch.object(pagina, "_confirmar_eliminar",
                               return_value=True):
            pagina._eliminar()
        self.assertIn(("RemoveScene", {"sceneName": "Juego"}),
                      self.gestor.peticiones)
        self.assertNotIn("Juego", self.gestor.escenas_por_nombre)
        self.assertEqual(pagina.escena(), "Principal")
        self.assertIn("Escena Juego eliminada.", self.anuncios)

    def test_eliminar_la_unica_escena_avisa_sin_preguntar(self):
        self.gestor.escenas_por_nombre = {"Principal": self.gestor.orden}
        self.gestor.escena_resultante = "Principal"
        dialogo = self._crear()
        pagina = dialogo._pagina_escena
        self.anuncios.clear()
        with mock.patch.object(pagina, "_confirmar_eliminar") as confirmar:
            pagina._eliminar()
        confirmar.assert_not_called()
        self.assertIn("No se puede eliminar la única escena.", self.anuncios)

    def test_eliminar_pregunta_con_eliminar_y_cancelar(self):
        pagina = self.dialogo._pagina_escena
        with mock.patch.object(
                escena_pagina_escena.confirmar, "preguntar",
                return_value=True) as preguntar:
            self.assertTrue(pagina._confirmar_eliminar("Juego"))
        preguntar.assert_called_once_with(
            pagina, "¿Eliminar la escena Juego?", "Eliminar escena",
            "&Eliminar", "&Cancelar", predeterminado_si=False,
            peligro=True)

    def test_un_nombre_vacio_no_crea_nada(self):
        pagina = self.dialogo._pagina_escena
        parche, creados = self._dialogo_de_nombre([""])
        with parche:
            pagina._agregar()
        self.assertEqual(creados[0].intentos,
                         [("", "Escribe un nombre.")])
        self.assertNotIn("CreateScene",
                         [tipo for tipo, _datos in self.gestor.peticiones])
        self.assertEqual(len(self.gestor.escenas_por_nombre), 2)

    def test_un_nombre_repetido_no_cierra_el_cuadro_ni_crea(self):
        pagina = self.dialogo._pagina_escena
        parche, creados = self._dialogo_de_nombre(["Juego"])
        with parche:
            pagina._agregar()
        self.assertEqual(len(creados), 1)
        self.assertEqual(
            creados[0].intentos,
            [("Juego", "Ya hay una escena con ese nombre.")])
        self.assertNotIn("CreateScene",
                         [tipo for tipo, _datos in self.gestor.peticiones])
        self.assertEqual(len(self.gestor.escenas_por_nombre), 2)

    def test_el_menu_de_la_escena_tiene_sus_acciones_en_orden(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Principal")
        etiquetas, textos = self._menu_de_escena(pagina)
        self.assertEqual(
            etiquetas,
            ["Cambiar escena", "Cambiar nombre…", "Duplicar",
             "Crear versión vertical", "Guardar imagen…", "Eliminar"])
        self.assertEqual(
            [texto.split("\t")[-1] for texto in textos[:3]],
            ["Enter", "F2", "Ctrl+D"])
        self.assertEqual(textos[3], "Crear versión &vertical")
        self.assertEqual(textos[4], "&Guardar imagen…")
        self.assertEqual(textos[5].split("\t")[-1], "Del")

    def test_cada_accion_de_la_lista_llama_a_su_metodo(self):
        pagina = self.dialogo._pagina_escena
        metodos = {
            "cambiar": pagina._cambiar_al_aire,
            "renombrar": pagina._cambiar_nombre,
            "duplicar": pagina._duplicar,
            "vertical": pagina._crear_version_vertical,
            "eliminar": pagina._eliminar,
            "guardar": pagina._guardar_imagen,
        }
        for accion in pagina._lista._acciones:
            self.assertEqual(accion.manejador, metodos[accion.clave])

    def test_las_teclas_de_la_lista_dan_sus_acciones(self):
        pagina = self.dialogo._pagina_escena
        for tecla, control, accion in (
                (wx.WXK_RETURN, False, "cambiar"),
                (wx.WXK_F2, False, "renombrar"),
                (ord("D"), True, "duplicar"),
                (wx.WXK_DELETE, False, "eliminar")):
            modificadores = wx.MOD_CONTROL if control else wx.MOD_NONE
            with self.subTest(tecla=tecla):
                self.assertEqual(
                    lista_acciones.clave_de_tecla(
                        tecla, modificadores, pagina._lista._acciones),
                    accion)

    def test_intro_por_char_hook_cambia_la_escena(self):
        pagina = self.dialogo._pagina_escena
        self._elegir_escena(pagina, "Juego")
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = wx.WXK_RETURN
        pagina.lst_escenas.GetEventHandler().ProcessEvent(evento)
        self.assertIn(("poner_escena_al_aire", "Juego"), self.gestor.llamadas)

    def test_la_tecla_aplicaciones_abre_el_menu_de_la_escena(self):
        pagina = self.dialogo._pagina_escena
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.KeyCode = wx.WXK_WINDOWS_MENU
        with mock.patch.object(pagina.lst_escenas, "PopupMenu") as popup:
            pagina.lst_escenas.ProcessEvent(evento)
        popup.assert_called_once()

    def test_mayus_f10_abre_el_mismo_menu_de_la_escena(self):
        pagina = self.dialogo._pagina_escena
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.KeyCode = wx.WXK_F10
        evento.SetShiftDown(True)
        with mock.patch.object(pagina.lst_escenas, "PopupMenu") as popup:
            pagina.lst_escenas.ProcessEvent(evento)
        popup.assert_called_once()

    def test_cambiar_la_escena_con_una_lectura_en_vuelo_no_anuncia(self):
        pagina = self.dialogo._pagina_escena
        for estado in ("en_vuelo", "sin_conexion"):
            with self.subTest(estado=estado):
                self.anuncios.clear()
                self.gestor.fallo = estado == "sin_conexion"
                self.dialogo._operaciones.en_vuelo = estado == "en_vuelo"
                self._elegir_escena(pagina, "Juego")
                self.assertEqual(self.anuncios, [])
        self.dialogo._operaciones.en_vuelo = False
        self.gestor.fallo = False

    def test_al_terminar_una_lectura_con_otra_elegida_se_lee_la_elegida(self):
        pagina = self.dialogo._pagina_escena
        pendientes = []

        def en_hilo(funcion, al_terminar=None):
            pendientes.append((funcion, al_terminar))

        with mock.patch.object(
                self.dialogo._operaciones, "en_hilo", side_effect=en_hilo):
            self.dialogo._elegir_escena("Principal")
            self.dialogo._operaciones.en_vuelo = True
            self._elegir_escena(pagina, "Juego")
            self.dialogo._operaciones.en_vuelo = False
            funcion, al_terminar = pendientes.pop(0)
            al_terminar(funcion())
            self.assertEqual(len(pendientes), 1)
            funcion, al_terminar = pendientes.pop(0)
            al_terminar(funcion())
        self.assertEqual(
            self.dialogo._pagina_fuentes.lst_fuentes.GetStrings(),
            ["Captura"])

    def test_sin_conexion_el_menu_de_la_escena_muestra_el_motivo(self):
        pagina = self.dialogo._pagina_escena
        self.gestor.fallo = True
        etiquetas, _textos = self._menu_de_escena(pagina)
        self.assertEqual(
            len([etiqueta for etiqueta in etiquetas
                 if etiqueta.endswith("(sin conexión con OBS)")]),
            len(etiquetas))
        self.anuncios.clear()
        self._menu_de_escena(
            pagina, "Cambiar escena (sin conexión con OBS)")
        self.assertEqual(self.anuncios, ["Sin conexión con OBS."])

    def test_p5_sin_motivo_la_lista_general_dice_que_no_hay_datos(self):
        dialogo = self._crear(gestor=GestorReconecta())
        dialogo._pagina_general.mostrar_aviso(None)
        self.assertEqual(
            dialogo._pagina_general.lista.GetStrings(),
            [_("No hay datos de OBS. Abre OBS y elige Conectar.")])

    def test_p6_sin_conexion_fuentes_no_dibuja_la_flor_y_las_otras_si(self):
        dialogo = self._crear(gestor=GestorReconecta())
        dc = wx.MemoryDC(wx.Bitmap(600, 400))
        tamano = wx.Size(600, 400)
        casos = ((dialogo._pagina_fuentes.lst_fuentes, False),
                 (dialogo._pagina_audio.lst_audio, True))
        for lista, con_flor in casos:
            with self.subTest(lista=lista.GetName()), \
                    mock.patch.object(vacio.laminas, "flor",
                                      return_value=None) as flor:
                vacio.pintar(lista, dc, tamano, lista.GetString(0))
                self.assertEqual(flor.called, con_flor)
        dialogo._pagina_fuentes.fijar_vacio(None)
        with mock.patch.object(vacio.laminas, "flor",
                               return_value=None) as flor:
            vacio.pintar(dialogo._pagina_fuentes.lst_fuentes, dc, tamano,
                         _("No hay fuentes. Aparecen al conectar con OBS."))
        self.assertTrue(flor.called)

    def test_sin_escenas_la_lista_muestra_la_fila_de_vacio(self):
        self.gestor.escenas_por_nombre = {}
        self.gestor.escena_resultante = ""
        dialogo = self._crear()
        pagina = dialogo._pagina_escena
        self.assertEqual(pagina.lst_escenas.GetStrings(), [
            "No hay escenas. Aquí aparecen las escenas de OBS y cuál está "
            "actual. Conecta OBS o usa Agregar escena… para crear una."])
        self.assertEqual(pagina.lst_escenas.GetSelection(), 0)
        self.assertEqual(pagina.escena(), "")

    def test_sin_escenas_aplicaciones_abre_el_menu_apagado(self):
        self.gestor.escenas_por_nombre = {}
        self.gestor.escena_resultante = ""
        dialogo = self._crear()
        pagina = dialogo._pagina_escena
        campos = []

        def falso_popup(menu, _posicion=None):
            campos.extend(item.IsEnabled() for item in _items_del_menu(menu))

        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.KeyCode = wx.WXK_WINDOWS_MENU
        with mock.patch.object(
                pagina.lst_escenas, "PopupMenu", falso_popup):
            pagina.lst_escenas.ProcessEvent(evento)
        self.assertTrue(campos)
        self.assertFalse(any(campos))

    def test_guardar_imagen_sale_de_la_pestana_y_usa_la_escena_elegida(self):
        pagina = self.dialogo._pagina_escena
        self.assertFalse(hasattr(pagina, "btn_imagen"))
        self._elegir_escena(pagina, "Juego")

        class Dialogo:

            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def ShowModal(self):
                return wx.ID_OK

            def GetPath(self):
                return "C:/temporal/escena.png"

        with mock.patch.object(
                escena_pagina_escena.wx, "FileDialog", Dialogo), \
                mock.patch.object(
                    escena_pagina_escena.consultas_transmision,
                    "capturar") as capturar:
            pagina._guardar_imagen()
        capturar.assert_called_once_with(
            self.gestor, "Juego", "", "C:/temporal/escena.png")
        self.assertIn("Imagen guardada", self.anuncios)

    def test_un_fallo_de_obs_avisa_con_su_sonido_y_no_cambia_la_lista(self):
        pagina = self.dialogo._pagina_escena
        antes = pagina.lst_escenas.GetStrings()
        self.gestor.fallo_peticion = obs_cliente.ObsError("OBS no respondió")
        with mock.patch.object(pagina, "_pedir_nombre",
                               return_value="Charla"):
            self._pulsar(pagina.btn_agregar)
        self.assertEqual(pagina.lst_escenas.GetStrings(), antes)
        self.assertIn("OBS no respondió", self.anuncios)
        self.sonar.reproducir.assert_any_call("error")

    def test_cada_accion_de_fuentes_llama_al_gestor(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(escena_tamano, "pedir_tamano",
                               return_value=(50, None, "inferior-derecha")):
            pagina._posicion_tamano()
        self._abrir_menu_de_fuente(
            pagina, "Mostrar en la escena", marcada=False)
        self._abrir_menu_de_fuente(
            pagina, "Bloquear posición", marcada=True)
        self._abrir_menu_de_fuente(pagina, "Traer al frente")
        self._elegir_en_mas(pagina, "Deshacer todos los cambios")
        self.assertIn(("colocar", "Principal", "inferior-derecha"),
                      self.gestor.llamadas)
        self.assertIn(("redimensionar", "Principal", 800, 1078),
                      self.gestor.llamadas)
        self.assertIn(("mostrar", "Principal", False), self.gestor.llamadas)
        self.assertIn(("fijar", "Principal", True), self.gestor.llamadas)
        self.assertIn(("al_frente", "Principal"), self.gestor.llamadas)
        self.assertIn("Cambios deshechos", self.anuncios)

    def test_el_menu_de_la_fuente_tiene_sus_acciones_en_orden(self):
        pagina = self.dialogo._pagina_fuentes
        etiquetas = self._abrir_menu_de_fuente(pagina)
        self.assertEqual(
            etiquetas,
            ["Mostrar en la escena", "Bloquear posición",
             "Propiedades…", "Cambiar nombre…", "Duplicar", "Eliminar",
             "Tamaño y posición…", "Mover con flechas",
             "Centrar en el vídeo", "Ajustar al vídeo", "Cubrir el vídeo",
             "Voltear horizontalmente", "Voltear verticalmente",
             "Girar a la derecha", "Girar a la izquierda",
             "Restablecer tamaño y posición",
             "Traer al frente", "Traer adelante", "Enviar atrás",
             "Enviar al fondo"])

    def test_el_menu_marca_las_casillas_segun_la_fila(self):
        pagina = self.dialogo._pagina_fuentes
        fila = FilaFuente("Juego", "Juego", False, True)
        pagina._filas = (fila,)
        menu = escena_menu_fuente.menu_de_fuente(fila, mock.Mock())
        self.addCleanup(menu.Destroy)
        items = [item for item in menu.GetMenuItems()
                 if item.GetItemLabelText()]
        self.assertFalse(items[0].IsChecked())
        self.assertTrue(items[1].IsChecked())

    def test_el_menu_muestra_el_fondo_de_la_camara(self):
        nombre = tipos_fuente.por_clave("camara").nombre
        camara = FilaFuente(nombre, nombre, True, False, tipo=nombre)
        menu = escena_menu_fuente.menu_de_fuente(camara, mock.Mock())
        self.addCleanup(menu.Destroy)
        etiquetas = [item.GetItemLabelText() for item in _items_del_menu(menu)]
        self.assertIn("Fondo de la cámara…", etiquetas)

    def test_el_menu_de_otra_fuente_no_muestra_el_fondo(self):
        nombre = tipos_fuente.por_clave("juego").nombre
        fila = FilaFuente(nombre, nombre, True, False, tipo=nombre)
        menu = escena_menu_fuente.menu_de_fuente(fila, mock.Mock())
        self.addCleanup(menu.Destroy)
        etiquetas = [item.GetItemLabelText() for item in _items_del_menu(menu)]
        self.assertNotIn("Fondo de la cámara…", etiquetas)

    def test_el_submenu_ordenar_no_repite_letras_de_acceso(self):
        fila = FilaFuente("Juego", "Juego", True, False)
        menu = escena_menu_fuente.menu_de_fuente(fila, mock.Mock())
        self.addCleanup(menu.Destroy)
        ordenar = next(item.GetSubMenu() for item in menu.GetMenuItems()
                       if item.GetItemLabelText() == "Ordenar")
        letras = [etiqueta[etiqueta.index("&") + 1].lower()
                  for etiqueta in (item.GetItemLabel()
                                   for item in ordenar.GetMenuItems())]
        self.assertEqual(len(set(letras)), len(letras))

    def test_cada_entrada_del_menu_llama_a_su_accion(self):
        pagina = self.dialogo._pagina_fuentes
        for etiqueta, movimiento in (
                ("Traer adelante", "adelante"),
                ("Enviar atrás", "atras"),
                ("Enviar al fondo", "fondo")):
            self._abrir_menu_de_fuente(pagina, etiqueta)
            self.assertIn(("mover_capa", "Principal", movimiento),
                          self.gestor.llamadas)
        self._abrir_menu_de_fuente(pagina, "Traer al frente")
        self.assertIn(("al_frente", "Principal"), self.gestor.llamadas)

    def test_la_tecla_aplicaciones_abre_el_menu_de_la_fila(self):
        pagina = self.dialogo._pagina_fuentes
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.KeyCode = wx.WXK_WINDOWS_MENU
        with mock.patch.object(pagina, "_mostrar_menu_fuente") as mostrar:
            pagina.lst_fuentes.ProcessEvent(evento)
        mostrar.assert_called_once_with(pagina.lst_fuentes)

    def test_mayus_f10_abre_el_mismo_menu_de_la_fila(self):
        pagina = self.dialogo._pagina_fuentes
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.KeyCode = wx.WXK_F10
        evento.SetShiftDown(True)
        with mock.patch.object(pagina, "_mostrar_menu_fuente") as mostrar:
            pagina.lst_fuentes.ProcessEvent(evento)
        mostrar.assert_called_once_with(pagina.lst_fuentes)

    def test_sin_fuentes_la_lista_muestra_la_linea_de_vacio(self):
        self.gestor.escenas_por_nombre["Vacía"] = []
        self.gestor.escena_resultante = "Vacía"
        dialogo = self._crear()
        pagina = dialogo._pagina_fuentes
        self.assertEqual(
            pagina.lst_fuentes.GetStrings(), [TEXTO_VACIO_FUENTES])
        self.assertEqual(pagina.lst_fuentes.GetSelection(), 0)
        self.assertEqual(pagina.fuente(), "")

    def test_sin_fuentes_suprimir_y_aplicaciones_anuncian_el_vacio(self):
        self.gestor.escenas_por_nombre["Vacía"] = []
        self.gestor.escena_resultante = "Vacía"
        dialogo = self._crear()
        pagina = dialogo._pagina_fuentes
        self.anuncios.clear()
        with mock.patch.object(fuentes_obs, "eliminar") as eliminar, \
                mock.patch.object(pagina.lst_fuentes, "PopupMenu") as popup:
            pagina._tecla_fuente(EventoTecla(wx.WXK_DELETE))
            pagina._tecla_fuente(EventoTecla(wx.WXK_WINDOWS_MENU))
        eliminar.assert_not_called()
        popup.assert_not_called()
        self.assertEqual(
            self.anuncios, [TEXTO_VACIO_FUENTES, TEXTO_VACIO_FUENTES])

    def test_sin_fuentes_espacio_anuncia_el_vacio(self):
        self.gestor.escenas_por_nombre["Vacía"] = []
        self.gestor.escena_resultante = "Vacía"
        dialogo = self._crear()
        pagina = dialogo._pagina_fuentes
        self.anuncios.clear()
        pagina._tecla_fuente(EventoTecla(wx.WXK_SPACE))
        self.assertEqual(self.anuncios, [TEXTO_VACIO_FUENTES])
        self.assertNotIn(
            "mostrar", [llamada[0] for llamada in self.gestor.llamadas])

    def test_sin_seleccion_anuncia_y_no_abre_el_menu(self):
        pagina = self.dialogo._pagina_fuentes
        pagina.lst_fuentes.SetSelection(wx.NOT_FOUND)
        with mock.patch.object(pagina.lst_fuentes, "PopupMenu") as popup:
            pagina._mostrar_menu_fuente(pagina.lst_fuentes)
        popup.assert_not_called()
        self.assertIn("Sin selección", self.anuncios)

    def test_tamano_sin_seleccion_anuncia_y_no_abre_el_cuadro(self):
        pagina = self.dialogo._pagina_fuentes
        pagina.lst_fuentes.SetSelection(wx.NOT_FOUND)
        with mock.patch.object(escena_tamano, "pedir_tamano") as pedir:
            pagina._posicion_tamano()
        pedir.assert_not_called()
        self.assertIn("Sin selección", self.anuncios)

    def test_tamano_sin_lienzo_anuncia_y_no_abre_el_cuadro(self):
        pagina = self.dialogo._pagina_fuentes
        self.gestor.snap = obs_disposicion.SnapshotPanel(
            conectado=True, escena="Principal", ancho=460, alto=620)
        with mock.patch.object(escena_tamano, "pedir_tamano") as pedir:
            pagina._posicion_tamano()
        pedir.assert_not_called()
        self.assertIn(
            f"{pagina.fuente()} todavía no informa su tamaño.",
            self.anuncios)

    def test_tamano_abre_con_el_ultimo_tamano_de_la_fuente(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(escena_tamano, "pedir_tamano",
                               return_value=None) as pedir:
            pagina._posicion_tamano()
        pedir.assert_called_once_with(pagina, 29, 69)

    def test_elegir_la_mitad_aplica_la_mitad_del_ancho_del_lienzo(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(pagina.lst_fuentes, "SetFocus") as foco, \
                mock.patch.object(escena_tamano, "pedir_tamano",
                                  return_value=(50, None, "")):
            pagina._posicion_tamano()
        self.assertIn(("redimensionar", "Principal", 800, 1078),
                      self.gestor.llamadas)
        foco.assert_called_once_with()

    def test_posicion_y_tamano_con_un_lugar_tambien_coloca(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(escena_tamano, "pedir_tamano",
                               return_value=(50, None, "inferior-derecha")):
            pagina._posicion_tamano()
        self.assertIn(("redimensionar", "Principal", 800, 1078),
                      self.gestor.llamadas)
        self.assertIn(("colocar", "Principal", "inferior-derecha"),
                      self.gestor.llamadas)

    def test_cancelar_el_tamano_no_aplica_nada(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(pagina.lst_fuentes, "SetFocus"), \
                mock.patch.object(escena_tamano, "pedir_tamano",
                                  return_value=None):
            pagina._posicion_tamano()
        self.assertNotIn("redimensionar",
                         [llamada[0] for llamada in self.gestor.llamadas])

    def test_mostrar_relee_la_lista_y_conserva_la_fila(self):
        pagina = self.dialogo._pagina_fuentes
        filas = tuple(
            FilaFuente(nombre, f"{nombre}, se ve", True, False)
            for nombre in self.gestor.fuentes("Principal"))
        with mock.patch.object(self.gestor, "filas_escena",
                               return_value=filas) as releer:
            self._abrir_menu_de_fuente(
                pagina, "Mostrar en la escena", marcada=False)
        self.assertEqual(pagina.lst_fuentes.GetStrings(),
                         [fila.texto for fila in filas])
        self.assertEqual(pagina.fuente(), "Chat en el vídeo")
        releer.assert_called_once_with("Principal")

    def test_mover_con_flechas_relee_la_lista(self):
        pagina = self.dialogo._pagina_fuentes
        filas = tuple(
            FilaFuente(nombre, f"{nombre}, movida", True, False)
            for nombre in self.gestor.fuentes("Principal"))
        self._elegir_fuente(pagina, "Chat en el vídeo")
        pagina._mover.iniciar()
        with mock.patch.object(self.gestor, "filas_escena",
                               return_value=filas) as releer:
            pagina._mover._mover(10, 0)
        self.assertEqual(pagina.lst_fuentes.GetStrings(),
                         [fila.texto for fila in filas])
        self.assertEqual(pagina.fuente(), "Chat en el vídeo")
        releer.assert_called_once_with("Principal")

    def test_aplicar_diseno_relee_la_lista(self):
        pagina = self.dialogo._pagina_fuentes
        diseno = disenos_escena.Diseno(
            clase="pantalla_completa", principal="Juego")
        filas = tuple(
            FilaFuente(nombre, f"{nombre}, con diseño", True, False)
            for nombre in self.gestor.fuentes("Principal"))
        with mock.patch.object(escena_disenos, "pedir_diseno",
                               return_value=("Diseño", diseno)), \
                mock.patch.object(disenos_guardados, "cargar",
                                  return_value=[]), \
                mock.patch.object(pagina.btn_diseno, "SetFocus"), \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas) as releer:
            self._pulsar(pagina.btn_diseno)
        self.assertEqual(pagina.lst_fuentes.GetStrings(),
                         [fila.texto for fila in filas])
        self.assertEqual(pagina.fuente(), "Chat en el vídeo")
        releer.assert_called_once_with("Principal")

    def test_deshacer_relee_la_lista(self):
        pagina = self.dialogo._pagina_fuentes
        filas = tuple(
            FilaFuente(nombre, f"{nombre}, deshecha", True, False)
            for nombre in self.gestor.fuentes("Principal"))
        with mock.patch.object(self.gestor, "filas_escena",
                               return_value=filas) as releer:
            self._elegir_en_mas(pagina, "Deshacer todos los cambios")
        self.assertEqual(pagina.lst_fuentes.GetStrings(),
                         [fila.texto for fila in filas])
        self.assertEqual(pagina.fuente(), "Chat en el vídeo")
        releer.assert_called_once_with("Principal")

    def test_el_boton_de_diseno_abre_con_las_fuentes_de_la_escena(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(escena_disenos, "pedir_diseno",
                               return_value=None) as pedir, \
                mock.patch.object(disenos_guardados, "cargar",
                                  return_value=[]) as cargar, \
                mock.patch.object(pagina.btn_diseno, "SetFocus") as foco:
            self._pulsar(pagina.btn_diseno)
        cargar.assert_called_once_with()
        foco.assert_called_once_with()
        args = pedir.call_args.args
        self.assertIs(args[0], pagina)
        self.assertEqual([fuente.nombre for fuente in args[1]],
                         ["Cámara", "Juego", "Chat en el vídeo"])
        self.assertEqual([fuente.tipo for fuente in args[1]],
                         ["otra", "otra", "chat"])
        self.assertEqual(args[2], [])

    def test_el_boton_de_diseno_pasa_si_el_lienzo_es_vertical(self):
        pagina = self.dialogo._pagina_fuentes
        self.gestor.snap = obs_disposicion.SnapshotPanel(
            conectado=True, escena="Principal", lienzo_ancho=1080,
            lienzo_alto=1920)
        with mock.patch.object(escena_disenos, "pedir_diseno",
                               return_value=None) as pedir, \
                mock.patch.object(disenos_guardados, "cargar",
                                  return_value=[]), \
                mock.patch.object(pagina.btn_diseno, "SetFocus"):
            self._pulsar(pagina.btn_diseno)
        self.assertTrue(pedir.call_args.args[3])

    def test_aplicar_diseno_en_una_gemela_usa_el_perfil_vertical(self):
        self.gestor.escenas_por_nombre["Escena"] = ["Juego"]
        self.gestor.escenas_por_nombre["Escena vertical"] = ["Juego"]
        self.gestor.escena_resultante = "Escena vertical"
        self.gestor._cliente = object()
        self.principal._config["perfil_vertical"] = "Vertical"
        dialogo = self._crear()
        self._elegir_escena(dialogo._pagina_escena, "Escena vertical")
        self.assertEqual(dialogo._pagina_escena.escena(), "Escena vertical")
        self.assertTrue(escena_version_vertical.es_gemela_con_original(
            dialogo._pagina_fuentes, "Escena vertical"))
        self.assertEqual(
            escena_version_vertical.perfil_vertical(dialogo._pagina_fuentes),
            "Vertical")
        diseno = disenos_escena.Diseno(
            clase="pantalla_completa", principal="Juego")
        cambios = []
        actual = ["Horizontal"]

        def listar(_cliente, parada=None):
            return ["Horizontal", "Vertical"], actual[0]

        def cambiar(_cliente, nombre, parada=None):
            cambios.append(nombre)
            actual[0] = nombre

        fuentes = [disenos_escena.Fuente("Juego", "otra", 1600, 900)]
        with mock.patch.object(
                escena_version_vertical.perfiles_obs, "listar_perfiles",
                side_effect=listar), \
                mock.patch.object(
                    escena_version_vertical.perfiles_obs, "cambiar",
                    side_effect=cambiar), \
                mock.patch.object(
                    escena_version_vertical.aplicar_diseno,
                    "fuentes_y_lienzo", return_value=(fuentes, True)), \
                mock.patch.object(
                    escena_version_vertical.aplicar_diseno, "aplicar_diseno",
                    return_value=([], [])) as aplicar, \
                mock.patch.object(
                    escena_version_vertical.escena_disenos, "pedir_diseno",
                    return_value=("Diseño", diseno)) as pedir, \
                mock.patch.object(
                    escena_version_vertical.disenos_guardados, "cargar",
                    return_value=[]), \
                mock.patch.object(
                    escena_version_vertical.consultas_transmision,
                    "leer_filas", return_value=()), \
                mock.patch.object(
                    escena_version_vertical, "_puerto", return_value=9000), \
                mock.patch.object(
                    escena_version_vertical, "anunciar",
                    self.anuncios.append):
            self._pulsar(dialogo._pagina_fuentes.btn_diseno)
        self.assertEqual(cambios, ["Vertical", "Horizontal"])
        self.assertTrue(pedir.call_args.args[3])
        aplicar.assert_called_once()
        self.assertEqual(aplicar.call_args.args[2], "Escena vertical")
        self.assertEqual(actual[0], "Horizontal")

    def test_cancelar_el_diseno_no_aplica_nada(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(escena_disenos, "pedir_diseno",
                               return_value=None), \
                mock.patch.object(disenos_guardados, "cargar",
                                  return_value=[]), \
                mock.patch.object(escena_pagina_fuentes.aplicar_diseno,
                                  "aplicar_diseno") as aplicar, \
                mock.patch.object(pagina.btn_diseno, "SetFocus"):
            self._pulsar(pagina.btn_diseno)
        aplicar.assert_not_called()
        self.assertNotIn(("transformar", "Juego"),
                         self.gestor.fuentes_enviadas)

    def test_aceptar_el_diseno_lo_aplica_y_anuncia_el_resumen(self):
        pagina = self.dialogo._pagina_fuentes
        diseno = disenos_escena.Diseno(
            clase="pantalla_completa", principal="Juego")
        with mock.patch.object(escena_disenos, "pedir_diseno",
                               return_value=("Diseño", diseno)), \
                mock.patch.object(disenos_guardados, "cargar",
                                  return_value=[]), \
                mock.patch.object(pagina.btn_diseno, "SetFocus") as foco:
            self._pulsar(pagina.btn_diseno)
        self.assertIn(("transformar", "Juego"), self.gestor.fuentes_enviadas)
        self.assertIn(
            "Diseño aplicado: Diseño. Juego se ajusta a su lugar. "
            "No se movieron: Cámara, Chat en el vídeo.", self.anuncios)
        foco.assert_called_once_with()

    def test_aplicar_diseno_desde_la_pagina_pasa_el_puerto_guardado(self):
        pagina = self.dialogo._pagina_fuentes
        self.principal._config["overlay_puerto"] = 9000
        diseno = disenos_escena.Diseno(
            clase="pantalla_completa", principal="Juego")
        with mock.patch.object(escena_pagina_fuentes.aplicar_diseno,
                               "aplicar_diseno",
                               return_value=([], [])) as aplicar, \
                mock.patch.object(escena_pagina_fuentes.ultimo_diseno,
                                  "recordar"), \
                mock.patch.object(
                    escena_pagina_fuentes.chat_en_video.overlay_servidor,
                    "puerto_actual", return_value=None):
            pagina._aplicar_diseno_elegido("Principal", "Diseño", diseno)
        self.assertEqual(aplicar.call_args.args[-1], 9000)

    def test_p2_rechaza_aplicar_diseno_si_hay_otro_en_marcha(self):
        pagina = self.dialogo._pagina_fuentes
        ocupado = threading.Event()
        soltar = threading.Event()

        def _retener():
            with orden_unica.tomar(orden_unica.DISENO):
                ocupado.set()
                soltar.wait(5)

        hilo = HiloReal(target=_retener)
        hilo.start()
        self.assertTrue(ocupado.wait(5))
        self.gestor.fuentes_enviadas.clear()
        self.gestor.peticiones.clear()
        try:
            self._pulsar(pagina.btn_diseno)
        finally:
            soltar.set()
            hilo.join(5)
        self.assertIn("Todavía se está aplicando otro diseño.", self.anuncios)
        self.assertEqual(self.gestor.fuentes_enviadas, [])
        self.assertEqual(self.gestor.peticiones, [])

    def test_p2_rechaza_aplicar_disposicion_si_hay_un_diseno_en_marcha(self):
        pagina = self.dialogo._pagina_fuentes
        entrada = catalogo_disenos.EntradaDiseno(
            nombre="Foto", tipo=catalogo_disenos.DISPOSICION,
            disposicion=self._disposicion_de_foto())
        ocupado = threading.Event()
        soltar = threading.Event()

        def _retener():
            with orden_unica.tomar(orden_unica.DISENO):
                ocupado.set()
                soltar.wait(5)

        hilo = HiloReal(target=_retener)
        hilo.start()
        self.assertTrue(ocupado.wait(5))
        self.gestor.fuentes_enviadas.clear()
        self.gestor.peticiones.clear()
        try:
            with self.assertRaises(orden_unica.OrdenEnMarcha):
                pagina._aplicar_disposicion_elegida("Principal", entrada)
        finally:
            soltar.set()
            hilo.join(5)
        self.assertEqual(self.gestor.fuentes_enviadas, [])
        self.assertEqual(self.gestor.peticiones, [])

    def test_sin_fuentes_para_un_diseno_anuncia_y_no_abre_el_cuadro(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(
                escena_pagina_fuentes.aplicar_diseno, "fuentes_de_escena",
                return_value=[disenos_escena.Fuente(
                    "Chat en el vídeo", "chat", 460, 620)]), \
                mock.patch.object(escena_disenos, "pedir_diseno") as pedir:
            self._pulsar(pagina.btn_diseno)
        pedir.assert_not_called()
        self.assertIn("La escena no tiene fuentes para un diseño.",
                      self.anuncios)

    def test_sin_escena_el_boton_de_diseno_anuncia_sin_seleccion(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(pagina, "_escena", return_value=""):
            self._pulsar(pagina.btn_diseno)
        self.assertIn("Sin selección", self.anuncios)

    def test_p1_guardar_disposicion_pide_la_escena_y_la_captura(self):
        pagina = self.dialogo._pagina_fuentes
        foto = self._disposicion_de_foto()
        with mock.patch.object(
                escena_pagina_fuentes.disenos_nombres, "pedir_nombre",
                return_value="Foto") as pedir, \
                mock.patch.object(
                    escena_pagina_fuentes.disposiciones_propias, "capturar",
                    return_value=foto) as capturar, \
                mock.patch.object(
                    escena_pagina_fuentes.disposiciones_propias, "guardar",
                    return_value=[("Foto", foto)]) as guardar:
            self._elegir_en_mas(pagina, "Guardar disposición…")
        pedir.assert_called_once_with(pagina, "Principal")
        capturar.assert_called_once_with(self.gestor, "Principal")
        guardar.assert_called_once_with("Foto", foto)

    def test_p3_guardar_disposicion_lo_anuncia(self):
        pagina = self.dialogo._pagina_fuentes
        foto = self._disposicion_de_foto()
        with mock.patch.object(
                escena_pagina_fuentes.disenos_nombres, "pedir_nombre",
                return_value="Foto"), \
                mock.patch.object(
                    escena_pagina_fuentes.disposiciones_propias, "capturar",
                    return_value=foto), \
                mock.patch.object(
                    escena_pagina_fuentes.disposiciones_propias, "guardar",
                    return_value=[("Foto", foto)]):
            self._elegir_en_mas(pagina, "Guardar disposición…")
        self.assertIn("Disposición guardada: Foto.", self.anuncios)

    def test_p2_rechaza_un_nombre_de_diseno(self):
        pagina = self.dialogo._pagina_fuentes
        disenos_guardados.guardar_diseno(
            "Mío", disenos_escena.Diseno(clase="pantalla_completa"))
        for nombre in (disenos_fabrica.FABRICA[0].nombre, "Mío"):
            self.anuncios.clear()
            with mock.patch.object(
                    escena_pagina_fuentes.disenos_nombres, "pedir_nombre",
                    return_value=nombre), \
                    mock.patch.object(
                        escena_pagina_fuentes.disposiciones_propias,
                        "capturar") as capturar:
                self._elegir_en_mas(pagina, "Guardar disposición…")
            capturar.assert_not_called()
            self.assertIn("Ese nombre ya lo usa un diseño. Elige otro.",
                          self.anuncios)

    def test_p2_pregunta_antes_de_reemplazar_una_disposicion(self):
        pagina = self.dialogo._pagina_fuentes
        foto = self._disposicion_de_foto()
        disposiciones_propias.guardar("Foto", foto)
        for reemplazar in (False, True):
            self.anuncios.clear()
            with mock.patch.object(
                    escena_pagina_fuentes.disenos_nombres, "pedir_nombre",
                    return_value="Foto"), \
                    mock.patch.object(
                        escena_pagina_fuentes.confirmar, "preguntar",
                        return_value=reemplazar) as preguntar, \
                    mock.patch.object(
                        escena_pagina_fuentes.disposiciones_propias,
                        "capturar", return_value=foto) as capturar, \
                    mock.patch.object(
                        escena_pagina_fuentes.disposiciones_propias,
                        "guardar", return_value=[("Foto", foto)]) as guardar:
                self._elegir_en_mas(pagina, "Guardar disposición…")
            preguntar.assert_called_once()
            if reemplazar:
                capturar.assert_called_once()
                guardar.assert_called_once()
            else:
                capturar.assert_not_called()
                guardar.assert_not_called()

    def test_p6_aplicar_una_disposicion_y_deshacer_la_devuelve(self):
        pagina = self.dialogo._pagina_fuentes
        foto = self._disposicion_de_foto()
        entrada = catalogo_disenos.EntradaDiseno(
            nombre="Foto", tipo=catalogo_disenos.DISPOSICION,
            disposicion=foto)
        with mock.patch.object(escena_disenos, "pedir_diseno",
                               return_value=entrada), \
                mock.patch.object(
                    escena_pagina_fuentes.disposiciones_propias, "cargar",
                    return_value=[("Foto", foto)]), \
                mock.patch.object(
                    escena_pagina_fuentes.ultimo_diseno, "olvidar") as olvidar, \
                mock.patch.object(pagina.btn_diseno, "SetFocus"):
            self._pulsar(pagina.btn_diseno)
        olvidar.assert_called_once_with("Principal")
        self.assertIn(
            "Disposición aplicada: Foto. No están en la escena: Fantasma. "
            "Quedaron como estaban: Cámara, Chat en el vídeo.", self.anuncios)
        self.assertIn(("transformar", "Juego"), self.gestor.fuentes_enviadas)
        self.gestor.llamadas.clear()
        self._elegir_en_mas(pagina, "Deshacer todos los cambios")
        esperado = {"positionX": 32, "positionY": 18, "alignment": 5,
                    "scaleX": 1, "scaleY": 1}
        self.assertIn(("transformar", "Principal", esperado),
                      self.gestor.llamadas)
        self.assertIn("Cambios deshechos", self.anuncios)

    def test_mover_anuncia_el_lugar_y_despues_la_descripcion(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Chat en el vídeo")
        self._abrir_menu_de_fuente(pagina, "Traer adelante")
        aviso = next(anuncio for anuncio in self.anuncios
                     if anuncio.startswith("Chat en el vídeo: 1 de 3 en el orden."))
        self.assertIn("Chat en el vídeo.", aviso)

    def test_mover_en_el_extremo_anuncia_que_ya_esta_en_el_borde(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Cámara")
        self._abrir_menu_de_fuente(pagina, "Traer adelante")
        self.assertIn("Cámara ya está en la cima.", self.anuncios)
        self._elegir_fuente(pagina, "Juego")
        self._abrir_menu_de_fuente(pagina, "Enviar al fondo")
        self.assertIn("Juego ya está al fondo.", self.anuncios)

    def test_la_lista_fuente_queda_ordenada_y_con_la_misma_fuente(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Chat en el vídeo")
        self._abrir_menu_de_fuente(pagina, "Traer adelante")
        self.assertEqual(pagina.lst_fuentes.GetStrings(),
                         ["Chat en el vídeo", "Cámara", "Juego"])
        self.assertEqual(pagina.fuente(),
                         "Chat en el vídeo")

    def test_los_tres_movimientos_entran_en_deshacer(self):
        pagina = self.dialogo._pagina_fuentes
        for fuente, etiqueta in (("Cámara", "Traer adelante"),
                                 ("Chat en el vídeo", "Enviar atrás"),
                                 ("Juego", "Enviar al fondo")):
            self._elegir_fuente(pagina, fuente)
            self._abrir_menu_de_fuente(pagina, etiqueta)
        self.gestor.llamadas.clear()
        self._elegir_en_mas(pagina, "Deshacer todos los cambios")
        self.assertEqual(
            len([llamada for llamada in self.gestor.llamadas
                 if llamada[0] == "transformar"]), 3)

    def test_agregar_fuente_abre_el_menu_con_los_diez_tipos(self):
        pagina = self.dialogo._pagina_fuentes
        self.assertEqual(
            self._abrir_menu_agregar(pagina),
            ["Cámara…", "Captura de pantalla…", "Captura de ventana…",
             "Captura de juego…", "Imagen…", "Archivo multimedia…",
             "Página web…", "Texto…", "Chat en el vídeo…",
             "Fuente de otra escena…"])

    def test_capturar_ventana_pide_las_ventanas_y_aplica_la_elegida(self):
        pagina = self.dialogo._pagina_fuentes
        filas = (
            FilaFuente("Captura de ventana", "Captura de ventana", True, False),
            FilaFuente("Chat en el vídeo", "Chat en el vídeo", True, False))
        elegida = self.gestor.opciones_ventana[1][1]
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Captura de ventana"), \
                mock.patch.object(
                    escena_captura_ventana.DialogoCapturarVentana, "ShowModal",
                    self._modal_con_seleccion(1)), \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas) as releer, \
                mock.patch.object(pagina.lst_fuentes, "SetFocus") as foco:
            self._abrir_menu_agregar(pagina, "Captura de ventana…")
        self.assertIn(("ventanas", "Principal"), self.gestor.llamadas)
        self.assertIn(
            ("usar_ventana", "Principal", elegida), self.gestor.llamadas)
        self.assertIn("Ahora se captura Champions, de juego.exe.",
                      self.anuncios)
        self.assertEqual(pagina.lst_fuentes.GetStrings(),
                         [fila.texto for fila in filas])
        self.assertEqual(pagina.fuente(), "Chat en el vídeo")
        releer.assert_called_once_with("Principal")
        foco.assert_called()

    def test_capturar_ventana_si_la_fuente_no_esta_elige_la_primera(self):
        pagina = self.dialogo._pagina_fuentes
        filas = (FilaFuente("Nueva", "Nueva", True, False),)
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Captura de ventana"), \
                mock.patch.object(
                    escena_captura_ventana.DialogoCapturarVentana, "ShowModal",
                    self._modal_con_seleccion(0)), \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas), \
                mock.patch.object(pagina.lst_fuentes, "SetFocus"):
            self._abrir_menu_agregar(pagina, "Captura de ventana…")
        self.assertEqual(pagina.fuente(), "Nueva")

    def test_capturar_ventana_sin_ventana_elegida_dice_lo_de_siempre(self):
        dialogo = escena_captura_ventana.DialogoCapturarVentana(
            self.dialogo, (("Charla, de otro.exe", "charla"),), "")
        self.addCleanup(destruir, dialogo)
        dialogo.EndModal = mock.Mock()
        dialogo._al_aceptar(None)
        dialogo.EndModal.assert_not_called()
        self.assertIn("Elige primero una ventana en Ventana.", self.anuncios)

    def test_el_cuadro_capturar_ventana_abre_con_la_capturada_elegida(self):
        dialogo = escena_captura_ventana.DialogoCapturarVentana(
            self.dialogo, self.gestor.opciones_ventana,
            self.gestor.actual_ventana)
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.GetTitle(), "Capturar ventana")
        self.assertEqual(dialogo.cho_ventana.GetName(), "Ventana")
        self.assertEqual(dialogo.rotulo_ventana.GetLabel(), "&Ventana:")
        self.assertEqual(
            dialogo.cho_ventana.GetStrings(),
            ["Champions, de juego.exe", "Charla, de otro.exe"])
        self.assertEqual(dialogo.cho_ventana.GetStringSelection(),
                         "Champions, de juego.exe")
        self.assertIs(dialogo.FindFocus(), dialogo.cho_ventana)
        self.assertEqual(dialogo.btn_aceptar.GetLabel(), "&Aceptar")
        self.assertEqual(dialogo.btn_cancelar.GetLabel(), "&Cancelar")

    def test_escape_cancela_el_cuadro_de_ventana(self):
        dialogo = escena_captura_ventana.DialogoCapturarVentana(
            self.dialogo, self.gestor.opciones_ventana,
            self.gestor.actual_ventana)
        self.addCleanup(destruir, dialogo)
        dialogo.EndModal = mock.Mock()
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = wx.WXK_ESCAPE
        dialogo.ProcessEvent(evento)
        dialogo.EndModal.assert_called_once_with(wx.ID_CANCEL)

    def test_al_cerrar_el_cuadro_el_foco_vuelve_a_fuentes(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Captura de ventana"), \
                mock.patch.object(
                    escena_captura_ventana.DialogoCapturarVentana, "ShowModal",
                    return_value=wx.ID_CANCEL), \
                mock.patch.object(pagina.lst_fuentes, "SetFocus") as foco:
            self._abrir_menu_agregar(pagina, "Captura de ventana…")
        foco.assert_called_once_with()

    def test_camara_llama_a_agregar_camara_y_relee_elegiendo_la_primera(self):
        pagina = self.dialogo._pagina_fuentes
        filas = (FilaFuente("Cámara", "Cámara", True, False),
                 FilaFuente("Chat en el vídeo", "Chat en el vídeo", True,
                            False))

        def agregar(ventana, al_agregar, al_pedir_nombre=None):
            al_agregar(("Cámara",))

        with mock.patch.object(escena_agregar_fuente.agregar_camara,
                               "agregar", side_effect=agregar) as llamada, \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas) as releer:
            self._abrir_menu_agregar(pagina, "Cámara…")
        self.assertIs(llamada.call_args.args[0], self.dialogo)
        self.assertTrue(callable(llamada.call_args.args[1]))
        self.assertEqual(pagina.lst_fuentes.GetStrings(),
                         [fila.texto for fila in filas])
        self.assertEqual(pagina.fuente(), "Cámara")
        releer.assert_called_once_with("Principal")

    def test_el_cuadro_de_pantalla_vacio_avisa_y_deja_habilitado_aceptar(
            self):
        dialogo = escena_propiedades.DialogoEleccion(
            self.dialogo, "Captura de pantalla", "DialogoPantalla",
            "&Pantalla:", (), "", "No hay pantallas para capturar.")
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.aviso_vacio.GetLabel(),
                         "No hay pantallas para capturar.")
        self.assertTrue(dialogo.btn_aceptar.IsEnabled())
        self.assertIs(dialogo.FindFocus(), dialogo.btn_cancelar)

    def test_el_cuadro_de_juego_oculta_la_ventana_y_enfoca_el_modo(self):
        dialogo = escena_propiedades.DialogoJuego(
            self.dialogo, (("Champions", "champions"),),
            {"modo": "window", "ventana": "champions"})
        self.addCleanup(destruir, dialogo)
        self.assertTrue(dialogo.cho_ventana.IsShown())
        dialogo.cho_modo.SetSelection(0)
        dialogo.cho_modo.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHOICE.typeId, dialogo.cho_modo.GetId()))
        self.assertFalse(dialogo.cho_ventana.IsShown())
        self.assertTrue(dialogo.btn_aceptar.IsEnabled())

    def test_el_cuadro_de_juego_sin_ventanas_deja_habilitado_aceptar(
            self):
        dialogo = escena_propiedades.DialogoJuego(
            self.dialogo, (), {"modo": "window"})
        self.addCleanup(destruir, dialogo)
        self.assertTrue(dialogo.aviso_vacio.IsShown())
        self.assertTrue(dialogo.btn_aceptar.IsEnabled())
        dialogo.cho_modo.SetSelection(0)
        dialogo.cho_modo.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHOICE.typeId, dialogo.cho_modo.GetId()))
        self.assertFalse(dialogo.aviso_vacio.IsShown())
        self.assertTrue(dialogo.btn_aceptar.IsEnabled())

    def test_el_cuadro_de_texto_abre_con_72_y_su_rango(self):
        dialogo = escena_propiedades.DialogoTexto(self.dialogo, {})
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.spin_tamano.GetValue(), 72)
        self.assertEqual(dialogo.spin_tamano.GetMin(), 8)
        self.assertEqual(dialogo.spin_tamano.GetMax(), 300)
        self.assertIs(dialogo.FindFocus(), dialogo.txt_texto)

    def test_el_cuadro_de_archivo_avisa_si_no_existe_y_no_cierra(self):
        dialogo = escena_propiedades.DialogoArchivo(
            self.dialogo, "imagen", {"archivo": "C:/no-existe.png"})
        self.addCleanup(destruir, dialogo)
        dialogo.EndModal = mock.Mock()
        with mock.patch.object(cuadro_edicion, "anunciar") as anunciar:
            dialogo._al_aceptar(None)
        dialogo.EndModal.assert_not_called()
        anunciar.assert_called_once_with("Elige un archivo que exista.")

    def test_el_cuadro_de_pagina_tiene_su_campo_y_orden_de_tab(self):
        dialogo = escena_propiedades.DialogoArchivo(
            self.dialogo, "pagina", {"direccion": "https://ejemplo.com/"})
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.GetTitle(), "Página web")
        self.assertEqual(dialogo.txt_archivo.GetValue(),
                         "https://ejemplo.com/")
        self.assertEqual(dialogo.txt_archivo.GetName(), "Enlace o archivo")
        self.assertEqual(dialogo.btn_examinar.GetName(), "Examinar…")
        self.assertIs(dialogo.FindFocus(), dialogo.txt_archivo)
        for actual, siguiente in (
                (dialogo.txt_archivo, dialogo.btn_examinar),
                (dialogo.btn_examinar, dialogo.btn_aceptar),
                (dialogo.btn_aceptar, dialogo.btn_cancelar)):
            with self.subTest(desde=actual.GetName()):
                actual.SetFocus()
                actual.Navigate()
                self.assertIs(wx.Window.FindFocus(), siguiente)

    def test_el_cuadro_de_pagina_devuelve_la_direccion(self):
        dialogo = escena_propiedades.DialogoArchivo(
            self.dialogo, "pagina", {"direccion": "http://ejemplo.com/x"})
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo._leer(), {"direccion": "http://ejemplo.com/x"})

    def test_el_cuadro_de_pagina_avisa_si_no_es_enlace_ni_archivo(self):
        dialogo = escena_propiedades.DialogoArchivo(
            self.dialogo, "pagina", {"direccion": "ni una cosa ni otra"})
        self.addCleanup(destruir, dialogo)
        dialogo.EndModal = mock.Mock()
        with mock.patch.object(cuadro_edicion, "anunciar") as anunciar:
            dialogo._al_aceptar(None)
        dialogo.EndModal.assert_not_called()
        anunciar.assert_called_once()
        self.assertIs(dialogo.FindFocus(), dialogo.txt_archivo)

    def test_silenciar_usa_la_fuente_de_la_fila(self):
        pagina = self.dialogo._pagina_audio
        pagina._poner_filas((("Mic/Aux", False, ()),), "Mic/Aux")
        with mock.patch.object(
                escena_pagina_audio.filtros_microfono, "leer_filtros_de",
                return_value={"Mic/Aux": ()}), \
                mock.patch.object(
                    escena_pagina_audio.filtros_microfono, "leer_filtros",
                    return_value=()):
            self._marcar(pagina.chk_silenciar, True)
        self.assertIn(("alternar_silencio", "Mic/Aux"), self.gestor.llamadas)
        self.assertIn("Mic/Aux: silenciada.", self.anuncios)
        self.assertTrue(pagina.chk_silenciar.GetValue())

    def test_elegir_microfono_abre_con_el_principal(self):
        with mock.patch.object(escena_pagina_audio.gui_microfono,
                               "abrir_microfono_obs") as abrir:
            self._pulsar(self.dialogo._pagina_audio.btn_microfono)
        self.assertIs(abrir.call_args.args[0], self.principal)
        self.assertTrue(callable(abrir.call_args.kwargs["al_cerrar"]))

    def test_cerrar_con_gestor_propio_lo_cierra(self):
        with mock.patch.object(obs_ventana, "GestorPanelObs",
                               return_value=self.gestor):
            dialogo = obs_ventana.VentanaObs(None, self.principal)
        self.addCleanup(destruir, dialogo)
        dialogo._cerrar(Evento())
        self.assertIn(("cerrar",), self.gestor.llamadas)

    def test_cerrar_con_gestor_dado_no_lo_cierra(self):
        self.dialogo._cerrar(Evento())
        self.assertNotIn(("cerrar",), self.gestor.llamadas)

    def test_si_obs_no_responde_lo_dice_en_general(self):
        self.anuncios.clear()
        dialogo = self._crear(gestor=GestorFalso(fallo=True))
        self.assertEqual(
            dialogo._pagina_general.texto(),
            "OBS no está disponible. Abre OBS y elige Conectar.")
        self.assertIn("OBS no está disponible", self.anuncios)

    def test_nombres_accesibles(self):
        escena = self.dialogo._pagina_escena
        self.assertEqual(escena.lst_escenas.GetName(), "Escenas")
        self.assertEqual(escena.btn_cambiar.GetName(), "Cambiar escena")
        self.assertEqual(escena.btn_agregar.GetName(), "Agregar escena…")
        fuentes = self.dialogo._pagina_fuentes
        self.assertEqual(fuentes.lst_fuentes.GetName(), "Fuentes")
        self.assertEqual(fuentes.btn_agregar.GetName(), "Agregar fuente…")
        self.assertEqual(fuentes.btn_diseno.GetName(), "Aplicar diseño…")
        self.assertEqual(fuentes.btn_mas.GetName(), "Más acciones")
        audio = self.dialogo._pagina_audio
        self.assertEqual(audio.lst_audio.GetName(), "Fuentes de audio")
        self.assertEqual(audio.chk_silenciar.GetName(), "Silenciar")
        self.assertEqual(audio.chk_escuchar.GetName(), "Escuchar")
        self.assertEqual(audio.btn_microfono.GetName(), "Elegir micrófono…")
        self.assertEqual(audio.btn_probar.GetName(), "Probar nivel")
        self.assertEqual(audio.btn_filtros.GetName(), "Filtros…")
        self.assertEqual(self.dialogo.btn_cerrar.GetName(), "Cerrar")

    def test_orden_de_tab_de_cada_pestana(self):
        # Conectar existe oculto con OBS conectado: el orden de Tab es el de
        # lo que se ve, así que se quita de la lista y se comprueba aparte.
        self.assertFalse(self.dialogo._pagina_escena.btn_conectar.IsShown())
        self.assertEqual(
            [nombre for nombre in self._nombres(self.dialogo._pagina_escena)
             if nombre != "Conectar"], [
            "Escenas", "Cambiar escena", "Agregar escena…", "Fuentes",
            "Agregar fuente…", "Aplicar diseño…", "Más acciones"])
        self.assertEqual(self._nombres(self.dialogo._pagina_audio), [
            "Fuentes de audio", "Silenciar", "Escuchar",
            "Elegir micrófono…", "Probar nivel", "Filtros…"])
        self.assertEqual(self._nombres(self.dialogo)[-1:], ["Cerrar"])

    def test_cuadro_tamano_abre_con_el_comun_actual(self):
        dialogo = self._cuadro_tamano(25, 33)
        self.assertEqual(dialogo.GetTitle(),
                         "Tamaño y posición de la fuente")
        self.assertEqual(dialogo.cho_posicion.GetStringSelection(),
                         "Donde está ahora")
        self.assertEqual(dialogo.cho_tamano.GetStringSelection(),
                         "Un cuarto del vídeo")
        self.assertEqual(dialogo.sp_ancho.GetName(),
                         "Ancho en porcentaje del vídeo")
        self.assertEqual(dialogo.sp_alto.GetName(),
                         "Alto en porcentaje del vídeo")
        # NVDA lee el rótulo de al lado y no el nombre del contador.
        self.assertEqual(dialogo.rotulo_ancho.GetLabelText(),
                         "Ancho en porcentaje del vídeo:")
        self.assertEqual(dialogo.rotulo_alto.GetLabelText(),
                         "Alto en porcentaje del vídeo:")
        self.assertTrue(dialogo.chk_proporcion.GetValue())
        self.assertFalse(dialogo.sp_ancho.IsShown())
        self.assertFalse(dialogo.sp_alto.IsShown())
        self.assertIs(dialogo.GetDefaultItem(), dialogo.btn_aceptar)
        self.assertIs(dialogo.FindFocus(), dialogo.cho_tamano)

    def test_cuadro_tamano_personalizado_abre_con_el_porcentaje_actual(self):
        dialogo = self._cuadro_tamano(29, 69)
        self.assertEqual(dialogo.cho_tamano.GetStringSelection(),
                         "Personalizado")
        self.assertEqual(dialogo.sp_ancho.GetValue(), 29)
        self.assertEqual(dialogo.sp_alto.GetValue(), 69)
        self.assertTrue(dialogo.sp_ancho.IsShown())

    def test_elegir_personalizado_muestra_ancho(self):
        dialogo = self._cuadro_tamano(25, 33)
        dialogo.cho_tamano.SetStringSelection("Personalizado")
        self._elegir(dialogo.cho_tamano)
        self.assertTrue(dialogo.rotulo_ancho.IsShown())
        self.assertTrue(dialogo.sp_ancho.IsShown())

    def test_desmarcar_mantener_proporcion_muestra_alto(self):
        dialogo = self._cuadro_tamano(29, 69)
        self.assertFalse(dialogo.sp_alto.IsShown())
        self._marcar(dialogo.chk_proporcion, False)
        self.assertTrue(dialogo.rotulo_alto.IsShown())
        self.assertTrue(dialogo.sp_alto.IsShown())

    def test_elegir_la_mitad_del_video_devuelve_su_porcentaje(self):
        dialogo = self._cuadro_tamano(25, 33)
        dialogo.cho_tamano.SetStringSelection("La mitad del vídeo")
        self._elegir(dialogo.cho_tamano)
        self.assertFalse(dialogo.sp_ancho.IsShown())
        dialogo.EndModal = mock.Mock()
        dialogo._al_aceptar(None)
        dialogo.EndModal.assert_called_once_with(wx.ID_OK)
        self.assertEqual(dialogo.tamano_elegido(), (50, None))

    def test_aceptar_en_el_cuadro_devuelve_los_porcentajes(self):
        dialogo = self._cuadro_tamano(29, 69)
        dialogo.sp_ancho.SetValue(80)
        self._marcar(dialogo.chk_proporcion, False)
        dialogo.sp_alto.SetValue(50)
        dialogo.EndModal = mock.Mock()
        dialogo._al_aceptar(None)
        dialogo.EndModal.assert_called_once_with(wx.ID_OK)
        self.assertEqual(dialogo.tamano_elegido(), (80, 50))

    def test_aceptar_con_un_lugar_devuelve_el_anclaje(self):
        dialogo = self._cuadro_tamano(29, 69)
        dialogo.cho_posicion.SetStringSelection("Abajo a la derecha")
        dialogo.EndModal = mock.Mock()
        dialogo._al_aceptar(None)
        self.assertEqual(dialogo.anclaje_elegido(), "inferior-derecha")

    def test_cancelar_en_el_cuadro_no_devuelve_tamano(self):
        dialogo = self._cuadro_tamano()
        dialogo.EndModal = mock.Mock()
        dialogo._al_cancelar(None)
        dialogo.EndModal.assert_called_once_with(wx.ID_CANCEL)
        self.assertIsNone(dialogo.tamano_elegido())

    def test_escape_cierra_el_cuadro_sin_tamano(self):
        dialogo = self._cuadro_tamano()
        dialogo.EndModal = mock.Mock()
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = wx.WXK_ESCAPE
        dialogo.ProcessEvent(evento)
        dialogo.EndModal.assert_called_once_with(wx.ID_CANCEL)
        self.assertIsNone(dialogo.tamano_elegido())

    def test_escape_durante_el_ajuste_lo_deshace_sin_cerrar(self):
        self.dialogo.EndModal = mock.Mock()
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Chat en el vídeo")
        pagina._mover.iniciar()
        self.assertTrue(pagina._mover.en_curso)
        pagina._mover._mover(10, 0)
        self.assertFalse(pagina.acciones_fuente._pila.vacia)
        pagina._tecla_fuente(EventoTecla(wx.WXK_ESCAPE))
        self.dialogo.EndModal.assert_not_called()
        self.assertFalse(pagina._mover.en_curso)
        self.assertTrue(pagina.acciones_fuente._pila.vacia)
        self.assertIn(("posicionar", "Principal", 32, 18, 5),
                      self.gestor.llamadas)
        self.assertIn("Movimiento deshecho", self.anuncios)

    def test_los_atajos_de_la_lista_hacen_su_accion(self):
        pagina = self.dialogo._pagina_fuentes
        acciones = pagina.acciones_fuente
        self._elegir_fuente(pagina, "Juego")
        with mock.patch.object(acciones, "mostrar") as mostrar:
            pagina._tecla_fuente(EventoTecla(wx.WXK_SPACE))
        mostrar.assert_called_once_with(False)
        with mock.patch.object(acciones, "renombrar") as renombrar:
            pagina._tecla_fuente(EventoTecla(wx.WXK_F2))
        renombrar.assert_called_once_with()
        with mock.patch.object(acciones, "duplicar") as duplicar:
            pagina._tecla_fuente(EventoTecla(ord("D"), ctrl=True))
        duplicar.assert_called_once_with()
        with mock.patch.object(acciones, "eliminar") as eliminar:
            pagina._tecla_fuente(EventoTecla(wx.WXK_DELETE))
        eliminar.assert_called_once_with()
        with mock.patch.object(acciones, "deshacer") as deshacer:
            pagina._tecla_fuente(EventoTecla(ord("Z"), ctrl=True))
        deshacer.assert_called_once_with()
        with mock.patch.object(acciones, "ordenar") as ordenar:
            for codigo in (wx.WXK_HOME, wx.WXK_UP,
                           wx.WXK_DOWN, wx.WXK_END):
                pagina._tecla_fuente(EventoTecla(codigo, ctrl=True))
        self.assertEqual(
            [llamada.args[0] for llamada in ordenar.call_args_list],
            ["frente", "adelante", "atras", "fondo"])

    def test_deshacer_reaplica_el_ultimo_cambio_y_lo_anuncia(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Juego")
        self._abrir_menu_de_fuente(
            pagina, "Bloquear posición", marcada=True)
        self.gestor.llamadas.clear()
        pagina.acciones_fuente.deshacer()
        self.assertIn(("fijar", "Principal", False), self.gestor.llamadas)
        self.assertIn("Deshecho: bloqueo de Juego.", self.anuncios)

    def test_deshacer_sin_cambios_lo_dice(self):
        pagina = self.dialogo._pagina_fuentes
        pagina._tecla_fuente(EventoTecla(ord("Z"), ctrl=True))
        self.assertIn("No hay nada que deshacer.", self.anuncios)

    def test_renombrar_pide_el_nombre_y_actualiza_la_lista(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Cámara")
        filas = (FilaFuente("Cámara nueva", "Cámara nueva", True, False),)
        parche, creados = self._dialogo_de_nombre(
            ["Cámara nueva"], modulo=escena_edicion_fuente)
        with parche, \
                mock.patch.object(fuentes_obs, "renombrar") as renombrar, \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas):
            pagina.acciones_fuente.renombrar()
        self.assertEqual(creados[0].titulo, "Cambiar nombre")
        self.assertEqual(creados[0].rotulo, "&Nombre nuevo:")
        self.assertEqual(creados[0].inicial, "Cámara")
        self.assertEqual(creados[0].accion, "Cambiar &nombre")
        renombrar.assert_called_once_with(
            self.gestor, "Principal", "Cámara", "Cámara nueva")
        self.assertEqual(pagina.fuente(), "Cámara nueva")
        self.assertIn(
            "Cámara cambiada a Cámara nueva. El nombre cambia en todas las "
            "escenas que la usan.", self.anuncios)

    def test_renombrar_con_un_nombre_ocupado_no_guarda(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Cámara")
        parche, creados = self._dialogo_de_nombre(
            ["Juego"], modulo=escena_edicion_fuente)
        with parche, \
                mock.patch.object(fuentes_obs, "renombrar") as renombrar:
            pagina.acciones_fuente.renombrar()
        renombrar.assert_not_called()
        self.assertEqual(
            creados[0].intentos,
            [("Juego", "Ya hay una fuente con ese nombre.")])
        self.assertEqual(pagina.fuente(), "Cámara")

    def test_renombrar_actualiza_la_camara_guardada(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Cámara")
        filas = (FilaFuente("Cámara nueva", "Cámara nueva", True, False),)
        parche, _creados = self._dialogo_de_nombre(
            ["Cámara nueva"], modulo=escena_edicion_fuente)
        with parche, \
                mock.patch.object(fuentes_obs, "renombrar"), \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas), \
                mock.patch.object(
                    escena_edicion_fuente.preferencias_camara,
                    "recordar_cambio_de_nombre") as recordar:
            pagina.acciones_fuente.renombrar()
        recordar.assert_called_once_with(
            self.principal, "Cámara", "Cámara nueva")

    def test_eliminar_confirma_y_selecciona_la_siguiente(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Cámara")
        filas = (FilaFuente("Chat en el vídeo", "Chat en el vídeo", True,
                            False),)
        with mock.patch.object(
                pagina.acciones_fuente._edicion, "_confirmar_eliminar",
                return_value=True), \
                mock.patch.object(fuentes_obs, "eliminar") as eliminar, \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas):
            pagina.acciones_fuente.eliminar()
        eliminar.assert_called_once_with(self.gestor, "Principal", "Cámara")
        self.assertEqual(pagina.fuente(), "Chat en el vídeo")
        self.assertIn("Cámara eliminada de la escena.", self.anuncios)

    def test_eliminar_la_ultima_selecciona_la_anterior(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Juego")
        filas = (FilaFuente("Cámara", "Cámara", True, False),
                 FilaFuente("Chat en el vídeo", "Chat en el vídeo", True,
                            False))
        with mock.patch.object(
                pagina.acciones_fuente._edicion, "_confirmar_eliminar",
                return_value=True), \
                mock.patch.object(fuentes_obs, "eliminar"), \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas):
            pagina.acciones_fuente.eliminar()
        self.assertEqual(pagina.fuente(), "Chat en el vídeo")

    def test_eliminar_cancelado_no_toca_obs(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Juego")
        with mock.patch.object(
                pagina.acciones_fuente._edicion, "_confirmar_eliminar",
                return_value=False), \
                mock.patch.object(fuentes_obs, "eliminar") as eliminar:
            pagina.acciones_fuente.eliminar()
        eliminar.assert_not_called()
        self.assertEqual(pagina.fuente(), "Juego")

    def test_eliminar_pregunta_con_cancelar_por_defecto(self):
        pagina = self.dialogo._pagina_fuentes
        with mock.patch.object(
                escena_edicion_fuente.confirmar, "preguntar",
                return_value=True) as preguntar:
            self.assertTrue(
                pagina.acciones_fuente._edicion._confirmar_eliminar("Cámara"))
        preguntar.assert_called_once_with(
            pagina, "¿Eliminar Cámara de esta escena?", "Eliminar fuente",
            "&Eliminar", "&Cancelar", predeterminado_si=False,
            peligro=True)

    def test_duplicar_copia_y_selecciona_la_copia(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Juego")
        filas = (FilaFuente("Juego - copia", "Juego - copia", True, False),)
        with mock.patch.object(
                fuentes_obs, "duplicar", return_value="Juego - copia") \
                as duplicar, \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas):
            pagina.acciones_fuente.duplicar()
        duplicar.assert_called_once_with(
            self.gestor, "Principal", "Juego", tipo="",
            nombres_chat=frozenset({"Chat en el vídeo"}))
        self.assertEqual(pagina.fuente(), "Juego - copia")
        self.assertIn("Juego duplicada como Juego - copia.", self.anuncios)

    def test_duplicar_el_chat_avisa_sin_llamar_a_obs(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Chat en el vídeo")
        with mock.patch.object(fuentes_obs, "duplicar") as duplicar:
            pagina.acciones_fuente.duplicar()
        duplicar.assert_not_called()
        self.assertIn("Solo puede haber un chat en el vídeo.", self.anuncios)

    def test_cada_accion_del_menu_de_transformar_llama_a_la_suya(self):
        pagina = self.dialogo._pagina_fuentes
        for etiqueta, metodo in (
                ("Tamaño y posición…", "posicion_tamano"),
                ("Mover con flechas", "mover_con_flechas"),
                ("Centrar en el vídeo", "centrar"),
                ("Ajustar al vídeo", "ajustar"),
                ("Cubrir el vídeo", "llenar"),
                ("Voltear horizontalmente", "voltear_horizontal"),
                ("Voltear verticalmente", "voltear_vertical"),
                ("Girar a la derecha", "girar_derecha"),
                ("Girar a la izquierda", "girar_izquierda"),
                ("Restablecer tamaño y posición", "restablecer")):
            with mock.patch.object(
                    pagina.acciones_fuente, metodo) as accion:
                self._abrir_menu_de_fuente(pagina, etiqueta)
            accion.assert_called_once()

    def test_centrar_anuncia_la_accion_y_el_estado_nuevo(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Juego")
        filas = (FilaFuente(
            "Juego", "Juego", True, False, "", "en el centro",
            "la mitad del vídeo"),)
        with mock.patch.object(
                fuentes_obs, "aplicar_transformacion") as aplicar, \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas):
            pagina.acciones_fuente.centrar()
        aplicar.assert_called_once()
        self.assertIn(
            "Juego centrada. En el centro. La mitad del vídeo.",
            self.anuncios)

    def test_el_menu_muestra_los_atajos_de_cada_accion(self):
        fila = FilaFuente("Juego", "Juego", True, False)
        menu = escena_menu_fuente.menu_de_fuente(fila, mock.Mock())
        self.addCleanup(menu.Destroy)
        etiquetas = {
            item.GetItemLabelText(): item.GetItemLabel()
            for item in _items_del_menu(menu)}
        self.assertIn("\tSpace", etiquetas["Mostrar en la escena"])
        self.assertIn("\tAlt+Enter", etiquetas["Propiedades…"])
        self.assertIn("\tF2", etiquetas["Cambiar nombre…"])
        self.assertIn("\tCtrl+D", etiquetas["Duplicar"])
        self.assertIn("\tDel", etiquetas["Eliminar"])
        self.assertIn("\tCtrl+Home", etiquetas["Traer al frente"])
        self.assertIn("\tCtrl+Up", etiquetas["Traer adelante"])
        self.assertIn("\tCtrl+Down", etiquetas["Enviar atrás"])
        self.assertIn("\tCtrl+End", etiquetas["Enviar al fondo"])
        self.assertEqual(etiquetas["Eliminar"], "E&liminar\tDel")
        self.assertEqual(etiquetas["Traer adelante"],
                         "Traer a&delante\tCtrl+Up")

    def test_el_submenu_transformar_tiene_tres_separadores(self):
        fila = FilaFuente("Juego", "Juego", True, False)
        menu = escena_menu_fuente.menu_de_fuente(fila, mock.Mock())
        self.addCleanup(menu.Destroy)
        transformar = next(
            item.GetSubMenu() for item in menu.GetMenuItems()
            if item.GetItemLabelText() == "Transformar")
        separadores = sum(
            1 for item in transformar.GetMenuItems() if item.IsSeparator())
        self.assertEqual(separadores, 3)

    def test_el_submenu_transformar_no_repite_letras_de_acceso(self):
        fila = FilaFuente("Juego", "Juego", True, False)
        menu = escena_menu_fuente.menu_de_fuente(fila, mock.Mock())
        self.addCleanup(menu.Destroy)
        transformar = next(
            item.GetSubMenu() for item in menu.GetMenuItems()
            if item.GetItemLabelText() == "Transformar")
        letras = [etiqueta[etiqueta.index("&") + 1].lower()
                  for etiqueta in (item.GetItemLabel()
                                   for item in transformar.GetMenuItems())
                  if "&" in etiqueta]
        self.assertEqual(len(set(letras)), len(letras))

    def test_renombrar_el_chat_pide_el_nombre_y_lo_cambia(self):
        pagina = self.dialogo._pagina_fuentes
        self._elegir_fuente(pagina, "Chat en el vídeo")
        filas = (FilaFuente("Chat nuevo", "Chat nuevo", True, False),)
        parche, creados = self._dialogo_de_nombre(
            ["Chat nuevo"], modulo=escena_edicion_fuente)
        with parche, \
                mock.patch.object(fuentes_obs, "renombrar") as renombrar, \
                mock.patch.object(self.gestor, "filas_escena",
                                  return_value=filas):
            pagina._tecla_fuente(EventoTecla(wx.WXK_F2))
        self.assertEqual(creados[0].inicial, "Chat en el vídeo")
        self.assertEqual(creados[0].accion, "Cambiar &nombre")
        renombrar.assert_called_once_with(
            self.gestor, "Principal", "Chat en el vídeo", "Chat nuevo")
        self.assertEqual(pagina.fuente(), "Chat nuevo")
        self.assertIn(
            "Chat en el vídeo cambiada a Chat nuevo. El nombre cambia en "
            "todas las escenas que la usan.", self.anuncios)

    def test_escape_cierra(self):
        with mock.patch.object(self.dialogo, "_cerrar") as cerrar:
            self.dialogo._al_tecla(EventoTecla(wx.WXK_ESCAPE))
        cerrar.assert_called_once()

    def test_el_pie_solo_tiene_cerrar(self):
        self.assertFalse(hasattr(self.dialogo, "btn_ayuda"))
        self.assertTrue(hasattr(self.dialogo, "btn_cerrar"))

    def test_diseno_de_las_listas_de_escena_y_fuentes(self):
        escena = self.dialogo._pagina_escena
        fuentes = self.dialogo._pagina_fuentes
        self.dialogo.Layout()
        escena.Layout()
        fuentes.Layout()
        for pagina, rotulo, lista in (
                (escena, escena.rotulo_escenas, escena.lst_escenas),
                (fuentes, fuentes.rotulo_fuentes, fuentes.lst_fuentes)):
            with self.subTest(pagina=pagina.GetName()):
                rect_lista = rect_visible(lista)
                self.assertEqual(
                    rotulo.GetPosition().y + rotulo.GetSize().height,
                    rect_lista.y - 4)
                self.assertEqual(rotulo.GetPosition().x, rect_lista.x)
                self.assertEqual(rect_lista.x, 0)
        self.assertEqual(
            rect_visible(escena.lst_escenas).width, escena.FromDIP(260))
        self.assertEqual(
            fuentes.GetPosition().x, escena.FromDIP(284))
        self.assertEqual(
            rect_visible(fuentes.lst_fuentes).width,
            fuentes.GetClientSize().width)

    def test_botones_de_escena_y_fuentes_en_una_fila(self):
        escena = self.dialogo._pagina_escena
        fuentes = self.dialogo._pagina_fuentes
        self.dialogo.Layout()
        for pagina, lista, botones in (
                (escena, escena.lst_escenas,
                 (escena.btn_cambiar, escena.btn_agregar)),
                (fuentes, fuentes.lst_fuentes,
                 (fuentes.btn_agregar, fuentes.btn_diseno,
                  fuentes.btn_mas))):
            with self.subTest(pagina=pagina.GetName()):
                pagina.Layout()
                rect_lista = rect_visible(lista)
                self.assertEqual(
                    botones[0].GetPosition().y,
                    botones[-1].GetPosition().y,
                    "anchos=" + ",".join(
                        str(b.GetSize().width) for b in botones)
                    + f" panel={pagina.GetClientSize().width}")
                self.assertEqual(
                    botones[0].GetPosition().y
                    - (rect_lista.y + rect_lista.height), 12)
                for anterior, siguiente in zip(botones, botones[1:]):
                    self.assertEqual(
                        siguiente.GetPosition().x
                        - (anterior.GetPosition().x
                           + anterior.GetSize().width), 8)

    def test_orden_de_tab_de_escena_y_fuentes(self):
        escena = self.dialogo._pagina_escena
        fuentes = self.dialogo._pagina_fuentes
        for actual, esperado in (
                (escena.lst_escenas, escena.btn_cambiar),
                (escena.btn_cambiar, escena.btn_agregar),
                (escena.btn_agregar, fuentes.lst_fuentes),
                (fuentes.lst_fuentes, fuentes.btn_agregar),
                (fuentes.btn_agregar, fuentes.btn_diseno),
                (fuentes.btn_diseno, fuentes.btn_mas)):
            with self.subTest(desde=actual.GetName()):
                actual.SetFocus()
                actual.Navigate()
                self.assertIs(wx.Window.FindFocus(), esperado)


class TestGeometriaDeLosCuadros(unittest.TestCase):
    """Geometría real de los cuadros del panel de OBS, en la PC de pruebas."""

    def setUp(self):
        self.app = app_de_prueba()

    def _comprobar(self, cuadro, filas, botones, principal):
        self.addCleanup(destruir, cuadro)
        cuadro.Layout()
        ancho, alto = cuadro.GetSize()
        mensaje = f"Tamaño {ancho} x {alto}"
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO, mensaje)
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO, mensaje)
        for rotulo, control in filas:
            if control.IsShown():
                self.assertLessEqual(
                    rotulo.GetPosition().y + rotulo.GetSize().height,
                    rect_visible(control).y)
        for anterior, siguiente in zip(botones, botones[1:]):
            self.assertEqual(anterior.GetSize().width,
                             siguiente.GetSize().width)
        ultimo = botones[-1]
        panel = ultimo.GetParent()
        self.assertEqual(
            panel.GetClientSize().width - ultimo.GetPosition().x
            - ultimo.GetSize().width, formulario.MARGEN)
        self.assertEqual(
            panel.GetClientSize().height - ultimo.GetPosition().y
            - ultimo.GetSize().height, formulario.MARGEN)
        visibles = [control for _rotulo, control in filas if control.IsShown()]
        self.assertGreaterEqual(
            ultimo.GetPosition().y,
            max(rect_visible(control).y + rect_visible(control).height
                for control in visibles))
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(principal.GetBackgroundColour(), tema._T.primary)
            self.assertEqual(principal.GetForegroundColour(), tema._T.primary_t)

    def test_geometria_de_capturar_ventana(self):
        cuadro = escena_captura_ventana.DialogoCapturarVentana(
            None, (("Champions", "champions"),), "")
        self._comprobar(
            cuadro, [(cuadro.rotulo_ventana, cuadro.cho_ventana)],
            [cuadro.btn_aceptar, cuadro.btn_cancelar], cuadro.btn_aceptar)

    def test_geometria_de_capturar_pantalla(self):
        cuadro = escena_propiedades.DialogoEleccion(
            None, "Captura de pantalla", "DialogoPantalla", "&Pantalla:",
            (("HP", "hp"),), "hp", "No hay pantallas para capturar.")
        self._comprobar(
            cuadro, [(cuadro.rotulo, cuadro.lista)],
            [cuadro.btn_aceptar, cuadro.btn_cancelar], cuadro.btn_aceptar)

    def test_geometria_de_capturar_juego(self):
        cuadro = escena_propiedades.DialogoJuego(
            None, (("Champions", "champions"),),
            {"modo": "window", "ventana": "champions"})
        self._comprobar(
            cuadro, [(cuadro.rotulo_modo, cuadro.cho_modo),
                     (cuadro.rotulo_ventana, cuadro.cho_ventana)],
            [cuadro.btn_aceptar, cuadro.btn_cancelar], cuadro.btn_aceptar)

    def test_la_fila_de_ventana_deja_el_hueco_bajo_capturar(self):
        cuadro = escena_propiedades.DialogoJuego(
            None, (("Champions", "champions"),),
            {"modo": "window", "ventana": "champions"})
        self.addCleanup(destruir, cuadro)
        cuadro.Layout()
        rect = rect_visible(cuadro.cho_modo)
        self.assertEqual(
            cuadro.rotulo_ventana.GetPosition().y - (
                rect.y + rect.height),
            formulario.CONTROL_A_ETIQUETA)

    def test_la_fila_de_ancho_deja_el_hueco_bajo_tamano(self):
        cuadro = escena_tamano.TamanoFuenteDialog(None, 29, 69)
        self.addCleanup(destruir, cuadro)
        cuadro.Layout()
        rect = rect_visible(cuadro.cho_tamano)
        self.assertEqual(
            cuadro.rotulo_ancho.GetPosition().y - (
                rect.y + rect.height),
            formulario.CONTROL_A_ETIQUETA)

    def test_geometria_de_archivo(self):
        cuadro = escena_propiedades.DialogoArchivo(None, "imagen", {})
        self._comprobar(
            cuadro, [(cuadro.rotulo_archivo, cuadro.txt_archivo)],
            [cuadro.btn_aceptar, cuadro.btn_cancelar], cuadro.btn_aceptar)

    def test_geometria_de_texto(self):
        cuadro = escena_propiedades.DialogoTexto(None, {})
        self._comprobar(
            cuadro, [(cuadro.rotulo_texto, cuadro.txt_texto),
                     (cuadro.rotulo_tamano, cuadro.spin_tamano)],
            [cuadro.btn_aceptar, cuadro.btn_cancelar], cuadro.btn_aceptar)

    def test_geometria_de_tamano_y_posicion(self):
        cuadro = escena_tamano.TamanoFuenteDialog(None, 29, 69)
        self._comprobar(
            cuadro, [(cuadro.rotulo_posicion, cuadro.cho_posicion),
                     (cuadro.rotulo_tamano, cuadro.cho_tamano),
                     (cuadro.rotulo_ancho, cuadro.sp_ancho),
                     (cuadro.rotulo_alto, cuadro.sp_alto)],
            [cuadro.btn_aceptar, cuadro.btn_cancelar], cuadro.btn_aceptar)


if __name__ == "__main__":
    unittest.main()
