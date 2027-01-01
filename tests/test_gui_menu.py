# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prueba de equivalencia de la barra de menú.

Construye el menú con el mismo doble de frame que usan las pruebas de
`test_gui.py` (mocks de `wx.Menu` y `wx.MenuBar`, sin ventanas) y comprueba
la lista completa de (menú, etiqueta, id, tipo) en orden, con los submenús
atribuidos a su título. La lista se fijó contra el código anterior a mover
`_build_menubar` a `gui_menu.construir_menu`: entra por
`VentanaPrincipal._build_menubar`, que ahora delega, así que pasa igual antes y
después sin tocarla.
"""

import sys
import types
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from tests.letras_acceso import _letra_de_acceso, ingles
from tests.pseudo_prueba import con_pseudo
from tests.ventanas_prueba import app_de_prueba, destruir
from guyrapu.ui import chat_acciones
from guyrapu.ui import gui
from guyrapu.ui import gui_menu
from guyrapu.ui import menu_obs
from guyrapu.ui.gui_menu import FILTROS


def _construir_lista(accel=None, con_frame=False, ruta_obs=""):
    """Llama a `_build_menubar` con dobles y devuelve la lista ordenada."""
    barra = []

    def crear_menu(*args, **kwargs):
        menu = mock.MagicMock()
        menu._entradas = []

        def _item(tipo, args):
            if len(args) >= 2 and isinstance(args[1], str):
                etiqueta = args[1]
                identificador = args[0]
            else:
                etiqueta = args[0] if args and isinstance(args[0], str) else repr(args)
                identificador = args[0] if args else None
            menu._entradas.append((tipo, etiqueta, identificador))
            item = mock.Mock()
            item._etiqueta = etiqueta
            return item

        def _sub(sub, titulo, *args, **kwargs):
            menu._entradas.append(("submenu", titulo, sub))
            return mock.Mock()

        menu.Append.side_effect = lambda *args: _item("normal", args)
        menu.AppendRadioItem.side_effect = lambda *args: _item("radio", args)
        menu.AppendCheckItem.side_effect = lambda *args: _item("check", args)
        menu.AppendSubMenu.side_effect = _sub
        menu.AppendSeparator.side_effect = (
            lambda *args: menu._entradas.append(("sep", "---", None)))
        return menu

    def crear_barra(*args, **kwargs):
        barra_mock = mock.MagicMock()

        def anexar(menu, titulo):
            barra.append((titulo, menu))
            return True

        barra_mock.Append.side_effect = anexar
        return barra_mock

    frame = mock.Mock()
    frame._chat_acciones = chat_acciones.AccionesChat(
        mock.Mock(), mock.Mock(), mock.Mock(), {}, lambda: None, frame)
    frame._accel.return_value = ""
    if accel is not None:
        frame._accel.side_effect = accel
    frame._config = {"mostrar_botones_reproductor": True}
    with mock.patch.object(gui.wx, "Menu", side_effect=crear_menu), \
            mock.patch.object(gui.wx, "MenuBar", side_effect=crear_barra), \
            mock.patch.object(menu_obs.obs_lanzador, "ruta_obs",
                              return_value=ruta_obs):
        gui.VentanaPrincipal._build_menubar(frame)
    lista = []
    for titulo, menu in barra:
        for tipo, etiqueta, dato in menu._entradas:
            if tipo == "sep":
                lista.append((titulo, "---", None, "sep"))
            elif tipo == "submenu":
                lista.append((titulo, etiqueta, None, "submenu"))
                for stipo, setiqueta, sid in dato._entradas:
                    lista.append((etiqueta, setiqueta, sid, stipo))
            else:
                lista.append((titulo, etiqueta, dato, tipo))
    if con_frame:
        return [titulo for titulo, _ in barra], lista, frame
    return [titulo for titulo, _ in barra], lista


class _MarcoMenu:
    """Marco oculto con lo mínimo que pide `construir_menu`."""

    def __init__(self, pausado=False):
        from guyrapu.core.config import todos_los_atajos_default

        self._real = wx.Frame(None)
        self._config = {
            "mostrar_botones_reproductor": True,
            "avisar_sobrecarga": True,
            "grabar_al_transmitir": False,
            "musica_aleatorio": False,
        }
        defaults = todos_los_atajos_default()
        self._accel = lambda accion: (
            "\t" + gui._fmt_accel(defaults[accion])
            if defaults.get(accion) else "")
        self._worker = SimpleNamespace(esta_pausado=lambda: pausado)
        self._chat_acciones = types.SimpleNamespace(
            fi_items=[], _aplicar_filtro=lambda _indice: None,
            _copiar_enlace_directo=lambda: None)

    def __getattr__(self, _nombre):
        return lambda *_args, **_kwargs: None

    def GetMenuBar(self):
        return self._real.GetMenuBar()

    def SetMenuBar(self, barra):
        return self._real.SetMenuBar(barra)

    def Bind(self, *args, **kwargs):
        return self._real.Bind(*args, **kwargs)

    def Destroy(self):
        self._real.Destroy()

    def _bind_menu(self, item, fn, *args):
        self._real.Bind(wx.EVT_MENU,
                        lambda _evento: wx.CallAfter(fn, *args), item)

    def _sincronizar_pausa(self):
        gui.VentanaPrincipal._sincronizar_pausa(self)


def _letras_repetidas(barra):
    """Cada letra de acceso repetida en un menú o submenú, con su dueño."""
    fallas = []

    def revisar(menu, nombre):
        vistas = {}
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            etiqueta = item.GetItemLabelText()
            letra = _letra_de_acceso(item.GetItemLabel())
            if letra:
                if letra in vistas:
                    fallas.append(
                        f"{nombre}: «{letra}» en «{vistas[letra]}» "
                        f"y «{etiqueta}»")
                else:
                    vistas[letra] = etiqueta
            if item.IsSubMenu():
                revisar(item.GetSubMenu(), f"{nombre} > {etiqueta}")

    for indice in range(barra.GetMenuCount()):
        revisar(barra.GetMenu(indice), barra.GetMenuLabel(indice))
    titulos = {}
    for indice in range(barra.GetMenuCount()):
        crudo = barra.GetMenuLabel(indice)
        letra = _letra_de_acceso(crudo)
        if not letra:
            continue
        if letra in titulos:
            fallas.append(f"barra: «{letra}» en «{titulos[letra]}» y "
                          f"«{crudo}»")
        else:
            titulos[letra] = crudo
    return fallas


class TestLetrasDeAccesoMenuReal(unittest.TestCase):
    """La barra real no repite letras, en español, en inglés y en pausa."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def test_sin_letras_repetidas_en_los_cuatro_casos(self):
        for codigo in ("es", "en"):
            contexto = ingles() if codigo == "en" else nullcontext()
            with contexto:
                for pausado in (False, True):
                    with self.subTest(idioma=codigo, pausado=pausado):
                        marco = _MarcoMenu(pausado=pausado)
                        self.addCleanup(destruir, marco._real)
                        with mock.patch.object(
                                menu_obs.obs_lanzador, "ruta_obs",
                                return_value="C:/OBS/obs64.exe"):
                            gui_menu.construir_menu(marco)
                        self.assertEqual(
                            [], _letras_repetidas(marco.GetMenuBar()))


class TestCableadoMenuNavegar(unittest.TestCase):
    """Cada entrada de Navegar llama a la acción que hacía en Ver."""

    def _navegar(self):
        etiquetas = {}

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()

            def agregar(*args):
                item = mock.Mock()
                item._etiqueta = args[-1]
                etiquetas[item._etiqueta] = item
                return item

            menu.Append.side_effect = agregar
            menu.AppendSeparator.side_effect = lambda: None
            return menu

        frame = mock.Mock()
        frame._accel.return_value = ""
        with mock.patch.object(gui.wx, "Menu", side_effect=crear_menu):
            gui_menu._construir_menu_navegar(frame, mock.Mock())
        manejadores = {}
        for llamada in frame.Bind.call_args_list:
            item = llamada.args[2]
            manejadores[getattr(item, "_etiqueta", "")] = llamada.args[1]
        return frame, etiquetas, manejadores

    def test_cada_entrada_llama_a_su_accion(self):
        frame, _etiquetas, manejadores = self._navegar()
        for etiqueta in (
                "Región &siguiente\tF6", "Región &anterior\tShift+F6",
                "Ir a co&nexión", "Ir a la &lista del panel actual",
                "Ir al &chat del directo", "Ir a co&mentarios",
                "Ir al &reproductor"):
            with self.subTest(etiqueta=etiqueta):
                self.assertIn(etiqueta, manejadores)
                manejadores[etiqueta](None)
        frame._navegar_region.assert_has_calls(
            [mock.call(1), mock.call(-1)])
        frame._ir_region.assert_has_calls(
            [mock.call(gui.REG_CONEXION), mock.call(gui.REG_REPRODUCTOR)])
        frame._ir_lista.assert_called_once_with()
        frame._ir_pestana.assert_has_calls(
            [mock.call(gui.PAG_CHAT), mock.call(gui.PAG_COMENTARIOS)])

    def test_sin_conexion_guarda_las_seis_entradas_que_se_apagan(self):
        frame, etiquetas, _manejadores = self._navegar()
        self.assertEqual(
            frame._mi_navegar_conexion,
            [etiquetas["Región &siguiente\tF6"],
             etiquetas["Región &anterior\tShift+F6"],
             etiquetas["Ir a la &lista del panel actual"],
             etiquetas["Ir al &chat del directo"],
             etiquetas["Ir a co&mentarios"],
             etiquetas["Ir al &reproductor"]])
        self.assertNotIn(etiquetas["Ir a co&nexión"],
                         frame._mi_navegar_conexion)


class TestCableadoAnunciosVoz(unittest.TestCase):
    """Los anuncios de Voz y sus diez recientes conservan su acción."""

    def test_cada_anuncio_llama_a_su_accion(self):
        etiquetas = {}

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()

            def agregar(*args):
                item = mock.Mock()
                item._etiqueta = args[-1]
                etiquetas[item._etiqueta] = item
                return item

            menu.Append.side_effect = agregar
            menu.AppendCheckItem.side_effect = agregar
            menu.AppendSubMenu.return_value = mock.Mock()
            menu.AppendSeparator.side_effect = lambda: None
            return menu

        frame = mock.Mock()
        frame._accel.return_value = ""
        with mock.patch.object(gui.wx, "Menu", side_effect=crear_menu):
            gui_menu._construir_menu_voz(frame, mock.Mock())
        enlaces = {
            llamada.args[0]: llamada.args[1:]
            for llamada in frame._bind_menu.call_args_list}
        estado = etiquetas["Anunciar &estado"]
        autor = etiquetas["Anunciar autor del último &mensaje"]
        self.assertEqual(enlaces[estado], (frame._anunciar_estado,))
        self.assertEqual(enlaces[autor], (frame._anunciar_autor,))


class TestEquivalenciaMenu(unittest.TestCase):

    def test_orden_de_menus(self):
        titulos, _ = _construir_lista()
        self.assertEqual(
            ["&Archivo", "Na&vegar", "&Chat", "Vo&z", "&Reproductor",
             "&Transmisión", "&OBS", "&Interacción", "&Música",
             "Inteligencia arti&ficial", "&Herramientas", "A&yuda"],
            titulos)

    def test_contenido_completo_en_orden(self):
        _, lista = _construir_lista()
        ANY = gui.wx.ID_ANY
        self.assertEqual([
            ("&Archivo", "&Conectar", ANY, "normal"),
            ("&Archivo", "&Desconectar", ANY, "normal"),
            ("&Archivo", "Copiar &enlace del directo", ANY, "normal"),
            ("&Archivo", "---", None, "sep"),
            ("&Archivo", "&Historial de directos…", ANY, "normal"),
            ("&Archivo", "---", None, "sep"),
            ("&Archivo", "&Salir\tAlt+F4", gui.wx.ID_EXIT, "normal"),
            ("Na&vegar", "Región &siguiente\tF6", ANY, "normal"),
            ("Na&vegar", "Región &anterior\tShift+F6", ANY, "normal"),
            ("Na&vegar", "---", None, "sep"),
            ("Na&vegar", "Ir a co&nexión", ANY, "normal"),
            ("Na&vegar", "Ir a la &lista del panel actual", ANY, "normal"),
            ("Na&vegar", "Ir al &chat del directo", ANY, "normal"),
            ("Na&vegar", "Ir a co&mentarios", ANY, "normal"),
            ("Na&vegar", "Ir al &reproductor", ANY, "normal"),
            ("&Chat", "&Enviar mensaje al chat del directo",
             ANY, "normal"),
            ("&Chat", "---", None, "sep"),
            ("&Chat", "&Filtro de mensajes", None, "submenu"),
            ("&Filtro de mensajes", "Todos", ANY, "radio"),
            ("&Filtro de mensajes", "Solo texto", ANY, "radio"),
            ("&Filtro de mensajes", "Super Chats", ANY, "radio"),
            ("&Filtro de mensajes", "Membresías", ANY, "radio"),
            ("&Filtro de mensajes", "Avisos", ANY, "radio"),
            ("&Filtro de mensajes", "Comandos", ANY, "radio"),
            ("&Chat", "&Buscar en el chat…", ANY, "normal"),
            ("&Chat", "&Participación en el chat…", ANY, "normal"),
            ("&Chat", "&Traducir chat", ANY, "check"),
            ("Vo&z", "&Pausar lectura", ANY, "normal"),
            ("Vo&z", "&Detener voz", ANY, "normal"),
            ("Vo&z", "&Vaciar cola de lectura", ANY, "normal"),
            ("Vo&z", "---", None, "sep"),
            ("Vo&z", "Anunciar &estado", ANY, "normal"),
            ("Vo&z", "Anunciar autor del último &mensaje", ANY, "normal"),
            ("Vo&z", "Mensajes recientes del &chat", None, "submenu"),
            ("Mensajes recientes del &chat", "Leer el último mensaje del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 2 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 3 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 4 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 5 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 6 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 7 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 8 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 9 desde el final del chat", ANY, "normal"),
            ("Mensajes recientes del &chat", "Leer el mensaje 10 desde el final del chat", ANY, "normal"),
            ("Vo&z", "---", None, "sep"),
            ("Vo&z", "S&ilenciar lectura", ANY, "check"),
            ("Vo&z", "Silenciar s&onidos", ANY, "check"),
            ("Vo&z", "---", None, "sep"),
            ("Vo&z", "Subi&r velocidad de la voz", ANY, "normal"),
            ("Vo&z", "Bajar ve&locidad de la voz", ANY, "normal"),
            ("Vo&z", "&Subir volumen de la voz", ANY, "normal"),
            ("Vo&z", "&Bajar volumen de la voz", ANY, "normal"),
            ("Vo&z", "S&ubir tono de la voz", ANY, "normal"),
            ("Vo&z", "Bajar &tono de la voz", ANY, "normal"),
            ("Vo&z", "---", None, "sep"),
            ("Vo&z", "&Administrar voces…", ANY, "normal"),
            ("&Reproductor", "&Reproducir o pausar", ANY, "normal"),
            ("&Reproductor", "R&etroceder 1 minuto", ANY, "normal"),
            ("&Reproductor", "&Avanzar 1 minuto", ANY, "normal"),
            ("&Reproductor", "&Ir al directo", ANY, "normal"),
            ("&Reproductor", "De&tener reproducción", ANY, "normal"),
            ("&Reproductor", "&Silenciar o activar audio", ANY, "normal"),
            ("&Reproductor", "Pantalla &completa", ANY, "normal"),
            ("&Reproductor", "Ca&lidad del vídeo", None, "submenu"),
            ("Ca&lidad del vídeo", "Automática", ANY, "radio"),
            ("Ca&lidad del vídeo", "1080p", ANY, "radio"),
            ("Ca&lidad del vídeo", "720p", ANY, "radio"),
            ("Ca&lidad del vídeo", "480p", ANY, "radio"),
            ("Ca&lidad del vídeo", "360p", ANY, "radio"),
            ("Ca&lidad del vídeo", "240p", ANY, "radio"),
            ("Ca&lidad del vídeo", "144p", ANY, "radio"),
            ("&Reproductor", "---", None, "sep"),
            ("&Reproductor", "Descargar este &vídeo…", ANY, "normal"),
            ("&Reproductor", "---", None, "sep"),
            ("&Reproductor", "S&ubir volumen del reproductor", ANY, "normal"),
            ("&Reproductor", "&Bajar volumen del reproductor", ANY, "normal"),
            ("&Reproductor", "---", None, "sep"),
            ("&Reproductor", "M&ostrar vídeo", ANY, "check"),
            ("&Reproductor", "Mostrar botones en &pantalla", ANY, "check"),
            ("&Transmisión", "Transm&itir en directo…", ANY, "normal"),
            ("&Transmisión", "Re&stream…", ANY, "normal"),
            ("&Transmisión", "&Grabar también al transmitir", ANY, "check"),
            ("&OBS", "Insta&lar OBS…", ANY, "normal"),
            ("&OBS", "Panel de &OBS…", ANY, "normal"),
            ("&OBS", "Mos&trar OBS", ANY, "normal"),
            ("&OBS", "C&errar OBS", ANY, "normal"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "Iniciar o detener g&rabación", ANY, "normal"),
            ("&OBS", "Pa&usar o reanudar grabación", ANY, "normal"),
            ("&OBS", "Guardar cl&ip", ANY, "normal"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "Volver a aplicar el &diseño", ANY, "normal"),
            ("&OBS", "Descri&bir escena de OBS", ANY, "normal"),
            ("&OBS", "Silenciar &micrófono de OBS", ANY, "check"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "Mo&strar u ocultar la cámara", ANY, "normal"),
            ("&OBS", "Anunciar en&cuadre de cámara", ANY, "normal"),
            ("&OBS", "A&visar si el rostro queda fuera del encuadre", ANY, "check"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "&Avisar si OBS se sobrecarga", ANY, "check"),
            ("&Interacción", "&Abrir Interacción…", ANY, "normal"),
            ("&Interacción", "Probar sin &directo…", ANY, "normal"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción", "&Mensajes automáticos…", ANY, "normal"),
            ("&Interacción", "&Comandos del chat…", ANY, "normal"),
            ("&Interacción", "Es&tilos del vídeo…", ANY, "normal"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción", "Modo pánic&o", ANY, "check"),
            ("&Interacción", "Silencia&r medios", ANY, "check"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción", "&Pausar cola del vídeo", ANY, "check"),
            ("&Interacción", "Omitir m&ensaje del vídeo", ANY, "normal"),
            ("&Interacción", "Vaciar co&la del vídeo", ANY, "normal"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción", "Pa&usar comandos", ANY, "check"),
            ("&Interacción", "Acti&var mensajes automáticos", ANY, "check"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción", "Cerrar e&ncuesta", ANY, "normal"),
            ("&Interacción", "Leer si&guiente pregunta", ANY, "normal"),
            ("&Interacción", "E&stado de la interacción", ANY, "normal"),
            ("&Música", "&Elegir música…", ANY, "normal"),
            ("&Música", "---", None, "sep"),
            ("&Música", "Reproducir o &pausar", ANY, "normal"),
            ("&Música", "&Siguiente canción", ANY, "normal"),
            ("&Música", "Canción &anterior", ANY, "normal"),
            ("&Música", "Subir &volumen", ANY, "normal"),
            ("&Música", "&Bajar volumen", ANY, "normal"),
            ("&Música", "Anunciar &canción actual", ANY, "normal"),
            ("&Música", "Avanzar 10 segu&ndos", ANY, "normal"),
            ("&Música", "Re&troceder 10 segundos", ANY, "normal"),
            ("&Música", "---", None, "sep"),
            ("&Música", "Silenciar &música", ANY, "check"),
            ("&Música", "&Detener música", ANY, "normal"),
            ("&Música", "&Orden aleatorio", ANY, "check"),
            ("&Música", "Cambiar &repetición", ANY, "normal"),
            ("Inteligencia arti&ficial", "Preguntar a la &IA sobre la imagen…", ANY, "normal"),
            ("Inteligencia arti&ficial", "Consul&ta rápida a la IA", ANY, "normal"),
            ("&Herramientas", "&Buscar en Guyrapu…", ANY, "normal"),
            ("&Herramientas", "A&visos recientes…", ANY, "normal"),
            ("&Herramientas", "---", None, "sep"),
            ("&Herramientas", "Administrador de &descargas…", ANY, "normal"),
            ("&Herramientas", "&Actualizar yt-dlp…", ANY, "normal"),
            ("&Herramientas", "---", None, "sep"),
            ("&Herramientas", "&Preferencias…", ANY, "normal"),
            ("A&yuda", "Manual de &uso\tF1", ANY, "normal"),
            ("A&yuda", "&Novedades", ANY, "normal"),
            ("A&yuda", "Asistente de &configuración inicial…", ANY, "normal"),
            ("A&yuda", "&Guía de configuración de la API", ANY, "normal"),
            ("A&yuda", "&Licencias de las voces", ANY, "normal"),
            ("A&yuda", "---", None, "sep"),
            ("A&yuda", "&Marcar incidencia", ANY, "normal"),
            ("A&yuda", "Informar de un &problema…", ANY, "normal"),
            ("A&yuda", "Abrir carpeta de &registros", ANY, "normal"),
            ("A&yuda", "---", None, "sep"),
            ("A&yuda", "&Buscar actualizaciones…", ANY, "normal"),
            ("A&yuda", "&Acerca de…", gui.wx.ID_ABOUT, "normal"),
        ], lista)

    def test_cada_filtro_del_menu_aplica_su_indice(self):
        _titulos, _lista, frame = _construir_lista(con_frame=True)
        enlaces = [llamada.args[2] for llamada in frame._bind_menu.call_args_list
                   if llamada.args[1] == frame._chat_acciones._aplicar_filtro]
        self.assertEqual(enlaces, list(range(len(FILTROS))))

    def test_la_casilla_de_traduccion_nace_apagada(self):
        _titulos, _lista, frame = _construir_lista(con_frame=True)
        frame.mi_traducir_chat.Check.assert_called_once_with(False)

    def test_transmision_sin_letras_de_acceso_repetidas(self):
        _, lista = _construir_lista()
        letras = [texto[texto.index("&") + 1].lower()
                  for menu, texto, _dato, _tipo in lista
                  if menu == "&Transmisión" and texto != "---"
                  and "&" in texto]
        self.assertEqual(len(letras), len(set(letras)))


class TestMenuAyudaDocumentos(unittest.TestCase):
    """Manual y Novedades abren el HTML del idioma en uso."""

    def _ayuda(self):
        from guyrapu.ui import gui_menu

        items = {}

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()

            def crear_item(*args):
                etiqueta = args[1] if len(args) > 1 else args[0]
                item = mock.Mock()
                item._etiqueta = etiqueta
                items[etiqueta] = item
                return item

            menu.Append.side_effect = crear_item
            return menu

        frame = mock.Mock()
        frame._accel.return_value = ""
        with mock.patch.object(gui.wx, "Menu", side_effect=crear_menu):
            gui_menu._construir_menu_ayuda(frame, mock.Mock())
        return frame, items

    def _manejador(self, frame, etiqueta):
        for llamada in frame.Bind.call_args_list:
            item = llamada.args[2] if len(llamada.args) > 2 else None
            if getattr(item, "_etiqueta", "") == etiqueta:
                return llamada.args[1]
        raise AssertionError(f"no se enlazó {etiqueta}")

    def test_cada_comando_abre_su_documento_en_el_idioma_en_uso(self):
        from guyrapu.ui import gui_menu

        def documento(nombre, idioma):
            return Path(f"C:/app/docs/{idioma}/{nombre}.html")

        with mock.patch.object(gui_menu, "idioma_actual", return_value="en"), \
                mock.patch.object(gui_menu.paths, "documento",
                                  side_effect=documento) as ruta, \
                mock.patch.object(gui_menu.os, "startfile") as abrir:
            frame, _items = self._ayuda()
            self._manejador(frame, "Manual de &uso\tF1")(None)
            self._manejador(frame, "&Novedades")(None)

        self.assertEqual([llamada.args for llamada in ruta.call_args_list],
                         [("MANUAL", "en"), ("CHANGELOG", "en")])
        self.assertEqual([llamada.args[0] for llamada in abrir.call_args_list],
                         [str(Path("C:/app/docs/en/MANUAL.html")),
                          str(Path("C:/app/docs/en/CHANGELOG.html"))])

    def test_licencias_de_las_voces_abre_la_direccion_publicada(self):
        from guyrapu.ui import gui_menu

        with mock.patch.object(gui_menu.webbrowser, "open") as abrir:
            frame, _items = self._ayuda()
            self._manejador(frame, "&Licencias de las voces")(None)

        abrir.assert_called_once_with(
            "https://github.com/miguel-cinsfran/guyrapu-contenido/"
            "blob/main/LICENCIAS.txt")

    def test_si_no_se_puede_abrir_muestra_el_error_en_un_cuadro(self):
        from guyrapu.ui import gui_menu

        with mock.patch.object(gui_menu, "idioma_actual", return_value="es"), \
                mock.patch.object(gui_menu.paths, "documento",
                                  return_value=Path("x.html")), \
                mock.patch.object(gui_menu.os, "startfile",
                                  side_effect=OSError("sin navegador")), \
                mock.patch.object(gui_menu.confirmar, "avisar") as cuadro:
            frame, _items = self._ayuda()
            self._manejador(frame, "&Novedades")(None)

        cuadro.assert_called_once()
        self.assertIn("sin navegador", cuadro.call_args.args[1])
        self.assertEqual(cuadro.call_args.args[2], "Novedades")


class TestMenuMusica(unittest.TestCase):
    """El menú Música con sus elementos y sus atajos a la vista."""

    def _entradas(self):
        from guyrapu.core import config as cfg

        def accel(accion):
            valor = cfg.ATAJOS_DEFAULTS.get(accion, "")
            return ("\t" + gui._fmt_accel(valor)) if valor else ""

        _, lista = _construir_lista(accel)
        return [fila for fila in lista if fila[0] == "&Música"]

    def test_trece_elementos_en_orden_con_atajos(self):
        ANY = gui.wx.ID_ANY
        self.assertEqual([
            ("&Música", "&Elegir música…\tCtrl+Shift+M", ANY, "normal"),
            ("&Música", "---", None, "sep"),
            ("&Música", "Reproducir o &pausar\tCtrl+Alt+Space", ANY, "normal"),
            ("&Música", "&Siguiente canción\tCtrl+Alt+Right", ANY, "normal"),
            ("&Música", "Canción &anterior\tCtrl+Alt+Left", ANY, "normal"),
            ("&Música", "Subir &volumen\tCtrl+Alt+Up", ANY, "normal"),
            ("&Música", "&Bajar volumen\tCtrl+Alt+Down", ANY, "normal"),
            ("&Música", "Anunciar &canción actual\tCtrl+Alt+T", ANY, "normal"),
            ("&Música", "Avanzar 10 segu&ndos\tCtrl+Alt+Shift+Right",
             ANY, "normal"),
            ("&Música", "Re&troceder 10 segundos\tCtrl+Alt+Shift+Left",
             ANY, "normal"),
            ("&Música", "---", None, "sep"),
            ("&Música", "Silenciar &música\tCtrl+Alt+M", ANY, "check"),
            ("&Música", "&Detener música\tCtrl+Alt+D", ANY, "normal"),
            ("&Música", "&Orden aleatorio\tCtrl+Alt+A", ANY, "check"),
            ("&Música", "Cambiar &repetición\tCtrl+Alt+R", ANY, "normal"),
        ], self._entradas())


class TestMenuInteraccionEnDirecto(unittest.TestCase):
    """La parte En directo del menú Interacción, con sus atajos a la vista."""

    def _entradas(self):
        from guyrapu.core import config as cfg

        def accel(accion):
            valor = cfg.ATAJOS_DEFAULTS.get(accion, "")
            return ("\t" + gui._fmt_accel(valor)) if valor else ""

        _, lista = _construir_lista(accel)
        return [fila for fila in lista if fila[0] == "&Interacción"]

    def test_diez_elementos_en_orden_con_su_atajo(self):
        ANY = gui.wx.ID_ANY
        self.assertEqual([
            ("&Interacción", "&Abrir Interacción…\tCtrl+Shift+A",
             ANY, "normal"),
            ("&Interacción", "Probar sin &directo…", ANY, "normal"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción", "&Mensajes automáticos…", ANY, "normal"),
            ("&Interacción", "&Comandos del chat…", ANY, "normal"),
            ("&Interacción", "Es&tilos del vídeo…", ANY, "normal"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción",
             "Modo pánic&o\tCtrl+Alt+Shift+Q", ANY, "check"),
            ("&Interacción",
             "Silencia&r medios\tCtrl+Alt+Shift+M", ANY, "check"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción",
             "&Pausar cola del vídeo\tCtrl+Alt+Shift+P", ANY, "check"),
            ("&Interacción",
             "Omitir m&ensaje del vídeo\tCtrl+Alt+Shift+S",
             ANY, "normal"),
            ("&Interacción",
             "Vaciar co&la del vídeo\tCtrl+Alt+Shift+V", ANY, "normal"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción",
             "Pa&usar comandos\tCtrl+Alt+Shift+C", ANY, "check"),
            ("&Interacción",
             "Acti&var mensajes automáticos\tCtrl+Alt+Shift+A",
             ANY, "check"),
            ("&Interacción", "---", None, "sep"),
            ("&Interacción",
             "Cerrar e&ncuesta\tCtrl+Alt+Shift+E", ANY, "normal"),
            ("&Interacción",
             "Leer si&guiente pregunta\tCtrl+Alt+Shift+R", ANY, "normal"),
            ("&Interacción",
             "E&stado de la interacción\tCtrl+Alt+Shift+I", ANY, "normal"),
        ], self._entradas())

    def test_la_letra_no_se_repite_en_el_menu(self):
        letras = [texto[texto.index("&") + 1].lower()
                  for _menu, texto, _dato, _tipo in self._entradas()
                  if texto != "---" and "&" in texto]
        self.assertEqual(len(letras), len(set(letras)))


class TestProbarSinDirecto(unittest.TestCase):
    """El comando del menú abre la ventana solo cuando no hay directo."""

    def test_el_elemento_existe_y_con_conexion_dice_el_motivo(self):
        from guyrapu.ui import ensayo_ventana

        _, lista, frame = _construir_lista(con_frame=True)
        self.assertIn(
            ("&Interacción", "Probar sin &directo…", gui.wx.ID_ANY, "normal"),
            lista)
        enlace = next(llamada for llamada in frame._bind_menu.call_args_list
                      if llamada.args[0] is frame.mi_ensayo)
        frame._conectado = True
        with mock.patch.object(ensayo_ventana, "anunciar") as anunciar, \
                mock.patch.object(ensayo_ventana._snd, "reproducir") as sonar, \
                mock.patch.object(ensayo_ventana, "VentanaEnsayo") as ventana:
            enlace.args[1](*enlace.args[2:])
        anunciar.assert_called_once_with(
            "Desconecta el directo para probar sin él.")
        sonar.assert_called_once_with("error")
        ventana.assert_not_called()


class TestCableadoInteraccionEnDirecto(unittest.TestCase):
    """Cada elemento de En directo llama a la acción que le corresponde."""

    def test_cada_elemento_llama_a_su_accion(self):
        from guyrapu.ui import comando_en_directo

        elementos = {
            "mi_video_pausar": "alternar_pausa",
            "mi_video_omitir": "saltar",
            "mi_video_vaciar": "vaciar",
            "mi_video_silenciar": "alternar_silencio",
            "mi_video_panico": "alternar_panico",
            "mi_comandos_pausar": "alternar_comandos",
            "mi_encuesta_cerrar": "cerrar_encuesta",
            "mi_pregunta_siguiente": "pregunta_siguiente",
            "mi_estado_interaccion": "estado_interaccion",
            "mi_programados_activo": "alternar_mensajes",
        }
        dobles = {}
        for nombre in elementos.values():
            parche = mock.patch.object(comando_en_directo, nombre)
            dobles[nombre] = parche.start()
            self.addCleanup(parche.stop)
        _, _lista, frame = _construir_lista(con_frame=True)
        for atributo, nombre in elementos.items():
            with self.subTest(elemento=atributo):
                item = getattr(frame, atributo)
                enlace = next(
                    llamada for llamada in frame._bind_menu.call_args_list
                    if llamada.args[0] is item)
                enlace.args[1](*enlace.args[2:])
                dobles[nombre].assert_called_once_with(frame)


class TestMenuReproductorAcciones(unittest.TestCase):
    """Cada elemento del menú Reproductor llama a su acción con sus datos."""

    def _enlaces(self):
        from guyrapu.ui import menu_reproductor

        enlaces = {}

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()

            def crear_item(*args):
                etiqueta = args[1] if len(args) > 1 else args[0]
                item = mock.Mock()
                item._etiqueta = etiqueta
                return item

            menu.Append.side_effect = crear_item
            menu.AppendCheckItem.side_effect = crear_item
            menu.AppendRadioItem.side_effect = crear_item
            return menu

        frame = mock.Mock()
        frame._accel.return_value = ""
        frame._config = {"mostrar_botones_reproductor": True}
        with mock.patch.object(gui.wx, "Menu", side_effect=crear_menu):
            menu_reproductor.construir(frame, mock.Mock())
        for llamada in frame._bind_menu.call_args_list:
            enlaces[llamada.args[0]._etiqueta] = llamada.args[1:]
        return frame, enlaces

    def test_cada_elemento_llama_a_su_accion_con_sus_argumentos(self):
        frame, enlaces = self._enlaces()
        esperados = {
            "&Reproducir o pausar": (frame._rep_accion, "_toggle_play"),
            "R&etroceder 1 minuto": (frame._rep_accion, "_buscar_rel", -60_000),
            "&Avanzar 1 minuto": (frame._rep_accion, "_buscar_rel", +60_000),
            "&Ir al directo": (frame._rep_accion, "ir_al_directo"),
            "De&tener reproducción": (frame._rep_accion, "_detener"),
            "&Silenciar o activar audio": (frame._rep_accion, "_toggle_mute"),
            "Pantalla &completa": (
                frame._rep_accion, "alternar_pantalla_completa"),
            "&Bajar volumen del reproductor": (
                frame._rep_accion, "ajustar_volumen", -20),
            "S&ubir volumen del reproductor": (
                frame._rep_accion, "ajustar_volumen", +20),
        }
        self.assertEqual(
            {etiqueta: enlaces.get(etiqueta) for etiqueta in esperados},
            esperados)


class TestMenuBuscarChat(unittest.TestCase):
    """El comando Buscar en el chat, con su atajo y su manejador."""

    def test_comando_con_alt_b_y_su_manejador(self):
        from guyrapu.core import config as cfg

        def accel(accion):
            valor = cfg.ATAJOS_DEFAULTS.get(accion, "")
            return ("\t" + gui._fmt_accel(valor)) if valor else ""

        _, lista, frame = _construir_lista(accel, con_frame=True)
        self.assertIn(("&Chat", "&Buscar en el chat…\tAlt+B",
                       gui.wx.ID_ANY, "normal"), lista)
        enlace = next(
            llamada.args[1] for llamada in frame._bind_menu.call_args_list
            if llamada.args[0] is frame.mi_buscar_chat)
        with mock.patch.object(frame._chat_acciones,
                               "abrir_busqueda") as abrir:
            enlace()
        abrir.assert_called_once_with()


class TestMenuParticipacionChat(unittest.TestCase):
    """El comando Participación en el chat, con su atajo y su manejador."""

    def test_comando_con_alt_p_y_su_manejador(self):
        from guyrapu.core import config as cfg

        def accel(accion):
            valor = cfg.ATAJOS_DEFAULTS.get(accion, "")
            return ("\t" + gui._fmt_accel(valor)) if valor else ""

        _, lista, frame = _construir_lista(accel, con_frame=True)
        self.assertIn(("&Chat", "&Participación en el chat…\tAlt+P",
                       gui.wx.ID_ANY, "normal"), lista)
        enlace = next(
            llamada.args[1] for llamada in frame._bind_menu.call_args_list
            if llamada.args[0] is frame.mi_participacion_chat)
        with mock.patch.object(frame._chat_acciones,
                               "abrir_participacion") as abrir:
            enlace()
        abrir.assert_called_once_with()


class TestMenuRecientes(unittest.TestCase):
    """El submenú de mensajes recientes en Voz: diez ítems que leen 1 a 10."""

    def _voz(self):
        creados = []

        def crear_menu(*args, **kwargs):
            menu = mock.MagicMock()
            menu._entradas = []
            menu.Append.side_effect = (
                lambda *args: menu._entradas.append(args) or mock.Mock())
            creados.append(menu)
            return menu

        frame = mock.Mock()
        frame._accel.return_value = ""
        with mock.patch.object(gui.wx, "Menu", side_effect=crear_menu):
            gui_menu._construir_menu_voz(frame, mock.Mock())
        return frame, creados

    def test_items_en_orden_con_sus_etiquetas(self):
        from guyrapu.ui.atajos_captura import ETIQUETAS
        _frame, creados = self._voz()
        sub = creados[1]
        self.assertEqual(
            [args[1] for args in sub._entradas],
            [ETIQUETAS[f"chat_reciente_{n}"] for n in range(1, 11)])

    def test_cada_item_llama_a_leer_reciente_con_su_numero(self):
        frame, _creados = self._voz()
        llamadas = [llamada.args[2] for llamada in
                    frame._bind_menu.call_args_list
                    if len(llamada.args) == 3
                    and llamada.args[1] is frame._leer_reciente]
        self.assertEqual(llamadas, list(range(1, 11)))

    def test_leer_reciente_delega_en_recientes(self):
        frame = mock.Mock()
        gui.VentanaPrincipal._leer_reciente(frame, 4)
        frame._recientes.leer.assert_called_once_with(4)


class TestRegistroDeComandos(unittest.TestCase):
    """El manejador genérico anota el comando y deja correr el del ítem."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def test_anota_la_etiqueta_y_no_impide_que_corra_el_manejador_propio(self):
        from guyrapu.ui import gui_menu

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        barra = wx.MenuBar()
        menu = wx.Menu()
        item = menu.Append(wx.ID_ANY, "&Conectar\tCtrl+K")
        barra.Append(menu, "&Archivo")
        frame.SetMenuBar(barra)
        propias = []
        frame.Bind(wx.EVT_MENU, lambda _evento: propias.append("propio"), item)
        gui_menu._registrar_menus(frame)
        evento = wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId())
        with self.assertLogs(gui_menu.logger, level="DEBUG") as registro:
            frame.GetEventHandler().ProcessEvent(evento)

        self.assertEqual(propias, ["propio"])
        self.assertEqual(len(registro.output), 1)
        self.assertIn("MENU id=", registro.output[0])
        self.assertIn("etiqueta=Conectar", registro.output[0])

    def test_un_id_que_no_esta_en_la_barra_dice_interrogante(self):
        from guyrapu.ui import gui_menu

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame.SetMenuBar(wx.MenuBar())
        gui_menu._registrar_menus(frame)
        evento = wx.CommandEvent(wx.EVT_MENU.typeId, 12345)
        with self.assertLogs(gui_menu.logger, level="DEBUG") as registro:
            frame.GetEventHandler().ProcessEvent(evento)

        self.assertIn("etiqueta=?", registro.output[0])


class TestAbrirObs(unittest.TestCase):
    """Al abrir OBS se marca la casilla con el estado real."""

    def _frame(self, menu):
        frame = mock.Mock()
        frame._config = {"obs_microfono": "Mic/Aux"}
        frame.mi_obs_micro = mock.Mock()
        frame._consultando_micro = False
        return frame

    def _abrir(self, frame, menu, estado=None):
        from guyrapu.ui import menu_obs
        evento = mock.Mock()
        evento.GetMenu.return_value = menu
        hilos = []
        def crear_hilo(funcion, nombre):
            hilo = mock.Mock()
            hilo.start.side_effect = lambda: hilos.append(funcion)
            return hilo
        with mock.patch.object(menu_obs.obs_entradas_audio, "estado_microfono",
                               return_value=estado), \
                mock.patch.object(menu_obs.diagnostico, "crear_hilo",
                                  side_effect=crear_hilo), \
                mock.patch.object(menu_obs.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            menu_obs._al_abrir_obs(frame, menu, evento)
            for funcion in hilos:
                funcion()
        return frame

    def test_otro_menu_no_consulta(self):
        from guyrapu.ui import menu_obs
        frame = self._frame(object())
        evento = mock.Mock()
        evento.GetMenu.return_value = object()
        with mock.patch.object(menu_obs.diagnostico, "crear_hilo") as crear:
            menu_obs._al_abrir_obs(frame, object(), evento)
        crear.assert_not_called()

    def test_con_estado_verdadero_marca_la_casilla(self):
        menu = object()
        frame = self._abrir(self._frame(menu), menu, estado=True)
        frame.mi_obs_micro.Check.assert_called_once_with(True)

    def test_con_estado_falso_la_desmarca(self):
        menu = object()
        frame = self._abrir(self._frame(menu), menu, estado=False)
        frame.mi_obs_micro.Check.assert_called_once_with(False)

    def test_sin_estado_deja_la_marca_como_estaba(self):
        menu = object()
        frame = self._abrir(self._frame(menu), menu, estado=None)
        frame.mi_obs_micro.Check.assert_not_called()

    def test_con_otra_consulta_en_curso_no_lanza_otra(self):
        from guyrapu.ui import menu_obs
        menu = object()
        frame = self._frame(menu)
        frame._consultando_micro = True
        evento = mock.Mock()
        evento.GetMenu.return_value = menu
        with mock.patch.object(menu_obs.diagnostico, "crear_hilo") as crear:
            menu_obs._al_abrir_obs(frame, menu, evento)
        crear.assert_not_called()

    def test_deja_correr_el_evento_en_los_dos_menus(self):
        from guyrapu.ui import menu_obs
        menu = object()
        for abierto in (menu, object()):
            with self.subTest(abierto=abierto):
                frame = self._frame(menu)
                evento = mock.Mock()
                evento.GetMenu.return_value = abierto
                with mock.patch.object(menu_obs.diagnostico, "crear_hilo"):
                    menu_obs._al_abrir_obs(frame, menu, evento)
                evento.Skip.assert_called_once_with()


class TestCableadoAvisoMicrofono(unittest.TestCase):
    """El aviso del micrófono queda enlazado al menú OBS, no a Transmisión."""

    def test_al_abrir_el_menu_obs_consulta_con_ese_menu(self):
        from guyrapu.ui import menu_obs

        menu = mock.Mock()
        frame = mock.Mock()
        frame._accel.return_value = ""
        frame._config = {"avisar_sobrecarga": True}
        barra = mock.Mock()
        with mock.patch.object(menu_obs.wx, "Menu", return_value=menu), \
                mock.patch.object(menu_obs, "_al_abrir_obs") as al_abrir:
            menu_obs.construir(frame, barra)
            manejador = next(
                llamada.args[1] for llamada in frame.Bind.call_args_list
                if llamada.args[0] is wx.EVT_MENU_OPEN)
            evento = mock.Mock()
            manejador(evento)
        al_abrir.assert_called_once_with(frame, menu, evento)


class TestMenuRestream(unittest.TestCase):
    """La ventana de Restream entra al menú Transmisión con su atajo."""

    def _transmision(self):
        from guyrapu.core import config as cfg

        def accel(accion):
            valor = cfg.ATAJOS_DEFAULTS.get(accion, "")
            return ("\t" + gui._fmt_accel(valor)) if valor else ""

        _, lista = _construir_lista(accel)
        return [fila for fila in lista if fila[0] == "&Transmisión"]

    def test_restream_va_despues_del_directo_con_su_atajo(self):
        entradas = self._transmision()
        self.assertEqual(
            ("&Transmisión", "Re&stream…\tCtrl+Shift+R",
             gui.wx.ID_ANY, "normal"),
            entradas[1])

    def test_la_letra_s_no_se_repite_en_el_menu(self):
        letras = [texto[texto.index("&") + 1].lower()
                  for _menu, texto, _dato, _tipo in self._transmision()
                  if texto != "---" and "&" in texto]
        self.assertEqual(1, letras.count("s"))
        self.assertEqual(len(letras), len(set(letras)))

    def test_abrir_restream_pasa_cuenta_canales_ruta_y_acciones(self):
        from guyrapu.ui import menu_transmision

        canal = mock.Mock(id=7, texto="YouTube: uno")
        with mock.patch("guyrapu.restream.cuenta.sesion",
                        return_value="sesion"), \
                mock.patch("guyrapu.restream.cuenta.canales",
                           return_value=[canal]), \
                mock.patch("guyrapu.restream.cuenta.conectar") as conectar, \
                mock.patch("guyrapu.restream.cuenta.desconectar") as desconectar, \
                mock.patch("guyrapu.core.paths.perfiles_restream",
                           return_value=Path("perfiles.json")), \
                mock.patch("guyrapu.ui.restream_ventana.abrir_restream") as abrir:
            menu_transmision.abrir_restream("frame")
            llamada = abrir.call_args
            canales = llamada.args[2]()

        self.assertEqual("frame", llamada.args[0])
        self.assertEqual("sesion", llamada.args[1])
        self.assertEqual([(7, "YouTube: uno")], canales)
        self.assertEqual(Path("perfiles.json"), llamada.args[3])
        self.assertIs(conectar, llamada.kwargs["al_conectar"])
        self.assertIs(conectar, llamada.kwargs["al_reautorizar"])
        self.assertIs(desconectar, llamada.kwargs["al_desconectar"])


class TestCableadoRestream(unittest.TestCase):
    """Elegir Restream en Transmisión abre su ventana con el frame."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _frame_con_menu(self):
        from guyrapu.ui import menu_transmision

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._accel = lambda _accion: ""
        frame._bind_menu = gui.VentanaPrincipal._bind_menu.__get__(frame)
        frame._config = {"avisar_sobrecarga": True}
        frame._boton_directo = mock.Mock()
        frame._actualizar_boton_directo = mock.Mock()
        frame._on_obs_micro = mock.Mock()
        frame._describir_escena = mock.Mock()
        frame._alternar_aviso_sobrecarga = mock.Mock()
        barra = wx.MenuBar()
        menu_transmision.construir(frame, barra)
        frame.SetMenuBar(barra)
        return frame

    def test_elegir_restream_abre_la_ventana_con_el_frame(self):
        from guyrapu.restream import cuenta
        from guyrapu.ui import menu_transmision
        from guyrapu.ui import restream_ventana

        frame = self._frame_con_menu()
        with mock.patch.object(restream_ventana, "abrir_restream") as abrir, \
                mock.patch.object(cuenta, "sesion", return_value=mock.Mock()), \
                mock.patch("guyrapu.core.paths.perfiles_restream",
                           return_value=Path("perfiles.json")), \
                mock.patch.object(menu_transmision.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            evento = wx.CommandEvent(
                wx.EVT_MENU.typeId, frame.mi_restream.GetId())
            frame.GetEventHandler().ProcessEvent(evento)

        abrir.assert_called_once()
        self.assertIs(frame, abrir.call_args.args[0])


def _entradas_de(menu, ruta_obs=""):
    from guyrapu.core import config as cfg

    def accel(accion):
        valor = cfg.ATAJOS_DEFAULTS.get(accion, "")
        return ("\t" + gui._fmt_accel(valor)) if valor else ""

    _, lista = _construir_lista(accel, ruta_obs=ruta_obs)
    return [fila for fila in lista if fila[0] == menu]


class TestMenuAdministrarVoces(unittest.TestCase):
    """Administrar voces entra en el menú Voz y abre su ventana."""

    def test_va_al_final_y_sin_letras_repetidas(self):
        entradas = _entradas_de("Vo&z")
        etiquetas = [fila[1] for fila in entradas]
        self.assertNotIn("Elegir vo&z", etiquetas)
        self.assertEqual([texto for texto in etiquetas if texto != "---"][-1],
                         "&Administrar voces…")
        letras = [texto[texto.index("&") + 1].lower()
                  for _menu, texto, _dato, _tipo in entradas
                  if texto != "---" and "&" in texto]
        self.assertEqual(len(letras), len(set(letras)))

    def test_elegir_administrar_voces_abre_la_ventana(self):
        from guyrapu.ui import voces_ventana

        items = {}

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()

            def crear_item(*args):
                etiqueta = args[1] if len(args) > 1 else args[0]
                item = mock.Mock()
                item._etiqueta = etiqueta
                items[etiqueta] = item
                return item

            menu.Append.side_effect = crear_item
            menu.AppendRadioItem.side_effect = crear_item
            menu.AppendCheckItem.side_effect = crear_item
            menu.AppendSubMenu.return_value = mock.Mock()
            menu.AppendSeparator.return_value = None
            return menu

        frame = mock.Mock()
        frame._accel.return_value = ""
        frame._config = {"mostrar_botones_reproductor": True}
        with mock.patch.object(gui.wx, "Menu", side_effect=crear_menu),                 mock.patch.object(gui.wx, "MenuBar",
                                  return_value=mock.MagicMock()):
            gui.VentanaPrincipal._build_menubar(frame)
        item = items["&Administrar voces…"]
        manejador = next(
            llamada.args[1] for llamada in frame.Bind.call_args_list
            if len(llamada.args) > 2 and llamada.args[2] is item)
        with mock.patch.object(voces_ventana, "abrir") as abrir:
            manejador(None)
        abrir.assert_called_once_with(frame, al_usar=mock.ANY)


class TestMenuTono(unittest.TestCase):
    """El tono de la voz se ajusta desde el menú Voz con su atajo."""

    def test_bajar_y_subir_tono_van_despues_del_volumen_con_su_atajo(self):
        etiquetas = [fila[1] for fila in _entradas_de("Vo&z")]
        indice = etiquetas.index("&Subir volumen de la voz\tF12")
        self.assertEqual(etiquetas[indice:indice + 4], [
            "&Subir volumen de la voz\tF12",
            "&Bajar volumen de la voz\tF11",
            "S&ubir tono de la voz\tCtrl+F10",
            "Bajar &tono de la voz\tCtrl+F9",
        ])

    def test_la_letra_no_se_repite_en_el_menu(self):
        letras = [texto[texto.index("&") + 1].lower()
                  for _menu, texto, _dato, _tipo in _entradas_de("Vo&z")
                  if texto != "---" and "&" in texto]
        self.assertEqual(len(letras), len(set(letras)))


class TestMenuTransmision(unittest.TestCase):
    """El menú Transmisión queda solo con lo del directo."""

    def test_grabaciones_guardadas_ya_no_esta(self):
        entradas = _entradas_de("&Transmisión")
        self.assertFalse(any("Grabaciones guar" in fila[1]
                             for fila in entradas))

    def test_la_letra_no_se_repite_en_el_menu(self):
        letras = [texto[texto.index("&") + 1].lower()
                  for _menu, texto, _dato, _tipo in _entradas_de("&Transmisión")
                  if texto != "---" and "&" in texto]
        self.assertEqual(len(letras), len(set(letras)))


class TestMenuObs(unittest.TestCase):
    """El menú OBS con lo de OBS, después del de Transmisión."""

    def test_contenido_en_orden(self):
        ANY = gui.wx.ID_ANY
        self.assertEqual([
            ("&OBS", "Insta&lar OBS…", ANY, "normal"),
            ("&OBS", "Panel de &OBS…	Ctrl+Shift+O", ANY, "normal"),
            ("&OBS", "Mos&trar OBS	Alt+Shift+O", ANY, "normal"),
            ("&OBS", "C&errar OBS", ANY, "normal"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "Iniciar o detener g&rabación	Alt+Shift+G",
             ANY, "normal"),
            ("&OBS", "Pa&usar o reanudar grabación	Alt+Shift+P",
             ANY, "normal"),
            ("&OBS", "Guardar cl&ip	Alt+Shift+R", ANY, "normal"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "Volver a aplicar el &diseño	Ctrl+Alt+Shift+D",
             ANY, "normal"),
            ("&OBS", "Descri&bir escena de OBS	Ctrl+F2", ANY, "normal"),
            ("&OBS", "Silenciar &micrófono de OBS	Alt+Shift+M",
             ANY, "check"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "Mo&strar u ocultar la cámara\tAlt+F3",
             ANY, "normal"),
            ("&OBS", "Anunciar en&cuadre de cámara	Ctrl+F3",
             ANY, "normal"),
             ("&OBS", "A&visar si el rostro queda fuera del encuadre\t"
             "Ctrl+Shift+F3", ANY, "check"),
            ("&OBS", "---", None, "sep"),
            ("&OBS", "&Avisar si OBS se sobrecarga	Alt+Shift+A",
             ANY, "check"),
        ], _entradas_de("&OBS"))

    def test_mostrar_u_ocultar_abre_el_grupo_de_la_camara_con_alt_f3(self):
        entradas = _entradas_de("&OBS")
        etiquetas = [fila[1] for fila in entradas]
        indice = next(i for i, texto in enumerate(etiquetas)
                      if texto.startswith("Mo&strar u ocultar"))
        self.assertEqual(
            ["---", "Mo&strar u ocultar la cámara\tAlt+F3"],
            etiquetas[indice - 1:indice + 1])

    def test_la_letra_no_se_repite_en_el_menu(self):
        letras = [texto[texto.index("&") + 1].lower()
                  for _menu, texto, _dato, _tipo in _entradas_de("&OBS")
                  if texto != "---" and "&" in texto]
        self.assertEqual(len(letras), len(set(letras)))

    def test_elegir_microfono_no_esta_en_ningun_menu(self):
        _, lista = _construir_lista()
        self.assertFalse(any("Elegir micrófono" in fila[1] for fila in lista))

    def test_instalar_obs_va_primero_solo_sin_obs_instalado(self):
        sin_obs = _entradas_de("&OBS")
        self.assertEqual(sin_obs[0],
                         ("&OBS", "Insta&lar OBS…", gui.wx.ID_ANY, "normal"))
        letras = [texto[texto.index("&") + 1].lower()
                  for _menu, texto, _dato, _tipo in sin_obs
                  if texto != "---" and "&" in texto]
        self.assertEqual(letras.count("l"), 1)
        self.assertEqual(len(letras), len(set(letras)))
        con_obs = _entradas_de("&OBS", ruta_obs="C:\\OBS\\obs64.exe")
        self.assertFalse(any("Instalar OBS" in fila[1]
                             for fila in con_obs))

    def test_instalar_obs_desaparece_al_abrir_el_menu_ya_instalado(self):
        def abrir_con(ruta, frame):
            item = mock.Mock()
            frame.mi_obs_instalar = item
            frame._consultando_micro = False
            menu = mock.Mock()
            evento = mock.Mock()
            evento.GetMenu.return_value = menu
            with mock.patch.object(menu_obs.obs_lanzador, "ruta_obs",
                                   return_value=ruta), \
                    mock.patch.object(menu_obs.diagnostico, "crear_hilo"):
                menu_obs._al_abrir_obs(frame, menu, evento)
            return frame, item, menu

        frame = mock.Mock()
        frame_instalado, item, menu = abrir_con(
            "C:\\OBS\\obs64.exe", frame)
        menu.Remove.assert_called_once_with(item)
        self.assertIsNone(frame_instalado.mi_obs_instalar)

        rotor = mock.Mock()
        frame2, item2, menu2 = abrir_con("", rotor)
        menu2.Remove.assert_not_called()
        self.assertIs(frame2.mi_obs_instalar, item2)


class TestCableadoInstalarObs(unittest.TestCase):
    """Elegir Instalar OBS llama al comando único de la ventana."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def test_elegir_instalar_obs_abre_la_ventana(self):
        from guyrapu.ui import instalar_obs

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._accel = lambda _accion: ""
        frame._bind_menu = gui.VentanaPrincipal._bind_menu.__get__(frame)
        frame._config = {"avisar_sobrecarga": True}
        frame._on_obs_micro = mock.Mock()
        frame._describir_escena = mock.Mock()
        frame._alternar_aviso_sobrecarga = mock.Mock()
        barra = wx.MenuBar()
        with mock.patch.object(instalar_obs, "abrir") as abrir, \
                mock.patch.object(menu_obs.obs_lanzador, "ruta_obs",
                                  return_value=""), \
                mock.patch.object(menu_obs.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            menu_obs.construir(frame, barra)
            frame.SetMenuBar(barra)
            evento = wx.CommandEvent(
                wx.EVT_MENU.typeId, frame.mi_obs_instalar.GetId())
            frame.GetEventHandler().ProcessEvent(evento)
        abrir.assert_called_once_with(frame)


class TestCableadoPanelObs(unittest.TestCase):
    """El comando Panel de OBS abre el panel en su pestaña General."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _frame_con_menu(self):
        from guyrapu.ui import menu_obs

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._accel = lambda _accion: ""
        frame._bind_menu = gui.VentanaPrincipal._bind_menu.__get__(frame)
        frame._config = {"avisar_sobrecarga": True}
        frame._on_obs_micro = mock.Mock()
        frame._describir_escena = mock.Mock()
        frame._alternar_aviso_sobrecarga = mock.Mock()
        barra = wx.MenuBar()
        menu_obs.construir(frame, barra)
        frame.SetMenuBar(barra)
        return frame

    def test_el_comando_abre_el_panel_en_general(self):
        from guyrapu.ui import menu_obs
        from guyrapu.ui import obs_ventana

        frame = self._frame_con_menu()
        with mock.patch.object(obs_ventana, "abrir_obs") as abrir, \
                mock.patch.object(menu_obs.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            evento = wx.CommandEvent(
                wx.EVT_MENU.typeId, frame.mi_obs_panel.GetId())
            frame.GetEventHandler().ProcessEvent(evento)

        abrir.assert_called_once_with(
            frame, frame, pestana=obs_ventana.PESTANA_GENERAL)


class TestCableadoMostrarObs(unittest.TestCase):
    """Elegir Mostrar OBS llama a obs_ventana.mostrar y anuncia su texto."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _frame_con_menu(self):
        from guyrapu.ui import menu_obs

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._accel = lambda _accion: ""
        frame._bind_menu = gui.VentanaPrincipal._bind_menu.__get__(frame)
        frame._config = {"avisar_sobrecarga": True}
        frame._on_obs_micro = mock.Mock()
        frame._describir_escena = mock.Mock()
        frame._alternar_aviso_sobrecarga = mock.Mock()
        barra = wx.MenuBar()
        menu_obs.construir(frame, barra)
        frame.SetMenuBar(barra)
        return frame

    def test_elegir_mostrar_obs_anuncia_lo_que_devuelve_mostrar(self):
        from guyrapu.obs import obs_ventana
        from guyrapu.ui import menu_obs

        frame = self._frame_con_menu()
        with mock.patch.object(obs_ventana, "mostrar",
                               return_value="OBS no está abierto.") as mostrar, \
                mock.patch.object(menu_obs, "anunciar") as anunciar, \
                mock.patch.object(menu_obs.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            evento = wx.CommandEvent(
                wx.EVT_MENU.typeId, frame.mi_mostrar_obs.GetId())
            frame.GetEventHandler().ProcessEvent(evento)
        mostrar.assert_called_once_with()
        anunciar.assert_called_once_with("OBS no está abierto.")

    def test_microfono_de_obs_es_casilla(self):
        frame = self._frame_con_menu()
        self.assertTrue(frame.mi_obs_micro.IsCheckable())


class TestCableadoCerrarObs(unittest.TestCase):
    """Elegir Cerrar OBS llama al comando compartido con el panel."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _frame_con_menu(self):
        from guyrapu.ui import menu_obs

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._accel = lambda _accion: ""
        frame._bind_menu = gui.VentanaPrincipal._bind_menu.__get__(frame)
        frame._config = {"avisar_sobrecarga": True}
        frame._on_obs_micro = mock.Mock()
        frame._describir_escena = mock.Mock()
        frame._alternar_aviso_sobrecarga = mock.Mock()
        barra = wx.MenuBar()
        menu_obs.construir(frame, barra)
        frame.SetMenuBar(barra)
        return frame

    def test_cerrar_obs_va_despues_de_mostrar_y_llama_al_comando(self):
        from guyrapu.ui import comando_cerrar_obs, menu_obs

        frame = self._frame_con_menu()
        etiquetas = [item.GetItemLabelText()
                     for item in frame.GetMenuBar().GetMenu(
                         frame.GetMenuBar().FindMenu("&OBS")).GetMenuItems()]
        self.assertEqual(etiquetas.index("Cerrar OBS"),
                         etiquetas.index("Mostrar OBS") + 1)
        with mock.patch.object(comando_cerrar_obs, "cerrar") as cerrar, \
                mock.patch.object(menu_obs.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            evento = wx.CommandEvent(
                wx.EVT_MENU.typeId, frame.mi_obs_cerrar.GetId())
            frame.GetEventHandler().ProcessEvent(evento)
        cerrar.assert_called_once_with(menu_obs.anunciar)


class TestCableadoComandosGrabacion(unittest.TestCase):
    """Elegir los comandos de grabación llega a comandos_grabacion."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _frame_con_menu(self):
        from guyrapu.ui import menu_obs

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._accel = lambda _accion: ""
        frame._bind_menu = gui.VentanaPrincipal._bind_menu.__get__(frame)
        frame._config = {"avisar_sobrecarga": True}
        frame._on_obs_micro = mock.Mock()
        frame._describir_escena = mock.Mock()
        frame._alternar_aviso_sobrecarga = mock.Mock()
        barra = wx.MenuBar()
        menu_obs.construir(frame, barra)
        frame.SetMenuBar(barra)
        return frame

    def _elegir(self, frame, item):
        from guyrapu.ui import menu_obs

        with mock.patch.object(menu_obs.wx, "CallAfter",
                               side_effect=lambda fn, *a: fn(*a)):
            evento = wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId())
            frame.GetEventHandler().ProcessEvent(evento)

    def test_iniciar_o_detener_llega_al_comando(self):
        from guyrapu.ui import comandos_grabacion

        with mock.patch.object(comandos_grabacion,
                               "alternar_grabacion") as comando:
            frame = self._frame_con_menu()
            self._elegir(frame, frame.mi_obs_grabar)
        comando.assert_called_once_with(frame)

    def test_pausar_o_reanudar_llega_al_comando(self):
        from guyrapu.ui import comandos_grabacion

        with mock.patch.object(comandos_grabacion,
                               "alternar_pausa_grabacion") as comando:
            frame = self._frame_con_menu()
            self._elegir(frame, frame.mi_obs_pausar_grabacion)
        comando.assert_called_once_with(frame)


class TestCableadoCamaraVisible(unittest.TestCase):
    """El comando de cámara queda enlazado y el marco tiene sus atajos."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _frame_con_menu(self):
        from guyrapu.ui import menu_obs

        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._accel = lambda _accion: ""
        frame._bind_menu = gui.VentanaPrincipal._bind_menu.__get__(frame)
        frame._config = {"avisar_sobrecarga": True}
        frame._on_obs_micro = mock.Mock()
        frame._describir_escena = mock.Mock()
        frame._alternar_aviso_sobrecarga = mock.Mock()
        barra = wx.MenuBar()
        menu_obs.construir(frame, barra)
        frame.SetMenuBar(barra)
        return frame

    def test_el_comando_llama_a_alternar_camara_con_el_marco(self):
        from guyrapu.ui import camara_atajos, menu_obs

        with mock.patch.object(camara_atajos,
                               "alternar_camara") as alternar:
            frame = self._frame_con_menu()
            with mock.patch.object(menu_obs.wx, "CallAfter",
                                   side_effect=lambda fn, *a: fn(*a)):
                evento = wx.CommandEvent(
                    wx.EVT_MENU.typeId, frame.mi_camara_visible.GetId())
                frame.GetEventHandler().ProcessEvent(evento)
        alternar.assert_called_once_with(frame)

    def test_construir_deja_los_atajos_de_camara_en_el_marco(self):
        from guyrapu.ui import camara_atajos

        frame = self._frame_con_menu()
        self.assertIsInstance(frame._camara_atajos,
                              camara_atajos.CamaraAtajos)

    def test_construir_deja_los_atajos_de_escena_en_el_marco(self):
        from guyrapu.ui import escena_atajos

        frame = self._frame_con_menu()
        self.assertIsInstance(frame._escena_atajos,
                              escena_atajos.EscenaAtajos)


# Textos que arma otro módulo y la barra solo muestra. Las etiquetas de
# `guyrapu/ui/atajos_captura.py` (ETIQUETAS) y los nombres de filtro de
# `guyrapu/ui/gui_menu.py` (FILTROS) ya salen marcados porque el menú los
# traduce. La comparación es exacta en los dos sentidos: falla si aparece
# un texto nuevo sin envolver y si un pendiente ya no está en el recorrido.
PENDIENTES_OTROS_MODULOS = ()


class TestPseudoMenu(unittest.TestCase):
    """Pseudotraducción de la barra real: nada propio sin envolver.

    Abre ventanas. Construye la misma barra real que vuelca la prueba de convenciones y
    exige que cada etiqueta propia salga marcada.
    """

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        from scripts import convenciones_comandos as cc

        with con_pseudo():
            entradas = cc.construir_entradas_reales()
            sin_marcar = sorted(
                entrada.etiqueta for entrada in entradas
                if not entrada.etiqueta.startswith("[¡"))

        self.assertEqual(sin_marcar, sorted(PENDIENTES_OTROS_MODULOS))


class TestLetrasMenuEnIngles(unittest.TestCase):
    """La barra real en inglés: ninguna letra de acceso repetida.

    Abre ventanas. En este archivo no hay prueba en español de esa regla sobre el menú
    real, así que no es gemela de ninguna.
    """

    @classmethod
    def setUpClass(cls):
        cls._ingles = ingles()
        cls._ingles.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls._ingles.__exit__(None, None, None)
        del cls._ingles

    def test_menu_real_en_ingles_sin_letras_repetidas(self):
        from scripts import convenciones_comandos as cc

        entradas = cc.construir_entradas_reales()
        self.assertEqual(cc.faltas_letras_repetidas(entradas), [])


class TestMenuInformeProblema(unittest.TestCase):
    """La entrada de Ayuda abre el cuadro de Informar de un problema."""

    def test_la_entrada_llama_a_abrir(self):
        from guyrapu.ui import abrir_ventanas, dialogo_informe_problema

        _, lista, frame = _construir_lista(con_frame=True)
        self.assertIn(("A&yuda", "Informar de un &problema…",
                       gui.wx.ID_ANY, "normal"), lista)
        enlace = next(llamada for llamada in frame._bind_menu.call_args_list
                      if llamada.args[1]
                      is abrir_ventanas.informe_de_problema)
        with mock.patch.object(dialogo_informe_problema, "abrir") as abrir:
            enlace.args[1](*enlace.args[2:])
        abrir.assert_called_once_with(frame)


class TestMenuAvisosRecientes(unittest.TestCase):
    """La entrada de Herramientas abre la ventana y su atajo se muestra."""

    def test_la_entrada_llama_a_abrir_con_el_marco(self):
        from guyrapu.ui import abrir_ventanas, avisos_ventana

        _, lista, frame = _construir_lista(con_frame=True)
        self.assertIn(("&Herramientas", "A&visos recientes…",
                       gui.wx.ID_ANY, "normal"), lista)
        enlace = next(
            llamada for llamada in frame._bind_menu.call_args_list
            if llamada.args[1] is abrir_ventanas.avisos_recientes)
        with mock.patch.object(avisos_ventana, "abrir") as abrir:
            enlace.args[1](*enlace.args[2:])
        abrir.assert_called_once_with(frame)


class TestComandosDeVentanaDelMenu(unittest.TestCase):
    """Los comandos de menú que antes importaban su ventana la abren igual."""

    def test_cada_comando_abre_su_ventana_con_el_marco(self):
        from guyrapu.ui import (
            dialogo_informe_problema, ensayo_ventana, preparar_ventana,
            voces_ventana)

        _, _lista, frame = _construir_lista(con_frame=True)
        casos = (
            ("Probar sin &directo…", ensayo_ventana),
            ("Asistente de &configuración inicial…", preparar_ventana),
            ("Informar de un &problema…", dialogo_informe_problema),
        )
        for etiqueta, modulo in casos:
            with self.subTest(etiqueta=etiqueta):
                llamada = next(
                    llamada for llamada in frame._bind_menu.call_args_list
                    if getattr(llamada.args[0], "_etiqueta", None) == etiqueta)
                with mock.patch.object(modulo, "abrir") as abrir:
                    llamada.args[1](*llamada.args[2:])
                abrir.assert_called_once_with(frame)
        with mock.patch.object(voces_ventana, "abrir") as abrir:
            manejador = next(
                llamada.args[1] for llamada in frame.Bind.call_args_list
                if len(llamada.args) > 2
                and llamada.args[2] is frame.mi_administrar_voces)
            manejador(None)
        abrir.assert_called_once_with(frame, al_usar=mock.ANY)


if __name__ == "__main__":
    unittest.main()
