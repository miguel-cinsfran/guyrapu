# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del armador de controles declarados de Preferencias.

Abren ventanas. El armador crea, desde la tabla de la página, el contador y
las casillas en su orden, con el rango del catálogo y el rótulo formateado,
y deja cada control en el atributo que la fila nombra.
"""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.core.idioma import N_
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import gui_preferencias
from guyrapu.ui import preferencias_transmision
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.controles_declarados import GrupoOpcionesTexto
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, armar_controles)
from guyrapu.ui.preferencias_interfaz import (
    CONTROLES_INTERFAZ, OPCIONES_INTERFAZ, PaginaInterfaz)
from guyrapu.voice import motores
from guyrapu.voice import reproductor_pcm
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir, pagina_por_titulo)


def _tocar(casilla):
    evento = wx.CommandEvent(wx.wxEVT_CHECKBOX, casilla.GetId())
    evento.SetEventObject(casilla)
    casilla.GetEventHandler().ProcessEvent(evento)


TITULOS_SNAPSHOT = (
    "Guy",
    "Lectura",
    "Cola de lectura",
    "General",
    "Eventos del directo",
    "Aplicaciones de IA",
    "Conexión",
    "Interfaz",
    "Reproductor",
)


def _clase(control):
    if isinstance(control, wx.CheckBox):
        return "casilla"
    if isinstance(control, wx.RadioBox):
        return "grupo"
    if isinstance(control, wx.Choice):
        return "desplegable"
    if isinstance(control, (wx.SpinCtrl, wx.SpinCtrlDouble)):
        return "contador"
    if isinstance(control, wx.Slider):
        return "deslizador"
    if isinstance(control, wx.Button):
        return "boton"
    if isinstance(control, wx.ListCtrl):
        return "lista"
    return type(control).__name__


def _valor(control):
    if isinstance(control, wx.CheckBox):
        return control.GetValue()
    if isinstance(control, (wx.RadioBox, wx.Choice)):
        return control.GetStringSelection()
    if isinstance(control, (wx.SpinCtrl, wx.SpinCtrlDouble, wx.Slider)):
        return control.GetValue()
    if isinstance(control, wx.ListCtrl):
        return control.GetItemCount()
    if isinstance(control, wx.TextCtrl):
        return control.GetValue()
    return ""


def _rotulo(control):
    try:
        return control.GetLabel()
    except Exception:
        return ""


def _snapshot(pagina):
    filas = []
    for control in pagina.GetChildren():
        if not isinstance(control, (
                wx.CheckBox, wx.RadioBox, wx.Choice, wx.SpinCtrl,
                wx.SpinCtrlDouble, wx.Slider, wx.Button, wx.ListCtrl,
                wx.TextCtrl)):
            continue
        filas.append((_clase(control), _rotulo(control), control.GetName(),
                      _valor(control), bool(control.IsShown())))
    return tuple(filas)


SNAPSHOT_ESPERADO = {
    "Guy": (
        ("casilla", "&Mostrar a Guy", "Mostrar a Guy", True, True),
        ("desplegable", "", "Movimientos", "Por su cuenta y al activarlo", True),
        ("desplegable", "", "Sonidos", "Por su cuenta y al activarlo", True),
        ("casilla", "&Anunciar lo que hace por su cuenta",
         "Anunciar lo que hace por su cuenta", False, True),
        ("casilla", "&Sonido ambiente del monte", "Sonido ambiente del monte",
         False, True),
        ("deslizador", "", "Volumen del ambiente", 50, False),
    ),
    "Lectura": (
        ("grupo", "Formato de lectura", "Formato de lectura",
         "Nombre y mensaje", True),
        ("casilla", "Omitir emo&jis en la lista y al leer",
         "Omitir emojis en la lista y al leer", True, True),
        ("casilla", "Omitir e&nlaces al leer", "Omitir enlaces al leer",
         True, True),
        ("contador", "", "Longitud máxima del mensaje", 200, True),
        ("desplegable", "", "Leer los mensajes recientes con",
         "El lector de pantalla", True),
        ("casilla", "Usar atajos del chat en cual&quier aplicación",
         "Usar atajos del chat en cualquier aplicación", False, True),
        ("casilla", "&Traducir chat", "Traducir chat", False, True),
        ("desplegable", "", "Traducir", "La voz y la lista", True),
        ("desplegable", "", "Idioma original", "Completo", True),
        ("desplegable", "", "Traducir al", "Idioma de la interfaz", True),
    ),
    "Cola de lectura": (
        ("grupo", "&Estrategia de la cola", "Estrategia de la cola",
         "Descartar los más antiguos si se acumulan", True),
        ("contador", "", "Tamaño máximo de la cola", 15, True),
        ("contador", "",
         "Leer solo el nombre desde esta cantidad de mensajes en cola", 0, True),
    ),
    "General": (
        ("desplegable", "", "Idioma", "Idioma de Windows", True),
        ("casilla", "Mostrar los avisos &en pantalla",
         "Mostrar los avisos en pantalla", True, True),
        ("casilla",
         "Mostrar a&visos importantes también en un cuadro de mensaje",
         "Mostrar avisos importantes también en un cuadro de mensaje", False,
         True),
        ("casilla", "Buscar &actualizaciones al iniciar",
         "Buscar actualizaciones al iniciar", True, True),
        ("desplegable", "", "Canal de actualización", "Estable", True),
        ("casilla",
         "Preguntar antes de &salir si hay un chat conectado o una "
         "transmisión en curso",
         "Preguntar antes de salir si hay un chat conectado o una "
         "transmisión en curso", True, True),
        ("casilla", "Reproducir sonido de &inicio",
         "Reproducir sonido de inicio", True, True),
        ("casilla", "Guardar un registro &detallado para diagnosticar errores",
         "Guardar un registro detallado para diagnosticar errores", True, True),
        ("boton", "Abrir carpeta de da&tos", "Abrir carpeta de datos", "", True),
        ("boton", "E&xportar preferencias…", "Exportar preferencias", "", True),
        ("boton", "I&mportar preferencias…", "Importar preferencias", "", True),
        ("boton", "Restablecer todas las &preferencias…",
         "Restablecer todas las preferencias", "", True),
    ),
    "Eventos del directo": (
        ("lista", "", "Eventos", 11, True),
        ("desplegable", "", "Aviso para Super Chats y regalos",
         "Voz principal y sonido", True),
        ("casilla", "Agrupar ent&radas", "Agrupar entradas", True, True),
        ("contador", "", "Agrupar entradas durante, en segundos", 10, True),
        ("casilla", "Av&isar al momento la primera entrada",
         "Avisar al momento la primera entrada", True, True),
        ("casilla", "Agru&par me gusta", "Agrupar me gusta", True, True),
        ("contador", "", "Agrupar me gusta durante, en segundos", 10, True),
        ("desplegable", "", "Sonido propio de cada plataforma",
         "Solo con varios chats", True),
        ("casilla",
         "Anunciar &qué plataforma tiene cada mensaje cuando hay varios chats",
         "Anunciar qué plataforma tiene cada mensaje cuando hay varios chats",
         False, True),
    ),
    "Aplicaciones de IA": (
        ("casilla", "&Permitir que una aplicación de IA de este equipo use "
         "Guyrapu", "Permitir que una aplicación de IA de este equipo use "
         "Guyrapu", False, True),
        ("casilla", "&Solo mirar: la aplicación de IA no puede cambiar nada",
         "Solo mirar: la aplicación de IA no puede cambiar nada", False, False),
        ("desplegable", "", "Avisar los cambios de la aplicación de IA",
         "Con sonido y texto", False),
        ("casilla", "Agregar fuentes y cambiar lo que capturan mientras "
         "&transmites", "Agregar fuentes y cambiar lo que capturan mientras "
         "transmites", True, False),
        ("desplegable", "", "Aplicación de IA, no se encontró en este equipo",
         "Claude Code", True),
        ("boton", "Agregar G&uyrapu", "Agregar Guyrapu", "", True),
        ("boton", "Copiar con&figuración", "Copiar configuración", "", True),
        ("boton", "Abrir &registro de pedidos", "Abrir registro de pedidos",
         "", True),
    ),
    "Conexión": (
        ("casilla", "&Reconectar automáticamente", "Reconectar automáticamente",
         True, True),
        ("contador", "", "Espera máxima entre intentos, en segundos", 15, True),
        ("contador", "", "Número máximo de intentos", 20, True),
    ),
    "Interfaz": (
        ("contador", "", "Tamaño de letra del chat", 12, True),
        ("casilla", "Mostrar total de &Super Chats en la barra de estado",
         "Mostrar total de Super Chats en la barra de estado", True, True),
        ("casilla", "Mostrar pestaña de &información del vídeo",
         "Mostrar pestaña de información del vídeo", True, True),
        ("casilla", "Mostrar siempre la barra de &menús",
         "Mostrar siempre la barra de menús", False, True),
    ),
    "Reproductor": (
        ("casilla", "&Reproducir audio automáticamente al conectar",
         "Reproducir audio automáticamente al conectar", True, True),
        ("casilla", "Reproducir &solo el audio, sin imagen",
         "Reproducir solo el audio, sin imagen", True, True),
        ("casilla", "Mostrar &botones del reproductor",
         "Mostrar botones del reproductor", True, True),
        ("contador", "", "Tamaño máximo de la caché de vídeo, en megabytes",
         1024, True),
    ),
}


class TestSnapshotDePaginas(unittest.TestCase):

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
        for modulo, nombre, valor in (
                (motores, "listar_voces", []),
                (reproductor_pcm, "listar_salidas", []),
                (clientes_equipo, "presentes", []),
                (clientes_equipo, "estado", clientes_equipo.Resultado(
                    True, "", clientes_equipo.SIN_AGREGAR))):
            doble = mock.patch.object(modulo, nombre, return_value=valor)
            doble.start()
            self.addCleanup(doble.stop)

    def test_las_nueve_paginas_conservan_los_controles_de_fabrica(self):
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = armar_preferencias({}, *TITULOS_SNAPSHOT)
        self.addCleanup(destruir, dialogo)
        for titulo in TITULOS_SNAPSHOT:
            with self.subTest(pagina=titulo):
                panel = pagina_por_titulo(dialogo, titulo)
                actual = _snapshot(panel)
                esperado = SNAPSHOT_ESPERADO.get(titulo)
                if actual != esperado:
                    raise AssertionError(f"{titulo!r}: {actual!r}")

    def test_una_dependencia_oculta_al_abrir_muestra_y_devuelve_el_foco(self):
        dialogo = armar_preferencias({}, "Guy")
        self.addCleanup(destruir, dialogo)
        pagina = dialogo.pagina_guy
        self.assertFalse(pagina.sp_guy_volumen_ambiente.IsShown())
        pagina.chk_guy_ambiente.SetValue(True)
        _tocar(pagina.chk_guy_ambiente)
        self.assertTrue(pagina.sp_guy_volumen_ambiente.IsShown())
        with mock.patch.object(pagina.sp_guy_volumen_ambiente, "HasFocus",
                               return_value=True), \
                mock.patch.object(pagina.chk_guy_ambiente, "SetFocus") as foco:
            pagina.chk_guy_ambiente.SetValue(False)
            _tocar(pagina.chk_guy_ambiente)
        self.assertFalse(pagina.sp_guy_volumen_ambiente.IsShown())
        foco.assert_called_once_with()

    def test_guardar_lleva_formato_y_estrategia_por_la_tabla(self):
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = armar_preferencias(
                {}, "Lectura", "Cola de lectura")
        self.addCleanup(destruir, dialogo)
        dialogo.rb_formato.SetValue("mensaje_nombre")
        dialogo.rb_estrategia.SetValue("todas")
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        self.assertEqual(dialogo._config.get("formato_prefijo"),
                         "mensaje_nombre")
        self.assertEqual(dialogo._config.get("estrategia"), "todas")
        parser = config._mk_parser()
        parser.read(self.ruta / "config.ini", encoding="utf-8")
        self.assertEqual(parser.get("lectura", "formato_prefijo"),
                         "mensaje_nombre")
        self.assertEqual(parser.get("cola", "estrategia"), "todas")


class TestArmador(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.pagina = SimpleNamespace()
        self.sizer = wx.BoxSizer(wx.VERTICAL)

    def armar(self, tabla):
        armar_controles(self.pagina, self.panel, self.sizer, tabla)

    def controles(self):
        return [hijo.GetWindow() for hijo in self.sizer.GetChildren()
                if hijo.GetWindow() is not None
                and not isinstance(hijo.GetWindow(), wx.StaticText)]

    def test_contador_usa_el_rango_del_catalogo_y_el_rotulo_formateado(self):
        self.armar(CONTROLES_INTERFAZ)
        control = self.pagina.sp_fuente
        self.assertIsInstance(control, ContadorAccesible)
        self.assertEqual(control.GetMin(), 8)
        self.assertEqual(control.GetMax(), 24)
        self.assertEqual(control.GetName(), "Tamaño de letra del chat")
        rotulos = [hijo.GetLabel() for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.StaticText)]
        self.assertEqual(rotulos, ["Tamaño de &letra del chat (8 a 24):"])

    def test_casilla_usa_el_rotulo_y_no_expande(self):
        self.armar(CONTROLES_INTERFAZ)
        control = self.pagina.chk_total_sc
        self.assertIsInstance(control, wx.CheckBox)
        self.assertEqual(control.GetLabel(),
                         "Mostrar total de &Super Chats en la barra de estado")
        self.assertEqual(control.GetName(),
                         "Mostrar total de Super Chats en la barra de estado")
        elemento = next(hijo for hijo in self.sizer.GetChildren()
                        if hijo.GetWindow() is control)
        self.assertFalse(elemento.GetFlag() & wx.EXPAND)

    def test_crea_los_controles_en_el_orden_de_la_tabla(self):
        self.armar(CONTROLES_INTERFAZ)
        self.assertEqual(
            self.controles(),
            [self.pagina.sp_fuente, self.pagina.chk_total_sc,
             self.pagina.chk_metadatos, self.pagina.chk_barra_menus])

    def test_arma_desplegable_deslizador_grupo_titulo_y_nota(self):
        tabla = (
            ControlDeclarado("", "", "", N_("Sección de prueba"), "titulo"),
            ControlDeclarado(
                "cho_x", "lectura", "recientes",
                N_("Leer los mensajes &recientes con:"), "desplegable",
                opciones=(("lector", N_("El lector de pantalla")),
                          ("voz", N_("La voz de la app")))),
            ControlDeclarado("sp_x", "guy", "volumen_ambiente",
                             N_("V&olumen del ambiente:"), "deslizador"),
            ControlDeclarado(
                "rb_x", "cola", "estrategia",
                N_("&Estrategia de la cola"), "grupo",
                opciones=(("todas", N_("Leer todos los mensajes")),
                          ("limite", N_(
                              "Descartar los más antiguos si se acumulan")))),
            ControlDeclarado("chk_x", "guy", "ambiente",
                             N_("&Sonido ambiente del monte"), "casilla",
                             nota=N_("Con 0, esta opción queda desactivada.")),
        )
        self.armar(tabla)
        self.assertIsInstance(self.pagina.cho_x, wx.Choice)
        self.assertEqual(self.pagina.cho_x.GetValue(), "lector")
        self.assertEqual(self.pagina.cho_x.GetName(),
                         "Leer los mensajes recientes con")
        self.assertEqual(self.pagina.sp_x.GetMin(), 0)
        self.assertEqual(self.pagina.sp_x.GetMax(), 100)
        self.assertEqual(self.pagina.sp_x.GetValue(), 50)
        self.assertIsInstance(self.pagina.sp_x, wx.Slider)
        self.assertIsInstance(self.pagina.rb_x, GrupoOpcionesTexto)
        self.assertEqual(self.pagina.rb_x.GetLabel(), "&Estrategia de la cola")
        self.assertEqual(self.pagina.rb_x.GetValue(), "limite")
        self.pagina.rb_x.SetValue("no_existe")
        self.assertEqual(self.pagina.rb_x.GetValue(), "limite")
        self.assertEqual(self.pagina.rb_x.GetName(), "Estrategia de la cola")
        self.assertEqual(
            self.pagina.chk_x.GetLabel(), "&Sonido ambiente del monte")
        textos = [h.GetLabel() for h in self.panel.GetChildren()
                  if isinstance(h, wx.StaticText)]
        self.assertEqual(
            textos,
            ["Sección de prueba",
             "Leer los mensajes &recientes con:",
             "V&olumen del ambiente:",
             "Con 0, esta opción queda desactivada."])

    def test_tipo_desconocido_falla_y_nombra_el_atributo(self):
        tabla = (
            ControlDeclarado("chk_raro", "ui", "mostrar_metadatos",
                             N_("Mostrar pestaña de &información del vídeo"),
                             "desconocido"),
        )
        with self.assertRaises(ValueError) as error:
            self.armar(tabla)
        self.assertIn("chk_raro", str(error.exception))


class TestPaginaInterfaz(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_arma_los_cuatro_controles_y_conserva_su_tabla(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = PaginaInterfaz()
        panel = pagina.construir(marco)
        self.addCleanup(destruir, panel)
        self.assertIsInstance(pagina.sp_fuente, ContadorAccesible)
        self.assertIsInstance(pagina.chk_total_sc, wx.CheckBox)
        self.assertIsInstance(pagina.chk_metadatos, wx.CheckBox)
        self.assertIsInstance(pagina.chk_barra_menus, wx.CheckBox)
        self.assertEqual(pagina.chk_barra_menus.GetLabel(),
                         "Mostrar siempre la barra de &menús")
        self.assertEqual(pagina.chk_barra_menus.GetName(),
                         "Mostrar siempre la barra de menús")
        rotulos = [hijo.GetLabel() for hijo in panel.GetChildren()
                   if isinstance(hijo, wx.StaticText)]
        self.assertEqual(rotulos, ["Tamaño de &letra del chat (8 a 24):",
                                   "Vista previa:"])
        self.assertEqual(
            OPCIONES_INTERFAZ,
            (("sp_fuente", "ui", "tamanio_fuente_chat"),
             ("chk_total_sc", "ui", "mostrar_total_superchats"),
             ("chk_metadatos", "ui", "mostrar_metadatos"),
             ("chk_barra_menus", "ui", "barra_de_menus_fija")))


class TestPaginaConexion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_arma_los_tres_controles_y_conserva_su_tabla(self):
        from guyrapu.ui.preferencias_conexion import (
            CONTROLES_CONEXION, OPCIONES_CONEXION, PaginaConexion)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = PaginaConexion()
        panel = pagina.construir(marco)
        self.addCleanup(destruir, panel)
        self.assertIsInstance(pagina.chk_reconectar, wx.CheckBox)
        self.assertIsInstance(pagina.sp_espera_reconexion, ContadorAccesible)
        self.assertIsInstance(pagina.sp_max_intentos, ContadorAccesible)
        self.assertEqual(
            [hijo for hijo in panel.GetChildren()
             if not isinstance(hijo, wx.StaticText)],
            [pagina.chk_reconectar, pagina.sp_espera_reconexion,
             pagina.sp_max_intentos])
        self.assertEqual(pagina.chk_reconectar.GetLabel(),
                         "&Reconectar automáticamente")
        self.assertEqual(
            [hijo.GetLabel() for hijo in panel.GetChildren()
             if isinstance(hijo, wx.StaticText)],
            ["&Espera máxima entre intentos, en segundos:",
             "Número máximo de &intentos:"])
        self.assertEqual(
            (pagina.sp_espera_reconexion.GetMin(),
             pagina.sp_espera_reconexion.GetMax()), (1, 300))
        self.assertEqual(
            (pagina.sp_max_intentos.GetMin(),
             pagina.sp_max_intentos.GetMax()), (0, 100))
        self.assertTrue(all(isinstance(control, ControlDeclarado)
                            for control in CONTROLES_CONEXION))
        self.assertEqual(
            [(control.atributo, control.seccion, control.clave,
              control.tipo) for control in CONTROLES_CONEXION],
            [("chk_reconectar", "reconexion", "reconectar", "casilla"),
             ("sp_espera_reconexion", "reconexion",
              "espera_entre_intentos", "contador"),
             ("sp_max_intentos", "reconexion", "max_intentos", "contador")])
        self.assertEqual(
            OPCIONES_CONEXION,
            (("chk_reconectar", "reconexion", "reconectar"),
             ("sp_espera_reconexion", "reconexion", "espera_entre_intentos"),
             ("sp_max_intentos", "reconexion", "max_intentos")))


class TestPaginaReproductor(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_arma_los_cuatro_controles_y_conserva_su_tabla(self):
        from guyrapu.ui.preferencias_reproductor import (
            CONTROLES_REPRODUCTOR, OPCIONES_REPRODUCTOR, PaginaReproductor)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = PaginaReproductor()
        panel = pagina.construir(marco)
        self.addCleanup(destruir, panel)
        self.assertIsInstance(pagina.chk_autoplay, wx.CheckBox)
        self.assertIsInstance(pagina.chk_solo_audio, wx.CheckBox)
        self.assertIsInstance(pagina.chk_botones_rep, wx.CheckBox)
        self.assertIsInstance(pagina.sp_cache_video, ContadorAccesible)
        self.assertEqual(
            [hijo for hijo in panel.GetChildren()
             if not isinstance(hijo, wx.StaticText)],
            [pagina.chk_autoplay, pagina.chk_solo_audio,
             pagina.chk_botones_rep, pagina.sp_cache_video])
        self.assertEqual(
            [pagina.chk_autoplay.GetLabel(),
             pagina.chk_solo_audio.GetLabel(),
             pagina.chk_botones_rep.GetLabel()],
            ["&Reproducir audio automáticamente al conectar",
             "Reproducir &solo el audio, sin imagen",
             "Mostrar &botones del reproductor"])
        self.assertEqual(
            [hijo.GetLabel() for hijo in panel.GetChildren()
             if isinstance(hijo, wx.StaticText)],
            ["&Tamaño máximo de la caché de vídeo, en megabytes:"])
        self.assertEqual(
            (pagina.sp_cache_video.GetMin(),
             pagina.sp_cache_video.GetMax()), (0, 20000))
        self.assertTrue(all(isinstance(control, ControlDeclarado)
                            for control in CONTROLES_REPRODUCTOR))
        self.assertEqual(
            [(control.atributo, control.seccion, control.clave,
              control.tipo) for control in CONTROLES_REPRODUCTOR],
            [("chk_autoplay", "ui", "autoplay_reproductor", "casilla"),
             ("chk_solo_audio", "ui", "reproductor_solo_audio", "casilla"),
             ("chk_botones_rep", "ui", "mostrar_botones_reproductor",
              "casilla"),
             ("sp_cache_video", "ui", "cache_video_mb", "contador")])
        self.assertEqual(
            OPCIONES_REPRODUCTOR,
            (("chk_autoplay", "ui", "autoplay_reproductor"),
             ("chk_solo_audio", "ui", "reproductor_solo_audio"),
             ("chk_botones_rep", "ui", "mostrar_botones_reproductor"),
             ("sp_cache_video", "ui", "cache_video_mb")))


if __name__ == "__main__":
    unittest.main()
