# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import types
import unittest
from unittest import mock

import wx

from guyrapu.capture import alias
from guyrapu.core import plataformas
from guyrapu.core.idioma import _
from guyrapu.ui import chat_acciones, gui, gui_redactar
from guyrapu.ui import formulario, tema
from guyrapu.ui.lista_chat import MensajeChat
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.test_nombre_msaa import _accesible
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


class EventoTeclado:
    def __init__(self, codigo, mayus=False):
        self.codigo = codigo
        self.mayus = mayus
        self.omitido = False

    def GetKeyCode(self):
        return self.codigo

    def ShiftDown(self):
        return self.mayus

    def Skip(self):
        self.omitido = True


class TestPanelRedactar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        # Un objeto de wx en un atributo de clase se libera al cerrar
        # Python, con wx ya bajado, y el proceso se cae.
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def panel(self, texto="mensaje", motivo=""):
        enviado = []
        panel = gui_redactar.PanelRedactar(
            self.frame, "&Mensaje:", 200, enviado.append)
        panel.texto.SetValue(texto)
        panel.establecer_motivo(motivo)
        panel._enviado = enviado
        return panel

    def test_enter_envia_y_no_deja_pasarlo(self):
        panel = self.panel()
        evento = EventoTeclado(wx.WXK_RETURN)
        with mock.patch.object(panel, "_on_enviar", wraps=panel._on_enviar) as enviar:
            panel._on_char_hook(evento)
        self.assertEqual(panel._enviado, ["mensaje"])
        enviar.assert_called_once_with(evento)
        self.assertFalse(evento.omitido)
        panel.Destroy()

    def test_texto_enlaza_char_hook(self):
        with mock.patch.object(wx.TextCtrl, "Bind") as enlazar:
            panel = gui_redactar.PanelRedactar(
                self.frame, "&Mensaje:", 200, lambda texto: None)
        eventos = [llamada.args[0] for llamada in enlazar.call_args_list]
        self.assertIn(wx.EVT_CHAR_HOOK, eventos)
        panel.Destroy()

    def test_mayusculas_enter_inserta_salto_y_no_envia(self):
        panel = self.panel()
        evento = EventoTeclado(wx.WXK_RETURN, mayus=True)
        panel._on_char_hook(evento)
        self.assertEqual(panel._enviado, [])
        self.assertTrue(evento.omitido)
        panel.Destroy()

    def test_otra_tecla_se_deja_pasar(self):
        panel = self.panel()
        evento = EventoTeclado(ord("a"))
        panel._on_char_hook(evento)
        self.assertEqual(panel._enviado, [])
        self.assertTrue(evento.omitido)
        panel.Destroy()

    def test_motivo_no_envia_y_anuncia(self):
        panel = self.panel(motivo="Inicia sesión")
        with mock.patch.object(gui_redactar, "_anunciar") as anunciar:
            panel._on_enviar(None)
        self.assertEqual(panel._enviado, [])
        anunciar.assert_called_once_with("Inicia sesión")
        panel.Destroy()

    def test_texto_vacio_no_envia_y_anuncia_validacion(self):
        panel = self.panel(texto="   ")
        with mock.patch.object(gui_redactar, "_anunciar") as anunciar:
            panel._on_enviar(None)
        self.assertEqual(panel._enviado, [])
        anunciar.assert_called_once_with("Escribe un mensaje antes de enviar")
        panel.Destroy()

    def test_envio_correcto_vacia_el_cuadro(self):
        panel = self.panel("  mensaje  ")
        panel._on_enviar(None)
        self.assertEqual(panel._enviado, ["mensaje"])
        self.assertEqual(panel.texto.GetValue(), "")
        panel.Destroy()

    def test_etiqueta_y_texto_comparten_la_fila_horizontal(self):
        panel = self.panel()
        sizer = panel.etiqueta.GetContainingSizer()
        self.assertIsNotNone(sizer)
        self.assertIs(panel.texto.GetContainingSizer(), sizer)
        self.assertEqual(sizer.GetOrientation(), wx.HORIZONTAL)
        panel.Destroy()

    def test_devolver_con_cuadro_vacio_pone_texto_y_cursor_al_final(self):
        panel = self.panel(texto="")
        with mock.patch.object(wx.TextCtrl, "SetFocus") as foco:
            puesto = panel.devolver("falló")
        self.assertTrue(puesto)
        self.assertEqual(panel.texto.GetValue(), "falló")
        self.assertEqual(panel.texto.GetInsertionPoint(), len("falló"))
        foco.assert_not_called()
        panel.Destroy()

    def test_devolver_con_texto_escrito_no_toca_cuadro_ni_cursor(self):
        panel = self.panel(texto="nuevo")
        panel.texto.SetInsertionPoint(2)
        with mock.patch.object(wx.TextCtrl, "SetFocus") as foco:
            puesto = panel.devolver("falló")
        self.assertFalse(puesto)
        self.assertEqual(panel.texto.GetValue(), "nuevo")
        self.assertEqual(panel.texto.GetInsertionPoint(), 2)
        foco.assert_not_called()
        panel.Destroy()

    def test_devolver_guarda_y_cada_mensaje_sale_por_separado(self):
        panel = self.panel(texto="nuevo")
        panel.texto.SetInsertionPoint(2)
        self.assertFalse(panel.devolver("falló"))
        self.assertEqual(panel.texto.GetValue(), "nuevo")
        self.assertEqual(panel.texto.GetInsertionPoint(), 2)
        with mock.patch.object(gui_redactar, "_anunciar") as anunciar:
            panel._on_enviar(None)
            self.assertEqual(panel.texto.GetValue(), "falló")
            self.assertEqual(panel.texto.GetInsertionPoint(), len("falló"))
            anunciar.assert_called_once_with(
                "Volvió al cuadro el mensaje que no se envió.")
            panel._on_enviar(None)
            self.assertEqual(panel.texto.GetValue(), "")
            anunciar.assert_called_once_with(
                "Volvió al cuadro el mensaje que no se envió.")
        self.assertEqual(panel._enviado, ["nuevo", "falló"])
        panel.Destroy()

    def test_varios_fallos_vuelven_en_orden_de_a_uno(self):
        panel = self.panel(texto="nuevo")
        self.assertFalse(panel.devolver("uno"))
        self.assertFalse(panel.devolver("dos"))
        with mock.patch.object(gui_redactar, "_anunciar"):
            panel._on_enviar(None)
            self.assertEqual(panel.texto.GetValue(), "uno")
            panel._on_enviar(None)
            self.assertEqual(panel.texto.GetValue(), "dos")
            panel._on_enviar(None)
            self.assertEqual(panel.texto.GetValue(), "")
        self.assertEqual(panel._enviado, ["nuevo", "uno", "dos"])
        panel.Destroy()


class TestEnviarAVariasRedes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None, size=(600, 400))

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def tearDown(self):
        self.frame.Hide()

    def _armar(self, redes, motivos=None, maximos=None, al_preparar=None,
               al_enfocar=None):
        self._enviado = []
        pag = wx.Panel(self.frame)
        self.addCleanup(pag.Destroy)
        lista = wx.ListBox(pag, name="Chat")
        panel = gui_redactar.PanelRedactar(
            pag, "&Mensaje:", 200, self._enviado.append,
            al_preparar=al_preparar, al_enfocar=al_enfocar)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(lista, 1, wx.EXPAND)
        vs.Add(panel, 0, wx.EXPAND)
        pag.SetSizer(vs)
        if motivos is None:
            motivos = {red: "" for red in redes}
        if maximos is None:
            maximos = {plataformas.YOUTUBE: 200,
                       plataformas.TIKTOK: 150}
        panel.actualizar_redes(redes, motivos, maximos)
        self.frame.Show()
        wx.SafeYield()
        return lista, panel

    def test_p2_los_controles_se_crean_en_orden_para_sus_rotulos(self):
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        self.assertEqual(list(panel.GetChildren()), [
            panel.label_envio, panel.envio, panel.etiqueta,
            panel.texto, panel.boton])

    def test_p2_el_nombre_accesible_del_cuadro_llega_por_msaa(self):
        _lista, panel = self._armar((plataformas.YOUTUBE,))
        self.assertEqual(
            _accesible(panel.texto.GetHandle()).accName(0),
            "Mensaje para el chat")
        panel.actualizar_redes(
            (plataformas.YOUTUBE, plataformas.TIKTOK),
            {plataformas.YOUTUBE: "", plataformas.TIKTOK: ""},
            {plataformas.YOUTUBE: 200, plataformas.TIKTOK: 150})
        self.assertEqual(
            _accesible(panel.texto.GetHandle()).accName(0),
            "Mensaje para todas las redes")
        panel.envio.SetSelection(2)
        panel._on_elegir_destino(None)
        self.assertEqual(
            _accesible(panel.texto.GetHandle()).accName(0),
            "Mensaje para TikTok")

    def test_p2_con_dos_redes_aparece_entre_la_lista_y_el_texto(self):
        lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        self.assertTrue(panel.envio.IsShownOnScreen())
        self.assertEqual(panel.envio.GetStrings(),
                         ["Todas las redes", "YouTube", "TikTok"])
        self.assertEqual(panel.envio.GetSelection(), 0)
        self.assertEqual(panel.envio.GetName(), "Enviar a")
        self.assertEqual(panel.label_envio.GetLabel(), "En&viar a:")
        self.assertEqual(panel.texto.GetName(),
                         "Mensaje para todas las redes")
        lista.SetFocus()
        lista.Navigate()
        self.assertIs(wx.Window.FindFocus(), panel.envio)
        panel.envio.Navigate()
        self.assertIs(wx.Window.FindFocus(), panel.texto)
        panel.texto.Navigate()
        self.assertIs(wx.Window.FindFocus(), panel.boton)

    def test_p2_con_una_red_el_cuadro_no_existe_en_el_tab(self):
        lista, panel = self._armar((plataformas.YOUTUBE,))
        self.assertFalse(panel.envio.IsShownOnScreen())
        self.assertEqual(panel.texto.GetName(), "Mensaje para el chat")
        lista.SetFocus()
        lista.Navigate()
        self.assertIs(wx.Window.FindFocus(), panel.texto)
        panel.texto.Navigate()
        self.assertIs(wx.Window.FindFocus(), panel.boton)

    def test_p2_al_ocultarse_con_el_foco_el_foco_pasa_al_texto(self):
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        panel.envio.SetFocus()
        self.assertIs(wx.Window.FindFocus(), panel.envio)
        panel.actualizar_redes(
            (plataformas.YOUTUBE,), {plataformas.YOUTUBE: ""},
            {plataformas.YOUTUBE: 200})
        wx.SafeYield()
        self.assertFalse(panel.envio.IsShownOnScreen())
        self.assertIs(wx.Window.FindFocus(), panel.texto)

    def test_p2_al_aparecer_el_foco_no_se_mueve(self):
        _lista, panel = self._armar((plataformas.YOUTUBE,))
        panel.texto.SetFocus()
        panel.actualizar_redes(
            (plataformas.YOUTUBE, plataformas.TIKTOK),
            {plataformas.YOUTUBE: "", plataformas.TIKTOK: ""},
            {plataformas.YOUTUBE: 200, plataformas.TIKTOK: 150})
        wx.SafeYield()
        self.assertTrue(panel.envio.IsShownOnScreen())
        self.assertIs(wx.Window.FindFocus(), panel.texto)

    def test_p7_la_red_sin_sesion_dice_por_que_y_se_puede_elegir(self):
        motivo = ("Inicia sesión en Preferencias, categoría TikTok, para "
                  "escribir en el chat")
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK),
            motivos={plataformas.YOUTUBE: "", plataformas.TIKTOK: motivo})
        self.assertEqual(
            panel.envio.GetString(2),
            "TikTok (inicia sesión en Preferencias, categoría TikTok, para "
            "escribir en el chat)")
        self.assertEqual(panel.motivo(), "")
        panel.envio.SetSelection(2)
        panel._on_elegir_destino(None)
        self.assertEqual(panel.texto.GetName(), "Mensaje para TikTok")
        self.assertEqual(panel.motivo(), motivo)
        self.assertIn("(inicia sesión", panel.boton.GetLabel())
        panel.envio.SetSelection(0)
        panel._on_elegir_destino(None)
        self.assertEqual(panel.motivo(), "")

    def test_p8_el_maximo_es_el_de_la_red_mas_corta_y_lo_nombra(self):
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        panel.texto.SetValue("x" * 160)
        with mock.patch.object(gui_redactar, "_anunciar") as anunciar:
            panel._on_enviar(None)
        anunciar.assert_called_once_with(
            "El mensaje tiene 160 caracteres y el máximo es 150 en TikTok")
        self.assertEqual(self._enviado, [])
        panel.envio.SetSelection(1)
        panel._on_elegir_destino(None)
        panel.texto.SetValue("x" * 160)
        panel._on_enviar(None)
        self.assertEqual(self._enviado, ["x" * 160])

    def test_p6_responder_a_una_red_la_usa_solo_para_ese_mensaje(self):
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        panel.envio.SetSelection(1)
        panel._on_elegir_destino(None)
        self.assertEqual(panel.redes_elegidas(), (plataformas.YOUTUBE,))
        pagina = types.SimpleNamespace(_panel_redactar=panel)
        acciones = chat_acciones.AccionesChat(
            mock.Mock(), mock.Mock(), mock.Mock(), {}, lambda: None, pagina)
        with mock.patch.object(gui.wx, "CallAfter",
                               side_effect=lambda fn, *a: fn(*a)):
            acciones._responder_autor("Ana", plataformas.TIKTOK)
        self.assertEqual(panel.texto.GetValue(), "@Ana ")
        self.assertEqual(panel.envio.GetSelection(), 2)
        self.assertEqual(panel.texto.GetName(), "Mensaje para TikTok")
        self.assertEqual(panel.redes_elegidas(), (plataformas.TIKTOK,))
        panel.texto.SetValue("@Ana hola")
        panel._on_enviar(None)
        self.assertEqual(self._enviado, ["@Ana hola"])
        self.assertEqual(panel.envio.GetSelection(), 1)
        self.assertEqual(panel.texto.GetName(), "Mensaje para YouTube")

    def test_una_respuesta_borrada_sin_enviar_no_desvia_el_siguiente(self):
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        panel.envio.SetSelection(1)
        panel._on_elegir_destino(None)
        panel.fijar_proximo(plataformas.TIKTOK)
        self.assertEqual(panel.envio.GetSelection(), 2)
        panel.texto.SetValue("@Ana ")
        panel.texto.SetValue("")
        wx.SafeYield()
        self.assertEqual(panel.envio.GetSelection(), 1)
        self.assertEqual(panel.texto.GetName(), "Mensaje para YouTube")
        self.assertEqual(panel.redes_elegidas(), (plataformas.YOUTUBE,))

    def test_preparar_se_avisa_al_enfocar_y_al_cambiar_el_texto(self):
        llamadas = []
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK),
            al_preparar=lambda: llamadas.append(1))
        self.assertEqual(llamadas, [])
        panel.texto.SetFocus()
        wx.SafeYield()
        self.assertGreaterEqual(len(llamadas), 1)
        antes = len(llamadas)
        panel.texto.SetValue("hola")
        wx.SafeYield()
        self.assertGreater(len(llamadas), antes)

    def test_p3_la_caja_principal_mide_un_renglon_y_enviar_va_al_ultimo(self):
        lista, panel = self._armar((plataformas.YOUTUBE,))
        pag = panel.GetParent()
        pag.SetSize(self.frame.GetClientSize())
        pag.Layout()
        wx.SafeYield()
        texto = rect_visible(panel.texto)
        self.assertEqual(texto.height, panel.texto.FromDIP(36))
        boton = panel.boton.GetRect()
        self.assertLessEqual(
            abs((boton.y + boton.height) - (texto.y + texto.height)), 2)
        self.assertEqual(lista.GetSize().height,
                         pag.GetClientSize().height - panel.GetSize().height)

    def test_p3_la_caja_crece_hasta_tres_renglones_y_vuelve_a_uno_al_enviar(
            self):
        _lista, panel = self._armar((plataformas.YOUTUBE,))
        pag = panel.GetParent()
        pag.SetSize(self.frame.GetClientSize())
        pag.Layout()
        wx.SafeYield()
        uno = panel.texto.FromDIP(36)
        linea = panel.texto.GetCharHeight()
        dos = 2 * linea + panel.texto.FromDIP(4)
        tres = 3 * linea + panel.texto.FromDIP(4)
        self.assertEqual(panel.texto.GetSize().height, uno)
        for texto, esperado in (("uno", uno), ("uno\ndos", dos),
                                ("uno\ndos\ntres", tres),
                                ("1\n2\n3\n4\n5\n6", tres)):
            with self.subTest(texto=texto):
                panel.texto.SetValue(texto)
                wx.SafeYield()
                self.assertEqual(panel.texto.GetSize().height, esperado)
        panel.texto.SetValue("mensaje")
        wx.SafeYield()
        panel._on_enviar(None)
        wx.SafeYield()
        self.assertEqual(self._enviado, ["mensaje"])
        self.assertEqual(panel.texto.GetValue(), "")
        self.assertEqual(panel.texto.GetSize().height, uno)

    def test_p3_al_crecer_la_caja_la_lista_sigue_en_el_ultimo_mensaje(self):
        from guyrapu.ui.skin import listas
        lista, panel = self._armar((plataformas.YOUTUBE,))
        pag = panel.GetParent()
        pag.SetSize(self.frame.GetClientSize())
        pag.Layout()
        wx.SafeYield()
        for numero in range(100):
            lista.Append(f"Autor {numero}: mensaje")
        wx.SafeYield()
        lista.EnsureVisible(lista.GetCount() - 1)
        wx.SafeYield()
        ultimo = lista.GetCount() - 1
        cliente = lista.GetClientSize()
        rect = listas._rect_fila(lista, ultimo)
        self.assertGreaterEqual(rect.top, 0)
        self.assertLessEqual(rect.bottom, cliente.height)
        alto_lista = lista.GetSize().height
        antes = lista.GetTopItem()
        panel.texto.SetValue("uno\ndos\ntres")
        wx.SafeYield()
        cliente = lista.GetClientSize()
        rect = listas._rect_fila(lista, ultimo)
        self.assertGreaterEqual(rect.top, 0)
        self.assertLessEqual(rect.bottom, cliente.height)
        self.assertLess(lista.GetSize().height, alto_lista)
        self.assertGreater(lista.GetTopItem(), antes)
        panel.texto.SetValue("")
        wx.SafeYield()
        lista.SetFirstItem(0)
        wx.SafeYield()
        self.assertEqual(lista.GetTopItem(), 0)
        panel.texto.SetValue("uno\ndos\ntres")
        wx.SafeYield()
        self.assertEqual(lista.GetTopItem(), 0)

    def test_p3_al_crecer_la_caja_no_mueve_foco_cursor_ni_anuncia(self):
        _lista, panel = self._armar((plataformas.YOUTUBE,))
        pag = panel.GetParent()
        self.frame.SetSize((1200, 400))
        pag.SetSize(self.frame.GetClientSize())
        pag.Layout()
        panel.texto.SetValue("palabra " * 12)
        wx.SafeYield()
        panel.texto.SetFocus()
        panel.texto.SetInsertionPoint(5)
        panel.texto.SetSelection(2, 8)
        antes = (wx.Window.FindFocus(), panel.texto.GetInsertionPoint(),
                 panel.texto.GetSelection())
        with mock.patch.object(gui_redactar, "_anunciar") as anunciar:
            self.frame.SetSize((400, 400))
            pag.SetSize(self.frame.GetClientSize())
            pag.Layout()
            wx.SafeYield()
        self.assertIs(wx.Window.FindFocus(), antes[0])
        self.assertEqual(panel.texto.GetInsertionPoint(), antes[1])
        self.assertEqual(panel.texto.GetSelection(), antes[2])
        anunciar.assert_not_called()

    def test_p10_al_enfocar_el_cuadro_se_avisa_solo_una_vez(self):
        enfoques = []
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK),
            al_enfocar=lambda: enfoques.append(1))
        panel.texto.SetFocus()
        wx.SafeYield()
        self.assertEqual(len(enfoques), 1)
        antes = len(enfoques)
        panel.texto.SetValue("hola")
        wx.SafeYield()
        self.assertEqual(len(enfoques), antes)

    def test_devolver_guarda_el_par_texto_y_red_y_lo_repone(self):
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        panel.envio.SetSelection(1)
        panel._on_elegir_destino(None)
        panel.texto.SetValue("nuevo")
        self.assertFalse(panel.devolver("viejo", plataformas.TIKTOK))
        self.assertEqual(panel.envio.GetSelection(), 1)
        panel._on_enviar(None)
        self.assertEqual(self._enviado, ["nuevo"])
        self.assertEqual(panel.texto.GetValue(), "viejo")
        self.assertEqual(panel.envio.GetSelection(), 2)
        self.assertEqual(panel.redes_elegidas(), (plataformas.TIKTOK,))
        self.assertEqual(panel.texto.GetInsertionPoint(), len("viejo"))

    def test_p9_sin_cambios_no_repite_etiquetas_ni_seleccion(self):
        _lista, panel = self._armar(
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        with mock.patch.object(panel.envio, "Set") as poner, \
                mock.patch.object(panel.envio, "SetSelection") as seleccionar, \
                mock.patch.object(panel.boton, "SetLabel") as rotular:
            panel.actualizar_redes(
                (plataformas.YOUTUBE, plataformas.TIKTOK),
                {plataformas.YOUTUBE: "", plataformas.TIKTOK: ""},
                {plataformas.YOUTUBE: 200, plataformas.TIKTOK: 150})
        poner.assert_not_called()
        seleccionar.assert_not_called()
        rotular.assert_not_called()


class _MenuFalso:

    def __init__(self):
        self.etiquetas = {}
        self.handlers = {}
        self.deshabilitados = set()
        self.orden = []

    def Append(self, identificador, etiqueta):
        self.etiquetas[identificador] = etiqueta
        self.orden.append(identificador)

    def AppendSeparator(self):
        pass

    def Bind(self, _evento, handler, id):
        self.handlers[id] = handler

    def Enable(self, identificador, habilitado):
        if not habilitado:
            self.deshabilitados.add(identificador)

    def Destroy(self):
        pass


class TestResponderDesdeElMenu(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def tearDown(self):
        alias.usar({})

    def _registro(self, plataforma="youtube", autor="Ana"):
        return MensajeChat(
            plataforma=plataforma, autor=autor, identificador="CANAL",
            texto="hola", hora="12:00", tipo="text", monto="")

    def _acciones(self, registro, motivo=""):
        self.enviado = []
        self.panel = gui_redactar.PanelRedactar(
            self.frame, "&Mensaje:", 200, self.enviado.append)
        self.addCleanup(self.panel.Destroy)
        self.panel.establecer_motivo(motivo)
        padre = types.SimpleNamespace(
            _panel_redactar=self.panel,
            sesion=types.SimpleNamespace(live_chat_id=""))
        acciones = chat_acciones.AccionesChat(
            mock.Mock(), mock.Mock(), mock.Mock(), {}, lambda: None, padre)
        acciones._get_selected_data = lambda: registro
        acciones._autor_esta_silenciado = lambda autor: False
        return acciones

    def _armar_menu(self, acciones):
        menu = _MenuFalso()
        with mock.patch.object(gui.wx, "Menu", return_value=menu), \
                mock.patch.object(gui.wx, "NewIdRef",
                                  side_effect=range(1, 50)):
            acciones._mostrar_menu_chat()
        return menu

    def _elegir(self, menu, etiqueta):
        identificador = next(i for i, texto in menu.etiquetas.items()
                             if texto == etiqueta)
        with mock.patch.object(gui.wx, "CallAfter",
                               side_effect=lambda fn, *a: fn(*a)):
            menu.handlers[identificador](None)

    def test_youtube_con_arroba_menciona_y_no_envia(self):
        acciones = self._acciones(self._registro(autor="@AnaReal"))
        menu = self._armar_menu(acciones)
        etiquetas = [menu.etiquetas[i] for i in menu.orden
                     if i in menu.etiquetas]
        self.assertIn("Responder a @AnaReal", etiquetas)
        self.assertLess(etiquetas.index("Responder a @AnaReal"),
                        etiquetas.index("Silenciar voz de @AnaReal"))
        with mock.patch.object(gui_redactar.PanelRedactar,
                               "enfocar") as enfocar:
            self._elegir(menu, "Responder a @AnaReal")
        self.assertEqual(self.panel.texto.GetValue(), "@AnaReal ")
        self.assertEqual(self.panel.texto.GetInsertionPoint(),
                         len("@AnaReal "))
        enfocar.assert_called_once()
        self.assertEqual(self.enviado, [])

    def test_youtube_con_alias_usa_alias_visible_y_autor_real_en_la_mencion(self):
        alias.usar({"carlosreal": "Carlos"})
        acciones = self._acciones(self._registro(autor="CarlosReal"))
        menu = self._armar_menu(acciones)
        self.assertIn("Responder a Carlos", menu.etiquetas.values())
        self.panel.texto.SetValue("hola")
        self.panel.texto.SetInsertionPoint(1)
        self._elegir(menu, "Responder a Carlos")
        self.assertEqual(self.panel.texto.GetValue(), "@CarlosReal hola")
        self.assertEqual(self.panel.texto.GetInsertionPoint(),
                         len("@CarlosReal hola"))

    def test_tiktok_tiene_responder_a(self):
        acciones = self._acciones(
            self._registro(plataforma="tiktok", autor="Ana"))
        menu = self._armar_menu(acciones)
        self.assertIn("Responder a Ana", menu.etiquetas.values())
        with mock.patch.object(gui_redactar.PanelRedactar,
                               "enfocar") as enfocar:
            self._elegir(menu, "Responder a Ana")
        self.assertEqual(self.panel.texto.GetValue(), "@Ana ")
        enfocar.assert_called_once()

    def test_sin_poder_escribir_queda_desactivada_y_dice_por_que(self):
        acciones = self._acciones(
            self._registro(autor="Ana"), motivo="Inicia sesión en Preferencias")
        menu = self._armar_menu(acciones)
        etiqueta = "Responder a Ana (inicia sesión en Preferencias)"
        self.assertIn(etiqueta, menu.etiquetas.values())
        identificador = next(i for i, texto in menu.etiquetas.items()
                             if texto == etiqueta)
        self.assertIn(identificador, menu.deshabilitados)


class TestDialogoRedactar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def dialogo(self, texto="mensaje", motivo=""):
        llamadas = []
        dialogo = gui_redactar.DialogoRedactar(
            self.frame, "&Comentario:", 200, llamadas.append, motivo=motivo)
        dialogo.panel.texto.SetValue(texto)
        dialogo._llamadas = llamadas
        return dialogo

    def test_publicar_llama_al_enviar_una_vez_con_el_texto(self):
        dialogo = self.dialogo()
        with mock.patch.object(dialogo, "EndModal"):
            dialogo.panel._on_enviar(None)
        self.assertEqual(dialogo._llamadas, ["mensaje"])
        destruir(dialogo)

    def test_publicar_guarda_el_texto_enviado(self):
        dialogo = self.dialogo("  mensaje  ")
        with mock.patch.object(dialogo, "EndModal"):
            dialogo.panel._on_enviar(None)
        self.assertEqual(dialogo.texto_enviado, "mensaje")
        destruir(dialogo)

    def test_motivo_no_llama_al_enviar(self):
        dialogo = self.dialogo(motivo="Inicia sesión")
        with mock.patch.object(gui_redactar, "_anunciar"):
            dialogo.panel._on_enviar(None)
        self.assertEqual(dialogo._llamadas, [])
        destruir(dialogo)


# La etiqueta del panel suelto la armaba `guyrapu/ui/gui.py` («&Mensaje:»):
# ya pasa por gettext, así que no queda pendiente. La comparación es exacta
# en los dos sentidos: falla si aparece un texto nuevo sin envolver.
PENDIENTES_REDACTAR = ()


class TestPseudoRedactar(unittest.TestCase):
    # Pseudotraducción: abre ventanas.

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def test_panel_con_etiqueta_marcada_no_deja_nada(self):
        with con_pseudo():
            panel = gui_redactar.PanelRedactar(
                self.frame, _("&Mensaje:"), 200, lambda texto: None)
            sin_marcar = textos_sin_marcar(panel)
        panel.Destroy()
        self.assertEqual(sin_marcar, list(PENDIENTES_REDACTAR))

    def test_dialogo_sin_texto_ajeno_no_deja_nada(self):
        with con_pseudo():
            dialogo = gui_redactar.DialogoRedactar(
                self.frame, _("Co&mentario:"), 200, lambda texto: None,
                titulo=_("Comentar"), nombre_texto=_("Texto del comentario"),
                nombre_boton=_("Publicar"))
            sin_marcar = textos_sin_marcar(dialogo)
        destruir(dialogo)
        self.assertEqual([], sin_marcar)

    def test_valores_por_defecto_salen_marcados(self):
        with con_pseudo():
            dialogo = gui_redactar.DialogoRedactar(
                self.frame, _("Co&mentario:"), 200, lambda texto: None)
            titulo = dialogo.GetTitle()
            nombre_texto = dialogo.panel.texto.GetName()
            boton = dialogo.panel.boton.GetLabel()
        destruir(dialogo)
        for texto in (titulo, nombre_texto, boton):
            self.assertTrue(texto.startswith("[¡"), texto)


class TestDisenioComun(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def test_geometria_del_cuadro(self):
        cuadro = gui_redactar.DialogoRedactar(
            self.frame, "&Comentario:", 200, lambda texto: None)
        self.addCleanup(destruir, cuadro)
        ancho, alto = cuadro.GetSize()
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO)
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO)
        rotulo = cuadro.panel.etiqueta
        texto = rect_visible(cuadro.panel.texto)
        self.assertEqual(
            rotulo.GetPosition().y + rotulo.GetSize().height,
            texto.y - formulario.ETIQUETA_A_CONTROL)
        self.assertEqual(rotulo.GetPosition().x, texto.x)
        cliente = cuadro.GetClientSize()
        self.assertEqual(texto.width,
                         cliente.width - 2 * formulario.MARGEN)
        self.assertGreaterEqual(
            texto.height,
            4 * cuadro.panel.texto.GetCharHeight() + 12)
        botones = [cuadro.panel.boton,
                   cuadro.FindWindowByName("Cancelar")]
        self.assertEqual(len({b.GetPosition().y for b in botones}), 1)
        self.assertEqual(
            cliente.width - max(b.GetPosition().x + b.GetSize().width
                                for b in botones),
            formulario.MARGEN)
        self.assertEqual(
            cliente.height - (botones[0].GetPosition().y
                              + botones[0].GetSize().height),
            formulario.MARGEN)
        self.assertEqual(cuadro.panel.boton.GetBackgroundColour(),
                         tema._T.primary)


if __name__ == "__main__":
    unittest.main()
