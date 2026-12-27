# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import types
import unittest
from unittest import mock

import wx

from guyrapu.capture import alias
from guyrapu.core.idioma import _
from guyrapu.ui import chat_acciones, gui, gui_redactar
from guyrapu.ui import formulario, tema
from guyrapu.ui.lista_chat import MensajeChat
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir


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

    def test_tiktok_no_tiene_responder_a(self):
        acciones = self._acciones(
            self._registro(plataforma="tiktok", autor="Ana"))
        menu = self._armar_menu(acciones)
        self.assertFalse(any(texto.startswith("Responder a")
                             for texto in menu.etiquetas.values()))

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
                self.frame, _("&Comentario:"), 200, lambda texto: None,
                titulo=_("Comentar"), nombre_texto=_("Texto del comentario"),
                nombre_boton=_("Publicar"))
            sin_marcar = textos_sin_marcar(dialogo)
        destruir(dialogo)
        self.assertEqual([], sin_marcar)

    def test_valores_por_defecto_salen_marcados(self):
        with con_pseudo():
            dialogo = gui_redactar.DialogoRedactar(
                self.frame, _("&Comentario:"), 200, lambda texto: None)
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
        texto = cuadro.panel.texto
        self.assertEqual(
            rotulo.GetPosition().y + rotulo.GetSize().height,
            texto.GetPosition().y - formulario.ETIQUETA_A_CONTROL)
        self.assertEqual(rotulo.GetPosition().x, texto.GetPosition().x)
        cliente = cuadro.GetClientSize()
        self.assertEqual(texto.GetSize().width,
                         cliente.width - 2 * formulario.MARGEN)
        self.assertGreaterEqual(
            texto.GetMinSize().height, 4 * texto.GetCharHeight() + 12)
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
