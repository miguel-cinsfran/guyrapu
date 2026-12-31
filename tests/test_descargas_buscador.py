# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la pestaña de búsqueda del Administrador de descargas."""

import unittest
from unittest import mock

from guyrapu.downloads import busqueda_youtube, descargas
from guyrapu.ui import (buscador_contenido, descargas_acciones,
                        descargas_buscador, descargas_listas, formulario,
                        gui_descargas)
from guyrapu.ui import buscador_tandas
from guyrapu.ui import tema as _tema
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


def _resultado(id="a", duracion=60, vistas=10):
    return busqueda_youtube.Resultado(
        id=id, url=f"https://www.youtube.com/watch?v={id}",
        titulo=f"Título {id}", canal=f"Canal {id}", duracion=duracion,
        vistas=vistas, marca_tiempo=1700000000,
        descripcion=f"Descripción {id}", tipo="video",
        en_directo=False, programado=False)


def _respuesta(items, error="", hay_mas=False):
    return busqueda_youtube.RespuestaBusqueda(list(items), error, hay_mas)


class _CorreYa:

    def __init__(self, destino, argumentos):
        self._destino = destino
        self._argumentos = argumentos

    def start(self):
        self._destino(*self._argumentos)


class _NoCorre:

    def start(self):
        pass


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestBuscadorColumnasYDetalles(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        gui_descargas._registrados.clear()

    def tearDown(self):
        descargas.reiniciar_gestor()
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None

    def _sin_disco(self):
        parches = (
            mock.patch.object(descargas_listas.historial_descargas, "cargar",
                              return_value=[]),
            mock.patch.object(descargas_listas.historial_descargas, "guardar"),
            mock.patch.object(descargas_acciones.historial_descargas, "guardar"),
            mock.patch.object(descargas_buscador.busquedas_recientes, "cargar",
                              return_value=[]),
            mock.patch.object(descargas_buscador.busquedas_recientes, "guardar"),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def _dialogo(self):
        self._sin_disco()
        dialogo = gui_descargas.GestorDescargasDialog(None)
        self.addCleanup(destruir, dialogo)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        return dialogo

    def _con_busqueda(self, respuesta):
        busco = mock.patch.object(
            descargas_buscador.busqueda_youtube, "buscar",
            return_value=respuesta)
        buscado = busco.start()
        self.addCleanup(busco.stop)
        hilo = mock.patch.object(
            buscador_tandas.diagnostico, "crear_hilo",
            side_effect=lambda destino, nombre, args=(), **kw:
            _CorreYa(destino, args))
        hilo.start()
        self.addCleanup(hilo.stop)
        entrega = mock.patch.object(
            descargas_buscador.wx, "CallAfter",
            side_effect=lambda funcion, *args, **kw: funcion(*args, **kw))
        entrega.start()
        self.addCleanup(entrega.stop)
        anunciar = mock.patch.object(descargas_buscador, "anunciar")
        anunciar.start()
        self.addCleanup(anunciar.stop)
        anunciar_tanda = mock.patch.object(buscador_tandas, "anunciar")
        anunciar_tanda.start()
        self.addCleanup(anunciar_tanda.stop)
        sonido = mock.patch.object(buscador_tandas._snd, "reproducir")
        sonido.start()
        self.addCleanup(sonido.stop)
        return buscado

    def test_p3_cantidad_va_en_el_mismo_renglon_y_antes_de_los_filtros(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        wx.SafeYield()
        casilla = pagina.filtros.chk_filtros.GetScreenRect()
        cantidad = pagina.cho_cantidad.GetScreenRect()
        self.assertLess(casilla.y, cantidad.y + cantidad.height)
        self.assertLess(cantidad.y, casilla.y + casilla.height)
        self.assertFalse(pagina.txt_detalles.IsShown())
        visibles = [pagina.campo, pagina.btn_buscar,
                    pagina.filtros.chk_filtros, pagina.cho_cantidad,
                    pagina.lista,
                    pagina.selector_formato.cho_formato,
                    pagina.selector_formato.cho_calidad,
                    pagina.btn_descargar, pagina.btn_mas]
        for actual, esperado in zip(visibles, visibles[1:]):
            with self.subTest(desde=actual.GetName()):
                actual.SetFocus()
                actual.Navigate()
                self.assertIs(wx.Window.FindFocus(), esperado)
        pagina.filtros.chk_filtros.SetValue(True)
        pagina._on_filtros(None)
        pagina.Layout()
        wx.SafeYield()
        con_filtros = [pagina.cho_cantidad, pagina.filtros.cho_tipo,
                       pagina.filtros.cho_duracion,
                       pagina.filtros.cho_fecha,
                       pagina.filtros.cho_orden, pagina.lista]
        for actual, esperado in zip(con_filtros, con_filtros[1:]):
            with self.subTest(desde=actual.GetName(), con_filtros=True):
                actual.SetFocus()
                actual.Navigate()
                self.assertIs(wx.Window.FindFocus(), esperado)

    def test_p4_en_ventana_de_fabrica_y_filtros_ocultos_entran_seis_filas(self):
        items = [_resultado(str(i)) for i in range(10)]
        self._con_busqueda(_respuesta(items))
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        panel = dialogo.btn_cerrar.GetParent()
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        wx.SafeYield()
        self.assertFalse(pagina.filtros.chk_filtros.GetValue())
        self.assertGreaterEqual(pagina.lista.GetItemCount(), 6)
        alto = pagina.lista.GetClientSize().height
        self.assertGreater(alto, 0)
        for indice in range(6):
            rect = pagina.lista.GetItemRect(indice)
            with self.subTest(fila=indice):
                self.assertGreater(rect.height, 0)
                self.assertLessEqual(rect.y + rect.height, alto)

    def test_el_orden_de_los_hijos_es_el_de_main(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador

        def firma(hijo):
            if isinstance(hijo, wx.StaticText):
                return (type(hijo).__name__, hijo.GetLabel())
            return (type(hijo).__name__, hijo.GetName())

        self.assertEqual(
            [firma(hijo) for hijo in pagina.GetChildren()],
            [("StaticText", "B&uscar o pegar enlace:"),
             ("ComboBox", "Buscar o pegar enlace"),
             ("Button", "BuscarYoutube"),
             ("CheckBox", "Mostrar filtros"),
             ("Choice", "Cantidad"),
             ("StaticText", "Ti&po:"),
             ("Choice", "Tipo"),
             ("StaticText", "Du&ración:"),
             ("Choice", "Duración"),
             ("StaticText", "Fec&ha:"),
             ("Choice", "Fecha"),
             ("StaticText", "&Orden:"),
             ("Choice", "Orden"),
             ("StaticText", "Ca&ntidad:"),
             ("ListCtrl", "Resultados de la búsqueda"),
             ("StaticText", "D&etalles:"),
             ("TextCtrl", "Detalles"),
             ("Button", "VolverResultados"),
             ("Button", "AgregarListaEntera"),
             ("StaticText", "&Formato:"),
             ("Choice", "Formato"),
             ("StaticText", "Cali&dad:"),
             ("Choice", "Calidad"),
             ("Button", "DescargarElegidos"),
             ("Button", "MostrarMas")])

    def test_p1_orden_de_tab_en_la_ventana_de_fabrica(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        panel = dialogo.btn_cerrar.GetParent()
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        wx.SafeYield()
        orden = [pagina.campo, pagina.btn_buscar,
                 pagina.filtros.chk_filtros, pagina.cho_cantidad,
                 pagina.lista,
                 pagina.selector_formato.cho_formato,
                 pagina.selector_formato.cho_calidad,
                 pagina.btn_descargar, pagina.btn_mas, dialogo.btn_cerrar]
        self.assertEqual(
            [pagina.btn_volver.IsShown(), pagina.btn_todo.IsShown()],
            [False, False])
        self.assertFalse(pagina.txt_detalles.IsShown())
        for actual, esperado in zip(orden, orden[1:]):
            with self.subTest(ida=actual.GetName()):
                actual.SetFocus()
                self.assertTrue(
                    actual.Navigate(wx.NavigationKeyEvent.IsForward))
                self.assertIs(wx.Window.FindFocus(), esperado)
        for actual, esperado in zip(reversed(orden), reversed(orden[:-1])):
            with self.subTest(vuelta=actual.GetName()):
                actual.SetFocus()
                self.assertTrue(
                    actual.Navigate(wx.NavigationKeyEvent.IsBackward))
                self.assertIs(wx.Window.FindFocus(), esperado)
        self.assertEqual(
            [(pagina.btn_descargar.GetLabel(), pagina.btn_descargar.GetName()),
             (pagina.btn_buscar.GetLabel(), pagina.btn_buscar.GetName())],
            [("Desc&argar", "DescargarElegidos"), ("&Buscar", "BuscarYoutube")])

    def test_p1_el_renglon_de_formato_entra_en_el_ancho_de_fabrica(self):
        from tests.letras_acceso import ingles
        for idioma in (None, ingles()):
            with self.subTest(idioma="ingles" if idioma else "espanol"):
                if idioma is not None:
                    idioma.__enter__()
                try:
                    self._revisar_ancho_del_renglon()
                finally:
                    if idioma is not None:
                        idioma.__exit__(None, None, None)

    def _revisar_ancho_del_renglon(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        panel = dialogo.btn_cerrar.GetParent()
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        wx.SafeYield()
        ancho = pagina.GetClientSize().width
        controles = [pagina.selector_formato.cho_formato,
                     pagina.selector_formato.cho_calidad,
                     pagina.btn_descargar, pagina.btn_mas]
        for indice, control in enumerate(controles):
            rect = rect_visible(control)
            with self.subTest(control=control.GetName()):
                self.assertLessEqual(rect.x + rect.width, ancho)
                if indice:
                    anterior = rect_visible(controles[indice - 1])
                    self.assertGreaterEqual(rect.x, anterior.x + anterior.width)

    def test_la_separacion_comun_va_en_el_campo_la_cantidad_y_los_filtros(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.filtros.chk_filtros.SetValue(True)
        pagina._on_filtros(None)
        pagina.Layout()
        wx.SafeYield()
        hijos = list(pagina.GetChildren())
        rotulo_campo = next(
            hijo for hijo in hijos if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "B&uscar o pegar enlace:")
        campo = rect_visible(pagina.campo)
        self.assertEqual(
            campo.x - (rotulo_campo.GetPosition().x
                       + rotulo_campo.GetSize().width),
            formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
        controles = pagina.filtros._controles_filtros
        for indice in range(0, len(controles), 2):
            rotulo, control = controles[indice], controles[indice + 1]
            rect = rect_visible(control)
            self.assertEqual(
                rect.x - (rotulo.GetPosition().x
                          + rotulo.GetSize().width),
                formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
            if indice:
                anterior = rect_visible(controles[indice - 1])
                self.assertEqual(
                    rotulo.GetPosition().x
                    - (anterior.x + anterior.width),
                    formulario.ENTRE_PARES_EN_RENGLON)
        rotulo_cantidad = next(
            hijo for hijo in hijos if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "Ca&ntidad:")
        cantidad = rect_visible(pagina.cho_cantidad)
        self.assertEqual(
            cantidad.x - (rotulo_cantidad.GetPosition().x
                          + rotulo_cantidad.GetSize().width),
            formulario.ETIQUETA_A_CONTROL_EN_RENGLON)

    def _colores(self, pagina):
        return (pagina.btn_buscar.GetBackgroundColour(),
                pagina.btn_descargar.GetBackgroundColour())

    def _assert_buscar_principal(self, pagina):
        buscar, descargar = self._colores(pagina)
        self.assertEqual(buscar, _tema._T.primary)
        self.assertEqual(descargar, _tema._T.btn)

    def _assert_descargar_principal(self, pagina):
        buscar, descargar = self._colores(pagina)
        self.assertEqual(descargar, _tema._T.primary)
        self.assertEqual(buscar, _tema._T.btn)

    def _etiqueta_detalles(self, pagina):
        return next(hijo for hijo in pagina.GetChildren()
                    if isinstance(hijo, wx.StaticText)
                    and hijo.GetLabel() == "D&etalles:")

    def test_p4_recien_abierta_dice_que_aparecera_y_oculta_detalles(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertEqual(
            pagina.lista.GetItemText(0, 0),
            "No hay resultados. Aquí aparecen los vídeos de YouTube que "
            "coinciden con tu búsqueda. Escribe un texto y usa Buscar.")
        self.assertEqual(pagina.lista.GetFirstSelected(), 0)
        self.assertTrue(pagina._lista_acciones.vacia())
        self.assertFalse(self._etiqueta_detalles(pagina).IsShown())
        self.assertFalse(pagina.txt_detalles.IsShown())

    def test_p4_resultados_muestran_detalles_y_sin_resultados_los_oculta(self):
        items = [_resultado("a")]
        buscado = self._con_busqueda(_respuesta(items))
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        etiqueta = self._etiqueta_detalles(pagina)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        wx.SafeYield()
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertTrue(etiqueta.IsShown())
        self.assertTrue(pagina.txt_detalles.IsShown())
        pagina.txt_detalles.SetFocus()
        wx.SafeYield()
        self.assertIs(wx.Window.FindFocus(), pagina.txt_detalles)
        buscado.return_value = _respuesta([])
        pagina.campo.SetValue("nada")
        pagina._on_buscar(None)
        wx.SafeYield()
        self.assertFalse(etiqueta.IsShown())
        self.assertFalse(pagina.txt_detalles.IsShown())
        self.assertIs(wx.Window.FindFocus(), pagina.lista)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertTrue(pagina.lista.GetItemText(0, 0).startswith(
            "No hay resultados para «nada»."))

    def test_p4_error_de_busqueda_va_en_la_lista_vacia_y_se_anuncia(self):
        self._con_busqueda(_respuesta([], error="Falla la red"))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        etiqueta = self._etiqueta_detalles(pagina)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertEqual(pagina.lista.GetItemText(0, 0), "Falla la red")
        self.assertEqual(pagina.txt_detalles.GetValue(), "")
        self.assertFalse(etiqueta.IsShown())
        self.assertFalse(pagina.txt_detalles.IsShown())
        descargas_buscador.anunciar.assert_called_with("Falla la red")

    def test_p4_error_al_entrar_al_contenido_vuelve_a_los_resultados(self):
        lista = busqueda_youtube.Resultado(
            id="l", url="https://www.youtube.com/playlist?list=PL1",
            titulo="Título l", canal="Canal l", duracion=None, vistas=None,
            marca_tiempo=None, descripcion="", tipo="lista",
            en_directo=False, programado=False)
        self._con_busqueda(_respuesta([_resultado("a"), lista]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        etiqueta = self._etiqueta_detalles(pagina)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertTrue(pagina.txt_detalles.IsShown())
        buscador_tandas._snd.reproducir.reset_mock()
        with mock.patch.object(
                buscador_contenido, "contenido",
                return_value=_respuesta([], error="Falla la red")), \
                mock.patch.object(buscador_contenido, "anunciar") as avisar:
            pagina._entrar_en_contenido(lista.url)
        self.assertFalse(pagina._vista.activa)
        self.assertEqual(pagina.lista.GetItemCount(), 2)
        self.assertEqual(pagina.lista.GetItemText(0, 0), "Título a")
        self.assertEqual(pagina.lista.GetFirstSelected(), 0)
        self.assertTrue(etiqueta.IsShown())
        self.assertTrue(pagina.txt_detalles.IsShown())
        self.assertNotIn("Falla la red", pagina.txt_detalles.GetValue())
        sonidos = [l.args[0] for l in
                   buscador_tandas._snd.reproducir.call_args_list]
        self.assertEqual(sonidos.count("busqueda_fallida"), 1)
        dichos = [l.args[0] for l in avisar.call_args_list]
        self.assertEqual(dichos.count("Falla la red"), 1)

    def test_p4_error_al_cargar_mas_conserva_filas_seleccion_y_detalles(self):
        lista = busqueda_youtube.Resultado(
            id="l", url="https://www.youtube.com/playlist?list=PL1",
            titulo="Título l", canal="Canal l", duracion=None, vistas=None,
            marca_tiempo=None, descripcion="", tipo="lista",
            en_directo=False, programado=False)
        self._con_busqueda(_respuesta([lista]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        etiqueta = self._etiqueta_detalles(pagina)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        primera = busqueda_youtube.RespuestaBusqueda(
            [_resultado("a"), _resultado("b")], "", True, "Una lista", 2)
        error = busqueda_youtube.RespuestaBusqueda(
            [], "Falla la red", False)
        with mock.patch.object(
                buscador_contenido, "contenido",
                side_effect=[primera, error]):
            pagina._entrar_en_contenido(lista.url)
            self.assertTrue(pagina._vista.activa)
            self.assertEqual(pagina.lista.GetItemCount(), 2)
            pagina.lista.SetItemState(0, 0, wx.LIST_STATE_SELECTED)
            pagina.lista.SetItemState(
                1, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
            pagina.lista.Focus(1)
            pagina._on_elegir(None)
            filas = [pagina.lista.GetItemText(i, 0) for i in range(2)]
            seleccion = pagina.lista.GetFirstSelected()
            detalles = pagina.txt_detalles.GetValue()
            self.assertIn("Título b", detalles)
            self.assertTrue(etiqueta.IsShown())
            self.assertTrue(pagina.txt_detalles.IsShown())
            buscador_tandas._snd.reproducir.reset_mock()
            with mock.patch.object(
                    buscador_contenido, "anunciar") as avisar:
                pagina._on_mas(None)
        self.assertTrue(pagina._vista.activa)
        self.assertEqual(
            [pagina.lista.GetItemText(i, 0) for i in range(2)], filas)
        self.assertEqual(pagina.lista.GetFirstSelected(), seleccion)
        self.assertEqual(pagina.txt_detalles.GetValue(), detalles)
        self.assertTrue(etiqueta.IsShown())
        self.assertTrue(pagina.txt_detalles.IsShown())
        sonidos = [l.args[0] for l in
                   buscador_tandas._snd.reproducir.call_args_list]
        self.assertEqual(sonidos.count("busqueda_fallida"), 1)
        avisar.assert_called_once_with("Falla la red")

    def test_p3_color_de_buscar_y_descargar_segun_haya_resultados(self):
        items = [_resultado("a")]
        buscado = self._con_busqueda(_respuesta(items))
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        with mock.patch.object(_tema, "ALTO_CONTRASTE", False):
            pagina = dialogo.pagina_buscador
            self._assert_buscar_principal(pagina)
            pagina.campo.SetValue("cumbia")
            pagina._on_buscar(None)
            self._assert_descargar_principal(pagina)
            with mock.patch.object(
                    buscador_tandas.diagnostico, "crear_hilo",
                    side_effect=lambda *a, **k: _NoCorre()):
                pagina.campo.SetValue("mientras busca")
                pagina._on_buscar(None)
            self._assert_buscar_principal(pagina)
            buscado.return_value = _respuesta([])
            pagina.campo.SetValue("sin nada")
            pagina._on_buscar(None)
            self._assert_buscar_principal(pagina)
            buscado.return_value = _respuesta([], error="Falla la red")
            pagina.campo.SetValue("con error")
            pagina._on_buscar(None)
            self._assert_buscar_principal(pagina)
            buscado.return_value = _respuesta(items)
            pagina.campo.SetValue("cumbia")
            pagina._on_buscar(None)
            self._assert_descargar_principal(pagina)
            buscado.return_value = _respuesta([])
            pagina.campo.SetValue("vaciada")
            pagina._on_buscar(None)
            self._assert_buscar_principal(pagina)


if __name__ == "__main__":
    unittest.main()
