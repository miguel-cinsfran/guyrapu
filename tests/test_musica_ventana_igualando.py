# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pseudotraducción de la parte de igualación de la ventana de música.

Abren ventanas.
"""

import unittest
from unittest import mock
from tests.ventanas_prueba import app_de_prueba

try:
    import wx
    from guyrapu.core.idioma import _
    from guyrapu.music import pregunta_igualar
    from guyrapu.music import sonoridad
    from guyrapu.music.sonoridad import ResultadoIgualacion
    from guyrapu.ui import confirmar
    from guyrapu.ui import musica_ventana
    from guyrapu.ui import musica_ventana_igualando as igualando
    from guyrapu.ui.musica_ventana_igualando import IgualandoVentanaMusica
    from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
    from tests.ventanas_prueba import destruir
    _HAY_WX = True
except Exception:
    wx = None
    musica_ventana = None
    _HAY_WX = False


class ControlFalso:
    """Mínimo para abrir la ventana y mover el progreso de igualación."""

    def __init__(self, biblioteca=None,
                 resultado_igualacion=None):
        self._biblio = biblioteca
        self._cola_visible = False
        self._filtros_guardados = (False, "", "coleccion")
        self._progreso_sonoridad = None
        self._midiendo = False
        self.llamadas = []
        self.resultado_igualacion = (
            resultado_igualacion
            or ResultadoIgualacion(sonoridad.NADA_PENDIENTE))

    def biblioteca(self, al_lista):
        al_lista(self._biblio)

    def carpeta_listas(self):
        return None

    def _carpeta(self):
        return ""

    def temas_de_lista(self, nombre):
        return ()

    def combos_atajo(self):
        return {}

    def estado(self):
        return None

    def cola_actual(self):
        return ()

    def cola_visible(self):
        return self._cola_visible

    def recordar_cola_visible(self, visible):
        self._cola_visible = bool(visible)

    def filtros_guardados(self):
        return self._filtros_guardados

    def recordar_filtros(self, visibles, artista, orden):
        self._filtros_guardados = (bool(visibles), artista, orden)

    def biblioteca_actual(self):
        return self._biblio

    def pedir_pendientes(self, biblioteca, al_pendientes):
        al_pendientes((), 0)

    def confirmar_pregunta(self, pendientes, total):
        return None

    def midiendo_igualacion(self):
        return self._midiendo

    def iniciar_medicion(self, pendientes):
        self.llamadas.append(("iniciar_medicion", tuple(pendientes)))
        if self.resultado_igualacion.codigo in (
                sonoridad.INICIO, sonoridad.YA_MIDIENDO):
            self._midiendo = True
        return self.resultado_igualacion

    def detener_igualacion(self):
        self.llamadas.append(("detener_igualacion",))
        self._midiendo = False


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestIgualandoPseudo(unittest.TestCase):
    """Ningún texto visible de la igualación sin pasar por gettext."""

    # La ventana traduce las opciones de «Ordenar por» que arma
    # `guyrapu/music/filtros.py`, así que no queda ninguna pendiente. Las
    # filas de las listas no se recorren: el ayudante solo lee opciones de
    # Choice y columnas.
    PENDIENTES = ()

    def setUp(self):
        self.app = app_de_prueba()
        self.control = None
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            destruir(self.ventana)

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            self.control = ControlFalso()
            self.ventana = musica_ventana.VentanaMusica(None, self.control)
            self.control._progreso_sonoridad = (3, 10)
            self.ventana._tic_igualando()
            sin_marcar = textos_sin_marcar(self.ventana)
        self.assertEqual(sorted(sin_marcar), sorted(self.PENDIENTES))

    def test_el_comando_rotulado_pasa_por_gettext(self):
        with con_pseudo():
            self.control = ControlFalso()
            self.ventana = musica_ventana.VentanaMusica(None, self.control)
            self.control._midiendo = True
            self.ventana._tic_igualando()
            rotulo = self.ventana.etiqueta_igualar
        self.assertEqual(rotulo, "[¡Detener!]")


class BibliotecaFalsa:
    def temas(self):
        return ()


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestMenuMasAcciones(unittest.TestCase):
    """El menú de «Más acciones» y sus comandos de igualación."""

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            self.ventana.banda.detener()
            destruir(self.ventana)

    def _items_menu(self, elegir=None):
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

        boton = self.ventana.btn_mas
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        with mock.patch.object(
                boton, "PopupMenu", side_effect=mirar):
            boton.GetEventHandler().ProcessEvent(evento)
        return vistos

    def test_p6_el_menu_tiene_cambiar_carpeta_igualar_y_actualizar(self):
        control = ControlFalso(biblioteca=BibliotecaFalsa())
        self.ventana = musica_ventana.VentanaMusica(None, control)
        self.assertEqual(
            [etiqueta for etiqueta, _activo in self._items_menu()],
            ["Cambiar car&peta…", "&Igualar volumen",
             "Actuali&zar carpeta"])
        self.assertTrue(all(activo for _etiqueta, activo in self._items_menu()))

    def test_p6_igualar_y_detener_siguen_andando_desde_el_menu(self):
        control = ControlFalso(
            biblioteca=BibliotecaFalsa(),
            resultado_igualacion=ResultadoIgualacion(sonoridad.INICIO, 2))
        self.ventana = musica_ventana.VentanaMusica(None, control)
        with mock.patch.object(igualando, "anunciar"), \
                mock.patch.object(igualando._snd, "reproducir"):
            self._items_menu(lambda item: item.GetItemLabelText() ==
                             "Igualar volumen")
            self.assertIn(("iniciar_medicion", ()), control.llamadas)
            vistos = self._items_menu()
            self.assertIn(("Detener", True), vistos)
            self._items_menu(
                lambda item: item.GetItemLabelText() == "Detener")
        self.assertIn(("detener_igualacion",), control.llamadas)
        self.assertIn(("&Igualar volumen", True), self._items_menu())


class TestPseudoAnunciosIgualando(unittest.TestCase):
    """Pseudotraducción de los avisos de la igualación.

    Maneja la mezcla con un control falso, sin ventanas, y exige lo
    anunciado marcado, con los datos presentes.
    """

    class Doble(IgualandoVentanaMusica):
        """La mezcla con un control falso, sin ventana."""

        def __init__(self, control):
            self._control = control
            self._preguntado_igualar = False

    def _manejar(self, control):
        return self.Doble(control)

    def test_detener_marca(self):
        control = mock.Mock()
        control.midiendo_igualacion.return_value = True
        with mock.patch.object(igualando, "anunciar") as anunciar:
            with con_pseudo():
                self._manejar(control).alternar_igualacion()
        control.detener_igualacion.assert_called_once_with()
        texto = anunciar.call_args.args[0]
        self.assertTrue(texto.startswith("[¡"), texto)

    def test_sin_carpeta_marca(self):
        control = mock.Mock()
        control.midiendo_igualacion.return_value = False
        control.biblioteca_actual.return_value = None
        control.biblioteca.side_effect = lambda al: al(None)
        with mock.patch.object(igualando, "anunciar") as anunciar:
            with con_pseudo():
                self._manejar(control).alternar_igualacion()
        texto = anunciar.call_args.args[0]
        self.assertTrue(texto.startswith("[¡"), texto)

    def test_empezar_marca_cada_codigo(self):
        casos = (
            (sonoridad.INICIO, 7),
            (sonoridad.YA_MIDIENDO, 7),
            (sonoridad.OPCION_APAGADA, 0),
            (sonoridad.SIN_FFMPEG, 0),
            (sonoridad.NADA_PENDIENTE, 0),
        )
        for codigo, total in casos:
            with self.subTest(codigo=codigo):
                control = mock.Mock()
                control.iniciar_medicion.return_value = ResultadoIgualacion(
                    codigo, total)
                with mock.patch.object(igualando, "anunciar") as anunciar, \
                        mock.patch.object(igualando, "_snd"):
                    with con_pseudo():
                        self._manejar(control)._empezar_igualacion(["a.mp3"])
                anunciar.assert_called_once()
                texto = anunciar.call_args.args[0]
                self.assertTrue(texto.startswith("[¡"), texto)
                if total:
                    self.assertIn("7", texto)

    def _pregunta(self, respuesta):
        control = mock.Mock()
        control.confirmar_pregunta.return_value = (1, 5 * 1024 * 1024)
        with mock.patch.object(igualando.confirmar, "preguntar_tres",
                               return_value=respuesta) as preguntar, \
                mock.patch.object(igualando, "anunciar"), \
                mock.patch.object(igualando, "_snd"):
            with con_pseudo():
                self._manejar(control)._al_pendientes_pregunta(
                    ["a.mp3"], 5 * 1024 * 1024)
        return control, preguntar

    def test_el_cuadro_muestra_el_mensaje_y_los_tres_botones(self):
        _control, preguntar = self._pregunta(confirmar.ID_CANCEL)
        mensaje, titulo, si, no, cancelar = preguntar.call_args.args[1:6]
        self.assertTrue(mensaje.startswith("[¡"), mensaje)
        self.assertIn("Hay 1 canción", mensaje)
        self.assertIn("5 MB", mensaje)
        with con_pseudo():
            self.assertEqual(titulo, _(pregunta_igualar.TITULO))
            self.assertEqual((si, no, cancelar), (
                _(pregunta_igualar.IGUALAR_AHORA),
                _(pregunta_igualar.CASILLA),
                _(pregunta_igualar.MAS_TARDE)))

    def test_igualar_ahora_empieza_la_igualacion(self):
        control, _preguntar = self._pregunta(confirmar.ID_YES)
        control.iniciar_medicion.assert_called_once_with(["a.mp3"])
        control.fijar_preguntar_igualar.assert_not_called()

    def test_mas_tarde_no_iguala_ni_apaga_la_pregunta(self):
        control, _preguntar = self._pregunta(confirmar.ID_CANCEL)
        control.iniciar_medicion.assert_not_called()
        control.fijar_preguntar_igualar.assert_not_called()

    def test_no_volver_a_preguntar_apaga_sin_igualar(self):
        control, _preguntar = self._pregunta(confirmar.ID_NO)
        control.iniciar_medicion.assert_not_called()
        control.fijar_preguntar_igualar.assert_called_once_with(False)

    def test_mas_tarde_es_el_boton_predeterminado(self):
        _control, preguntar = self._pregunta(confirmar.ID_CANCEL)
        with con_pseudo():
            self.assertEqual(preguntar.call_args.args[5],
                             _(pregunta_igualar.MAS_TARDE))


if __name__ == "__main__":
    unittest.main()
