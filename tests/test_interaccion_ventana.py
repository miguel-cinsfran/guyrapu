# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana Interacción: páginas, foco, página recordada y cableado.

Abre ventanas.
"""

import tempfile
import unittest
from unittest import mock

import wx

from guyrapu.core import config_predeterminada, paths
from guyrapu.interaction import (
    comandos_guardados, filtro_publico, medios_guardados)
from guyrapu.ui import (
    atajos_captura, botonera_atajos, comando_comandos_chat, comando_estilos,
    comando_interaccion, comando_mensajes_automaticos, comandos_ventana,
    disparadores_ventana, encuestas_ventana, ensayo_ventana, estilos_ventana,
    formulario, gui, gui_menu, interaccion_ventana, medios_ventana,
    mensajes_automaticos_ventana, menu_interaccion, metas_ventana,
    palabras_bloqueadas_ventana, paleta, panel_de_coleccion,
    preguntas_ventana)
from guyrapu.ui.skin import iconos_categorias
from guyrapu.ui.tema import _T
from tests.letras_acceso import (
    letras_de_contenedor, letras_repetidas, repetidas_con_lo_de_fuera)
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

BOTONES_POR_PAGINA = {
    "comandos": ["A&gregar", "&Editar", "&Pausar o reanudar",
                 "Más accio&nes", "E&liminar"],
    "disparadores": ["A&gregar", "&Editar", "&Pausar o reanudar",
                     "Más accio&nes", "E&liminar"],
    "mensajes": ["A&gregar", "&Editar", "&Pausar o reanudar",
                 "Más accio&nes", "E&liminar"],
    "encuestas": ["A&gregar", "&Editar", "Inici&ar",
                  "Más accio&nes", "E&liminar"],
    "preguntas": ["&Mostrar en el vídeo", "Marcar como &respondida",
                  "&Vaciar cola", "E&liminar"],
    "metas": ["A&gregar", "&Editar", "&Pausar o reanudar",
              "Más accio&nes", "E&liminar"],
    "medios": ["A&gregar", "&Editar", "Escuc&har",
               "Más accio&nes", "E&liminar"],
    "estilos": ["A&gregar", "&Editar", "Pro&bar",
                "Más accio&nes", "E&liminar"],
    "palabras": ["A&gregar", "&Editar", "E&liminar"],
}


def _letra_de(etiqueta):
    texto = etiqueta.replace("&&", "\0")
    indice = texto.find("&")
    if indice < 0 or indice + 1 >= len(texto):
        return None
    letra = texto[indice + 1]
    return None if letra == "\0" else letra.lower()


class FrameDoble(wx.Frame):
    def __init__(self):
        super().__init__(None)
        self._config = {}
        self.mi_programados_activo = mock.Mock()
        self.programador = mock.Mock()
        self._enlaces = []

    def _accel(self, _accion):
        return ""

    def _bind_menu(self, item, fn, *args):
        self._enlaces.append((fn, args))


class BaseVentana(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _padre(self, configuracion=None):
        padre = wx.Frame(None)
        padre._config = dict(configuracion or {})
        padre.mi_programados_activo = mock.Mock()
        padre.programador = mock.Mock()
        self.addCleanup(destruir, padre)
        return padre

    def _ventana(self, pagina=None, configuracion=None, perezosa=False):
        ventana = interaccion_ventana.VentanaInteraccion(
            self._padre(configuracion), pagina, perezosa=perezosa)
        self.addCleanup(destruir, ventana)
        return ventana

    def _menu(self):
        etiquetas = []

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()
            menu.Append.side_effect = (
                lambda *args: etiquetas.append(args[1]) or mock.Mock())
            menu.AppendCheckItem.side_effect = (
                lambda *args: etiquetas.append(args[1]) or mock.Mock())
            menu.AppendSeparator.side_effect = (
                lambda *args: etiquetas.append("---"))
            return menu

        frame = FrameDoble()
        self.addCleanup(destruir, frame)
        with mock.patch.object(menu_interaccion.wx, "Menu",
                               side_effect=crear_menu):
            menu_interaccion.construir(frame, mock.Mock())
        return frame, etiquetas


class TestPaginas(BaseVentana):

    def test_p1_las_paginas_van_en_orden_y_son_los_paneles(self):
        ventana = self._ventana()
        self.assertEqual(
            [ventana.libro.GetPageText(indice)
             for indice in range(ventana.libro.GetPageCount())],
            ["Comandos", "Alertas", "Mensajes automáticos", "Encuestas",
             "Preguntas", "Metas", "Medios", "Estilos", "Palabras bloqueadas"])
        self.assertIsInstance(ventana.libro.GetPage(0),
                              comandos_ventana.PanelComandos)
        self.assertIsInstance(ventana.libro.GetPage(1),
                              disparadores_ventana.PanelDisparadores)
        self.assertIsInstance(
            ventana.libro.GetPage(2),
            mensajes_automaticos_ventana.PanelMensajesAutomaticos)
        self.assertIsInstance(ventana.libro.GetPage(3),
                              encuestas_ventana.PanelEncuestas)
        self.assertIsInstance(ventana.libro.GetPage(4),
                              preguntas_ventana.PanelPreguntas)
        self.assertIsInstance(ventana.libro.GetPage(5),
                              metas_ventana.PanelMetas)
        self.assertIsInstance(ventana.libro.GetPage(6),
                              medios_ventana.PanelMedios)
        self.assertIsInstance(ventana.libro.GetPage(7),
                              estilos_ventana.PanelEstilos)
        self.assertIsInstance(
            ventana.libro.GetPage(8),
            palabras_bloqueadas_ventana.PanelPalabrasBloqueadas)

    def test_p5_cada_pagina_de_paginas_tiene_icono_y_se_dibuja_sin_error(self):
        for clave, _etiqueta in interaccion_ventana.PAGINAS:
            with self.subTest(pagina=clave):
                icono = interaccion_ventana.ICONOS_PAGINAS.get(clave)
                self.assertTrue(icono)
                self.assertIn(icono, iconos_categorias.TRAZOS)
                bitmap = wx.Bitmap(32, 32)
                dc = wx.MemoryDC(bitmap)
                gc = wx.GraphicsContext.Create(dc)
                try:
                    iconos_categorias.dibujar(gc, icono, 0, 0, 18, _T.rail_dim)
                finally:
                    del gc
                    dc.SelectObject(wx.NullBitmap)

    def test_p5_las_filas_de_interaccion_miden_36(self):
        ventana = self._ventana()
        ventana.Show()
        try:
            ventana.Layout()
            wx.Yield()
            lista = ventana.lista_paginas
            self.assertEqual(lista.GetItemRect(0).height, lista.FromDIP(36))
        finally:
            ventana.Hide()

    def test_recargar_usa_la_pagina_de_comandos(self):
        ventana = self._ventana()
        with mock.patch.object(ventana._paginas["comandos"], "recargar") as recargar:
            ventana.recargar(["comandos"])
        recargar.assert_called_once_with()

    def test_p2_renombrar_un_medio_actualiza_la_pagina_abierta_de_comandos(self):
        paths.carpeta_datos().mkdir(parents=True, exist_ok=True)
        paths.carpeta_medios().mkdir(parents=True, exist_ok=True)
        medio = {"nombre": "Risa", "descripcion": "", "tipo": "sonido",
                 "archivo": "risa.wav", "duracion": 3, "ganancia_db": None,
                 "volumen": 100}
        medios_guardados.guardar(paths.medios(), [medio])
        (paths.carpeta_medios() / "risa.wav").write_bytes(b"AAA")
        comandos_guardados.guardar(paths.comandos(), [
            {"nombre": "saludar", "respuesta": "Hola", "medio": "Risa"}])
        ventana = self._ventana("comandos")
        ventana.Show()
        try:
            wx.Yield()
            comandos = ventana._paginas["comandos"]
            ventana.libro.SetSelection(
                interaccion_ventana._indice_de("medios"))
            wx.Yield()
            medios = ventana._paginas["medios"]
            medios.lista.SetSelection(0)
            with mock.patch.object(
                    medios_ventana.medio_cuadro, "abrir",
                    return_value={**medio, "nombre": "Sonrisa"}), \
                    mock.patch.object(panel_de_coleccion, "anunciar"):
                medios.editar()
            ventana.libro.SetSelection(
                interaccion_ventana._indice_de("comandos"))
            wx.Yield()
            fila = next(indice for indice in range(comandos.lista.GetCount())
                        if "saludar" in comandos.lista.GetString(indice))
            self.assertIn("Sonrisa", comandos.lista.GetString(fila))
            comandos.lista.SetSelection(fila)
            with mock.patch.object(panel_de_coleccion, "anunciar"):
                comandos.pausar()
            guardado = next(
                comando for comando in comandos_guardados.cargar(
                    paths.comandos()) if comando["nombre"] == "saludar")
            self.assertEqual(guardado["medio"], "Sonrisa")
            self.assertFalse(guardado["activo"])
        finally:
            ventana.Hide()

    def test_recargar_pagina_oculta_no_mueve_el_foco_ni_anuncia(self):
        ventana = self._ventana("comandos")
        ventana.Show()
        try:
            wx.Yield()
            ventana.libro.SetSelection(
                interaccion_ventana._indice_de("medios"))
            wx.Yield()
            ventana.lista_paginas.SetFocus()
            with mock.patch.object(panel_de_coleccion, "anunciar") as decir:
                ventana.recargar(["comandos", "metas"])
            self.assertIs(wx.Window.FindFocus(), ventana.lista_paginas)
            decir.assert_not_called()
        finally:
            ventana.Hide()

    def test_p2_el_boton_ayuda_va_despues_de_probar_y_abre_la_pagina(self):
        ventana = self._ventana("estilos")
        botones = [hijo for hijo in ventana.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertEqual(botones, [ventana.btn_probar, ventana.btn_ayuda,
                                   ventana.btn_cerrar])
        self.assertEqual([boton.GetLabel() for boton in botones],
                         ["Probar sin direc&to", "A&yuda", "&Cerrar"])
        self.assertEqual([boton.GetName() for boton in botones],
                         ["Probar sin directo", "Ayuda", "Cerrar"])
        with mock.patch.object(gui_menu, "abrir_documento_paquete") as abrir:
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     ventana.btn_ayuda.GetId())
            evento.SetEventObject(ventana.btn_ayuda)
            ventana.btn_ayuda.GetEventHandler().ProcessEvent(evento)
        abrir.assert_called_once_with(ventana, "MANUAL", mock.ANY, "estilos")

    def test_p1_el_pie_termina_a_24_de_la_derecha_y_de_abajo(self):
        ventana = self._ventana()
        ventana.ShowWithoutActivating()
        self.addCleanup(ventana.Hide)
        ventana.Layout()
        wx.Yield()
        cliente = ventana.GetClientSize()
        margen = ventana.FromDIP(formulario.MARGEN)
        cerrar = ventana.btn_cerrar
        self.assertEqual(
            cliente.width - cerrar.GetPosition().x - cerrar.GetSize().width,
            margen)
        for boton in (ventana.btn_probar, ventana.btn_ayuda, cerrar):
            self.assertEqual(
                cliente.height - boton.GetPosition().y - boton.GetSize().height,
                margen)

    def test_p3_la_pagina_y_el_pie_comparten_borde_y_el_pie_va_a_24(self):
        ventana = self._ventana("comandos")
        ventana.ShowWithoutActivating()
        self.addCleanup(ventana.Hide)
        ventana.Layout()
        wx.Yield()
        cliente = ventana.GetClientSize()
        margen = ventana.FromDIP(formulario.MARGEN)
        listabox = ventana._paginas["comandos"].lista
        rect = rect_visible(listabox)
        padre = listabox.GetParent()
        punto = padre.ClientToScreen((rect.x, rect.y))
        origen = ventana.ClientToScreen((0, 0))
        izquierda = punto.x - origen.x
        self.assertEqual(cliente.width - (izquierda + rect.width), margen)
        self.assertEqual(ventana.btn_probar.GetPosition().x, izquierda)
        self.assertLess(ventana.btn_probar.GetPosition().x,
                        ventana.btn_ayuda.GetPosition().x)
        cerrar = ventana.btn_cerrar
        self.assertEqual(
            cliente.width - cerrar.GetPosition().x - cerrar.GetSize().width,
            margen)
        for boton in (ventana.btn_probar, ventana.btn_ayuda, cerrar):
            self.assertEqual(
                cliente.height - boton.GetPosition().y
                - boton.GetSize().height, margen)

    def test_p3_el_tab_del_pie_va_probar_ayuda_cerrar(self):
        ventana = self._ventana("comandos")
        ventana.Show()
        self.addCleanup(ventana.Hide)
        wx.Yield()
        ventana.btn_probar.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), ventana.btn_probar)
        ventana.btn_probar.Navigate()
        self.assertIs(wx.Window.FindFocus(), ventana.btn_ayuda)
        ventana.btn_ayuda.Navigate()
        self.assertIs(wx.Window.FindFocus(), ventana.btn_cerrar)

    def test_p1_f1_abre_la_pagina_a_la_vista_con_el_foco_dentro_de_ella(self):
        ventana = self._ventana("disparadores")
        ventana.Show()
        try:
            lista = ventana.libro.GetCurrentPage().lista
            lista.SetFocus()
            self.assertIs(wx.Window.FindFocus(), lista)
            evento = wx.KeyEvent(wx.EVT_CHAR_HOOK.typeId)
            evento.SetKeyCode(wx.WXK_F1)
            with mock.patch.object(gui_menu, "abrir_documento_paquete") as abrir:
                ventana.GetEventHandler().ProcessEvent(evento)
            abrir.assert_called_once_with(ventana, "MANUAL", mock.ANY,
                                          "alertas")
        finally:
            ventana.Hide()

    def test_cerrar_sigue_cerrando(self):
        ventana = self._ventana()
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                 ventana.btn_cerrar.GetId())
        with mock.patch.object(ventana, "EndModal") as cerrar:
            ventana.btn_cerrar.GetEventHandler().ProcessEvent(evento)
        cerrar.assert_called_once_with(wx.ID_CANCEL)

    def test_p8_probar_sin_directo_llama_a_la_misma_ventana_con_el_marco(self):
        padre = self._padre()
        ventana = interaccion_ventana.VentanaInteraccion(padre)
        self.addCleanup(destruir, ventana)
        with mock.patch.object(ensayo_ventana, "abrir") as abrir:
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     ventana.btn_probar.GetId())
            evento.SetEventObject(ventana.btn_probar)
            ventana.btn_probar.GetEventHandler().ProcessEvent(evento)
        abrir.assert_called_once_with(padre)

    def test_p1_escape_cierra(self):
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_ESCAPE
        ventana = self._ventana()
        with mock.patch.object(ventana, "EndModal") as cerrar:
            ventana._al_tecla(evento)
        cerrar.assert_called_once_with(wx.ID_CANCEL)

    def test_escape_detiene_la_escucha_antes_de_cerrar(self):
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_ESCAPE
        ventana = self._ventana("medios")
        with mock.patch.object(ventana._paginas["medios"],
                               "detener_escucha", return_value=True), \
                mock.patch.object(ventana, "EndModal") as cerrar:
            ventana._al_tecla(evento)
        cerrar.assert_not_called()

    def test_cerrar_suelta_la_escucha_previa(self):
        ventana = self._ventana()
        with mock.patch.object(ventana._paginas["medios"],
                               "soltar") as soltar, \
                mock.patch.object(ventana, "EndModal"):
            ventana._al_cerrar(None)
        soltar.assert_called_once_with()

    def test_la_lista_de_paginas_tiene_su_nombre_accesible(self):
        ventana = self._ventana()
        self.assertEqual(ventana.lista_paginas.GetName(),
                         "Páginas de interacción")

    def test_las_listas_de_las_paginas_conservan_su_nombre(self):
        ventana = self._ventana()
        self.assertEqual(
            [ventana.libro.GetPage(indice).lista.GetName()
             for indice in range(ventana.libro.GetPageCount())],
             ["Comandos del chat guardados", "Alertas guardadas",
              "Mensajes automáticos guardados", "Encuestas guardadas",
              "Preguntas del público", "Metas guardadas", "Medios guardados",
              "Estilos del vídeo guardados", "Palabras bloqueadas"])

    def test_las_letras_no_se_repiten_en_el_dialogo_ni_en_sus_paginas(self):
        ventana = self._ventana()
        self.assertEqual(letras_repetidas(ventana), {})
        self.assertEqual(
            repetidas_con_lo_de_fuera(ventana, ventana.libro),
             {"Comandos": {}, "Alertas": {}, "Mensajes automáticos": {},
              "Encuestas": {}, "Preguntas": {}, "Metas": {}, "Medios": {},
              "Estilos": {}, "Palabras bloqueadas": {}})

    def test_p1_cada_pagina_muestra_sus_botones_en_orden(self):
        ventana = self._ventana()
        for clave, etiqueta in interaccion_ventana.PAGINAS:
            with self.subTest(pagina=clave):
                panel = ventana._paginas[clave]
                botones = [hijo for hijo in panel.GetChildren()
                           if isinstance(hijo, wx.Button)]
                self.assertEqual(
                    [boton.GetLabel() for boton in botones],
                    BOTONES_POR_PAGINA[clave])
                self.assertLessEqual(len(botones), 5)

    def test_p7_los_botones_entran_en_un_renglon_en_las_nueve_paginas(self):
        ventana = self._ventana()
        self.assertLessEqual(ventana.GetSize().width, 936)
        ventana.Show()
        paleta.pintar_ventana(ventana)
        try:
            for indice, (clave, _etiqueta) in enumerate(
                    interaccion_ventana.PAGINAS):
                with self.subTest(pagina=clave):
                    ventana.libro.SetSelection(indice)
                    ventana.Layout()
                    panel = ventana.libro.GetCurrentPage()
                    panel.Layout()
                    wx.Yield()
                    botones = [hijo for hijo in panel.GetChildren()
                               if isinstance(hijo, wx.Button)]
                    medidas = [
                        (boton.GetLabel(), boton.GetPosition().x,
                         boton.GetPosition().y, boton.GetSize().width)
                        for boton in botones]
                    self.assertEqual(
                        len({boton.GetPosition().y for boton in botones}), 1,
                        f"ventana={ventana.GetSize().width} "
                        f"pagina={panel.GetSize().width} "
                        f"botones={medidas}")
        finally:
            ventana.Hide()

    def test_la_columna_se_mide_y_se_dibuja_cada_vez_que_se_abre(self):
        anchos, dibujos = [], []
        for _vez in range(6):
            ventana = self._ventana()
            lista = ventana.lista_paginas
            anchos.append(lista.GetMinSize().width)
            dibujos.append(lista._pintar_skin)
            destruir(ventana)
            wx.Yield()
        self.assertEqual(len(set(anchos)), 1, anchos)
        self.assertEqual(len(set(dibujos)), len(dibujos))

    def test_ninguna_letra_se_repite_con_las_acciones_del_menu_y_el_pie(self):
        ventana = self._ventana()
        letras_pie = set(letras_de_contenedor(ventana))
        for clave, _etiqueta in interaccion_ventana.PAGINAS:
            with self.subTest(pagina=clave):
                panel = ventana._paginas[clave]
                por_letra = {
                    letra: list(rotulos)
                    for letra, rotulos in letras_de_contenedor(panel).items()}
                botones = {hijo.GetLabel() for hijo in panel.GetChildren()
                           if isinstance(hijo, wx.Button)}
                acciones = (getattr(panel, "lista_acciones", None)
                            or panel._lista)
                for accion in acciones._acciones:
                    if accion.etiqueta in botones:
                        continue
                    letra = _letra_de(accion.etiqueta)
                    if letra:
                        por_letra.setdefault(letra, []).append(accion.etiqueta)
                repetidas = {
                    letra: rotulos for letra, rotulos in por_letra.items()
                    if len(rotulos) > 1}
                self.assertEqual(repetidas, {})
                self.assertEqual(set(por_letra) & letras_pie, set())

    def test_p4_los_aceleradores_del_menu_corren_su_accion(self):
        ventana = self._ventana()
        for clave, etiqueta in interaccion_ventana.PAGINAS:
            with self.subTest(pagina=clave):
                panel = ventana._paginas[clave]
                botones = {hijo.GetLabel() for hijo in panel.GetChildren()
                           if isinstance(hijo, wx.Button)}
                acciones = (getattr(panel, "lista_acciones", None)
                            or panel._lista)
                en_menu = {
                    accion.clave for accion in acciones._acciones
                    if accion.etiqueta not in botones}
                self.assertEqual(
                    set(getattr(panel, "_aceleradores", {})), en_menu)
                if en_menu:
                    self.assertTrue(panel.GetAcceleratorTable().IsOk())
                for accion in acciones._acciones:
                    if accion.clave not in en_menu:
                        continue
                    codigo = panel._aceleradores[accion.clave]
                    with mock.patch.object(
                            acciones, "ejecutar",
                            return_value=True) as ejecutar:
                        evento = wx.CommandEvent(wx.EVT_MENU.typeId, codigo)
                        panel.GetEventHandler().ProcessEvent(evento)
                    ejecutar.assert_called_once_with(accion.clave)


class TestPereza(BaseVentana):

    def _construidas(self, ventana):
        libro = ventana._libro_perezoso
        return [indice
                for indice in range(len(interaccion_ventana.PAGINAS))
                if libro.construida(indice)]

    def test_p1_con_pereza_solo_se_arma_la_pagina_pedida(self):
        ventana = self._ventana("estilos", perezosa=True)
        indice = interaccion_ventana._indice_de("estilos")
        self.assertEqual(self._construidas(ventana), [indice])
        self.assertEqual(list(ventana._paginas), ["estilos"])
        self.assertIs(ventana._libro_perezoso._paneles[indice],
                      ventana._paginas["estilos"])
        self.assertEqual(ventana._paginas["estilos"].GetName(),
                         "PanelEstilos")
        self.assertIs(ventana._paginas["estilos"].GetParent(),
                      ventana.libro.GetPage(indice))

    def test_p1_con_pereza_arma_solo_la_pagina_guardada(self):
        ventana = self._ventana(
            configuracion={"interaccion_pagina": "medios"}, perezosa=True)
        indice = interaccion_ventana._indice_de("medios")
        self.assertEqual(ventana.pagina_actual(), "medios")
        self.assertEqual(self._construidas(ventana), [indice])

    def test_p2_elegir_otra_pagina_deja_el_foco_en_la_lista_y_la_arma(self):
        ventana = self._ventana("comandos", perezosa=True)
        ventana.Show()
        try:
            wx.Yield()
            ventana.lista_paginas.SetFocus()
            indice = interaccion_ventana._indice_de("palabras")
            ventana.libro.SetSelection(indice)
            wx.Yield()
            self.assertIn("palabras", ventana._paginas)
            self.assertTrue(ventana._libro_perezoso.construida(indice))
            self.assertIs(wx.Window.FindFocus(), ventana.lista_paginas)
        finally:
            ventana.Hide()

    def test_p3_recargar_sin_armar_no_falla_ni_la_arma(self):
        ventana = self._ventana("estilos", perezosa=True)
        ventana.recargar(["comandos"])
        self.assertNotIn("comandos", ventana._paginas)

    def test_p3_escape_sin_pagina_de_medios_cierra(self):
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_ESCAPE
        ventana = self._ventana("comandos", perezosa=True)
        with mock.patch.object(ventana, "EndModal") as cerrar:
            ventana._al_tecla(evento)
        cerrar.assert_called_once_with(wx.ID_CANCEL)
        self.assertNotIn("medios", ventana._paginas)

    def test_p3_cerrar_sin_pagina_de_medios_no_falla(self):
        ventana = self._ventana("comandos", perezosa=True)
        with mock.patch.object(ventana, "EndModal") as cerrar:
            ventana._al_cerrar(None)
        cerrar.assert_called_once_with(wx.ID_CANCEL)
        self.assertNotIn("medios", ventana._paginas)

    def test_p4_pagina_armada_tarde_muestra_lo_guardado_entonces(self):
        ventana = self._ventana("comandos", perezosa=True)
        filtro_publico.guardar(paths.palabras_bloqueadas(), ["nueva"])
        ventana.libro.SetSelection(
            interaccion_ventana._indice_de("palabras"))
        panel = ventana._paginas["palabras"]
        self.assertEqual(
            [panel.lista.GetString(indice)
             for indice in range(panel.lista.GetCount())],
            ["nueva"])

    def test_con_pereza_el_foco_inicial_va_a_la_lista_de_la_pagina(self):
        ventana = self._ventana("medios", perezosa=True)
        ventana.Show()
        try:
            wx.Yield()
            self.assertIs(wx.Window.FindFocus(),
                          ventana._paginas["medios"].lista)
        finally:
            ventana.Hide()

    def test_tab_desde_la_lista_de_paginas_entra_a_la_pagina_elegida(self):
        ventana = self._ventana("comandos", perezosa=True)
        ventana.Show()
        try:
            wx.Yield()
            ventana.lista_paginas.SetFocus()
            wx.Yield()
            self.assertIs(wx.Window.FindFocus(), ventana.lista_paginas)
            ventana.lista_paginas.Navigate(wx.NavigationKeyEvent.IsForward)
            self.assertIs(wx.Window.FindFocus(),
                          ventana._paginas["comandos"].lista)
        finally:
            ventana.Hide()


class TestPaginaRecordada(BaseVentana):

    def test_p2_sin_pagina_abre_en_la_guardada(self):
        ventana = self._ventana(configuracion={"interaccion_pagina": "comandos"})
        self.assertEqual(ventana.pagina_actual(), "comandos")
        self.assertEqual(ventana.libro.GetCurrentPage().GetName(),
                         "PanelComandos")

    def test_p2_una_pagina_despues_de_encuestas_sigue_abriendo(self):
        # La última página se guarda por clave, no por número: sumar Encuestas
        # en el medio no puede cambiar la página de quien ya usaba Estilos.
        ventana = self._ventana(configuracion={"interaccion_pagina": "estilos"})
        self.assertEqual(ventana.pagina_actual(), "estilos")
        self.assertEqual(ventana.libro.GetCurrentPage().GetName(),
                         "PanelEstilos")

    def test_p2_un_valor_desconocido_abre_en_comandos(self):
        for guardada in ("raro", ""):
            with self.subTest(guardada=guardada):
                ventana = self._ventana(
                    configuracion={"interaccion_pagina": guardada})
                self.assertEqual(ventana.pagina_actual(), "comandos")

    def test_p2_la_pagina_pedida_gana_sobre_la_guardada(self):
        ventana = self._ventana(
            "estilos", configuracion={"interaccion_pagina": "comandos"})
        self.assertEqual(ventana.pagina_actual(), "estilos")

    def test_p3_el_foco_queda_en_la_lista_de_la_pagina(self):
        for pagina in ("mensajes", "comandos", "encuestas", "preguntas",
                       "disparadores", "metas", "medios", "estilos",
                       "palabras"):
            with self.subTest(pagina=pagina):
                ventana = self._ventana(pagina)
                ventana.Show()
                try:
                    self.assertIs(wx.Window.FindFocus(),
                                  ventana.libro.GetCurrentPage().lista)
                finally:
                    ventana.Hide()

    def test_p4_al_cerrar_guarda_la_pagina_y_recarga_el_programador(self):
        frame = self._padre()
        with mock.patch.object(interaccion_ventana.VentanaInteraccion,
                               "ShowModal", lambda _ventana: wx.ID_CANCEL), \
                mock.patch.object(gui, "guardar_opcion") as guardar, \
                mock.patch.object(comando_interaccion.programados, "cargar",
                                  return_value=[]) as cargar, \
                mock.patch.object(comando_interaccion.paths,
                                  "mensajes_programados",
                                  return_value="ruta"):
            comando_interaccion.abrir(frame, "estilos")
        self.assertEqual(frame._config["interaccion_pagina"], "estilos")
        guardar.assert_called_once_with(
            gui.RUTA_CONFIG, "ui", "interaccion_pagina", "estilos")
        cargar.assert_any_call("ruta")
        frame.programador.recargar.assert_called_once_with([])


class TestCableado(BaseVentana):

    def test_construir_deja_la_botonera_de_atajos_y_no_la_repite(self):
        frame = FrameDoble()
        self.addCleanup(destruir, frame)
        with mock.patch.object(menu_interaccion.wx, "Menu",
                               return_value=mock.MagicMock()), \
                mock.patch.object(botonera_atajos.wx, "CallAfter"):
            menu_interaccion.construir(frame, mock.Mock())
            primera = frame._botonera_atajos
            menu_interaccion.construir(frame, mock.Mock())
        self.assertIsInstance(primera, botonera_atajos.BotoneraAtajos)
        self.assertIs(frame._botonera_atajos, primera)

    def test_p5_los_tres_comandos_abren_su_pagina(self):
        frame = mock.Mock()
        with mock.patch.object(comando_interaccion, "abrir") as abrir:
            comando_mensajes_automaticos.abrir(frame)
            comando_comandos_chat.abrir(frame)
            comando_estilos.abrir(frame)
        self.assertEqual(abrir.call_args_list, [
            mock.call(frame, "mensajes"),
            mock.call(frame, "comandos"),
            mock.call(frame, "estilos")])

    def test_p6_el_menu_queda_en_orden_y_sin_letras_repetidas(self):
        _, etiquetas = self._menu()
        self.assertEqual(etiquetas[:6], [
            "&Abrir Interacción…", "Probar sin &directo…",
            "&Mensajes automáticos…", "&Comandos del chat…",
            "Es&tilos del vídeo…", "---"])
        letras = [etiqueta[etiqueta.index("&") + 1].lower()
                  for etiqueta in etiquetas if "&" in etiqueta]
        self.assertEqual(len(letras), len(set(letras)))

    def test_p6_cada_entrada_abre_su_pagina(self):
        frame, _ = self._menu()
        abiertas = []

        armadas = []

        def mostrar(dialogo):
            abiertas.append(dialogo.pagina_actual())
            armadas.append(list(dialogo._paginas))
            return wx.ID_CANCEL

        with mock.patch.object(interaccion_ventana.VentanaInteraccion,
                               "ShowModal", mostrar), \
                mock.patch.object(gui, "guardar_opcion"), \
                mock.patch.object(comando_interaccion.programados, "cargar",
                                  return_value=[]), \
                mock.patch.object(comando_interaccion.paths,
                                  "mensajes_programados",
                                  return_value="ruta"):
            abren = (comando_interaccion.abrir,
                     comando_mensajes_automaticos.abrir,
                     comando_comandos_chat.abrir, comando_estilos.abrir)
            for fn, args in frame._enlaces:
                if fn in abren:
                    fn(*args)
        self.assertEqual(abiertas,
                         ["comandos", "mensajes", "comandos", "estilos"])
        self.assertEqual(armadas, [[pagina] for pagina in abiertas])

    def test_p7_la_accion_conserva_su_nombre_y_cambia_la_etiqueta(self):
        self.assertEqual(
            config_predeterminada.obtener(
                "atajos", "mensajes_automaticos", "ctrl+shift+a"),
            "ctrl+shift+a")
        self.assertEqual(
            atajos_captura.ETIQUETAS["mensajes_automaticos"],
            "Abrir la ventana Interacción")

    def test_p8_las_ventanas_sueltas_ya_no_existen(self):
        for modulo, nombres in (
                (mensajes_automaticos_ventana,
                 ("VentanaMensajesAutomaticos", "abrir")),
                (comandos_ventana, ("VentanaComandos", "abrir")),
                (estilos_ventana, ("VentanaEstilos", "abrir"))):
            for nombre in nombres:
                with self.subTest(nombre=nombre):
                    self.assertFalse(hasattr(modulo, nombre))

    def test_al_cerrar_tambien_se_recarga_abriendo_por_comandos(self):
        frame = self._padre()
        with mock.patch.object(interaccion_ventana.VentanaInteraccion,
                               "ShowModal", lambda _ventana: wx.ID_CANCEL), \
                mock.patch.object(gui, "guardar_opcion"), \
                mock.patch.object(comando_interaccion.programados, "cargar",
                                  return_value=[]) as cargar, \
                mock.patch.object(comando_interaccion.paths,
                                  "mensajes_programados",
                                  return_value="ruta"):
            comando_interaccion.abrir(frame, "comandos")
        self.assertEqual(frame._config["interaccion_pagina"], "comandos")
        cargar.assert_any_call("ruta")
        frame.programador.recargar.assert_called_once_with([])


if __name__ == "__main__":
    unittest.main()
