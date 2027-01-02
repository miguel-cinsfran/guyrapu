# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cableado de escritura del panel de comentarios."""

import queue
import unittest
from unittest import mock

import wx

from guyrapu.capture import redaccion
from guyrapu.ui import comentarios_lista, fila_comentario, gui_comentarios, tema
from guyrapu.ui import lista_acciones, paleta
from guyrapu.ui.skin import filas
from guyrapu.ui.tema import _T
from guyrapu.youtube import youtube_api
from tests.dobles import capturar
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir


def _tiene_color(imagen, color):
    buscado = (color.Red(), color.Green(), color.Blue())
    for y in range(imagen.GetHeight()):
        for x in range(imagen.GetWidth()):
            if (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                    imagen.GetBlue(x, y)) == buscado:
                return True
    return False


class DialogoFalso:
    instancias = []

    def __init__(self, parent, etiqueta, maximo, enviar, **kwargs):
        self.enviar = enviar
        self.__class__.instancias.append(self)

    def ShowModal(self):
        return wx.ID_OK

    def Destroy(self):
        pass


class TestComentariosPanel(unittest.TestCase):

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

    def setUp(self):
        DialogoFalso.instancias = []
        self.parches = [
            mock.patch.object(gui_comentarios, "DialogoRedactar", DialogoFalso),
            mock.patch.object(gui_comentarios.credenciales, "hay_sesion", return_value=True),
            mock.patch.object(gui_comentarios.youtube_api, "google_disponible", return_value=True),
            mock.patch.object(gui_comentarios, "anunciar"),
            mock.patch.object(gui_comentarios._snd, "reproducir"),
        ]
        for parche in self.parches:
            parche.start()
        self.addCleanup(lambda: [parche.stop() for parche in reversed(self.parches)])
        self.panel = gui_comentarios.ComentariosPanel(
            self.frame, queue.Queue(), {"tamanio_fuente_chat": 12})
        self.addCleanup(destruir, self.panel)

    def test_p6_el_rotulo_de_comentarios_igual_al_del_chat(self):
        etiqueta = self.panel.FindWindowByName("EtiquetaListaComentarios")
        chat = wx.StaticText(self.frame, label="Mensajes del chat:")
        self.addCleanup(destruir, chat)
        tema._titulo(chat)
        self.assertEqual(etiqueta.GetForegroundColour(),
                         chat.GetForegroundColour())
        self.assertEqual(etiqueta.GetFont().GetFaceName(),
                         chat.GetFont().GetFaceName())
        self.assertEqual(etiqueta.GetFont().GetFractionalPointSize(),
                         chat.GetFont().GetFractionalPointSize())
        self.assertEqual(etiqueta.GetFont().GetWeight(),
                         chat.GetFont().GetWeight())

    def _bandas(self, controles):
        bandas = []
        for control in sorted(controles,
                              key=lambda control: control.GetPosition().y):
            arriba = control.GetPosition().y
            abajo = arriba + control.GetSize().height
            if bandas and arriba < bandas[-1][1]:
                bandas[-1] = (bandas[-1][0], max(bandas[-1][1], abajo))
            else:
                bandas.append((arriba, abajo))
        return bandas

    def test_p5_aire_entre_filas_y_margen_al_ancho(self):
        marco = wx.Frame(None, size=(900, 700))
        self.addCleanup(destruir, marco)
        panel = gui_comentarios.ComentariosPanel(
            marco, queue.Queue(), {"tamanio_fuente_chat": 12})
        self.addCleanup(destruir, panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(caja)
        marco.Show()
        marco.SendSizeEvent()
        marco.Layout()
        panel.Layout()
        wx.SafeYield()
        etiqueta = panel.FindWindowByName("EtiquetaListaComentarios")
        etiqueta_orden = panel.FindWindowByName("EtiquetaOrden")
        fila_1 = [etiqueta_orden, panel.cho_orden, panel.btn_aplicar_orden,
                  panel.btn_recargar]
        fila_2 = [panel.btn_mas, panel.btn_comentar]
        anchas_1 = self._bandas(fila_1)
        anchas_2 = self._bandas(fila_2)
        self.assertEqual(len(anchas_1), 1)
        self.assertEqual(len(anchas_2), 1)
        self.assertEqual(panel.lb.GetPosition().y - anchas_1[0][1],
                         etiqueta.GetSize().height + 16)
        marco.SetSize((200, 700))
        marco.SendSizeEvent()
        marco.Layout()
        panel.Layout()
        wx.SafeYield()
        angostas_1 = self._bandas(fila_1)
        angostas_2 = self._bandas(fila_2)
        self.assertGreater(len(angostas_1), 1)
        self.assertGreater(len(angostas_2), 1)
        for bandas in (angostas_1, angostas_2):
            for (_arriba, abajo), (siguiente, _fin) in zip(
                    bandas, bandas[1:]):
                self.assertEqual(siguiente - abajo, 8)

    def test_p3_sin_video_dice_en_la_lista_que_aparecera(self):
        self.assertEqual(self.panel.lb.GetCount(), 1)
        self.assertEqual(
            self.panel.lb.GetString(0),
            "No hay comentarios. Aquí aparecen los que el público deja debajo "
            "de un vídeo de YouTube. Conecta un vídeo o un directo para "
            "verlos.")
        self.assertEqual(self.panel.lb.GetSelection(), 0)

    def test_p3_pasa_por_cargando_sin_comentarios_y_sin_video(self):
        self.panel.set_video("video", autocargar=False)
        self.assertEqual(self.panel.lb.GetString(0),
                         "No hay comentarios para mostrar.")
        gui_comentarios.anunciar.reset_mock()
        with mock.patch.object(gui_comentarios.credenciales, "hay_lectura",
                               return_value=True), \
                mock.patch.object(
                    gui_comentarios.diagnostico, "crear_hilo",
                    side_effect=lambda objetivo, nombre: mock.Mock(
                        start=objetivo)), \
                mock.patch.object(gui_comentarios.wx, "CallAfter"):
            self.panel._cargar_pagina("")
        self.assertEqual(self.panel.lb.GetCount(), 1)
        self.assertEqual(self.panel.lb.GetString(0), "Cargando comentarios…")
        self.assertEqual(self.panel.lb.GetSelection(), 0)
        gui_comentarios.anunciar.assert_called_once_with(
            "Cargando comentarios", urgente=False)
        self.panel._pagina_ok([], "", self.panel._generacion)
        self.assertEqual(self.panel.lb.GetString(0),
                         "No hay comentarios para mostrar.")
        self.assertEqual(self.panel.lb.GetSelection(), 0)
        self.panel.limpiar()
        self.assertEqual(self.panel.lb.GetString(0),
                         "No hay comentarios. Aquí aparecen los que el "
                         "público deja debajo de un vídeo de YouTube. "
                         "Conecta un vídeo o un directo para verlos.")
        self.assertEqual(self.panel.lb.GetSelection(), 0)

    def test_p3_los_avisos_de_error_y_tiktok_siguen_igual(self):
        self.panel.set_video("video", autocargar=False)
        with mock.patch.object(gui_comentarios.youtube_api,
                               "mensaje_error_api", return_value="Falla la red"):
            self.panel._pagina_err(Exception("x"), self.panel._generacion)
        self.assertEqual(self.panel.lb.GetString(0), "Falla la red")
        self.panel.mostrar_no_disponible("No hay comentarios aquí.")
        self.assertEqual(self.panel.lb.GetString(0),
                         "No hay comentarios aquí.")

    def test_la_lista_usa_la_letra_de_la_interfaz(self):
        de_interfaz = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
        self.assertEqual(self.panel.lb.GetFont().GetFaceName(),
                         de_interfaz.GetFaceName())

    def test_comentar_llega_al_envio(self):
        self.panel.set_video("video", autocargar=False)
        self.panel._enviar_escritura = mock.Mock()
        self.panel._comentar()
        DialogoFalso.instancias[0].enviar("texto")
        self.panel._enviar_escritura.assert_called_once()
        accion = self.panel._enviar_escritura.call_args.args[0]
        cliente = mock.Mock()
        accion(cliente)
        cliente.publicar_comentario.assert_called_once_with("video", "texto")

    def test_responder_llega_al_envio(self):
        comentario = youtube_api.Comentario("Ana", "hola", 0, "", 0,
                                             "comentario", "canal")
        self.panel._coms = [comentario]
        self.panel.lb.Append("Ana: hola")
        self.panel.lb.SetSelection(0)
        self.panel._enviar_escritura = mock.Mock()
        self.panel._responder()
        DialogoFalso.instancias[0].enviar("texto")
        self.panel._enviar_escritura.assert_called_once()
        accion = self.panel._enviar_escritura.call_args.args[0]
        cliente = mock.Mock()
        accion(cliente)
        cliente.responder_comentario.assert_called_once_with("comentario", "texto")

    def _con_comentario(self):
        self.panel._coms = [youtube_api.Comentario(
            "Ana", "hola", 0, "", 0, "comentario", "canal")]
        self.panel._lista_acciones.fijar(["Ana: hola"])

    def _etiquetas_del_menu(self):
        menu = self.panel._lista_acciones._construir_menu()
        try:
            return [item.GetItemLabel() for item in menu.GetMenuItems()]
        finally:
            menu.Destroy()

    def test_el_menu_lleva_las_acciones_en_orden_y_con_su_tecla(self):
        self._con_comentario()
        self.assertEqual(self._etiquetas_del_menu(), [
            "Leer en voz alta\tEnter",
            "Copiar comentario\tCtrl+C",
            "Copiar todo (autor: comentario)",
            "Responder…",
        ])

    def test_ctrl_c_copia_el_comentario_elegido(self):
        self._con_comentario()
        with mock.patch.object(gui_comentarios,
                               "copiar_al_portapapeles") as copiar:
            evento = mock.Mock()
            evento.GetKeyCode.return_value = ord("C")
            evento.GetModifiers.return_value = wx.MOD_CONTROL
            self.panel._lista_acciones._al_tecla(evento)
        copiar.assert_called_once_with("hola")

    def test_responder_sin_sesion_anuncia_el_motivo_y_no_abre(self):
        self._con_comentario()
        with mock.patch.object(gui_comentarios.credenciales, "hay_sesion",
                               return_value=False), \
                mock.patch.object(lista_acciones, "anunciar") as anunciar:
            etiquetas = self._etiquetas_del_menu()
            self.assertTrue(self.panel._lista_acciones.ejecutar("responder"))
        self.assertEqual(etiquetas[3],
                         "Responder… (sin sesión de YouTube)")
        self.assertEqual(DialogoFalso.instancias, [])
        anunciar.assert_called_once_with("Sin sesión de YouTube.")

    def test_responder_con_sesion_llama_a_responder(self):
        comentario = youtube_api.Comentario(
            "Ana", "hola", 0, "", 0, "comentario", "canal")
        with mock.patch.object(gui_comentarios.ComentariosPanel,
                               "_responder") as responder:
            panel = gui_comentarios.ComentariosPanel(
                self.frame, queue.Queue(), {"tamanio_fuente_chat": 12})
            self.addCleanup(destruir, panel)
            panel._coms = [comentario]
            panel._lista_acciones.fijar(["Ana: hola"])
            self.assertTrue(panel._lista_acciones.ejecutar("responder"))
        responder.assert_called_once_with()

    def test_sin_comentarios_deja_y_anuncia_la_fila_vacia(self):
        self.panel.set_video("video", autocargar=False)
        gui_comentarios.anunciar.reset_mock()
        self.panel._pagina_ok([], "", self.panel._generacion)
        self.assertEqual(self.panel.lb.GetCount(), 1)
        self.assertEqual(self.panel.lb.GetString(0),
                         "No hay comentarios para mostrar.")
        gui_comentarios.anunciar.assert_called_once_with(
            "No hay comentarios para mostrar.")

    def test_una_accion_sin_comentario_anuncia_la_fila_vacia(self):
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.assertTrue(self.panel._lista_acciones.ejecutar("leer"))
        anunciar.assert_called_once_with(
            "No hay comentarios. Aquí aparecen los que el público deja debajo "
            "de un vídeo de YouTube. Conecta un vídeo o un directo para "
            "verlos.")

    def test_comentar_cerrado_no_abre_dialogo_y_anuncia(self):
        self.panel.set_video("video", autocargar=False)
        self.panel._comentarios_cerrados = True
        self.panel._comentar()
        self.assertEqual(DialogoFalso.instancias, [])
        gui_comentarios.anunciar.assert_called_once_with(
            "Este vídeo tiene los comentarios desactivados")

    def test_error_de_comentarios_cerrados_se_olvida_al_cambiar_video(self):
        self.panel._pagina_err(Exception("commentsDisabled"))
        self.assertTrue(self.panel._comentarios_cerrados)
        self.panel.set_video("video", autocargar=False)
        self.assertFalse(self.panel._comentarios_cerrados)

    def _comentario(self, texto, identificador):
        return youtube_api.Comentario("Ana", texto, 0, "", 0, identificador, "canal")

    def test_la_pagina_de_un_video_anterior_se_descarta(self):
        # Una carga en curso del vídeo anterior que llega tarde no debe
        # aterrizar en el nuevo ni dejar «Cargar más» paginando el viejo.
        self.panel.set_video("viejo", autocargar=False)
        generacion_vieja = self.panel._generacion
        self.panel.set_video("nuevo", autocargar=False)
        self.panel._pagina_ok([self._comentario("del viejo", "c1")], "token-viejo",
                              generacion_vieja)
        self.assertEqual(self.panel.lb.GetCount(), 1)
        self.assertEqual(self.panel.lb.GetString(0),
                         "No hay comentarios para mostrar.")
        self.assertEqual(self.panel._next_token, "")
        self.assertTrue(self.panel.btn_mas.IsEnabled())

    def test_el_error_de_un_video_anterior_se_ignora(self):
        self.panel.set_video("viejo", autocargar=False)
        generacion_vieja = self.panel._generacion
        self.panel.set_video("nuevo", autocargar=False)
        self.panel._pagina_err(Exception("commentsDisabled"), generacion_vieja)
        self.assertFalse(self.panel._comentarios_cerrados)
        gui_comentarios.anunciar.assert_not_called()

    def test_la_pagina_del_video_vigente_si_se_muestra(self):
        self.panel.set_video("nuevo", autocargar=False)
        self.panel._pagina_ok([self._comentario("hola", "c1")], "mas",
                              self.panel._generacion)
        self.assertEqual(self.panel.lb.GetCount(), 1)
        self.assertEqual(self.panel._next_token, "mas")
        self.assertTrue(self.panel.btn_mas.IsEnabled())

    def test_cambiar_de_video_olvida_la_carga_en_curso(self):
        self.panel.set_video("viejo", autocargar=False)
        self.panel._cargando = True
        self.panel.set_video("nuevo", autocargar=False)
        self.assertFalse(self.panel._cargando)
        self.assertTrue(self.panel.btn_recargar.IsEnabled())
        self.panel.limpiar()
        self.assertEqual(self.panel._video_id, "")

    def test_la_carga_lleva_la_generacion_a_la_respuesta(self):
        self.panel.set_video("video", autocargar=False)
        cliente = mock.Mock(leer_comentarios=mock.Mock(return_value=([], "")))
        diferidos = []
        with mock.patch.object(gui_comentarios.credenciales, "hay_lectura", return_value=True), \
                mock.patch.object(self.panel, "_cliente", return_value=cliente), \
                mock.patch.object(gui_comentarios.diagnostico, "crear_hilo",
                                  side_effect=lambda objetivo, nombre: mock.Mock(start=objetivo)), \
                mock.patch.object(gui_comentarios.wx, "CallAfter",
                                  side_effect=lambda fn, *args: diferidos.append((fn, args))):
            self.panel._cargar_pagina("")
        self.assertEqual(diferidos, [(self.panel._pagina_ok, ([], "", self.panel._generacion))])
        gui_comentarios.anunciar.assert_called_once_with("Cargando comentarios", urgente=False)

    def test_aplicar_orden_recarga_pero_elegir_no(self):
        self.panel._recargar = mock.Mock()
        evento = wx.CommandEvent(wx.EVT_CHOICE.typeId, self.panel.cho_orden.GetId())
        evento.SetEventObject(self.panel.cho_orden)
        self.panel.cho_orden.GetEventHandler().ProcessEvent(evento)
        self.panel._recargar.assert_not_called()
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                 self.panel.btn_aplicar_orden.GetId())
        evento.SetEventObject(self.panel.btn_aplicar_orden)
        self.panel.btn_aplicar_orden.GetEventHandler().ProcessEvent(evento)
        self.panel._recargar.assert_called_once()

    def test_p7_comentarios_tiene_el_mismo_color_y_peso_que_un_titulo(self):
        lbl = self.panel.FindWindowByName("EtiquetaListaComentarios")
        referencia = wx.StaticText(self.frame, label="Referencia")
        self.addCleanup(destruir, referencia)
        tema._titulo(referencia)
        self.assertEqual(lbl.GetFont().GetWeight(),
                         referencia.GetFont().GetWeight())
        self.assertEqual(tuple(lbl.GetForegroundColour().Get()),
                         tuple(referencia.GetForegroundColour().Get()))


class TestBotonesDePagina(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def setUp(self):
        self.parches = [
            mock.patch.object(gui_comentarios.credenciales, "hay_lectura", return_value=True),
            mock.patch.object(gui_comentarios.credenciales, "hay_sesion", return_value=True),
            mock.patch.object(gui_comentarios.youtube_api, "google_disponible", return_value=True),
            mock.patch.object(gui_comentarios, "anunciar"),
            mock.patch.object(gui_comentarios._snd, "reproducir"),
        ]
        for parche in self.parches:
            parche.start()
        self.addCleanup(lambda: [parche.stop() for parche in reversed(self.parches)])
        self.panel = gui_comentarios.ComentariosPanel(
            self.frame, queue.Queue(), {"tamanio_fuente_chat": 12})
        self.addCleanup(destruir, self.panel)

    def _pulsar(self, boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)

    def test_los_dos_botones_nunca_se_deshabilitan(self):
        self.assertTrue(self.panel.btn_mas.IsEnabled())
        self.assertTrue(self.panel.btn_recargar.IsEnabled())
        self.panel.set_video("video", autocargar=False)
        self.panel._cargando = True
        self.panel._actualizar_botones()
        self.assertTrue(self.panel.btn_mas.IsEnabled())
        self.assertTrue(self.panel.btn_recargar.IsEnabled())
        self.panel._pagina_ok([], "", self.panel._generacion)
        self.assertTrue(self.panel.btn_mas.IsEnabled())
        self.assertTrue(self.panel.btn_recargar.IsEnabled())
        self.panel._pagina_err(Exception("fallo"), self.panel._generacion)
        self.assertTrue(self.panel.btn_mas.IsEnabled())
        self.assertTrue(self.panel.btn_recargar.IsEnabled())

    def test_cargar_mas_mientras_carga_anuncia_y_no_pide(self):
        self.panel.set_video("video", autocargar=False)
        self.panel._cargando = True
        self.panel._next_token = "mas"
        with mock.patch.object(gui_comentarios.diagnostico, "crear_hilo") as hilo:
            self._pulsar(self.panel.btn_mas)
        hilo.assert_not_called()
        gui_comentarios.anunciar.assert_called_once_with("Cargando comentarios.")

    def test_recargar_mientras_carga_anuncia_y_no_pide(self):
        self.panel.set_video("video", autocargar=False)
        self.panel._cargando = True
        with mock.patch.object(gui_comentarios.diagnostico, "crear_hilo") as hilo:
            self._pulsar(self.panel.btn_recargar)
        hilo.assert_not_called()
        gui_comentarios.anunciar.assert_called_once_with("Cargando comentarios.")

    def test_cargar_mas_sin_paginas_anuncia_y_no_pide(self):
        self.panel.set_video("video", autocargar=False)
        self.panel._next_token = ""
        with mock.patch.object(gui_comentarios.diagnostico, "crear_hilo") as hilo:
            self._pulsar(self.panel.btn_mas)
        hilo.assert_not_called()
        gui_comentarios.anunciar.assert_called_once_with("No hay más comentarios.")

    def test_cargar_mas_anuncia_el_motivo_de_lectura(self):
        casos = [
            ("sin vídeo", "", True, True),
            ("sin google", "video", False, True),
            ("sin clave", "video", True, False),
        ]
        for nombre, video, google, lectura in casos:
            with self.subTest(nombre):
                self.panel.set_video(video, autocargar=False)
                with mock.patch.object(gui_comentarios.youtube_api, "google_disponible",
                                       return_value=google), \
                        mock.patch.object(gui_comentarios.credenciales, "hay_lectura",
                                          return_value=lectura), \
                        mock.patch.object(gui_comentarios.diagnostico, "crear_hilo") as hilo:
                    gui_comentarios.anunciar.reset_mock()
                    self._pulsar(self.panel.btn_mas)
                hilo.assert_not_called()
                esperado = redaccion.motivo_lectura_comentarios(
                    google, lectura, bool(video))
                gui_comentarios.anunciar.assert_called_once_with(
                    esperado.rstrip(".") + ".")

    def test_etiqueta_lleva_el_motivo_y_vuelve_a_la_base(self):
        self.panel.set_video("video", autocargar=False)
        self.assertEqual(self.panel.btn_mas.GetLabel(),
                         "Car&gar más (no hay más comentarios)")
        self.assertEqual(self.panel.btn_recargar.GetLabel(),
                         "&Recargar")
        self.assertEqual(self.panel.btn_mas._rotulo_visible, "Car&gar más")
        self.assertEqual(self.panel.btn_mas.GetToolTipText(),
                         "No hay más comentarios")
        self.panel._next_token = "mas"
        self.panel._actualizar_botones()
        self.assertEqual(self.panel.btn_mas.GetLabel(), "Car&gar más")
        self.assertEqual(self.panel.btn_recargar.GetLabel(),
                         "&Recargar")
        self.assertEqual(self.panel.btn_mas._rotulo_visible, "")
        self.assertEqual(self.panel.btn_mas.GetToolTipText(), "")
        self.panel._cargando = True
        self.panel._actualizar_botones()
        self.assertEqual(self.panel.btn_mas.GetLabel(),
                         "Car&gar más (cargando comentarios)")
        self.assertEqual(self.panel.btn_recargar.GetLabel(),
                         "&Recargar (cargando comentarios)")

    def test_la_pagina_actualiza_la_etiqueta_de_cargar_mas(self):
        self.panel.set_video("video", autocargar=False)
        self.panel._cargando = True
        self.panel._actualizar_botones()
        self.assertEqual(self.panel.btn_mas.GetLabel(),
                         "Car&gar más (cargando comentarios)")
        self.panel._pagina_ok([], "mas", self.panel._generacion)
        self.assertEqual(self.panel.btn_mas.GetLabel(), "Car&gar más")
        self.panel._cargando = True
        self.panel._actualizar_botones()
        self.assertEqual(self.panel.btn_mas.GetLabel(),
                         "Car&gar más (cargando comentarios)")
        self.panel._pagina_ok([], "", self.panel._generacion)
        self.assertEqual(self.panel.btn_mas.GetLabel(),
                         "Car&gar más (no hay más comentarios)")

    def test_etiqueta_sin_video_lleva_el_motivo(self):
        self.panel.limpiar()
        self.assertEqual(
            self.panel.btn_mas.GetLabel(),
            "Car&gar más (conéctate a un vídeo para poder leer los comentarios)")
        self.assertEqual(
            self.panel.btn_recargar.GetLabel(),
            "&Recargar (conéctate a un vídeo para poder leer los "
            "comentarios)")

    def test_cargar_mas_con_paginas_pide_la_siguiente(self):
        self.panel.set_video("video", autocargar=False)
        self.panel._next_token = "mas"
        with mock.patch.object(self.panel, "_cargar_pagina") as cargar:
            self._pulsar(self.panel.btn_mas)
        cargar.assert_called_once_with("mas", desde_boton=True)

    def test_recargar_con_video_vuelve_a_cargar(self):
        self.panel.set_video("video", autocargar=False)
        with mock.patch.object(self.panel, "set_video") as set_video:
            self._pulsar(self.panel.btn_recargar)
        set_video.assert_called_once_with("video", autocargar=True)

    def test_p5_los_botones_usan_el_relleno_secundario_cuando_se_pueden_usar(
            self):
        marco = wx.Frame(None, size=(640, 500))
        self.addCleanup(destruir, marco)
        panel = gui_comentarios.ComentariosPanel(
            marco, queue.Queue(), {"tamanio_fuente_chat": 12})
        self.addCleanup(destruir, panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(caja)
        marco.Show()
        marco.Layout()
        panel.Layout()
        wx.Yield()
        paleta.pintar_ventana(marco)
        panel.Layout()
        wx.Yield()
        panel.set_video("video", autocargar=False)
        panel._pagina_ok(
            [youtube_api.Comentario("Ana", "hola", 0, "", 0, "c1", "canal")],
            "mas", panel._generacion)
        wx.Yield()
        botones = (panel.btn_aplicar_orden, panel.btn_recargar,
                   panel.btn_mas, panel.btn_comentar)
        with mock.patch.object(wx, "GetMousePosition",
                               return_value=wx.Point(-10000, -10000)):
            for boton in botones:
                self.assertFalse(getattr(boton, "_con_motivo", False))
                self.assertTrue(_tiene_color(capturar(boton), _T.tonal))
            panel._cargando = True
            panel._actualizar_botones()
            for boton in (panel.btn_recargar, panel.btn_mas):
                self.assertTrue(boton._con_motivo)
                imagen = capturar(boton)
                self.assertTrue(_tiene_color(imagen, _T.bg))
                self.assertFalse(_tiene_color(imagen, _T.tonal))


class TestComentariosLista(unittest.TestCase):

    def test_p3_poner_vacio_y_aviso_usan_los_textos_de_redaccion(self):
        llamadas = []

        class Lista:
            def fijar(self, textos, vacio=None, **_kwargs):
                llamadas.append((textos, vacio))

        lista = Lista()
        comentarios_lista.poner_vacio_comentarios(lista, False)
        comentarios_lista.poner_vacio_comentarios(lista, True, True)
        coms = ["uno"]
        comentarios_lista.poner_aviso_comentarios(coms, lista, "Aviso")
        self.assertEqual(llamadas, [
            ([], redaccion.texto_lista_comentarios(False, False)),
            ([], redaccion.texto_lista_comentarios(True, True)),
            ([], "Aviso"),
        ])
        self.assertEqual(coms, [])

    def test_p3_sabe_si_la_pagina_es_de_otro_video(self):
        self.assertFalse(comentarios_lista.es_de_otro_video(None, 2))
        self.assertFalse(comentarios_lista.es_de_otro_video(2, 2))
        self.assertTrue(comentarios_lista.es_de_otro_video(1, 2))


class TestOrillaComentarios(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def setUp(self):
        self.panel = gui_comentarios.ComentariosPanel(
            self.frame, queue.Queue(), {"tamanio_fuente_chat": 12})
        self.addCleanup(destruir, self.panel)
        self.panel._lista_acciones.fijar(["Ana: hola", "Luis: chau"])
        self.parche_sonido = mock.patch.object(
            gui_comentarios._snd, "reproducir")
        self.reproducir = self.parche_sonido.start()
        self.addCleanup(self.parche_sonido.stop)

    def _tecla(self, codigo):
        evento = mock.Mock()
        evento.GetKeyCode.return_value = codigo
        evento.ControlDown.return_value = False
        self.panel._lista_acciones._vacio._al_tecla(evento)
        return evento

    def test_arriba_en_primera_fila_suena_y_se_omite(self):
        self.panel.lb.SetSelection(0)
        evento = self._tecla(wx.WXK_UP)
        self.reproducir.assert_called_once_with("orilla")
        evento.Skip.assert_called_once_with()

    def test_abajo_en_ultima_fila_suena_y_se_omite(self):
        self.panel.lb.SetSelection(1)
        evento = self._tecla(wx.WXK_DOWN)
        self.reproducir.assert_called_once_with("orilla")
        evento.Skip.assert_called_once_with()

    def test_arriba_en_segunda_fila_no_suena(self):
        self.panel.lb.SetSelection(1)
        evento = self._tecla(wx.WXK_UP)
        self.reproducir.assert_not_called()
        evento.Skip.assert_called_once_with()


    def test_p1_cada_comentario_se_dibuja_con_su_fila(self):
        c1 = youtube_api.Comentario("Ana", "hola", 4, "", 2, "c1", "canal")
        c2 = youtube_api.Comentario("Luis", "chau", 0, "", 0, "c2", "canal", True)
        self.panel.set_video("video", autocargar=False)
        self.panel._pagina_ok([c1, c2], "", self.panel._generacion)
        dibujada = filas.funcion(self.panel.lb)
        self.assertEqual(dibujada(0), fila_comentario.fila(c1))
        self.assertEqual(dibujada(1), fila_comentario.fila(c2))
        self.assertTrue(filas.titulo_negrita(self.panel.lb))

    def test_p2_la_respuesta_va_con_sangria_de_24_y_el_comentario_sin(self):
        c1 = youtube_api.Comentario("Ana", "hola", 4, "", 2, "c1", "canal")
        c2 = youtube_api.Comentario("Luis", "chau", 0, "", 0, "c2", "canal", True)
        self.panel.set_video("video", autocargar=False)
        self.panel._pagina_ok([c1, c2], "", self.panel._generacion)
        dibujada = filas.funcion(self.panel.lb)
        self.assertEqual(dibujada(0).sangria, 0)
        self.assertEqual(dibujada(1).sangria, 24)

    def test_p1_el_aviso_no_tiene_fila_dibujada(self):
        self.panel.mostrar_no_disponible("Sin comentarios aquí.")
        self.assertIsNone(filas.funcion(self.panel.lb)(0))

    def test_p3_la_lista_no_tiene_barra_horizontal(self):
        self.assertFalse(self.panel.lb.GetWindowStyle() & wx.LB_HSCROLL)

    def test_p3_con_contraste_alto_la_lista_conserva_la_barra(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            panel = gui_comentarios.ComentariosPanel(
                self.frame, queue.Queue(), {"tamanio_fuente_chat": 12})
        self.addCleanup(destruir, panel)
        self.assertTrue(panel.lb.GetWindowStyle() & wx.LB_HSCROLL)

    def test_p4_recargar_se_llama_recargar_y_conserva_su_nombre(self):
        with mock.patch.object(gui_comentarios.credenciales, "hay_lectura", return_value=False):
            self.panel.set_video("video", autocargar=False)
        self.assertEqual(self.panel.btn_recargar._rotulo_visible, "&Recargar")
        self.assertEqual(self.panel.btn_recargar.GetName(), "RecargarComentarios")


class TestFormatoPseudo(unittest.TestCase):
    # Sin ventana: fila_comentario no toca wx, solo arma el texto de la fila.

    def _comentario(self):
        return youtube_api.Comentario("Ana", "hola", 2, "", 1, "c1", "canal")

    def test_fila_marca_lo_propio_y_conserva_los_datos(self):
        with con_pseudo():
            texto = redaccion.fila_comentario(self._comentario())
            respuesta = redaccion.fila_comentario(
                youtube_api.Comentario("Luis", "chau", 0, "", 0, "c2", "canal", True))
        for fila in (texto, respuesta):
            self.assertTrue(fila.startswith("[¡"))
        self.assertIn("Ana", texto)
        self.assertIn("hola", texto)
        self.assertIn("Luis", respuesta)


class TestPseudoVentana(unittest.TestCase):
    """Pseudotraducción del panel."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with mock.patch.object(gui_comentarios.credenciales, "hay_sesion", return_value=True), \
                mock.patch.object(gui_comentarios.youtube_api, "google_disponible", return_value=True):
            with con_pseudo():
                panel = gui_comentarios.ComentariosPanel(self.frame, queue.Queue(), {"tamanio_fuente_chat": 12})
                panel.set_video("video", autocargar=False)
                sin_marcar = textos_sin_marcar(panel)
        self.addCleanup(destruir, panel)
        self.assertEqual([], sin_marcar)


class TestPseudoAvisos(unittest.TestCase):
    """Anuncios propios salen marcados; los motivos de redaccion no entran."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def _panel(self):
        panel = gui_comentarios.ComentariosPanel(self.frame, queue.Queue(), {"tamanio_fuente_chat": 12})
        self.addCleanup(destruir, panel)
        return panel

    def test_avisos_propios_salen_marcados(self):
        panel = self._panel()
        panel._coms = [youtube_api.Comentario("Ana", "hola", 0, "", 0, "c1", "canal")]
        panel.lb.Append("Ana: hola")
        panel.lb.SetSelection(wx.NOT_FOUND)
        captados = []
        with con_pseudo(), mock.patch.object(gui_comentarios, "anunciar", captados.append):
            panel._leer()
            panel._copiar()
            panel._copiar_todo()
            panel._enviar_escritura = mock.Mock()
            panel._comentar_cerrado = False
            panel._pagina_ok([], "", panel._generacion)
        self.assertTrue(captados)
        for frase in captados:
            self.assertTrue(frase.startswith("[¡"), frase)

    def test_cuadro_propio_y_mensaje_marcados(self):
        panel = self._panel()
        captado = {}

        def caja(padre, mensaje, titulo, etiqueta_ok, *, icono=None):
            captado["mensaje"] = mensaje
            captado["titulo"] = titulo
            return wx.ID_OK

        with con_pseudo(), mock.patch.object(gui_comentarios.confirmar, "avisar", caja), \
                mock.patch.object(gui_comentarios._snd, "reproducir"), \
                mock.patch.object(gui_comentarios, "anunciar"):
            panel._escritura_err(Exception("commentsDisabled"))
        self.assertTrue(captado["titulo"].startswith("[¡"))
        self.assertTrue(captado["mensaje"].startswith("[¡"))


class TestColumnasPseudo(unittest.TestCase):
    """La ayuda lee las cabeceras de columna de los ListCtrl."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.frame = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.frame)
        del cls.frame
        del cls.app

    def test_lee_cabeceras_de_columna(self):
        lista = wx.ListCtrl(self.frame, style=wx.LC_REPORT)
        lista.InsertColumn(0, "Sin envolver")
        self.assertEqual(textos_sin_marcar(self.frame), ["Sin envolver"])

    def test_ignora_la_columna_interna_del_listbook(self):
        libro = wx.Listbook(self.frame)
        self.addCleanup(destruir, libro)
        libro.AddPage(wx.Panel(libro), "Pagina")
        lista = wx.ListCtrl(libro.GetPage(0), style=wx.LC_REPORT)
        lista.InsertColumn(0, "Sin envolver")
        self.assertEqual(
            textos_sin_marcar(self.frame, propios=("Pagina",)), ["Sin envolver"])


if __name__ == "__main__":
    unittest.main()
