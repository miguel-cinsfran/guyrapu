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

    def test_p1_cantidad_es_el_ultimo_filtro_y_se_oculta_con_ellos(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        wx.SafeYield()
        self.assertFalse(pagina.filtros.cho_cantidad.IsShown())
        visibles = [pagina.campo, pagina.btn_buscar,
                    pagina.filtros.chk_filtros, pagina.lista,
                    pagina.selector_formato.cho_formato,
                    pagina.selector_formato.cho_calidad,
                    pagina.btn_descargar]
        for actual, esperado in zip(visibles, visibles[1:]):
            with self.subTest(desde=actual.GetName()):
                actual.SetFocus()
                actual.Navigate()
                self.assertIs(wx.Window.FindFocus(), esperado)
        pagina.filtros.chk_filtros.SetValue(True)
        pagina._on_filtros(None)
        pagina.Layout()
        wx.SafeYield()
        con_filtros = [pagina.filtros.cho_orden, pagina.filtros.cho_cantidad,
                       pagina.lista]
        for actual, esperado in zip(con_filtros, con_filtros[1:]):
            with self.subTest(desde=actual.GetName(), con_filtros=True):
                actual.SetFocus()
                actual.Navigate()
                self.assertIs(wx.Window.FindFocus(), esperado)
        cantidad = rect_visible(pagina.filtros.cho_cantidad)
        orden = rect_visible(pagina.filtros.cho_orden)
        self.assertAlmostEqual(cantidad.y, orden.y, delta=2)
        self.assertGreater(cantidad.x, orden.x)

    def test_p1_cantidad_elegida_se_respeta_con_filtros_ocultos(self):
        self._con_busqueda(_respuesta([_resultado("a")]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.filtros.fijar_cantidad(50)
        pagina.campo.SetValue("cumbia")
        pagina.filtros.chk_filtros.SetValue(False)
        pagina._on_filtros(None)
        pagina._on_buscar(None)
        wx.SafeYield()
        self.assertFalse(pagina.filtros.chk_filtros.GetValue())
        self.assertEqual(busqueda_youtube.buscar.call_args.args[3], 50)

    def test_p1_con_el_foco_en_cantidad_ocultar_filtros_lo_pasa_a_la_casilla(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.filtros.chk_filtros.SetValue(True)
        pagina._on_filtros(None)
        wx.SafeYield()
        pagina.filtros.cho_cantidad.SetFocus()
        pagina.filtros.chk_filtros.SetValue(False)
        pagina._on_filtros(None)
        wx.SafeYield()
        self.assertIs(wx.Window.FindFocus(), pagina.filtros.chk_filtros)

    def test_el_renglon_de_buscar_deja_8_px_arriba_como_descargas(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        wx.SafeYield()
        arriba = min(control.GetPosition().y for control in (
            pagina.campo, pagina.btn_buscar, pagina.filtros.chk_filtros))
        self.assertEqual(arriba, 8)

    def test_sin_resultados_mostrar_mas_se_oculta_y_el_foco_va_a_la_lista(self):
        buscado = self._con_busqueda(_respuesta([_resultado("a")]))
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        wx.SafeYield()
        self.assertTrue(pagina.btn_mas.IsShown())
        buscado.return_value = _respuesta([])
        pagina.btn_mas.SetFocus()
        pagina.campo.SetValue("nada")
        pagina._on_buscar(None)
        wx.SafeYield()
        self.assertFalse(pagina.btn_mas.IsShown())
        self.assertFalse(self._etiqueta_detalles(pagina).IsShown())
        self.assertIs(wx.Window.FindFocus(), pagina.lista)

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
             ("StaticText", "Ti&po:"),
             ("Choice", "Tipo"),
             ("StaticText", "Du&ración:"),
             ("Choice", "Duración"),
             ("StaticText", "Fec&ha:"),
             ("Choice", "Fecha"),
             ("StaticText", "&Orden:"),
             ("Choice", "Orden"),
             ("StaticText", "Ca&ntidad:"),
             ("Choice", "Cantidad"),
             ("Button", "VolverResultados"),
             ("Button", "AgregarListaEntera"),
             ("ListCtrl", "Resultados de la búsqueda"),
             ("StaticText", "D&etalles:"),
             ("Button", "MostrarMas"),
             ("TextCtrl", "Detalles"),
             ("StaticText", "&Formato:"),
             ("Choice", "Formato"),
             ("StaticText", "Cali&dad:"),
             ("Choice", "Calidad"),
             ("Button", "DescargarElegidos")])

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
        self.assertFalse(pagina.btn_mas.IsShown())
        orden = [pagina.campo, pagina.btn_buscar,
                 pagina.filtros.chk_filtros,
                 pagina.lista,
                 pagina.selector_formato.cho_formato,
                 pagina.selector_formato.cho_calidad,
                 pagina.btn_descargar, dialogo.btn_cerrar]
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
                     pagina.btn_descargar]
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
            formulario.ETIQUETA_A_CONTROL)
        controles = pagina.filtros._controles_filtros
        for indice in range(0, len(controles), 2):
            rotulo, control = controles[indice], controles[indice + 1]
            rect = rect_visible(control)
            self.assertEqual(
                rect.x - (rotulo.GetPosition().x
                          + rotulo.GetSize().width),
                formulario.ETIQUETA_A_CONTROL)
            if indice:
                anterior = rect_visible(controles[indice - 1])
                self.assertEqual(
                    rotulo.GetPosition().x
                    - (anterior.x + anterior.width),
                    formulario.ENTRE_PARES_EN_RENGLON)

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


    def _pagina_con_resultados(self, items, ancho=876, alto=560):
        self._con_busqueda(_respuesta(items))
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.SetSize((ancho, alto))
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        pagina.Layout()
        wx.SafeYield()
        return pagina

    def test_p2_vistas_solo_el_numero_y_alineado_a_la_derecha(self):
        pagina = self._pagina_con_resultados([_resultado("a", vistas=4353830)])
        lista = pagina.lista
        self.assertEqual(lista.GetItemText(0, 3), "4.353.830")
        self.assertEqual(lista.GetColumn(3).GetAlign(), wx.LIST_FORMAT_RIGHT)
        self.assertEqual(lista.GetColumn(3).GetText(), "Vistas")

    def test_p3_titulo_mide_320_o_mas_con_la_barra_a_la_vista(self):
        items = [_resultado(str(i), vistas=4353830) for i in range(10)]
        pagina = self._pagina_con_resultados(items, ancho=876)
        anchos = [pagina.lista.GetColumnWidth(i) for i in range(5)]
        self.assertGreaterEqual(anchos[0], 320, anchos)

    def test_p4_a_cada_alto_de_un_pixel_la_ultima_fila_entra_entera(self):
        items = [_resultado(str(i)) for i in range(10)]
        pagina = self._pagina_con_resultados(items, alto=520)
        ancho = pagina.GetSize().width
        for alto in range(520, 520 + 33):
            with self.subTest(alto=alto):
                pagina.SetSize((ancho, alto))
                pagina.Layout()
                wx.SafeYield()
                cliente = pagina.lista.GetClientSize().height
                abajo = rect_visible(pagina.btn_descargar)
                self.assertLessEqual(abajo.y + abajo.height,
                                     pagina.GetClientSize().height)
                for indice in range(pagina.lista.GetItemCount()):
                    rect = pagina.lista.GetItemRect(indice)
                    if rect.y >= cliente:
                        break
                    self.assertLessEqual(rect.y + rect.height, cliente)

    def _sin_recortes(self, pagina):
        alto = pagina.GetClientSize().height
        for control in (pagina.selector_formato.cho_formato,
                        pagina.selector_formato.cho_calidad,
                        pagina.btn_descargar):
            rect = control.GetRect()
            self.assertLessEqual(rect.y + rect.height, alto, control.GetName())
            self.assertGreaterEqual(rect.height, control.GetBestSize().height)
        cliente = pagina.lista.GetClientSize().height
        fila = pagina.lista.GetItemRect(0)
        self.assertGreaterEqual(cliente, fila.y + fila.height)

    def test_p4_el_renglon_de_descargar_entra_entero_en_todos_los_estados(self):
        items = [_resultado(str(i)) for i in range(20)]
        pagina = self._pagina_con_resultados(items)
        for filtros, dentro in ((False, False), (True, False),
                                (False, True), (True, True)):
            pagina.filtros.chk_filtros.SetValue(filtros)
            pagina._on_filtros(None)
            pagina.btn_volver.Show(dentro)
            pagina.btn_todo.Show(dentro)
            for alto in range(470, 700, 3):
                with self.subTest(filtros=filtros, dentro=dentro, alto=alto):
                    pagina.SetSize((876, alto))
                    pagina.Layout()
                    self._sin_recortes(pagina)

    def test_p4_al_llegar_resultados_sin_cambiar_el_tamano_nada_se_recorta(self):
        self._con_busqueda(_respuesta([_resultado(str(i)) for i in range(20)]))
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.pagina_buscador
        pagina.SetSize((876, 470))
        pagina.Layout()
        wx.SafeYield()
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        wx.SafeYield()
        self._sin_recortes(pagina)

    def test_p4_con_menos_filas_que_alto_la_lista_conserva_todo_lo_libre(self):
        pagina = self._pagina_con_resultados([_resultado("a"), _resultado("b")])
        libre = pagina.lista.GetSize().height
        self.assertGreater(pagina.GetSize().height, 0)
        self.assertEqual(pagina.lista.GetItemCount(), 2)
        self.assertGreater(libre, 0)

    def test_p5_volver_y_lista_entera_van_arriba_de_la_tabla_a_la_izquierda(self):
        pagina = self._pagina_con_resultados([_resultado("a")])
        pagina.btn_volver.Show(True)
        pagina.btn_todo.Show(True)
        pagina.Layout()
        wx.SafeYield()
        volver = rect_visible(pagina.btn_volver)
        todo = rect_visible(pagina.btn_todo)
        tabla = rect_visible(pagina.lista)
        self.assertLess(volver.y + volver.height, tabla.y + 1)
        self.assertLess(todo.y + todo.height, tabla.y + 1)
        self.assertLess(volver.x, todo.x)
        self.assertLess(todo.x + todo.width, pagina.GetSize().width // 2)

    def test_p6_detalles_arriba_de_su_cuadro_y_mostrar_mas_a_su_derecha(self):
        pagina = self._pagina_con_resultados([_resultado("a")])
        etiqueta = rect_visible(self._etiqueta_detalles(pagina))
        caja = rect_visible(pagina.txt_detalles)
        mas = rect_visible(pagina.btn_mas)
        self.assertLess(etiqueta.y + etiqueta.height, caja.y + 1)
        self.assertEqual(caja.x, 0)
        self.assertEqual(caja.width, pagina.GetSize().width)
        self.assertAlmostEqual(mas.y, etiqueta.y, delta=etiqueta.height)
        self.assertGreater(mas.x, etiqueta.x + etiqueta.width - 1)

    def test_p7_descargar_va_a_la_derecha_de_formato_y_calidad(self):
        pagina = self._pagina_con_resultados([_resultado("a")])
        selector = pagina.selector_formato
        formato = rect_visible(selector.cho_formato)
        calidad = rect_visible(selector.cho_calidad)
        descargar = rect_visible(pagina.btn_descargar)
        self.assertEqual(formato.y, calidad.y)
        self.assertEqual(calidad.y, descargar.y)
        self.assertGreater(descargar.x, calidad.x + calidad.width - 1)
        self.assertEqual(descargar.x + descargar.width,
                         pagina.GetSize().width)

    def test_p8_dieciseis_entre_bloques_y_cuatro_entre_rotulo_y_cuadro(self):
        pagina = self._pagina_con_resultados([_resultado("a")])
        tabla = rect_visible(pagina.lista)
        etiqueta = rect_visible(self._etiqueta_detalles(pagina))
        caja = rect_visible(pagina.txt_detalles)
        mas = rect_visible(pagina.btn_mas)
        self.assertEqual(mas.y - (tabla.y + tabla.height), 16)
        self.assertEqual(caja.y - (etiqueta.y + etiqueta.height), 4)
        formato = rect_visible(pagina.selector_formato.cho_formato)
        detalles, renglon = [
            hijo for hijo in pagina.GetSizer().GetChildren()
            if not hijo.IsSpacer()][-2:]
        abajo = detalles.GetPosition().y + detalles.GetSize().height
        self.assertEqual(formato.y - abajo, 16)
        rotulo = rect_visible(pagina.selector_formato._etiqueta_formato)
        self.assertEqual(formato.x - (rotulo.x + rotulo.width), 4)


if __name__ == "__main__":
    unittest.main()
