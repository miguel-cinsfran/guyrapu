# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la pestaña de búsqueda del Administrador de descargas."""

import unittest
from unittest import mock

from guyrapu.downloads import busqueda_youtube, descargas
from guyrapu.ui import (descargas_acciones, descargas_buscador,
                        descargas_listas, formulario, gui_descargas)
from guyrapu.ui import buscador_tandas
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
        visibles = [pagina.campo, pagina.btn_buscar,
                    pagina.filtros.chk_filtros, pagina.cho_cantidad,
                    pagina.lista, pagina.txt_detalles,
                    pagina.btn_agregar, pagina.btn_mas]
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
             ("Button", "AgregarACola"),
             ("Button", "MostrarMas")])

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


if __name__ == "__main__":
    unittest.main()
