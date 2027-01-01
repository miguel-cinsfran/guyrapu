# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana única de música y del cuadro de enlace.

Abren ventanas: quedan escritas para correrlas después. Toda ventana de primer nivel se libera con
`tests/ventanas_prueba.destruir`.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.capture import redaccion
from guyrapu.core.idioma import _
from guyrapu.music import anuncios, filtros, listas, vista
from guyrapu.music import pregunta_igualar
from guyrapu.music import sonoridad
from guyrapu.music.biblioteca import Biblioteca
from guyrapu.music.modelo import EstadoMusica, Tema
from guyrapu.music.sonoridad import ResultadoIgualacion
from guyrapu.ui import (confirmar, espera_sonora, fila_musica, formulario,
                        lista_acciones, musica_colecciones,
                        musica_dialogo_enlace, musica_editor_lista,
                        musica_menus, musica_ventana, musica_ventana_acciones,
                        musica_ventana_igualando)
from guyrapu.ui.musica_colecciones import (

    MOTIVO_CARGANDO, TEXTO_CARGANDO, TEXTO_SIN_CARPETA)
from guyrapu.ui.skin import filas, letra
from guyrapu.ui.skin import listas as listas_skin
from guyrapu.ui.tema import ALTO_CONTRASTE, _T
from tests.letras_acceso import ingles
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible
from tests.dobles import capturar

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


class Evento:
    """Doble mínimo de un evento de teclado de wx."""

    def __init__(self, keycode=0, mods=0):
        self._keycode = keycode
        self._mods = mods
        self.skipped = False

    def GetKeyCode(self):
        return self._keycode

    def GetModifiers(self):
        return self._mods

    def Skip(self):
        self.skipped = True


class ControlFalso:

    def __init__(self, biblioteca=None, carpeta_listas=None,
                 temas_listas=None, estado=None, cola_visible=False,
                 midiendo=False, datos_pregunta=None,
                 resultado_igualacion=None, pendientes_calculadas=(),
                 total_calculado=0, responder_pedidos=True,
                 filtros_guardados=(False, "", "coleccion"), tiempo=0,
                 aleatorio=False, repetir="no", volumen=50):
        self._biblio = biblioteca
        self._carpeta_listas = carpeta_listas
        self._temas_listas = dict(temas_listas or {})
        self.estado_actual = estado
        self.cola = ()
        self.llamadas = []
        self.artista = False
        self.combos = {}
        self._config = {
            "musica_aleatorio": bool(aleatorio),
            "musica_repetir": repetir,
            "musica_volumen": volumen,
        }
        if estado is not None:
            self._config["musica_aleatorio"] = bool(estado.aleatorio)
            self._config["musica_repetir"] = estado.repetir
            self._config["musica_volumen"] = estado.volumen
        self._silenciada = False
        self._cola_visible = bool(cola_visible)
        self._filtros_guardados = tuple(filtros_guardados)
        self._progreso_sonoridad = None
        self.tiempo = tiempo
        self._midiendo = bool(midiendo)
        self.datos_pregunta = datos_pregunta
        self.resultado_igualacion = resultado_igualacion or ResultadoIgualacion(
            sonoridad.NADA_PENDIENTE)
        self.pendientes_calculadas = pendientes_calculadas
        self.total_calculado = total_calculado
        self.responder_pedidos = responder_pedidos
        self.preguntar = True
        self.datos_examen = None

    def biblioteca(self, al_lista):
        self.llamadas.append(("biblioteca",))
        al_lista(self._biblio)

    def carpeta_listas(self):
        return self._carpeta_listas

    def temas_de_lista(self, nombre):
        self.llamadas.append(("temas_de_lista", nombre))
        return self._temas_listas.get(nombre, ())

    def incluir_artista(self):
        return self.artista

    def combos_atajo(self):
        return self.combos

    def estado(self):
        return self.estado_actual

    def tiempo_ms(self):
        return self.tiempo

    def anterior(self):
        self.llamadas.append(("anterior",))

    def reproducir_o_pausar(self):
        self.llamadas.append(("reproducir_o_pausar",))

    def siguiente(self):
        self.llamadas.append(("siguiente",))

    def alternar_aleatorio(self):
        self.llamadas.append(("alternar_aleatorio",))
        self._config["musica_aleatorio"] = not self._config["musica_aleatorio"]

    def ciclar_repetir(self):
        self.llamadas.append(("ciclar_repetir",))
        siguiente = {"no": "todo", "todo": "tema", "tema": "no"}
        self._config["musica_repetir"] = siguiente[
            self._config["musica_repetir"]]

    def fijar_volumen(self, valor):
        self.llamadas.append(("fijar_volumen", valor))
        self._config["musica_volumen"] = valor

    def silenciada(self):
        return self._silenciada

    def texto_atajo(self, accion):
        return ""

    def cola_actual(self):
        return self.cola

    def reproducir_ahora(self, temas):
        self.llamadas.append(("reproducir_ahora", tuple(temas)))

    def poner_a_continuacion(self, temas):
        self.llamadas.append(("poner_a_continuacion", tuple(temas)))

    def agregar_al_final(self, temas):
        self.llamadas.append(("agregar_al_final", tuple(temas)))

    def reproducir_desde_aqui(self, temas, indice):
        self.llamadas.append(("reproducir_desde_aqui", tuple(temas), indice))

    def reproducir_lista_guardada(self, nombre):
        self.llamadas.append(("reproducir_lista_guardada", nombre))

    def cola_visible(self):
        return self._cola_visible

    def recordar_cola_visible(self, visible):
        self.llamadas.append(("recordar_cola_visible", bool(visible)))
        self._cola_visible = bool(visible)

    def filtros_guardados(self):
        return self._filtros_guardados

    def recordar_filtros(self, visibles, artista, orden):
        self.llamadas.append(("recordar_filtros", bool(visibles), artista,
                              orden))
        self._filtros_guardados = (bool(visibles), artista, orden)

    def reproducir_desde(self, indice):
        self.llamadas.append(("reproducir_desde", indice))

    def quitar_de_cola(self, indice):
        self.llamadas.append(("quitar_de_cola", indice))

    def quitar_varios_de_cola(self, indices):
        self.llamadas.append(("quitar_varios_de_cola", tuple(indices)))

    def mover_en_cola(self, indice, paso):
        self.llamadas.append(("mover_en_cola", indice, paso))

    def vaciar_cola(self):
        self.llamadas.append(("vaciar_cola",))

    def mezclar_cola(self):
        self.llamadas.append(("mezclar_cola",))

    def abrir_enlace(self, url, modo):
        self.llamadas.append(("abrir_enlace", url, modo))

    def guardar_cola_como_lista(self, nombre):
        self.llamadas.append(("guardar_cola_como_lista", nombre))

    def agregar_a_lista(self, nombre, temas):
        self.llamadas.append(("agregar_a_lista", nombre, tuple(temas)))

    def guardar_lista(self, nombre, temas, viejo=None):
        self.llamadas.append(("guardar_lista", nombre, tuple(temas), viejo))

    def quitar_de_lista(self, nombre, indice):
        self.llamadas.append(("quitar_de_lista", nombre, indice))

    def quitar_varios_de_lista(self, nombre, indices):
        self.llamadas.append(("quitar_varios_de_lista", nombre, tuple(indices)))

    def crear_lista(self, nombre):
        self.llamadas.append(("crear_lista", nombre))

    def renombrar_lista(self, viejo, nuevo):
        self.llamadas.append(("renombrar_lista", viejo, nuevo))

    def borrar_lista(self, nombre):
        self.llamadas.append(("borrar_lista", nombre))

    def ejecutar_atajo(self, accion):
        self.llamadas.append(("ejecutar_atajo", accion))

    def _carpeta(self):
        return "C:/Musica"

    def biblioteca_actual(self):
        return self._biblio

    def reexaminar_carpeta(self, al_volver):
        self.llamadas.append(("reexaminar_carpeta",))
        if self.datos_examen is None:
            al_volver(None, 0, 0)
        else:
            nuevas, quitadas = self.datos_examen
            al_volver(self._biblio, nuevas, quitadas)

    def iniciar_igualacion(self, biblioteca):
        self.llamadas.append(("iniciar_igualacion", biblioteca))
        return self.resultado_igualacion

    def iniciar_medicion(self, pendientes):
        self.llamadas.append(("iniciar_medicion", tuple(pendientes)))
        return self.resultado_igualacion

    def pedir_pendientes(self, biblioteca, al_pendientes):
        self.llamadas.append(("pedir_pendientes", biblioteca))
        if self.responder_pedidos:
            al_pendientes(self.pendientes_calculadas, self.total_calculado)

    def confirmar_pregunta(self, pendientes, total):
        return self.datos_pregunta

    def detener_igualacion(self):
        self.llamadas.append(("detener_igualacion",))

    def midiendo_igualacion(self):
        return self._midiendo

    def datos_igualacion(self, biblioteca):
        return self.datos_pregunta

    def fijar_preguntar_igualar(self, valor):
        self.llamadas.append(("fijar_preguntar_igualar", valor))
        self.preguntar = valor

    def nombres(self):
        return [llamada[0] for llamada in self.llamadas]


class ControlQueRefresca(ControlFalso):
    """Control de mentira que llama a refrescar_cola tras cada cambio."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ventana = None

    def _refrescar(self):
        if self.ventana is not None:
            self.ventana.refrescar_cola()

    def _cambiar(self, **cambios):
        estado = self.estado_actual
        if estado is not None:
            campos = dict(
                cola=estado.cola, posicion=estado.posicion,
                pausado=estado.pausado, terminado=estado.terminado,
                volumen=estado.volumen, aleatorio=estado.aleatorio)
            campos.update(cambios)
            self.estado_actual = EstadoMusica(
                campos["cola"], campos["posicion"], campos["pausado"],
                campos["terminado"], campos["volumen"], campos["aleatorio"])
        self._refrescar()

    def anterior(self):
        self.llamadas.append(("anterior",))
        estado = self.estado_actual
        self._cambiar(posicion=max(0, estado.posicion - 1))

    def reproducir_o_pausar(self):
        self.llamadas.append(("reproducir_o_pausar",))
        self._cambiar(pausado=not self.estado_actual.pausado)

    def siguiente(self):
        self.llamadas.append(("siguiente",))
        estado = self.estado_actual
        self._cambiar(
            posicion=min(len(estado.cola) - 1, estado.posicion + 1))


def _biblioteca_de(*titulos, **campos):
    biblio = Biblioteca("C:/Musica")
    biblio._temas = tuple(
        Tema(f"C:/Musica/{titulo.lower()}.mp3", titulo, **campos)
        for titulo in titulos)
    return biblio


def _biblioteca_con(temas):
    biblio = Biblioteca("C:/Musica")
    biblio._temas = tuple(temas)
    return biblio


def _estado(*titulos, posicion=0):
    return EstadoMusica(
        tuple(Tema(f"C:/Musica/{t.lower()}.mp3", t) for t in titulos),
        posicion, False, False, 50, False)


def _tiene_color(imagen, color, zona=None):
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    buscado = (color.Red(), color.Green(), color.Blue())
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if pixel == buscado:
                return True
    return False


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestVentanaMusica(unittest.TestCase):

    # Las pruebas de solo lectura comparten una ventana armada una sola vez.
    COMPARTIDAS = frozenset({
        "test_controles_y_nombres_en_orden_de_tab",
        "test_mnemonicos_unicos_en_la_ventana",
        "test_colecciones_con_el_color_de_los_campos",
        "test_igualando_sin_flechas_de_desplazamiento",
        "test_p7_abre_en_960_por_752_y_su_minimo_es_860_por_700",
        "test_la_cola_arranca_oculta_de_fabrica",
        "test_los_filtros_arrancan_ocultos_y_fuera_del_orden_de_tab",
        "test_p1_eliminar_de_esta_lista_no_sale_en_el_menu_de_la_biblioteca",
        "test_la_cola_vacia_muestra_que_hacer_para_agregar",
        "test_el_menu_con_la_cola_vacia_conserva_sus_acciones_y_motivos",
    })

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.anuncios = []
        parche = mock.patch.object(
            musica_ventana, "anunciar",
            lambda texto, urgente=True: cls.anuncios.append(texto))
        parche.start()
        cls.addClassCleanup(parche.stop)
        cls.control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        cls.ventana = musica_ventana.VentanaMusica(None, cls.control)

    @classmethod
    def tearDownClass(cls):
        cls.ventana._cancelar_temporizador()
        destruir(cls.ventana)
        del cls.ventana
        del cls.control
        del cls.anuncios
        del cls.app

    def setUp(self):
        if self._testMethodName in self.COMPARTIDAS:
            self.app = type(self).app
            self.anuncios = type(self).anuncios
            self.control = type(self).control
            self.ventana = type(self).ventana
            self.anuncios.clear()
            return
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.carpeta_listas = str(Path(self.tmp.name) / "listas")
        self.anuncios = []
        self._parche = mock.patch.object(
            musica_ventana, "anunciar",
            lambda texto, urgente=True: self.anuncios.append(texto))
        self._parche.start()
        self.ventana = None

    def tearDown(self):
        if self._testMethodName in self.COMPARTIDAS:
            return
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            destruir(self.ventana)
        self._parche.stop()
        self.tmp.cleanup()

    def _abrir(self, control, abrir_listas=False):
        self.ventana = musica_ventana.VentanaMusica(
            None, control, abrir_listas=abrir_listas)
        return self.ventana

    def _filas_enteras(self, lista):
        return lista.GetClientSize().height // listas_skin.alto_fila(lista)

    def test_p1_musica_muestra_cuatro_filas_de_canciones_y_tres_de_cola(self):
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, 1920, 1080)
        with mock.patch.object(wx, "Display", return_value=display):
            ventana = self._abrir(ControlFalso(
                biblioteca=_biblioteca_de("Rock"), cola_visible=True))
        ventana.ShowWithoutActivating()
        ventana.Layout()
        wx.Yield()
        fabrica_temas = self._filas_enteras(ventana.lb_temas)
        fabrica_cola = self._filas_enteras(ventana.lb_cola)
        self.assertGreaterEqual(fabrica_temas, 4)
        self.assertGreaterEqual(fabrica_cola, 3)
        ventana._alternar_cola()
        ventana.Layout()
        wx.Yield()
        self.assertFalse(ventana.lb_cola.IsShown())
        self.assertGreater(self._filas_enteras(ventana.lb_temas),
                           fabrica_temas)
        ventana._alternar_cola()
        ventana.Layout()
        wx.Yield()
        self.assertTrue(ventana.lb_cola.IsShown())
        self.assertGreaterEqual(self._filas_enteras(ventana.lb_cola), 3)

    def test_p1_la_cola_tiene_titulo_y_boton_en_su_renglon(self):
        ventana = self._abrir(ControlFalso(
            biblioteca=_biblioteca_de("Rock"), cola_visible=True))
        ventana.ShowWithoutActivating()
        panel = self._panel()
        panel.Layout()
        wx.Yield()
        titulos = [
            hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "Cola de reproducción:"]
        self.assertEqual(len(titulos), 1)
        titulo = titulos[0]
        self.assertNotIn("&", titulo.GetLabel())
        boton = ventana.btn_cola
        rect_titulo = titulo.GetRect()
        rect_boton = boton.GetRect()
        self.assertLess(rect_titulo.y, rect_boton.y + rect_boton.height)
        self.assertLess(rect_boton.y, rect_titulo.y + rect_titulo.height)
        self.assertLess(rect_titulo.x + rect_titulo.width, rect_boton.x)
        cola = rect_visible(ventana.lb_cola)
        self.assertEqual(rect_boton.x + rect_boton.width,
                         cola.x + cola.width)
        ventana._alternar_cola()
        panel.Layout()
        wx.Yield()
        self.assertFalse(ventana.lb_cola.IsShown())
        self.assertTrue(titulo.IsShown())
        self.assertEqual(boton.GetLabel(), "Mostrar c&ola")
        self.assertEqual(boton.GetName(), "Mostrar cola")

    def test_p2_colecciones_y_buscar_comparten_renglon_y_la_lista_baja_8(self):
        ventana = self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        ventana.ShowWithoutActivating()
        panel = self._panel()
        panel.SetSize(ventana.GetClientSize())
        panel.Layout()
        wx.Yield()
        etiqueta_colecciones = next(
            hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "Coleccione&s:")
        etiqueta_buscar = next(
            hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "&Buscar:")
        self.assertEqual(etiqueta_colecciones.GetPosition().y,
                         etiqueta_buscar.GetPosition().y)
        buscar = rect_visible(ventana.txt_buscar)
        renglon = max(etiqueta_buscar.GetRect().bottom,
                      buscar.y + buscar.height,
                      ventana.filtros.btn.GetRect().bottom)
        lista = rect_visible(ventana.lb_colecciones)
        self.assertEqual(lista.y - renglon, 8)

    def test_p3_a_752_se_ven_tres_filas_de_cola_y_cuatro_de_canciones(self):
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, 1920, 1080)
        with mock.patch.object(wx, "Display", return_value=display):
            ventana = self._abrir(ControlFalso(
                biblioteca=_biblioteca_de("Rock"), cola_visible=True))
        ventana.ShowWithoutActivating()
        ventana.Layout()
        self._panel().Layout()
        wx.Yield()
        self.assertGreaterEqual(self._filas_enteras(ventana.lb_cola), 3)
        self.assertGreaterEqual(self._filas_enteras(ventana.lb_temas), 4)
        self.assertEqual(
            ventana.lb_cola.GetMinSize().height
            + 2 * ventana.lb_cola.FromDIP(4),
            3 * listas_skin.alto_fila(ventana.lb_cola)
            + 2 * ventana.lb_cola.FromDIP(4))

    def test_p3_a_700_la_cola_no_baja_de_dos_filas(self):
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, 1024, 700)
        with mock.patch.object(wx, "Display", return_value=display):
            ventana = self._abrir(ControlFalso(
                biblioteca=_biblioteca_de("Rock"), cola_visible=True))
        ventana.ShowWithoutActivating()
        ventana.Layout()
        panel = self._panel()
        panel.Layout()
        wx.Yield()
        self.assertGreaterEqual(self._filas_enteras(ventana.lb_cola), 2)
        self.assertLessEqual(panel.GetSizer().CalcMin().height,
                             panel.GetClientSize().height)

    def test_p3_al_volver_a_agrandarla_la_cola_recupera_sus_tres_filas(self):
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, 1920, 1080)
        with mock.patch.object(wx, "Display", return_value=display):
            ventana = self._abrir(ControlFalso(
                biblioteca=_biblioteca_de("Rock"), cola_visible=True))
        ventana.ShowWithoutActivating()
        ancho, alto = ventana.GetSize()
        ventana.SetMinSize((-1, -1))
        ventana.SetSize((ancho, alto - ventana.FromDIP(260)))
        wx.Yield()
        self.assertEqual(self._filas_enteras(ventana.lb_cola), 2)
        ventana.SetSize((ancho, alto))
        ventana.Layout()
        wx.Yield()
        self.assertGreaterEqual(self._filas_enteras(ventana.lb_cola), 3)

    def test_p1_en_pantalla_baja_canciones_se_achica_y_la_cola_conserva_dos_filas(self):
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, 1024, 600)
        with mock.patch.object(wx, "Display", return_value=display):
            ventana = self._abrir(ControlFalso(
                biblioteca=_biblioteca_de("Rock"), cola_visible=True))
        ventana.ShowWithoutActivating()
        ventana.Layout()
        panel = self._panel()
        panel.Layout()
        wx.Yield()
        self.assertTrue(ventana.lb_cola.IsShown())
        self.assertLess(self._filas_enteras(ventana.lb_temas), 4)
        self.assertGreaterEqual(self._filas_enteras(ventana.lb_cola), 2)
        self.assertLessEqual(panel.GetSizer().CalcMin().height,
                             panel.GetClientSize().height)
        alto_panel = panel.GetClientSize().height
        for boton in (ventana.btn_enlace, ventana.btn_nueva, ventana.btn_mas,
                      ventana.btn_cerrar):
            rect = boton.GetRect()
            self.assertGreaterEqual(rect.y, 0)
            self.assertLessEqual(rect.y + rect.height, alto_panel)
        rect = ventana.banda.GetRect()
        self.assertGreaterEqual(rect.y, 0)
        self.assertLessEqual(rect.y + rect.height, alto_panel)

    def test_p4_listas_botones_y_pie_a_24(self):
        ventana = self._abrir(ControlFalso(
            biblioteca=_biblioteca_de("Rock"), cola_visible=True))
        ventana.ShowWithoutActivating()
        panel = self._panel()
        panel.SetSize(ventana.GetClientSize())
        panel.Layout()
        wx.Yield()
        margen = panel.FromDIP(formulario.MARGEN)
        ancho = panel.GetClientSize().width
        self.assertEqual(rect_visible(ventana.lb_colecciones).x, margen)
        self.assertEqual(rect_visible(ventana.lb_cola).x, margen)
        cola = rect_visible(ventana.lb_cola)
        self.assertEqual(ancho - cola.x - cola.width, margen)
        canciones = rect_visible(ventana.lb_temas)
        self.assertEqual(ancho - canciones.x - canciones.width, margen)
        boton_cola = ventana.btn_cola.GetRect()
        self.assertEqual(ancho - boton_cola.x - boton_cola.width, margen)
        self.assertEqual(ventana.btn_enlace.GetPosition().x, margen)
        cerrar = ventana.btn_cerrar
        self.assertEqual(
            ancho - cerrar.GetPosition().x - cerrar.GetSize().width, margen)

    def test_p2_mostrar_filtros_va_a_la_derecha_de_buscar_y_debajo_los_cuadros(
            self):
        ventana = self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        ventana.ShowWithoutActivating()
        panel = self._panel()
        panel.SetSize(ventana.GetClientSize())
        panel.Layout()
        wx.Yield()
        filtros = ventana.filtros
        buscar = rect_visible(ventana.txt_buscar)
        casilla = rect_visible(filtros.btn)
        self.assertGreaterEqual(casilla.x, buscar.x + buscar.width)
        self.assertGreaterEqual(casilla.y, buscar.y)
        self.assertLessEqual(casilla.y + casilla.height,
                             buscar.y + buscar.height)
        self.assertFalse(filtros.cb_mostrar.IsShown())
        filtros.alternar()
        panel.Layout()
        wx.Yield()
        self.assertTrue(filtros.cb_mostrar.IsShown())
        self.assertTrue(filtros.cb_ordenar.IsShown())
        self.assertGreaterEqual(filtros.lb_mostrar.GetRect().y,
                                buscar.y + buscar.height)
        self.assertGreaterEqual(filtros.cb_mostrar.GetRect().y,
                                buscar.y + buscar.height)

    def _panel(self):
        for hijo in self.ventana.GetChildren():
            if isinstance(hijo, wx.Panel):
                return hijo
        return None

    def _crear_lista(self, nombre, temas=()):
        listas.guardar(self.carpeta_listas, nombre, temas)

    def _nombres_interactivos(self, tipos):
        def recorrer(contenedor):
            for control in contenedor.GetChildren():
                if isinstance(control, tipos):
                    yield control.GetName()
                elif isinstance(control, wx.Panel):
                    yield from recorrer(control)
        return list(recorrer(self._panel()))

    def _menu_mas(self, elegir=None):
        vistos = []

        def mirar(menu, _posicion=None):
            items = menu.GetMenuItems()
            vistos.extend(
                (item.GetItemLabel(), item.IsEnabled()) for item in items)
            if elegir is not None:
                for item in items:
                    if elegir(item):
                        menu.ProcessEvent(wx.CommandEvent(
                            wx.EVT_MENU.typeId, item.GetId()))
                        break

        evento = wx.CommandEvent(
            wx.EVT_BUTTON.typeId, self.ventana.btn_mas.GetId())
        evento.SetEventObject(self.ventana.btn_mas)
        with mock.patch.object(
                self.ventana.btn_mas, "PopupMenu", side_effect=mirar):
            self.ventana.btn_mas.GetEventHandler().ProcessEvent(evento)
        return vistos

    def test_cerrar_mas_acciones_sin_elegir_deja_el_foco_en_el_boton(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        with mock.patch.object(self.ventana.btn_mas, "SetFocus") as enfocar:
            self._menu_mas()
            enfocar.assert_called_once_with()
            enfocar.reset_mock()
            self._menu_mas(lambda item: "Igualar" in item.GetItemLabel())
            enfocar.assert_not_called()

    # ── Controles, nombres y orden de Tab ──────────────────────────────────

    def test_controles_y_nombres_en_orden_de_tab(self):
        self.assertFalse(self.ventana.lb_cola.IsShown())
        self.assertEqual(self._nombres_interactivos((
            wx.TextCtrl, wx.Choice, wx.ListBox, wx.ListCtrl, wx.Button,
            wx.CheckBox)), [
            "Colecciones", "Buscar en la música", "Mostrar filtros",
            "Mostrar", "Ordenar por", "Canciones",
            "Mostrar cola", "Cola de reproducción",
            "Igualación del volumen", "Abrir enlace",
            "Nueva lista", "Más acciones", "Cerrar",
            "Orden aleatorio: desactivado", "Canción anterior",
            "Reproducir o pausar", "Siguiente canción", "Repetir: no"])

    def test_instala_busqueda_por_tecleo_en_las_tres_listas(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        with mock.patch.object(
                musica_ventana, "instalar_busqueda_tipo") as instalar:
            self._abrir(control)

        llamadas = {llamada.args[0]: llamada.args[1]
                    for llamada in instalar.call_args_list}
        self.assertEqual(
            set(llamadas),
            {self.ventana.lb_colecciones, self.ventana.lb_temas,
             self.ventana.lb_cola})
        for lista, obtener_textos in llamadas.items():
            with self.subTest(lista=lista.GetName()):
                self.assertEqual(obtener_textos(),
                                 list(lista.GetStrings()))

    def test_controles_y_nombres_con_la_cola_visible(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock"),
                                 cola_visible=True))
        self.assertTrue(self.ventana.lb_cola.IsShown())
        self.assertEqual(self._nombres_interactivos((
            wx.TextCtrl, wx.ListBox, wx.ListCtrl, wx.Button, wx.CheckBox)), [
            "Colecciones", "Buscar en la música", "Mostrar filtros",
            "Canciones", "Ocultar cola", "Cola de reproducción",
            "Igualación del volumen", "Abrir enlace",
            "Nueva lista", "Más acciones", "Cerrar",
            "Orden aleatorio: desactivado", "Canción anterior",
            "Reproducir o pausar", "Siguiente canción", "Repetir: no"])

    def test_mnemonicos_unicos_en_la_ventana(self):
        etiquetas = [
            control.GetLabel() for control in self._panel().GetChildren()
            if isinstance(control, (wx.StaticText, wx.Button, wx.CheckBox))]
        mnemonicos = [etiqueta[etiqueta.index("&") + 1].lower()
                      for etiqueta in etiquetas if "&" in etiqueta]
        self.assertEqual(len(mnemonicos), len(set(mnemonicos)))

    def test_rotulos_de_la_ventana(self):
        self._abrir(ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            filtros_guardados=(True, "", "coleccion")))
        etiquetas = [
            control.GetLabel() for control in self._panel().GetChildren()
            if isinstance(control, wx.StaticText)]
        for esperado in ("Coleccione&s:", "&Buscar:", "C&anciones:",
                         "&Mostrar:", "Or&denar por:"):
            self.assertIn(esperado, etiquetas)
        self.assertNotIn("C&ola:", etiquetas)

    def test_p2_buscar_y_filtros_usan_el_renglon_comun_y_su_orden(self):
        self._abrir(ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            filtros_guardados=(True, "", "coleccion")))
        self.ventana.Show()
        panel = self._panel()
        panel.SetSize(self.ventana.GetClientSize())
        panel.Layout()
        wx.SafeYield()
        self.assertEqual(
            [(type(hijo).__name__,
              hijo.GetLabel() if isinstance(hijo, wx.StaticText)
              else hijo.GetName())
             for hijo in panel.GetChildren()],
            [("ListBox", "Colecciones"),
             ("TextCtrl", "Buscar en la música"),
             ("CheckBox", "Mostrar filtros"),
             ("StaticText", "&Mostrar:"),
             ("Choice", "Mostrar"),
             ("StaticText", "Or&denar por:"),
             ("Choice", "Ordenar por"),
             ("ListaCtrlComoListBox", "Canciones"),
             ("Button", "Mostrar cola"),
             ("ListaCtrlComoListBox", "Cola de reproducción"),
             ("TextCtrl", "Igualación del volumen"),
             ("Gauge", "Progreso de la igualación"),
             ("Button", "Abrir enlace"),
             ("Button", "Nueva lista"),
             ("Button", "Más acciones"),
             ("Button", "Cerrar"),
             ("BandaMusica", "BandaMusica"),
             ("StaticText", "Coleccione&s:"),
             ("StaticText", "&Buscar:"),
             ("StaticText", "C&anciones:"),
             ("StaticText", "Cola de reproducción:")])
        etiqueta_buscar = next(
            hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "&Buscar:")
        buscar = rect_visible(self.ventana.txt_buscar)
        self.assertEqual(
            buscar.x - (etiqueta_buscar.GetPosition().x
                        + etiqueta_buscar.GetSize().width),
            formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
        filtros = self.ventana.filtros
        casilla = rect_visible(filtros.btn)
        self.assertEqual(
            casilla.x - (buscar.x + buscar.width),
            formulario.ENTRE_PARES_EN_RENGLON)
        self.assertEqual(
            casilla.x + casilla.width,
            panel.GetClientSize().width - formulario.MARGEN)
        mostrar = rect_visible(filtros.cb_mostrar)
        self.assertEqual(
            mostrar.x - (filtros.lb_mostrar.GetPosition().x
                         + filtros.lb_mostrar.GetSize().width),
            formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
        self.assertEqual(
            filtros.lb_ordenar.GetPosition().x - (mostrar.x + mostrar.width),
            formulario.ENTRE_PARES_EN_RENGLON)
        ordenar = rect_visible(filtros.cb_ordenar)
        self.assertEqual(
            ordenar.x - (filtros.lb_ordenar.GetPosition().x
                         + filtros.lb_ordenar.GetSize().width),
            formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
        anchos = (mostrar.width, ordenar.width)
        panel.SetSize((panel.GetSize().width + 160, panel.GetSize().height))
        panel.Layout()
        wx.SafeYield()
        self.assertEqual(
            (rect_visible(filtros.cb_mostrar).width,
             rect_visible(filtros.cb_ordenar).width), anchos)
        buscar = rect_visible(self.ventana.txt_buscar)
        casilla = rect_visible(filtros.btn)
        self.assertEqual(
            casilla.x - (buscar.x + buscar.width),
            formulario.ENTRE_PARES_EN_RENGLON)
        self.assertEqual(
            casilla.x + casilla.width,
            panel.GetClientSize().width - formulario.MARGEN)

    def test_colecciones_con_el_color_de_los_campos(self):
        if ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se pinta nada")
        self.assertEqual(self.ventana.lb_colecciones.GetBackgroundColour(),
                         _T.field)
        self.assertEqual(self.ventana.lb_colecciones.GetForegroundColour(),
                         _T.text)

    def test_igualando_sin_flechas_de_desplazamiento(self):
        self.assertTrue(self.ventana.txt_igualando.GetWindowStyle()
                        & wx.TE_NO_VSCROLL)

    # ── Cambiar carpeta mientras carga ─────────────────────────────────────

    def _etiqueta_carpeta(self):
        items = self._menu_mas()
        return next(etiqueta for etiqueta, _activo in items
                    if etiqueta.startswith("Cambiar car&peta"))

    def test_cambiar_carpeta_nunca_se_deshabilita(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        self.ventana._cambiar_estado(_(TEXTO_CARGANDO))
        items = dict(self._menu_mas())
        self.assertTrue(items["Cambiar car&peta… (cargando la carpeta)"])
        self.ventana._estado_listo()
        self.assertTrue(dict(self._menu_mas())["Cambiar car&peta…"])

    def test_cambiar_carpeta_lleva_el_motivo_mientras_carga(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        base = self._etiqueta_carpeta()
        self.ventana._cambiar_estado(_(TEXTO_CARGANDO))
        self.assertEqual(
            self._etiqueta_carpeta(),
            redaccion.etiqueta_con_motivo(base, _(MOTIVO_CARGANDO)))

    def test_cargar_carpeta_suena_espera_y_listo(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        pendientes = []
        control.biblioteca = lambda al_lista: pendientes.append(al_lista)
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            self.ventana._cargar_carpeta()
            self.assertTrue(self.ventana._espera_carga._timer.IsRunning())
            self.ventana._espera_carga._al_tiempo(None)
            pendientes[0](_biblioteca_de("Rock"))
        self.assertFalse(self.ventana._espera_carga._timer.IsRunning())
        self.assertEqual([llamada.args[0] for llamada in sonar.call_args_list],
                         ["espera", "listo"])

    def test_cargar_carpeta_sin_biblioteca_suena_error(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        pendientes = []
        control.biblioteca = lambda al_lista: pendientes.append(al_lista)
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            self.ventana._cargar_carpeta()
            self.ventana._espera_carga._al_tiempo(None)
            pendientes[0](None)
        self.assertFalse(self.ventana._espera_carga._timer.IsRunning())
        self.assertEqual([llamada.args[0] for llamada in sonar.call_args_list],
                         ["espera", "error"])

    def test_cambiar_carpeta_mientras_carga_anuncia_y_no_abre_el_cuadro(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        self.ventana._cambiar_estado(_(TEXTO_CARGANDO))
        del self.anuncios[:]
        with mock.patch.object(
                musica_ventana_acciones.wx, "DirDialog") as cuadro:
            self._menu_mas(lambda item: item.GetItemLabel().startswith(
                "Cambiar car&peta"))
        cuadro.assert_not_called()
        self.assertEqual(self.anuncios, [f"{_(MOTIVO_CARGANDO)}."])

    def test_cambiar_carpeta_vuelve_a_la_base_al_terminar(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        base = self._etiqueta_carpeta()
        self.ventana._cambiar_estado(_(TEXTO_CARGANDO))
        self.assertNotEqual(self._etiqueta_carpeta(), base)
        self.ventana._estado_listo()
        self.assertEqual(self._etiqueta_carpeta(), base)
        self.ventana._cambiar_estado(_(TEXTO_CARGANDO))
        self.assertNotEqual(self._etiqueta_carpeta(), base)
        self.ventana._cambiar_estado(_(TEXTO_SIN_CARPETA))
        self.assertEqual(self._etiqueta_carpeta(), base)

    # ── Filas de dos renglones ─────────────────────────────────────────────

    def test_p1_p2_canciones_y_cola_tienen_la_funcion_de_fila(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock", artista="Ana",
                      duracion_ms=222000),
                 Tema("C:/Musica/jazz.mp3", "Jazz", duracion_ms=45000))
        estado = EstadoMusica(temas, 1, True, False, 50, False)
        control = ControlFalso(biblioteca=_biblioteca_con(temas))
        control.estado_actual = estado
        control.cola = estado.cola
        self._abrir(control)
        funcion_temas = filas.funcion(self.ventana.lb_temas)
        funcion_cola = filas.funcion(self.ventana.lb_cola)
        self.assertIsNotNone(funcion_temas)
        self.assertIsNotNone(funcion_cola)
        self.assertTrue(filas.titulo_negrita(self.ventana.lb_temas))
        self.assertTrue(filas.titulo_negrita(self.ventana.lb_cola))
        self.assertEqual(funcion_temas(0), fila_musica.cancion(temas[0]))
        self.assertEqual(funcion_temas(1), fila_musica.cancion(temas[1]))
        self.assertEqual(funcion_cola(1), fila_musica.de_cola(estado, 1))

    def test_p1_cancion_sin_artista_va_en_negrita(self):
        temas = (Tema("C:/Musica/sin.mp3", "Sin artista", duracion_ms=37000),)
        self._abrir(ControlFalso(biblioteca=_biblioteca_con(temas)))
        with mock.patch.object(
                letra, "fuente_en_puntos",
                wraps=letra.fuente_en_puntos) as fuente:
            capturar(self.ventana.lb_temas)
        llamadas = [llamada.args for llamada in
                    fuente.call_args_list if len(llamada.args) > 1]
        self.assertTrue(any(negrita for _puntos, negrita in llamadas))

    def test_p4_los_textos_de_las_listas_son_los_de_hoy(self):
        temas = (
            Tema("C:/Musica/rock.mp3", "Rock, con coma", artista="Ana",
                 duracion_ms=222000),
            Tema("C:/Musica/sin.mp3", "Sin artista", duracion_ms=37000),
            Tema("C:/Musica/largo.mp3", "Título largo " * 8, artista="Beto",
                 duracion_ms=3600000),
        )
        estado = EstadoMusica(temas, 1, False, False, 50, False)
        control = ControlFalso(biblioteca=_biblioteca_con(temas))
        control.estado_actual = estado
        control.cola = estado.cola
        self._abrir(control)
        self.assertEqual(
            list(self.ventana.lb_temas.GetStrings()),
            vista.filas_temas(temas))
        self.assertEqual(
            [self.ventana.lb_temas.GetString(i) for i in range(3)],
            [vista.fila_tema(tema) for tema in temas])
        self.assertEqual(
            list(self.ventana.lb_cola.GetStrings()),
            vista.filas_cola(estado))

    def test_p5_varias_canciones_elegidas_se_ven_elegidas(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"),
                 Tema("C:/Musica/blues.mp3", "Blues"))
        self._abrir(ControlFalso(biblioteca=_biblioteca_con(temas)))
        self.ventana.lb_temas.Select(0)
        self.ventana.lb_temas.Select(2)
        self.assertEqual(self.ventana.lb_temas.GetSelections(), [0, 2])
        imagen = capturar(self.ventana.lb_temas)
        rects = [self.ventana.lb_temas.GetItemRect(i) for i in range(3)]
        for indice in (0, 2):
            rect = rects[indice]
            self.assertTrue(_tiene_color(
                imagen, _T.chosen_idle,
                (0, rect.y, imagen.GetWidth(), rect.y + rect.height)),
                f"fila {indice} sin fondo elegido sin foco")
            self.assertFalse(_tiene_color(
                imagen, _T.chosen,
                (0, rect.y, imagen.GetWidth(), rect.y + rect.height)))
        rect = rects[1]
        self.assertFalse(_tiene_color(
            imagen, _T.chosen_idle,
            (0, rect.y, imagen.GetWidth(), rect.y + rect.height)))
        with mock.patch.object(
                self.ventana.lb_temas, "HasFocus", return_value=True), \
                mock.patch.object(
                    self.ventana, "IsActive", return_value=True):
            imagen = capturar(self.ventana.lb_temas)
        for indice in (0, 2):
            rect = rects[indice]
            self.assertTrue(_tiene_color(
                imagen, _T.chosen,
                (0, rect.y, imagen.GetWidth(), rect.y + rect.height)),
                f"fila {indice} sin fondo elegido con foco")

    def test_con_la_cola_los_botones_entran_en_720_en_1024_y_1366(self):
        for ancho in (1024, 1366):
            for visible in (True, False):
                with self.subTest(ancho=ancho, visible=visible):
                    self._cancelar_ventana()
                    self._abrir(ControlFalso(
                        biblioteca=_biblioteca_de("Rock", "Jazz"),
                        cola_visible=visible))
                    ventana = self.ventana
                    area = wx.Display().GetClientArea()
                    self.assertLessEqual(
                        ventana.GetSize().height,
                        min(ventana.FromDIP(752), area.height))
                    for lista in (ventana.lb_colecciones, ventana.lb_temas,
                                  ventana.lb_cola):
                        alto_fila = listas_skin.alto_fila(lista)
                        self.assertGreaterEqual(
                            lista.GetMinSize().height + 2 * lista.FromDIP(4),
                            2 * alto_fila)
                    ventana.SetSize((ancho, 720))
                    ventana.Layout()
                    self._panel().Layout()
                    wx.Yield()
                    self.assertLessEqual(ventana.GetSize().height, 720)
                    self.assertLessEqual(
                        ventana.GetMinSize().height, 720,
                        ventana.GetMinSize())
                    self.assertLessEqual(
                        self._panel().GetSizer().GetMinSize().height,
                        ventana.GetClientSize().height)
                    self.assertLessEqual(
                        self._panel().GetSize().height,
                        ventana.GetClientSize().height)
                    for boton in (ventana.btn_enlace, ventana.btn_nueva,
                                  ventana.btn_mas, ventana.btn_cerrar):
                        rect = boton.GetRect()
                        self.assertGreater(rect.height, 0)
                        self.assertGreaterEqual(rect.y, 0)
                        self.assertLessEqual(
                            rect.y + rect.height,
                            self._panel().GetClientSize().height)
                    for boton in (ventana.banda.btn_anterior,
                                  ventana.banda.btn_reproducir,
                                  ventana.banda.btn_siguiente):
                        rect = boton.GetRect()
                        self.assertGreater(rect.height, 0)
                        self.assertGreaterEqual(rect.y, 0)
                        self.assertLessEqual(
                            rect.y + rect.height,
                            ventana.banda.GetClientSize().height)

    def test_p7_la_fila_visible_es_la_de_cuatro_botones(self):
        if ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se pinta nada")
        for biblioteca in (None, _biblioteca_de("Rock")):
            with self.subTest(con_carpeta=biblioteca is not None):
                self._cancelar_ventana()
                self._abrir(ControlFalso(biblioteca=biblioteca))
                self.assertFalse(hasattr(self.ventana, "btn_carpeta"))
                self.assertFalse(hasattr(self.ventana, "btn_igualar"))
                self.assertFalse(hasattr(self.ventana, "btn_examinar"))
                for boton in (self.ventana.btn_enlace,
                              self.ventana.btn_nueva,
                              self.ventana.btn_mas,
                              self.ventana.btn_cerrar):
                    self.assertNotEqual(
                        boton.GetBackgroundColour(), _T.primary)

    def test_p7_abre_en_960_por_752_y_su_minimo_es_860_por_700(self):
        area = wx.Display().GetClientArea()
        alto = (self.ventana.FromDIP(752)
                if area.height >= self.ventana.FromDIP(752)
                else self.ventana.FromDIP(700))
        self.assertEqual(
            (self.ventana.GetSize().width, self.ventana.GetSize().height),
            (min(self.ventana.FromDIP(960), area.width),
             min(alto, area.height)))
        self.assertEqual(
            (self.ventana.GetMinSize().width,
             self.ventana.GetMinSize().height),
            (min(self.ventana.FromDIP(860), area.width),
             min(self.ventana.FromDIP(700), area.height)))
        estilo = self.ventana.GetWindowStyle()
        self.assertTrue(estilo & wx.RESIZE_BORDER)
        self.assertTrue(estilo & wx.MAXIMIZE_BOX)

    def _banda_dentro(self, banda, rect, grande):
        return (rect.x >= grande.x and rect.y >= grande.y
                and rect.x + rect.width <= grande.x + grande.width
                and rect.y + rect.height <= grande.y + grande.height)

    def _verificar_banda_sin_solapes(self, ventana):
        banda = ventana.banda
        controles = list(banda._botones()) + [banda.volumen]
        grande = banda.GetClientRect()
        rects = []
        for control in controles:
            rect = control.GetRect()
            self.assertGreater(rect.width, 0, control.GetName())
            self.assertGreater(rect.height, 0, control.GetName())
            self.assertTrue(self._banda_dentro(banda, rect, grande),
                            (control.GetName(), rect, grande))
            rects.append(rect)
        for indice, rect in enumerate(rects):
            for otro in rects[indice + 1:]:
                self.assertFalse(rect.Intersects(otro), (rect, otro))
        panel = banda.volumen
        slider = panel.deslizador
        self.assertTrue(self._banda_dentro(
            panel, slider.GetRect(), panel.GetClientRect()))
        for texto in (banda._titular, banda._detalle):
            if not texto.IsShown():
                continue
            rect = texto.GetRect()
            self.assertTrue(self._banda_dentro(banda, rect, grande))
            self.assertLessEqual(rect.GetRight(),
                                 banda.btn_aleatorio.GetPosition().x)
            for control in controles:
                self.assertFalse(rect.Intersects(control.GetRect()),
                                 (texto.GetName(), rect, control.GetRect()))
        self.assertEqual(banda._titular.GetLabel(),
                         banda._titular.GetName())
        self.assertEqual(banda._detalle.GetLabel(),
                         banda._detalle.GetName())

    def test_p5_nada_se_superpone_ni_se_corta_en_el_minimo_960_y_maximizada(
            self):
        for codigo in ("es", "en"):
            gestor = ingles() if codigo == "en" else None
            if gestor is not None:
                gestor.__enter__()
            try:
                estado = _estado("Rock")
                control = ControlFalso(
                    biblioteca=_biblioteca_de("Rock"), estado=estado)
                ventana = self._abrir(control)
                ventana.ShowWithoutActivating()
                area = wx.Display().GetClientArea()
                minimo = ventana.GetMinSize()
                ventana.SetSize(minimo)
                ventana.Layout()
                wx.Yield()
                self.assertEqual(ventana.GetSize(), minimo)
                self._verificar_banda_sin_solapes(ventana)
                tamano_960 = (
                    min(ventana.FromDIP(960), area.width),
                    min(ventana.FromDIP(700), area.height))
                ventana.SetSize(tamano_960)
                ventana.Layout()
                wx.Yield()
                self._verificar_banda_sin_solapes(ventana)
                ventana.Maximize()
                ventana.Layout()
                wx.Yield()
                self.assertTrue(ventana.IsMaximized())
                self._verificar_banda_sin_solapes(ventana)
            finally:
                self._cancelar_ventana()
                if gestor is not None:
                    gestor.__exit__(None, None, None)

    def test_p6_la_ventana_crece_sus_listas_al_agrandarla_y_maximizar(self):
        ventana = self._abrir(ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz"), cola_visible=True))
        ventana.ShowWithoutActivating()
        ventana.SetSize(ventana.GetMinSize())
        ventana.Layout()
        wx.Yield()
        listas = (ventana.lb_colecciones, ventana.lb_temas, ventana.lb_cola)
        antes = [(lista.GetSize().width, lista.GetSize().height)
                 for lista in listas]
        area = wx.Display().GetClientArea()
        ventana.SetSize((
            min(ventana.FromDIP(1200), area.width),
            min(ventana.FromDIP(900), area.height)))
        ventana.Layout()
        wx.Yield()
        despues = [(lista.GetSize().width, lista.GetSize().height)
                   for lista in listas]
        for antes_lista, despues_lista in zip(antes, despues):
            self.assertTrue(
                despues_lista[0] > antes_lista[0]
                or despues_lista[1] > antes_lista[1],
                (antes_lista, despues_lista))
        ventana.Maximize()
        wx.Yield()
        self.assertTrue(ventana.IsMaximized())

    def test_p1_las_listas_reparten_lo_que_sobra_tres_a_uno_y_sin_separador(
            self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock"),
                                 cola_visible=True))
        sizer = self._panel().GetSizer()
        self.assertIsInstance(sizer, wx.FlexGridSizer)
        self.assertTrue(sizer.IsRowGrowable(0))
        self.assertTrue(sizer.IsRowGrowable(2))
        self.assertFalse(sizer.IsRowGrowable(1))
        self.assertFalse(any(
            isinstance(hijo, wx.StaticLine)
            for hijo in self._panel().GetChildren()))

    def test_p5_la_banda_sigue_al_control_que_refresca_la_cola(self):
        temas = (Tema("C:/Musica/uno.mp3", "Uno", artista="Ana",
                      duracion_ms=187000),
                 Tema("C:/Musica/dos.mp3", "Dos", artista="Beto",
                      duracion_ms=200000))
        estado = EstadoMusica(temas, 0, False, False, 50, False)
        control = ControlQueRefresca(estado=estado)
        self._abrir(control)
        control.ventana = self.ventana
        banda = self.ventana.banda
        self.assertEqual(banda._titular.GetName(), "Uno")
        self.assertEqual(banda._detalle.GetName(), "Ana, 0:00 de 3:07")
        self.assertEqual(banda.btn_reproducir.simbolo, "pause")
        self._pulsar(banda.btn_siguiente)
        self.assertEqual(banda._titular.GetName(), "Dos")
        self.assertEqual(banda._detalle.GetName(), "Beto, 0:00 de 3:20")
        self._pulsar(banda.btn_reproducir)
        self.assertTrue(banda._detalle.GetName().startswith("En pausa"))
        self.assertEqual(banda.btn_reproducir.simbolo, "play")
        self._pulsar(banda.btn_reproducir)
        self.assertFalse(banda._detalle.GetName().startswith("En pausa"))
        self.assertEqual(banda.btn_reproducir.simbolo, "pause")
        control.estado_actual = EstadoMusica(
            temas, 1, False, True, 50, False)
        self.ventana.refrescar_cola()
        self.assertEqual(banda._titular.GetName(), "No hay música sonando")
        self.assertIsNone(banda._avance)

    def _pulsar(self, boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)

    def _cancelar_ventana(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            destruir(self.ventana)
            self.ventana = None

    # ── Varias filas elegidas ──────────────────────────────────────────────

    def test_canciones_y_cola_aceptan_varias_filas_y_colecciones_no(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz")))
        self.assertFalse(
            self.ventana.lb_temas.GetWindowStyleFlag() & wx.LC_SINGLE_SEL)
        self.assertFalse(
            self.ventana.lb_cola.GetWindowStyleFlag() & wx.LC_SINGLE_SEL)
        self.assertIsInstance(self.ventana.lb_colecciones, wx.ListBox)
        self.assertTrue(
            self.ventana.lb_colecciones.GetWindowStyleFlag() & wx.LB_SINGLE)

    def test_varias_canciones_actuan_todas_en_orden_en_cada_accion(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"),
                 Tema("C:/Musica/blues.mp3", "Blues"))
        self._crear_lista("Mía")
        control = ControlFalso(biblioteca=_biblioteca_con(temas),
                               carpeta_listas=self.carpeta_listas)
        self._abrir(control)
        for indice in range(3):
            self.ventana.lb_temas.Select(indice)

        for accion, nombre in (
                (musica_menus.ACCION_AHORA, "reproducir_ahora"),
                (musica_menus.ACCION_CONTINUACION, "poner_a_continuacion"),
                (musica_menus.ACCION_AGREGAR, "agregar_al_final")):
            self.ventana._canciones.ejecutar(accion)
            self.assertIn((nombre, temas), control.llamadas)

        def elegir(menu, _posicion=None):
            for item in menu.GetMenuItems():
                if item.GetItemLabelText() == "Mía":
                    menu.ProcessEvent(wx.CommandEvent(
                        wx.EVT_MENU.typeId, item.GetId()))
                    break

        with mock.patch.object(self.ventana.lb_temas, "PopupMenu",
                               side_effect=elegir):
            self.ventana._canciones.ejecutar(
                musica_menus.ACCION_AGREGAR_A_LISTA)
        self.assertIn(("agregar_a_lista", "Mía", temas), control.llamadas)

        with mock.patch.object(self.ventana, "_nueva_lista") as nueva:
            opciones = dict(self.ventana._opciones_agregar_a_lista())
            opciones["&Nueva lista…"]()
        nueva.assert_called_once_with(list(temas))

    def test_varias_filas_frenan_las_acciones_de_una_sola_fila(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"),
                 Tema("C:/Musica/blues.mp3", "Blues"))
        control = ControlFalso(biblioteca=_biblioteca_con(temas))
        self._abrir(control)
        for indice in range(3):
            self.ventana.lb_temas.Select(indice)
        with mock.patch.object(lista_acciones, "anunciar") as avisar:
            self.ventana._canciones.ejecutar(
                musica_menus.ACCION_TODO_DESDE_AQUI)
        avisar.assert_called_once_with("Elige un solo elemento para esta acción.")
        self.assertNotIn("reproducir_desde_aqui", control.nombres())

        estado = _estado("A", "B", "C")
        control.estado_actual = estado
        control.cola = estado.cola
        self.ventana.refrescar_cola()
        for indice in range(3):
            self.ventana.lb_cola.Select(indice)
        with mock.patch.object(lista_acciones, "anunciar") as avisar:
            for accion in (musica_menus.ACCION_REPRODUCIR,
                           musica_menus.ACCION_SUBIR,
                           musica_menus.ACCION_BAJAR):
                self.ventana._cola.ejecutar(accion)
        self.assertEqual(avisar.call_args_list,
                         [mock.call("Elige un solo elemento para esta acción.")] * 3)
        self.assertNotIn("reproducir_desde", control.nombres())
        self.assertNotIn("mover_en_cola", control.nombres())

    def test_eliminar_varias_de_una_lista_propia_pasa_todos_los_indices(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"),
                 Tema("C:/Musica/blues.mp3", "Blues"))
        self._crear_lista("Mía", temas)
        control = ControlFalso(carpeta_listas=self.carpeta_listas,
                               temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        for indice in range(3):
            self.ventana.lb_temas.Select(indice)
        self.ventana._canciones.ejecutar(musica_menus.ACCION_QUITAR_DE_LISTA)
        self.assertIn(("quitar_varios_de_lista", "Mía", (0, 1, 2)),
                      control.llamadas)

    def test_eliminar_varias_de_la_cola_pasa_todos_los_indices(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        estado = _estado("A", "B", "C", "D")
        control.estado_actual = estado
        control.cola = estado.cola
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.Select(0)
        self.ventana.lb_cola.Select(2)
        self.ventana._cola.ejecutar(musica_menus.ACCION_QUITAR)
        self.assertIn(("quitar_varios_de_cola", (0, 2)), control.llamadas)

    # ── Teclas de la Biblioteca ────────────────────────────────────────────

    def _tecla_temas(self, tipo, codigo, mods=0):
        evento = wx.KeyEvent(tipo)
        evento.SetKeyCode(codigo)
        evento.SetControlDown(bool(mods & wx.MOD_CONTROL))
        evento.SetShiftDown(bool(mods & wx.MOD_SHIFT))
        evento.SetAltDown(bool(mods & wx.MOD_ALT))
        self.ventana.lb_temas.GetEventHandler().ProcessEvent(evento)

    def _tecla_colecciones(self, tipo, codigo, mods=0):
        evento = wx.KeyEvent(tipo)
        evento.SetKeyCode(codigo)
        evento.SetControlDown(bool(mods & wx.MOD_CONTROL))
        evento.SetShiftDown(bool(mods & wx.MOD_SHIFT))
        evento.SetAltDown(bool(mods & wx.MOD_ALT))
        self.ventana.lb_colecciones.GetEventHandler().ProcessEvent(evento)

    def test_intro_reproduce_ahora_el_elegido(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        self._tecla_temas(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        tema = control._biblio.temas()[1]
        self.assertIn(("reproducir_ahora", (tema,)), control.llamadas)

    def test_mayus_mas_intro_pone_a_continuacion(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_RETURN, wx.MOD_SHIFT)
        tema = control._biblio.temas()[1]
        self.assertIn(("poner_a_continuacion", (tema,)), control.llamadas)

    def test_control_mas_intro_agrega_al_final(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_RETURN, wx.MOD_CONTROL)
        tema = control._biblio.temas()[1]
        self.assertIn(("agregar_al_final", (tema,)), control.llamadas)

    def test_sin_seleccion_intro_no_llama_a_nada(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(wx.NOT_FOUND)
        self._tecla_temas(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertNotIn("reproducir_ahora", control.nombres())

    def test_suprimir_con_la_carpeta_dice_que_es_solo_en_una_lista_propia(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(0)
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_DELETE)
        self.assertNotIn("quitar_de_lista", control.nombres())
        anunciar.assert_called_once_with("Solo en una lista propia.")

    def test_suprimir_en_una_lista_propia_quita_ese_indice(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"))
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        self.ventana.lb_temas.SetSelection(1)
        self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_DELETE)
        self.assertIn(("quitar_de_lista", "Mía", 1), control.llamadas)

    def test_tecla_de_aplicaciones_abre_el_menu_de_la_biblioteca(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(0)
        with mock.patch.object(
                self.ventana._canciones, "_abrir_menu") as menu:
            self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_WINDOWS_MENU)
        menu.assert_called_once_with()

    def test_mayus_f10_abre_el_menu_de_la_biblioteca(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(
                self.ventana._canciones, "_abrir_menu") as menu:
            self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_F10, wx.MOD_SHIFT)
        menu.assert_called_once_with()

    # ── Colecciones ────────────────────────────────────────────────────────

    def test_colecciones_trae_biblioteca_y_listas(self):
        real = Path(self.tmp.name) / "rock.mp3"
        real.write_bytes(b"audio")
        temas = (Tema(str(real.resolve()), "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(carpeta_listas=self.carpeta_listas,
                               temas_listas={"Mía": temas})
        self._abrir(control)
        self.assertEqual(self.ventana.lb_colecciones.GetStrings(),
                         ["Biblioteca", "Mía: 1"])
        self.assertEqual(self.ventana.lb_colecciones.GetSelection(), 0)

    def test_agregar_a_una_lista_conserva_la_cantidad_de_la_biblioteca(self):
        real = Path(self.tmp.name) / "rock.mp3"
        real.write_bytes(b"audio")
        temas = (Tema(str(real.resolve()), "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz"),
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control)
        self.assertEqual(
            self.ventana.lb_colecciones.GetString(0), "Biblioteca: 2")
        self.ventana.lb_colecciones.SetSelection(1)
        self.ventana._cambiar_coleccion(Evento())
        self.ventana.lb_temas.SetSelection(0)
        opciones = dict(self.ventana._opciones_agregar_a_lista())
        opciones["Mía"]()
        self.assertEqual(
            self.ventana.lb_colecciones.GetString(0), "Biblioteca: 2")

    def test_elegir_una_lista_carga_sus_temas(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"))
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control)
        self.ventana.lb_colecciones.SetSelection(1)
        self.ventana._cambiar_coleccion(Evento())
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Rock", "Jazz"])

    def test_elegir_biblioteca_vuelve_a_la_carpeta(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz"),
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control)
        self.ventana.lb_colecciones.SetSelection(1)
        self.ventana._cambiar_coleccion(Evento())
        self.ventana.lb_colecciones.SetSelection(0)
        self.ventana._cambiar_coleccion(Evento())
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Rock", "Jazz"])

    def test_intro_en_biblioteca_reproduce_todo_aunque_filtre(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.txt_buscar.SetValue("jazz")
        self.ventana.lb_colecciones.SetSelection(0)
        self._tecla_colecciones(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertIn(
            ("reproducir_desde_aqui", tuple(control._biblio.temas()), 0),
            control.llamadas)

    def test_intro_en_biblioteca_cargando_no_llama_a_nada(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana._cargando = True
        self._tecla_colecciones(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertNotIn("reproducir_desde_aqui", control.nombres())

    def test_intro_en_una_lista_reproduce_la_lista_guardada(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        self._tecla_colecciones(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertIn(("reproducir_lista_guardada", "Mía"),
                      control.llamadas)

    def test_suprimir_en_biblioteca_no_llama_a_nada(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(lista_acciones, "anunciar"):
            self._tecla_colecciones(wx.wxEVT_KEY_DOWN, wx.WXK_DELETE)
        self.assertNotIn("borrar_lista", control.nombres())

    def test_suprimir_en_una_lista_confirmada_la_borra(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        with mock.patch.object(musica_ventana_acciones, "_confirmar_borrar",
                               return_value=True):
            self._tecla_colecciones(wx.wxEVT_KEY_DOWN, wx.WXK_DELETE)
        self.assertIn(("borrar_lista", "Mía"), control.llamadas)
        self.assertEqual(self.ventana.lb_colecciones.GetSelection(), 0)

    def test_suprimir_en_una_lista_cancelada_no_borra(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        with mock.patch.object(musica_ventana_acciones, "_confirmar_borrar",
                               return_value=False):
            self._tecla_colecciones(wx.wxEVT_KEY_DOWN, wx.WXK_DELETE)
        self.assertNotIn("borrar_lista", control.nombres())

    def test_tecla_de_aplicaciones_abre_el_menu_de_colecciones(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(
                self.ventana._colecciones, "_abrir_menu") as menu:
            self._tecla_colecciones(wx.wxEVT_KEY_DOWN, wx.WXK_WINDOWS_MENU)
        menu.assert_called_once_with()

    def test_mayus_f10_abre_el_menu_de_colecciones(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(
                self.ventana._colecciones, "_abrir_menu") as menu:
            self._tecla_colecciones(
                wx.wxEVT_KEY_DOWN, wx.WXK_F10, wx.MOD_SHIFT)
        menu.assert_called_once_with()

    def test_las_acciones_de_colecciones_se_despiden(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        clase = musica_colecciones.ColeccionesVentanaMusica
        with mock.patch.object(clase, "_reproducir_coleccion") as reproducir, \
                mock.patch.object(
                    clase, "_agregar_coleccion_a_cola") as agregar, \
                mock.patch.object(clase, "_editar_lista") as editar, \
                mock.patch.object(clase, "_renombrar_lista") as renombrar, \
                mock.patch.object(clase, "_borrar_lista") as borrar, \
                mock.patch.object(clase, "_nueva_lista") as nueva:
            self._abrir(control, abrir_listas=True)
            for accion in (musica_menus.ACCION_REPRODUCIR_COLECCION,
                           musica_menus.ACCION_AGREGAR_COLECCION,
                           musica_menus.ACCION_EDITAR_LISTA,
                           musica_menus.ACCION_RENOMBRAR_LISTA,
                           musica_menus.ACCION_BORRAR_LISTA,
                           musica_menus.ACCION_NUEVA_LISTA):
                self.ventana._colecciones.ejecutar(accion)
        reproducir.assert_called_once_with()
        agregar.assert_called_once_with()
        editar.assert_called_once_with()
        renombrar.assert_called_once_with()
        borrar.assert_called_once_with()
        nueva.assert_called_once_with()

    def test_ctrl_intro_en_una_lista_agrega_toda_la_lista_al_final(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"))
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        self._tecla_colecciones(
            wx.wxEVT_KEY_DOWN, wx.WXK_RETURN, wx.MOD_CONTROL)
        self.assertIn(("agregar_al_final", temas), control.llamadas)

    def test_f2_cambia_el_nombre_y_deja_elegida_la_lista(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        with mock.patch.object(
                musica_ventana_acciones, "_pedir_nombre",
                return_value="Otra"), \
                mock.patch.object(self.ventana, "_leer_nombres",
                                  return_value=["Otra"]):
            self._tecla_colecciones(wx.wxEVT_KEY_DOWN, wx.WXK_F2)
        self.assertIn(("renombrar_lista", "Mía", "Otra"), control.llamadas)
        self.assertEqual(self.ventana.lb_colecciones.GetSelection(), 1)
        self.assertEqual(self.ventana._fuente, "Otra")

    def test_p2_biblioteca_dice_solo_en_una_lista_propia(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana.lb_colecciones.SetSelection(0)
        menu = self.ventana._colecciones._construir_menu()
        self.addCleanup(menu.Destroy)
        for base in ("&Editar lista…", "Cambiar n&ombre…",
                     "E&liminar lista…"):
            etiquetas = [item.GetItemLabel()
                         for item in menu.GetMenuItems()]
            self.assertFalse(any(etiqueta.startswith(base)
                                 for etiqueta in etiquetas))
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            for clave in (musica_menus.ACCION_EDITAR_LISTA,
                          musica_menus.ACCION_RENOMBRAR_LISTA,
                          musica_menus.ACCION_BORRAR_LISTA):
                self.ventana._colecciones.ejecutar(clave)
        self.assertEqual(anunciar.call_args_list,
                         [mock.call("Solo en una lista propia.")] * 3)
        self.assertNotIn("borrar_lista", control.nombres())

    def test_p3_una_cantidad_nueva_pone_al_dia_sin_recargar_ni_mover(self):
        rock = Path(self.tmp.name) / "rock.mp3"
        rock.write_bytes(b"audio")
        jazz = Path(self.tmp.name) / "jazz.mp3"
        jazz.write_bytes(b"audio")
        temas = (Tema(str(rock.resolve()), "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control)
        self.ventana.lb_colecciones.SetSelection(1)
        self.ventana._cambiar_coleccion(Evento())
        self._crear_lista("Mía", (
            Tema(str(rock.resolve()), "Rock"),
            Tema(str(jazz.resolve()), "Jazz")))
        with mock.patch.object(
                self.ventana.lb_colecciones, "Set") as poner, \
                mock.patch.object(
                    self.ventana.lb_colecciones, "Clear") as limpiar, \
                mock.patch.object(
                    self.ventana.lb_colecciones, "Delete") as borrar, \
                mock.patch.object(
                    self.ventana.lb_colecciones, "Insert") as insertar, \
                mock.patch.object(
                    self.ventana.lb_colecciones, "SetString") as setstring, \
                mock.patch.object(
                    self.ventana.lb_colecciones, "SetFocus") as foco:
            self.ventana._refrescar_cantidades_colecciones()
        poner.assert_not_called()
        limpiar.assert_not_called()
        borrar.assert_not_called()
        insertar.assert_not_called()
        foco.assert_not_called()
        setstring.assert_called_once()
        self.assertEqual(setstring.call_args.args[0], 1)
        self.assertIn("Mía: 2", setstring.call_args.args[1])
        self.assertEqual(self.ventana.lb_colecciones.GetSelection(), 1)

    def test_crear_una_lista_la_deja_elegida(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        temas = (control._biblio.temas()[0],)
        with mock.patch.object(
                musica_editor_lista, "pedir_lista",
                return_value=("Mía", temas)), \
                mock.patch.object(self.ventana, "_leer_nombres",
                                  return_value=["Mía"]):
            self.ventana._nueva_lista()
        self.assertEqual(self.ventana.lb_colecciones.GetSelection(), 1)
        self.assertEqual(self.ventana._fuente, "Mía")

    # ── Teclas de la Cola ──────────────────────────────────────────────────

    def _tecla_cola(self, tipo, codigo, mods=0):
        evento = wx.KeyEvent(tipo)
        evento.SetKeyCode(codigo)
        evento.SetControlDown(bool(mods & wx.MOD_CONTROL))
        evento.SetShiftDown(bool(mods & wx.MOD_SHIFT))
        evento.SetAltDown(bool(mods & wx.MOD_ALT))
        self.ventana.lb_cola.GetEventHandler().ProcessEvent(evento)

    def test_intro_en_la_cola_reproduce_desde_esa_fila(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz")
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(1)
        self._tecla_cola(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertIn(("reproducir_desde", 1), control.llamadas)

    def test_suprimir_en_la_cola_quita(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz")
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(1)
        self._tecla_cola(wx.wxEVT_KEY_DOWN, wx.WXK_DELETE)
        self.assertIn(("quitar_de_cola", 1), control.llamadas)

    def test_alt_arriba_y_abajo_mueven(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz")
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(1)
        self._tecla_cola(wx.wxEVT_KEY_DOWN, wx.WXK_UP, wx.MOD_ALT)
        self.assertEqual(self.ventana.lb_cola.GetSelection(), 0)
        self._tecla_cola(wx.wxEVT_KEY_DOWN, wx.WXK_DOWN, wx.MOD_ALT)
        self.assertEqual(self.ventana.lb_cola.GetSelection(), 1)
        self.assertIn(("mover_en_cola", 1, -1), control.llamadas)
        self.assertIn(("mover_en_cola", 0, 1), control.llamadas)

    def test_tecla_de_aplicaciones_abre_el_menu_de_la_cola(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(self.ventana._cola, "_abrir_menu") as menu:
            self._tecla_cola(wx.wxEVT_KEY_DOWN, wx.WXK_WINDOWS_MENU)
        menu.assert_called_once_with()

    def test_mayus_f10_abre_el_menu_de_la_cola(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(self.ventana._cola, "_abrir_menu") as menu:
            self._tecla_cola(wx.wxEVT_KEY_DOWN, wx.WXK_F10, wx.MOD_SHIFT)
        menu.assert_called_once_with()

    def test_cada_lista_responde_solo_a_sus_teclas(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock")
        self.ventana.refrescar_cola()
        self.ventana.lb_temas.SetSelection(0)
        self.ventana.lb_cola.SetSelection(0)
        self._tecla_temas(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertNotIn("reproducir_desde", control.nombres())
        control.llamadas.clear()
        self._tecla_cola(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertNotIn("reproducir_ahora", control.nombres())

    # ── Cola plegable ──────────────────────────────────────────────────────

    def test_la_cola_arranca_oculta_de_fabrica(self):
        self.assertFalse(self.ventana.lb_cola.IsShown())
        self.assertEqual(self.ventana.btn_cola.GetLabel(),
                         "Mostrar c&ola")
        self.assertEqual(self.ventana.btn_cola.GetName(),
                         "Mostrar cola")

    def test_lo_guardado_visible_se_respeta_al_abrir(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock"),
                                 cola_visible=True))
        self.assertTrue(self.ventana.lb_cola.IsShown())
        self.assertEqual(self.ventana.btn_cola.GetLabel(),
                         "Ocultar c&ola")
        self.assertEqual(self.ventana.btn_cola.GetName(),
                         "Ocultar cola")

    def test_el_boton_muestra_la_cola_con_foco_y_anuncio(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        control.cola = tuple(
            Tema(f"C:/Musica/t{i}.mp3", f"T{i}") for i in range(5))
        self._abrir(control)
        with mock.patch.object(self.ventana.lb_cola, "SetFocus") as foco:
            self.ventana._alternar_cola()
        self.assertTrue(self.ventana.lb_cola.IsShown())
        foco.assert_called_once_with()
        self.assertEqual(self.ventana.btn_cola.GetLabel(),
                         "Ocultar c&ola")
        self.assertIn("Cola visible, 5 canciones", self.anuncios)
        self.assertIn(("recordar_cola_visible", True), control.llamadas)

    def test_el_boton_muestra_un_tema_en_singular(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        control.cola = (Tema("C:/Musica/t.mp3", "T"),)
        self._abrir(control)
        with mock.patch.object(self.ventana.lb_cola, "SetFocus"):
            self.ventana._alternar_cola()
        self.assertIn("Cola visible, 1 canción", self.anuncios)

    def test_el_boton_muestra_la_cola_vacia(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        with mock.patch.object(self.ventana.lb_cola, "SetFocus"):
            self.ventana._alternar_cola()
        self.assertIn("Cola visible, vacía", self.anuncios)

    def test_el_boton_oculta_la_cola_con_foco_y_anuncio(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"),
                               cola_visible=True)
        self._abrir(control)
        with mock.patch.object(self.ventana.btn_cola, "SetFocus") as foco:
            self.ventana._alternar_cola()
        self.assertFalse(self.ventana.lb_cola.IsShown())
        foco.assert_called_once_with()
        self.assertEqual(self.ventana.btn_cola.GetLabel(),
                         "Mostrar c&ola")
        self.assertIn("Cola oculta", self.anuncios)
        self.assertIn(("recordar_cola_visible", False), control.llamadas)

    # ── Filtros por artista y orden ───────────────────────────────────────

    def _elegir(self, cuadro, indice):
        cuadro.SetSelection(indice)
        evento = wx.CommandEvent(wx.EVT_CHOICE.typeId, cuadro.GetId())
        cuadro.GetEventHandler().ProcessEvent(evento)

    def test_los_filtros_arrancan_ocultos_y_fuera_del_orden_de_tab(self):
        self.assertFalse(self.ventana.filtros.visibles)
        self.assertEqual(self.ventana.filtros.btn.GetLabel(),
                         "Mostrar fi&ltros")
        self.assertEqual(self.ventana.filtros.btn.GetName(),
                         "Mostrar filtros")
        self.assertFalse(self.ventana.filtros.cb_mostrar.IsShown())
        self.assertFalse(self.ventana.filtros.cb_ordenar.IsShown())
        self.assertFalse(self.ventana.filtros.lb_mostrar.IsShown())
        self.assertFalse(self.ventana.filtros.lb_ordenar.IsShown())

    def test_lo_guardado_visible_se_respeta_al_abrir_los_filtros(self):
        self._abrir(ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            filtros_guardados=(True, "", "coleccion")))
        self.assertTrue(self.ventana.filtros.visibles)
        self.assertEqual(self.ventana.filtros.btn.GetLabel(),
                         "Mostrar fi&ltros")
        self.assertEqual(self.ventana.filtros.btn.GetName(),
                         "Mostrar filtros")
        self.assertTrue(self.ventana.filtros.cb_mostrar.IsShown())
        self.assertTrue(self.ventana.filtros.cb_ordenar.IsShown())

    def test_el_boton_muestra_los_filtros_con_foco_y_anuncio(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(
                self.ventana.filtros.cb_mostrar, "SetFocus") as foco:
            self.ventana.filtros.alternar()
        self.assertTrue(self.ventana.filtros.cb_mostrar.IsShown())
        foco.assert_called_once_with()
        self.assertEqual(self.ventana.filtros.btn.GetLabel(),
                         "Mostrar fi&ltros")
        self.assertIn("Filtros visibles", self.anuncios)
        self.assertIn(("recordar_filtros", True, "", "coleccion"),
                      control.llamadas)

    def test_el_boton_oculta_los_filtros_con_foco_y_anuncio(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            filtros_guardados=(True, "", "coleccion"))
        self._abrir(control)
        with mock.patch.object(self.ventana.filtros.btn, "SetFocus") as foco:
            self.ventana.filtros.alternar()
        self.assertFalse(self.ventana.filtros.cb_mostrar.IsShown())
        foco.assert_called_once_with()
        self.assertEqual(self.ventana.filtros.btn.GetLabel(),
                         "Mostrar fi&ltros")
        self.assertIn("Filtros ocultos", self.anuncios)
        self.assertIn(("recordar_filtros", False, "", "coleccion"),
                      control.llamadas)

    def test_elegir_artista_y_orden_se_combina_con_buscar(self):
        biblioteca = _biblioteca_con((
            Tema("C:/Musica/zeta.mp3", "Zeta", artista="Ana",
                 duracion_ms=3000),
            Tema("C:/Musica/alfa.mp3", "Alfa", artista="Luis",
                 duracion_ms=1000),
            Tema("C:/Musica/beta.mp3", "Beta", artista="Ana & Luis",
                 duracion_ms=2000),
        ))
        self._abrir(ControlFalso(
            biblioteca=biblioteca,
            filtros_guardados=(True, "", "coleccion")))
        self.ventana.txt_buscar.SetValue("a")
        self.ventana._al_filtrar(Evento())
        self._elegir(
            self.ventana.filtros.cb_mostrar,
            self.ventana.filtros.cb_mostrar.GetStrings().index(
                "Ana, 2 canciones"))
        self._elegir(
            self.ventana.filtros.cb_ordenar,
            [clave for clave, _etiqueta
             in filtros.CRITERIOS].index(filtros.CRITERIO_TITULO))
        self.assertEqual(
            [tema.titulo for tema in self.ventana._temas_filtrados],
            ["Beta", "Zeta"])
        self.assertEqual(
            self.ventana.lb_temas.GetStrings(),
            ["Beta, Ana & Luis, 0:02", "Zeta, Ana, 0:03"])

    def test_ocultar_los_filtros_devuelve_todas_y_mostrarlos_filtra(self):
        biblioteca = _biblioteca_con((
            Tema("C:/Musica/uno.mp3", "Uno", artista="Ana"),
            Tema("C:/Musica/dos.mp3", "Dos", artista="Luis"),
            Tema("C:/Musica/tres.mp3", "Tres", artista="Ana"),
        ))
        self._abrir(ControlFalso(
            biblioteca=biblioteca,
            filtros_guardados=(True, "", "coleccion")))
        self._elegir(
            self.ventana.filtros.cb_mostrar,
            self.ventana.filtros.cb_mostrar.GetStrings().index(
                "Ana, 2 canciones"))
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Uno, Ana", "Tres, Ana"])
        with mock.patch.object(
                musica_ventana.wx, "CallLater") as aviso:
            self.ventana.filtros.alternar()
        aviso.assert_not_called()
        self.assertFalse(self.ventana.filtros.visibles)
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Uno, Ana", "Dos, Luis", "Tres, Ana"])
        self.assertIn("Filtros ocultos", self.anuncios)
        self.ventana.filtros.alternar()
        self.assertTrue(self.ventana.filtros.visibles)
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Uno, Ana", "Tres, Ana"])
        self.assertIn("Filtros visibles", self.anuncios)
        self.assertEqual(self.ventana.filtros.artista, "ana")

    def test_al_cambiar_un_cuadro_programa_y_anuncia_la_cantidad(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz")))
        with mock.patch.object(
                musica_ventana.wx, "CallLater") as programar:
            self._elegir(
                self.ventana.filtros.cb_ordenar,
                [clave for clave, _etiqueta
                 in filtros.CRITERIOS].index(filtros.CRITERIO_TITULO))
        programar.assert_called_once_with(
            700, self.ventana._avisar_coincidencias, True)
        self.ventana._avisar_coincidencias(True)
        self.assertIn("2 canciones coinciden", self.anuncios)

    def test_el_artista_recordado_que_no_esta_muestra_todas(self):
        self._abrir(ControlFalso(
            biblioteca=_biblioteca_de("Rock", artista="Ana"),
            filtros_guardados=(True, "luis", "coleccion")))
        self.assertEqual(self.ventana.filtros.artista, filtros.TODAS)
        self.assertEqual(
            self.ventana.filtros.cb_mostrar.GetStringSelection(),
            "Todas las canciones")
        self.assertEqual(
            [tema.titulo for tema in self.ventana._temas_filtrados],
            ["Rock"])

    def test_recordar_los_filtros_al_cerrar_y_abrir(self):
        biblioteca = _biblioteca_con((
            Tema("C:/Musica/vieja.mp3", "Vieja", artista="Ana",
                 fecha_ns=1),
            Tema("C:/Musica/nueva.mp3", "Nueva", artista="Ana",
                 fecha_ns=2),
            Tema("C:/Musica/otra.mp3", "Otra", artista="Luis", fecha_ns=3),
        ))
        control = ControlFalso(biblioteca=biblioteca)
        self._abrir(control)
        self.ventana.filtros.alternar()
        self._elegir(
            self.ventana.filtros.cb_mostrar,
            self.ventana.filtros.cb_mostrar.GetStrings().index(
                "Ana, 2 canciones"))
        self._elegir(
            self.ventana.filtros.cb_ordenar,
            [clave for clave, _etiqueta
             in filtros.CRITERIOS].index(filtros.CRITERIO_RECIENTES))
        guardados = control.filtros_guardados()
        self.ventana._cancelar_temporizador()
        destruir(self.ventana)
        self.ventana = None
        self._abrir(ControlFalso(
            biblioteca=biblioteca, filtros_guardados=guardados))
        self.assertTrue(self.ventana.filtros.visibles)
        self.assertEqual(
            self.ventana.filtros.cb_mostrar.GetStringSelection(),
            "Ana, 2 canciones")
        self.assertEqual(
            self.ventana.filtros.cb_ordenar.GetStringSelection(),
            "Más recientes primero")
        self.assertEqual(
            [tema.titulo for tema in self.ventana._temas_filtrados],
            ["Nueva", "Vieja"])

    # ── Intro por el gancho de la ventana ──────────────────────────────────

    def _char_hook(self, keycode=wx.WXK_RETURN, mods=0):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(keycode)
        evento.SetControlDown(bool(mods & wx.MOD_CONTROL))
        evento.SetShiftDown(bool(mods & wx.MOD_SHIFT))
        evento.SetAltDown(bool(mods & wx.MOD_ALT))
        self.ventana.GetEventHandler().ProcessEvent(evento)

    def _doble_clic(self, lista):
        if isinstance(lista, wx.ListCtrl):
            evento = wx.ListEvent(
                wx.wxEVT_LIST_ITEM_ACTIVATED, lista.GetId())
            evento.SetIndex(int(lista.GetSelection()))
        else:
            evento = wx.CommandEvent(wx.EVT_LISTBOX_DCLICK.typeId,
                                     lista.GetId())
        evento.SetEventObject(lista)
        lista.GetEventHandler().ProcessEvent(evento)

    def test_intro_por_la_ventana_reproduce_ahora_el_elegido(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetFocus()
        self.ventana.lb_temas.SetSelection(1)
        self._tecla_temas(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        tema = control._biblio.temas()[1]
        self.assertIn(("reproducir_ahora", (tema,)), control.llamadas)

    def test_mayus_intro_por_la_ventana_pone_a_continuacion(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetFocus()
        self.ventana.lb_temas.SetSelection(1)
        self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_RETURN, wx.MOD_SHIFT)
        tema = control._biblio.temas()[1]
        self.assertIn(("poner_a_continuacion", (tema,)), control.llamadas)

    def test_control_intro_por_la_ventana_agrega_al_final(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetFocus()
        self.ventana.lb_temas.SetSelection(1)
        self._tecla_temas(wx.wxEVT_KEY_DOWN, wx.WXK_RETURN, wx.MOD_CONTROL)
        tema = control._biblio.temas()[1]
        self.assertIn(("agregar_al_final", (tema,)), control.llamadas)

    def test_intro_en_la_cola_por_el_gancho_del_control_reproduce_desde(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz")
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetFocus()
        self.ventana.lb_cola.SetSelection(1)
        self._tecla_cola(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertIn(("reproducir_desde", 1), control.llamadas)

    def test_intro_por_el_gancho_del_control_en_colecciones_reproduce(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        self.ventana.lb_colecciones.SetFocus()
        self._tecla_colecciones(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertIn(("reproducir_lista_guardada", "Mía"),
                      control.llamadas)

    def test_intro_por_la_ventana_en_el_buscador_no_acciona(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.txt_buscar.SetFocus()
        self.ventana.lb_temas.SetSelection(1)
        self._char_hook()
        self.assertNotIn("reproducir_ahora", control.nombres())
        self.assertNotIn("agregar_al_final", control.nombres())

    def test_doble_clic_en_colecciones_reproduce_la_lista(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        self._doble_clic(self.ventana.lb_colecciones)
        self.assertIn(("reproducir_lista_guardada", "Mía"),
                      control.llamadas)

    def test_doble_clic_en_la_biblioteca_reproduce_ahora(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        self._doble_clic(self.ventana.lb_temas)
        tema = control._biblio.temas()[1]
        self.assertIn(("reproducir_ahora", (tema,)), control.llamadas)

    def test_doble_clic_en_la_cola_reproduce_desde(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz")
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(1)
        self._doble_clic(self.ventana.lb_cola)
        self.assertEqual(control.nombres().count("reproducir_desde"), 1)
        self.assertIn(("reproducir_desde", 1), control.llamadas)

    # ── Buscador ───────────────────────────────────────────────────────────

    def test_escape_con_texto_borra_y_anuncia(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz")))
        self.ventana.txt_buscar.SetValue("jaz")
        self.ventana._tecla_buscar(Evento(wx.WXK_ESCAPE))
        self.assertEqual(self.ventana.txt_buscar.GetValue(), "")
        self.assertIn(anuncios.TEXTO_BUSQUEDA_BORRADA, self.anuncios)
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Rock", "Jazz"])

    def test_escape_sin_texto_cierra(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        with mock.patch.object(self.ventana, "_cerrar") as cerrar:
            self.ventana._tecla_buscar(Evento(wx.WXK_ESCAPE))
        cerrar.assert_called_once_with()

    def test_flecha_abajo_va_a_la_biblioteca(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        with mock.patch.object(self.ventana.lb_temas, "SetFocus") as foco:
            self.ventana._tecla_buscar(Evento(wx.WXK_DOWN))
        foco.assert_called_once_with()

    def test_avisa_cuantos_coinciden(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz")))
        self.ventana.txt_buscar.SetValue("jaz")
        self.ventana._al_filtrar(Evento())
        self.ventana._avisar_coincidencias()
        self.assertIn("1 canción coincide", self.anuncios)

    # ── Menús ──────────────────────────────────────────────────────────────

    def test_entradas_exactas_de_canciones(self):
        self.assertEqual(
            [etiqueta for etiqueta, _accion
             in musica_menus.entradas_canciones()],
            ["Reproducir &ahora", "Reproducir a &continuación",
             "A&gregar a la cola", "Reproducir &todo desde aquí",
             "Agregar a una &lista", "&Eliminar de esta lista"])

    def test_las_acciones_de_canciones_usan_las_etiquetas_en_ingles(self):
        with ingles():
            self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
            etiquetas = [accion.etiqueta
                         for accion in self.ventana._canciones._acciones]
        self.assertIn("Play &now", etiquetas)

    def test_entradas_exactas_de_colecciones(self):
        self.assertEqual(
            [etiqueta for etiqueta, _accion
             in musica_menus.entradas_colecciones()],
            ["&Reproducir", "A&gregar a la cola", "&Editar lista…",
             "Cambiar n&ombre…", "E&liminar lista…", "&Nueva lista…"])

    def test_entradas_exactas_de_la_cola(self):
        self.assertEqual(
            [etiqueta for etiqueta, _accion in musica_menus.entradas_cola()],
            ["&Reproducir", "&Eliminar", "&Subir", "&Bajar",
             "&Ir al que suena", "&Mezclar", "&Vaciar",
             "&Guardar como lista…"])

    def test_cada_accion_de_la_biblioteca_llama_a_lo_suyo(self):
        self._crear_lista("Mía", ())
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"),
                               carpeta_listas=self.carpeta_listas)
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        tema = control._biblio.temas()[1]
        self.ventana._canciones.ejecutar(musica_menus.ACCION_AHORA)
        self.ventana._canciones.ejecutar(musica_menus.ACCION_CONTINUACION)
        self.ventana._canciones.ejecutar(musica_menus.ACCION_AGREGAR)
        self.ventana._canciones.ejecutar(musica_menus.ACCION_TODO_DESDE_AQUI)
        opciones = dict(self.ventana._opciones_agregar_a_lista())
        opciones["Mía"]()
        self.assertIn(("reproducir_ahora", (tema,)), control.llamadas)
        self.assertIn(("poner_a_continuacion", (tema,)), control.llamadas)
        self.assertIn(("agregar_al_final", (tema,)), control.llamadas)
        self.assertIn(("agregar_a_lista", "Mía", (tema,)), control.llamadas)
        self.assertIn(
            ("reproducir_desde_aqui", tuple(control._biblio.temas()), 1),
            control.llamadas)

    # ── Canciones: opciones, caso vacío y nombres ──────────────────────────

    def test_p2_agregar_a_una_lista_lee_los_nombres_al_abrir(self):
        self._crear_lista("Mía", ())
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz"),
            carpeta_listas=self.carpeta_listas)
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(0)

        def opciones_del_menu():
            menu = self.ventana._canciones._construir_menu()
            self.addCleanup(menu.Destroy)
            item = next(item for item in menu.GetMenuItems()
                        if item.GetItemLabel().startswith("Agregar a una &lista"))
            submenu = item.GetSubMenu()
            return [entrada.GetItemLabel()
                    for entrada in submenu.GetMenuItems()]

        self.assertEqual(opciones_del_menu(), ["Mía", "&Nueva lista…"])
        listas.guardar(self.carpeta_listas, "Otra", ())
        self.assertEqual(opciones_del_menu(),
                         ["Mía", "Otra", "&Nueva lista…"])

        tema = control._biblio.temas()[0]

        def elegir(menu, _posicion=None):
            for item in menu.GetMenuItems():
                if item.GetItemLabelText() == "Mía":
                    menu.ProcessEvent(wx.CommandEvent(
                        wx.EVT_MENU.typeId, item.GetId()))
                    break

        with mock.patch.object(
                self.ventana.lb_temas, "PopupMenu", side_effect=elegir):
            self.assertTrue(self.ventana._canciones.ejecutar(
                musica_menus.ACCION_AGREGAR_A_LISTA))
        self.assertIn(("agregar_a_lista", "Mía", (tema,)), control.llamadas)

    def test_p2_nueva_lista_abre_el_editor_con_la_cancion_marcada(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(0)
        tema = control._biblio.temas()[0]
        with mock.patch.object(self.ventana, "_nueva_lista") as nueva:
            dict(self.ventana._opciones_agregar_a_lista())["&Nueva lista…"]()
        nueva.assert_called_once_with([tema])

    def test_p1_eliminar_de_esta_lista_no_sale_en_el_menu_de_la_biblioteca(
            self):
        menu = self.ventana._canciones._construir_menu()
        self.addCleanup(menu.Destroy)
        etiquetas = [item.GetItemLabel() for item in menu.GetMenuItems()
                     if not item.IsSeparator()]
        self.assertFalse(any(
            etiqueta.startswith("&Eliminar de esta lista")
            for etiqueta in etiquetas))
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.ventana._canciones.ejecutar(
                musica_menus.ACCION_QUITAR_DE_LISTA)
        anunciar.assert_called_once_with("Solo en una lista propia.")

    def test_p4_sin_canciones_muestra_una_sola_linea_y_no_acciona(self):
        control = ControlFalso(biblioteca=_biblioteca_de())
        self._abrir(control)
        self.assertEqual(
            self.ventana.lb_temas.GetStrings(),
            [musica_ventana_acciones.TEXTO_SIN_CANCIONES])
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.ventana._canciones.ejecutar(musica_menus.ACCION_AHORA)
        anunciar.assert_called_once_with(
            musica_ventana_acciones.TEXTO_SIN_CANCIONES)
        self.assertNotIn("reproducir_ahora", control.nombres())

    def test_p4_sin_coincidencias_muestra_la_linea_vacia(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana.txt_buscar.SetValue("zzz")
        self.ventana._aplicar_filtro()
        self.assertEqual(
            self.ventana.lb_temas.GetStrings(),
            [musica_ventana_acciones.TEXTO_SIN_CANCIONES])
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.ventana._canciones.ejecutar(musica_menus.ACCION_AHORA)
        anunciar.assert_called_once_with(
            musica_ventana_acciones.TEXTO_SIN_CANCIONES)
        self.assertNotIn("reproducir_ahora", control.nombres())

    def test_p4_mientras_carga_la_linea_es_la_de_carga_y_no_acciona(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana._cambiar_estado(_(TEXTO_CARGANDO))
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         [_(TEXTO_CARGANDO)])
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.ventana._canciones.ejecutar(musica_menus.ACCION_AHORA)
        anunciar.assert_called_once_with(_(TEXTO_CARGANDO))
        self.assertNotIn("reproducir_ahora", control.nombres())

    def test_p5_un_nombre_nuevo_pone_al_dia_sin_recargar_ni_mover(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"),
                 Tema("C:/Musica/blues.mp3", "Blues"))
        control = ControlFalso(biblioteca=_biblioteca_con(temas))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        nuevo = Tema("C:/Musica/jazz.mp3", "Jazz en vivo")
        with mock.patch.object(
                self.ventana.lb_temas, "SetString") as setstring, \
                mock.patch.object(
                    self.ventana.lb_temas, "Delete") as borrar, \
                mock.patch.object(
                    self.ventana.lb_temas, "Insert") as insertar, \
                mock.patch.object(
                    self.ventana.lb_temas, "Clear") as limpiar, \
                mock.patch.object(
                    self.ventana.lb_temas, "Set") as poner:
            self.ventana.actualizar_nombres({nuevo.origen: nuevo})
        setstring.assert_called_once()
        self.assertEqual(setstring.call_args.args[0], 1)
        self.assertIn("Jazz en vivo", setstring.call_args.args[1])
        borrar.assert_not_called()
        insertar.assert_not_called()
        limpiar.assert_not_called()
        poner.assert_not_called()
        self.assertEqual(self.ventana.lb_temas.GetSelection(), 1)

    def test_cada_accion_de_la_cola_llama_a_lo_suyo(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz")
        control.cola = control.estado_actual.cola
        self.ventana.refrescar_cola()
        for accion in (musica_menus.ACCION_REPRODUCIR,
                       musica_menus.ACCION_QUITAR,
                       musica_menus.ACCION_SUBIR,
                       musica_menus.ACCION_BAJAR,
                       musica_menus.ACCION_MEZCLAR,
                       musica_menus.ACCION_VACIAR):
            self.ventana.lb_cola.SetSelection(1)
            self.ventana._cola.ejecutar(accion)
        self.assertIn(("reproducir_desde", 1), control.llamadas)
        self.assertIn(("quitar_de_cola", 1), control.llamadas)
        self.assertIn(("mover_en_cola", 1, -1), control.llamadas)
        self.assertIn(("mover_en_cola", 1, 1), control.llamadas)
        self.assertIn(("mezclar_cola",), control.llamadas)
        self.assertIn(("vaciar_cola",), control.llamadas)

    def test_guardar_la_cola_como_lista_pide_el_nombre(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock")
        control.cola = control.estado_actual.cola
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(0)
        with mock.patch.object(
                musica_ventana_acciones, "_pedir_nombre",
                return_value="Copia"):
            self.ventana._cola.ejecutar(musica_menus.ACCION_GUARDAR_COLA)
        self.assertIn(("guardar_cola_como_lista", "Copia"), control.llamadas)

    def test_nueva_lista_abre_el_editor_y_guarda(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        self._abrir(control)
        temas = (control._biblio.temas()[0],)
        with mock.patch.object(
                musica_editor_lista, "pedir_lista",
                return_value=("Mía", temas)) as pedir:
            self.ventana._nueva_lista()
        self.assertEqual(pedir.call_args[0][1], "")
        self.assertIn(("guardar_lista", "Mía", temas, None), control.llamadas)

    def test_editar_la_lista_pide_y_guarda_renombrando(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        nuevo = (Tema("C:/Musica/jazz.mp3", "Jazz"),)
        with mock.patch.object(
                musica_editor_lista, "pedir_lista",
                return_value=("Otra", nuevo)) as pedir:
            self.ventana._editar_lista()
        self.assertEqual(pedir.call_args[0][1], "Mía")
        self.assertIn(("guardar_lista", "Otra", nuevo, "Mía"),
                      control.llamadas)

    def test_editar_lista_usa_la_biblioteca_actual_del_control(self):
        temas_lista = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas_lista)
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz"),
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas_lista})
        self._abrir(control, abrir_listas=True)
        self.assertIsNone(self.ventana._biblioteca)
        with mock.patch.object(
                musica_editor_lista, "pedir_lista",
                return_value=("Mía", temas_lista)) as pedir:
            self.ventana._editar_lista()
        self.assertEqual([t.titulo for t in pedir.call_args[0][2]],
                         ["Rock", "Jazz"])
        self.assertNotIn(("biblioteca",), control.llamadas)

    def test_editar_lista_sin_biblioteca_actual_la_pide_al_control(self):
        temas_lista = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas_lista)
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz"),
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas_lista})
        self._abrir(control, abrir_listas=True)
        with mock.patch.object(control, "biblioteca_actual",
                               return_value=None), \
                mock.patch.object(
                    musica_editor_lista, "pedir_lista",
                    return_value=("Mía", temas_lista)) as pedir:
            self.ventana._editar_lista()
        self.assertIn(("biblioteca",), control.llamadas)
        self.assertEqual([t.titulo for t in pedir.call_args[0][2]],
                         ["Rock", "Jazz"])

    def test_editar_lista_pasa_reproducir_al_editor(self):
        tema = Tema("C:/Musica/rock.mp3", "Rock")
        temas_lista = (tema,)
        self._crear_lista("Mía", temas_lista)
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas_lista})
        self._abrir(control, abrir_listas=True)
        with mock.patch.object(
                musica_editor_lista, "pedir_lista",
                return_value=("Mía", temas_lista)) as pedir:
            self.ventana._editar_lista()
        reproducir = pedir.call_args.kwargs["reproducir"]
        reproducir(tema)
        self.assertIn(("reproducir_ahora", (tema,)), control.llamadas)

    # ── Cola: refresco y «Ir al que suena» ─────────────────────────────────

    def test_refrescar_cola_conserva_la_seleccion(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz", "Blues")
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(1)
        control.estado_actual = _estado("Rock", "Jazz")
        self.ventana.refrescar_cola()
        self.assertEqual(self.ventana.lb_cola.GetSelection(), 1)
        control.estado_actual = _estado("Rock")
        self.ventana.refrescar_cola()
        self.assertEqual(self.ventana.lb_cola.GetSelection(), 0)

    def test_ir_al_que_suena_selecciona_su_fila(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", "Jazz", "Blues", posicion=2)
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(0)
        self.ventana._ir_al_que_suena()
        self.assertEqual(self.ventana.lb_cola.GetSelection(), 2)

    def test_la_cola_vacia_muestra_que_hacer_para_agregar(self):
        self.assertEqual(self.ventana.lb_cola.GetCount(), 1)
        self.assertEqual(
            self.ventana.lb_cola.GetString(0),
            "La cola está vacía. Aquí aparecen las canciones que van a sonar. "
            "Elige un tema y pulsa Ctrl+Intro para agregarlo.")

    def test_el_menu_con_la_cola_vacia_conserva_sus_acciones_y_motivos(self):
        menu = self.ventana._cola._construir_menu()
        self.addCleanup(menu.Destroy)
        items = menu.GetMenuItems()
        self.assertEqual(
            [item.GetItemLabel() for item in items],
            ["&Ir al que suena (no suena ningún tema)",
             "&Mezclar (la cola está vacía)",
             "&Vaciar (la cola está vacía)",
             "&Guardar como lista…"])
        self.assertEqual([item.IsEnabled() for item in items],
                         [False, False, False, True])

    def test_el_menu_con_la_cola_y_sin_sonido_solo_frena_ir_al_que_suena(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = _estado("Rock", posicion=None)
        control.cola = control.estado_actual.cola
        self.ventana.refrescar_cola()
        menu = self.ventana._cola._construir_menu()
        self.addCleanup(menu.Destroy)
        etiquetas = [item.GetItemLabel() for item in menu.GetMenuItems()]
        self.assertIn("&Ir al que suena (no suena ningún tema)", etiquetas)
        self.assertIn("&Mezclar", etiquetas)
        self.assertIn("&Vaciar", etiquetas)

    def test_con_la_cola_vacia_reproducir_no_toma_la_linea_como_tema(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.assertIsNone(self.ventana._cola.indice())
        self.ventana._cola.ejecutar(musica_menus.ACCION_REPRODUCIR)
        self.assertNotIn("reproducir_desde", control.nombres())

    def test_actualizar_nombres_conserva_la_fila_elegida_de_la_cola(self):
        tema = Tema("C:/Musica/rock.mp3", "Rock")
        otro = Tema("C:/Musica/jazz.mp3", "Jazz")
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = EstadoMusica(
            (tema, otro), 1, False, False, 50, False)
        control.cola = control.estado_actual.cola
        self.ventana.refrescar_cola()
        self.ventana.lb_cola.SetSelection(1)
        nuevo = Tema("C:/Musica/jazz.mp3", "Jazz en vivo")
        control.estado_actual = EstadoMusica(
            (tema, nuevo), 1, False, False, 50, False)
        self.ventana.actualizar_nombres({nuevo.origen: nuevo})
        self.assertEqual(self.ventana.lb_cola.GetSelection(), 1)
        self.assertIn("Jazz en vivo", self.ventana.lb_cola.GetString(1))

    def test_actualizar_nombres_reescribe_solo_la_fila_que_cambia(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),
                 Tema("C:/Musica/jazz.mp3", "Jazz"),
                 Tema("C:/Musica/blues.mp3", "Blues"))
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        control.estado_actual = EstadoMusica(
            temas, 1, False, False, 50, False)
        control.cola = control.estado_actual.cola
        self.ventana.refrescar_cola()
        nuevo = Tema("C:/Musica/jazz.mp3", "Jazz en vivo")
        control.estado_actual = EstadoMusica(
            (temas[0], nuevo, temas[2]), 1, False, False, 50, False)
        with mock.patch.object(
                self.ventana.lb_cola, "SetString") as setstring, \
                mock.patch.object(
                    self.ventana.lb_cola, "Set") as set_, \
                mock.patch.object(
                    self.ventana.lb_cola, "Clear") as clear:
            self.ventana.actualizar_nombres({nuevo.origen: nuevo})
        setstring.assert_called_once()
        self.assertEqual(setstring.call_args.args[0], 1)
        self.assertIn("Jazz en vivo", setstring.call_args.args[1])
        set_.assert_not_called()
        clear.assert_not_called()

    # ── Apertura con abrir_listas ──────────────────────────────────────────

    def test_abrir_listas_deja_colecciones_en_la_primera_lista(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Alfa", temas)
        self._crear_lista("Beta", ())
        control = ControlFalso(
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Alfa": temas, "Beta": ()})
        self._abrir(control, abrir_listas=True)
        self.assertEqual(self.ventana.lb_colecciones.GetSelection(), 1)
        self.assertEqual(self.ventana.lb_temas.GetStrings(), ["Rock"])
        with mock.patch.object(self.ventana.lb_colecciones,
                               "SetFocus") as foco:
            self.ventana.enfocar_primer_control()
        foco.assert_called_once_with()

    def test_abrir_listas_sin_listas_deja_el_foco_en_el_buscador(self):
        control = ControlFalso(carpeta_listas=self.carpeta_listas)
        self._abrir(control, abrir_listas=True)
        self.assertEqual(self.ventana.lb_colecciones.GetSelection(), 0)
        with mock.patch.object(self.ventana.txt_buscar,
                               "SetFocus") as foco:
            self.ventana.enfocar_primer_control()
        foco.assert_called_once_with()

    # ── Sin carpeta ────────────────────────────────────────────────────────

    def test_sin_carpeta_la_biblioteca_lo_dice_y_no_acciona(self):
        control = ControlFalso(biblioteca=None)
        self._abrir(control)
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         [TEXTO_SIN_CARPETA])
        self._tecla_temas(wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        self.assertNotIn("reproducir_ahora", control.nombres())

    # ── Enlaces ────────────────────────────────────────────────────────────

    def test_el_cuadro_de_enlace_llama_al_control(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(
                musica_dialogo_enlace, "pedir_enlace",
                return_value=("https://youtu.be/abc", "continuacion")):
            self.ventana._abrir_enlace()
        self.assertIn(
            ("abrir_enlace", "https://youtu.be/abc", "continuacion"),
            control.llamadas)

    def test_cuadro_de_enlace_cancelado_no_llama(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(
                musica_dialogo_enlace, "pedir_enlace", return_value=None):
            self.ventana._abrir_enlace()
        self.assertNotIn("abrir_enlace", control.nombres())


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestVentanaIgualando(unittest.TestCase):
    """Campo y barra del progreso de la igualación, sin correr nada."""

    def setUp(self):
        self.app = app_de_prueba()
        self.control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self.ventana = musica_ventana.VentanaMusica(None, self.control)

    def tearDown(self):
        self.ventana._cancelar_temporizador()
        self.ventana._parar_igualando()
        destruir(self.ventana)

    def test_el_campo_nace_oculto(self):
        self.assertFalse(self.ventana.txt_igualando.IsShown())
        self.assertFalse(self.ventana.gauge_igualando.IsShown())

    def test_con_progreso_el_tic_muestra_el_campo_con_el_texto(self):
        self.control._progreso_sonoridad = (3, 10)
        self.ventana._tic_igualando()
        self.assertTrue(self.ventana.txt_igualando.IsShown())
        self.assertTrue(self.ventana.gauge_igualando.IsShown())
        self.assertEqual(self.ventana.txt_igualando.GetValue(),
                         "Igualando el volumen: 3 de 10")
        self.assertEqual(self.ventana.gauge_igualando.GetValue(), 30)

    def test_sin_progreso_oculta_y_devuelve_el_foco_a_temas(self):
        self.control._progreso_sonoridad = (3, 10)
        self.ventana._tic_igualando()
        self.ventana.txt_igualando.SetFocus()
        self.control._progreso_sonoridad = None
        self.ventana._tic_igualando()
        self.assertFalse(self.ventana.txt_igualando.IsShown())
        self.assertFalse(self.ventana.gauge_igualando.IsShown())
        self.assertIs(wx.Window.FindFocus(), self.ventana.lb_temas)

    def test_el_campo_entra_en_el_tab_con_la_igualacion_en_curso(self):
        self.control._progreso_sonoridad = (3, 10)
        self.ventana._tic_igualando()
        self.assertTrue(
            self.ventana.txt_igualando.AcceptsFocusFromKeyboard())
        self.ventana.btn_cola.SetFocus()
        self.ventana.btn_cola.Navigate()
        self.assertIs(wx.Window.FindFocus(), self.ventana.txt_igualando)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestVentanaBotonIgualar(unittest.TestCase):
    """El botón que pide o detiene la igualación, y su rotulado."""

    def setUp(self):
        self.app = app_de_prueba()
        self.control = None
        self.ventana = None
        self.anuncios = []
        self.sonidos = []
        self._parche = mock.patch.object(
            musica_ventana_igualando, "anunciar",
            lambda texto, urgente=True: self.anuncios.append(texto))
        self._parche.start()
        self._parche_sonido = mock.patch.object(
            musica_ventana_igualando._snd, "reproducir",
            lambda evento: self.sonidos.append(evento))
        self._parche_sonido.start()

    def tearDown(self):
        self._parche_sonido.stop()
        self._parche.stop()
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            destruir(self.ventana)

    def _abrir(self, control):
        self.control = control
        self.ventana = musica_ventana.VentanaMusica(None, control)
        return self.ventana

    def test_pulsar_sin_medir_pide_y_anuncia_el_inicio(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            pendientes_calculadas=("a.mp3", "b.mp3"), total_calculado=300,
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.INICIO, 2))
        self._abrir(control)
        self.ventana.alternar_igualacion()
        biblio = self.ventana._biblioteca
        self.assertIn(("pedir_pendientes", biblio), control.llamadas)
        self.assertIn(("iniciar_medicion", ("a.mp3", "b.mp3")),
                      control.llamadas)
        self.assertEqual(self.anuncios,
                         ["Igualando el volumen de 2 canciones"])
        self.assertEqual(self.sonidos, ["musica_igualando"])

    def test_pulsar_con_opcion_apagada_lo_dice(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            pendientes_calculadas=("a.mp3",), total_calculado=100,
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.OPCION_APAGADA))
        self._abrir(control)
        self.ventana.alternar_igualacion()
        self.assertEqual(
            self.anuncios,
            ["La igualación del volumen está desactivada. Actívala en "
             "Preferencias, categoría Música."])
        self.assertEqual(self.sonidos, [])

    def test_pulsar_sin_ffmpeg_lo_dice(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            pendientes_calculadas=("a.mp3",), total_calculado=100,
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.SIN_FFMPEG))
        self._abrir(control)
        self.ventana.alternar_igualacion()
        self.assertEqual(
            self.anuncios, ["No se puede igualar el volumen: falta ffmpeg."])
        self.assertEqual(self.sonidos, [])

    def test_pulsar_sin_pendientes_lo_dice(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.NADA_PENDIENTE))
        self._abrir(control)
        self.ventana.alternar_igualacion()
        self.assertEqual(
            self.anuncios,
            ["Todas las canciones tienen el volumen igualado."])
        self.assertEqual(self.sonidos, [])

    def test_pulsar_sin_carpeta_reusa_el_texto_de_sin_carpeta(self):
        self._abrir(ControlFalso(biblioteca=None))
        del self.sonidos[:]
        self.ventana.alternar_igualacion()
        self.assertEqual(self.anuncios, [anuncios.TEXTO_SIN_CARPETA])
        self.assertNotIn("pedir_pendientes", self.control.nombres())
        self.assertNotIn("iniciar_medicion", self.control.nombres())
        self.assertEqual(self.sonidos, [])

    def test_boton_con_carpeta_sin_indexar_pide_indexar_y_calcula(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            pendientes_calculadas=("a.mp3", "b.mp3"), total_calculado=200,
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.INICIO, 2))
        self._abrir(control)
        biblio = self.ventana._biblioteca
        self.ventana._al_biblioteca_para_igualar(biblio)
        self.assertIn(("pedir_pendientes", biblio), control.llamadas)
        self.assertIn(("iniciar_medicion", ("a.mp3", "b.mp3")),
                      control.llamadas)
        self.assertEqual(self.anuncios,
                         ["Igualando el volumen de 2 canciones"])

    def test_pulsar_midiendo_detiene_y_anuncia(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"),
                               midiendo=True)
        self._abrir(control)
        self.ventana.alternar_igualacion()
        self.assertIn(("detener_igualacion",), control.llamadas)
        self.assertEqual(self.anuncios,
                         ["Igualación del volumen detenida."])
        self.assertEqual(self.sonidos, [])

    def test_el_tic_rotula_el_comando_al_empezar_y_al_terminar(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.assertEqual(self.ventana.etiqueta_igualar, "&Igualar volumen")
        control._midiendo = True
        self.ventana._tic_igualando()
        self.assertEqual(self.ventana.etiqueta_igualar, "Detener")
        control._midiendo = False
        self.ventana._tic_igualando()
        self.assertEqual(self.ventana.etiqueta_igualar, "&Igualar volumen")

    def test_el_tic_no_mueve_el_foco(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana.btn_cerrar.SetFocus()
        control._midiendo = True
        self.ventana._tic_igualando()
        self.assertIs(wx.Window.FindFocus(), self.ventana.btn_cerrar)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestVentanaPreguntaIgualar(unittest.TestCase):
    """La pregunta que sale al recibir la biblioteca de la carpeta."""

    def setUp(self):
        self.app = app_de_prueba()
        self.control = None
        self.ventana = None
        self.anuncios = []
        self.sonidos = []
        self._parche = mock.patch.object(
            musica_ventana_igualando, "anunciar",
            lambda texto, urgente=True: self.anuncios.append(texto))
        self._parche.start()
        self._parche_sonido = mock.patch.object(
            musica_ventana_igualando._snd, "reproducir",
            lambda evento: self.sonidos.append(evento))
        self._parche_sonido.start()

    def tearDown(self):
        self._parche_sonido.stop()
        self._parche.stop()
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            destruir(self.ventana)

    def _abrir(self, control, responder_pedidos=False):
        self.control = control
        control.responder_pedidos = responder_pedidos
        self.ventana = musica_ventana.VentanaMusica(None, control)
        return self.ventana

    def _dialogo(self, respuesta):
        parche = mock.patch.object(
            musica_ventana_igualando.confirmar, "preguntar_tres",
            return_value=respuesta)
        preguntar = parche.start()
        self.addCleanup(parche.stop)
        return preguntar

    def test_si_inicia_sin_apagar_la_pregunta(self):
        pendientes = ("a.mp3", "b.mp3", "c.mp3")
        total = 300 * 1024 * 1024
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            datos_pregunta=(3, total),
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.INICIO, 3))
        self._abrir(control)
        preguntar = self._dialogo(confirmar.ID_YES)
        self.ventana._al_pendientes_pregunta(pendientes, total)
        texto, titulo = preguntar.call_args.args[1:3]
        self.assertEqual(texto, pregunta_igualar.texto_pregunta(3, total))
        self.assertEqual(titulo, pregunta_igualar.TITULO)
        self.assertEqual(preguntar.call_args.args[3:6], (
            pregunta_igualar.IGUALAR_AHORA,
            pregunta_igualar.CASILLA,
            pregunta_igualar.MAS_TARDE))
        self.assertIn(("iniciar_medicion", pendientes), control.llamadas)
        self.assertNotIn("fijar_preguntar_igualar", control.nombres())
        self.assertEqual(self.anuncios,
                         ["Igualando el volumen de 3 canciones"])
        self.assertEqual(self.sonidos, ["musica_igualando"])

    def test_no_cierra_sin_medir_y_mas_tarde_no_guarda_nada(self):
        pendientes = ("a.mp3", "b.mp3", "c.mp3")
        total = 300 * 1024 * 1024
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            datos_pregunta=(3, total),
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.INICIO, 3))
        self._abrir(control)
        self._dialogo(confirmar.ID_CANCEL)
        self.ventana._al_pendientes_pregunta(pendientes, total)
        self.assertNotIn("iniciar_medicion", control.nombres())
        self.assertNotIn("fijar_preguntar_igualar", control.nombres())
        self.assertEqual(self.anuncios, [])

    def test_no_con_no_volver_a_preguntar_tambien_guarda(self):
        pendientes = ("a.mp3", "b.mp3", "c.mp3")
        total = 300 * 1024 * 1024
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            datos_pregunta=(3, total),
            resultado_igualacion=ResultadoIgualacion(
                sonoridad.INICIO, 3))
        self._abrir(control)
        self._dialogo(confirmar.ID_NO)
        self.ventana._al_pendientes_pregunta(pendientes, total)
        self.assertNotIn("iniciar_medicion", control.nombres())
        self.assertIn(("fijar_preguntar_igualar", False), control.llamadas)

    def test_sin_lo_que_preguntar_no_abre_el_dialogo(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        with mock.patch.object(
                musica_ventana_igualando.confirmar,
                "preguntar_tres") as preguntar:
            self.ventana._al_pendientes_pregunta((), 0)
        preguntar.assert_not_called()
        self.assertEqual(self.anuncios, [])

    def test_preguntar_pide_las_pendientes_una_sola_vez_por_apertura(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        self._abrir(control)
        self.ventana._preguntado_igualar = False
        control.llamadas.clear()
        biblio = self.ventana._biblioteca
        self.ventana.preguntar_igualacion(biblio)
        self.ventana.preguntar_igualacion(biblio)
        pedidos = [llamada for llamada in control.llamadas
                   if llamada[0] == "pedir_pendientes"]
        self.assertEqual(pedidos, [("pedir_pendientes", biblio)])


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestDialogoEnlace(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.dialogo = None

    def tearDown(self):
        if self.dialogo is not None:
            destruir(self.dialogo)

    def _abrir(self):
        self.dialogo = musica_dialogo_enlace.DialogoEnlace(None)
        return self.dialogo

    def _panel(self):
        for hijo in self.dialogo.GetChildren():
            if isinstance(hijo, wx.Panel):
                return hijo
        return None

    def test_nombres_y_orden_de_tab(self):
        dialogo = self._abrir()
        interactivos = [
            control for control in self._panel().GetChildren()
            if isinstance(control, (wx.TextCtrl, wx.Button))]
        self.assertEqual([control.GetName() for control in interactivos], [
            "Enlace de YouTube", "Reproducir ahora", "A continuación",
            "Agregar a la cola", "Cancelar"])

    def test_mnemonicos_unicos(self):
        dialogo = self._abrir()
        etiquetas = [
            control.GetLabel() for control in self._panel().GetChildren()
            if isinstance(control, (wx.StaticText, wx.Button, wx.CheckBox))]
        mnemonicos = [etiqueta[etiqueta.index("&") + 1].lower()
                      for etiqueta in etiquetas if "&" in etiqueta]
        self.assertEqual(len(mnemonicos), len(set(mnemonicos)))

    def test_los_tres_botones_devuelven_su_modo(self):
        dialogo = self._abrir()
        dialogo.txt_enlace.SetValue("https://youtu.be/abc")
        for boton, modo in (
                (dialogo.btn_ahora, "ahora"),
                (dialogo.btn_continuacion, "continuacion"),
                (dialogo.btn_cola, "final")):
            with self.subTest(modo=modo):
                with mock.patch.object(dialogo, "EndModal"):
                    boton.GetEventHandler().ProcessEvent(
                        wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))
                self.assertEqual(dialogo.datos(), ("https://youtu.be/abc", modo))

    def test_direccion_vacia_no_devuelve_nada(self):
        dialogo = self._abrir()
        dialogo.txt_enlace.SetValue("   ")
        self.assertIsNone(dialogo.datos())

    def test_cancelar_no_devuelve_nada(self):
        with mock.patch.object(
                musica_dialogo_enlace.DialogoEnlace, "ShowModal",
                return_value=wx.ID_CANCEL):
            self.assertIsNone(musica_dialogo_enlace.pedir_enlace(None))


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestDialogoEditorLista(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.dialogo = None

    def tearDown(self):
        if self.dialogo is not None:
            destruir(self.dialogo)

    def _abrir(self):
        self.dialogo = musica_editor_lista.DialogoEditorLista(None)
        return self.dialogo

    def _panel(self):
        for hijo in self.dialogo.GetChildren():
            if isinstance(hijo, wx.Panel):
                return hijo
        return None

    def test_cada_etiqueta_va_justo_antes_de_su_control(self):
        self._abrir()
        hijos = self._panel().GetChildren()
        for etiqueta, control in (
                ("&Nombre:", self.dialogo.txt_nombre),
                ("&Canciones de la lista:", self.dialogo.lb_lista),
                ("&Buscar:", self.dialogo.txt_buscar),
                ("&Todas las canciones:", self.dialogo.lb_todas)):
            with self.subTest(etiqueta=etiqueta):
                posicion = hijos.index(control)
                self.assertGreater(posicion, 0)
                self.assertIsInstance(hijos[posicion - 1], wx.StaticText)
                self.assertEqual(hijos[posicion - 1].GetLabel(), etiqueta)

    def test_la_lista_y_los_botones_entran_en_el_cuadro(self):
        self._abrir()
        pedido = self.dialogo.GetSizer().GetMinSize()
        cliente = self.dialogo.GetClientSize()
        self.assertGreaterEqual(cliente.width, pedido.width)
        self.assertGreaterEqual(cliente.height, pedido.height)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestVentanaVigiaYExaminar(unittest.TestCase):
    """El aviso del vigía y el botón Actualizar carpeta."""

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.carpeta_listas = str(Path(self.tmp.name) / "listas")
        self.anuncios = []
        self._parche = mock.patch.object(
            musica_ventana, "anunciar",
            lambda texto, urgente=True: self.anuncios.append(texto))
        self._parche.start()
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            destruir(self.ventana)
        self._parche.stop()
        self.tmp.cleanup()

    def _abrir(self, control, abrir_listas=False):
        self.ventana = musica_ventana.VentanaMusica(
            None, control, abrir_listas=abrir_listas)
        return self.ventana

    def _crear_lista(self, nombre, temas=()):
        listas.guardar(self.carpeta_listas, nombre, temas)

    def test_el_comando_examinar_tiene_rotulo_y_el_tab_sigue(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        self.assertEqual(self.ventana.acciones_mas[2].etiqueta,
                         "Actuali&zar carpeta")
        self.ventana.btn_mas.SetFocus()
        self.ventana.btn_mas.Navigate()
        self.assertIs(wx.Window.FindFocus(), self.ventana.btn_cerrar)

    def test_el_vigia_pone_al_dia_sin_perder_filtro_ni_seleccion(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz", "Blues"))
        self._abrir(control)
        self.ventana.txt_buscar.SetValue("blu")
        self.ventana.lb_temas.SetSelection(0)
        biblio = control._biblio
        biblio._temas = tuple(
            t for t in biblio._temas if t.titulo != "Jazz")
        self.ventana.refrescar_por_vigia()
        self.assertEqual(self.ventana.txt_buscar.GetValue(), "blu")
        self.assertEqual(self.ventana.lb_temas.GetStrings(), ["Blues"])
        self.assertEqual(self.ventana.lb_colecciones.GetString(0),
                         "Biblioteca: 2")

    def test_el_vigia_conserva_el_tema_elegido_si_sigue_estando(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz", "Blues"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        biblio = control._biblio
        biblio._temas = biblio._temas + (
            Tema("C:/Musica/tango.mp3", "Tango"),)
        self.ventana.refrescar_por_vigia()
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Rock", "Jazz", "Blues", "Tango"])
        self.assertEqual(self.ventana.lb_temas.GetSelection(), 1)

    def test_el_vigia_acerca_al_indice_si_el_tema_ya_no_esta(self):
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock", "Jazz", "Blues"))
        self._abrir(control)
        self.ventana.lb_temas.SetSelection(1)
        biblio = control._biblio
        biblio._temas = tuple(
            t for t in biblio._temas if t.titulo != "Jazz")
        self.ventana.refrescar_por_vigia()
        self.assertEqual(self.ventana.lb_temas.GetStrings(),
                         ["Rock", "Blues"])
        self.assertEqual(self.ventana.lb_temas.GetSelection(), 1)

    def test_el_vigia_con_una_lista_propia_no_toca_nada(self):
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        self._crear_lista("Mía", temas)
        control = ControlFalso(
            biblioteca=_biblioteca_de("Otra"),
            carpeta_listas=self.carpeta_listas,
            temas_listas={"Mía": temas})
        self._abrir(control, abrir_listas=True)
        biblio = control._biblio
        biblio._temas = biblio._temas + (
            Tema("C:/Musica/nueva.mp3", "Nueva"),)
        self.ventana.refrescar_por_vigia()
        self.assertEqual(self.ventana.lb_temas.GetStrings(), ["Rock"])

    def test_el_vigia_no_mueve_el_foco_de_canciones(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        self.ventana.lb_temas.SetFocus()
        self.ventana.refrescar_por_vigia()
        self.assertIs(wx.Window.FindFocus(), self.ventana.lb_temas)

    def test_examinar_sin_carpeta_usa_el_aviso_de_hoy(self):
        control = ControlFalso(biblioteca=None)
        self._abrir(control)
        del self.anuncios[:]
        with mock.patch.object(control, "_carpeta", return_value=""):
            self.ventana.examinar_carpeta()
        self.assertEqual(self.anuncios, [anuncios.TEXTO_SIN_CARPETA])
        self.assertNotIn("reexaminar_carpeta", control.nombres())

    def test_examinar_anuncia_y_refresca_la_lista(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz"))
        control.datos_examen = (1, 2)
        self._abrir(control)
        del self.anuncios[:]
        biblio = control._biblio
        biblio._temas = (biblio._temas[0],)
        self.ventana.examinar_carpeta()
        self.assertIn(("reexaminar_carpeta",), control.llamadas)
        self.assertFalse(self.ventana._examinando)
        self.assertEqual(
            self.anuncios,
            ["Carpeta actualizada: 1 canción nueva y 2 eliminadas."])
        self.assertEqual(self.ventana.lb_temas.GetStrings(), ["Rock"])

    def test_examinar_sin_cambios_lo_dice(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        control.datos_examen = (0, 0)
        self._abrir(control)
        del self.anuncios[:]
        self.ventana.examinar_carpeta()
        self.assertEqual(self.anuncios,
                         ["Carpeta actualizada: sin cambios."])

    def test_mientras_examina_otra_pulsacion_no_lanza_otro_hilo(self):
        control = ControlFalso(biblioteca=_biblioteca_de("Rock"))
        control.datos_examen = (0, 0)
        self._abrir(control)
        self.ventana._examinando = True
        self.ventana.examinar_carpeta()
        self.assertNotIn("reexaminar_carpeta", control.nombres())

    def test_con_la_ventana_destruida_refrescar_no_lanza(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock")))
        ventana = self.ventana
        destruir(ventana)
        self.ventana = None
        ventana.refrescar_por_vigia()  # no debe lanzar


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestCambiarEstadoTraducido(unittest.TestCase):
    """`_cambiar_estado` reconoce el texto traducido, no solo el español.

    La comparación decide si la lista está cargando: se hace contra la
    constante traducida, con su prueba bajo `con_pseudo()`.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            destruir(self.ventana)

    def test_cargando_con_texto_traducido(self):
        from guyrapu.ui.musica_colecciones import TEXTO_CARGANDO
        with con_pseudo():
            self.ventana = musica_ventana.VentanaMusica(
                None, ControlFalso(biblioteca=None))
            self.ventana._cambiar_estado(_(TEXTO_CARGANDO))
        self.assertTrue(self.ventana._cargando)
        self.assertEqual(self.ventana._temas_filtrados, ())

    def test_sin_carpeta_con_texto_traducido_no_es_cargando(self):
        from guyrapu.ui.musica_colecciones import TEXTO_SIN_CARPETA
        with con_pseudo():
            self.ventana = musica_ventana.VentanaMusica(
                None, ControlFalso(biblioteca=None))
            self.ventana._cambiar_estado(_(TEXTO_SIN_CARPETA))
        self.assertFalse(self.ventana._cargando)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestVentanaPseudo(unittest.TestCase):
    """Ningún texto visible de la ventana sin pasar por gettext."""

    # La ventana traduce las opciones de «Ordenar por» que arma
    # `guyrapu/music/filtros.py`, así que no queda ninguna pendiente. Las
    # filas de las listas no se recorren: el ayudante solo lee opciones de
    # Choice y columnas.
    PENDIENTES = ()

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            destruir(self.ventana)

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            self.ventana = musica_ventana.VentanaMusica(
                None, ControlFalso(biblioteca=None))
            sin_marcar = textos_sin_marcar(self.ventana)
        self.assertEqual(sorted(sin_marcar), sorted(self.PENDIENTES))


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPseudoAnunciosVentana(unittest.TestCase):
    """Pseudotraducción de los avisos que muestra la ventana.

    Dispara el camino real y exige lo anunciado marcado. Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.anuncios = []
        self._parche = mock.patch.object(
            musica_ventana, "anunciar",
            lambda texto, urgente=True: self.anuncios.append(texto))
        self._parche.start()
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            destruir(self.ventana)
        self._parche.stop()

    def _abrir(self, control):
        self.ventana = musica_ventana.VentanaMusica(None, control)
        return self.ventana

    def test_alternar_cola_marca_al_mostrar_y_al_ocultar(self):
        self._abrir(ControlFalso(biblioteca=None))
        with con_pseudo():
            self.ventana._alternar_cola()
            primero = self.anuncios[-1]
            self.ventana._alternar_cola()
            segundo = self.anuncios[-1]
        self.assertTrue(primero.startswith("[¡"), primero)
        self.assertTrue(segundo.startswith("[¡"), segundo)

    def test_escape_con_texto_marca_borrada(self):
        self._abrir(ControlFalso(biblioteca=_biblioteca_de("Rock", "Jazz")))
        self.ventana.txt_buscar.SetValue("jaz")
        with con_pseudo():
            self.ventana._tecla_buscar(Evento(wx.WXK_ESCAPE))
        self.assertIn("[¡Búsqueda vaciada!]", self.anuncios)

    def test_examinar_sin_carpeta_marca(self):
        control = ControlFalso(biblioteca=None)
        self._abrir(control)
        with mock.patch.object(control, "_carpeta", return_value=""):
            with con_pseudo():
                self.ventana.examinar_carpeta()
        self.assertEqual(self.anuncios, ["[¡No hay carpeta de música. "
                                         "Elige una en Preferencias, "
                                         "categoría Música!]"])

    def test_examen_sin_biblioteca_marca(self):
        self._abrir(ControlFalso(biblioteca=None))
        with con_pseudo():
            self.ventana._al_examinar(None, 0, 0)
        self.assertEqual(self.anuncios, ["[¡No hay carpeta de música. "
                                         "Elige una en Preferencias, "
                                         "categoría Música!]"])

    def test_renombrar_muestra_rotulo_y_titulo_marcados(self):
        self._abrir(ControlFalso(biblioteca=None))
        capturados = {}

        def pedir(padre, titulo, rotulo, inicial="", *, accion,
                  validar=None, nota=""):
            capturados["rotulo"] = rotulo
            capturados["titulo"] = titulo
            capturados["accion"] = accion
            return None

        with mock.patch.object(self.ventana, "_coleccion_elegida",
                               return_value="Rock"), \
                mock.patch.object(musica_ventana_acciones, "pedir_texto",
                                  pedir):
            with con_pseudo():
                self.ventana._renombrar_lista()
        self.assertTrue(capturados["rotulo"].startswith("[¡"),
                        capturados["rotulo"])
        self.assertTrue(capturados["titulo"].startswith("[¡"),
                        capturados["titulo"])
        self.assertIn("Cambiar &nombre", capturados["accion"])

    def test_borrar_pide_confirmacion_marcada(self):
        self._abrir(ControlFalso(biblioteca=None))
        capturados = {}

        class Dialogo:
            def __init__(self, parent, mensaje, titulo, estilo):
                capturados["mensaje"] = mensaje
                capturados["titulo"] = titulo

            def FindWindow(self, ident):
                return None

            def SetOKCancelLabels(self, si, no):
                capturados["etiquetas"] = (si, no)

            def ShowModal(self):
                return wx.ID_NO

            def Destroy(self):
                pass

        with mock.patch.object(self.ventana, "_coleccion_elegida",
                               return_value="Rock"), \
                mock.patch.object(musica_ventana_acciones.confirmar,
                                  "MessageDialog", Dialogo):
            with con_pseudo():
                self.ventana._borrar_lista()
        self.assertTrue(capturados["mensaje"].startswith("[¡"),
                        capturados["mensaje"])
        self.assertIn("Rock", capturados["mensaje"])
        self.assertTrue(capturados["titulo"].startswith("[¡"),
                        capturados["titulo"])


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestBandaConControlReal(unittest.TestCase):
    """La banda con la ventana real y `ControlMusica` con el motor doblado."""

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.datos = Path(self.tmp.name)
        self.carpeta = self.datos / "musica"
        self.carpeta.mkdir()
        (self.carpeta / "a.mp3").write_bytes(b"audio")

    @contextlib.contextmanager
    def _real(self):
        from tests.test_gui_musica import _entorno, _frame
        from guyrapu.ui import musica_indice
        from guyrapu.ui.gui_musica import ControlMusica
        with contextlib.ExitStack() as pila:
            env = pila.enter_context(_entorno())
            pila.enter_context(mock.patch.object(
                musica_indice, "VigiaCarpeta", mock.Mock()))
            frame = _frame(musica_carpeta=str(self.carpeta),
                           musica_preguntar_igualar=False)
            control = ControlMusica(frame)
            frame._musica = control
            pila.callback(control.cerrar)
            pila.callback(control.olvidar_ventana)
            control.reproducir_temas(
                [Tema(str(self.carpeta / "a.mp3"), "A")], en_orden=True)
            env.anunciar.reset_mock()
            ventana = musica_ventana.VentanaMusica(None, control)
            pila.callback(destruir, ventana)
            pila.callback(ventana._parar_igualando)
            pila.callback(ventana._cancelar_temporizador)
            control.registrar_ventana(ventana)
            yield env, frame, control, ventana

    def _comprobar_banda(self, ventana, aleatorio, repetir, simbolo, volumen):
        banda = ventana.banda
        self.assertEqual(banda.btn_aleatorio.encendido, aleatorio)
        self.assertEqual(
            banda.btn_aleatorio.GetName(),
            "Orden aleatorio: activado" if aleatorio
            else "Orden aleatorio: desactivado")
        self.assertEqual(banda.btn_repetir.encendido, repetir != "no")
        self.assertEqual(banda.btn_repetir.simbolo, simbolo)
        self.assertEqual(
            banda.btn_repetir.GetName(),
            {"no": "Repetir: no", "todo": "Repetir: toda la cola",
             "tema": "Repetir: esta canción"}[repetir])
        self.assertEqual(banda.volumen.deslizador.GetValue(), volumen)

    @staticmethod
    def _pulsar(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)

    def test_p3_menu_cambia_aleatorio_repetir_y_volumen_en_la_banda(self):
        with self._real() as (_env, _frame, control, ventana):
            self._comprobar_banda(ventana, False, "no", "repeat", 50)
            control.alternar_aleatorio()
            control.ciclar_repetir()
            control.subir_volumen()
            self._comprobar_banda(ventana, True, "todo", "repeat", 60)

    def test_p3_atajo_cambia_aleatorio_repetir_y_volumen_en_la_banda(self):
        with self._real() as (_env, _frame, control, ventana):
            control.ejecutar_atajo("musica_aleatorio")
            control.ejecutar_atajo("musica_repetir")
            control.ejecutar_atajo("musica_repetir")
            control.ejecutar_atajo("musica_vol_menos")
            self._comprobar_banda(ventana, True, "tema", "repeat-once", 40)

    def test_p3_preferencias_cambia_los_tres_en_la_banda(self):
        with self._real() as (_env, frame, control, ventana):
            frame._config["musica_aleatorio"] = True
            frame._config["musica_repetir"] = "todo"
            frame._config["musica_volumen"] = 35
            control.aplicar_preferencias()
            self._comprobar_banda(ventana, True, "todo", "repeat", 35)
            estado = control.estado()
            self.assertTrue(estado.aleatorio)
            self.assertEqual(estado.repetir, "todo")
            self.assertEqual(estado.volumen, 35)

    def test_p3_aplicacion_de_ia_cambia_los_tres_en_la_banda(self):
        from guyrapu.core import catalogo_ajustes as cat
        from guyrapu.core import paths
        from guyrapu.mcp import ajustes_mcp, musica_mcp
        from guyrapu.music import atenuacion
        from guyrapu.ui import gui, gui_aplicar_preferencias
        ruta = self.datos / "config.ini"
        ruta.write_text("[musica]\n", encoding="utf-8")
        with self._real() as (_env, frame, control, ventana):
            def solo_musica(destino, anunciar=True):
                gui_aplicar_preferencias._aplicar_musica(destino)

            def leer(entrada):
                return frame._config.get(
                    entrada.en_memoria, cat.fabrica(entrada))

            contexto = {
                "idioma": "es", "leer_ajuste": leer,
                "aplicar_ajuste": lambda entrada, texto:
                    gui_aplicar_preferencias.aplicar_ajuste(
                        frame, entrada, texto),
                "preferencias_abiertas": lambda: False, "avisar": None,
                "config": lambda: frame._config,
            }
            with mock.patch.object(gui, "RUTA_CONFIG", ruta), \
                    mock.patch.object(paths, "config_ini",
                                      return_value=ruta), \
                    mock.patch.object(
                        gui_aplicar_preferencias, "aplicar_cambios",
                        solo_musica), \
                    mock.patch.object(atenuacion, "aplicar"):
                ajustes_mcp.cambiar(
                    {"key": "musica.aleatorio", "value": "true"}, contexto)
                self._comprobar_banda(ventana, True, "no", "repeat", 50)
                ajustes_mcp.cambiar(
                    {"key": "musica.repetir", "value": "tema"}, contexto)
                self._comprobar_banda(
                    ventana, True, "tema", "repeat-once", 50)
                musica_mcp.music_set(
                    {"volume_percent": 25},
                    {"musica": lambda: control,
                     "config": lambda: frame._config})
                self._comprobar_banda(
                    ventana, True, "tema", "repeat-once", 25)

    def test_p3_botones_avisan_una_vez_y_cambian_su_nombre(self):
        with self._real() as (env, _frame, _control, ventana):
            banda = ventana.banda
            env.anunciar.reset_mock()
            self._pulsar(banda.btn_aleatorio)
            env.anunciar.assert_called_once_with("Orden aleatorio activado")
            self.assertEqual(
                banda.btn_aleatorio.GetName(), "Orden aleatorio: activado")
            env.anunciar.reset_mock()
            self._pulsar(banda.btn_repetir)
            env.anunciar.assert_called_once_with("Repetir: toda la cola")
            self.assertEqual(
                banda.btn_repetir.GetName(), "Repetir: toda la cola")

    def test_el_altavoz_refleja_el_silencio_del_atajo(self):
        with self._real() as (_env, _frame, control, ventana):
            self.assertEqual(ventana.banda.volumen.simbolo, "speaker-high")
            control.ejecutar_atajo("musica_silenciar")
            self.assertEqual(ventana.banda.volumen.simbolo, "speaker-slash")
            control.ejecutar_atajo("musica_silenciar")
            self.assertEqual(ventana.banda.volumen.simbolo, "speaker-high")

    def test_p4_el_deslizador_cambia_lo_que_suena_y_lo_guarda(self):
        from guyrapu.core import config as cfg
        from guyrapu.ui import gui
        ruta = self.datos / "config.ini"
        ruta.write_text("[musica]\nvolumen = 50\n", encoding="utf-8")
        with mock.patch.object(gui, "RUTA_CONFIG", ruta):
            with self._real() as (env, frame, control, ventana):
                slider = ventana.banda.volumen.deslizador
                env.anunciar.reset_mock()
                slider.SetValue(70)
                evento = wx.CommandEvent(wx.EVT_SLIDER.typeId, slider.GetId())
                evento.SetEventObject(slider)
                slider.GetEventHandler().ProcessEvent(evento)
                self.assertEqual(frame._config["musica_volumen"], 70)
                self.assertEqual(control.estado().volumen, 70)
                self.assertIn(("volumen", 70), env.creados[0].llamadas)
                env.anunciar.assert_not_called()
                env.programador.disparar()
                leido = cfg._mk_parser()
                leido.read(ruta, encoding="utf-8")
                self.assertEqual(leido.get("musica", "volumen"), "70")

    def test_p4_cambiar_por_fuera_refleja_el_deslizador(self):
        with self._real() as (_env, _frame, control, ventana):
            control.subir_volumen()
            self.assertEqual(
                ventana.banda.volumen.deslizador.GetValue(), 60)
            control.ejecutar_atajo("musica_vol_menos")
            self.assertEqual(
                ventana.banda.volumen.deslizador.GetValue(), 50)


if __name__ == "__main__":
    unittest.main()
