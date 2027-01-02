# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de accesibilidad del selector y de la página única de descargas."""

import tempfile
import unittest
import threading
from pathlib import Path
from unittest import mock

from guyrapu.downloads import descargas
from guyrapu.downloads import busqueda_youtube
from guyrapu.downloads import estados_descarga
from guyrapu.downloads import filas_descargas
from guyrapu.music.modelo import Tema
from guyrapu.ui import barra_progreso, descargas_acciones, descargas_buscador, descargas_listas, gui_descargas
from guyrapu.ui import banda_descargas, formulario, lista_acciones, paleta, preferencias_comun
from guyrapu.ui import accesibilidad
from guyrapu.ui import tema as _tema
from guyrapu.ui import buscador_acciones, buscador_escucha
from guyrapu.ui.buscador_acciones import AccionesResultado, opciones_de
from guyrapu.ui import buscador_contenido
from guyrapu.ui import buscador_tandas
from guyrapu.core import nombre_msaa
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


def _capturar(control):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(_tema._T.field))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _tiene_color(imagen, color, tolerancia=0, zona=None):
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    buscado = (color.Red(), color.Green(), color.Blue())
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado)):
                return True
    return False


class TestOpcionesDeResultado(unittest.TestCase):
    # Sin ventana: opciones_de es pura, solo mira el Resultado.

    def _res(self, tipo="video", directo=False, programado=False):
        return busqueda_youtube.Resultado(
            id="a", url="https://www.youtube.com/watch?v=a",
            titulo="Título a", canal="Canal a", duracion=60, vistas=10,
            marca_tiempo=1700000000, descripcion="", tipo=tipo,
            en_directo=directo, programado=programado)

    def test_tabla(self):
        video = self._res()
        casos = [
            ((video, True, True),
              ("agregar", "escuchar", "audio", "video", "formato", "app",
               "musica", "copiar", "navegador", "sitios")),
            ((video, False, False),
              ("agregar", "escuchar", "audio", "video", "formato", "copiar",
               "navegador", "sitios")),
            ((self._res(directo=True), True, True),
             ("app", "musica", "copiar", "navegador", "sitios")),
            ((self._res(directo=True), False, False),
             ("copiar", "navegador", "sitios")),
            ((self._res(programado=True), True, True),
             ("copiar", "navegador", "sitios")),
            ((self._res(tipo="lista"), True, True),
             ("contenido", "agregar", "musica", "copiar", "navegador",
              "sitios")),
            ((self._res(tipo="lista"), False, False),
             ("contenido", "agregar", "copiar", "navegador", "sitios")),
            ((self._res(tipo="canal"), True, True),
             ("contenido", "copiar", "navegador", "sitios")),
            (([video, self._res()], True, True),
             ("agregar", "audio", "video", "sitios")),
            (([video, self._res(tipo="lista")], False, False),
             ("agregar", "audio", "video", "sitios")),
            (([video, self._res(tipo="canal")], True, True),
             ("sitios",)),
            (([video, self._res(directo=True)], True, True),
             ("sitios",)),
        ]
        for (entrada, hay_app, hay_musica), esperado in casos:
            with self.subTest(entrada=entrada, hay_musica=hay_musica):
                self.assertEqual(
                    opciones_de(entrada, hay_app, hay_musica), esperado)


class TestTablaEstadosSinVentana(unittest.TestCase):
    # Sin ventana: la tabla vive en el módulo, así no se crea ningún control.

    def test_tabla_cubre_los_estados_con_el_texto_de_hoy(self):
        self.assertEqual({estado.clave for estado in estados_descarga.ESTADOS},
                         {"en_cola", "descargando", "completado", "parcial",
                          "cancelado", "error"})
        for nombre in ("descargando", "completado", "cancelado", "error"):
            self.assertEqual(estados_descarga.texto_de(nombre), nombre)
        self.assertEqual(estados_descarga.texto_de("en_cola"), "en cola")
        self.assertEqual(estados_descarga.texto_de("parcial"), "con errores")
        self.assertEqual(descargas_listas._texto_estado("error", "sin espacio"),
                         "error: sin espacio")
        self.assertEqual(descargas_listas._texto_estado("parcial", "1 de 2 vídeos"),
                         "con errores: 1 de 2 vídeos")

    def test_celda_de_una_descarga_en_cola_dice_en_cola(self):
        self.assertEqual(descargas_listas._texto_estado("en_cola", ""), "en cola")


class TestTextoDeItem(unittest.TestCase):
    # Sin ventana: texto_de_item es puro, solo necesita el ítem.

    def _item(self, **cambios):
        item = descargas.ItemDescarga("id", "https://youtu.be/x", "video",
                                      nombre="video.mp4")
        for clave, valor in cambios.items():
            setattr(clave, valor) if False else setattr(item, clave, valor)
        return item

    def test_descargando_basico_dice_descargando(self):
        self.assertEqual(
            descargas_listas.texto_de_item(self._item(estado="descargando")),
            "descargando")

    def test_muestra_video_de_la_lista_velocidad_y_tiempo(self):
        item = self._item(estado="descargando", indice=2, total=4,
                          velocidad=2048, eta=125)
        self.assertEqual(
            descargas_listas.texto_de_item(item),
            "descargando, vídeo 2 de 4, 2 KB/s, quedan 2 minutos")

    def test_procesando_no_muestra_velocidad_ni_tiempo(self):
        item = self._item(estado="descargando", procesando=True,
                          velocidad=2048, eta=125)
        self.assertEqual(descargas_listas.texto_de_item(item), "procesando")

    def test_parcial_muestra_el_mensaje(self):
        item = self._item(estado="parcial", mensaje="1 de 2 vídeos")
        self.assertEqual(descargas_listas.texto_de_item(item),
                         "con errores: 1 de 2 vídeos")


class TestEliminarActiva(unittest.TestCase):
    # Sin ventana: AccionesDescarga.eliminar no toca wx en la rama activa.

    def test_eliminar_activa_no_quita_avisa_y_suena(self):
        gestor = descargas.GestorDescargas(
            {"formato": "mp4", "bitrate": 192, "carpeta": "/tmp"})
        with tempfile.TemporaryDirectory() as tmp:
            ruta = str(Path(tmp) / "historial.json")
            al_cambiar = mock.Mock()
            acciones = descargas_acciones.AccionesDescarga(
                gestor, ruta, lambda: None, al_cambiar)
            with mock.patch.object(descargas_acciones, "anunciar") as anunciar, \
                    mock.patch.object(descargas_acciones._snd, "reproducir") as sonido:
                for estado in ("descargando", "en_cola"):
                    fila = filas_descargas.Fila("k", estado, 0.0, "n", "",
                                                "https://youtu.be/x", "", "", "", None)
                    acciones.eliminar(fila)
            anunciar.assert_called_with("Cancela la descarga antes de eliminarla.")
            sonido.assert_called_with("error")
            al_cambiar.assert_not_called()


class _DobleControl:

    def __init__(self):
        self.etiquetas = []

    def SetLabel(self, texto):
        self.etiquetas.append(texto)


class _DobleSelector:

    def __init__(self):
        self.texto = _DobleControl()
        self.boton = _DobleControl()

    def GetTextCtrl(self):
        return self.texto

    def GetPickerCtrl(self):
        return self.boton


class TestNombrarSelectorCarpeta(unittest.TestCase):

    def test_nombra_campo_y_boton(self):
        selector = _DobleSelector()
        llamadas = []

        def nombrar(control, nombre):
            llamadas.append((control, nombre))

        with mock.patch.object(preferencias_comun, "nombre_accesible",
                               nombrar):
            preferencias_comun.nombrar_selector_carpeta(selector)

        self.assertEqual(
            llamadas[0], (selector.texto, "Carpeta de destino de las descargas"))
        self.assertEqual(selector.boton.etiquetas, ["Examinar…"])
        self.assertEqual(llamadas[1], (selector.boton, "Examinar…"))
        self.assertTrue(llamadas[1][1].startswith("Examinar"))
        self.assertNotEqual(llamadas[1][1], "Browse")

    def test_acepta_selector_sin_controles_internos(self):
        with mock.patch.object(preferencias_comun,
                               "nombre_accesible") as nombrar:
            preferencias_comun.nombrar_selector_carpeta(object())

        nombrar.assert_not_called()


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPaginaUnica(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        gui_descargas._registrados.clear()

    def tearDown(self):
        descargas.reiniciar_gestor()
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None

    def _sin_disco(self, entradas=None):
        return (mock.patch.object(descargas_listas.historial_descargas, "cargar",
                                  return_value=list(entradas or [])),
                mock.patch.object(descargas_listas.historial_descargas, "guardar"),
                mock.patch.object(descargas_acciones.historial_descargas, "guardar"),
                mock.patch.object(descargas_buscador.busquedas_recientes, "cargar",
                                  return_value=[]),
                mock.patch.object(descargas_buscador.busquedas_recientes, "guardar"))

    def _dialogo(self, entradas=None):
        parches = self._sin_disco(entradas)
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        dialogo = gui_descargas.GestorDescargasDialog(None)
        self.addCleanup(destruir, dialogo)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        return dialogo

    def _menu_de(self, pagina):
        menu = pagina._lista_acciones._construir_menu()
        self.addCleanup(menu.Destroy)
        return menu.GetMenuItems()

    def test_cerrar_va_abajo_a_la_derecha_con_24_de_lado_y_16_abajo(self):
        dialogo = self._dialogo()
        panel = dialogo.btn_cerrar.GetParent()
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        cliente = panel.GetClientSize()
        posicion = dialogo.btn_cerrar.GetPosition()
        tamano = dialogo.btn_cerrar.GetSize()
        self.assertEqual(
            cliente.GetWidth() - posicion.x - tamano.GetWidth(), 24)
        self.assertEqual(
            cliente.GetHeight() - posicion.y - tamano.GetHeight(),
            dialogo.FromDIP(formulario.MARGEN))

    def _rect_en_ventana(self, ventana, control):
        rect = rect_visible(control)
        padre = control.GetParent()
        punto = padre.ClientToScreen((rect.x, rect.y))
        origen = ventana.ClientToScreen((0, 0))
        return wx.Rect(punto.x - origen.x, punto.y - origen.y,
                       rect.width, rect.height)

    def test_p2_pestanas_contenido_y_pie_a_24(self):
        dialogo = self._dialogo()
        dialogo._temporizador.Stop()
        dialogo.ShowWithoutActivating()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.Yield()
        cliente = dialogo.GetClientSize()
        margen = dialogo.FromDIP(formulario.MARGEN)
        origen = dialogo.ClientToScreen((0, 0))
        for indice in range(dialogo.pestanas.GetPageCount()):
            dialogo.pestanas.SetSelection(indice)
            pagina = dialogo.pestanas.GetPage(indice)
            pagina.Layout()
            wx.Yield()
            with self.subTest(pagina=dialogo.pestanas.GetPageText(indice)):
                izquierda = pagina.GetScreenPosition().x - origen.x
                self.assertEqual(izquierda, margen)
                self.assertEqual(
                    cliente.width - izquierda - pagina.GetSize().width,
                    margen)
                controles = [
                    hijo for hijo in pagina.GetChildren()
                    if isinstance(hijo, (wx.StaticText, wx.Button,
                                         wx.ListCtrl, wx.Choice,
                                         wx.ComboBox, wx.CheckBox))
                    and hijo.IsShownOnScreen()]
                self.assertTrue(controles)
                rects = [self._rect_en_ventana(dialogo, control)
                         for control in controles]
                self.assertEqual(min(rect.x for rect in rects), margen)
                self.assertEqual(
                    cliente.width - max(rect.x + rect.width
                                        for rect in rects), margen)
        cerrar = self._rect_en_ventana(dialogo, dialogo.btn_cerrar)
        self.assertEqual(cliente.width - (cerrar.x + cerrar.width), margen)
        self.assertEqual(
            cliente.height - (cerrar.y + cerrar.height), margen)

    def test_p4_cerrar_queda_a_12_de_lo_que_tiene_arriba(self):
        dialogo = self._dialogo()
        panel = dialogo.btn_cerrar.GetParent()
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        caja = panel.GetSizer()
        arriba = caja.GetItem(2)
        hueco = (dialogo.btn_cerrar.GetPosition().y -
                 (arriba.GetPosition().y + arriba.GetSize().height))
        self.assertEqual(hueco, 12)

    def _zona_celda(self, lista, indice, columna):
        rect = lista.GetItemRect(indice)
        x0 = sum(lista.GetColumnWidth(c) for c in range(columna))
        return (x0, rect.y, x0 + lista.GetColumnWidth(columna),
                rect.y + rect.height)

    def test_p3_el_estado_con_error_va_en_rojo_solo_en_su_celda(self):
        entradas = [
            {"id": "hecha", "nombre": "Hecha.mp4",
             "fecha": "2026-12-20T18:00:00", "estado": "completado",
             "mensaje": "error de prueba"},
            {"id": "mala", "nombre": "Mala.mp4",
             "fecha": "2026-12-19T16:30:00", "estado": "error",
             "mensaje": ""}]
        dialogo = self._dialogo(entradas)
        dialogo._temporizador.Stop()
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        pagina = dialogo.pagina_descargas
        lista = pagina.lista
        for i in range(lista.GetItemCount()):
            lista.Select(i, False)
        for elegida in (None, "mala"):
            if elegida is not None:
                indice = next(i for i, fila in enumerate(pagina._filas)
                              if fila.clave == elegida)
                lista.SetItemState(
                    indice, wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED,
                    wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED)
            imagen = _capturar(lista)
            for i, fila in enumerate(pagina._filas):
                zona = self._zona_celda(lista, i, 1)
                self.assertEqual(
                    _tiene_color(imagen, _tema._T.red, 30, zona),
                    fila.estado == "error", (fila.estado, i, elegida))
                for columna in (0, 2, 3):
                    self.assertFalse(_tiene_color(
                        imagen, _tema._T.red, 30,
                        self._zona_celda(lista, i, columna)))

    def test_p6_alto_contraste_no_pinta_ni_cambia_los_colores(self):
        with mock.patch.object(_tema, "ALTO_CONTRASTE", True):
            dialogo = self._dialogo([
                {"id": "mala", "nombre": "Mala.mp4",
                 "fecha": "2026-12-19T16:30:00", "estado": "error"}])
        lista = dialogo.pagina_descargas.lista
        antes = (lista.GetBackgroundColour(), lista.GetForegroundColour())
        with mock.patch.object(_tema, "ALTO_CONTRASTE", True):
            paleta.pintar_ventana(dialogo)
        self.assertEqual(
            (lista.GetBackgroundColour(), lista.GetForegroundColour()), antes)
        self.assertFalse(hasattr(lista, "_pintar_skin"))

    def test_p4_se_puede_agrandar_y_no_bajar_del_tamano_de_apertura(self):
        dialogo = self._dialogo()
        estilo = dialogo.GetWindowStyleFlag()
        self.assertTrue(estilo & wx.RESIZE_BORDER)
        self.assertTrue(estilo & wx.MAXIMIZE_BOX)
        area = wx.Display().GetClientArea()
        minimo = dialogo.GetMinSize()
        self.assertGreaterEqual(minimo.width, min(940, area.width))
        self.assertGreaterEqual(minimo.height, min(700, area.height))
        dialogo.Show()
        wx.Yield()
        lista = dialogo.pagina_descargas.lista
        alto = lista.GetSize().height
        ancho = min(area.width, dialogo.GetSize().width + 120)
        alto_nuevo = min(area.height, dialogo.GetSize().height + 120)
        hay_lugar = alto_nuevo > dialogo.GetSize().height
        dialogo.SetSize((ancho, alto_nuevo))
        wx.Yield()
        # En una pantalla de 768 la ventana se abre ocupando todo el alto.
        if hay_lugar:
            self.assertGreater(lista.GetSize().height, alto)
        dialogo.Hide()

    def test_dos_pestanas_buscador_y_descargas_con_columnas(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.pestanas.GetPageCount(), 2)
        self.assertEqual(dialogo.pestanas.GetPageText(0), "Buscar en YouTube")
        self.assertEqual(dialogo.pestanas.GetPageText(1), "Descargas")
        pagina = dialogo.pagina_descargas
        self.assertIsInstance(pagina, descargas_listas.PaginaDescargas)
        self.assertEqual(pagina.lista.GetName(), "Lista de descargas")
        self.assertEqual(
            [pagina.lista.GetColumn(i).GetText()
             for i in range(pagina.lista.GetColumnCount())],
            ["Progreso", "Estado", "Nombre", "Fecha"])
        self.assertEqual(dialogo.pestanas.GetName(), "PestanasDescargas")

    def test_p1_p4_formato_y_calidad_van_en_la_busqueda_debajo_de_detalles(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        panel = dialogo.btn_cerrar.GetParent()
        self.assertEqual(
            [(type(hijo).__name__,
              hijo.GetLabel() if isinstance(hijo, wx.StaticText)
              else hijo.GetName())
             for hijo in panel.GetChildren()],
            [("BandaDescargas", "BandaDescargas"),
             ("Notebook", "PestanasDescargas"),
             ("Button", "CerrarGestorDescargas")])
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        wx.SafeYield()
        selector = pagina.selector_formato
        etiqueta_formato = next(
            hijo for hijo in pagina.GetChildren()
            if hijo.GetName() == "EtiquetaFormato")
        etiqueta_calidad = next(
            hijo for hijo in pagina.GetChildren()
            if hijo.GetName() == "EtiquetaCalidad")
        formato = rect_visible(selector.cho_formato)
        self.assertEqual(
            formato.x - (etiqueta_formato.GetPosition().x
                         + etiqueta_formato.GetSize().width),
            formulario.ETIQUETA_A_CONTROL)
        self.assertEqual(
            etiqueta_calidad.GetPosition().x - (formato.x + formato.width),
            formulario.ENTRE_PARES_EN_RENGLON)
        calidad = rect_visible(selector.cho_calidad)
        self.assertEqual(
            calidad.x - (etiqueta_calidad.GetPosition().x
                         + etiqueta_calidad.GetSize().width),
            formulario.ETIQUETA_A_CONTROL)
        descargar = rect_visible(pagina.btn_descargar)
        self.assertGreaterEqual(descargar.x, calidad.x + calidad.width)
        detalles = rect_visible(pagina.txt_detalles)
        self.assertGreater(formato.y, detalles.y + detalles.height)
        mas = rect_visible(pagina.btn_mas)
        self.assertLessEqual(mas.y + mas.height, formato.y)

    def test_p2_mostrar_en_descargas_usa_el_renglon_comun_y_su_orden(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.pestanas.SetSelection(1)
        self._acomodar(dialogo)
        wx.SafeYield()
        pagina = dialogo.pagina_descargas
        self.assertEqual(
            [(type(hijo).__name__,
              hijo.GetLabel() if isinstance(hijo, wx.StaticText)
              else hijo.GetName())
             for hijo in pagina.GetChildren()],
            [("StaticText", "&Mostrar:"),
             ("Choice", "Mostrar"),
             ("ListCtrl", "Lista de descargas"),
             ("Button", "CancelarDescarga"),
             ("Button", "VaciarLista")])
        rotulo = next(
            hijo for hijo in pagina.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "&Mostrar:")
        elegir = rect_visible(pagina.cho_mostrar)
        self.assertEqual(
            elegir.x - (rotulo.GetPosition().x
                        + rotulo.GetSize().width),
            formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
        self.assertEqual(elegir.width, pagina.FromDIP(220))
        self.assertLess(elegir.x + elegir.width,
                        pagina.GetClientSize().width)

    def test_la_lista_de_descargas_anota_el_nombre_para_msaa(self):
        with mock.patch.object(nombre_msaa, "poner",
                               return_value=False) as poner:
            dialogo = self._dialogo()
            poner.assert_any_call(dialogo.pagina_descargas.lista.GetHandle(),
                                  "Lista de descargas")

    def test_construir_la_pagina_arranca_la_vigilancia_del_progreso(self):
        with mock.patch.object(descargas_listas.aviso_progreso,
                               "vigilar") as vigilar:
            self._dialogo()
        vigilar.assert_called_once_with()

    def test_filtro_muestra_cantidades_y_filtra_lista(self):
        dialogo = self._dialogo([
            {"id": "vieja", "nombre": "vieja.mp4", "fecha": "2026-10-29T08:00:00",
             "estado": "completado", "url": "https://youtu.be/viejax",
             "carpeta": "", "ruta": ""},
            {"id": "mala", "nombre": "mala.mp4", "fecha": "2026-10-30T08:00:00",
             "estado": "error", "url": "https://youtu.be/malax",
             "carpeta": "", "ruta": ""}])
        pagina = dialogo.pagina_descargas
        item = descargas.ItemDescarga("cola1", "https://youtu.be/cola1", "video",
                                      nombre="cola1.mp4")
        item.estado = "en_cola"
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        pagina.refrescar()
        textos = [pagina.cho_mostrar.GetString(i)
                  for i in range(pagina.cho_mostrar.GetCount())]
        self.assertIn("Todas (3)", textos[0])
        pagina.cho_mostrar.SetSelection(2)
        pagina._on_filtro(None)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertEqual(pagina.lista.GetItemText(0, 2), "cola1.mp4")

    def test_menu_con_todas_las_acciones_en_orden_y_sin_elemento(self):
        dialogo = self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4", "fecha": "2026-10-30T08:33:00",
             "estado": "completado", "url": "https://youtu.be/hecha",
             "carpeta": "C:/D", "ruta": "C:/D/hecha.mp4"}])
        pagina = dialogo.pagina_descargas
        pagina.refrescar()
        pagina.lista.Select(pagina.lista.GetFirstSelected(), False)
        items = self._menu_de(pagina)
        self.assertEqual(
            [item.GetItemLabel() for item in items],
            ["Cancelar &todas", "Eliminar c&ompletadas"])
        self.assertEqual([item.IsEnabled() for item in items], [True, True])

    def test_menu_de_una_descarga_en_curso_oculta_lo_que_no_aplica(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        item = descargas.ItemDescarga("activa", "https://youtu.be/activa",
                                      "video", nombre="activa.mp4")
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        pagina.refrescar()
        pagina.lista.Select(0)
        etiquetas = [item.GetItemLabel().replace("&", "")
                     for item in self._menu_de(pagina)]
        self.assertNotIn("Abrir archivo (la descarga está en curso)\tEnter",
                         etiquetas)
        self.assertNotIn("Abrir carpeta (la descarga está en curso)",
                         etiquetas)
        self.assertIn("Cancelar descarga", etiquetas)
        self.assertIn("Copiar enlace", etiquetas)

    def test_menu_de_una_completada_oculta_reintentar_con_su_motivo(self):
        dialogo = self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4", "fecha": "2026-10-30T08:33:00",
             "estado": "completado", "url": "https://youtu.be/hecha",
             "carpeta": "C:/D", "ruta": "C:/D/hecha.mp4"}])
        pagina = dialogo.pagina_descargas
        pagina.refrescar()
        pagina.lista.Select(0)
        etiquetas = [item.GetItemLabel().replace("&", "")
                     for item in self._menu_de(pagina)]
        self.assertNotIn("Reintentar (la descarga ya está completada)",
                         etiquetas)
        self.assertIn("Abrir archivo\tEnter", etiquetas)
        self.assertIn("Volver a descargar", etiquetas)
        self.assertIn("Cancelar todas", etiquetas)
        self.assertIn("Eliminar completadas", etiquetas)

    def test_menu_dispara_cada_comando(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        item = descargas.ItemDescarga("activa", "https://youtu.be/activa", "video",
                                      nombre="activa.mp4")
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        dialogo._gestor._eventos[item.id] = __import__("threading").Event()
        pagina.refrescar()
        pagina.lista.Select(0)
        nombres = ("abrir_archivo", "abrir_carpeta", "cancelar", "reintentar",
                   "volver_a_descargar", "copiar", "eliminar",
                   "cancelar_todas", "eliminar_completadas")
        for estado, esperados in (("descargando", {"cancelar", "copiar",
                                                   "cancelar_todas", "eliminar_completadas"}),
                                  ("completado", {"abrir_archivo", "abrir_carpeta",
                                                  "volver_a_descargar", "copiar", "eliminar",
                                                  "cancelar_todas", "eliminar_completadas"})):
            with self.subTest(estado=estado):
                if estado == "completado":
                    pagina.lista.Select(pagina.lista.GetFirstSelected(), False)
                    dialogo._gestor._items.pop("activa", None)
                    try:
                        dialogo._gestor._orden.remove("activa")
                    except ValueError:
                        pass
                    dialogo._gestor._eventos.pop("activa", None)
                    entrada = {"id": "hecha", "nombre": "hecha.mp4",
                               "fecha": "2026-10-30T08:33:00", "estado": "completado",
                               "url": "https://youtu.be/hecha",
                               "carpeta": "C:/D", "ruta": "C:/D/hecha.mp4"}
                    with mock.patch.object(descargas_listas.historial_descargas, "cargar",
                                           return_value=[entrada]):
                        pagina._historial = [entrada]
                        pagina.refrescar()
                    pagina.lista.Select(0)
                else:
                    item.estado = estado
                    pagina.refrescar()
                    pagina.lista.Select(0)
                espias = {n: mock.Mock() for n in nombres}
                with mock.patch.multiple(
                        pagina._acciones,
                        **{n: espias[n] for n in nombres}), \
                        mock.patch.object(lista_acciones, "anunciar"):
                    menu = pagina._lista_acciones._construir_menu()
                    for it in menu.GetMenuItems():
                        if it.GetKind() != wx.ITEM_NORMAL:
                            continue
                        menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId,
                                                          it.GetId()))
                    menu.Destroy()
                for nombre in nombres:
                    with self.subTest(estado=estado, comando=nombre):
                        if nombre in esperados:
                            self.assertTrue(espias[nombre].called, nombre)
                        else:
                            self.assertFalse(espias[nombre].called, nombre)

    def _tecla(self, pagina, tipo, codigo):
        evento = wx.KeyEvent(tipo)
        evento.KeyCode = codigo
        pagina.lista.GetEventHandler().ProcessEvent(evento)

    def test_intro_abre_y_supr_elimina(self):
        dialogo = self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4", "fecha": "2026-10-30T08:33:00",
             "estado": "completado", "url": "https://youtu.be/hecha",
             "carpeta": "C:/D", "ruta": "C:/D/hecha.mp4"}])
        pagina = dialogo.pagina_descargas
        pagina.refrescar()
        pagina.lista.Select(0)
        with mock.patch.object(pagina._acciones, "abrir_archivo") as abrir:
            self._tecla(pagina, wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
            abrir.assert_called_once()
        with mock.patch.object(pagina._acciones, "eliminar") as eliminar:
            self._tecla(pagina, wx.wxEVT_KEY_DOWN, wx.WXK_DELETE)
            eliminar.assert_called_once()

    def test_intro_sobre_una_descarga_en_curso_dice_el_motivo(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        item = descargas.ItemDescarga("activa", "https://youtu.be/activa",
                                      "video", nombre="activa.mp4")
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        pagina.refrescar()
        pagina.lista.Select(0)
        with mock.patch.object(lista_acciones, "anunciar") as anunciar, \
                mock.patch.object(pagina._acciones, "abrir_archivo") as abrir:
            self._tecla(pagina, wx.wxEVT_CHAR_HOOK, wx.WXK_RETURN)
        anunciar.assert_called_once_with("La descarga está en curso.")
        abrir.assert_not_called()

    def test_tres_refrescos_de_progreso_no_mueven_el_foco(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        item = descargas.ItemDescarga("activa", "https://youtu.be/activa",
                                      "video", nombre="activa.mp4")
        item.estado = "descargando"
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        pagina.refrescar()
        pagina.lista.Select(0)
        with mock.patch.object(pagina.lista, "Select") as seleccionar, \
                mock.patch.object(pagina.lista, "Focus") as enfocar:
            for progreso in (10.0, 20.0, 30.0):
                item.progreso = progreso
                pagina.refrescar()
        seleccionar.assert_not_called()
        enfocar.assert_not_called()
        self.assertEqual(pagina.lista.GetFirstSelected(), 0)
        self.assertEqual(pagina._fila_elegida().clave, "activa")

    def test_quitar_la_fila_de_arriba_deja_la_misma_descarga_y_su_imagen(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        arriba = descargas.ItemDescarga("arriba", "https://youtu.be/arriba",
                                        "video", nombre="arriba.mp4")
        arriba.estado = "descargando"
        arriba.progreso = 10.0
        abajo = descargas.ItemDescarga("abajo", "https://youtu.be/abajo",
                                       "video", nombre="abajo.mp4")
        abajo.estado = "descargando"
        abajo.progreso = 90.0
        for item in (arriba, abajo):
            dialogo._gestor._items[item.id] = item
            dialogo._gestor._orden.append(item.id)
        pagina.refrescar()
        pagina.lista.Select(1)
        imagen = barra_progreso.tramo("descargando", 90.0)
        self.assertEqual(pagina._fila_elegida().clave, "abajo")
        self.assertEqual(pagina.lista.GetItem(1).GetImage(), imagen)
        dialogo._gestor._items.pop("arriba")
        dialogo._gestor._orden.remove("arriba")
        pagina.refrescar()
        self.assertEqual(pagina.lista.GetFirstSelected(), 0)
        self.assertEqual(pagina._fila_elegida().clave, "abajo")
        self.assertEqual(pagina.lista.GetItem(0).GetImage(), imagen)

    def test_sin_descargas_en_la_vista_muestra_una_sola_linea(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        pagina.cho_mostrar.SetSelection(3)
        pagina._on_filtro(None)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertEqual(pagina.lista.GetItemText(0, 0),
                         "No hay descargas. Aquí aparecen las descargas en "
                         "curso y las terminadas. Usa Buscar para descargar "
                         "vídeos o cambia el filtro Mostrar.")
        self.assertEqual(
            [pagina.lista.GetItemText(0, columna) for columna in range(1, 4)],
            ["", "", ""])
        self.assertIsNone(pagina._fila_elegida())

    def test_reintentar_deja_solo_la_nueva(self):
        import threading as _hilos
        entrada = {"id": "mala", "nombre": "mala.mp4", "fecha": "2026-10-30T08:33:00",
                   "estado": "error", "url": "https://youtu.be/mala",
                   "carpeta": "C:/D", "ruta": ""}
        disco = [dict(entrada)]
        with mock.patch("guyrapu.downloads.historial_descargas.cargar",
                        side_effect=lambda _ruta: list(disco)), \
                mock.patch("guyrapu.downloads.historial_descargas.guardar",
                           side_effect=lambda _ruta, entradas: disco.__setitem__(
                               slice(None), list(entradas))):
            dialogo = gui_descargas.GestorDescargasDialog(None)
            self.addCleanup(destruir, dialogo)
            self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
            self.addCleanup(descargas.reiniciar_gestor)
            pagina = dialogo.pagina_descargas
            item = descargas.ItemDescarga("mala", "https://youtu.be/mala", "video",
                                          nombre="mala.mp4")
            item.estado = "error"
            dialogo._gestor._items[item.id] = item
            dialogo._gestor._orden.append(item.id)
            dialogo._gestor._eventos[item.id] = _hilos.Event()
            pagina._historial = list(disco)
            pagina.refrescar()
            self.assertEqual([f.clave for f in pagina._filas], ["mala"])
            pagina.lista.Select(0)
            with mock.patch.object(pagina._acciones, "_preparar_opciones",
                                   lambda: None), \
                    mock.patch.object(dialogo._gestor, "encolar") as encolar, \
                    mock.patch.object(descargas_acciones, "anunciar"):
                pagina.reintentar()
                encolar.assert_called_once()
            self.assertNotIn("mala", [f.clave for f in pagina._filas])

    def test_archivo_faltante_avisa_y_sigue(self):
        dialogo = self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4", "fecha": "2026-10-30T08:33:00",
             "estado": "completado", "url": "https://youtu.be/hecha",
             "carpeta": "C:/D", "ruta": "C:/D/falta.mp4"}])
        pagina = dialogo.pagina_descargas
        pagina.refrescar()
        pagina.lista.Select(0)
        with mock.patch.object(descargas_acciones, "anunciar") as anunciar, \
                mock.patch.object(descargas_acciones._snd, "reproducir") as sonido, \
                mock.patch.object(descargas_acciones.os.path, "exists",
                                   return_value=False):
            pagina.abrir_archivo()
        anunciar.assert_called_once_with("El archivo ya no está disponible.")
        sonido.assert_called_once_with("error")
        self.assertEqual(pagina.lista.GetItemCount(), 1)

    def test_errores_van_sin_modal(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        with mock.patch.object(descargas_buscador, "anunciar") as anunciar, \
                mock.patch.object(buscador_tandas._snd, "reproducir") as sonido:
            pagina.campo.SetValue("")
            pagina._on_buscar(None)
        anunciar.assert_called_once_with("Escribe una búsqueda o un enlace.")
        sonido.assert_called_once_with("error")
        with mock.patch.object(descargas_acciones, "anunciar") as anunciar2, \
                mock.patch.object(descargas_acciones._snd, "reproducir") as sonido2:
            dialogo.pagina_descargas._on_cancelar(None)
        anunciar2.assert_called_once_with("Selecciona una descarga.")
        sonido2.assert_called_once_with("error")

    def test_doble_refresco_conserva_seleccion_sin_reescribir(self):
        dialogo = self._dialogo([
            {"id": "a", "nombre": "a.mp4", "fecha": "2026-10-30T08:00:00",
             "estado": "completado", "url": "https://youtu.be/a",
             "carpeta": "", "ruta": ""},
            {"id": "b", "nombre": "b.mp4", "fecha": "2026-10-29T08:00:00",
             "estado": "completado", "url": "https://youtu.be/b",
             "carpeta": "", "ruta": ""}])
        pagina = dialogo.pagina_descargas
        pagina.refrescar()
        pagina.lista.Select(1)
        with mock.patch.object(pagina.lista, "SetItem",
                               wraps=pagina.lista.SetItem) as escribir, \
                mock.patch.object(pagina.lista, "Select") as seleccionar, \
                mock.patch.object(pagina.lista, "Focus") as enfocar, \
                mock.patch.object(descargas_listas.historial_descargas,
                                   "cargar") as cargar:
            pagina.refrescar()
            pagina.refrescar()
            escribir.assert_not_called()
            seleccionar.assert_not_called()
            enfocar.assert_not_called()
            cargar.assert_not_called()
        self.assertEqual(pagina.lista.GetFirstSelected(), 1)
        self.assertEqual(pagina._fila_elegida().clave, "b")

    def test_vaciar_sin_terminadas_avisa_sin_preguntar(self):
        dialogo = self._dialogo([])
        pagina = dialogo.pagina_descargas
        with mock.patch.object(descargas_acciones, "anunciar") as anunciar, \
                mock.patch.object(descargas_acciones._snd, "reproducir") as sonido, \
                mock.patch.object(descargas_acciones.confirmar, "preguntar",
                                   side_effect=AssertionError("modal")):
            pagina._on_vaciar(None)
        anunciar.assert_called_once_with("No hay descargas terminadas")
        sonido.assert_called_once_with("error")

    def test_fila_quitada_deja_foco_en_su_lugar(self):
        dialogo = self._dialogo([
            {"id": "a", "nombre": "a.mp4", "fecha": "2026-10-30T08:00:00",
             "estado": "completado", "url": "https://youtu.be/a",
             "carpeta": "", "ruta": ""},
            {"id": "b", "nombre": "b.mp4", "fecha": "2026-10-29T08:00:00",
             "estado": "completado", "url": "https://youtu.be/b",
             "carpeta": "", "ruta": ""}])
        pagina = dialogo.pagina_descargas
        pagina.refrescar()
        pagina.lista.Select(0)
        pagina._historial = [e for e in pagina._historial if e.get("id") != "a"]
        pagina.refrescar()
        self.assertEqual(pagina.lista.GetFirstSelected(), 0)
        self.assertEqual(pagina.lista.GetFocusedItem(), 0)
        self.assertEqual(pagina._fila_elegida().clave, "b")

    def test_cancelar_un_item_terminado_no_cancela_y_avisa(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        with mock.patch.object(descargas_acciones, "anunciar") as anunciar, \
                mock.patch.object(descargas_acciones._snd, "reproducir") as sonido:
            item = descargas.ItemDescarga(
                "item", "https://youtu.be/abc", "video", nombre="video.mp4")
            dialogo._gestor._items[item.id] = item
            dialogo._gestor._orden.append(item.id)
            pagina.refrescar()
            pagina.lista.Select(0)
            for final in estados_descarga.FINALES:
                with self.subTest(estado=final):
                    item.estado = final
                    pagina.refrescar()
                    pagina.lista.Select(0)
                    anunciar.reset_mock()
                    sonido.reset_mock()
                    with mock.patch.object(dialogo._gestor, "cancelar") as cancelar:
                        pagina._on_cancelar(None)
                    cancelar.assert_not_called()
                    anunciar.assert_called_once_with("La descarga ya terminó")
                    sonido.assert_called_once_with("error")

    def test_fin_avisado_despues_de_cerrar_el_dialogo(self):
        inicio = threading.Event()
        terminar = threading.Event()
        completada = threading.Event()

        def descarga_simulada(_url, _opciones, _progreso, estado, _cancelar,
                              _detalle=None):
            inicio.set()
            terminar.wait(1)
            estado("completado", "")
            completada.set()

        cargar = mock.patch.object(descargas_listas.historial_descargas, "cargar",
                                   return_value=[])
        guardar = mock.patch.object(descargas_listas.historial_descargas, "guardar")
        guardar_acc = mock.patch.object(descargas_acciones.historial_descargas, "guardar")
        opciones = {
            "formato": "mp4", "bitrate": 192, "resolucion": 0,
            "carpeta": "C:/Descargas", "enumerar": False,
            "simultaneas": 2, "limite": 0, "carpeta_lista": False,
            "preguntar_al_terminar": True, "anunciar_progreso": False,
            "plantilla": "titulo_id", "canal_ytdlp": "estable",
        }
        with cargar, guardar, guardar_acc as guardar_mock, \
                mock.patch.object(gui_descargas.cfg,
                                  "obtener_opciones_descarga",
                                  return_value=dict(opciones)), \
                mock.patch.object(descargas_acciones.wx,
                                  "CallLater") as programar, \
                mock.patch.object(descargas, "analizar_url", return_value={}), \
                mock.patch.object(descargas, "descargar", descarga_simulada), \
                mock.patch.object(gui_descargas, "anunciar") as anunciar, \
                mock.patch.object(gui_descargas._snd, "reproducir") as sonido:
            dialogo = gui_descargas.GestorDescargasDialog(None)
            dialogo._gestor.encolar("https://youtu.be/video", lambda *_: None,
                                    lambda *_: None)
            self.assertTrue(inicio.wait(1))
            destruir(dialogo)
            gui_descargas._dialogo_activo = None
            terminar.set()
            self.assertTrue(completada.wait(1))
            wx.Yield()

        programar.assert_called_once()
        self.assertEqual(programar.call_args.args[:2],
                         (2000, descargas_acciones._preguntar_carpeta))
        anunciar.assert_called_once_with("Descarga completada")
        sonido.assert_called_once_with("descarga_completada")
        guardar_mock.assert_called_once()
        entradas = guardar_mock.call_args.args[1]
        self.assertEqual(entradas[0]["estado"], "completado")

    def test_avisar_fin_descarga_pasa_por_el_hilo_de_la_gui(self):
        with mock.patch.object(gui_descargas.wx, "CallAfter") as call_after, \
                mock.patch.object(gui_descargas, "anunciar") as anunciar:
            gui_descargas._avisar_fin_descarga("completado", "", "v.mp4", None)
        call_after.assert_called_once_with(
            gui_descargas._fin_descarga_en_gui, "completado", "", "v.mp4", None)
        anunciar.assert_not_called()

    def test_terminar_descarga_guarda_id_y_enlace_completo(self):
        dialogo = self._dialogo()
        with mock.patch.object(gui_descargas, "anunciar"), \
                mock.patch.object(gui_descargas._snd, "reproducir"):
            item = descargas.ItemDescarga(
                "item", "https://www.youtube.com/watch?v=abc&token=secreto",
                "video", nombre="video.mp4", carpeta="C:/Descargas")
            item.rutas = ["C:/Descargas/video.mp4"]
            with mock.patch.object(gui_descargas.historial_descargas,
                                    "guardar") as guardar:
                gui_descargas._fin_descarga_en_gui("completado", "", item.nombre, item)
            entradas = guardar.call_args.args[1]
            self.assertEqual(entradas[0]["id"], "item")
            self.assertEqual(entradas[0]["url"],
                             "https://www.youtube.com/watch?v=abc&token=secreto")

    def test_agregar_urls_encola_y_avisa(self):
        dialogo = self._dialogo()
        with mock.patch.object(gui_descargas.cfg, "guardar_opciones_descarga"), \
                mock.patch.object(dialogo._gestor, "encolar") as encolar, \
                mock.patch.object(buscador_acciones, "avisar") as avisar:
            agregados = dialogo.agregar_urls(["https://youtu.be/abc"])
        encolar.assert_called_once()
        self.assertEqual(encolar.call_args.args[0], "https://youtu.be/abc")
        self.assertEqual(agregados, 1)
        avisar.assert_called_once_with("Descargando", "descarga_encolada")

    def test_agregar_urls_sin_turno_anuncia_en_cola(self):
        from guyrapu.downloads.opciones_formato import SIMULTANEAS_DEFECTO
        dialogo = self._dialogo()
        dialogo._gestor._corriendo = dialogo._gestor._opciones.get(
            "simultaneas", SIMULTANEAS_DEFECTO)
        with mock.patch.object(gui_descargas.cfg, "guardar_opciones_descarga"), \
                mock.patch.object(dialogo._gestor, "encolar"), \
                mock.patch.object(buscador_acciones, "avisar") as avisar:
            agregados = dialogo.agregar_urls(
                ["https://youtu.be/abc"], titulo="Mi vídeo")
        self.assertEqual(agregados, 1)
        avisar.assert_called_once_with("En cola: Mi vídeo", "descarga_encolada")

    def test_cambiar_formato_llena_calidad(self):
        dialogo = self._dialogo()
        selector = dialogo.pagina_buscador.selector_formato
        selector.cho_formato.SetSelection(7)
        selector._on_formato()
        self.assertTrue(selector.cho_calidad.IsEnabled())
        self.assertEqual(
            [selector.cho_calidad.GetString(i)
             for i in range(selector.cho_calidad.GetCount())],
            ["Este formato no tiene calidad para elegir"])
        self.assertEqual(selector.cho_calidad.GetSelection(), 0)
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        self.assertTrue(selector.cho_calidad.IsEnabled())
        self.assertEqual(
            [selector.cho_calidad.GetString(i)
             for i in range(selector.cho_calidad.GetCount())],
            ["128 kbps", "192 kbps", "256 kbps", "320 kbps"])
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        self.assertTrue(selector.cho_calidad.IsEnabled())
        self.assertEqual(
            [selector.cho_calidad.GetString(i)
             for i in range(selector.cho_calidad.GetCount())],
            ["Máxima", "2160p", "1440p", "1080p", "720p", "480p", "360p"])

    def test_volver_a_video_recupera_resolucion(self):
        dialogo = self._dialogo()
        selector = dialogo.pagina_buscador.selector_formato
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        selector.cho_calidad.SetSelection(4)
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        selector.cho_calidad.SetSelection(2)
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        self.assertEqual(selector.cho_calidad.GetStringSelection(), "720p")
        op = dialogo._opciones_actuales()
        self.assertEqual(
            (op["formato"], op["resolucion"], op["bitrate"]),
            ("mp4", 720, 256))
        for clave in ("formato", "bitrate", "resolucion", "carpeta",
                      "enumerar"):
            self.assertIn(clave, op)

    def test_flac_no_pisa_la_calidad_recordada(self):
        dialogo = self._dialogo()
        selector = dialogo.pagina_buscador.selector_formato
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        selector.cho_calidad.SetSelection(4)
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        selector.cho_calidad.SetSelection(3)
        selector.cho_formato.SetSelection(7)
        selector._on_formato()
        with mock.patch.object(gui_descargas.cfg, "guardar_opciones_descarga"):
            dialogo._preparar_opciones()
        op = dialogo._gestor._opciones
        self.assertEqual((op["formato"], op["resolucion"], op["bitrate"]),
                         ("flac", 720, 320))
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        self.assertEqual(selector.cho_calidad.GetStringSelection(), "720p")
        selector.cho_formato.SetSelection(7)
        selector._on_formato()
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        self.assertEqual(selector.cho_calidad.GetStringSelection(), "320 kbps")

    def test_sin_carpeta_ni_enumerar(self):
        dialogo = self._dialogo()
        self.assertFalse(hasattr(dialogo, "dir_carpeta"))
        self.assertFalse(hasattr(dialogo, "chk_enumerar"))

    def test_opciones_actuales_toma_la_carpeta_guardada(self):
        dialogo = self._dialogo()
        guardadas = {"formato": "mp3", "bitrate": 192, "resolucion": 0,
                     "carpeta": "/guardada", "enumerar": True,
                     "simultaneas": 5, "limite": 3, "carpeta_lista": True,
                     "plantilla": "titulo"}
        with mock.patch.object(gui_descargas.cfg, "obtener_opciones_descarga",
                               return_value=dict(guardadas)):
            selector = dialogo.pagina_buscador.selector_formato
            selector.cho_formato.SetSelection(4)
            selector._on_formato()
            op = dialogo._opciones_actuales()
        self.assertEqual(op["carpeta"], "/guardada")
        self.assertTrue(op["enumerar"])
        self.assertEqual(op["simultaneas"], 5)
        self.assertEqual(op["formato"], "mp3")

    def test_cambiar_de_pestana_anuncia_su_nombre(self):
        dialogo = self._dialogo()
        with mock.patch.object(accesibilidad, "anunciar") as anunciar:
            dialogo.pestanas.AdvanceSelection()
            anunciar.assert_called_once_with("Descargas", a_la_vista=False)
            anunciar.reset_mock()
            dialogo.pestanas.AdvanceSelection()
            anunciar.assert_called_once_with("Buscar en YouTube",
                                             a_la_vista=False)

    def test_abrir_no_anuncia_ninguna_pestana(self):
        with mock.patch.object(gui_descargas, "anunciar") as anunciar:
            self._dialogo()
        anunciar.assert_not_called()

    def _acomodar(self, dialogo):
        panel = dialogo.btn_cerrar.GetParent()
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        dialogo.pagina_buscador.Layout()
        dialogo.pagina_descargas.Layout()

    def _suma_anchos(self, lista):
        return sum(lista.GetColumnWidth(i)
                   for i in range(lista.GetColumnCount()))

    def test_p1_columnas_llenan_el_ancho_en_las_dos_listas_y_al_redimensionar(self):
        dialogo = self._dialogo()
        for indice, pagina in ((0, dialogo.pagina_buscador),
                               (1, dialogo.pagina_descargas)):
            with self.subTest(pestana=indice):
                dialogo.pestanas.SetSelection(indice)
                self._acomodar(dialogo)
                lista = pagina.lista
                self.assertEqual(self._suma_anchos(lista),
                                 lista.GetClientSize().width)
        dialogo.SetSize((720, 620))
        for indice, pagina in ((0, dialogo.pagina_buscador),
                               (1, dialogo.pagina_descargas)):
            with self.subTest(pestana=indice, angosto=True):
                dialogo.pestanas.SetSelection(indice)
                self._acomodar(dialogo)
                lista = pagina.lista
                self.assertEqual(self._suma_anchos(lista),
                                 lista.GetClientSize().width)

    def test_p1_columnas_siguen_llenando_cuando_aparece_la_barra_vertical(self):
        dialogo = self._dialogo([])
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.pestanas.SetSelection(1)
        self._acomodar(dialogo)
        wx.SafeYield()
        lista = dialogo.pagina_descargas.lista
        ancho_sin_barra = lista.GetClientSize().width
        self.assertEqual(self._suma_anchos(lista), ancho_sin_barra)
        dialogo.pagina_descargas._historial = [
            {"id": f"hecha-{i}", "nombre": f"video-{i}.mp4",
             "fecha": "2026-10-30T08:33:00", "estado": "completado",
             "url": f"https://youtu.be/{i}", "carpeta": "C:/D",
             "ruta": f"C:/D/video-{i}.mp4"}
            for i in range(60)]
        dialogo.pagina_descargas.refrescar()
        wx.SafeYield()
        ancho_con_barra = lista.GetClientSize().width
        self.assertLess(ancho_con_barra, ancho_sin_barra)
        self.assertEqual(self._suma_anchos(lista), ancho_con_barra)

    def test_el_estado_de_una_descarga_en_curso_se_ve_entero(self):
        dialogo = self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4",
             "fecha": "2026-12-30T08:33:00", "estado": "completado"}])
        item = descargas.ItemDescarga(
            "activa", "https://youtu.be/activa", "video",
            estado="descargando", progreso=42.0, velocidad=870400, eta=125,
            nombre="Documental.mp4")
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        dialogo.pestanas.SetSelection(1)
        paleta.pintar_ventana(dialogo)
        self._acomodar(dialogo)
        dialogo.pagina_descargas.refrescar()
        lista = dialogo.pagina_descargas.lista
        texto = lista.GetItemText(0, 1)
        self.assertIn("quedan", texto)
        self.assertGreaterEqual(
            lista.GetColumnWidth(1),
            lista.GetTextExtent(texto).width + lista.FromDIP(16))

    def test_p2_columnas_fijas_miden_su_texto_mas_largo_y_no_se_cortan(self):
        dialogo = self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4",
             "fecha": "2026-12-30T08:33:00", "estado": "completado",
             "url": "https://youtu.be/hecha", "carpeta": "C:/D",
             "ruta": "C:/D/hecha.mp4"}])
        item = descargas.ItemDescarga(
            "media", "https://youtu.be/media", "video", nombre="media.mp4")
        item.estado = "descargando"
        item.progreso = 45.0
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        dialogo.pestanas.SetSelection(1)
        dialogo.pagina_descargas.refrescar()
        self._acomodar(dialogo)
        lista = dialogo.pagina_descargas.lista
        imagenes = lista.GetImageList(wx.IMAGE_LIST_SMALL)
        for columna in (0, 3):
            textos = [lista.GetColumn(columna).GetText()] + [
                lista.GetItemText(fila, columna)
                for fila in range(lista.GetItemCount())]
            esperado = max(lista.GetTextExtent(texto)[0]
                           for texto in textos) + 28
            if columna == 0:
                esperado += imagenes.GetSize().width
            with self.subTest(columna=columna):
                self.assertEqual(lista.GetColumnWidth(columna), esperado)

    def test_p4_el_renglon_de_formato_va_en_la_busqueda_a_la_linea_de_las_listas(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        panel = dialogo.btn_cerrar.GetParent()
        panel.SetSize(dialogo.GetClientSize())
        panel.Layout()
        pagina = dialogo.pagina_buscador
        pagina.Layout()
        wx.SafeYield()
        etiqueta_formato = next(
            hijo for hijo in pagina.GetChildren()
            if hijo.GetName() == "EtiquetaFormato")
        rect = rect_visible(pagina.lista)
        origen = pagina.ClientToScreen((rect.x, rect.y))
        x_izq = origen.x
        x_der = origen.x + rect.width
        self.assertEqual(etiqueta_formato.ClientToScreen((0, 0)).x, x_izq)
        self.assertLessEqual(
            pagina.btn_mas.ClientToScreen((0, 0)).x
            + pagina.btn_mas.GetSize().width, x_der)
        nombres = {hijo.GetName() for hijo in pagina.GetChildren()}
        self.assertIn("Formato", nombres)
        self.assertIn("Calidad", nombres)
        self.assertEqual(
            {hijo.GetName() for hijo in dialogo.pagina_descargas.GetChildren()}
            & {"Formato", "Calidad", "EtiquetaFormato", "EtiquetaCalidad"},
            set())

    def test_p6_cambiar_ancho_no_mueve_seleccion_foco_ni_anuncia(self):
        dialogo = self._dialogo([
            {"id": "a", "nombre": "a.mp4", "fecha": "2026-10-30T08:00:00",
             "estado": "completado", "url": "https://youtu.be/a",
             "carpeta": "", "ruta": ""},
            {"id": "b", "nombre": "b.mp4", "fecha": "2026-10-29T08:00:00",
             "estado": "completado", "url": "https://youtu.be/b",
             "carpeta": "", "ruta": ""}])
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.pestanas.SetSelection(1)
        self._acomodar(dialogo)
        wx.SafeYield()
        pagina = dialogo.pagina_descargas
        pagina.refrescar()
        pagina.lista.Select(1)
        pagina.lista.SetFocus()
        with mock.patch.object(accesibilidad, "anunciar") as anunciar:
            dialogo.SetSize((720, 620))
            self._acomodar(dialogo)
            wx.SafeYield()
        self.assertEqual(pagina.lista.GetFirstSelected(), 1)
        self.assertIs(wx.Window.FindFocus(), pagina.lista)
        anunciar.assert_not_called()

    def test_p3_la_banda_al_abrir_dice_lo_que_se_descarga(self):
        gestor = descargas.gestor()
        item = descargas.ItemDescarga(
            "activa", "https://youtu.be/activa", "video",
            estado="descargando", progreso=42.0, velocidad=870400,
            eta=125, nombre="Documental.mp4")
        gestor._items[item.id] = item
        gestor._orden.append(item.id)
        dialogo = self._dialogo()
        self.assertIsInstance(dialogo._banda,
                              banda_descargas.BandaDescargas)
        self.assertEqual(dialogo._banda._titular.GetName(),
                         "1 descarga en curso")
        self.assertEqual(dialogo._banda._detalle.GetName(),
                         "Documental.mp4, quedan 2 minutos")
        self.assertEqual(dialogo._banda._avance, 0.42)

    def test_la_banda_dice_lo_que_se_descarga_aunque_el_filtro_lo_oculte(self):
        dialogo = self._dialogo()
        item = descargas.ItemDescarga(
            "activa", "https://youtu.be/activa", "video",
            estado="descargando", progreso=42.0, nombre="Documental.mp4")
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        dialogo.pagina_descargas._filtro = (
            descargas_listas.filas_descargas.COMPLETADAS)
        dialogo._on_refresco(None)
        self.assertEqual([], dialogo.pagina_descargas._filas)
        self.assertEqual("1 descarga en curso",
                         dialogo._banda._titular.GetName())

    def test_p3_banda_muestra_la_descarga_en_curso_y_una_sola_vuelta(self):
        dialogo = self._dialogo()
        item = descargas.ItemDescarga(
            "activa", "https://youtu.be/activa", "video",
            estado="descargando", progreso=42.0, velocidad=870400,
            eta=125, nombre="Documental.mp4")
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        construir = descargas_listas.filas_descargas.construir
        with mock.patch.object(descargas_listas.filas_descargas, "construir",
                               wraps=construir) as construir_mock:
            dialogo._on_refresco(None)
        self.assertEqual(construir_mock.call_count, 1)
        self.assertEqual(dialogo._banda._titular.GetName(),
                         "1 descarga en curso")
        self.assertEqual(dialogo._banda._detalle.GetName(),
                         "Documental.mp4, quedan 2 minutos")
        self.assertEqual(dialogo._banda._avance, 0.42)

    def test_p3_al_terminar_la_banda_cambia_en_la_vuelta_siguiente(self):
        dialogo = self._dialogo()
        item = descargas.ItemDescarga(
            "activa", "https://youtu.be/activa", "video",
            estado="descargando", progreso=42.0, eta=125,
            nombre="Documental.mp4")
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        dialogo._on_refresco(None)
        self.assertEqual(dialogo._banda._titular.GetName(),
                         "1 descarga en curso")
        item.estado = "completado"
        dialogo._on_refresco(None)
        self.assertEqual(dialogo._banda._titular.GetName(),
                         "Sin descargas en curso")
        self.assertEqual(dialogo._banda._detalle.GetName(),
                         "Última: Documental.mp4")

    def test_p7_la_banda_no_agranda_la_ventana_a_lo_ancho(self):
        dialogo = self._dialogo()
        item = descargas.ItemDescarga(
            "activa", "https://youtu.be/activa", "video",
            estado="descargando", progreso=42.0, eta=125,
            nombre="Un nombre de vídeo bastante largo " * 8)
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        dialogo._on_refresco(None)
        dialogo.SetSize((940, 700))
        paleta.pintar_ventana(dialogo)
        self.assertEqual(dialogo.GetSize().width, 940)
        self.assertLessEqual(dialogo.GetSize().width, 1366)
        self.assertLessEqual(dialogo.GetSize().height, 768)
        dialogo.Hide()


def _resultado_busqueda(id, tipo="video", directo=False, programado=False):
    return busqueda_youtube.Resultado(
        id=id, url=f"https://www.youtube.com/watch?v={id}",
        titulo=f"Título {id}", canal=f"Canal {id}", duracion=60, vistas=10,
        marca_tiempo=1700000000, descripcion=f"Descripción {id}",
        tipo=tipo, en_directo=directo, programado=programado)


def _respuesta_busqueda(items, error="", hay_mas=False):
    return busqueda_youtube.RespuestaBusqueda(list(items), error, hay_mas)


class _CorreYa:
    """Hilo que corre en el acto, para pruebas sin esperas."""

    def __init__(self, destino, argumentos):
        self._destino = destino
        self._argumentos = argumentos

    def start(self):
        self._destino(*self._argumentos)


class _NoCorre:
    """Hilo que no arranca, para mirar el estado antes de la llegada."""

    def start(self):
        pass


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestBuscador(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        gui_descargas._registrados.clear()

    def tearDown(self):
        descargas.reiniciar_gestor()
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None

    def _dialogo(self, entradas=None, abrir_en_app=None, musica=None):
        parches = list(TestPaginaUnica._sin_disco(self, entradas))
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        marco = wx.Frame(None, size=(940, 700))
        pagina = descargas_buscador.PaginaBuscador(
            marco, lambda *_a, **_k: 0, gui_descargas.paths.busquedas_recientes(),
            abrir_en_app, musica)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(pagina, 1, wx.EXPAND)
        marco.SetSizer(caja)
        marco.pagina_buscador = pagina
        self.addCleanup(destruir, marco)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        return marco

    def _dialogo_completo(self, url_inicial=None):
        parches = list(TestPaginaUnica._sin_disco(self))
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        dialogo = gui_descargas.GestorDescargasDialog(
            None, url_inicial=url_inicial)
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
        def _avisar(texto, sonido=None, *, error=False):
            if sonido:
                buscador_tandas._snd.reproducir(sonido)

        avisar = mock.patch.object(buscador_acciones, "avisar",
                                   side_effect=_avisar)
        avisar.start()
        self.addCleanup(avisar.stop)
        sonido = mock.patch.object(buscador_tandas._snd, "reproducir")
        sonido.start()
        self.addCleanup(sonido.stop)
        return buscado

    def _dichos(self):
        return [llamada.args[0]
                for llamada in descargas_buscador.anunciar.call_args_list] + \
               [llamada.args[0]
                for llamada in buscador_acciones.avisar.call_args_list] + \
               [llamada.args[0]
                for llamada in buscador_tandas.anunciar.call_args_list]

    def test_dos_pestanas_con_buscador_primero(self):
        dialogo = self._dialogo_completo()
        self.assertEqual(dialogo.pestanas.GetPageCount(), 2)
        self.assertEqual(dialogo.pestanas.GetPageText(0), "Buscar en YouTube")
        self.assertEqual(dialogo.pestanas.GetPageText(1), "Descargas")
        self.assertIsInstance(dialogo.pagina_buscador,
                              descargas_buscador.PaginaBuscador)
        area = wx.Display(dialogo).GetClientArea()
        self.assertGreaterEqual(dialogo.GetSize().width, min(940, area.width))
        self.assertGreaterEqual(dialogo.GetSize().height, min(700, area.height))
        self.assertLessEqual(dialogo.GetSize().width, area.width)
        self.assertLessEqual(dialogo.GetSize().height, area.height)

    def test_construir_no_busca_y_deja_todo_en_reposo(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        buscar.assert_not_called()
        self.assertEqual(pagina.campo.GetValue(), "")
        self.assertEqual(pagina.campo.GetCount(), 0)
        self.assertFalse(pagina.filtros.chk_filtros.GetValue())
        self.assertFalse(pagina.filtros.cho_tipo.IsShown())
        self.assertEqual(pagina.filtros.cho_cantidad.GetStringSelection(), "20")
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertTrue(pagina.btn_mas.IsEnabled())
        self.assertEqual(pagina.btn_mas.GetLabel(),
                         "Mostrar &más (todavía no hay resultados)")
        self.assertEqual(
            [pagina.lista.GetColumn(i).GetText()
             for i in range(pagina.lista.GetColumnCount())],
            ["Título", "Canal", "Duración", "Vistas", "Fecha"])
        self.assertEqual(pagina.lista.GetName(), "Resultados de la búsqueda")

    def test_la_lista_de_resultados_anota_el_nombre_para_msaa(self):
        with mock.patch.object(nombre_msaa, "poner",
                               return_value=False) as poner:
            dialogo = self._dialogo()
            poner.assert_any_call(dialogo.pagina_buscador.lista.GetHandle(),
                                  "Resultados de la búsqueda")

    def test_palabras_buscan_y_muestran(self):
        buscar = self._con_busqueda(_respuesta_busqueda(
            [_resultado_busqueda("a"), _resultado_busqueda("b")], hay_mas=True))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        buscar.assert_called_once_with(
            "cumbia", busqueda_youtube.Filtros(), 1, 20)
        self.assertEqual(pagina.lista.GetItemCount(), 2)
        self.assertEqual(pagina.lista.GetItemText(0, 0), "Título a")
        self.assertEqual(pagina.lista.GetItemText(1, 1), "Canal b")
        self.assertEqual(pagina.lista.GetFirstSelected(), 0)
        dichos = self._dichos()
        self.assertIn("Buscando", dichos)
        self.assertIn("2 resultados", dichos)
        self.assertTrue(pagina.btn_mas.IsEnabled())
        self.assertEqual(pagina.btn_mas.GetLabel(), "Mostrar &más")

    def test_mostrar_mas_sin_busqueda_avisa_y_no_pide(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina._on_mas(None)
        buscar.assert_not_called()
        descargas_buscador.anunciar.assert_called_once_with(
            "Todavía no hay resultados.")
        self.assertTrue(pagina.btn_mas.IsEnabled())

    def test_mostrar_mas_sin_mas_avisa_y_no_pide(self):
        buscar = self._con_busqueda(_respuesta_busqueda(
            [_resultado_busqueda("a")], hay_mas=False))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertTrue(pagina.btn_mas.IsEnabled())
        self.assertEqual(pagina.btn_mas.GetLabel(),
                         "Mostrar &más (no hay más resultados)")
        descargas_buscador.anunciar.reset_mock()
        pagina._on_mas(None)
        buscar.assert_called_once()
        descargas_buscador.anunciar.assert_called_once_with(
            "No hay más resultados.")

    def test_mostrar_mas_tras_error_avisa_y_no_pide(self):
        buscar = self._con_busqueda(_respuesta_busqueda(
            [], error="Falla la red"))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertTrue(pagina.btn_mas.IsEnabled())
        self.assertEqual(pagina.btn_mas.GetLabel(),
                         "Mostrar &más (no hay más resultados)")
        descargas_buscador.anunciar.reset_mock()
        pagina._on_mas(None)
        buscar.assert_called_once()
        descargas_buscador.anunciar.assert_called_once_with(
            "No hay más resultados.")

    def test_empezar_busqueda_deja_mostrar_mas_habilitado(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        with mock.patch.object(
                buscador_tandas.diagnostico, "crear_hilo",
                side_effect=lambda *a, **k: _NoCorre()):
            pagina.campo.SetValue("cumbia")
            pagina._on_buscar(None)
        buscar.assert_not_called()
        self.assertTrue(pagina.btn_mas.IsEnabled())
        self.assertEqual(pagina.btn_mas.GetLabel(),
                         "Mostrar &más (todavía no hay resultados)")

    def test_enlace_encola_sin_buscar(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        url = "https://www.youtube.com/watch?v=abc"
        with mock.patch.object(pagina, "_agregar_urls",
                                return_value=1) as agregar:
            pagina.campo.SetValue(url)
            pagina._on_buscar(None)
        buscar.assert_not_called()
        agregar.assert_called_once_with([url])
        self.assertEqual(pagina.campo.GetValue(), "")

    def test_campo_vacio_avisa_sin_buscar(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("   ")
        pagina._on_buscar(None)
        buscar.assert_not_called()
        self.assertIn("Escribe una búsqueda o un enlace.", self._dichos())
        buscador_tandas._snd.reproducir.assert_called_once_with("error")

    def test_enter_en_campo_busca(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        evento = wx.CommandEvent(wx.EVT_TEXT_ENTER.typeId,
                                 pagina.campo.GetId())
        pagina.campo.GetEventHandler().ProcessEvent(evento)
        buscar.assert_called_once()

    def test_generacion_vieja_se_descarta(self):
        primera = _respuesta_busqueda([_resultado_busqueda("viejo")])
        segunda = _respuesta_busqueda([_resultado_busqueda("nuevo")])
        buscar = self._con_busqueda(primera)
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("a")
        pagina._on_buscar(None)
        buscar.return_value = segunda
        pagina.campo.SetValue("b")
        pagina._on_buscar(None)
        self.assertEqual(buscar.call_count, 2)
        pagina._al_volver(1, primera, False)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertEqual(pagina.lista.GetItemText(0, 0), "Título nuevo")

    def test_foco_solo_si_esta_en_campo(self):
        self._con_busqueda(_respuesta_busqueda([_resultado_busqueda("a")]))
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetFocus()
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(wx.Window.FindFocus(), pagina.lista)
        pagina.filtros.chk_filtros.SetValue(True)
        pagina._on_filtros(None)
        pagina.filtros.cho_cantidad.SetFocus()
        pagina.campo.SetValue("polca")
        pagina._on_buscar(None)
        self.assertEqual(wx.Window.FindFocus(), pagina.filtros.cho_cantidad)
        dialogo.Hide()

    def test_mostrar_mas_agrega_sin_repetir(self):
        primera = _respuesta_busqueda(
            [_resultado_busqueda("a"), _resultado_busqueda("b")], hay_mas=True)
        segunda = _respuesta_busqueda(
            [_resultado_busqueda("b"), _resultado_busqueda("c")], hay_mas=False)
        buscar = self._con_busqueda(primera)
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        buscar.return_value = segunda
        pagina._on_mas(None)
        self.assertEqual(buscar.call_count, 2)
        self.assertEqual(buscar.call_args.args,
                         ("cumbia", busqueda_youtube.Filtros(), 21, 20))
        self.assertEqual(pagina.lista.GetItemCount(), 3)
        self.assertEqual(pagina.lista.GetItemText(2, 0), "Título c")
        self.assertEqual(pagina.lista.GetFirstSelected(), 2)
        self.assertIn("1 resultado más", self._dichos())
        self.assertTrue(pagina.btn_mas.IsEnabled())

    def test_mostrar_mas_sin_nada_nuevo(self):
        primera = _respuesta_busqueda([_resultado_busqueda("a")], hay_mas=True)
        segunda = _respuesta_busqueda([_resultado_busqueda("a")], hay_mas=True)
        buscar = self._con_busqueda(primera)
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        buscar.return_value = segunda
        pagina.btn_mas.SetFocus()
        pagina._on_mas(None)
        self.assertIn("No hay más resultados", self._dichos())
        self.assertEqual(wx.Window.FindFocus(), pagina.lista)
        dialogo.Hide()

    def test_sin_resultados(self):
        self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("zzz sin nada")
        pagina._on_buscar(None)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertEqual(
            pagina.lista.GetItemText(0, 0),
            "No hay resultados para «zzz sin nada». Aquí aparecen los vídeos "
            "de YouTube que coinciden con tu búsqueda. Prueba con otro texto "
            "y usa Buscar.")
        self.assertEqual(pagina.txt_detalles.GetValue(), "Sin resultados")
        self.assertIn("Sin resultados", self._dichos())
        self.assertTrue(pagina.btn_mas.IsEnabled())

    def test_error_muestra_texto_y_suena(self):
        self._con_busqueda(_respuesta_busqueda([], error="Falla la red"))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(pagina.lista.GetItemText(0, 0), "Falla la red")
        self.assertEqual(pagina.txt_detalles.GetValue(), "")
        self.assertIn("Falla la red", self._dichos())
        buscador_tandas._snd.reproducir.assert_called_with("busqueda_fallida")
        self.assertTrue(pagina.btn_mas.IsEnabled())

    def _sonidos(self):
        return [llamada.args[0]
                for llamada in
                buscador_tandas._snd.reproducir.call_args_list]

    def test_buscar_suena_iniciada_y_resultados(self):
        self._con_busqueda(_respuesta_busqueda(
            [_resultado_busqueda("a"), _resultado_busqueda("b")]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(
            self._sonidos(), ["busqueda_iniciada", "busqueda_resultados"])

    def test_mostrar_mas_suena_resultados_sin_repetir_iniciada(self):
        primera = _respuesta_busqueda([_resultado_busqueda("a")], hay_mas=True)
        segunda = _respuesta_busqueda([_resultado_busqueda("b")])
        buscar = self._con_busqueda(primera)
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        buscar.return_value = segunda
        pagina._on_mas(None)
        self.assertEqual(
            self._sonidos(),
            ["busqueda_iniciada", "busqueda_resultados",
             "busqueda_resultados"])

    def test_sin_resultados_suena(self):
        self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("zzz sin nada")
        pagina._on_buscar(None)
        self.assertEqual(
            self._sonidos(),
            ["busqueda_iniciada", "busqueda_sin_resultados"])

    def test_mas_sin_nada_nuevo_suena_sin_resultados(self):
        primera = _respuesta_busqueda([_resultado_busqueda("a")], hay_mas=True)
        segunda = _respuesta_busqueda([_resultado_busqueda("a")], hay_mas=True)
        buscar = self._con_busqueda(primera)
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        buscar.return_value = segunda
        pagina._on_mas(None)
        self.assertEqual(
            self._sonidos(),
            ["busqueda_iniciada", "busqueda_resultados",
             "busqueda_sin_resultados"])

    def test_cambiar_orden_no_busca_y_conserva_seleccion(self):
        items = [
            busqueda_youtube.Resultado(
                id="a", url="https://www.youtube.com/watch?v=a",
                titulo="Título a", canal="Canal a", duracion=30, vistas=5,
                marca_tiempo=1699000000, descripcion="", tipo="video",
                en_directo=False, programado=False),
            busqueda_youtube.Resultado(
                id="b", url="https://www.youtube.com/watch?v=b",
                titulo="Título b", canal="Canal b", duracion=10, vistas=9,
                marca_tiempo=1699900000, descripcion="", tipo="video",
                en_directo=False, programado=False),
            busqueda_youtube.Resultado(
                id="c", url="https://www.youtube.com/watch?v=c",
                titulo="Título c", canal="Canal c", duracion=20, vistas=7,
                marca_tiempo=1698000000, descripcion="", tipo="video",
                en_directo=False, programado=False)]
        buscar = self._con_busqueda(_respuesta_busqueda(items))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        pagina.lista.Select(pagina.lista.GetFirstSelected(), False)
        pagina.lista.Select(2)
        pagina.filtros.cho_orden.SetSelection(2)
        pagina._on_orden(None)
        buscar.assert_called_once()
        self.assertEqual(
            [pagina.lista.GetItemText(i, 0) for i in range(3)],
            ["Título b", "Título c", "Título a"])
        self.assertEqual(pagina.lista.GetFirstSelected(), 1)

    def test_sin_marcar_los_desplegables_no_se_usan(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.filtros.cho_tipo.SetSelection(1)
        pagina.filtros.cho_duracion.SetSelection(2)
        pagina.filtros.cho_fecha.SetSelection(3)
        pagina.filtros.cho_orden.SetSelection(1)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(buscar.call_args.args[1], busqueda_youtube.Filtros())
        pagina.filtros.chk_filtros.SetValue(True)
        pagina.campo.SetValue("polca")
        pagina._on_buscar(None)
        self.assertEqual(
            buscar.call_args.args[1],
            busqueda_youtube.Filtros(tipo="listas", duracion="media",
                                    fecha="mes", orden="fecha"))

    def test_cantidad_opciones_y_tanda(self):
        buscar = self._con_busqueda(
            _respuesta_busqueda([_resultado_busqueda("a")], hay_mas=True))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        self.assertEqual(
            [pagina.filtros.cho_cantidad.GetString(i)
             for i in range(pagina.filtros.cho_cantidad.GetCount())],
            ["10", "20", "30", "50"])
        pagina.filtros.cho_cantidad.SetSelection(3)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(buscar.call_args.args[1:], (busqueda_youtube.Filtros(),
                                                     1, 50))

    def test_filtros_se_muestran_y_ocultan(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        self.assertFalse(pagina.filtros.cho_tipo.IsShown())
        pagina.filtros.chk_filtros.SetValue(True)
        pagina._on_filtros(None)
        self.assertTrue(pagina.filtros.cho_tipo.IsShown())
        self.assertTrue(pagina.filtros.cho_orden.IsShown())
        pagina.filtros.chk_filtros.SetValue(False)
        pagina._on_filtros(None)
        self.assertFalse(pagina.filtros.cho_tipo.IsShown())

    def test_elegir_fila_muestra_detalles_sin_anunciar(self):
        self._con_busqueda(_respuesta_busqueda(
            [_resultado_busqueda("a"), _resultado_busqueda("b")]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        descargas_buscador.anunciar.reset_mock()
        pagina.lista.Select(pagina.lista.GetFirstSelected(), False)
        pagina.lista.Select(1)
        pagina._on_elegir(None)
        self.assertIn("Título b", pagina.txt_detalles.GetValue())
        descargas_buscador.anunciar.assert_not_called()

    def test_agregar_varios_rechaza_canal_y_directo(self):
        lista = busqueda_youtube.Resultado(
            id="l", url="https://www.youtube.com/playlist?list=PL1",
            titulo="Título l", canal="Canal l", duracion=None, vistas=None,
            marca_tiempo=None, descripcion="", tipo="lista",
            en_directo=False, programado=False)
        items = [_resultado_busqueda("v"), lista,
                 _resultado_busqueda("c", tipo="canal"),
                 _resultado_busqueda("d", directo=True)]
        self._con_busqueda(_respuesta_busqueda(items))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        for i in range(4):
            pagina.lista.Select(i)
        buscador_tandas._snd.reproducir.reset_mock()
        with mock.patch.object(pagina, "_agregar_urls",
                                return_value=2) as agregar:
            pagina._on_agregar(None)
        agregar.assert_called_once_with(
            ["https://www.youtube.com/watch?v=v",
             "https://www.youtube.com/playlist?list=PL1"], titulo=None)
        dichos = self._dichos()
        self.assertIn("Un canal no se puede agregar a la cola.", dichos)
        self.assertIn("Un directo en curso no se puede descargar.", dichos)
        self.assertEqual(
            buscador_tandas._snd.reproducir.call_count, 2)

    def test_agregar_programado_se_rechaza(self):
        self._con_busqueda(_respuesta_busqueda(
            [_resultado_busqueda("p", programado=True)]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        pagina.lista.Select(0)
        buscador_tandas._snd.reproducir.reset_mock()
        with mock.patch.object(pagina, "_agregar_urls") as agregar:
            pagina._on_agregar(None)
        agregar.assert_not_called()
        self.assertIn("Este directo todavía no empezó.", self._dichos())
        buscador_tandas._snd.reproducir.assert_called_once_with("error")

    def test_agregar_sin_seleccion_avisa(self):
        self._con_busqueda(_respuesta_busqueda([_resultado_busqueda("a")]))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        pagina.lista.Select(pagina.lista.GetFirstSelected(), False)
        buscador_tandas._snd.reproducir.reset_mock()
        with mock.patch.object(pagina, "_agregar_urls") as agregar:
            pagina._on_agregar(None)
        agregar.assert_not_called()
        self.assertIn("Selecciona un resultado.", self._dichos())
        buscador_tandas._snd.reproducir.assert_called_once_with("error")

    def test_orden_se_aplica_al_llegar(self):
        items = [
            busqueda_youtube.Resultado(
                id="a", url="https://www.youtube.com/watch?v=a",
                titulo="Título a", canal="Canal a", duracion=30, vistas=5,
                marca_tiempo=1699000000, descripcion="", tipo="video",
                en_directo=False, programado=False),
            busqueda_youtube.Resultado(
                id="b", url="https://www.youtube.com/watch?v=b",
                titulo="Título b", canal="Canal b", duracion=10, vistas=9,
                marca_tiempo=1699900000, descripcion="", tipo="video",
                en_directo=False, programado=False),
            busqueda_youtube.Resultado(
                id="c", url="https://www.youtube.com/watch?v=c",
                titulo="Título c", canal="Canal c", duracion=20, vistas=7,
                marca_tiempo=1698000000, descripcion="", tipo="video",
                en_directo=False, programado=False)]
        self._con_busqueda(_respuesta_busqueda(items))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.filtros.chk_filtros.SetValue(True)
        pagina.filtros.cho_orden.SetSelection(2)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(
            [pagina.lista.GetItemText(i, 0) for i in range(3)],
            ["Título b", "Título c", "Título a"])

    def test_mostrar_mas_reordena_y_sigue_nueva(self):
        def _item(id, vistas):
            return busqueda_youtube.Resultado(
                id=id, url=f"https://www.youtube.com/watch?v={id}",
                titulo=f"Título {id}", canal="Canal", duracion=10,
                vistas=vistas, marca_tiempo=1699000000, descripcion="",
                tipo="video", en_directo=False, programado=False)
        buscar = self._con_busqueda(
            _respuesta_busqueda([_item("a", 5), _item("b", 9)], hay_mas=True))
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.filtros.chk_filtros.SetValue(True)
        pagina.filtros.cho_orden.SetSelection(2)
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        buscar.return_value = _respuesta_busqueda([_item("c", 7)])
        pagina._on_mas(None)
        self.assertEqual(
            [pagina.lista.GetItemText(i, 0) for i in range(3)],
            ["Título b", "Título c", "Título a"])
        self.assertEqual(
            pagina.lista.GetItemText(pagina.lista.GetFirstSelected(), 0),
            "Título c")

    def test_llegar_con_foco_en_mas_pasa_a_lista(self):
        buscar = self._con_busqueda(_respuesta_busqueda(
            [_resultado_busqueda("a")], hay_mas=True))
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        buscar.return_value = _respuesta_busqueda([_resultado_busqueda("b")])
        pagina.btn_mas.SetFocus()
        pagina._on_mas(None)
        self.assertEqual(wx.Window.FindFocus(), pagina.lista)
        self.assertEqual(pagina.lista.GetFirstSelected(), 1)
        dialogo.Hide()

    def test_error_en_mas_mantiene_tanda_y_boton(self):
        primera = _respuesta_busqueda([_resultado_busqueda("a")], hay_mas=True)
        buscar = self._con_busqueda(primera)
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        self.assertEqual(pagina._inicio, 21)
        buscar.return_value = _respuesta_busqueda([], error="Falla la red")
        pagina.btn_mas.SetFocus()
        pagina._on_mas(None)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        self.assertTrue(pagina.btn_mas.IsEnabled())
        self.assertEqual(pagina._inicio, 21)
        self.assertEqual(wx.Window.FindFocus(), pagina.lista)
        pagina._on_mas(None)
        self.assertEqual(buscar.call_args.args[2], 21)
        dialogo.Hide()

    def test_url_inicial_deja_texto_sin_encolar(self):
        self._con_busqueda(_respuesta_busqueda([]))
        with mock.patch.object(
                gui_descargas.GestorDescargasDialog, "agregar_urls") as agregar:
            dialogo = self._dialogo_completo(
                url_inicial="https://youtu.be/inicial")
        self.assertEqual(dialogo.pagina_buscador.campo.GetValue(),
                         "https://youtu.be/inicial")
        agregar.assert_not_called()

    def test_volver_tras_cerrar_no_revienta(self):
        respuesta = _respuesta_busqueda([_resultado_busqueda("a")])
        self._con_busqueda(respuesta)
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        generacion = pagina._generacion
        destruir(dialogo)
        pagina._al_volver(generacion, respuesta, False)

    def test_recientes_se_guardan_y_recuperan(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "recientes.json"
            self._con_busqueda(_respuesta_busqueda([]))
            marco = wx.Frame(None)
            self.addCleanup(destruir, marco)
            agregar = mock.Mock()
            primera = descargas_buscador.PaginaBuscador(marco, agregar, ruta)
            self.addCleanup(destruir, primera)
            primera.campo.SetValue("Cumbia")
            primera._on_buscar(None)
            agregar.assert_not_called()
            segunda = descargas_buscador.PaginaBuscador(marco, agregar, ruta)
            self.addCleanup(destruir, segunda)
            self.assertIn("Cumbia", segunda.campo.GetStrings())

    def test_p1_columnas_de_resultados_llenan_el_ancho_y_al_redimensionar(self):
        self._con_busqueda(_respuesta_busqueda(
            [_resultado_busqueda(str(i)) for i in range(40)]))
        marco = self._dialogo()
        marco.Show()
        self.addCleanup(marco.Hide)
        pagina = marco.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        wx.SafeYield()
        lista = pagina.lista
        self.assertEqual(
            sum(lista.GetColumnWidth(i)
                for i in range(lista.GetColumnCount())),
            lista.GetClientSize().width)
        marco.SetSize((700, 600))
        marco.Layout()
        wx.SafeYield()
        self.assertEqual(
            sum(lista.GetColumnWidth(i)
                for i in range(lista.GetColumnCount())),
            lista.GetClientSize().width)

    def test_p1_columnas_de_resultados_siguen_llenando_con_barra_vertical(self):
        buscar = self._con_busqueda(_respuesta_busqueda([]))
        marco = self._dialogo()
        marco.Show()
        self.addCleanup(marco.Hide)
        pagina = marco.pagina_buscador
        lista = pagina.lista
        wx.SafeYield()
        ancho_sin_barra = lista.GetClientSize().width
        buscar.return_value = _respuesta_busqueda(
            [_resultado_busqueda(str(i)) for i in range(40)])
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        wx.SafeYield()
        self.assertEqual(
            sum(lista.GetColumnWidth(i)
                for i in range(lista.GetColumnCount())),
            lista.GetClientSize().width)
        self.assertLess(lista.GetClientSize().width, ancho_sin_barra)

    def test_p2_duracion_vistas_y_fecha_miden_su_texto_mas_largo(self):
        item = busqueda_youtube.Resultado(
            id="largo", url="https://www.youtube.com/watch?v=largo",
            titulo="Título largo", canal="Canal largo", duracion=36000,
            vistas=1234567890, marca_tiempo=1700000000, descripcion="",
            tipo="video", en_directo=False, programado=False)
        self._con_busqueda(_respuesta_busqueda([item]))
        marco = self._dialogo()
        marco.Show()
        self.addCleanup(marco.Hide)
        pagina = marco.pagina_buscador
        pagina.campo.SetValue("cumbia")
        pagina._on_buscar(None)
        wx.SafeYield()
        lista = pagina.lista
        for columna in (2, 3, 4):
            textos = [lista.GetColumn(columna).GetText()] + [
                lista.GetItemText(fila, columna)
                for fila in range(lista.GetItemCount())]
            esperado = max(lista.GetTextExtent(texto)[0]
                           for texto in textos) + 28
            with self.subTest(columna=columna):
                self.assertEqual(lista.GetColumnWidth(columna), esperado)

    def test_p4_en_la_pestana_descargas_no_hay_formato_ni_calidad(self):
        dialogo = self._dialogo_completo()
        pagina = dialogo.pagina_descargas
        nombres = {hijo.GetName() for hijo in pagina.GetChildren()}
        self.assertNotIn("Formato", nombres)
        self.assertNotIn("Calidad", nombres)
        self.assertEqual(
            [hijo for hijo in pagina.GetChildren()
             if isinstance(hijo, wx.Choice)],
            [pagina.cho_mostrar])
        self.assertIsNotNone(dialogo.pagina_buscador.selector_formato)

    def test_p5_al_abrir_el_selector_muestra_lo_guardado(self):
        guardadas = {"formato": "mp3", "bitrate": 320, "resolucion": 720,
                     "carpeta": "/tmp", "enumerar": False}
        with mock.patch.object(gui_descargas.cfg, "obtener_opciones_descarga",
                               side_effect=lambda: dict(guardadas)):
            dialogo = self._dialogo_completo()
        selector = dialogo.pagina_buscador.selector_formato
        self.assertEqual(
            selector.cho_formato.GetStringSelection(), "Audio MP3")
        self.assertEqual(
            selector.cho_calidad.GetStringSelection(), "320 kbps")

    def test_p2_p4_p5_descargar_con_mp3_320_y_volver_a_descargar(self):
        guardadas = {"formato": "mp4", "bitrate": 192, "resolucion": 0,
                     "carpeta": "/tmp", "enumerar": False}
        self._con_busqueda(_respuesta_busqueda([_resultado_busqueda("a")]))
        with mock.patch.object(gui_descargas.cfg, "obtener_opciones_descarga",
                               side_effect=lambda: dict(guardadas)), \
             mock.patch.object(gui_descargas.cfg,
                               "guardar_opciones_descarga") as guardar, \
             mock.patch.object(gui_descargas.historial_descargas, "cargar",
                               return_value=[]), \
             mock.patch.object(gui_descargas.historial_descargas, "guardar"), \
             mock.patch.object(buscador_acciones, "avisar"):
            dialogo = self._dialogo_completo()
            dialogo.Show()
            self.addCleanup(dialogo.Hide)
            pagina = dialogo.pagina_buscador
            selector = pagina.selector_formato
            selector.cho_formato.SetSelection(4)
            selector._on_formato()
            selector.cho_calidad.SetSelection(3)
            pagina.campo.SetValue("cumbia")
            pagina._on_buscar(None)
            pagina.lista.Select(0)
            with mock.patch.object(dialogo._gestor, "encolar") as encolar:
                evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                         pagina.btn_descargar.GetId())
                pagina.btn_descargar.GetEventHandler().ProcessEvent(evento)
            encolar.assert_called_once()
            self.assertEqual(encolar.call_args.args[0],
                             "https://www.youtube.com/watch?v=a")
            self.assertEqual(
                (dialogo._gestor._opciones["formato"],
                 dialogo._gestor._opciones["bitrate"]), ("mp3", 320))
            guardado = guardar.call_args.args[0]
            self.assertEqual((guardado["formato"], guardado["bitrate"]),
                             ("mp3", 320))
            parche = mock.patch.object(
                descargas_listas.historial_descargas, "cargar",
                return_value=[{"id": "hecha", "nombre": "hecha.mp4",
                               "fecha": "2026-12-20T18:00:00",
                               "estado": "completado",
                               "url": "https://youtu.be/hecha",
                               "carpeta": "", "ruta": ""}])
            parche.start()
            self.addCleanup(parche.stop)
            pagina_descargas = dialogo.pagina_descargas
            pagina_descargas._tras_cambiar()
            pagina_descargas.lista.Select(0)
            with mock.patch.object(dialogo._gestor, "encolar") as encolar:
                pagina_descargas.volver_a_descargar()
            encolar.assert_called_once()
            self.assertEqual(encolar.call_args.args[0],
                             "https://youtu.be/hecha")
            self.assertEqual(
                (dialogo._gestor._opciones["formato"],
                 dialogo._gestor._opciones["bitrate"]), ("mp3", 320))


def _resultado_lista(id="l"):
    return busqueda_youtube.Resultado(
        id=id, url=f"https://www.youtube.com/playlist?list={id.upper()}",
        titulo=f"Título {id}", canal=f"Canal {id}", duracion=None,
        vistas=None, marca_tiempo=None, descripcion=f"Descripción {id}",
        tipo="lista", en_directo=False, programado=False)


def _resultado_canal(id="c"):
    return busqueda_youtube.Resultado(
        id=id, url=f"https://www.youtube.com/channel/{id.upper()}",
        titulo=f"Título {id}", canal=f"Canal {id}", duracion=None,
        vistas=None, marca_tiempo=None, descripcion=f"Descripción {id}",
        tipo="canal", en_directo=False, programado=False)


def _respuesta_contenido(ids=("a", "b"), titulo="Una lista", total=2):
    return busqueda_youtube.RespuestaBusqueda(
        [_resultado_busqueda(i) for i in ids], "", False, titulo, total)


class BaseMenuYVistaBuscador(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        gui_descargas._registrados.clear()

    def tearDown(self):
        descargas.reiniciar_gestor()
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None

    def _dialogo(self, entradas=None, abrir_en_app=None, musica=None):
        parches = list(TestPaginaUnica._sin_disco(self, entradas))
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        dialogo = gui_descargas.GestorDescargasDialog(
            None, abrir_en_app=abrir_en_app, musica=musica)
        self.addCleanup(destruir, dialogo)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        return dialogo

    def _buscar(self, items):
        busco = mock.patch.object(
            descargas_buscador.busqueda_youtube, "buscar",
            return_value=_respuesta_busqueda(items))
        busco.start()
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
        def _avisar(texto, sonido=None, *, error=False):
            if sonido:
                buscador_tandas._snd.reproducir(sonido)

        avisar = mock.patch.object(buscador_acciones, "avisar",
                                   side_effect=_avisar)
        avisar.start()
        self.addCleanup(avisar.stop)
        sonido = mock.patch.object(buscador_tandas._snd, "reproducir")
        sonido.start()
        self.addCleanup(sonido.stop)

    def _pagina_buscada(self, dialogo, items, texto="cumbia"):
        pagina = dialogo.pagina_buscador
        pagina.campo.SetValue(texto)
        pagina._on_buscar(None)
        return pagina

    def _seleccionar_solo(self, pagina, indice):
        actual = pagina.lista.GetFirstSelected()
        while actual != -1:
            pagina.lista.Select(actual, False)
            actual = pagina.lista.GetFirstSelected()
        pagina.lista.Select(indice)

    def _intro(self, pagina):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = wx.WXK_RETURN
        pagina.lista.GetEventHandler().ProcessEvent(evento)

    def _menu_items(self, pagina):
        pagina._lista_acciones._ultimo_menu = None
        menu = pagina._lista_acciones._construir_menu()
        self.addCleanup(menu.Destroy)
        return menu.GetMenuItems()

    def _menu_disparado(self, pagina):
        etiquetas = []

        def falso_popup(menu, _posicion=None):
            for it in menu.GetMenuItems():
                if it.GetKind() != wx.ITEM_NORMAL:
                    continue
                etiquetas.append(it.GetItemLabel())
                menu.ProcessEvent(
                    wx.CommandEvent(wx.EVT_MENU.typeId, it.GetId()))

        pagina._lista_acciones._ultimo_menu = None
        with mock.patch.object(pagina.lista, "PopupMenu", falso_popup), \
                mock.patch.object(lista_acciones, "anunciar"):
            pagina._lista_acciones._abrir_menu()
        return etiquetas

    def _evento_espacio(self, ctrl=False, mayus=False, alt=False):
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_SPACE
        evento.ControlDown.return_value = ctrl
        evento.ShiftDown.return_value = mayus
        evento.AltDown.return_value = alt
        return evento

    def _espias(self):
        parche_anunciar = mock.patch.object(buscador_escucha, "anunciar")
        anunciar = parche_anunciar.start()
        self.addCleanup(parche_anunciar.stop)
        parche_sonido = mock.patch.object(buscador_escucha._snd, "reproducir")
        sonido = parche_sonido.start()
        self.addCleanup(parche_sonido.stop)
        return anunciar, sonido

    def _teclear(self, resultado, musica, indice=0):
        buscador = buscador_escucha.EscuchaBuscador(musica)
        return buscador.al_teclear(
            self._evento_espacio(), _ListaFalsa(indice), [resultado])

    def _pagina_buscada_con_musica(self, items, musica=None):
        self._buscar(items)
        dialogo = self._dialogo(
            musica=musica if musica is not None else _MusicaFalsa())
        return dialogo, self._pagina_buscada(dialogo, items)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestMenuYVistaBuscador(BaseMenuYVistaBuscador):

    def test_menu_dispara_cada_comando(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo(abrir_en_app=mock.Mock(),
                                musica=mock.Mock())
        dialogo.Show()
        pagina = self._pagina_buscada(dialogo, items)
        espias = {n: mock.Mock() for n in (
            "como_audio", "como_video", "elegir_formato", "en_app",
            "a_musica", "copiar", "abrir_en_navegador", "ver_sitios")}
        with mock.patch.multiple(pagina._acciones, **espias), \
                mock.patch.object(pagina, "_agregar_urls",
                                  return_value=1) as agregar, \
                mock.patch.object(pagina._escucha, "alternar"), \
                mock.patch.object(buscador_contenido, "contenido",
                                  return_value=_respuesta_busqueda([])), \
                mock.patch.object(buscador_contenido, "anunciar"):
            self._seleccionar_solo(pagina, 0)
            etiquetas = self._menu_disparado(pagina)
        juntos = " ".join(etiquetas).replace("&", "")
        for texto in ("Descargar", "Escuchar", "Descargar como audio",
                      "Descargar como vídeo", "Elegir formato",
                      "Abrir en Guyrapu", "Agregar a la música",
                      "Copiar enlace", "Abrir en el navegador",
                      "Ver sitios compatibles"):
            self.assertIn(texto, juntos)
        contenido = next(
            item for item in self._menu_items(pagina)
            if item.GetItemLabel().replace("&", "").startswith("Ver contenido"))
        self.assertFalse(contenido.IsEnabled())
        self.assertIn("no disponible para este tipo de resultado",
                      contenido.GetItemLabel())
        agregar.assert_called_once_with(["https://www.youtube.com/watch?v=v"],
                                        titulo="Título v")
        resultado = pagina._resultados[0]
        espias["como_audio"].assert_called_once_with([resultado])
        espias["como_video"].assert_called_once_with([resultado])
        espias["elegir_formato"].assert_called_once_with(resultado)
        espias["en_app"].assert_called_once_with(resultado)
        espias["a_musica"].assert_called_once_with(resultado)
        espias["copiar"].assert_called_once_with(resultado)
        espias["abrir_en_navegador"].assert_called_once_with(resultado)
        espias["ver_sitios"].assert_called_once_with()
        dialogo.Hide()

    def test_menu_de_lista_entra_a_la_vista(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo(abrir_en_app=mock.Mock(),
                                musica=mock.Mock())
        dialogo.Show()
        pagina = self._pagina_buscada(dialogo, items)
        espias = {n: mock.Mock() for n in (
            "como_audio", "como_video", "a_musica", "copiar",
            "abrir_en_navegador", "ver_sitios")}
        with mock.patch.multiple(pagina._acciones, **espias), \
                mock.patch.object(pagina, "_agregar_urls",
                                  return_value=1) as agregar, \
                mock.patch.object(pagina._escucha, "alternar"), \
                mock.patch.object(buscador_contenido, "contenido",
                                  return_value=_respuesta_contenido()), \
                mock.patch.object(buscador_contenido, "anunciar"):
            self._seleccionar_solo(pagina, 1)
            esperada = pagina._resultados[1]
            self._menu_disparado(pagina)
        self.assertTrue(pagina._vista.activa)
        agregar.assert_called_once_with(
            ["https://www.youtube.com/playlist?list=L"], titulo=None)
        espias["a_musica"].assert_called_once_with(esperada)
        dialogo.Hide()

    def test_menu_varios_solo_agrega_si_todos_bajan(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        pagina.lista.Select(0)
        pagina.lista.Select(1)
        menu_items = self._menu_items(pagina)
        por_texto = {item.GetItemLabel().replace("&", ""): item
                     for item in menu_items}
        for texto in ("Descargar", "Descargar como audio",
                      "Descargar como vídeo", "Ver sitios compatibles"):
            with self.subTest(texto=texto):
                self.assertTrue(por_texto[texto].IsEnabled())
        copiar = next(
            item for item in menu_items
            if item.GetItemLabel().replace("&", "").startswith("Copiar enlace"))
        self.assertFalse(copiar.IsEnabled())
        self.assertIn("elige uno", copiar.GetItemLabel())
        with mock.patch.object(pagina, "_agregar_urls",
                               return_value=2) as agregar, \
                mock.patch.object(buscador_acciones.webbrowser, "open"), \
                mock.patch.object(pagina._acciones,
                                  "como_audio") as como_audio, \
                mock.patch.object(pagina._acciones,
                                  "como_video") as como_video, \
                mock.patch.object(pagina._acciones,
                                  "ver_sitios") as ver_sitios, \
                mock.patch.object(pagina._acciones, "copiar") as copiar_spy, \
                mock.patch.object(pagina._acciones,
                                  "abrir_en_navegador") as navegador:
            etiquetas = self._menu_disparado(pagina)
        self.assertEqual(
            len(etiquetas),
            sum(not item.IsSeparator() for item in menu_items))
        agregar.assert_called_once_with(
            ["https://www.youtube.com/watch?v=v",
             "https://www.youtube.com/playlist?list=L"], titulo=None)
        ambos = [pagina._resultados[0], pagina._resultados[1]]
        como_audio.assert_called_once_with(ambos)
        como_video.assert_called_once_with(ambos)
        ver_sitios.assert_called_once_with()
        copiar_spy.assert_not_called()
        navegador.assert_not_called()

    def test_menu_de_un_canal_desactiva_las_descargas_con_su_motivo(self):
        items = [_resultado_canal()]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        pagina.lista.Select(0)
        menu_items = self._menu_items(pagina)
        for texto in ("Descargar", "Descargar como audio",
                      "Descargar como vídeo", "Escuchar"):
            with self.subTest(texto=texto):
                item = next(
                    it for it in menu_items
                    if it.GetItemLabel().replace("&", "").startswith(texto))
                self.assertFalse(item.IsEnabled())
                self.assertIn("no disponible para este tipo de resultado",
                              item.GetItemLabel())
        contenido = next(
            it for it in menu_items
            if it.GetItemLabel().replace("&", "").startswith("Ver contenido"))
        self.assertTrue(contenido.IsEnabled())

    def test_intro_con_dos_filas_agrega_y_avisa_los_rechazos(self):
        items = [_resultado_busqueda("v"), _resultado_canal()]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        pagina.lista.Select(0)
        pagina.lista.Select(1)
        with mock.patch.object(pagina, "_agregar_urls",
                               return_value=1) as agregar:
            self._intro(pagina)
        agregar.assert_called_once_with(
            ["https://www.youtube.com/watch?v=v"], titulo=None)
        dichos = [llamada.args[0]
                  for llamada in buscador_acciones.avisar.call_args_list]
        self.assertIn("Un canal no se puede agregar a la cola.", dichos)

    def test_el_boton_agrega_llama_a_la_misma_accion_que_el_menu(self):
        items = [_resultado_busqueda("v")]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        pagina.lista.Select(0)
        with mock.patch.object(pagina, "_on_agregar") as agregar:
            pagina.btn_descargar.GetEventHandler().ProcessEvent(
                wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                pagina.btn_descargar.GetId()))
            agregar.assert_called_once_with(None)
            agregar.reset_mock()
            self.assertTrue(pagina._lista_acciones.ejecutar("agregar"))
            agregar.assert_called_once_with(None)

    def test_intro_en_lista_entra_retroceso_vuelve_y_recupera(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = self._pagina_buscada(dialogo, items)
        with mock.patch.object(buscador_contenido, "contenido",
                               return_value=_respuesta_contenido()), \
                mock.patch.object(buscador_contenido,
                                  "anunciar") as anunciar_vista, \
                mock.patch.object(pagina, "_agregar_urls", return_value=1):
            self._seleccionar_solo(pagina, 1)
            self._intro(pagina)
        self.assertTrue(pagina._vista.activa)
        self.assertEqual(pagina.lista.GetItemCount(), 2)
        self.assertEqual(pagina.lista.GetItemText(0, 0), "Título a")
        self.assertEqual(wx.Window.FindFocus(), pagina.lista)
        self.assertEqual(pagina.lista.GetFirstSelected(), 0)
        self.assertTrue(pagina.btn_volver.IsShown())
        self.assertTrue(pagina.btn_todo.IsShown())
        pagina.Layout()
        wx.SafeYield()
        retorno = rect_visible(pagina.btn_volver)
        tabla = rect_visible(pagina.lista)
        formato = rect_visible(pagina.selector_formato.cho_formato)
        self.assertLess(retorno.y + retorno.height, tabla.y)
        self.assertLess(tabla.y + tabla.height, formato.y)
        orden = [pagina.btn_volver, pagina.btn_todo, pagina.lista,
                 pagina.btn_mas, pagina.txt_detalles,
                 pagina.selector_formato.cho_formato,
                 pagina.selector_formato.cho_calidad,
                 pagina.btn_descargar]
        for actual, esperado in zip(orden, orden[1:]):
            with self.subTest(con_vista=actual.GetName()):
                actual.SetFocus()
                self.assertTrue(actual.Navigate())
                self.assertIs(wx.Window.FindFocus(), esperado)
        dichos = [llamada.args[0]
                  for llamada in anunciar_vista.call_args_list]
        self.assertIn("Una lista: 2 vídeos", dichos)
        pagina.lista.SetFocus()
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.KeyCode = wx.WXK_BACK
        pagina.lista.GetEventHandler().ProcessEvent(evento)
        self.assertFalse(pagina._vista.activa)
        self.assertEqual(pagina.lista.GetItemCount(), 2)
        self.assertEqual(pagina.lista.GetItemText(1, 0), "Título l")
        self.assertEqual(pagina.lista.GetFirstSelected(), 1)
        self.assertEqual(wx.Window.FindFocus(), pagina.lista)
        self.assertFalse(pagina.btn_volver.IsShown())
        self.assertFalse(pagina.btn_todo.IsShown())
        dialogo.Hide()

    def test_entrar_al_contenido_vacia_lista_y_pieza_antes_de_la_tanda(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        self.assertEqual(pagina._lista_acciones.indices(), [0])
        with mock.patch.object(
                buscador_tandas.diagnostico, "crear_hilo",
                side_effect=lambda *args, **kwargs: _NoCorre()):
            pagina._entrar_en_contenido(
                "https://www.youtube.com/playlist?list=L")
        self.assertEqual(pagina.lista.GetItemCount(), 0)
        self.assertEqual(pagina._lista_acciones.indices(), [])
        menu = pagina._lista_acciones._construir_menu()
        self.addCleanup(menu.Destroy)
        items_menu = list(menu.GetMenuItems())
        self.assertFalse(any(item.IsEnabled() for item in items_menu[:-1]))
        self.assertTrue(items_menu[-1].IsEnabled())

    def test_vista_de_contenido_pide_mas_y_declara_su_motivo(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        url = "https://www.youtube.com/playlist?list=L"
        primera = busqueda_youtube.RespuestaBusqueda(
            [_resultado_busqueda("a")], "", True, "Una lista", 2)
        segunda = busqueda_youtube.RespuestaBusqueda(
            [_resultado_busqueda("b")], "", False, "Una lista", 2)
        with mock.patch.object(buscador_contenido, "contenido",
                               return_value=primera) as contenido, \
                mock.patch.object(buscador_contenido, "anunciar"):
            self._seleccionar_solo(pagina, 1)
            pagina._on_activar(None)
            self.assertTrue(pagina._vista.activa)
            self.assertTrue(pagina.btn_mas.IsEnabled())
            self.assertEqual(pagina.btn_mas.GetLabel(), "Mostrar &más")
            contenido.return_value = segunda
            pagina._on_mas(None)
            self.assertEqual(pagina.btn_mas.GetLabel(),
                             "Mostrar &más (no hay más resultados)")
            descargas_buscador.anunciar.reset_mock()
            pagina._on_mas(None)
        self.assertEqual(contenido.call_args.args, (url, 21, 20))
        self.assertEqual(contenido.call_count, 2)
        descargas_buscador.anunciar.assert_called_once_with(
            "No hay más resultados.")
        self.assertTrue(pagina.btn_mas.IsEnabled())

    def test_contenido_sin_total_anuncia_solo_el_titulo(self):
        items = [_resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = self._pagina_buscada(dialogo, items)
        respuesta = busqueda_youtube.RespuestaBusqueda(
            [_resultado_busqueda("a")], "", False, "YouTube - Videos", 0)
        with mock.patch.object(buscador_contenido, "contenido",
                               return_value=respuesta), \
                mock.patch.object(buscador_contenido,
                                  "anunciar") as anunciar_vista, \
                mock.patch.object(pagina, "_agregar_urls", return_value=1):
            self._seleccionar_solo(pagina, 0)
            pagina._on_activar(None)
        dichos = [llamada.args[0]
                  for llamada in anunciar_vista.call_args_list]
        self.assertIn("YouTube - Videos", dichos)
        for dicho in dichos:
            self.assertNotIn("0 vídeos", dicho)
        dialogo.Hide()

    def _sonidos(self, sonido):
        return [llamada.args[0] for llamada in sonido.call_args_list]

    def test_vista_suena_iniciada_y_resultados(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        with mock.patch.object(buscador_tandas._snd,
                               "reproducir") as sonido, \
                mock.patch.object(buscador_contenido, "anunciar"):
            pagina = self._pagina_buscada(dialogo, items)
            with mock.patch.object(buscador_contenido, "contenido",
                                    return_value=_respuesta_contenido()):
                self._seleccionar_solo(pagina, 1)
                pagina._on_activar(None)
        self.assertEqual(
            self._sonidos(sonido),
            ["busqueda_iniciada", "busqueda_resultados",
             "busqueda_iniciada", "busqueda_resultados"])

    def test_vista_con_error_suena_fallida(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        with mock.patch.object(buscador_tandas._snd,
                               "reproducir") as sonido, \
                mock.patch.object(buscador_contenido, "anunciar"):
            pagina = self._pagina_buscada(dialogo, items)
            with mock.patch.object(
                    buscador_contenido, "contenido",
                    return_value=_respuesta_busqueda(
                        [], error="Falla la red")):
                self._seleccionar_solo(pagina, 1)
                pagina._on_activar(None)
        self.assertEqual(
            self._sonidos(sonido),
            ["busqueda_iniciada", "busqueda_resultados",
             "busqueda_iniciada", "busqueda_fallida"])

    def test_vista_vacia_anuncia_sin_resultados(self):
        items = [_resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        vacia = busqueda_youtube.RespuestaBusqueda(
            [], "", False, "Una lista", 0)
        with mock.patch.object(buscador_tandas._snd,
                               "reproducir") as sonido, \
                mock.patch.object(buscador_contenido, "contenido",
                                   return_value=vacia), \
                mock.patch.object(buscador_contenido,
                                   "anunciar") as anunciar_vista:
            pagina = self._pagina_buscada(dialogo, items)
            self._seleccionar_solo(pagina, 0)
            pagina._on_activar(None)
        dichos = [llamada.args[0]
                  for llamada in anunciar_vista.call_args_list]
        self.assertIn("Sin resultados", dichos)
        for dicho in dichos:
            self.assertNotIn("0 vídeos", dicho)
        self.assertEqual(
            self._sonidos(sonido)[-2:],
            ["busqueda_iniciada", "busqueda_sin_resultados"])

    def test_volver_con_boton_recupera_la_lista(self):
        items = [_resultado_busqueda("v"), _resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = self._pagina_buscada(dialogo, items)
        with mock.patch.object(buscador_contenido, "contenido",
                               return_value=_respuesta_contenido()), \
                mock.patch.object(buscador_contenido, "anunciar"), \
                mock.patch.object(pagina, "_agregar_urls", return_value=1):
            self._seleccionar_solo(pagina, 1)
            self._intro(pagina)
        self.assertTrue(pagina._vista.activa)
        pagina.btn_volver.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, pagina.btn_volver.GetId()))
        self.assertFalse(pagina._vista.activa)
        self.assertEqual(pagina.lista.GetItemCount(), 2)
        self.assertEqual(pagina.lista.GetFirstSelected(), 1)
        dialogo.Hide()

    def test_agregar_sobre_lista_agrega_entera(self):
        items = [_resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        pagina.lista.Select(0)
        with mock.patch.object(pagina, "_agregar_urls",
                               return_value=1) as agregar:
            pagina._on_agregar(None)
        agregar.assert_called_once_with(
            ["https://www.youtube.com/playlist?list=L"], titulo=None)

    def test_pegar_lista_entra_sin_encolar(self):
        self._buscar([])
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        with mock.patch.object(pagina, "_agregar_urls") as agregar, \
                mock.patch.object(buscador_contenido, "contenido",
                                  return_value=_respuesta_contenido()), \
                mock.patch.object(buscador_contenido, "anunciar"):
            pagina.campo.SetValue("https://www.youtube.com/playlist?list=PL1")
            pagina._on_buscar(None)
        agregar.assert_not_called()
        self.assertTrue(pagina._vista.activa)
        self.assertFalse(pagina.btn_volver.IsShown())
        self.assertTrue(pagina.btn_todo.IsShown())

    def test_pegar_video_encola_sin_entrar(self):
        self._buscar([])
        dialogo = self._dialogo()
        pagina = dialogo.pagina_buscador
        with mock.patch.object(pagina, "_agregar_urls",
                               return_value=1) as agregar:
            pagina.campo.SetValue("https://www.youtube.com/watch?v=abc")
            pagina._on_buscar(None)
        agregar.assert_called_once_with(["https://www.youtube.com/watch?v=abc"])
        self.assertFalse(pagina._vista.activa)

    def test_boton_todo_encola_la_lista(self):
        items = [_resultado_lista()]
        self._buscar(items)
        dialogo = self._dialogo()
        dialogo.Show()
        pagina = self._pagina_buscada(dialogo, items)
        with mock.patch.object(buscador_contenido, "contenido",
                               return_value=_respuesta_contenido()), \
                mock.patch.object(buscador_contenido, "anunciar"), \
                mock.patch.object(pagina, "_agregar_urls", return_value=1):
            self._seleccionar_solo(pagina, 0)
            pagina._on_activar(None)
        with mock.patch.object(gui_descargas.cfg,
                               "guardar_opciones_descarga"), \
                mock.patch.object(dialogo._gestor, "encolar") as encolar, \
                mock.patch.object(buscador_acciones, "anunciar"):
            pagina.btn_todo.GetEventHandler().ProcessEvent(
                wx.CommandEvent(wx.EVT_BUTTON.typeId, pagina.btn_todo.GetId()))
        encolar.assert_called_once()
        self.assertEqual(encolar.call_args.args[0],
                         "https://www.youtube.com/playlist?list=L")
        dialogo.Hide()

    def test_menu_con_tecla_y_con_texto(self):
        items = [_resultado_busqueda("v")]
        self._buscar(items)
        dialogo = self._dialogo()
        pagina = self._pagina_buscada(dialogo, items)
        pagina.lista.Select(0)

        def popup_con(codigo, mayus=False):
            pagina._lista_acciones._ultimo_menu = None
            evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
            evento.KeyCode = codigo
            evento.SetShiftDown(mayus)
            with mock.patch.object(pagina.lista, "PopupMenu") as popup:
                pagina.lista.GetEventHandler().ProcessEvent(evento)
            return popup

        popup_con(wx.WXK_WINDOWS_MENU).assert_called_once()
        popup_con(wx.WXK_F10, mayus=True).assert_called_once()
        pagina._lista_acciones._ultimo_menu = None
        with mock.patch.object(pagina.lista, "PopupMenu") as popup:
            pagina._lista_acciones._al_contexto(None)
        popup.assert_called_once()

    def test_agregar_urls_con_no_solo_los_nuevos(self):
        vieja1 = "https://www.youtube.com/watch?v=una"
        vieja2 = "https://www.youtube.com/watch?v=dos"
        nueva = "https://www.youtube.com/watch?v=nueva"
        entradas = [
            {"id": "una", "nombre": "una.mp4",
             "fecha": "2026-10-29T08:00:00", "estado": "completado",
             "url": vieja1, "carpeta": "", "ruta": ""},
            {"id": "dos", "nombre": "dos.mp4",
             "fecha": "2026-10-29T08:00:00", "estado": "completado",
             "url": vieja2, "carpeta": "", "ruta": ""},
        ]
        dialogo = self._dialogo(entradas)
        with mock.patch.object(gui_descargas.cfg,
                               "guardar_opciones_descarga"), \
                mock.patch.object(dialogo._gestor, "encolar") as encolar, \
                mock.patch.object(gui_descargas.confirmar, "preguntar",
                                  return_value=False) as caja, \
                mock.patch.object(gui_descargas, "anunciar"):
            agregados = dialogo.agregar_urls([vieja1, vieja2, nueva])
        self.assertEqual(
            caja.call_args.args[1],
            "2 ya están en el historial. ¿Agregar de todos modos?")
        self.assertEqual(caja.call_args.args[3], "&Agregar todos")
        self.assertEqual(caja.call_args.args[4], "Solo los &nuevos")
        encolar.assert_called_once()
        self.assertEqual(encolar.call_args.args[0], nueva)
        self.assertEqual(agregados, 1)

    def test_agregar_urls_formato_audio_encola_y_restaura(self):
        dialogo = self._dialogo()
        fijas = {"formato": "mp4", "bitrate": 192, "resolucion": 0,
                 "carpeta": "/tmp", "enumerar": False}
        selector = dialogo.pagina_buscador.selector_formato
        formato_visto = selector.cho_formato.GetSelection()
        with mock.patch.object(gui_descargas.cfg,
                               "guardar_opciones_descarga"), \
                mock.patch.object(dialogo, "_opciones_actuales",
                                  return_value=dict(fijas)), \
                mock.patch.object(dialogo._gestor, "encolar") as encolar, \
                mock.patch.object(gui_descargas, "anunciar"):
            vistos = []
            original = dialogo._gestor.set_opciones

            def espiar(op):
                vistos.append(dict(op).get("formato"))
                return original(op)

            with mock.patch.object(dialogo._gestor, "set_opciones",
                                   side_effect=espiar):
                agregados = dialogo.agregar_urls(
                    ["https://youtu.be/abc"], formato="audio")
        self.assertEqual(agregados, 1)
        encolar.assert_called_once()
        self.assertEqual(vistos, ["audio_original", "mp4"])
        self.assertEqual(dialogo._gestor._opciones["formato"], "mp4")
        self.assertEqual(selector.cho_formato.GetSelection(), formato_visto)

    def test_agregar_urls_formato_diccionario_encola_exacto_y_restaura(self):
        dialogo = self._dialogo()
        selector = dialogo.pagina_buscador.selector_formato
        formato_visto = selector.cho_formato.GetSelection()
        calidad_vista = selector.cho_calidad.GetSelection()
        exacto = {"formato": "exacto", "selector": "299+140",
                  "contenedor": "mp4"}
        with mock.patch.object(gui_descargas.cfg,
                               "guardar_opciones_descarga"), \
                mock.patch.object(dialogo._gestor, "encolar") as encolar, \
                mock.patch.object(gui_descargas, "anunciar"):
            vistos = []
            original = dialogo._gestor.set_opciones

            def espiar(op):
                vistos.append(dict(op))
                return original(op)

            with mock.patch.object(dialogo._gestor, "set_opciones",
                                   side_effect=espiar):
                agregados = dialogo.agregar_urls(
                    ["https://youtu.be/abc"], formato=dict(exacto),
                    titulo="Mi vídeo")
        self.assertEqual(agregados, 1)
        encolar.assert_called_once()
        self.assertEqual(vistos[0].get("formato"), "exacto")
        self.assertEqual(vistos[0].get("selector"), "299+140")
        self.assertEqual(dialogo._gestor._opciones["formato"], "mp4")
        self.assertEqual(selector.cho_formato.GetSelection(), formato_visto)
        self.assertEqual(selector.cho_calidad.GetSelection(), calidad_vista)

    def test_abrir_en_app_cierra_antes_de_llamar(self):
        callback = mock.Mock()
        dialogo = self._dialogo(abrir_en_app=callback)
        with mock.patch.object(gui_descargas.wx, "CallAfter") as call_after:
            dialogo._al_abrir_en_app("https://youtu.be/x")
        self.assertFalse(dialogo._alive)
        callback.assert_not_called()
        call_after.assert_called_once_with(callback, "https://youtu.be/x")


class _MusicaFalsa:
    """Doble del control de música: anota lo que el buscador le pide."""

    def __init__(self, suena=False):
        self.suena = suena
        self.reproducidos = []
        self.agregados = []
        self.pausas = 0

    def suena_enlace(self, url):
        return self.suena

    def reproducir_ahora(self, temas):
        self.reproducidos.append(tuple(temas))

    def agregar_enlace(self, url):
        self.agregados.append(url)

    def reproducir_o_pausar(self):
        self.pausas += 1

    def detener(self):
        raise AssertionError("la navegación no debe detener la música")


class _ListaFalsa:
    def __init__(self, indice=0):
        self.indice = indice

    def GetFocusedItem(self):
        return self.indice


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestEscuchaPrevia(BaseMenuYVistaBuscador):
    """Escuchar un resultado del buscador desde la música."""

    def test_p1_espacio_reproduce_el_tema_sin_leer_el_enlace(self):
        musica = _MusicaFalsa()
        resultado = _resultado_busqueda("v")
        self.assertTrue(self._teclear(resultado, musica))
        self.assertEqual(musica.reproducidos,
                         [(Tema(resultado.url, resultado.titulo),)])
        self.assertEqual(musica.pausas, 0)

    def test_p2_el_mismo_video_pausa_o_reanuda(self):
        musica = _MusicaFalsa(suena=True)
        resultado = _resultado_busqueda("v")
        self.assertTrue(self._teclear(resultado, musica))
        self.assertEqual(musica.pausas, 1)
        self.assertEqual(musica.reproducidos, [])

    def test_p4_no_escuchable_o_sin_musica_avisa_con_error(self):
        anunciar, sonido = self._espias()
        casos = [
            ("canal", _resultado_canal(), _MusicaFalsa()),
            ("lista", _resultado_lista(), _MusicaFalsa()),
            ("directo", _resultado_busqueda("d", directo=True), _MusicaFalsa()),
            ("programado", _resultado_busqueda("p", programado=True),
             _MusicaFalsa()),
            ("sin música", _resultado_busqueda("v"), None),
        ]
        for nombre, resultado, musica in casos:
            with self.subTest(caso=nombre):
                self._teclear(resultado, musica)
                anunciar.assert_called_once_with(
                    "Este resultado no se puede escuchar.")
                sonido.assert_called_once_with("error")
                if musica is not None:
                    self.assertEqual(musica.reproducidos, [])
                    self.assertEqual(musica.pausas, 0)
                anunciar.reset_mock()
                sonido.reset_mock()

    def test_p5_navegar_no_toca_la_musica(self):
        items = [_resultado_busqueda("a"), _resultado_busqueda("b")]
        musica = _MusicaFalsa()
        dialogo, pagina = self._pagina_buscada_con_musica(
            items, musica=musica)
        dialogo.Show()
        pagina.lista.Focus(0)
        self.assertTrue(pagina._escucha.al_teclear(
            self._evento_espacio(), pagina.lista, pagina._resultados))
        pagina.lista.Focus(1)
        pagina._on_elegir(None)
        dialogo.pestanas.SetSelection(1)
        pagina.campo.SetValue("otra")
        pagina._on_buscar(None)
        with mock.patch.object(buscador_contenido, "contenido",
                               return_value=_respuesta_contenido()), \
                mock.patch.object(buscador_contenido, "anunciar"):
            pagina._entrar_en_contenido(pagina._resultados[0].url)
            pagina._vista.volver()
        dialogo._soltar()
        dialogo.Hide()
        self.assertEqual(
            musica.reproducidos,
            [(Tema(items[0].url, items[0].titulo),)])
        self.assertEqual(musica.pausas, 0)

    def test_p6_modificadores_dejan_pasar_y_sin_fila_avisa(self):
        musica = _MusicaFalsa()
        resultado = _resultado_busqueda("v")
        for modificador in ("ctrl", "mayus", "alt"):
            with self.subTest(modificador=modificador):
                buscador = buscador_escucha.EscuchaBuscador(musica)
                evento = self._evento_espacio(**{modificador: True})
                self.assertFalse(buscador.al_teclear(
                    evento, _ListaFalsa(0), [resultado]))
                self.assertEqual(musica.reproducidos, [])
        anunciar, sonido = self._espias()
        buscador = buscador_escucha.EscuchaBuscador(musica)
        self.assertTrue(buscador.al_teclear(
            self._evento_espacio(), _ListaFalsa(0), []))
        anunciar.assert_called_once_with("Selecciona un resultado.")
        sonido.assert_called_once_with("error")

    def test_el_foco_se_queda_en_la_lista(self):
        items = [_resultado_busqueda("a"), _resultado_busqueda("b")]
        musica = _MusicaFalsa()
        dialogo, pagina = self._pagina_buscada_con_musica(
            items, musica=musica)
        dialogo.Show()
        pagina.lista.SetFocus()
        self.assertTrue(pagina._escucha.al_teclear(
            self._evento_espacio(), pagina.lista, pagina._resultados))
        self.assertIs(wx.Window.FindFocus(), pagina.lista)
        self.assertEqual(
            musica.reproducidos,
            [(Tema(items[0].url, items[0].titulo),)])
        dialogo.Hide()

    def test_el_menu_escuchar_llega_a_alternar(self):
        items = [_resultado_busqueda("v")]
        musica = _MusicaFalsa()
        _dialogo, pagina = self._pagina_buscada_con_musica(
            items, musica=musica)
        pagina.lista.Select(0)
        menu = pagina._lista_acciones._construir_menu()
        try:
            for it in menu.GetMenuItems():
                if it.GetItemLabel().replace("&", "").startswith("Escuchar"):
                    menu.ProcessEvent(wx.CommandEvent(
                        wx.EVT_MENU.typeId, it.GetId()))
        finally:
            menu.Destroy()
        self.assertEqual(
            musica.reproducidos,
            [(Tema(items[0].url, items[0].titulo),)])


class TestLetrasMenuBuscador(unittest.TestCase):

    def test_letras_del_menu_no_se_repiten(self):
        from tests.letras_acceso import _letra_de_acceso
        letras = {}
        for opcion, etiqueta in buscador_acciones.textos().items():
            with self.subTest(opcion=opcion):
                letra = _letra_de_acceso(etiqueta)
                self.assertIsNotNone(letra, etiqueta)
                self.assertNotIn(letra, letras, etiqueta)
                letras[letra] = etiqueta


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestLetrasMenuBuscadorEnIngles(TestLetrasMenuBuscador):
    # Gemela en inglés: repite la prueba sin copiarla.

    @classmethod
    def setUpClass(cls):
        from tests.letras_acceso import ingles
        cls._ingles = ingles()
        cls._ingles.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls._ingles.__exit__(None, None, None)
        del cls._ingles


class TestSonidosDeDescarga(unittest.TestCase):
    """Cada aviso del gestor suena con su sonido propio. Sin ventanas."""

    def setUp(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0
        self._n = 0
        for parche in (
                mock.patch.object(gui_descargas.historial_descargas,
                                   "cargar", return_value=[]),
                mock.patch.object(gui_descargas.historial_descargas,
                                   "guardar"),
                mock.patch.object(gui_descargas, "anunciar")):
            parche.start()
            self.addCleanup(parche.stop)
        parche_sonido = mock.patch.object(gui_descargas._snd, "reproducir")
        self._sonido = parche_sonido.start()
        self.addCleanup(parche_sonido.stop)

    def tearDown(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0

    def _item(self):
        self._n += 1
        return descargas.ItemDescarga(
            f"item-{self._n}", "https://www.youtube.com/watch?v=abc",
            "video", nombre="video.mp4", carpeta="C:/Descargas")

    def test_cada_fin_suena_con_su_sonido(self):
        casos = [("completado", "", "descarga_completada"),
                 ("parcial", "1 de 2 vídeos", "descarga_parcial"),
                 ("error", "sin espacio", "descarga_fallida"),
                 ("cancelado", "", "descarga_cancelada")]
        for estado, mensaje, esperado in casos:
            with self.subTest(estado=estado):
                self._sonido.reset_mock()
                item = self._item()
                gui_descargas._fin_descarga_en_gui(
                    estado, mensaje, item.nombre, item)
                self._sonido.assert_called_once_with(esperado)

    def test_el_fin_con_gestor_cerrado_no_lo_abre(self):
        self.assertFalse(hasattr(gui_descargas, "_abrir_gestor_si_cerrado"))
        with mock.patch.object(gui_descargas, "abrir") as abrir:
            item = self._item()
            gui_descargas._fin_descarga_en_gui(
                "completado", "", item.nombre, item)
        abrir.assert_not_called()

    def test_al_descargar_suena_la_iniciada_sin_dialogo_abierto(self):
        self.assertIsNone(gui_descargas._dialogo_activo)
        item = self._item()
        gui_descargas._fin_descarga_en_gui("descargando", "", "x", item)
        self._sonido.assert_called_once_with("descarga_iniciada")
        self.assertNotIn(item.id, gui_descargas._registrados)

    def test_procesando_suena_sin_anunciar_ni_registrar(self):
        item = self._item()
        antes = gui_descargas._finales_seguidos
        with mock.patch.object(gui_descargas, "anunciar") as anunciar:
            gui_descargas._fin_descarga_en_gui(
                "procesando", "", item.nombre, item)
        self._sonido.assert_called_once_with("descarga_procesando")
        anunciar.assert_not_called()
        self.assertNotIn(item.id, gui_descargas._registrados)
        self.assertEqual(gui_descargas._finales_seguidos, antes)


class TestAnunciarAgregados(unittest.TestCase):
    """Cada agregado a la cola suena con su sonido propio. Sin ventanas."""

    def test_texto_uno_con_turno_y_titulo(self):
        self.assertEqual(
            buscador_acciones.texto_agregados(1, "Mi vídeo", True),
            "Descargando: Mi vídeo")

    def test_texto_uno_sin_turno_y_titulo(self):
        self.assertEqual(
            buscador_acciones.texto_agregados(1, "Mi vídeo", False),
            "En cola: Mi vídeo")

    def test_texto_uno_sin_titulo(self):
        self.assertEqual(
            buscador_acciones.texto_agregados(1, None, True), "Descargando")
        self.assertEqual(
            buscador_acciones.texto_agregados(1, None, False), "En cola")

    def test_texto_varios(self):
        self.assertEqual(
            buscador_acciones.texto_agregados(3, None, True),
            "3 descargas agregadas")

    def test_sin_entradas_no_suena_ni_anuncia(self):
        with mock.patch.object(buscador_acciones, "avisar") as avisar:
            buscador_acciones.anunciar_agregados(0)
        avisar.assert_not_called()

    def test_uno_suena_encolada(self):
        with mock.patch.object(buscador_acciones, "avisar") as avisar:
            buscador_acciones.anunciar_agregados(1, "Mi vídeo", True)
        avisar.assert_called_once_with("Descargando: Mi vídeo",
                                       "descarga_encolada")

    def test_uno_sin_turno_suena_encolada(self):
        with mock.patch.object(buscador_acciones, "avisar") as avisar:
            buscador_acciones.anunciar_agregados(1, "Mi vídeo", False)
        avisar.assert_called_once_with("En cola: Mi vídeo",
                                       "descarga_encolada")

    def test_varios_suenan_encolada(self):
        with mock.patch.object(buscador_acciones, "avisar") as avisar:
            buscador_acciones.anunciar_agregados(3)
        avisar.assert_called_once_with("3 descargas agregadas",
                                       "descarga_encolada")


class TestFinDeCola(unittest.TestCase):
    """El fin de la cola suena y se anuncia una sola vez. Sin ventanas."""

    def setUp(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0
        self._n = 0
        for parche in (
                mock.patch.object(gui_descargas.historial_descargas,
                                   "cargar", return_value=[]),
                mock.patch.object(gui_descargas.historial_descargas,
                                   "guardar")):
            parche.start()
            self.addCleanup(parche.stop)
        parche_sonido = mock.patch.object(gui_descargas._snd, "reproducir")
        self._sonido = parche_sonido.start()
        self.addCleanup(parche_sonido.stop)
        parche_anunciar = mock.patch.object(gui_descargas, "anunciar")
        self._anunciar = parche_anunciar.start()
        self.addCleanup(parche_anunciar.stop)
        parche_ofrecer = mock.patch.object(gui_descargas, "ofrecer_carpeta")
        parche_ofrecer.start()
        self.addCleanup(parche_ofrecer.stop)

    def tearDown(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0

    def _item(self, nombre, estado="descargando"):
        self._n += 1
        return descargas.ItemDescarga(
            f"cola-{self._n}",
            f"https://www.youtube.com/watch?v=cola{self._n}",
            "video", estado=estado, nombre=nombre, carpeta="C:/Descargas")

    def _con_cola(self, items):
        parche = mock.patch.object(gui_descargas, "gestor")
        gestor_mock = parche.start()
        self.addCleanup(parche.stop)
        gestor_mock.return_value.lista.return_value = items

    def test_cola_de_dos_con_ultimo_completado_suena_cola_y_anuncia_una_vez(
            self):
        primero = self._item("uno.mp4", estado="completado")
        segundo = self._item("dos.mp4", estado="descargando")
        self._con_cola([primero, segundo])
        gui_descargas._fin_descarga_en_gui(
            "completado", "", primero.nombre, primero)
        self._sonido.assert_called_once_with("descarga_completada")
        self._anunciar.assert_called_once_with(
            "Descarga completada: uno.mp4")
        self._sonido.reset_mock()
        self._anunciar.reset_mock()
        segundo.estado = "completado"
        gui_descargas._fin_descarga_en_gui(
            "completado", "", segundo.nombre, segundo)
        self._sonido.assert_called_once_with("cola_descargas_terminada")
        self._anunciar.assert_called_once_with(
            "Descarga completada: dos.mp4. Cola de descargas terminada")
        self.assertEqual(gui_descargas._finales_seguidos, 0)

    def test_cola_de_dos_con_error_final_suena_fallo_y_anuncia_cola(self):
        primero = self._item("uno.mp4", estado="completado")
        segundo = self._item("dos.mp4", estado="descargando")
        self._con_cola([primero, segundo])
        gui_descargas._fin_descarga_en_gui(
            "completado", "", primero.nombre, primero)
        segundo.estado = "error"
        self._sonido.reset_mock()
        self._anunciar.reset_mock()
        gui_descargas._fin_descarga_en_gui(
            "error", "sin espacio", segundo.nombre, segundo)
        self._sonido.assert_called_once_with("descarga_fallida")
        self._anunciar.assert_called_once_with(
            "Error en la descarga: sin espacio. Cola de descargas terminada")
        self.assertEqual(gui_descargas._finales_seguidos, 0)

    def test_una_sola_descarga_no_nombra_la_cola(self):
        unico = self._item("uno.mp4", estado="completado")
        self._con_cola([unico])
        gui_descargas._fin_descarga_en_gui(
            "completado", "", unico.nombre, unico)
        self._sonido.assert_called_once_with("descarga_completada")
        self._anunciar.assert_called_once_with(
            "Descarga completada: uno.mp4")

    def test_dos_descargas_separadas_no_nombran_la_cola(self):
        for nombre in ("uno.mp4", "dos.mp4"):
            unico = self._item(nombre, estado="completado")
            self._con_cola([unico])
            self._sonido.reset_mock()
            self._anunciar.reset_mock()
            gui_descargas._fin_descarga_en_gui(
                "completado", "", unico.nombre, unico)
            with self.subTest(descarga=nombre):
                self._sonido.assert_called_once_with("descarga_completada")
                self._anunciar.assert_called_once_with(
                    f"Descarga completada: {nombre}")
        self.assertEqual(gui_descargas._finales_seguidos, 0)

    def test_dos_colas_seguidas_suenan_cola_cada_vez(self):
        for nombres in (("uno.mp4", "dos.mp4"), ("tres.mp4", "cuatro.mp4")):
            primero = self._item(nombres[0], estado="completado")
            segundo = self._item(nombres[1], estado="descargando")
            self._con_cola([primero, segundo])
            gui_descargas._fin_descarga_en_gui(
                "completado", "", primero.nombre, primero)
            segundo.estado = "completado"
            self._sonido.reset_mock()
            self._anunciar.reset_mock()
            gui_descargas._fin_descarga_en_gui(
                "completado", "", segundo.nombre, segundo)
            with self.subTest(cola=nombres):
                self._sonido.assert_called_once_with(
                    "cola_descargas_terminada")
                self.assertIn(
                    "Cola de descargas terminada",
                    self._anunciar.call_args.args[0])
        self.assertEqual(gui_descargas._finales_seguidos, 0)
        solo = self._item("sola.mp4", estado="completado")
        self._con_cola([solo])
        self._sonido.reset_mock()
        self._anunciar.reset_mock()
        gui_descargas._fin_descarga_en_gui(
            "completado", "", solo.nombre, solo)
        self._sonido.assert_called_once_with("descarga_completada")
        self._anunciar.assert_called_once_with(
            "Descarga completada: sola.mp4")


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestOfrecerCarpetaAlTerminar(unittest.TestCase):
    """La pregunta de abrir la carpeta al terminar la cola. Sin ventanas."""

    def setUp(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0
        gui_descargas._carpeta_a_ofrecer = ""
        self._n = 0
        self._preguntar = False
        self._carpeta_guardada = "C:/Base"
        self._respuesta = wx.NO
        self._existe = True
        parches = (
            mock.patch.object(gui_descargas.historial_descargas, "cargar",
                              return_value=[]),
            mock.patch.object(gui_descargas.historial_descargas, "guardar"),
            mock.patch.object(gui_descargas, "anunciar"),
            mock.patch.object(gui_descargas._snd, "reproducir"),
            mock.patch.object(gui_descargas, "gestor"),
            mock.patch("guyrapu.core.config.obtener_opciones_descarga",
                       side_effect=self._opciones),
            mock.patch.object(descargas_acciones.wx, "CallLater"),
            mock.patch.object(descargas_acciones.confirmar, "preguntar",
                              side_effect=lambda *a, **k: self._respuesta == wx.YES),
            mock.patch.object(descargas_acciones.os, "startfile"),
            mock.patch.object(descargas_acciones.os.path, "exists",
                              side_effect=lambda _ruta: self._existe),
            mock.patch.object(descargas_acciones, "anunciar"),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self._gestor = gui_descargas.gestor.return_value
        self._mensaje = descargas_acciones.confirmar.preguntar
        self._programada = descargas_acciones.wx.CallLater
        self._inicio = descargas_acciones.os.startfile
        self._anuncio = descargas_acciones.anunciar
        self._sonido = gui_descargas._snd.reproducir

    def tearDown(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0
        gui_descargas._carpeta_a_ofrecer = ""

    def _opciones(self):
        return {"preguntar_al_terminar": self._preguntar,
                "carpeta": self._carpeta_guardada}

    def _item(self, nombre, estado="descargando", carpeta="C:/Descargas"):
        self._n += 1
        return descargas.ItemDescarga(
            f"aviso-{self._n}",
            f"https://www.youtube.com/watch?v=aviso{self._n}",
            "video", estado=estado, nombre=nombre, carpeta=carpeta)

    def _con_cola(self, items):
        self._gestor.lista.return_value = items

    def _fin(self, item, estado="completado", mensaje=""):
        item.estado = estado
        gui_descargas._fin_descarga_en_gui(estado, mensaje, item.nombre, item)

    def _abrir_la_pregunta(self):
        """Corre lo que CallLater dejó programado, como a los dos segundos."""
        llamada = self._programada.call_args
        self.assertIsNotNone(llamada, "no se programó la pregunta")
        self.assertEqual(llamada.args[0], 2000)
        llamada.args[1](*llamada.args[2:])

    def test_una_sola_completada_pregunta(self):
        self._preguntar = True
        unico = self._item("uno.mp4")
        self._con_cola([unico])
        self._fin(unico)
        self._abrir_la_pregunta()
        self._mensaje.assert_called_once_with(
            None, "Descargas terminadas. ¿Abrir la carpeta?",
            "Administrador de descargas", "&Abrir carpeta", "Ahora &no",
            predeterminado_si=True)

    def test_dos_completadas_preguntan_una_vez_al_final(self):
        self._preguntar = True
        primera = self._item("uno.mp4", carpeta="C:/Uno")
        segunda = self._item("dos.mp4", carpeta="C:/Dos")
        self._con_cola([primera, segunda])
        self._fin(primera)
        self._programada.assert_not_called()
        segunda.estado = "completado"
        self._fin(segunda)
        self.assertEqual(self._programada.call_count, 1)
        self._abrir_la_pregunta()
        self._mensaje.assert_called_once()

    def test_la_pregunta_llega_dos_segundos_despues_del_aviso(self):
        self._preguntar = True
        unico = self._item("uno.mp4")
        self._con_cola([unico])
        self._fin(unico)
        self._programada.assert_called_once()
        self.assertEqual(self._programada.call_args.args[0], 2000)
        self._mensaje.assert_not_called()
        self._sonido.assert_called_once_with("descarga_completada")
        gui_descargas.anunciar.assert_called_once_with(
            "Descarga completada: uno.mp4")
        self._abrir_la_pregunta()
        self._mensaje.assert_called_once()

    def test_solo_errores_no_preguntan(self):
        self._preguntar = True
        primera = self._item("uno.mp4", estado="error")
        segunda = self._item("dos.mp4")
        self._con_cola([primera, segunda])
        self._fin(primera, "error", "sin espacio")
        segunda.estado = "error"
        self._fin(segunda, "error", "sin espacio")
        self._programada.assert_not_called()

    def test_error_despues_de_completada_pregunta_por_la_completada(self):
        self._preguntar = True
        self._respuesta = wx.YES
        primera = self._item("uno.mp4", carpeta="C:/Uno")
        segunda = self._item("dos.mp4")
        self._con_cola([primera, segunda])
        self._fin(primera)
        segunda.estado = "error"
        self._fin(segunda, "error", "sin espacio")
        self._abrir_la_pregunta()
        self._inicio.assert_called_once_with("C:/Uno")

    def test_si_abre_la_carpeta_y_no_no_abre_nada(self):
        self._preguntar = True
        self._respuesta = wx.YES
        unico = self._item("uno.mp4", carpeta="C:/Uno")
        self._con_cola([unico])
        self._fin(unico)
        self._abrir_la_pregunta()
        self._inicio.assert_called_once_with("C:/Uno")
        self._inicio.reset_mock()
        otro = self._item("dos.mp4", carpeta="C:/Dos")
        self._con_cola([otro])
        self._respuesta = wx.NO
        self._fin(otro)
        self._abrir_la_pregunta()
        self._inicio.assert_not_called()

    def test_carpeta_inexistente_suena_error_y_anuncia(self):
        self._preguntar = True
        self._respuesta = wx.YES
        self._existe = False
        unico = self._item("uno.mp4", carpeta="C:/Ya no")
        self._con_cola([unico])
        self._fin(unico)
        self._abrir_la_pregunta()
        self._sonido.assert_called_with("error")
        self._anuncio.assert_called_once_with(
            "La carpeta ya no está disponible.")
        self._inicio.assert_not_called()

    def test_tanda_sin_completadas_despues_de_una_con_completadas_no_pregunta(
            self):
        self._preguntar = True
        primera = self._item("uno.mp4", carpeta="C:/Uno")
        self._con_cola([primera])
        self._fin(primera)
        self._abrir_la_pregunta()
        self.assertEqual(self._mensaje.call_count, 1)
        self.assertEqual(gui_descargas._carpeta_a_ofrecer, "")
        otro = self._item("dos.mp4", estado="error")
        self._con_cola([otro])
        self._fin(otro, "error", "sin espacio")
        self.assertEqual(self._programada.call_count, 1)

    def test_desmarcada_no_pregunta_ni_arrastra_la_carpeta(self):
        unico = self._item("uno.mp4", carpeta="C:/Uno")
        self._con_cola([unico])
        self._fin(unico)
        self._programada.assert_not_called()
        self.assertEqual(gui_descargas._carpeta_a_ofrecer, "")
        self._preguntar = True
        otro = self._item("dos.mp4", estado="error")
        self._con_cola([otro])
        self._fin(otro, "error", "sin espacio")
        self._programada.assert_not_called()


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestBarraProgresoEnLista(unittest.TestCase):
    """La columna Progreso dibuja la barra junto al texto, sin cambiarlo."""

    def setUp(self):
        self.app = app_de_prueba()
        gui_descargas._registrados.clear()

    def tearDown(self):
        descargas.reiniciar_gestor()
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None

    def _dialogo(self, entradas=None, activos=()):
        parches = list(TestPaginaUnica._sin_disco(self, entradas))
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        dialogo = gui_descargas.GestorDescargasDialog(None)
        for item in activos:
            dialogo._gestor._items[item.id] = item
            dialogo._gestor._orden.append(item.id)
        dialogo.pagina_descargas.refrescar()
        self.addCleanup(destruir, dialogo)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        return dialogo

    def _relleno(self):
        import wx as _wx
        if _tema.ALTO_CONTRASTE:
            return _wx.SystemSettings.GetColour(_wx.SYS_COLOUR_HIGHLIGHT)
        return _tema._T.accent

    def _dialogo_con_filas(self):
        item = descargas.ItemDescarga(
            "media", "https://youtu.be/media", "video", nombre="media.mp4")
        item.estado = "descargando"
        item.progreso = 45.0
        return self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4",
             "fecha": "2026-10-30T08:33:00", "estado": "completado",
             "url": "https://youtu.be/hecha", "carpeta": "C:/D",
             "ruta": "C:/D/hecha.mp4"},
            {"id": "mala", "nombre": "mala.mp4",
             "fecha": "2026-10-29T08:33:00", "estado": "error",
             "url": "https://youtu.be/mala", "carpeta": "C:/D", "ruta": ""}],
            activos=[item])

    def test_lista_de_imagenes_con_21_tramos(self):
        pagina = self._dialogo_con_filas().pagina_descargas
        imagenes = pagina.lista.GetImageList(wx.IMAGE_LIST_SMALL)
        self.assertEqual(imagenes.GetImageCount(), 21)
        for indice in (0, 20):
            self.assertEqual(tuple(imagenes.GetBitmap(indice).GetSize()),
                             (barra_progreso.ANCHO, barra_progreso.ALTO))
        relleno = (self._relleno().Red(), self._relleno().Green(),
                   self._relleno().Blue())
        vacia = imagenes.GetBitmap(0).ConvertToImage()
        for x in range(barra_progreso.ANCHO):
            for y in range(barra_progreso.ALTO):
                self.assertNotEqual(
                    (vacia.GetRed(x, y), vacia.GetGreen(x, y),
                     vacia.GetBlue(x, y)), relleno)
        llena = imagenes.GetBitmap(20).ConvertToImage()
        self.assertEqual(
            (llena.GetRed(30, 6), llena.GetGreen(30, 6),
             llena.GetBlue(30, 6)), relleno)

    def test_la_barra_deja_ver_el_fondo_de_la_fila(self):
        imagen = barra_progreso.lista_de_imagenes().GetBitmap(10)
        lienzo = wx.Bitmap(barra_progreso.ANCHO, barra_progreso.ALTO, 24)
        dc = wx.MemoryDC(lienzo)
        dc.SetBackground(wx.Brush(wx.Colour(200, 10, 200)))
        dc.Clear()
        dc.DrawBitmap(imagen, 0, 0, True)
        borde, pista = dc.GetPixel(0, 0), dc.GetPixel(barra_progreso.ANCHO - 10, 6)
        self.assertEqual(borde.Get(False), (200, 10, 200))
        self.assertNotEqual(pista.Get(False), (200, 10, 200))
        self.assertNotEqual(pista.Get(False), self._relleno().Get(False))

    def test_filas_con_barra_texto_e_imagen(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_descargas
        item = descargas.ItemDescarga(
            "media", "https://youtu.be/media", "video", nombre="media.mp4")
        item.estado = "descargando"
        item.progreso = 45.0
        dialogo._gestor._items[item.id] = item
        dialogo._gestor._orden.append(item.id)
        pagina._historial = [
            {"id": "hecha", "nombre": "hecha.mp4",
             "fecha": "2026-10-30T08:33:00", "estado": "completado",
             "url": "https://youtu.be/hecha", "carpeta": "C:/D",
             "ruta": "C:/D/hecha.mp4"},
            {"id": "mala", "nombre": "mala.mp4",
             "fecha": "2026-10-29T08:33:00", "estado": "error",
             "url": "https://youtu.be/mala", "carpeta": "C:/D", "ruta": ""}]
        with mock.patch.object(pagina.lista, "SetItemImage",
                               wraps=pagina.lista.SetItemImage) as fijar:
            pagina.refrescar()
        textos = [pagina.lista.GetColumn(0).GetText()] + [
            pagina.lista.GetItemText(fila, 0)
            for fila in range(pagina.lista.GetItemCount())]
        imagenes = pagina.lista.GetImageList(wx.IMAGE_LIST_SMALL)
        self.assertEqual(
            pagina.lista.GetColumnWidth(0),
            max(pagina.lista.GetTextExtent(texto)[0] for texto in textos)
            + 28 + imagenes.GetSize().width)
        self.assertEqual(pagina.lista.GetItemText(0, 0), "45 %")
        self.assertEqual(pagina.lista.GetItemText(1, 0), "100 %")
        self.assertEqual(pagina.lista.GetItemText(2, 0), "")
        self.assertEqual(fijar.call_args_list,
                         [mock.call(0, 9), mock.call(1, 20)])
        fijar.reset_mock()
        pagina.refrescar()
        fijar.assert_not_called()

    def test_volver_a_todas_devuelve_la_imagen_de_la_descarga(self):
        item = descargas.ItemDescarga(
            "media", "https://youtu.be/media", "video", nombre="media.mp4")
        item.estado = "descargando"
        item.progreso = 45.0
        dialogo = self._dialogo([
            {"id": "hecha", "nombre": "hecha.mp4",
             "fecha": "2026-10-30T08:33:00", "estado": "completado",
             "url": "https://youtu.be/hecha", "carpeta": "C:/D",
             "ruta": "C:/D/hecha.mp4"}],
            activos=[item])
        pagina = dialogo.pagina_descargas
        self.assertEqual(pagina.lista.GetItem(0).GetImage(), 9)
        pagina.cho_mostrar.SetSelection(3)
        pagina._on_filtro(None)
        self.assertEqual(pagina.lista.GetItemCount(), 1)
        pagina.cho_mostrar.SetSelection(0)
        pagina._on_filtro(None)
        self.assertEqual(pagina.lista.GetItemCount(), 2)
        self.assertEqual(pagina.lista.GetItem(0).GetImage(), 9)
        self.assertEqual(pagina.lista.GetItem(1).GetImage(), 20)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPseudoVentana(unittest.TestCase):
    """Pseudotraducción de la ventana."""

    def setUp(self):
        self.app = app_de_prueba()

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        cargar = mock.patch.object(descargas_listas.historial_descargas, "cargar", return_value=[])
        guardar = mock.patch.object(descargas_listas.historial_descargas, "guardar")
        guardar_acc = mock.patch.object(descargas_acciones.historial_descargas, "guardar")
        cargar_rec = mock.patch.object(descargas_buscador.busquedas_recientes, "cargar",
                                       return_value=[])
        guardar_rec = mock.patch.object(descargas_buscador.busquedas_recientes, "guardar")
        with cargar, guardar, guardar_acc, cargar_rec, guardar_rec, con_pseudo():
            dialogo = gui_descargas.GestorDescargasDialog(None)
            dialogo.Show()
            panel = dialogo.btn_cerrar.GetParent()
            panel.SetSize(dialogo.GetClientSize())
            panel.Layout()
            wx.SafeYield()
            sin_marcar = textos_sin_marcar(
                dialogo, propios=("2160p", "1440p", "1080p", "720p", "480p",
                                  "360p", "128 kbps", "192 kbps", "256 kbps",
                                  "320 kbps", "10", "20", "30", "50"))
        self.addCleanup(destruir, dialogo)
        self.addCleanup(dialogo.Hide)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        self.assertEqual([], sin_marcar)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPseudoAvisos(unittest.TestCase):
    """Anuncios y cuadros propios salen marcados."""

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self):
        cargar = mock.patch.object(descargas_listas.historial_descargas, "cargar", return_value=[])
        guardar = mock.patch.object(descargas_listas.historial_descargas, "guardar")
        guardar_acc = mock.patch.object(descargas_acciones.historial_descargas, "guardar")
        cargar_rec = mock.patch.object(descargas_buscador.busquedas_recientes, "cargar",
                                       return_value=[])
        guardar_rec = mock.patch.object(descargas_buscador.busquedas_recientes, "guardar")
        cargar.start()
        guardar.start()
        guardar_acc.start()
        cargar_rec.start()
        guardar_rec.start()
        self.addCleanup(cargar.stop)
        self.addCleanup(guardar.stop)
        self.addCleanup(guardar_acc.stop)
        self.addCleanup(cargar_rec.stop)
        self.addCleanup(guardar_rec.stop)
        dialogo = gui_descargas.GestorDescargasDialog(None)
        self.addCleanup(destruir, dialogo)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        return dialogo

    def test_avisos_y_cuadros_propios_salen_marcados(self):
        dialogo = self._dialogo()
        with con_pseudo(), mock.patch.object(descargas_buscador, "anunciar") as anunciar, \
                mock.patch.object(buscador_tandas._snd, "reproducir"):
            dialogo.pagina_buscador.campo.SetValue("")
            dialogo.pagina_buscador._on_buscar(None)
        self.assertTrue(anunciar.call_args.args[0].startswith("[¡"))
        with con_pseudo(), mock.patch.object(descargas_acciones, "anunciar") as anunciar2, \
                mock.patch.object(descargas_acciones._snd, "reproducir"):
            dialogo.pagina_descargas._on_cancelar(None)
        self.assertTrue(anunciar2.call_args.args[0].startswith("[¡"))


if __name__ == "__main__":
    unittest.main()
