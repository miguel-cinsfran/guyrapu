# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pseudotraducción del diálogo entero de Preferencias.

Abre ventanas. Recorre el diálogo con todas sus páginas y exige que lo único sin
envolver sea la unión de los pendientes que ya declaran las pruebas de
cada página (importados, no copiados) más los propios de este diálogo.
Cualquier texto nuevo sin envolver la pone en rojo.
"""

import ast
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.core import categorias_preferencias
from guyrapu.core import config
from guyrapu.core import idioma
from guyrapu.obs import disenos_chat
from guyrapu.translation import idiomas as idiomas_traduccion
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui import filas_ajuste
from guyrapu.ui import filas_ajuste_dibujo
from guyrapu.ui import filas_ajuste_fila
from guyrapu.ui import formulario
from guyrapu.ui import paleta
from guyrapu.ui import tema
from guyrapu.ui.skin import letra
from guyrapu.ui.tema import _T
from guyrapu.ui import gui_aplicar_preferencias
from guyrapu.ui import gui_preferencias
from guyrapu.ui import entradas_preferencias
from guyrapu.ui import preferencias_cola
from guyrapu.ui import preferencias_conexion
from guyrapu.ui import preferencias_descargas
from guyrapu.ui import preferencias_estado
from guyrapu.ui import preferencias_filtros
from guyrapu.ui import preferencias_interfaz
from guyrapu.ui import muestra_chat
from guyrapu.ui import preferencias_reproductor
from guyrapu.ui import preferencias_ia
from guyrapu.ui import preferencias_ia_clave
from guyrapu.ui import preferencias_sonidos
from guyrapu.ui import diseno_de_chat
from guyrapu.ui import preferencias_transmision
from guyrapu.ui import preferencias_voz
from guyrapu.voice import motores
from guyrapu.voice import reproductor_pcm
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.rutas_temporales import redirigir_rutas
from tests.test_preferencias_atajos import PENDIENTES_ATAJOS
from tests.test_preferencias_musica import (
    PENDIENTES_OTROS_MODULOS as PENDIENTES_MUSICA)
from tests.test_preferencias_voz import (
    PENDIENTES_OTROS_MODULOS as PENDIENTES_VOZ)
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo, rect_visible)
from tests.dobles import HiloInmediato


# Textos que arma otro módulo y aparecen en el recorrido del diálogo
# entero: no se tocan acá. Las etiquetas de la página Estado ya salen
# marcadas de `guyrapu/capture/componentes_estado.py` (etiqueta()).
PENDIENTES_PROPIOS = ()


# El aviso largo de Atajos trae saltos de línea del Wrap: se comparan los
# dos lados con los espacios normalizados.
def _normalizar(texto): return " ".join(texto.split())


class TestDialogoSinTextosSinEnvolver(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        # Nunca el Administrador de credenciales real.
        sin_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        sin_clave.start()
        self.addCleanup(sin_clave.stop)
        # Catálogo vacío: la lista muestra el aviso de lista vacía.
        catalogo_vacio = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        catalogo_vacio.start()
        self.addCleanup(catalogo_vacio.stop)

    def _dialogo(self, configuracion=None):
        # Los nombres de las salidas de audio los pone Windows y no se
        # traducen: se finge la lista vacía para mirar solo los textos propios.
        with mock.patch.object(motores, "listar_voces", return_value=[]), \
                mock.patch.object(reproductor_pcm, "listar_salidas",
                                  return_value=[]):
            dialogo = gui_preferencias.PreferenciasDialog(
                None, configuracion or {})
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            dialogo = self._dialogo()
            sin_marcar = textos_sin_marcar(dialogo)
        # Los nombres de los idiomas van en su propio idioma y no se
        # traducen: la excepción sale de `NOMBRES_IDIOMA`, no va a mano.
        esperados = (PENDIENTES_ATAJOS + PENDIENTES_MUSICA
                     + PENDIENTES_VOZ + PENDIENTES_PROPIOS
                     + tuple(nombre for _valor, nombre
                             in idioma.idiomas_disponibles()
                             if nombre in idioma.NOMBRES_IDIOMA.values())
                     + tuple(nombre for codigo, nombre
                             in idiomas_traduccion.opciones()
                             if codigo != "interfaz"))

        self.assertEqual(sorted(map(_normalizar, sin_marcar)),
                         sorted(map(_normalizar, esperados)))


class ClientePerfilesFalso:

    def __init__(self, perfiles=("Directo", "Grabar")):
        self.perfiles = list(perfiles)

    def pedir(self, tipo, datos=None, parada=None):
        return {"responseData": {"profiles": list(self.perfiles),
                                 "currentProfileName": "Directo"}}


class GestorPerfilesFalso:

    def __init__(self):
        self._cliente = ClientePerfilesFalso()
        self.cerrado = False

    def conectar(self):
        pass

    def cerrar(self):
        self.cerrado = True


class TestPaginaObsClips(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_de_prueba()
        # Nunca el OBS que esté abierto en el equipo: sus perfiles cambian la lista.
        sin_obs = mock.patch("guyrapu.obs.obs_panel.GestorPanelObs",
                             side_effect=OSError("sin OBS"))
        sin_obs.start()
        cls.addClassCleanup(sin_obs.stop)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.ruta = Path(cls.tmp.name)
        cls.parche_rutas = redirigir_rutas(cls.ruta)
        cls.parche_rutas.__enter__()
        cls.addClassCleanup(cls.parche_rutas.__exit__, None, None, None)
        cls.parche_voces = mock.patch.object(
            motores, "listar_voces", return_value=[])
        cls.parche_voces.start()
        cls.addClassCleanup(cls.parche_voces.stop)
        cls.marco = wx.Frame(None, size=(900, 680))
        cls.transmision = preferencias_transmision.PaginaTransmision(
            cls.marco, {})
        panel = cls.transmision.construir(cls.marco)
        panel.SetSize((880, 620))
        panel.Layout()
        cls.voz = preferencias_voz.PaginaVoz(cls.marco, {})
        panel = cls.voz.construir(cls.marco)
        panel.SetSize((880, 620))
        panel.Layout()

    @classmethod
    def tearDownClass(cls):
        destruir(cls.marco)
        del cls.marco
        del cls.transmision
        del cls.voz
        del cls.tmp
        del cls.ruta
        del cls.parche_rutas
        del cls.parche_voces

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _pagina_transmision(self, configuracion=None):
        marco = wx.Frame(None, size=(900, 680))
        self.addCleanup(destruir, marco)
        pagina = preferencias_transmision.PaginaTransmision(
            marco, configuracion or {})
        panel = pagina.construir(marco)
        panel.SetSize((880, 620))
        panel.Layout()
        return pagina

    def test_los_grupos_tienen_titulo_en_orden(self):
        panel = self.transmision.cho_clips.GetParent()
        titulos = [h.GetLabel() for h in panel.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and formulario.es_titulo_de_seccion(h)]
        self.assertEqual(
            titulos,
            ["Transmisión", "Clips", "Escenas", "Chat en el vídeo",
             "Conexión con OBS"])

    def test_el_orden_de_tab_sigue_el_de_los_grupos(self):
        pagina = self.transmision
        controles = (
            pagina.chk_avisar_sobrecarga, pagina.chk_titulo_estado_obs,
            pagina.cho_perfil_horizontal, pagina.cho_perfil_vertical,
            pagina.cho_perfil_grabar, pagina.cho_clips,
            pagina.chk_clips_chat, pagina.sp_clips_chat_espera,
            pagina.chk_seguir_ventana, pagina.chk_mantener_diseno,
            pagina.sp_puerto_overlay, pagina.cho_diseno_chat,
            pagina.txt_aspecto_chat, pagina.btn_renombrar_propio,
            pagina.btn_eliminar_propio,
            pagina.btn_activar_servidor_websocket_obs)
        self.assertEqual(
            [control.GetName() for control in controles],
            ["AvisarSobrecargaObs", "TituloEstadoObs",
             "Perfil para transmitir en horizontal",
             "Perfil para transmitir en vertical", "Perfil para grabar",
             "Duración de los clips", "Permitir !clip en el chat",
             "Espera entre clips del chat",
             "Captura de ventana que sigue la ventana activa",
             "Mantener diseño de la escena al aire",
             "Puerto del chat en el vídeo", "Diseño del chat en el vídeo",
             "Aspecto para el público",
             "Cambiar nombre del diseño propio", "Eliminar diseño propio",
             "Activar servidor WebSocket de OBS"])
        panel = pagina.cho_clips.GetParent()
        hijos = list(panel.GetChildren())
        posiciones = [hijos.index(control) for control in controles]
        self.assertEqual(posiciones, sorted(posiciones))

    def test_lista_de_clips_con_treinta_segundos_de_fabrica(self):
        pagina = self.transmision
        self.assertEqual(
            [pagina.cho_clips.GetString(i) for i in range(3)],
            ["Desactivados", "30 segundos", "60 segundos"])
        self.assertEqual(pagina.cho_clips.GetStringSelection(), "30 segundos")
        self.assertEqual(pagina.cho_clips.GetName(),
                         "Duración de los clips")

    def test_el_boton_administrar_voces_tiene_su_nombre(self):
        pagina = self.voz
        self.assertEqual(pagina.btn_voces.GetLabel(), "Admi&nistrar voces…")
        self.assertEqual(pagina.btn_voces.GetName(), "Administrar voces…")

    def test_la_pagina_voces_no_repite_letras_con_administrar(self):
        from tests.letras_acceso import letras_repetidas

        pagina = self.voz
        self.assertEqual(letras_repetidas(pagina._pag_voz_panel), {})

    def test_la_pagina_obs_no_repite_letras_de_acceso(self):
        from tests.letras_acceso import letras_repetidas

        pagina = self.transmision.cho_clips.GetParent()
        self.assertEqual(letras_repetidas(pagina), {})

    def test_guardar_clips_escribe_los_segundos_elegidos(self):
        pagina = self._pagina_transmision()
        pagina.cho_clips.SetSelection(2)
        guardados = {}
        pagina.guardar(
            lambda seccion, clave, valor: guardados.__setitem__(
                (seccion, clave), valor), {})
        self.assertEqual(guardados[("transmision", "clips")], "60")

    def test_clip_del_chat_activo_y_un_minuto_de_fabrica(self):
        pagina = self.transmision
        self.assertTrue(pagina.chk_clips_chat.GetValue())
        self.assertEqual(pagina.chk_clips_chat.GetLabel(),
                         "Permitir !clip en el c&hat")
        self.assertEqual(pagina.chk_clips_chat.GetName(),
                         "Permitir !clip en el chat")
        self.assertEqual(pagina.sp_clips_chat_espera.GetValue(), 1)
        self.assertEqual(pagina.sp_clips_chat_espera.GetName(),
                         "Espera entre clips del chat")

    def test_guardar_clip_del_chat_escribe_sus_dos_opciones(self):
        pagina = self._pagina_transmision()
        pagina.chk_clips_chat.SetValue(False)
        pagina.sp_clips_chat_espera.SetValue(15)
        guardados = {}
        pagina.guardar(
            lambda seccion, clave, valor: guardados.__setitem__(
                (seccion, clave), valor), {})
        self.assertEqual(guardados[("transmision", "clips_chat")], "false")
        self.assertEqual(
            guardados[("transmision", "clips_chat_espera")], "15")

    def test_seguir_la_ventana_activa_apagada_de_fabrica(self):
        pagina = self.transmision
        self.assertFalse(pagina.chk_seguir_ventana.GetValue())
        self.assertEqual(pagina.chk_seguir_ventana.GetLabel(),
                         "Captura de ventana que &sigue la ventana activa")
        self.assertEqual(
            pagina.chk_seguir_ventana.GetName(),
            "Captura de ventana que sigue la ventana activa")

    def test_guardar_seguir_la_ventana_activa_escribe_la_clave(self):
        pagina = self._pagina_transmision()
        pagina.chk_seguir_ventana.SetValue(True)
        guardados = {}
        pagina.guardar(
            lambda seccion, clave, valor: guardados.__setitem__(
                (seccion, clave), valor), {})
        self.assertEqual(
            guardados[("transmision", "seguir_ventana_activa")], "true")

    def test_mantener_el_diseno_apagado_de_fabrica(self):
        pagina = self.transmision
        self.assertFalse(pagina.chk_mantener_diseno.GetValue())
        self.assertEqual(
            pagina.chk_mantener_diseno.GetLabel(),
            "&Mantener diseño de la escena al aire")
        self.assertEqual(
            pagina.chk_mantener_diseno.GetName(),
            "Mantener diseño de la escena al aire")

    def test_guardar_mantener_el_diseno_escribe_la_clave(self):
        pagina = self._pagina_transmision()
        pagina.chk_mantener_diseno.SetValue(True)
        guardados = {}
        pagina.guardar(
            lambda seccion, clave, valor: guardados.__setitem__(
                (seccion, clave), valor), {})
        self.assertEqual(
            guardados[("transmision", "mantener_diseno")], "true")

    def test_eliminar_diseno_propio_es_boton_destructivo(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            pagina = self._pagina_transmision()
            paleta.pintar_ventana(pagina.cho_diseno_chat.GetParent())
        self.assertEqual(pagina.btn_eliminar_propio.GetForegroundColour(),
                         _T.red)
        self.assertNotEqual(
            pagina.btn_renombrar_propio.GetForegroundColour(), _T.red)

    def test_con_alto_contraste_eliminar_diseno_propio_queda_como_hoy(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            pagina = self._pagina_transmision()
            paleta.pintar_ventana(pagina.cho_diseno_chat.GetParent())
        boton = pagina.btn_eliminar_propio
        self.assertFalse(boton.UseForegroundColour())
        self.assertFalse(boton.UseBackgroundColour())

    def test_diseno_del_chat_tiene_tres_nombres_y_su_descripcion(self):
        pagina = self.transmision
        lista = pagina.cho_diseno_chat
        self.assertEqual([lista.GetString(i) for i in range(3)],
                         ["Tarjetas", "Subtítulos", "Burbujas"])
        self.assertEqual(lista.GetName(), "Diseño del chat en el vídeo")
        self.assertEqual(lista.GetStringSelection(), "Tarjetas")
        campo = pagina.txt_aspecto_chat
        self.assertEqual(campo.GetValue(),
                         disenos_chat.por_clave("tarjetas").descripcion)
        estilo = campo.GetWindowStyle()
        self.assertTrue(estilo & wx.TE_READONLY)
        self.assertTrue(estilo & wx.TE_MULTILINE)
        panel = lista.GetParent()
        hijos = list(panel.GetChildren())
        anterior = hijos[hijos.index(campo) - 1]
        self.assertIsInstance(anterior, wx.StaticText)
        self.assertNotIn("&", anterior.GetLabel())
        self.assertEqual(anterior.GetLabel().replace("&", "").rstrip(":"),
                         "Aspecto para el público")
        etiqueta = [h for h in hijos
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == "&Diseño del chat en el vídeo:"]
        self.assertEqual(len(etiqueta), 1)

    def test_diseno_del_chat_guardado_se_carga_con_su_descripcion(self):
        pagina = self._pagina_transmision({"overlay_diseno_chat": "burbujas"})
        self.assertEqual(pagina.cho_diseno_chat.GetStringSelection(), "Burbujas")
        self.assertEqual(
            pagina.txt_aspecto_chat.GetValue(),
            disenos_chat.por_clave("burbujas").descripcion)

    def test_cambiar_el_diseno_actualiza_el_aspecto_y_lo_anuncia(self):
        pagina = self._pagina_transmision()
        pagina.cho_diseno_chat.SetValue("burbujas")
        evento = wx.CommandEvent(wx.wxEVT_CHOICE,
                                 pagina.cho_diseno_chat.GetId())
        with mock.patch.object(diseno_de_chat, "anunciar") as anunciar:
            pagina.cho_diseno_chat.GetEventHandler().ProcessEvent(evento)
        descripcion = disenos_chat.por_clave("burbujas").descripcion
        self.assertEqual(pagina.txt_aspecto_chat.GetValue(), descripcion)
        anunciar.assert_called_once_with(descripcion)

    def _crear_propio(self, nombre="Azul", descripcion="Fondo azul"):
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios as propios

        clave, motivo = propios.crear(
            rutas_escena.disenos_chat_propios(), nombre, descripcion,
            "tarjetas", {"radio": 20})
        self.assertEqual(motivo, "")
        return clave

    def test_p8_los_propios_van_despues_de_los_de_fabrica_con_su_descripcion(self):
        self._crear_propio()
        pagina = self._pagina_transmision()
        lista = pagina.cho_diseno_chat
        self.assertEqual([lista.GetString(i) for i in range(lista.GetCount())],
                         ["Tarjetas", "Subtítulos", "Burbujas", "Azul"])
        lista.SetValue("propio-1")
        evento = wx.CommandEvent(wx.wxEVT_CHOICE, lista.GetId())
        lista.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(pagina.txt_aspecto_chat.GetValue(), "Fondo azul")

    def test_eleccion_texto_al_cambiar_opciones_conserva_y_devuelve_la_clave(self):
        pagina = self._pagina_transmision()
        lista = pagina.cho_diseno_chat
        lista.SetValue("subtitulos")
        lista.fijar_opciones([("propio-1", "Azul"),
                              ("subtitulos", "Subtítulos nuevos"),
                              ("tarjetas", "Tarjetas")])
        self.assertEqual(lista.GetValue(), "subtitulos")
        self.assertEqual(lista.GetStringSelection(), "Subtítulos nuevos")
        lista.SetValue("propio-1")
        self.assertEqual(lista.GetValue(), "propio-1")

    def test_p9_y_p10_renombrar_y_eliminar_un_propio(self):
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios as propios
        from guyrapu.obs import overlay_servidor
        from guyrapu.ui import confirmar, disenos_nombres

        self._crear_propio()
        pagina = self._pagina_transmision(
            {"overlay_diseno_chat": "propio-1"})
        with mock.patch.object(disenos_nombres, "pedir_nombre",
                               return_value="Celeste") as pedir, \
                mock.patch.object(preferencias_transmision, "anunciar") as anunciar:
            evento = wx.CommandEvent(wx.wxEVT_BUTTON,
                                     pagina.btn_renombrar_propio.GetId())
            pagina.btn_renombrar_propio.GetEventHandler().ProcessEvent(evento)
        pedir.assert_called_once()
        self.assertEqual(pedir.call_args.args[1], "Azul")
        self.assertEqual(pedir.call_args.args[2],
                         "Cambiar nombre del diseño propio")
        anunciar.assert_called_once_with("Nombre cambiado a Celeste")
        self.assertEqual(propios.cargar(
            rutas_escena.disenos_chat_propios())[0]["nombre"], "Celeste")
        self.assertEqual(pagina.cho_diseno_chat.GetValue(), "propio-1")
        self.assertEqual(pagina.cho_diseno_chat.GetString(3), "Celeste")

        with mock.patch.object(confirmar, "preguntar", return_value=True), \
                mock.patch.object(preferencias_transmision, "anunciar") as anunciar, \
                mock.patch.object(overlay_servidor, "cambiar_diseno") as cambiar:
            evento = wx.CommandEvent(wx.wxEVT_BUTTON,
                                     pagina.btn_eliminar_propio.GetId())
            pagina.btn_eliminar_propio.GetEventHandler().ProcessEvent(evento)
        anunciar.assert_called_once_with("Diseño Celeste eliminado")
        cambiar.assert_called_once_with("propio-1")
        self.assertEqual(propios.cargar(
            rutas_escena.disenos_chat_propios()), [])
        self.assertEqual(pagina.cho_diseno_chat.GetCount(), 3)
        self.assertEqual(pagina.cho_diseno_chat.GetStringSelection(),
                         "Tarjetas")
        self.assertEqual(pagina.txt_aspecto_chat.GetValue(),
                         disenos_chat.por_clave("tarjetas").descripcion)

    def test_p9_un_nombre_vacio_o_repetido_anuncia_el_motivo_y_no_cambia(self):
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios as propios
        from guyrapu.ui import disenos_nombres

        self._crear_propio()
        pagina = self._pagina_transmision(
            {"overlay_diseno_chat": "propio-1"})
        ruta = rutas_escena.disenos_chat_propios()
        for propuesto in ("   ", "Burbujas"):
            with self.subTest(propuesto=propuesto), \
                    mock.patch.object(disenos_nombres, "pedir_nombre",
                                      return_value=propuesto), \
                    mock.patch.object(preferencias_transmision,
                                      "anunciar") as anunciar:
                evento = wx.CommandEvent(
                    wx.wxEVT_BUTTON, pagina.btn_renombrar_propio.GetId())
                pagina.btn_renombrar_propio.GetEventHandler().ProcessEvent(
                    evento)
            anunciar.assert_called_once()
            self.assertTrue(anunciar.call_args.args[0])
            self.assertEqual(propios.cargar(ruta)[0]["nombre"], "Azul")
            self.assertEqual(pagina.cho_diseno_chat.GetStringSelection(),
                             "Azul")

    def test_p9_cancelar_eliminar_no_anuncia_ni_cambia(self):
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios as propios
        from guyrapu.obs import overlay_servidor
        from guyrapu.ui import confirmar

        self._crear_propio()
        pagina = self._pagina_transmision(
            {"overlay_diseno_chat": "propio-1"})
        with mock.patch.object(confirmar, "preguntar",
                               return_value=False), \
                mock.patch.object(preferencias_transmision,
                                  "anunciar") as anunciar, \
                mock.patch.object(overlay_servidor,
                                  "cambiar_diseno") as cambiar:
            evento = wx.CommandEvent(
                wx.wxEVT_BUTTON, pagina.btn_eliminar_propio.GetId())
            pagina.btn_eliminar_propio.GetEventHandler().ProcessEvent(evento)
        anunciar.assert_not_called()
        cambiar.assert_not_called()
        self.assertEqual(len(propios.cargar(
            rutas_escena.disenos_chat_propios())), 1)

    def test_p9_con_un_diseno_de_fabrica_anuncia_el_motivo_y_no_actua(self):
        from guyrapu.ui import confirmar, disenos_nombres

        pagina = self._pagina_transmision()
        for boton in (pagina.btn_renombrar_propio, pagina.btn_eliminar_propio):
            with self.subTest(boton=boton.GetName()), \
                    mock.patch.object(disenos_nombres, "pedir_nombre") as pedir, \
                    mock.patch.object(confirmar, "preguntar") as preguntar, \
                    mock.patch.object(preferencias_transmision,
                                      "anunciar") as anunciar:
                evento = wx.CommandEvent(wx.wxEVT_BUTTON, boton.GetId())
                boton.GetEventHandler().ProcessEvent(evento)
            pedir.assert_not_called()
            preguntar.assert_not_called()
            anunciar.assert_called_once_with(
                "Los diseños de fábrica no se pueden cambiar de nombre ni "
                "eliminar")

    def test_abrir_la_pagina_no_anuncia_el_diseno(self):
        with mock.patch.object(preferencias_transmision, "anunciar") as anunciar:
            self._pagina_transmision()
        anunciar.assert_not_called()

    def test_el_diseno_va_despues_del_puerto_y_el_aspecto_justo_despues(self):
        pagina = self.transmision
        panel = pagina.cho_diseno_chat.GetParent()
        hijos = list(panel.GetChildren())
        puerto = hijos.index(pagina.sp_puerto_overlay)
        lista = hijos.index(pagina.cho_diseno_chat)
        aspecto = hijos.index(pagina.txt_aspecto_chat)
        boton = hijos.index(pagina.btn_activar_servidor_websocket_obs)
        self.assertLess(puerto, lista)
        self.assertLess(lista, aspecto)
        self.assertLess(aspecto, boton)

    def test_perfil_para_grabar_tiene_su_nombre_y_arranca_en_el_actual(self):
        pagina = self.transmision
        self.assertEqual(pagina.cho_perfil_grabar.GetName(),
                         "Perfil para grabar")
        self.assertEqual(pagina.cho_perfil_grabar.GetCount(), 1)
        self.assertEqual(pagina.cho_perfil_grabar.GetString(0),
                         "El perfil que tenga OBS")
        self.assertEqual(pagina.cho_perfil_grabar.GetSelection(), 0)

    def test_el_perfil_guardado_se_carga_seleccionado_al_abrir(self):
        pagina = self._pagina_transmision({"perfil_grabar": "Grabar"})
        self.assertEqual(
            [pagina.cho_perfil_grabar.GetString(i)
             for i in range(pagina.cho_perfil_grabar.GetCount())],
            ["El perfil que tenga OBS", "Grabar"])
        self.assertEqual(pagina.cho_perfil_grabar.GetStringSelection(),
                         "Grabar")

    def test_los_perfiles_de_obs_se_agregan_sin_cambiar_la_seleccion(self):
        gestor = GestorPerfilesFalso()
        with mock.patch.object(
                preferencias_transmision, "_crear_hilo",
                HiloInmediato), \
                mock.patch("guyrapu.obs.obs_panel.GestorPanelObs",
                           return_value=gestor), \
                mock.patch.object(preferencias_transmision.wx, "CallAfter",
                                  lambda funcion, *args: funcion(*args)):
            pagina = self._pagina_transmision()
        self.assertEqual(
            [pagina.cho_perfil_grabar.GetString(i)
             for i in range(pagina.cho_perfil_grabar.GetCount())],
            ["El perfil que tenga OBS", "Directo", "Grabar"])
        self.assertEqual(pagina.cho_perfil_grabar.GetSelection(), 0)
        self.assertTrue(gestor.cerrado)

    def test_guardar_perfil_para_grabar_escribe_lo_elegido_y_lo_copia(self):
        gestor = GestorPerfilesFalso()
        with mock.patch.object(
                preferencias_transmision, "_crear_hilo",
                HiloInmediato), \
                mock.patch("guyrapu.obs.obs_panel.GestorPanelObs",
                           return_value=gestor), \
                mock.patch.object(preferencias_transmision.wx, "CallAfter",
                                  lambda funcion, *args: funcion(*args)):
            pagina = self._pagina_transmision()
        pagina.cho_perfil_grabar.SetStringSelection("Grabar")
        guardados = {}
        memoria = {}
        pagina.guardar(
            lambda seccion, clave, valor: guardados.__setitem__(
                (seccion, clave), valor), memoria)
        self.assertEqual(guardados[("transmision", "perfil_grabar")], "Grabar")
        self.assertEqual(memoria["perfil_grabar"], "Grabar")
        pagina.cho_perfil_grabar.SetSelection(0)
        pagina.guardar(lambda *_args: None, memoria)
        self.assertEqual(memoria["perfil_grabar"], "")

    def test_las_listas_de_transmision_tienen_nombre_y_valor_de_fabrica(self):
        pagina = self.transmision
        self.assertEqual(pagina.cho_perfil_horizontal.GetName(),
                         "Perfil para transmitir en horizontal")
        self.assertEqual(pagina.cho_perfil_vertical.GetName(),
                         "Perfil para transmitir en vertical")
        for lista in (pagina.cho_perfil_horizontal,
                      pagina.cho_perfil_vertical):
            self.assertEqual(
                [lista.GetString(i) for i in range(lista.GetCount())],
                ["El perfil que tenga OBS"])
            self.assertEqual(lista.GetSelection(), 0)

    def test_las_listas_nuevas_van_antes_de_la_de_grabar(self):
        pagina = self.transmision
        hijos = list(pagina.cho_perfil_horizontal.GetParent().GetChildren())
        self.assertLess(hijos.index(pagina.cho_perfil_horizontal),
                        hijos.index(pagina.cho_perfil_vertical))
        self.assertLess(hijos.index(pagina.cho_perfil_vertical),
                        hijos.index(pagina.cho_perfil_grabar))

    def test_los_perfiles_de_transmision_guardados_se_cargan_elegidos(self):
        pagina = self._pagina_transmision(
            {"perfil_horizontal": "Mi horizontal",
             "perfil_vertical": "Mi vertical"})
        self.assertEqual(
            pagina.cho_perfil_horizontal.GetStringSelection(), "Mi horizontal")
        self.assertEqual(
            pagina.cho_perfil_vertical.GetStringSelection(), "Mi vertical")

    def test_los_perfiles_de_obs_completan_las_tres_listas(self):
        gestor = GestorPerfilesFalso()
        with mock.patch.object(
                preferencias_transmision, "_crear_hilo",
                HiloInmediato), \
                mock.patch("guyrapu.obs.obs_panel.GestorPanelObs",
                           return_value=gestor), \
                mock.patch.object(preferencias_transmision.wx, "CallAfter",
                                  lambda funcion, *args: funcion(*args)):
            pagina = self._pagina_transmision()
        for lista in (pagina.cho_perfil_horizontal,
                      pagina.cho_perfil_vertical,
                      pagina.cho_perfil_grabar):
            self.assertEqual(
                [lista.GetString(i) for i in range(lista.GetCount())],
                ["El perfil que tenga OBS", "Directo", "Grabar"])
            self.assertEqual(lista.GetSelection(), 0)

    def test_guardar_los_perfiles_de_transmision_escribe_lo_elegido(self):
        gestor = GestorPerfilesFalso()
        with mock.patch.object(
                preferencias_transmision, "_crear_hilo",
                HiloInmediato), \
                mock.patch("guyrapu.obs.obs_panel.GestorPanelObs",
                           return_value=gestor), \
                mock.patch.object(preferencias_transmision.wx, "CallAfter",
                                  lambda funcion, *args: funcion(*args)):
            pagina = self._pagina_transmision()
        pagina.cho_perfil_horizontal.SetStringSelection("Grabar")
        pagina.cho_perfil_vertical.SetStringSelection("Directo")
        guardados = {}
        memoria = {}
        pagina.guardar(
            lambda seccion, clave, valor: guardados.__setitem__(
                (seccion, clave), valor), memoria)
        self.assertEqual(
            guardados[("transmision", "perfil_horizontal")], "Grabar")
        self.assertEqual(
            guardados[("transmision", "perfil_vertical")], "Directo")
        self.assertEqual(memoria["perfil_horizontal"], "Grabar")
        self.assertEqual(memoria["perfil_vertical"], "Directo")
        pagina.cho_perfil_horizontal.SetSelection(0)
        pagina.guardar(lambda *_args: None, memoria)
        self.assertEqual(memoria["perfil_horizontal"], "")

    def test_los_clips_estan_a_cuatro_pixeles_de_su_rotulo(self):
        pagina = self.transmision
        control = pagina.cho_clips
        panel = control.GetParent()
        panel.Layout()
        etiqueta = [h for h in panel.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == "Duración de &los clips:"][0]
        rect = rect_visible(control)
        self.assertGreater(rect.x, etiqueta.GetPosition().x)
        self.assertEqual(
            rect.x - (etiqueta.GetPosition().x
                      + etiqueta.GetSize().width),
            control.FromDIP(16))

    def test_activar_websocket_va_a_su_ancho_natural(self):
        pagina = self.transmision
        boton = pagina.btn_activar_servidor_websocket_obs
        boton.GetParent().Layout()
        self.assertEqual(boton.GetSize().width, boton.GetBestSize().width)


class TestPaginaVocesMotor(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _pagina(self, configuracion=None, voces=()):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        with mock.patch.object(motores, "listar_voces",
                               return_value=list(voces)):
            pagina = preferencias_voz.PaginaVoz(marco, configuracion or {})
            pagina.construir(marco)
        return pagina

    def test_con_un_motor_local_se_ve_el_respaldo_y_no_la_clave(self):
        pagina = self._pagina({"motor": "phonon"})
        self.assertTrue(pagina._eleven.lbl_respaldo.IsShown())
        self.assertTrue(pagina._eleven.cho_voz_respaldo.IsShown())
        self.assertFalse(pagina._eleven.txt_clave_eleven.IsShown())

    def test_con_sapi_no_se_ve_ni_el_respaldo_ni_la_clave(self):
        pagina = self._pagina({"motor": "sapi"})
        self.assertFalse(pagina._eleven.lbl_respaldo.IsShown())
        self.assertFalse(pagina._eleven.cho_voz_respaldo.IsShown())
        self.assertFalse(pagina._eleven.txt_clave_eleven.IsShown())

    def test_con_elevenlabs_se_ven_la_clave_y_el_respaldo(self):
        pagina = self._pagina({"motor": "elevenlabs"})
        self.assertTrue(pagina._eleven.txt_clave_eleven.IsShown())
        self.assertTrue(pagina._eleven.lbl_respaldo.IsShown())

    def test_una_lista_sin_voces_avisa_donde_administrarlas(self):
        cho = self._pagina({"motor": "phonon"}, voces=()).cho_voz
        self.assertEqual([cho.GetString(i) for i in range(cho.GetCount())],
                         ["(no hay voces instaladas: usa Administrar voces)"])
        self.assertTrue(cho.IsEnabled())

class TestPaginaDescargas(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        sin_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        sin_clave.start()
        self.addCleanup(sin_clave.stop)
        catalogo_vacio = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        catalogo_vacio.start()
        self.addCleanup(catalogo_vacio.stop)

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = armar_preferencias(configuracion or {}, "Descargas")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _pagina(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = preferencias_descargas.PaginaDescargasPreferencias()
        pagina.construir(marco)
        return pagina

    def test_p3_la_carpeta_ocupa_el_ancho_de_la_tarjeta_con_el_rotulo_encima(self):
        dialogo = self._dialogo()
        pagina = pagina_por_titulo(dialogo, "Descargas")
        pagina.SetSize((760, 900))
        pagina.Layout()
        control = dialogo.pagina_descargas.dir_descargas
        estado = pagina._filas_ajuste
        fila = next(f for f in estado.filas if f.control is control)
        superficie = filas_ajuste_dibujo.rect_superficie(
            pagina, estado, fila.grupo)
        margen = pagina.FromDIP(filas_ajuste.MARGEN)
        self.assertEqual(control.GetSize().width,
                         superficie.width - 2 * margen)
        rotulo = next(w for w in fila.windows
                      if isinstance(w, wx.StaticText))
        self.assertEqual(control.GetPosition().y
                         - (rotulo.GetPosition().y
                            + rotulo.GetSize().height),
                         pagina.FromDIP(formulario.ETIQUETA_A_CONTROL))
        otra = next(f for f in estado.filas
                    if f.control is dialogo.pagina_descargas.cho_descargas_plantilla)
        self.assertEqual(
            otra.control_windows[0].GetSize().width,
            superficie.width - pagina.FromDIP(
                filas_ajuste_fila.MARGEN * 3
                + filas_ajuste_fila.ANCHO_ROTULO))

    def test_pagina_descargas_tras_musica_con_nueve_controles(self):
        dialogo = self._dialogo()
        textos = [dialogo.nb.GetPageText(i)
                  for i in range(dialogo.nb.GetPageCount())]
        self.assertEqual(textos[textos.index("Música") + 1], "Descargas")
        pagina = dialogo.pagina_descargas
        self.assertEqual(
            [pagina.dir_descargas.GetName(),
             pagina.chk_descargas_numerar.GetLabel(),
             pagina.chk_descargas_carpeta_lista.GetLabel(),
             pagina.chk_descargas_preguntar.GetLabel(),
             pagina.chk_descargas_anunciar_progreso.GetLabel(),
             pagina.cho_descargas_plantilla.GetName(),
             pagina.sp_descargas_simultaneas.GetName(),
             pagina.sp_descargas_limite.GetName(),
             pagina.cho_descargas_canal.GetName()],
            ["Carpeta de descargas", "&Numerar archivos de listas",
             "Carpeta propia para cada &lista",
             "Pr&eguntar si se abre la carpeta al terminar la cola",
             "Anunciar &progreso de las descargas",
             "Nombre de los archivos",
             "Descargas simultáneas", "Límite de velocidad en MB/s",
             "Canal de actualización de yt-dlp"])
        self.assertEqual(pagina.cho_descargas_canal.GetCount(), 2)
        self.assertEqual(pagina.cho_descargas_canal.GetStringSelection(),
                         "Estable")
        self.assertEqual(pagina.cho_descargas_plantilla.GetCount(), 4)
        self.assertEqual(pagina.sp_descargas_simultaneas.GetMin(), 1)
        self.assertEqual(pagina.sp_descargas_simultaneas.GetMax(), 5)
        self.assertEqual(pagina.sp_descargas_limite.GetMax(), 1000)

    def test_preguntar_al_terminar_carga_y_guarda(self):
        texto = config._CONFIG_FALLBACK.replace(
            "[descargas]\n", "[descargas]\npreguntar_al_terminar = true\n")
        (self.ruta / "config.ini").write_text(texto, encoding="utf-8")
        pagina = self._pagina()
        self.assertEqual(pagina.chk_descargas_preguntar.GetName(),
                         "DescargasPreguntarAlTerminar")
        self.assertTrue(pagina.chk_descargas_preguntar.GetValue())
        pagina.chk_descargas_preguntar.SetValue(False)
        pagina.guardar()
        self.assertFalse(
            config.obtener_opciones_descarga()["preguntar_al_terminar"])
        pagina.chk_descargas_preguntar.SetValue(True)
        pagina.guardar()
        self.assertTrue(
            config.obtener_opciones_descarga()["preguntar_al_terminar"])

    def test_anunciar_progreso_carga_desmarcada_y_guarda(self):
        pagina = self._pagina()
        self.assertEqual(pagina.chk_descargas_anunciar_progreso.GetName(),
                         "DescargasAnunciarProgreso")
        self.assertFalse(pagina.chk_descargas_anunciar_progreso.GetValue())
        pagina.chk_descargas_anunciar_progreso.SetValue(True)
        pagina.guardar()
        self.assertTrue(
            config.obtener_opciones_descarga()["anunciar_progreso"])
        self.assertIn("anunciar_progreso = true",
                      (self.ruta / "config.ini").read_text(encoding="utf-8"))
        otro = self._pagina()
        self.assertTrue(
            otro.chk_descargas_anunciar_progreso.GetValue())

    def test_guardar_descargas_no_pierde_formato_ni_resolucion(self):
        pagina = self._pagina()
        with mock.patch.object(config, "obtener_opciones_descarga",
                               return_value={"formato": "mp4", "bitrate": 192,
                                             "resolucion": 720, "carpeta": "/vieja",
                                             "enumerar": False, "simultaneas": 2,
                                             "limite": 0, "carpeta_lista": False,
                                             "plantilla": "titulo_id"}), \
                mock.patch.object(config, "guardar_opciones_descarga") as guardar:
            pagina.dir_descargas.SetPath("/nueva")
            pagina.chk_descargas_numerar.SetValue(True)
            pagina.chk_descargas_carpeta_lista.SetValue(True)
            pagina.cho_descargas_plantilla.SetSelection(2)
            pagina.sp_descargas_simultaneas.SetValue(5)
            pagina.sp_descargas_limite.SetValue(10)
            pagina.guardar()
        escrita = guardar.call_args.args[0]
        self.assertEqual((escrita["formato"], escrita["resolucion"]), ("mp4", 720))
        self.assertEqual((escrita["carpeta"], escrita["enumerar"],
                          escrita["carpeta_lista"], escrita["plantilla"],
                          escrita["simultaneas"], escrita["limite"]),
                         ("/nueva", True, True, "canal_titulo", 5, 10))

    def test_on_guardar_llama_a_guardar_descargas_con_lo_elegido(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        pagina.dir_descargas.SetPath("/nueva")
        pagina.chk_descargas_numerar.SetValue(True)
        pagina.chk_descargas_carpeta_lista.SetValue(True)
        pagina.cho_descargas_plantilla.SetSelection(2)
        pagina.sp_descargas_simultaneas.SetValue(5)
        pagina.sp_descargas_limite.SetValue(10)
        with mock.patch.object(gui_preferencias.cfg, "guardar_opciones",
                               return_value=True), \
                mock.patch.object(gui_preferencias.cfg,
                                  "guardar_opciones_descarga") as guardar_desc, \
                mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        escrita = guardar_desc.call_args.args[0]
        self.assertEqual((escrita["carpeta"], escrita["enumerar"],
                          escrita["carpeta_lista"], escrita["plantilla"],
                          escrita["simultaneas"], escrita["limite"]),
                         ("/nueva", True, True, "canal_titulo", 5, 10))


    def test_canal_ytdlp_abre_en_diario_y_guarda_estable(self):
        texto = config._CONFIG_FALLBACK.replace(
            "[descargas]\n", "[descargas]\ncanal_ytdlp = diario\n")
        (self.ruta / "config.ini").write_text(texto, encoding="utf-8")
        pagina = self._pagina()
        self.assertEqual(pagina.cho_descargas_canal.GetStringSelection(),
                         "Diario")
        pagina.cho_descargas_canal.SetSelection(0)
        pagina.guardar()
        self.assertEqual(
            config.obtener_opciones_descarga()["canal_ytdlp"], "estable")


CATEGORIAS = [
    "General", "Interfaz", "Guy", "Sonidos", "Atajos", "Voces", "Lectura",
    "Cola de lectura", "Eventos del directo", "Filtros", "Estado (F2)",
    "Conexión", "YouTube", "TikTok", "Inteligencia artificial",
    "Aplicaciones de IA", "OBS", "Cámara", "Reproductor", "Música",
    "Descargas"]

# Lo único que puede quedar pendiente cuando solo General está construida.
CLAVES_GENERAL = {
    ("ui", "idioma"),
    ("ui", "avisos_cuadro"),
    ("ui", "avisos_pantalla"),
    ("actualizaciones", "buscar_al_iniciar"),
    ("ui", "confirmar_salida"),
    ("ui", "sonido_inicio"),
    ("diagnostico", "registro_detallado"),
    ("actualizaciones", "canal"),
}


class TestPreferenciasPerezosas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_de_prueba()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.ruta = Path(cls.tmp.name)
        (cls.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                             encoding="utf-8")
        cls.parche_rutas = redirigir_rutas(cls.ruta)
        cls.parche_rutas.__enter__()
        cls.addClassCleanup(cls.parche_rutas.__exit__, None, None, None)
        cls.parche_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        cls.parche_clave.start()
        cls.addClassCleanup(cls.parche_clave.stop)
        cls.parche_catalogo = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        cls.parche_catalogo.start()
        cls.addClassCleanup(cls.parche_catalogo.stop)
        cls.parche_voces = mock.patch.object(
            motores, "listar_voces", return_value=[])
        cls.parche_voces.start()
        cls.addClassCleanup(cls.parche_voces.stop)
        cls.dialogo = gui_preferencias.PreferenciasDialog(
            None, {}, perezosa=True)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.dialogo)
        del cls.dialogo
        del cls.tmp
        del cls.ruta
        del cls.parche_rutas
        del cls.parche_clave
        del cls.parche_catalogo
        del cls.parche_voces

    def _dialogo(self, configuracion=None):
        dialogo = gui_preferencias.PreferenciasDialog(
            None, configuracion or {}, perezosa=True)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _indice(self, dialogo, titulo):
        for i in range(dialogo.nb.GetPageCount()):
            if dialogo.nb.GetPageText(i) == titulo:
                return i
        self.fail(f"No está la categoría {titulo}")

    def test_recien_creado_solo_general_esta_construida(self):
        dialogo = self.dialogo
        textos = [dialogo.nb.GetPageText(i)
                  for i in range(dialogo.nb.GetPageCount())]
        self.assertEqual(textos, CATEGORIAS)
        libro = dialogo._libro_perezoso
        self.assertTrue(libro.construida(0))
        for i in range(1, 21):
            self.assertFalse(libro.construida(i))

    def test_las_categorias_del_dialogo_salen_de_la_tabla_comun(self):
        dialogo = self.dialogo
        textos = [dialogo.nb.GetPageText(i)
                  for i in range(dialogo.nb.GetPageCount())]
        self.assertEqual(textos, list(categorias_preferencias.CATEGORIAS))

    def test_la_muestra_del_chat_arranca_con_el_tamano_guardado(self):
        dialogo = self._dialogo({"tamanio_fuente_chat": 18})
        dialogo.nb.SetSelection(self._indice(dialogo, "Interfaz"))
        self.assertEqual(dialogo.pagina_interfaz.muestra.puntos, 18)

    def test_guardar_solo_escribe_lo_construido(self):
        dialogo = self._dialogo(
            {"motor": "sapi", "musica_carpeta": "/x", "velocidad_voz": 100})
        with mock.patch.object(gui_preferencias.cfg, "guardar_opciones",
                               return_value=True), \
                mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_sonidos.PaginaSonidos,
                                  "guardar") as guardar_sonidos, \
                mock.patch.object(
                    preferencias_descargas.PaginaDescargasPreferencias,
                    "guardar") as guardar_descargas, \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        claves = {(seccion, clave)
                  for seccion, clave, _valor in dialogo._pendientes}
        self.assertLessEqual(claves, CLAVES_GENERAL)
        self.assertEqual(dialogo._config["motor"], "sapi")
        self.assertEqual(dialogo._config["musica_carpeta"], "/x")
        self.assertEqual(dialogo._config["velocidad_voz"], 100)
        guardar_sonidos.assert_not_called()
        guardar_descargas.assert_not_called()

    def test_elegir_voces_construye_la_pagina_y_carga_sus_filas(self):
        dialogo = self._dialogo({"tono": 73})
        indice = self._indice(dialogo, "Voces")
        self.assertFalse(hasattr(dialogo, "pagina_voz"))
        dialogo.nb.SetSelection(indice)
        self.assertTrue(dialogo._libro_perezoso.construida(indice))
        self.assertEqual(dialogo.pagina_voz.sp_tono.GetValue(), 73)

    def test_construir_otra_categoria_no_recarga_las_filas_ya_cambiadas(self):
        dialogo = self._dialogo()
        casilla = dialogo.chk_confirmar_salida
        self.assertTrue(casilla.GetValue())
        casilla.SetValue(False)
        dialogo.nb.SetSelection(self._indice(dialogo, "Voces"))
        self.assertFalse(dialogo.chk_confirmar_salida.GetValue())

    def test_abrir_preferencias_en_youtube_la_elige_y_la_construye(self):
        class DialogoEspia(gui_preferencias.PreferenciasDialog):
            instancias = []

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.perezosa = kwargs.get("perezosa")
                self.__class__.instancias.append(self)

            def ShowModal(self):
                indice = self.nb.GetSelection()
                self.elegida = (self.nb.GetPageText(indice),
                                self._libro_perezoso.construida(indice))
                self.abiertas_al_mostrar = \
                    gui_aplicar_preferencias.preferencias_abiertas()
                return wx.ID_CANCEL

        with mock.patch.object(gui_preferencias, "PreferenciasDialog",
                               DialogoEspia):
            gui_preferencias.abrir_preferencias(
                None, {"idioma": "es"}, pagina="YouTube")
        dialogo = DialogoEspia.instancias[0]
        self.assertTrue(dialogo.perezosa)
        self.assertEqual(dialogo.elegida, ("YouTube", True))
        self.assertTrue(dialogo.abiertas_al_mostrar)
        self.assertFalse(gui_aplicar_preferencias.preferencias_abiertas())


class TestCasillaTeclasMultimedia(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces", return_value=[]), \
                mock.patch.object(reproductor_pcm, "listar_salidas",
                                  return_value=[]):
            dialogo = armar_preferencias(configuracion or {}, "Música")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_existe_y_viene_marcada_de_fabrica(self):
        casilla = self._dialogo().chk_musica_teclas_multimedia
        self.assertEqual(casilla.GetName(),
                         "Usar teclas multimedia del teclado")
        self.assertTrue(casilla.GetValue())

    def test_se_guarda_desmarcada(self):
        dialogo = self._dialogo()
        dialogo.chk_musica_teclas_multimedia.SetValue(False)
        en_memoria = {}
        dialogo._volcar_controles(en_memoria)
        self.assertIn(("musica", "teclas_multimedia", "false"),
                      dialogo._pendientes)
        self.assertFalse(en_memoria["musica_teclas_multimedia"])


class TestAnchoMinimoDelDialogo(unittest.TestCase):
    """El mínimo del cuadro no pasa del ancho con que abre.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        sin_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        sin_clave.start()
        self.addCleanup(sin_clave.stop)
        catalogo_vacio = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        catalogo_vacio.start()
        self.addCleanup(catalogo_vacio.stop)

    def test_el_ancho_minimo_no_pasa_del_ancho_con_que_abre(self):
        with mock.patch.object(motores, "listar_voces", return_value=[]), \
                mock.patch.object(reproductor_pcm, "listar_salidas",
                                  return_value=[]):
            dialogo = gui_preferencias.PreferenciasDialog(
                None, {}, perezosa=True)
        self.addCleanup(destruir, dialogo)
        ancho_de_fabrica = dialogo.GetSize().width
        dialogo._libro_perezoso.construir(0)
        dialogo._ajustar_minimo()
        self.assertLessEqual(dialogo.GetMinSize().width, ancho_de_fabrica)


class TestRitmoDeLasSeisPaginas(unittest.TestCase):
    """El margen y los huecos comunes se cumplen y nadie se achica.

    Abre ventanas.
    """

    PAGINAS = (
        ("Interfaz", "sp_fuente", "Tamaño de &letra del chat (8 a 24):"),
        ("Cola de lectura", "sp_cola_maxima", "Tamaño &máximo de la cola:"),
        ("Conexión", "sp_espera_reconexion",
         "&Espera máxima entre intentos, en segundos:"),
        ("Reproductor", "sp_cache_video",
         "Caché &máxima de vídeo (MB):"),
        ("Filtros", "txt_palabras",
         "&Palabras silenciadas, una por renglón:"),
    )
    TITULOS = tuple(pagina[0] for pagina in PAGINAS) + ("Estado (F2)",)

    @classmethod
    def setUpClass(cls):
        app_de_prueba()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.ruta = Path(cls.tmp.name)
        (cls.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                             encoding="utf-8")
        cls.parche_rutas = redirigir_rutas(cls.ruta)
        cls.parche_rutas.__enter__()
        cls.addClassCleanup(cls.parche_rutas.__exit__, None, None, None)
        cls.parche_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        cls.parche_clave.start()
        cls.addClassCleanup(cls.parche_clave.stop)
        cls.parche_catalogo = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        cls.parche_catalogo.start()
        cls.addClassCleanup(cls.parche_catalogo.stop)
        cls.parche_voces = mock.patch.object(
            motores, "listar_voces", return_value=[])
        cls.parche_voces.start()
        cls.addClassCleanup(cls.parche_voces.stop)
        cls.parche_salidas = mock.patch.object(
            reproductor_pcm, "listar_salidas", return_value=[])
        cls.parche_salidas.start()
        cls.addClassCleanup(cls.parche_salidas.stop)
        cls.dialogo = armar_preferencias({}, *cls.TITULOS)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.dialogo)
        del cls.dialogo
        del cls.tmp
        del cls.ruta
        del cls.parche_rutas
        del cls.parche_clave
        del cls.parche_catalogo
        del cls.parche_voces
        del cls.parche_salidas

    def test_la_muestra_va_en_el_grupo_entre_el_contador_y_la_casilla(self):
        dialogo = self.dialogo
        pagina = pagina_por_titulo(dialogo, "Interfaz")
        pagina.Layout()
        muestra = dialogo.pagina_interfaz.muestra
        self.assertIsInstance(muestra, muestra_chat.MuestraChat)
        self.assertEqual(muestra.puntos, 12)
        estado = pagina._filas_ajuste
        fila_sp = next(f for f in estado.filas
                       if f.control is dialogo.sp_fuente)
        fila_muestra = next(f for f in estado.filas
                            if f.control is muestra)
        fila_casilla = next(f for f in estado.filas
                            if f.control is dialogo.chk_total_sc)
        self.assertIs(fila_muestra.grupo, fila_sp.grupo)
        self.assertIs(fila_muestra.grupo, fila_casilla.grupo)
        grupo = fila_sp.grupo
        self.assertLess(grupo.filas.index(fila_sp),
                        grupo.filas.index(fila_muestra))
        self.assertLess(grupo.filas.index(fila_muestra),
                        grupo.filas.index(fila_casilla))
        self.assertEqual(
            fila_casilla.row_sizer.GetPosition().y - (
                muestra.GetPosition().y + muestra.GetSize().height),
            pagina.FromDIP(12))
        self.assertEqual(
            muestra.GetSize().width,
            fila_casilla.row_sizer.GetSize().width
            - 2 * pagina.FromDIP(filas_ajuste.MARGEN))

    def test_p2_la_vista_previa_lleva_rotulo_cambia_de_alto_y_queda_alineada(self):
        dialogo = self.dialogo
        pagina = pagina_por_titulo(dialogo, "Interfaz")
        original = (pagina.GetSize(), dialogo.sp_fuente.GetValue())
        self.addCleanup(pagina.SetSize, original[0])
        self.addCleanup(dialogo.sp_fuente.SetValue, original[1])
        pagina.SetSize((760, 200))
        dialogo.sp_fuente.SetValue(12)
        pagina.Layout()
        muestra = dialogo.pagina_interfaz.muestra
        rotulo = [h for h in pagina.GetChildren()
                  if isinstance(h, wx.StaticText)
                  and h.GetLabel() == "Vista previa:"]
        self.assertEqual(len(rotulo), 1)
        self.assertEqual(rotulo[0].GetForegroundColour(), tema._T.dim)
        self.assertLessEqual(rotulo[0].GetPosition().y
                             + rotulo[0].GetSize().height,
                             muestra.GetPosition().y)
        fila_sp = next(f for f in pagina._filas_ajuste.filas
                       if f.control is dialogo.sp_fuente)
        izquierda = (fila_sp.row_sizer.GetPosition().x
                     + pagina.FromDIP(filas_ajuste.MARGEN))
        derecha = (fila_sp.row_sizer.GetPosition().x
                   + fila_sp.row_sizer.GetSize().width
                   - pagina.FromDIP(filas_ajuste.MARGEN))
        self.assertEqual(muestra.GetPosition().x, izquierda)
        self.assertEqual(muestra.GetPosition().x + muestra.GetSize().width,
                         derecha)
        alturas = {}
        virtuales = {}
        for puntos in (8, 12, 24):
            dialogo.sp_fuente.SetValue(puntos)
            pagina.Layout()
            alturas[puntos] = muestra.GetMinSize().height
            virtuales[puntos] = pagina.GetVirtualSize().height
        self.assertLess(alturas[8], alturas[12])
        self.assertLess(alturas[12], alturas[24])
        self.assertLess(virtuales[8], virtuales[24])

    def test_p2_el_rotulo_de_la_vista_previa_tiene_el_fondo_de_la_tarjeta(self):
        dialogo = self.dialogo
        pagina = pagina_por_titulo(dialogo, "Interfaz")
        paleta.pintar_ventana(pagina)
        rotulo = next(h for h in pagina.GetChildren()
                      if isinstance(h, wx.StaticText)
                      and h.GetLabel() == "Vista previa:")
        self.assertEqual(rotulo.GetBackgroundColour(), _T.field)
        self.assertEqual(rotulo.GetForegroundColour(), _T.dim)

    def test_cambiar_el_contador_cambia_la_muestra_y_el_invalido_no(self):
        dialogo = self.dialogo
        self.addCleanup(dialogo.sp_fuente.SetValue,
                        dialogo.sp_fuente.GetValue())
        muestra = dialogo.pagina_interfaz.muestra
        dialogo.sp_fuente.SetValue(18)
        self.assertEqual(muestra.puntos, 18)
        alto = muestra.GetMinSize().height
        for texto in ("2", "", "30", "1a"):
            with self.subTest(texto=texto), mock.patch.object(
                    dialogo.sp_fuente, "GetTextValue", return_value=texto):
                evento = wx.CommandEvent(wx.wxEVT_TEXT,
                                         dialogo.sp_fuente.GetId())
                evento.SetEventObject(dialogo.sp_fuente)
                dialogo.sp_fuente.GetEventHandler().ProcessEvent(evento)
                self.assertEqual(muestra.puntos, 18)
        self.assertEqual(muestra.GetMinSize().height, alto)
        with mock.patch.object(dialogo.sp_fuente, "GetTextValue",
                               return_value="24"):
            evento = wx.CommandEvent(wx.wxEVT_SPINCTRL,
                                     dialogo.sp_fuente.GetId())
            evento.SetEventObject(dialogo.sp_fuente)
            dialogo.sp_fuente.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(muestra.puntos, 24)
        self.assertGreater(muestra.GetMinSize().height, alto)

    def test_la_muestra_no_entra_en_el_tab_y_los_controles_conservan_su_orden(
            self):
        dialogo = self.dialogo
        pagina = pagina_por_titulo(dialogo, "Interfaz")
        muestra = dialogo.pagina_interfaz.muestra
        self.assertFalse(muestra.AcceptsFocus())
        self.assertFalse(muestra.AcceptsFocusFromKeyboard())
        self.assertFalse(muestra.AcceptsFocusRecursively())
        enfocables = [
            hijo for hijo in pagina.GetChildren()
            if isinstance(hijo, wx.Control)
            and hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(
            enfocables,
            [dialogo.sp_fuente, dialogo.chk_total_sc,
             dialogo.chk_metadatos, dialogo.chk_barra_menus])
        self.assertNotIn(muestra, enfocables)

    def test_la_cache_de_video_es_un_contador_accesible(self):
        self.assertIsInstance(self.dialogo.sp_cache_video, ContadorAccesible)

    def test_el_rotulo_y_su_control_estan_a_cuatro_pixeles(self):
        for titulo, atributo, texto in self.PAGINAS:
            with self.subTest(pagina=titulo):
                dialogo = self.dialogo
                pagina = pagina_por_titulo(dialogo, titulo)
                control = getattr(dialogo, atributo)
                pagina.Layout()
                etiqueta = [h for h in pagina.GetChildren()
                            if isinstance(h, wx.StaticText)
                            and h.GetLabel() == texto][0]
                rect = rect_visible(control)
                if titulo == "Filtros":
                    self.assertEqual(rect.x, etiqueta.GetPosition().x)
                    self.assertEqual(
                        rect.y - (etiqueta.GetPosition().y
                                  + etiqueta.GetSize().height),
                        control.FromDIP(formulario.ETIQUETA_A_CONTROL))
                else:
                    self.assertGreater(rect.x, etiqueta.GetPosition().x)
                    self.assertEqual(
                        rect.x - (etiqueta.GetPosition().x
                                  + etiqueta.GetSize().width),
                        control.FromDIP(16))

    def test_la_etiqueta_de_estado_separa_doce_de_la_nota_y_cuatro_de_la_lista(self):
        titulo = "Estado (F2)"
        dialogo = self.dialogo
        pagina = pagina_por_titulo(dialogo, titulo)
        pagina.Layout()
        nota = [h for h in pagina.GetChildren()
                if isinstance(h, wx.StaticText) and h.GetName() == "NotaEstado"][0]
        rotulo = [h for h in pagina.GetChildren()
                  if isinstance(h, wx.StaticText)
                  and h.GetLabel() == "&Lo que dice F2:"][0]
        lista = [h for h in pagina.GetChildren()
                 if isinstance(h, wx.ListCtrl)][0]
        self.assertEqual(rotulo.GetPosition().y - (
            nota.GetPosition().y + nota.GetSize().height), 12)
        self.assertEqual(rect_visible(lista).y - (
            rotulo.GetPosition().y + rotulo.GetSize().height), 4)

    def test_el_primer_control_esta_al_margen_de_su_panel(self):
        dialogo = self.dialogo
        for titulo in self.TITULOS:
            with self.subTest(pagina=titulo):
                pagina = pagina_por_titulo(dialogo, titulo)
                pagina.Layout()
                primero = next(h for h in pagina.GetChildren()
                               if isinstance(h, wx.StaticText)
                               and h.GetLabel() == titulo)
                rect = rect_visible(primero)
                self.assertEqual(
                    (rect.x, rect.y),
                    (formulario.BORDE_LISTBOOK,
                     formulario.ENTRE_CASILLAS), titulo)

    def test_p6_el_pie_deja_12_arriba_y_12_abajo_y_sus_bordes(self):
        dialogo = self.dialogo
        dialogo.ShowWithoutActivating()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.Yield()
        panel = dialogo.btn_buscar.GetParent()
        guardar = next(
            h for h in panel.GetChildren()
            if h.GetName() == "GuardarPreferencias")
        cancelar = next(
            h for h in panel.GetChildren()
            if h.GetName() == "CancelarPreferencias")
        margen = dialogo.FromDIP(formulario.BORDE_LISTBOOK)
        cliente = panel.GetClientSize()
        self.assertEqual(
            dialogo.btn_buscar.GetPosition().y
            - (dialogo.nb.GetPosition().y + dialogo.nb.GetSize().height), 12)
        for boton in (dialogo.btn_buscar, guardar, cancelar):
            self.assertEqual(
                cliente.height - boton.GetPosition().y
                - boton.GetSize().height, 12)
        pagina = pagina_por_titulo(dialogo, "Interfaz")
        pagina.Layout()
        x_pagina = pagina.GetScreenPosition().x - dialogo.ClientToScreen(
            (0, 0)).x
        self.assertEqual(
            dialogo.btn_buscar.GetPosition().x, x_pagina + margen)
        barra = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X)
        self.assertEqual(
            cliente.width - cancelar.GetPosition().x
            - cancelar.GetSize().width, margen + barra)

    def test_ningun_control_baja_de_su_ancho_natural(self):
        dialogo = self.dialogo
        for titulo in self.TITULOS:
            pagina = pagina_por_titulo(dialogo, titulo)
            pagina.Layout()
            for control in pagina.GetChildren():
                if not isinstance(control, wx.Control):
                    continue
                with self.subTest(pagina=titulo, control=control.GetName()):
                    self.assertGreaterEqual(control.GetSize().width,
                                            control.GetBestSize().width)


class TestTituloDeLasPaginas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_de_prueba()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.ruta = Path(cls.tmp.name)
        (cls.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                             encoding="utf-8")
        cls.parche_rutas = redirigir_rutas(cls.ruta)
        cls.parche_rutas.__enter__()
        cls.addClassCleanup(cls.parche_rutas.__exit__, None, None, None)
        cls.parche_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        cls.parche_clave.start()
        cls.addClassCleanup(cls.parche_clave.stop)
        cls.parche_catalogo = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        cls.parche_catalogo.start()
        cls.addClassCleanup(cls.parche_catalogo.stop)
        cls.parche_voces = mock.patch.object(
            motores, "listar_voces", return_value=[])
        cls.parche_voces.start()
        cls.addClassCleanup(cls.parche_voces.stop)
        cls.parche_salidas = mock.patch.object(
            reproductor_pcm, "listar_salidas", return_value=[])
        cls.parche_salidas.start()
        cls.addClassCleanup(cls.parche_salidas.stop)
        cls.dialogo = gui_preferencias.PreferenciasDialog(
            None, {}, perezosa=False)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.dialogo)
        del cls.dialogo
        del cls.tmp
        del cls.ruta
        del cls.parche_rutas
        del cls.parche_clave
        del cls.parche_catalogo
        del cls.parche_voces
        del cls.parche_salidas

    def _dialogo(self, perezosa):
        dialogo = gui_preferencias.PreferenciasDialog(
            None, {}, perezosa=perezosa)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _titulo(self, pagina, texto):
        titulos = [h for h in pagina.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and h.GetLabel() == texto]
        self.assertEqual(len(titulos), 1, f"título de {texto!r}")
        return titulos[0]

    def test_p5_todas_las_notas_tienen_el_color_secundario(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                notas = []
                original = formulario.agregar_nota

                def registrar(sizer, nota):
                    notas.append(nota)
                    return original(sizer, nota)

                with mock.patch.object(formulario, "agregar_nota",
                                       side_effect=registrar):
                    dialogo = gui_preferencias.PreferenciasDialog(
                        None, {}, perezosa=False)
                self.addCleanup(destruir, dialogo)
                self.assertTrue(notas)
                for nota in notas:
                    self.assertEqual(nota.GetForegroundColour(),
                                     tema._T.dim)

    def test_cada_pagina_tiene_su_titulo_sin_pereza(self):
        dialogo = self.dialogo
        for indice in range(dialogo.nb.GetPageCount()):
            titulo = dialogo.nb.GetPageText(indice)
            with self.subTest(pagina=titulo):
                pagina = pagina_por_titulo(dialogo, titulo)
                self._titulo(pagina, titulo)

    def test_pagina_armada_con_pereza_lleva_su_titulo_y_su_forma(self):
        dialogo = self._dialogo(True)
        indice = next(i for i in range(dialogo.nb.GetPageCount())
                      if dialogo.nb.GetPageText(i) == "Interfaz")
        self.assertFalse(dialogo._libro_perezoso.construida(indice))
        dialogo.nb.SetSelection(indice)
        self.assertTrue(dialogo._libro_perezoso.construida(indice))
        pagina = pagina_por_titulo(dialogo, "Interfaz")
        titulo = self._titulo(pagina, "Interfaz")
        self.assertEqual(titulo.GetFont().GetWeight(), wx.FONTWEIGHT_BOLD)
        self.assertAlmostEqual(
            titulo.GetFont().GetFractionalPointSize(),
            letra.fuente(24, True).GetFractionalPointSize())
        self.assertEqual(titulo.GetForegroundColour(), _T.text)
        pagina.SetSize((760, 900))
        pagina.Layout()
        self.assertEqual(
            titulo.GetPosition(),
            wx.Point(formulario.BORDE_LISTBOOK, formulario.ENTRE_CASILLAS))
        contenido = [h for h in pagina.GetChildren()
                     if isinstance(h, wx.Control) and h is not titulo]
        primero = min(contenido,
                      key=lambda h: (h.GetPosition().y, h.GetPosition().x))
        rect = rect_visible(primero)
        from guyrapu.ui import filas_ajuste
        self.assertEqual(
            rect.x, formulario.BORDE_LISTBOOK + filas_ajuste.MARGEN
            + filas_ajuste.ANCHO_ROTULO + filas_ajuste.MARGEN)
        self.assertEqual(
            rect.y - (titulo.GetPosition().y + titulo.GetSize().height),
            formulario.BORDE_LISTBOOK + filas_ajuste.MARGEN_FILA)

    def test_el_titulo_no_entra_en_el_tab_ni_cambia_el_nombre_de_los_controles(self):
        dialogo = self.dialogo
        pagina = pagina_por_titulo(dialogo, "Interfaz")
        titulo = self._titulo(pagina, "Interfaz")
        self.assertFalse(titulo.AcceptsFocus())
        self.assertFalse(titulo.AcceptsFocusFromKeyboard())
        enfocables = [h for h in pagina.GetChildren()
                      if isinstance(h, wx.Control)
                      and h.AcceptsFocusFromKeyboard()]
        self.assertNotIn(titulo, enfocables)
        self.assertEqual(dialogo.pagina_interfaz.sp_fuente.GetName(),
                         "Tamaño de letra del chat")
        self.assertEqual(
            dialogo.pagina_interfaz.chk_total_sc.GetName(),
            "Mostrar total de Super Chats en la barra de estado")
        self.assertEqual(
            dialogo.pagina_interfaz.chk_metadatos.GetName(),
            "Mostrar pestaña de información del vídeo")


class TestCuadroSinPaginasPropias(unittest.TestCase):
    def test_el_cuadro_no_tiene_metodos_de_pagina(self):
        arbol = ast.parse(
            Path(gui_preferencias.__file__).read_text(encoding="utf-8"))
        cuadro = next(n for n in arbol.body
                      if isinstance(n, ast.ClassDef)
                      and n.name == "PreferenciasDialog")
        metodos = [n.name for n in cuadro.body
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and n.name.startswith("_pag_")]
        self.assertEqual([], metodos)

    def test_las_seis_paginas_se_registran_con_externa(self):
        arbol = ast.parse(
            Path(entradas_preferencias.__file__).read_text(encoding="utf-8"))
        registradas = {
            nodo.args[0].value: nodo.args[1].id
            for nodo in ast.walk(arbol)
            if (isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Name)
                and nodo.func.id == "externa" and len(nodo.args) >= 2
                and isinstance(nodo.args[0], ast.Constant)
                and isinstance(nodo.args[1], ast.Name))}
        for atributo, clase in (
                ("pagina_interfaz", preferencias_interfaz.PaginaInterfaz),
                ("pagina_cola", preferencias_cola.PaginaCola),
                ("pagina_conexion", preferencias_conexion.PaginaConexion),
                ("pagina_reproductor", preferencias_reproductor.PaginaReproductor),
                ("pagina_estado", preferencias_estado.PaginaEstado),
                ("pagina_filtros", preferencias_filtros.PaginaFiltros)):
            with self.subTest(atributo=atributo):
                self.assertEqual(registradas.get(atributo), clase.__name__)
                self.assertTrue(callable(clase.construir))


if __name__ == "__main__":
    unittest.main()
