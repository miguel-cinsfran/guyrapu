# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la categoría Eventos del directo y de su guardado.

Abren ventanas. Comprueban la lista de eventos con su aviso, el cuadro que
cambia el aviso elegido, los dos grupos de controles y que guardar sigue
escribiendo en `[eventos]` lo mismo que antes.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import avisos_tiktok
from guyrapu.core import config
from guyrapu.core import config_predeterminada as pred
from guyrapu.ui import filas_ajuste_fila, formulario
from guyrapu.ui import columnas, gui, gui_preferencias
from guyrapu.ui import preferencias_transmision
from guyrapu.ui.skin import letra
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo, rect_visible)


# Valores literales, no leídos de la página: así protegen el orden en vez
# de repetirlo. (clave, clave en memoria, texto de la fila, valor de fábrica).
EVENTOS_ESPERADOS = (
    ("superchat", "evento_superchat", "Super Chats y regalos", "principal"),
    ("miembro", "evento_miembro", "Membresías", "principal"),
    ("entrada", "evento_entrada", "Entradas al directo", "mostrar"),
    ("me_gusta", "evento_me_gusta", "Me gusta", "mostrar"),
    ("seguir", "evento_seguir", "Seguidores nuevos", "principal"),
    ("compartir", "evento_compartir", "Directo compartido", "principal"),
    ("cofre", "evento_cofre", "Cofres", "principal"),
    ("encuesta", "evento_encuesta", "Encuestas", "principal"),
    ("meta", "evento_meta", "Metas", "principal"),
    ("batalla", "evento_batalla", "Batallas", "principal"),
    ("comando", "evento_comando", "Comandos del chat", "lista"),
)

CONTROLES_EN_ORDEN = (
    "lista_eventos",
    "cho_aviso",
    "chk_agrupar_entradas",
    "sp_segundos_entradas",
    "chk_primera_entrada_al_momento",
    "chk_agrupar_me_gusta",
    "sp_segundos_me_gusta",
    "cho_sonido_plataformas",
    "chk_decir_plataforma",
)


def _letras_acceso(ventana):
    letras = []
    pendientes = [ventana]
    while pendientes:
        actual = pendientes.pop(0)
        if isinstance(actual, (gui.wx.StaticText, gui.wx.Button,
                               gui.wx.CheckBox, gui.wx.RadioButton)):
            etiqueta = actual.GetLabel()
            if "&" in etiqueta:
                letras.append(etiqueta.split("&", 1)[1][:1].lower())
        pendientes.extend(actual.GetChildren())
    return letras


class BaseEventos(unittest.TestCase):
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
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias(
                configuracion or {}, "Eventos del directo", "Lectura")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _dialogo_completo(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = gui_preferencias.PreferenciasDialog(None, {})
        self.addCleanup(destruir, dialogo)
        return dialogo

    @staticmethod
    def _layout_galeria(ventana):
        ventana.Layout()

        def recorrer(actual):
            sizer = getattr(actual, "GetSizer", None)
            if callable(sizer) and sizer():
                actual.Layout()
            for hijo in actual.GetChildren():
                recorrer(hijo)

        for hijo in ventana.GetChildren():
            recorrer(hijo)
        wx.SafeYield()

    def _ventana_final(self, titulo=None, antes=False):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = gui_preferencias.PreferenciasDialog(None, {})
        self.addCleanup(destruir, dialogo)
        indice = None
        if titulo is not None:
            indice = next(i for i in range(dialogo.nb.GetPageCount())
                          if dialogo.nb.GetPageText(i) == titulo)
            if antes:
                dialogo.nb.SetSelection(indice)
        dialogo.ShowWithoutActivating()
        self._layout_galeria(dialogo)
        if indice is not None and not antes:
            dialogo.nb.SetSelection(indice)
            wx.SafeYield()
            dialogo._libro_perezoso.construir(indice)
            self._layout_galeria(dialogo)
        return dialogo

    def _pagina(self, dialogo, titulo):
        return pagina_por_titulo(dialogo, titulo)

    def _a_fabrica(self, titulo="Eventos del directo"):
        """Abre Preferencias al tamaño de la galería y deja la página a la vista."""
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, titulo)
        self.addCleanup(destruir, dialogo)
        indice = next(i for i in range(dialogo.nb.GetPageCount())
                      if dialogo.nb.GetPageText(i) == titulo)
        dialogo.nb.SetSelection(indice)
        dialogo.SetSize((807, 600))
        _acomodar(dialogo)
        return dialogo

    @staticmethod
    def _elegir_fila(pagina, indice):
        pagina.lista_eventos.Select(indice)
        evento = wx.ListEvent(
            wx.wxEVT_LIST_ITEM_SELECTED, pagina.lista_eventos.GetId())
        evento.SetIndex(indice)
        pagina.lista_eventos.GetEventHandler().ProcessEvent(evento)

    @staticmethod
    def _cambiar_aviso(pagina, valor):
        pagina.cho_aviso.SetValue(valor)
        evento = wx.CommandEvent(wx.wxEVT_CHOICE, pagina.cho_aviso.GetId())
        pagina.cho_aviso.GetEventHandler().ProcessEvent(evento)


def _acomodar(ventana):
    """Muestra la ventana y corre sus sizers como la galería, para medir."""
    ventana.ShowWithoutActivating()
    ventana.Layout()
    pendientes = list(ventana.GetChildren())
    while pendientes:
        actual = pendientes.pop()
        sizer = getattr(actual, "GetSizer", None)
        if callable(sizer) and sizer():
            actual.Layout()
        pendientes.extend(actual.GetChildren())
    wx.SafeYield()


class TestCategoriaEventos(BaseEventos):
    def test_la_categoria_va_justo_despues_de_la_cola_de_lectura(self):
        dialogo = self._dialogo_completo()
        textos = [dialogo.nb.GetPageText(i)
                  for i in range(dialogo.nb.GetPageCount())]
        self.assertIn("Cola de lectura", textos)
        self.assertEqual(textos[textos.index("Cola de lectura") + 1],
                         "Eventos del directo")


class TestTamanioDeFabrica(BaseEventos):
    def test_p2_al_llevar_el_foco_al_ultimo_control_queda_entero(self):
        dialogo = self._a_fabrica()
        pagina = self._pagina(dialogo, "Eventos del directo")
        # Con el tamaño mínimo, la página entra entera en algunas PC.
        dialogo.SetMinSize((1, 1))
        dialogo.SetSize((dialogo.GetSize().width, 400))
        _acomodar(dialogo)
        self.assertTrue(pagina.HasScrollbar(wx.VERTICAL))
        ultimo = dialogo.pagina_eventos.chk_decir_plataforma
        ultimo.SetFocus()
        wx.Yield()
        rect_control = ultimo.GetScreenRect()
        rect_pagina = pagina.GetScreenRect()
        self.assertTrue(rect_pagina.Contains(rect_control),
                        (rect_pagina, rect_control))

    def test_p3_la_columna_evento_alcanza_para_el_texto_mas_largo(self):
        dialogo = self._a_fabrica()
        lista = dialogo.pagina_eventos.lista_eventos
        textos = [lista.GetItemText(indice, 0)
                  for indice in range(lista.GetItemCount())]
        mas_largo = max(lista.GetTextExtent(texto)[0] for texto in textos)
        self.assertGreaterEqual(
            lista.GetColumnWidth(0),
            mas_largo + 2 * formulario.ENTRE_CASILLAS)

    def test_p1_columnas_llenan_el_ancho_al_abrir_y_al_redimensionar(self):
        dialogo = self._a_fabrica()
        lista = dialogo.pagina_eventos.lista_eventos

        def suma():
            return sum(lista.GetColumnWidth(i)
                       for i in range(lista.GetColumnCount()))

        self.assertEqual(suma(), lista.GetClientSize().width)
        dialogo.SetSize((640, 600))
        _acomodar(dialogo)
        self.assertEqual(suma(), lista.GetClientSize().width)
        ancho_antes = lista.GetClientSize().width
        dialogo.SetSize((1000, 600))
        _acomodar(dialogo)
        self.assertGreater(lista.GetClientSize().width, ancho_antes)
        self.assertEqual(suma(), lista.GetClientSize().width)
        original = wx.ListCtrl.SetColumnWidth
        pedidos = []

        def contar(control, indice, ancho):
            pedidos.append((indice, ancho))
            return original(control, indice, ancho)

        with mock.patch.object(wx.ListCtrl, "SetColumnWidth", contar):
            lista.SendSizeEvent()
        self.assertEqual(pedidos, [])

    def test_p1_cambiar_las_filas_vuelve_a_llenar_las_columnas(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_eventos
        with mock.patch.object(columnas, "llenar",
                               wraps=columnas.llenar) as llenar:
            pagina._refrescar_filas()
        self.assertIn(mock.call(pagina.lista_eventos, (0, 1)),
                      llenar.call_args_list)

    def _comprobar_lista_entera(self, dialogo):
        lista = dialogo.pagina_eventos.lista_eventos
        renglon = lista.GetItemRect(0)
        self.assertEqual(lista.GetItemCount(), 11)
        self.assertEqual(
            lista.GetMinSize().height,
            renglon.y + lista.GetItemCount() * renglon.height)
        self.assertLessEqual(
            lista.GetItemRect(10).bottom, lista.GetClientSize().height,
            f"lista={lista.GetSize()} cliente={lista.GetClientSize()} "
            f"min={lista.GetMinSize()} padre={lista.GetParent().GetSize()} "
            f"cliente_padre={lista.GetParent().GetClientSize()}")
        self.assertFalse(lista.HasScrollbar(wx.VERTICAL))

    def test_r1_la_lista_de_eventos_entra_entera_en_la_ventana_final(self):
        dialogo = self._ventana_final("Eventos del directo")
        self._comprobar_lista_entera(dialogo)

    def test_r1_con_la_pagina_abierta_directamente_tambien_entra(self):
        dialogo = self._ventana_final("Eventos del directo", antes=True)
        self._comprobar_lista_entera(dialogo)

    def test_p3_con_letra_mas_grande_tampoco_necesita_barra(self):
        original = letra.fuente

        def fuente_grande(pixeles, negrita=False):
            return original(pixeles + 8, negrita)

        with mock.patch.object(letra, "fuente", side_effect=fuente_grande):
            dialogo = self._ventana_final("Eventos del directo")
        self._comprobar_lista_entera(dialogo)

    def test_elegir_otra_fila_cambia_el_rotulo_y_el_nombre_del_aviso(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_eventos
        panel = self._pagina(dialogo, "Eventos del directo")
        etiqueta = next(h for h in panel.GetChildren()
                        if isinstance(h, wx.StaticText)
                        and h.GetLabel().startswith("A&viso"))
        self.assertEqual(etiqueta.GetLabel(),
                         "A&viso para Super Chats y regalos:")
        self.assertEqual(pagina.cho_aviso.GetName(),
                         "Aviso para Super Chats y regalos")
        self._elegir_fila(pagina, 1)
        self.assertEqual(etiqueta.GetLabel(), "A&viso para Membresías:")
        self.assertEqual(pagina.cho_aviso.GetName(),
                         "Aviso para Membresías")

    def test_p4_cada_contador_va_en_la_fila_de_su_etiqueta(self):
        dialogo = self._a_fabrica()
        pagina = self._pagina(dialogo, "Eventos del directo")
        objeto = dialogo.pagina_eventos
        equis = []
        for texto, contador in (
                ("Agrupar entradas durante (segund&os):",
                 objeto.sp_segundos_entradas),
                ("&Agrupar me gusta durante (segundos):",
                 objeto.sp_segundos_me_gusta)):
            with self.subTest(texto=texto):
                etiqueta = [h for h in pagina.GetChildren()
                            if isinstance(h, wx.StaticText)
                            and h.GetLabel() == texto][0]
                rect_contador = rect_visible(contador)
                self.assertEqual(etiqueta.GetPosition().x,
                                 objeto.chk_agrupar_entradas.GetPosition().x)
                self.assertLess(etiqueta.GetPosition().x, rect_contador.x)
                self.assertLess(etiqueta.GetPosition().y,
                                rect_contador.y + rect_contador.height)
                self.assertGreater(
                    etiqueta.GetPosition().y + etiqueta.GetSize().height,
                    rect_contador.y)
                self.assertEqual(
                    rect_contador.x
                    - (etiqueta.GetPosition().x
                       + etiqueta.GetSize().width),
                    filas_ajuste_fila.MARGEN)
                equis.append(rect_contador.x)
        self.assertEqual(equis[0], equis[1])

    def test_la_etiqueta_de_plataformas_va_a_la_izquierda_del_cuadro(self):
        dialogo = self._a_fabrica()
        pagina = self._pagina(dialogo, "Eventos del directo")
        objeto = dialogo.pagina_eventos
        etiqueta = [h for h in pagina.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == "So&nido propio de cada plataforma:"][0]
        cuadro = rect_visible(objeto.cho_sonido_plataformas)
        self.assertLess(etiqueta.GetPosition().x, cuadro.x)
        self.assertLess(etiqueta.GetPosition().y,
                        cuadro.y + cuadro.height)
        self.assertGreater(
            etiqueta.GetPosition().y + etiqueta.GetSize().height,
            cuadro.y)
        self.assertEqual(
            cuadro.x
            - (etiqueta.GetPosition().x + etiqueta.GetSize().width),
            filas_ajuste_fila.MARGEN)

    def test_la_etiqueta_de_aviso_va_a_la_izquierda_del_cuadro(self):
        dialogo = self._a_fabrica()
        pagina = self._pagina(dialogo, "Eventos del directo")
        objeto = dialogo.pagina_eventos
        etiqueta = [h for h in pagina.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() ==
                    "A&viso para Super Chats y regalos:"][0]
        cuadro = rect_visible(objeto.cho_aviso)
        self.assertLess(etiqueta.GetPosition().x, cuadro.x)
        self.assertLess(etiqueta.GetPosition().y,
                        cuadro.y + cuadro.height)
        self.assertGreater(
            etiqueta.GetPosition().y + etiqueta.GetSize().height,
            cuadro.y)
        self.assertEqual(
            cuadro.x
            - (etiqueta.GetPosition().x + etiqueta.GetSize().width),
            filas_ajuste_fila.MARGEN)


class TestEtiquetasEnElOrden(BaseEventos):
    def test_cada_control_con_etiqueta_tiene_la_etiqueta_antes(self):
        dialogo = self._a_fabrica()
        pagina = self._pagina(dialogo, "Eventos del directo")
        objeto = dialogo.pagina_eventos
        hijos = list(pagina.GetChildren())
        for control, texto in (
                (objeto.cho_aviso,
                 "A&viso para Super Chats y regalos:"),
                (objeto.sp_segundos_entradas,
                 "Agrupar entradas durante (segund&os):"),
                (objeto.sp_segundos_me_gusta,
                 "&Agrupar me gusta durante (segundos):"),
                (objeto.cho_sonido_plataformas,
                 "So&nido propio de cada plataforma:")):
            with self.subTest(texto=texto):
                anterior = hijos[hijos.index(control) - 1]
                self.assertIsInstance(anterior, wx.StaticText)
                self.assertEqual(anterior.GetLabel(), texto)


class TestListaDeEventos(BaseEventos):
    def test_la_lista_tiene_una_fila_por_evento_en_orden_con_su_aviso(self):
        cambios = {"evento_superchat": "ocultar",
                   "evento_cofre": "secundaria"}
        dialogo = self._dialogo(cambios)
        lista = dialogo.pagina_eventos.lista_eventos
        self.assertEqual(lista.GetName(), "Eventos")
        self.assertEqual(
            [lista.GetColumn(i).GetText()
             for i in range(lista.GetColumnCount())],
            ["Evento", "Aviso"])
        self.assertEqual(lista.GetItemCount(), len(EVENTOS_ESPERADOS))
        rotulos = dict(avisos_tiktok.MODOS_EVENTO)
        for indice, (_clave, en_memoria, texto, fabrica) in enumerate(
                EVENTOS_ESPERADOS):
            with self.subTest(clave=_clave):
                valor = cambios.get(en_memoria, fabrica)
                self.assertEqual(lista.GetItemText(indice, 0), texto)
                self.assertEqual(lista.GetItemText(indice, 1),
                                 rotulos[valor])

    def test_al_abrir_la_primera_fila_queda_elegida_y_el_cuadro_muestra_su_aviso(self):
        dialogo = self._dialogo({"evento_superchat": "ocultar"})
        pagina = dialogo.pagina_eventos
        self.assertEqual(pagina.lista_eventos.GetFirstSelected(), 0)
        self.assertEqual(pagina.cho_aviso.GetName(),
                         "Aviso para Super Chats y regalos")
        self.assertEqual(pagina.cho_aviso.GetValue(), "ocultar")

    def test_elegir_otra_fila_pone_el_cuadro_en_su_aviso(self):
        dialogo = self._dialogo({"evento_cofre": "secundaria"})
        pagina = dialogo.pagina_eventos
        self._elegir_fila(pagina, 6)
        self.assertEqual(pagina.cho_aviso.GetValue(), "secundaria")

    def test_cambiar_el_cuadro_cambia_la_fila_elegida_y_nada_mas(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_eventos
        self._elegir_fila(pagina, 3)
        antes = [pagina.lista_eventos.GetItemText(i, 1)
                 for i in range(pagina.lista_eventos.GetItemCount())]
        self._cambiar_aviso(pagina, "ocultar")
        rotulos = dict(avisos_tiktok.MODOS_EVENTO)
        for indice in range(len(antes)):
            with self.subTest(fila=indice):
                if indice == 3:
                    self.assertEqual(
                        pagina.lista_eventos.GetItemText(indice, 1),
                        rotulos["ocultar"])
                else:
                    self.assertEqual(
                        pagina.lista_eventos.GetItemText(indice, 1),
                        antes[indice])
        self.assertEqual(pagina.lista_eventos.GetFirstSelected(), 3)

    def test_una_configuracion_vieja_se_abre_con_sus_avisos(self):
        dialogo = self._dialogo({"evento_cofre": "secundaria",
                                 "evento_batalla": "ocultar"})
        lista = dialogo.pagina_eventos.lista_eventos
        rotulos = dict(avisos_tiktok.MODOS_EVENTO)
        self.assertEqual(lista.GetItemText(6, 1), rotulos["secundaria"])
        self.assertEqual(lista.GetItemText(9, 1), rotulos["ocultar"])


class TestOrdenYAccesibilidad(BaseEventos):
    def test_la_pagina_tiene_los_controles_en_orden_de_tab(self):
        dialogo = self._dialogo()
        pagina = self._pagina(dialogo, "Eventos del directo")
        por_control = {
            id(getattr(dialogo.pagina_eventos, atributo)): atributo
            for atributo in CONTROLES_EN_ORDEN}
        nombres = []
        pendientes = list(reversed(pagina.GetChildren()))
        while pendientes:
            actual = pendientes.pop()
            if id(actual) in por_control:
                nombres.append(por_control[id(actual)])
            pendientes.extend(reversed(actual.GetChildren()))
        self.assertEqual(nombres, list(CONTROLES_EN_ORDEN))

    def test_los_dos_grupos_tienen_su_nombre(self):
        dialogo = self._dialogo()
        pagina = self._pagina(dialogo, "Eventos del directo")
        titulos = [h.GetLabel() for h in pagina.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and h.GetLabel() in ("Agrupación", "Varias plataformas")]
        self.assertEqual(titulos, ["Agrupación", "Varias plataformas"])

    def test_los_mnemonicos_de_eventos_no_se_repiten(self):
        dialogo = self._dialogo()
        pagina = self._pagina(dialogo, "Eventos del directo")
        letras = _letras_acceso(pagina)
        self.assertEqual(len(letras), len(set(letras)), letras)


class TestControlesEventos(BaseEventos):
    def test_los_controles_de_agrupacion_de_entradas(self):
        dialogo = self._dialogo()
        casilla = dialogo.chk_agrupar_entradas
        self.assertEqual(casilla.GetName(), "Agrupar entradas")
        self.assertTrue(casilla.GetValue())
        contador = dialogo.sp_segundos_entradas
        self.assertEqual(
            contador.GetName(), "Agrupar entradas durante, en segundos")
        self.assertEqual((contador.GetMin(), contador.GetMax()), (1, 120))
        self.assertEqual(contador.GetValue(), 10)

    def test_la_casilla_de_primera_entrada_viene_marcada_y_con_su_nombre(self):
        dialogo = self._dialogo()
        casilla = dialogo.chk_primera_entrada_al_momento
        self.assertEqual(casilla.GetName(), "Avisar al momento la primera entrada")
        self.assertEqual(casilla.GetLabel(),
                         "Av&isar al momento la primera entrada")
        self.assertTrue(casilla.GetValue())

    def test_primera_entrada_sigue_habilitada_igual_que_los_segundos(self):
        dialogo = self._dialogo()
        for control in (dialogo.sp_segundos_entradas,
                        dialogo.chk_primera_entrada_al_momento):
            with self.subTest(control=control.GetName()):
                self.assertTrue(control.IsEnabled())

    def test_guardar_escribe_la_primera_entrada_en_tiktok(self):
        dialogo = self._dialogo()
        dialogo.chk_primera_entrada_al_momento.SetValue(False)
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        self.assertFalse(dialogo._config["tiktok_primera_entrada_al_momento"])
        parser = config._mk_parser()
        parser.read(self.ruta / "config.ini", encoding="utf-8")
        self.assertEqual(
            parser.get("tiktok", "primera_entrada_al_momento"), "false")

    def test_los_controles_de_agrupacion_de_me_gusta(self):
        dialogo = self._dialogo()
        self.assertEqual(
            dialogo.chk_agrupar_me_gusta.GetName(), "Agrupar me gusta")
        self.assertTrue(dialogo.chk_agrupar_me_gusta.GetValue())
        self.assertEqual(
            dialogo.sp_segundos_me_gusta.GetName(),
            "Agrupar me gusta durante, en segundos")
        self.assertEqual(dialogo.sp_segundos_me_gusta.GetValue(), 10)

    def test_las_casillas_de_agrupacion_tienen_el_fondo_de_la_pagina(self):
        dialogo = self._dialogo()
        fondo_modelo = dialogo.chk_decir_plataforma.GetBackgroundColour()
        for nombre in ("chk_agrupar_entradas", "chk_agrupar_me_gusta",
                       "chk_primera_entrada_al_momento"):
            with self.subTest(casilla=nombre):
                casilla = getattr(dialogo, nombre)
                self.assertTrue(casilla.UseBackgroundColour())
                self.assertEqual(casilla.GetBackgroundColour(), fondo_modelo)

    def test_no_quedan_las_listas_viejas_de_tiktok(self):
        dialogo = self._dialogo()
        for viejo in ("cho_aviso_entradas", "cho_aviso_me_gusta",
                      "cho_aviso_seguidores", "cho_aviso_compartidos",
                      "cho_aviso_cofres"):
            with self.subTest(viejo=viejo):
                self.assertFalse(hasattr(dialogo, viejo))

    def test_la_casilla_de_plataformas_no_corta_su_texto(self):
        dialogo = self._dialogo()
        pagina = self._pagina(dialogo, "Eventos del directo")
        pagina.Layout()
        casilla = dialogo.chk_decir_plataforma
        self.assertGreaterEqual(casilla.GetSize().width,
                                casilla.GetBestSize().width)

    def test_los_controles_de_sonido_y_nombre_de_plataforma(self):
        dialogo = self._dialogo()
        sonido = dialogo.cho_sonido_plataformas
        self.assertEqual(sonido.GetName(), "Sonido propio de cada plataforma")
        self.assertEqual(
            [sonido.GetString(i) for i in range(sonido.GetCount())],
            ["Solo con varios chats", "Siempre", "Nunca"])
        self.assertEqual(sonido.GetValue(), "varios")
        casilla = dialogo.chk_decir_plataforma
        self.assertEqual(
            casilla.GetName(),
            "Anunciar qué plataforma tiene cada mensaje cuando hay varios chats")
        self.assertFalse(casilla.GetValue())

    def test_guardar_sonido_y_nombre_de_plataforma_en_lectura(self):
        dialogo = self._dialogo()
        dialogo.cho_sonido_plataformas.SetValue("siempre")
        dialogo.chk_decir_plataforma.SetValue(True)
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        self.assertEqual(dialogo._config.get("sonido_plataformas"), "siempre")
        self.assertTrue(dialogo._config.get("decir_plataforma"))
        parser = config._mk_parser()
        parser.read(self.ruta / "config.ini", encoding="utf-8")
        self.assertEqual(parser.get("lectura", "sonido_plataformas"), "siempre")
        self.assertEqual(parser.get("lectura", "decir_plataforma"), "true")


class TestLecturaSinEventos(BaseEventos):
    def test_la_pagina_lectura_ya_no_tiene_listas_de_eventos(self):
        dialogo = self._dialogo()
        pagina = self._pagina(dialogo, "Lectura")
        nombres = set()
        pendientes = [pagina]
        while pendientes:
            actual = pendientes.pop()
            nombres.add(actual.GetName())
            pendientes.extend(actual.GetChildren())
        for clave, _en_memoria, _texto, _fabrica in EVENTOS_ESPERADOS:
            with self.subTest(clave=clave):
                self.assertNotIn("cho_evento_" + clave, nombres)
        titulos = [h for h in pagina.GetChildren()
                   if isinstance(h, gui.wx.StaticText)
                   and h.GetLabel() == "Eventos del directo"]
        self.assertFalse(titulos)


class TestGuardarEventos(BaseEventos):
    def test_guardar_escribe_el_valor_cambiado_y_deja_los_demas(self):
        dialogo = self._dialogo({"evento_superchat": "ocultar"})
        pagina = dialogo.pagina_eventos
        self._elegir_fila(pagina, 3)
        self._cambiar_aviso(pagina, "secundaria")
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        self.assertEqual(dialogo._config.get("evento_me_gusta"), "secundaria")
        self.assertEqual(dialogo._config.get("evento_superchat"), "ocultar")
        parser = config._mk_parser()
        parser.read(self.ruta / "config.ini", encoding="utf-8")
        self.assertEqual(parser.get("eventos", "me_gusta"), "secundaria")
        self.assertEqual(parser.get("eventos", "superchat"), "ocultar")
        for clave, _fabrica in avisos_tiktok.EVENTOS:
            with self.subTest(clave=clave):
                self.assertTrue(parser.has_option("eventos", clave))

    def test_los_valores_de_fabrica_coinciden_con_la_config(self):
        for clave, fabrica in avisos_tiktok.EVENTOS:
            with self.subTest(clave=clave):
                self.assertEqual(fabrica, pred.obtener("eventos", clave))


if __name__ == "__main__":
    unittest.main()
