# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la búsqueda y el primer plano de la ventana de OBS."""

import ctypes
import threading
import time
import unittest
from ctypes import wintypes
from types import SimpleNamespace
from unittest import mock

import wx

from tests.pseudo_prueba import con_pseudo
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible
from guyrapu.core.idioma import _
from guyrapu.obs import estado_panel, obs_cliente, obs_general, obs_ventana
from guyrapu.ui import escena_pagina_audio
from guyrapu.ui import escena_pagina_escena
from guyrapu.ui import escena_pagina_fuentes
from guyrapu.ui import gui_grabaciones
from guyrapu.ui import gui_transmision
from guyrapu.ui import obs_conexion
from guyrapu.ui import obs_pagina_general
from guyrapu.ui import obs_pagina_perfiles
from guyrapu.ui import obs_ventana as panel_obs
from guyrapu.ui import operaciones_obs
from guyrapu.ui import banda, formulario, tema
from guyrapu.ui.skin import botones, filas as skin_filas
from tests.test_gui_transmision import GestorFalso


class TestMostrar(unittest.TestCase):

    def test_sin_ventana_avisa_que_obs_no_esta_abierto(self):
        self.assertEqual(
            obs_ventana.mostrar(buscar=lambda: None),
            obs_ventana.TEXTO_SIN_OBS)

    def test_ventana_traida_no_devuelve_texto(self):
        self.assertEqual(
            obs_ventana.mostrar(buscar=lambda: 1234, traer=lambda h: True),
            "")

    def test_ventana_no_traida_avisa_el_fallo(self):
        vistos = []
        self.assertEqual(
            obs_ventana.mostrar(
                buscar=lambda: 5678,
                traer=lambda h: vistos.append(h) or False),
            obs_ventana.TEXTO_SIN_FRENTE)
        self.assertEqual(vistos, [5678])

    def test_buscar_que_lanza_cuenta_como_no_encontrado(self):
        def buscar():
            raise OSError("fallo de ctypes")

        self.assertEqual(
            obs_ventana.mostrar(buscar=buscar),
            obs_ventana.TEXTO_SIN_OBS)


class TestMostrarTrabada(unittest.TestCase):

    def test_ventana_trabada_avisa_y_no_la_trae(self):
        traidas = []
        self.assertEqual(
            obs_ventana.mostrar(
                buscar=lambda: 1234,
                trabada=lambda h: True,
                traer=lambda h: traidas.append(h) or True),
            obs_ventana.TEXTO_OBS_TRABADO)
        self.assertEqual(traidas, [])

    def test_ventana_no_trabada_la_trae_como_hoy(self):
        traidas = []
        self.assertEqual(
            obs_ventana.mostrar(
                buscar=lambda: 5678,
                trabada=lambda h: False,
                traer=lambda h: traidas.append(h) or True),
            "")
        self.assertEqual(traidas, [5678])


class TestPseudoTextos(unittest.TestCase):
    """Bajo pseudotraducción, cada frase al usuario sale marcada."""

    def test_avisos_salen_marcados(self):
        def buscar():
            raise OSError("fallo de ctypes")

        with con_pseudo():
            marcados = [
                obs_ventana.mostrar(buscar=lambda: None),
                obs_ventana.mostrar(buscar=buscar),
                obs_ventana.mostrar(
                    buscar=lambda: 5678, traer=lambda h: False),
                obs_ventana.mostrar(
                    buscar=lambda: 1234, trabada=lambda h: True),
                _(obs_ventana.TEXTO_SIN_OBS),
                _(obs_ventana.TEXTO_SIN_FRENTE),
                _(obs_ventana.TEXTO_OBS_TRABADO),
            ]
        for texto in marcados:
            with self.subTest(texto=texto):
                self.assertTrue(texto.startswith("[¡"), texto)


class TestBuscarVentanaReal(unittest.TestCase):

    def test_buscar_ventana_no_lanza_y_da_none_o_entero(self):
        resultado = obs_ventana.buscar_ventana()
        self.assertTrue(resultado is None or isinstance(resultado, int))


class TestVentanaTrabadaReal(unittest.TestCase):

    def test_el_escritorio_no_esta_trabado(self):
        user32 = ctypes.WinDLL("user32")
        user32.GetDesktopWindow.argtypes = []
        user32.GetDesktopWindow.restype = wintypes.HWND
        escritorio = user32.GetDesktopWindow()
        self.assertTrue(escritorio)
        self.assertFalse(obs_ventana._ventana_trabada(escritorio))


class TestProcesoObs(unittest.TestCase):

    def test_el_proceso_de_obs_se_compara_con_la_constante(self):
        from guyrapu.obs import obs_activacion

        def _pid(_ventana, destino):
            destino._obj.value = 123

        user32 = mock.MagicMock()
        user32.GetWindowThreadProcessId.side_effect = _pid
        kernel32 = mock.MagicMock()
        kernel32.OpenProcess.return_value = 7
        with mock.patch.object(obs_activacion, "EJECUTABLE_OBS", "otro.exe"), \
                mock.patch.object(obs_ventana, "_nombre_ejecutable",
                                  return_value="OTRO.EXE"):
            self.assertTrue(obs_ventana._es_proceso_obs(user32, kernel32, 1))


class TestTraerAsync(unittest.TestCase):

    def test_trae_con_showwindowasync(self):
        user32 = mock.MagicMock()
        with mock.patch.object(
                obs_ventana.ctypes, "WinDLL", return_value=user32):
            self.assertTrue(obs_ventana._traer(1234))
        self.assertTrue(user32.ShowWindowAsync.called)
        self.assertFalse(user32.ShowWindow.called)


class TestBotonCerrarObs(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _pagina(self, al_cerrar=None):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = obs_pagina_general.PaginaGeneral(
            marco, lambda: None, lambda: None,
            al_cerrar or (lambda: None))
        self.addCleanup(destruir, pagina)
        return pagina

    def test_boton_con_nombre_accesible_despues_de_mostrar(self):
        pagina = self._pagina()
        self.assertEqual(pagina.btn_cerrar.GetLabel(), _("&Cerrar OBS"))
        self.assertEqual(pagina.btn_cerrar.GetName(), _("Cerrar OBS"))
        self.assertTrue(pagina.btn_cerrar.IsEnabled())
        self.assertIn(pagina.btn_cerrar, pagina.acciones)
        self.assertIs(pagina.btn_mostrar.GetNextSibling(),
                      pagina.btn_cerrar)

    def test_pulsarlo_llama_a_al_cerrar(self):
        llamadas = []
        pagina = self._pagina(lambda: llamadas.append("cerrar"))
        evento = wx.CommandEvent(
            wx.EVT_BUTTON.typeId, pagina.btn_cerrar.GetId())
        pagina.btn_cerrar.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(llamadas, ["cerrar"])


class TestPaginaGeneral(unittest.TestCase):
    """La lista de General, sus estados, su botón y su acción de copiar."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _pagina(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = obs_pagina_general.PaginaGeneral(
            marco, lambda: None, lambda: None, lambda: None)
        self.addCleanup(destruir, pagina)
        return pagina

    def _estado(self, destino="YouTube", problemas=(), microfono="Mic/Aux",
                silenciado=False, escena="Principal"):
        return estado_panel.resumir(
            destino, {"outputActive": False, "outputDuration": 0},
            {"outputActive": False, "outputPaused": False,
             "outputTimecode": "00:00:00.000"},
            escena, microfono, silenciado, problemas)

    def _estadisticas(self, disco_mb=80 * 1024, cpu=12.6):
        return {
            "cpuUsage": cpu,
            "outputSkippedFrames": 3,
            "outputTotalFrames": 100,
            "renderSkippedFrames": 5,
            "renderTotalFrames": 200,
            "availableDiskSpace": disco_mb,
        }

    def _mostrar(self, pagina, estado, perfil="Perfil",
                 disco_mb=80 * 1024, cpu=12.6):
        pagina.mostrar(obs_general.resumen(
            estado, perfil, self._estadisticas(disco_mb, cpu)))

    def _fila(self, pagina, indice):
        return skin_filas.funcion(pagina.lista)(indice)

    def test_solo_tiene_la_lista_y_los_tres_botones_con_ocho_entre_ellos(
            self):
        pagina = self._pagina()
        self.assertEqual(
            pagina.acciones,
            (pagina.lista, pagina.btn_actualizar,
             pagina.btn_mostrar, pagina.btn_cerrar))
        for nombre in ("btn_probar_equipo", "btn_probar_conexion"):
            with self.subTest(nombre=nombre):
                self.assertFalse(hasattr(pagina, nombre))
        caja = pagina.GetSizer().GetItem(0).GetSizer()
        fila = caja.GetItem(4).GetSizer()
        self.assertEqual(
            [fila.GetItem(indice).GetWindow() for indice in (0, 2, 4)],
            [pagina.btn_actualizar, pagina.btn_mostrar, pagina.btn_cerrar])
        self.assertEqual(fila.GetItem(1).GetSpacer().GetWidth(), 8)
        self.assertEqual(fila.GetItem(3).GetSpacer().GetWidth(), 8)

    def test_p1_lista_nombre_y_valor_con_el_texto_entero_de_hoy(self):
        pagina = self._pagina()
        self._mostrar(pagina, self._estado())
        lista = pagina.lista
        self.assertEqual(lista.GetName(), "Estado")
        self.assertTrue(skin_filas.compacta(lista))
        self.assertTrue(skin_filas.titulo_negrita(lista))
        lineas = [
            "Preparado para transmitir a YouTube",
            "Escena actual: Principal",
            "Micrófono Mic/Aux: activado",
            "Grabación: detenida",
            "Conectado con OBS. Perfil: Perfil.",
            "Uso de CPU: 13 %.",
            "Fotogramas omitidos por retraso en la codificación: 3 de 100.",
            "Fotogramas perdidos por retraso de procesamiento: 5 de 200.",
            "Espacio en disco disponible: 80,0 GB.",
        ]
        self.assertEqual(lista.GetStrings(), lineas)
        self.assertEqual(pagina.texto(), "\n".join(lineas))
        nombres = ["Transmisión", "Escena", "Micrófono", "Grabación",
                   "Perfil", "Uso de CPU", "Fotogramas omitidos",
                   "Fotogramas perdidos", "Espacio en disco"]
        valores = ["Preparado para transmitir a YouTube", "Principal",
                   "Mic/Aux: activado", "detenida", "Perfil", "13 %",
                   "3 de 100", "5 de 200", "80,0 GB"]
        for indice, (nombre, valor) in enumerate(zip(nombres, valores)):
            with self.subTest(indice=indice):
                self.assertEqual(
                    self._fila(pagina, indice),
                    skin_filas.Fila(nombre, valor))

    def test_p2_lo_que_pide_atencion_va_primero_y_lleva_warning(self):
        casos = (
            ("sin destino", self._estado(destino=""), 80 * 1024,
             "Elige a dónde transmitir", "Transmisión",
             "Elige a dónde transmitir"),
            ("revisar", self._estado(
                problemas=("El micrófono está silenciado.",)), 80 * 1024,
             "Revisa antes de transmitir: El micrófono está silenciado.",
             "Transmisión",
             "Revisa antes de transmitir: El micrófono está silenciado."),
            ("poco disco", self._estado(), 2048,
             "Espacio en disco disponible: 2,0 GB, queda poco espacio.",
             "Espacio en disco", "2,0 GB, queda poco espacio"),
        )
        for nombre, estado, disco, texto, rotulo, valor in casos:
            with self.subTest(caso=nombre):
                pagina = self._pagina()
                self._mostrar(pagina, estado, disco_mb=disco)
                self.assertEqual(pagina.lista.GetStrings()[0], texto)
                self.assertEqual(
                    self._fila(pagina, 0),
                    skin_filas.Fila(rotulo, valor, "", "warning"))
                atencion = [skin_filas.funcion(pagina.lista)(indice).marca
                            for indice in range(pagina.lista.GetCount())]
                self.assertEqual(atencion, ["warning"] + [""] * 8)

    def test_p2_con_disco_sano_y_destino_ninguna_fila_pide_atencion(self):
        pagina = self._pagina()
        self._mostrar(pagina, self._estado(), disco_mb=80 * 1024)
        marcas = [skin_filas.funcion(pagina.lista)(indice).marca
                  for indice in range(pagina.lista.GetCount())]
        self.assertEqual(marcas, [""] * 9)

    def test_p3_sin_conexion_o_conectando_es_una_fila_vacia_con_su_texto(
            self):
        pagina = self._pagina()
        for conexion in (estado_panel.CONEXION_CONECTANDO,
                         estado_panel.CONEXION_SIN_CONEXION):
            with self.subTest(conexion=conexion):
                vacio = estado_panel.texto_lista(conexion)
                pagina.mostrar_aviso(vacio)
                self.assertEqual(pagina.lista.GetStrings(), [vacio])
                self.assertEqual(pagina.lista.GetSelection(), 0)
                self.assertTrue(pagina.lista.lista_acciones.vacia())
                self.assertIsNone(self._fila(pagina, 0))
                self.assertEqual(pagina.texto(), vacio)

    def test_p4_conectar_es_principal_sin_conexion_y_actualizar_comun(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        pagina = self._pagina()
        boton = pagina.btn_actualizar
        pagina.fijar_conexion(False)
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()), "Conectar")
        self.assertEqual(boton.GetName(), "Conectar")
        self.assertEqual(boton.GetBackgroundColour(), tema._T.primary)
        pagina.fijar_conexion(True)
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()),
            "Actualizar estado")
        self.assertEqual(boton.GetName(), "Actualizar estado")
        self.assertEqual(boton.GetBackgroundColour(), tema._T.btn)
        self.assertNotEqual(boton.GetBackgroundColour(), tema._T.primary)

    def test_copiar_copia_el_texto_entero_de_la_fila_y_anuncia_lo_mismo(
            self):
        pagina = self._pagina()
        self._mostrar(pagina, self._estado())
        lista = pagina.lista
        lista.SetSelection(3)
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(ord("C"))
        evento.SetControlDown(True)
        with mock.patch("guyrapu.ui.gui.copiar_al_portapapeles") as copiar, \
                mock.patch.object(
                    obs_pagina_general, "anunciar") as anunciar, \
                mock.patch("guyrapu.voice.sound_player.reproducir") as sonar:
            lista.GetEventHandler().ProcessEvent(evento)
        copiar.assert_called_once_with("Grabación: detenida")
        anunciar.assert_called_once_with("Línea copiada")
        sonar.assert_called_once_with("copiar")
        self.assertEqual(lista.GetSelection(), 3)

    def test_el_menu_se_abre_con_aplicaciones_y_tiene_copiar(self):
        pagina = self._pagina()
        self._mostrar(pagina, self._estado())
        etiquetas = []

        def popup(menu, _posicion=None):
            etiquetas.extend(
                item.GetItemLabel() for item in menu.GetMenuItems())
            return 0

        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(wx.WXK_WINDOWS_MENU)
        with mock.patch.object(pagina.lista, "PopupMenu",
                               side_effect=popup) as abrir:
            pagina.lista.GetEventHandler().ProcessEvent(evento)
        abrir.assert_called_once()
        self.assertTrue(any("Copiar" in etiqueta for etiqueta in etiquetas),
                        etiquetas)

    def test_lectura_nueva_conserva_la_fila_elegida_tambien_si_se_mueve(
            self):
        pagina = self._pagina()
        marco = pagina.GetParent()
        marco.ShowWithoutActivating()
        wx.Yield()
        estado = self._estado()
        self._mostrar(pagina, estado)
        lista = pagina.lista
        lista.SetSelection(1)
        lista.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), lista)
        self._mostrar(pagina, estado, disco_mb=2048, cpu=50)
        self.assertEqual(lista.GetSelection(), 2)
        self.assertEqual(lista.GetStringSelection(),
                         "Escena actual: Principal")
        self.assertIn("Uso de CPU: 50 %.", lista.GetStrings())
        self.assertIs(wx.Window.FindFocus(), lista)
        lista.SetSelection(0)
        self.assertEqual(
            lista.GetStringSelection(),
            "Espacio en disco disponible: 2,0 GB, queda poco espacio.")
        self._mostrar(pagina, estado, disco_mb=80 * 1024, cpu=50)
        self.assertEqual(lista.GetSelection(), 8)
        self.assertEqual(lista.GetStringSelection(),
                         "Espacio en disco disponible: 80,0 GB.")
        self.assertIs(wx.Window.FindFocus(), lista)
        marco.Hide()

    def test_alto_contraste_la_lista_usa_el_estilo_de_las_demas(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            pagina = self._pagina()
        self.assertTrue(pagina.lista.GetWindowStyleFlag() & wx.LB_HSCROLL)


class GestorSinConexion:
    """Gestor doble que nunca se conecta con OBS."""

    conectado = False

    def conectar(self):
        pass

    def cerrar(self):
        pass


class TestVentanaSinDeshabilitar(unittest.TestCase):
    """Sin conexión o en vuelo, todo control sigue en el recorrido con Tab."""

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, gestor=None):
        principal = SimpleNamespace(_config={})
        with mock.patch.object(panel_obs.VentanaObs, "_en_hilo"), \
                mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                                  return_value=[]):
            dialogo = panel_obs.VentanaObs(
                None, principal, gestor=gestor or GestorSinConexion())
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _fallar(self, dialogo):
        with mock.patch.object(operaciones_obs, "avisar"):
            dialogo._operaciones.fallo("OBS está abierto pero no responde")
        return dialogo

    def _paginas(self, dialogo):
        return (dialogo._pagina_transmision, dialogo._pagina_escena,
                dialogo._pagina_audio, dialogo._pagina_grabacion,
                dialogo._pagina_perfiles, dialogo._pagina_fuentes,
                dialogo._pagina_general)

    def _pulsar(self, control):
        control.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, control.GetId()))

    def _pulsar_casilla(self, control):
        control.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHECKBOX.typeId, control.GetId()))

    def _en_vuelo(self, dialogo):
        with mock.patch.object(operaciones_obs.diagnostico, "crear_hilo",
                               return_value=mock.Mock()):
            dialogo._en_hilo(lambda: None)

    def test_sin_conexion_y_en_vuelo_ningun_control_se_deshabilita(self):
        dialogo = self._fallar(self._crear())
        for pagina in self._paginas(dialogo):
            for control in pagina.acciones:
                self.assertTrue(control.IsEnabled(), control.GetName())
        self._en_vuelo(dialogo)
        self.assertTrue(dialogo._operaciones.en_vuelo)
        for pagina in self._paginas(dialogo):
            for control in pagina.acciones:
                self.assertTrue(control.IsEnabled(), control.GetName())

    def test_sin_conexion_la_casilla_dibuja_solo_su_nombre(self):
        dialogo = self._fallar(self._crear())
        casilla = dialogo._pagina_audio.chk_silenciar
        for conectado, texto in ((False, "Silenciar"), (True, "Silenciar")):
            if conectado:
                obs_conexion.aplicar_conexion(
                    dialogo, estado_panel.CONEXION_CONECTADO)
            with self.subTest(conectado=conectado):
                self.assertEqual("(sin conexión con OBS)"
                                 in casilla.GetLabel(), not conectado)
                self.assertEqual(casilla.GetToolTipText(),
                                 "" if conectado else "Sin conexión con OBS")
                bitmap = wx.Bitmap(200, 30)
                dc = wx.MemoryDC(bitmap)
                gc = wx.GraphicsContext.Create(dc)
                with mock.patch.object(
                        botones.letra_acceso, "para_dibujar",
                        wraps=botones.letra_acceso.para_dibujar) as dibujar:
                    casilla._pintar_skin(dc, gc, wx.Size(200, 30))
                self.assertEqual(
                    wx.Control.RemoveMnemonics(dibujar.call_args.args[1]),
                    texto)

    def test_sin_conexion_probar_conserva_el_motivo_al_cambiar_su_rotulo(self):
        pagina = self._fallar(self._crear())._pagina_audio
        pagina._cambiar_rotulo("&Detener prueba")
        self.assertEqual(pagina.btn_probar.GetLabel(),
                         "&Detener prueba (sin conexión con OBS)")

    def test_sin_conexion_btn_cambiar_dice_el_motivo_y_avisa_al_pulsar(self):
        dialogo = self._fallar(self._crear())
        boton = dialogo._pagina_escena.btn_cambiar
        self.assertIn("(sin conexión con OBS)", boton.GetLabel())
        self.assertEqual(
            getattr(boton, "_rotulo_visible", ""), _("Cambiar e&scena"))
        self.assertEqual(boton.GetToolTipText(), _("Sin conexión con OBS"))
        with mock.patch.object(operaciones_obs, "anunciar") as anunciar, \
                mock.patch.object(dialogo._operaciones,
                                  "en_hilo") as en_hilo:
            self._pulsar(boton)
        anunciar.assert_called_once_with("OBS no está conectado.")
        en_hilo.assert_not_called()

    def test_sin_conexion_cada_accion_que_necesita_obs_dice_el_motivo(self):
        dialogo = self._fallar(self._crear())
        controles = (
            dialogo._pagina_escena.btn_cambiar,
            dialogo._pagina_escena.btn_agregar,
            dialogo._pagina_audio.chk_silenciar,
            dialogo._pagina_audio.btn_probar,
            dialogo._pagina_audio.btn_filtros,
            dialogo._pagina_audio.chk_escuchar,
            dialogo._pagina_grabacion._grabacion.boton,
            dialogo._pagina_grabacion._grabacion.pausar,
            dialogo._pagina_perfiles.btn_usar,
            dialogo._pagina_fuentes.btn_diseno,
        )
        for control in controles:
            with self.subTest(control=control.GetName()):
                self.assertIn("(sin conexión con OBS)", control.GetLabel())
        boton = dialogo._pagina_general.btn_actualizar
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()), "Conectar")
        self.assertNotIn("(", boton.GetLabel())

    def test_en_vuelo_una_accion_avisa_y_no_cambia_su_etiqueta(self):
        dialogo = self._crear()
        boton = dialogo._pagina_escena.btn_cambiar
        etiqueta = boton.GetLabel()
        self._en_vuelo(dialogo)
        with mock.patch.object(operaciones_obs, "anunciar") as anunciar, \
                mock.patch.object(dialogo._operaciones,
                                  "en_hilo") as en_hilo:
            self._pulsar(boton)
        anunciar.assert_called_once_with("Consultando OBS.")
        en_hilo.assert_not_called()
        self.assertEqual(boton.GetLabel(), etiqueta)

    def test_en_vuelo_probar_el_equipo_avisa_y_no_abre_el_cuadro(self):
        dialogo = self._crear()
        self._en_vuelo(dialogo)
        with mock.patch.object(operaciones_obs, "anunciar") as anunciar, \
                mock.patch.object(
                    panel_obs.dialogo_prueba_equipo,
                    "PruebaEquipoPanel") as panel:
            self._pulsar(dialogo._pagina_transmision.btn_probar_equipo)
        anunciar.assert_called_once_with("Consultando OBS.")
        panel.assert_not_called()

    def test_en_vuelo_probar_la_conexion_avisa_y_no_abre_el_cuadro(self):
        dialogo = self._crear()
        self._en_vuelo(dialogo)
        with mock.patch.object(operaciones_obs, "anunciar") as anunciar, \
                mock.patch(
                    "guyrapu.ui.dialogo_prueba_conexion."
                    "PruebaConexionPanel") as panel:
            self._pulsar(dialogo._pagina_transmision.btn_probar_conexion)
        anunciar.assert_called_once_with("Consultando OBS.")
        panel.assert_not_called()

    def test_sin_conexion_guardar_y_deshacer_desde_el_menu_avisan(self):
        dialogo = self._fallar(self._crear())
        pagina = dialogo._pagina_fuentes
        for etiqueta in ("Guardar disposición…", "Deshacer todos los cambios"):
            with self.subTest(etiqueta=etiqueta):
                def falso_popup(menu, _posicion=None):
                    for item in menu.GetMenuItems():
                        if item.GetItemLabelText() == etiqueta:
                            item.GetMenu().ProcessEvent(
                                wx.CommandEvent(
                                    wx.EVT_MENU.typeId, item.GetId()))
                with mock.patch.object(pagina.btn_mas, "PopupMenu",
                                       falso_popup), \
                        mock.patch.object(operaciones_obs, "anunciar") as aviso:
                    self._pulsar(pagina.btn_mas)
                aviso.assert_called_once_with("OBS no está conectado.")

    def test_sin_conexion_la_casilla_de_silenciar_vuelve_a_su_valor(self):
        dialogo = self._fallar(self._crear())
        pagina = dialogo._pagina_audio
        pagina._poner_filas((("Mic/Aux", False, ()),), "Mic/Aux")
        casilla = pagina.chk_silenciar
        casilla.SetValue(True)
        with mock.patch.object(operaciones_obs, "anunciar") as anunciar, \
                mock.patch.object(dialogo._operaciones,
                                  "en_hilo") as en_hilo:
            self._pulsar_casilla(casilla)
        self.assertFalse(casilla.GetValue())
        anunciar.assert_called_once_with("OBS no está conectado.")
        en_hilo.assert_not_called()

    def test_al_conectar_las_etiquetas_vuelven_a_su_texto_sin_motivo(self):
        dialogo = self._fallar(self._crear())
        boton = dialogo._pagina_escena.btn_cambiar
        self.assertIn("(sin conexión con OBS)", boton.GetLabel())
        dialogo._gestor.conectado = True
        dialogo._operaciones._terminar(None, None)
        self.assertEqual(boton.GetLabel(), _("Cambiar e&scena"))
        self.assertEqual(getattr(boton, "_rotulo_visible", ""), "")
        self.assertEqual(boton.GetToolTipText(), "")
        self.assertNotIn(
            "sin conexión", dialogo._pagina_general.btn_actualizar.GetLabel())
        self.assertEqual(
            dialogo._pagina_general.btn_actualizar.GetName(),
            "Actualizar estado")

    def test_sin_conexion_probar_el_equipo_sigue_abriendo_el_cuadro(self):
        dialogo = self._fallar(self._crear())
        with mock.patch.object(
                dialogo, "_cliente_obs", return_value=object()), \
                mock.patch.object(
                    panel_obs.dialogo_prueba_equipo,
                    "PruebaEquipoPanel") as panel:
            self._pulsar(dialogo._pagina_transmision.btn_probar_equipo)
        panel.assert_called_once()

    def test_sin_conexion_probar_la_conexion_sigue_abriendo_el_cuadro(self):
        dialogo = self._fallar(self._crear())
        with mock.patch.object(
                dialogo, "_cliente_obs", return_value=object()), \
                mock.patch(
                    "guyrapu.youtube.credenciales.efectivas",
                    return_value={}), \
                mock.patch(
                    "guyrapu.youtube.credenciales.hay_sesion",
                    return_value=False), \
                mock.patch(
                    "guyrapu.youtube.youtube_api.ClienteYouTube",
                    return_value=object()), \
                mock.patch(
                    "guyrapu.ui.dialogo_prueba_conexion."
                    "PruebaConexionPanel") as panel:
            self._pulsar(dialogo._pagina_transmision.btn_probar_conexion)
        panel.assert_called_once()


class GestorConectado:
    """Gestor doble conectado que no lee nada de OBS."""

    conectado = True
    estadisticas = mock.Mock()

    def conectar(self):
        pass

    def cerrar(self):
        pass


class TestFranjaEnVentana(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, pestana=panel_obs.PESTANA_ESCENA):
        principal = SimpleNamespace(_config={})
        with mock.patch.object(panel_obs.VentanaObs, "_en_hilo"), \
                mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                                  return_value=[]), \
                mock.patch.object(gui_transmision.ganchos,
                                  "cargar_perfiles", return_value=[]):
            dialogo = panel_obs.VentanaObs(
                None, principal, gestor=GestorConectado(), pestana=pestana)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _descendientes(self, raiz):
        for hijo in raiz.GetChildren():
            yield hijo
            yield from self._descendientes(hijo)

    def _rect_en_ventana(self, ventana, control):
        rect = rect_visible(control)
        padre = control.GetParent()
        punto = padre.ClientToScreen((rect.x, rect.y))
        origen = ventana.ClientToScreen((0, 0))
        return wx.Rect(punto.x - origen.x, punto.y - origen.y,
                       rect.width, rect.height)

    def test_p2_pestanas_contenido_y_pie_a_24(self):
        ventana = self._crear()
        ventana._en_hilo = lambda *a, **k: None
        ventana._pagina_grabacion.releer_lista = lambda: None
        ventana._pagina_perfiles.releer = lambda: None
        ventana.ShowWithoutActivating()
        self.addCleanup(ventana.Hide)
        ventana.Layout()
        wx.Yield()
        cliente = ventana.GetClientSize()
        margen = ventana.FromDIP(formulario.MARGEN)
        origen = ventana.ClientToScreen((0, 0))
        for indice in range(ventana.nb.GetPageCount()):
            ventana.nb.SetSelection(indice)
            pagina = ventana.nb.GetPage(indice)
            pagina.Layout()
            wx.Yield()
            with self.subTest(pagina=ventana.nb.GetPageText(indice)):
                izquierda = pagina.GetScreenPosition().x - origen.x
                self.assertEqual(izquierda, margen)
                self.assertEqual(
                    cliente.width - izquierda - pagina.GetSize().width,
                    margen)
                controles = [
                    control for control in self._descendientes(pagina)
                    if control.IsShownOnScreen()
                    and control.GetClassName() not in (
                        "wxPanel", "wxStaticBox", "wxRadioBox")
                    and not isinstance(control, wx.Slider)]
                self.assertTrue(controles)
                rects = [self._rect_en_ventana(ventana, control)
                         for control in controles]
                self.assertEqual(min(rect.x for rect in rects), margen)
                self.assertLessEqual(
                    max(rect.x + rect.width for rect in rects),
                    cliente.width - margen)
                if any(isinstance(control, (wx.ListBox, wx.ListCtrl,
                                            wx.TextCtrl))
                       for control in controles):
                    self.assertEqual(
                        cliente.width - max(rect.x + rect.width
                                            for rect in rects), margen)
        cerrar = self._rect_en_ventana(ventana, ventana.btn_cerrar)
        self.assertEqual(cliente.width - (cerrar.x + cerrar.width), margen)
        self.assertEqual(
            cliente.height - (cerrar.y + cerrar.height), margen)

    def _estado(self, **cambios):
        datos = {
            "escena": "Principal",
            "transmision": {"outputActive": False},
            "grabacion": {"outputActive": False},
            "perfil": "",
            "problemas": (),
            "microfono": "Mic/Aux",
            "silenciado": False,
            "tiene_chat": False,
        }
        datos.update(cambios)
        return SimpleNamespace(**datos)

    def _renglones(self, ventana):
        return [hijo.GetName() for hijo in ventana._franja.GetChildren()
                if isinstance(hijo, wx.StaticText)]

    def test_general_leida_actualiza_la_franja(self):
        ventana = self._crear()
        ventana._general_leida((self._estado(
            transmision={"outputActive": True, "outputDuration": 61}), {}))
        renglones = self._renglones(ventana)
        self.assertIn("En directo: 1 min", renglones)
        self.assertIn(
            "Micrófono activado. Grabación detenida. Escena: Principal",
            renglones)
        self.assertEqual(ventana._franja._tono, banda.VIVO)

    def _cambiar_pestana(self, ventana, indice):
        ventana.nb.SetSelection(indice)
        evento = wx.BookCtrlEvent(
            wx.EVT_NOTEBOOK_PAGE_CHANGED.typeId, ventana.nb.GetId())
        evento.SetSelection(indice)
        ventana.nb.GetEventHandler().ProcessEvent(evento)
        wx.SafeYield()

    def test_p5_en_general_con_conexion_solo_titular_y_el_alto_no_cambia(self):
        ventana = self._crear(pestana=panel_obs.PESTANA_GENERAL)
        ventana._en_hilo = lambda *a, **k: None
        ventana.ShowWithoutActivating()
        wx.Yield()
        ventana._general_leida((self._estado(), {}))
        alto = ventana._franja.GetSize().height
        self.assertEqual(ventana._franja._detalle.GetName(), "")
        self.assertFalse(ventana._franja._detalle.IsShown())
        self._cambiar_pestana(ventana, panel_obs.PESTANA_ESCENA)
        self.assertEqual(
            ventana._franja._detalle.GetName(),
            "Micrófono activado. Grabación detenida. Escena: Principal")
        self.assertEqual(ventana._franja.GetSize().height, alto)
        self._cambiar_pestana(ventana, panel_obs.PESTANA_GENERAL)
        self.assertEqual(ventana._franja._detalle.GetName(), "")
        self.assertEqual(ventana._franja.GetSize().height, alto)
        ventana.Hide()

    def test_franja_no_hace_lecturas_propias(self):
        ventana = self._crear()
        GestorConectado.estadisticas.reset_mock()
        with mock.patch.object(
                panel_obs.consultas_transmision, "leer_estado") as leer:
            ventana._general_leida((self._estado(), {}))
        leer.assert_not_called()
        GestorConectado.estadisticas.assert_not_called()

    def test_la_banda_va_arriba_de_las_pestanas_pegada_a_tres_bordes(self):
        ventana = self._crear()
        ventana.ShowWithoutActivating()
        ventana.Layout()
        panel = ventana._franja.GetParent()
        panel.SetSize(ventana.GetClientSize())
        panel.Layout()
        banda_rect = ventana._franja.GetRect()
        pestanas = ventana.nb.GetRect()
        self.assertEqual((banda_rect.x, banda_rect.y), (0, 0))
        self.assertEqual(banda_rect.width, panel.GetClientSize().width)
        self.assertEqual(
            pestanas.y - (banda_rect.y + banda_rect.height), 12)
        ventana.Hide()

    def test_la_banda_no_hace_crecer_la_ventana_a_lo_ancho(self):
        ventana = self._crear()
        ventana._general_leida((self._estado(), {}))
        ventana.SetSize((680, 600))
        panel_obs.paleta.pintar_ventana(ventana)
        ancho = ventana.GetSize().width
        ventana._franja.poner(
            "Un título de transmisión bastante largo " * 8,
            "Un detalle de transmisión bastante largo " * 8)
        ventana.SetSize((680, 600))
        panel_obs.paleta.pintar_ventana(ventana)
        self.assertEqual(ventana.GetSize().width, ancho)
        self.assertLessEqual(ventana.GetSize().width, 1366)
        self.assertLessEqual(ventana.GetSize().height, 768)
        ventana.Hide()

    def test_orden_de_tab_de_las_seis_pestanas_no_cambia(self):
        ventana = self._crear()
        ventana._pagina_grabacion.aplicar(self._estado())
        nombres = {}
        for indice in range(ventana.nb.GetPageCount()):
            pagina = ventana.nb.GetPage(indice)
            nombres[ventana.nb.GetPageText(indice)] = self._en_orden(pagina)
        self.assertEqual(nombres["General"], [
            "Estado", "Actualizar estado", "Mostrar OBS", "Cerrar OBS"])
        self.assertEqual(nombres["Transmisión"], [
            "Transmitir en directo", "Probar equipo…", "Probar conexión…",
            "Restream…"])
        self.assertEqual(nombres["Audio"], [
            "Fuentes de audio", "Silenciar", "Escuchar",
            "Elegir micrófono…", "Probar nivel", "Filtros…"])
        self.assertEqual(nombres["Grabación"], [
            "Iniciar grabación", "Grabar también al transmitir",
            "Grabaciones y clips"])
        self.assertEqual(nombres["Perfiles"], [
            "Perfiles de OBS", "Usar este perfil", "Editar ajustes…",
            "Nuevo…", "Más acciones", "Eliminar perfil"])
        self.assertEqual(nombres["Escena"], [
            "Escenas", "Cambiar escena", "Agregar escena…", "Fuentes",
            "Agregar fuente…", "Aplicar diseño…", "Más acciones"])

    def test_general_usa_lista_con_el_resumen_ordenado(self):
        ventana = self._crear()
        ventana._pagina_transmision._destino_guardado = "YouTube"
        ventana._general_leida((self._estado(
            problemas=("El micrófono está silenciado.",), perfil="Perfil"),
            {"cpuUsage": 12.6}))
        lista = ventana._pagina_general.lista
        self.assertIsInstance(lista, wx.ListBox)
        self.assertEqual(lista.GetName(), "Estado")
        self.assertEqual(lista.GetStrings(), [
            "Revisa antes de transmitir: El micrófono está silenciado.",
            "Escena actual: Principal",
            "Micrófono Mic/Aux: activado",
            "Grabación: detenida",
            "Conectado con OBS. Perfil: Perfil.",
            "Uso de CPU: 13 %.",
        ])
        self.assertEqual(ventana._pagina_general.texto(),
                         "\n".join(lista.GetStrings()))
        self.assertEqual(
            skin_filas.funcion(lista)(0),
            skin_filas.Fila(
                "Transmisión",
                "Revisa antes de transmitir: El micrófono está silenciado.",
                "", "warning"))
        self.assertEqual(ventana._franja._tono, banda.AVISO)

    def test_las_listas_que_crecen_lo_hacen_por_igual(self):
        ventana = self._crear()
        for lista in (
                ventana._pagina_escena.lst_escenas,
                ventana._pagina_fuentes.lst_fuentes,
                ventana._pagina_audio.lst_audio):
            with self.subTest(lista=lista.GetName()):
                item = lista.GetContainingSizer().GetItem(lista)
                self.assertEqual(item.GetProportion(), 1)
        item = ventana._pagina_escena.GetSizer().GetItem(
            ventana._pagina_fuentes)
        self.assertEqual(item.GetProportion(), 1)

    def test_cada_pestana_tiene_como_mucho_un_boton_principal(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        ventana = self._crear()
        for pagina, principal in (
                (ventana._pagina_escena, ventana._pagina_escena.btn_cambiar),
                (ventana._pagina_transmision,
                 ventana._pagina_transmision.btn_directo),
                (ventana._pagina_audio, None),
                (ventana._pagina_grabacion,
                 ventana._pagina_grabacion._grabacion.boton),
                (ventana._pagina_perfiles,
                 ventana._pagina_perfiles.btn_usar),
                (ventana._pagina_general, None)):
            with self.subTest(pagina=pagina.GetName()):
                primarios = [
                    boton for boton in self._botones(pagina)
                    if boton.IsShown()
                    and boton.GetBackgroundColour() == tema._T.primary]
                if principal is not None:
                    self.assertEqual(
                        principal.GetBackgroundColour(), tema._T.primary)
                    self.assertEqual(primarios, [principal])
                else:
                    self.assertEqual(primarios, [])

    def test_p7_cerrar_termina_a_la_misma_altura_derecha_que_el_contenido(
            self):
        ventana = self._crear(pestana=panel_obs.PESTANA_GENERAL)
        ventana.ShowWithoutActivating()
        wx.Yield()

        def derecha_en_ventana(control):
            tamano = control.GetClientSize()
            punto = control.ClientToScreen(wx.Point(tamano.width, 0))
            return ventana.ScreenToClient(punto).x

        def comprobar():
            boton = derecha_en_ventana(ventana.btn_cerrar)
            for indice in range(ventana.nb.GetPageCount()):
                pagina = ventana.nb.GetPage(indice)
                with self.subTest(pagina=pagina.GetName()):
                    borde = pagina.ClientToScreen(
                        wx.Point(pagina.GetClientSize().width, 0))
                    self.assertEqual(
                        boton, ventana.ScreenToClient(borde).x)

        comprobar()
        ventana.Maximize()
        wx.Yield()
        comprobar()
        ventana.Hide()

    def _botones(self, raiz):
        botones = []
        for hijo in raiz.GetChildren():
            if isinstance(hijo, wx.Button):
                botones.append(hijo)
            botones.extend(self._botones(hijo))
        return botones

    def _en_orden(self, raiz):
        nombres = []
        for hijo in raiz.GetChildren():
            if (isinstance(hijo, (wx.Choice, wx.TextCtrl, wx.Button,
                                  wx.CheckBox, wx.SpinCtrl, wx.ListBox))
                    and hijo.IsShown()):
                nombres.append(hijo.GetName())
            nombres.extend(self._en_orden(hijo))
        return nombres

    def test_p5_los_cinco_botones_de_perfiles_entran_en_un_renglon_al_minimo(
            self):
        from tests.letras_acceso import ingles

        import contextlib

        for en_ingles in (False, True):
            contexto = ingles() if en_ingles else contextlib.nullcontext()
            with contexto:
                ventana = self._crear(pestana=panel_obs.PESTANA_PERFILES)
                ventana._en_hilo = lambda *a, **k: None
                ventana._pagina_perfiles.releer = lambda: None
                ventana.ShowWithoutActivating()
                wx.Yield()
                pagina = ventana._pagina_perfiles
                pagina.Layout()
                botones = [hijo for hijo in pagina.GetChildren()
                           if isinstance(hijo, wx.Button)]
                with self.subTest(ingles=en_ingles):
                    self.assertEqual(len(botones), 5)
                    self.assertEqual(
                        len({boton.GetPosition().y for boton in botones}), 1)
                    derecho = pagina.GetClientSize().width
                    for boton in botones:
                        self.assertGreaterEqual(derecho, boton.GetPosition().x
                                                + boton.GetSize().width,
                                                boton.GetLabel())
                ventana.Hide()

    def test_p6_la_ventana_se_agranda_y_las_listas_y_el_estado_crecen(self):
        ventana = self._crear()
        estilo = ventana.GetWindowStyleFlag()
        self.assertTrue(estilo & wx.RESIZE_BORDER)
        self.assertTrue(estilo & wx.MAXIMIZE_BOX)
        self.assertEqual(ventana.GetMinSize(), ventana.GetSize())
        ventana._en_hilo = lambda *a, **k: None
        ventana.ShowWithoutActivating()
        wx.Yield()
        ventana._pagina_perfiles.releer = lambda: None
        ventana._pagina_grabacion.releer_lista = lambda: None

        def medir():
            datos = {}
            for indice, nombre, obtener in (
                    (panel_obs.PESTANA_GENERAL, "general",
                     lambda p: p.lista.GetSize().height),
                    (panel_obs.PESTANA_ESCENA, "escena",
                     lambda p: p.lst_escenas.GetSize().height),
                    (panel_obs.PESTANA_ESCENA, "fuentes",
                     lambda p: p.pagina_fuentes.lst_fuentes.GetSize().height),
                    (panel_obs.PESTANA_AUDIO, "audio",
                     lambda p: p.lst_audio.GetSize().height),
                    (panel_obs.PESTANA_PERFILES, "perfiles",
                     lambda p: p.lista.GetSize().height)):
                ventana.nb.SetSelection(indice)
                pagina = ventana.nb.GetPage(indice)
                pagina.Layout()
                wx.Yield()
                datos[nombre] = obtener(pagina)
            return datos

        antes = medir()
        tamano = ventana.GetSize()
        indice = wx.Display.GetFromWindow(ventana)
        area = wx.Display(max(0, indice)).GetClientArea()
        ventana.SetSize((
            min(area.width, tamano.width + 200),
            min(area.height, tamano.height + 100)))
        wx.Yield()
        self.assertGreater(ventana.GetSize().width, tamano.width)
        despues = medir()
        for nombre in antes:
            with self.subTest(control=nombre):
                self.assertGreater(despues[nombre], antes[nombre])
        ventana.Hide()


class ClientePerfilesEspera:

    def __init__(self, perfiles=("Casa",)):
        self._perfiles = tuple(perfiles)

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "GetProfileList":
            return {"responseData": {
                "profiles": list(self._perfiles),
                "currentProfileName": self._perfiles[0]
                if self._perfiles else ""}}
        return {"responseData": {}}


class GestorEspera(GestorFalso):

    def __init__(self, falla=False, vacio=False):
        super().__init__()
        self.falla = falla
        self.vacio = vacio
        self.evento = threading.Event()
        self._conectado = False
        self.intentos = 0
        self._cliente = ClientePerfilesEspera(
            () if vacio else ("Casa",))

    @property
    def conectado(self):
        return self._conectado

    def bloquear(self, falla=None):
        self.evento = threading.Event()
        self._conectado = False
        if falla is not None:
            self.falla = falla

    def soltar(self):
        self.evento.set()

    def conectar(self):
        self.intentos += 1
        if not self.evento.wait(10):
            raise obs_cliente.ObsError("OBS no respondió")
        if self.falla:
            raise obs_cliente.ObsError("OBS no está disponible")
        self._conectado = True

    def escenas(self):
        return () if self.vacio else super().escenas()

    def escena_al_aire(self):
        return "" if self.vacio else super().escena_al_aire()

    def fuentes(self, escena):
        return () if self.vacio else super().fuentes(escena)

    def filas_escena(self, escena, parada=None):
        if self.vacio:
            return ()
        return super().filas_escena(escena, parada)

    def entradas_audio(self):
        return () if self.vacio else super().entradas_audio()

    def fuentes_audio(self, parada=None):
        return () if self.vacio else ("Mic/Aux",)

    def descripcion_escena(self, escena=None, parada=None):
        if self.vacio:
            return ""
        return super().descripcion_escena(escena, parada)


class TestConexionPanel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def setUp(self):
        self.anuncios = []
        parches = (
            mock.patch.object(
                panel_obs.obs_lanzador, "asegurar_obs",
                lambda probar, al_anunciar=None, parada=None: probar()),
            mock.patch.object(
                panel_obs, "anunciar",
                lambda texto, *a, **k: self.anuncios.append(texto)),
            mock.patch.object(
                panel_obs, "anunciar_con_sonido",
                lambda texto, *a, **k: self.anuncios.append(texto)),
            mock.patch.object(operaciones_obs, "avisar"),
            mock.patch.object(
                gui_grabaciones.grabaciones, "existentes", return_value=[]),
            mock.patch.object(
                gui_transmision.ganchos, "cargar_perfiles", return_value=[]),
            mock.patch.object(
                escena_pagina_fuentes.chat_en_video.overlay_servidor,
                "esta_encendido", lambda: False),
            mock.patch.object(
                escena_pagina_audio.filtros_microfono, "leer_filtros_de",
                side_effect=lambda nombres: {n: () for n in nombres}),
            mock.patch.object(
                escena_pagina_audio.filtros_microfono, "leer_filtros",
                return_value=()),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def _abrir(self, gestor):
        ventana = panel_obs.VentanaObs(
            None, SimpleNamespace(_config={"obs_microfono": "Mic/Aux"}),
            gestor=gestor)
        self.addCleanup(self._cerrar, ventana, gestor)
        return ventana

    def _cerrar(self, ventana, gestor):
        gestor.soltar()
        limite = time.monotonic() + 5
        while time.monotonic() < limite:
            if not ventana._operaciones.en_vuelo:
                break
            wx.SafeYield()
            time.sleep(0.005)
        destruir(ventana)

    def _esperar(self, condicion, segundos=5.0):
        limite = time.monotonic() + segundos
        while time.monotonic() < limite:
            wx.SafeYield()
            if condicion():
                return True
            time.sleep(0.005)
        wx.SafeYield()
        return condicion()

    def _cuatro_listas(self, ventana):
        return (
            ventana._pagina_escena.lst_escenas,
            ventana._pagina_fuentes.lst_fuentes,
            ventana._pagina_audio.lst_audio,
            ventana._pagina_perfiles.lista,
        )

    def _pulsar(self, boton):
        boton.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))

    def _cambiar_pagina(self, ventana, indice):
        ventana.nb.SetSelection(indice)
        evento = wx.BookCtrlEvent(
            wx.EVT_NOTEBOOK_PAGE_CHANGED.typeId, ventana.nb.GetId())
        evento.SetSelection(indice)
        ventana.nb.GetEventHandler().ProcessEvent(evento)
        wx.SafeYield()

    def test_p1_al_abrir_las_listas_y_el_estado_dicen_conectando(self):
        conectando = _(
            "Conectando con OBS. Si estaba cerrado, puede tardar un poco.")
        gestor = GestorEspera()
        ventana = self._abrir(gestor)
        self.assertEqual(ventana._franja._titular.GetName(),
                         "Conectando con OBS")
        self.assertEqual(ventana._pagina_general.texto(), conectando)
        self.assertEqual(ventana._pagina_general.lista.GetStrings(),
                         [conectando])
        self.assertEqual(ventana._pagina_general.lista.GetSelection(), 0)
        self.assertTrue(
            ventana._pagina_general.lista.lista_acciones.vacia())
        for lista in self._cuatro_listas(ventana):
            with self.subTest(lista=lista.GetName()):
                self.assertEqual(lista.GetStrings(), [conectando])
                self.assertEqual(lista.GetSelection(), 0)
        ventana.ShowWithoutActivating()
        wx.Yield()
        lista = ventana._pagina_escena.lst_escenas
        lista.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), lista)
        gestor.soltar()
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_escena.lst_escenas.GetStrings()
            != [conectando]))
        self.assertIs(wx.Window.FindFocus(), lista)
        self.assertEqual(
            ventana._pagina_escena.lst_escenas.GetStrings(),
            ["Principal, escena actual, 3 fuentes", "Juego, 1 fuente"])
        self.assertEqual(
            ventana._pagina_fuentes.lst_fuentes.GetStrings(),
            ["Cámara", "Chat en el vídeo", "Juego"])
        self.assertNotEqual(ventana._franja._titular.GetName(),
                            "Conectando con OBS")
        self.assertNotEqual(ventana._pagina_general.texto(), conectando)
        self._cambiar_pagina(ventana, panel_obs.PESTANA_AUDIO)
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_audio.lst_audio.GetStrings()
            and ventana._pagina_audio.lst_audio.GetStrings()[0]
            .startswith("Mic/Aux")))
        self._cambiar_pagina(ventana, panel_obs.PESTANA_PERFILES)
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_perfiles.lista.GetStrings()
            == ["Casa (en uso)"]))
        self.assertEqual(
            self.anuncios.count(gestor.descripcion_escena("Principal")), 1)
        ventana.Hide()

    def test_p2_conectar_despues_de_fallo_vuelve_a_decir_conectando(self):
        conectando = _(
            "Conectando con OBS. Si estaba cerrado, puede tardar un poco.")
        gestor = GestorEspera(falla=True)
        ventana = self._abrir(gestor)
        gestor.soltar()
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_general.texto()
            == "OBS no está disponible. Abre OBS y elige Conectar."))
        gestor.bloquear(falla=False)
        boton = ventana._pagina_general.btn_actualizar
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()), "Conectar")
        self._pulsar(boton)
        self.assertEqual(ventana._franja._titular.GetName(),
                         "Conectando con OBS")
        self.assertEqual(ventana._pagina_general.texto(), conectando)
        self.assertEqual(ventana._pagina_general.lista.GetStrings(),
                         [conectando])
        for lista in self._cuatro_listas(ventana):
            with self.subTest(lista=lista.GetName()):
                self.assertEqual(lista.GetStrings(), [conectando])
        with mock.patch.object(operaciones_obs, "anunciar") as anunciar:
            self._pulsar(boton)
        anunciar.assert_called_once_with("Consultando OBS.")
        gestor.soltar()
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_general.btn_actualizar.GetName()
            == "Actualizar estado"))
        self.assertEqual(
            ventana._pagina_escena.lst_escenas.GetStrings()[0],
            "Principal, escena actual, 3 fuentes")

    def test_p3_al_fallar_las_listas_la_franja_y_general_dan_el_motivo(self):
        sin_conexion = _(
            "Sin conexión con OBS. Abre OBS y elige Conectar, en General.")
        gestor = GestorEspera(falla=True)
        ventana = self._abrir(gestor)
        ventana.ShowWithoutActivating()
        wx.Yield()
        lista = ventana._pagina_perfiles.lista
        lista.SetFocus()
        wx.Yield()
        gestor.soltar()
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_general.texto() != ""))
        self.assertIs(wx.Window.FindFocus(), lista)
        self.assertEqual(ventana._franja._titular.GetName(),
                         "Sin conexión con OBS")
        esperados = (
            _("Sin conexión con OBS. Abre OBS y elige Conectar."),
            _("No hay fuentes. Aparecen al conectar con OBS."),
            sin_conexion,
            sin_conexion,
        )
        for control, esperado in zip(self._cuatro_listas(ventana), esperados):
            with self.subTest(lista=control.GetName()):
                self.assertEqual(control.GetStrings(), [esperado])
        self.assertEqual(
            ventana._pagina_general.texto(),
            "OBS no está disponible. Abre OBS y elige Conectar.")
        self.assertEqual(
            ventana._pagina_general.lista.GetStrings(),
            ["OBS no está disponible. Abre OBS y elige Conectar."])
        self.assertTrue(
            ventana._pagina_general.lista.lista_acciones.vacia())
        self.assertEqual(
            wx.Control.RemoveMnemonics(
                ventana._pagina_general.btn_actualizar.GetLabel()),
            "Conectar")
        ventana.Hide()

    def test_p4_lista_vacia_de_verdad_dice_su_texto_de_siempre(self):
        gestor = GestorEspera(vacio=True)
        ventana = self._abrir(gestor)
        gestor.soltar()
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_escena.lst_escenas.GetStrings()
            == [_(escena_pagina_escena.VACIO)]))
        self._cambiar_pagina(ventana, panel_obs.PESTANA_AUDIO)
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_audio.lst_audio.GetStrings()
            == [_(escena_pagina_audio.VACIO)]))
        self._cambiar_pagina(ventana, panel_obs.PESTANA_PERFILES)
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_perfiles.lista.GetStrings()
            == [_(obs_pagina_perfiles.VACIO)]))
        self.assertEqual(
            ventana._pagina_fuentes.lst_fuentes.GetStrings(),
            [_(escena_pagina_fuentes.VACIO)])

    def test_p7_silenciar_mic_actualiza_la_franja_y_general(self):
        gestor = GestorEspera()
        ventana = self._abrir(gestor)
        ventana.ShowWithoutActivating()
        wx.Yield()
        gestor.soltar()
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo))
        self._cambiar_pagina(ventana, panel_obs.PESTANA_AUDIO)
        self.assertTrue(self._esperar(
            lambda: not ventana._operaciones.en_vuelo
            and ventana._pagina_audio.lst_audio.GetStrings()
            and ventana._pagina_audio.lst_audio.GetStrings()[0]
            .startswith("Mic/Aux")))
        self.assertIn("Micrófono Mic/Aux: activado",
                      ventana._pagina_general.texto())
        self.assertIn("Micrófono activado",
                      ventana._franja._detalle.GetName())
        casilla = ventana._pagina_audio.chk_silenciar
        casilla.SetFocus()
        wx.Yield()
        self.anuncios.clear()
        vistos = []
        with mock.patch.object(
                escena_pagina_audio.gui_microfono, "anunciar",
                vistos.append), \
                mock.patch.object(operaciones_obs, "anunciar") as consulta:
            casilla.SetValue(True)
            casilla.GetEventHandler().ProcessEvent(
                wx.CommandEvent(wx.EVT_CHECKBOX.typeId, casilla.GetId()))
            self.assertTrue(self._esperar(
                lambda: not ventana._operaciones.en_vuelo
                and "Micrófono Mic/Aux: silenciado"
                in ventana._pagina_general.texto()
                and ventana._franja._detalle.GetName().startswith(
                    "Micrófono silenciado")))
        consulta.assert_not_called()
        self.assertEqual(vistos, ["Mic/Aux: silenciada."])
        self.assertEqual(self.anuncios, [])
        self.assertIs(wx.Window.FindFocus(), casilla)
        ventana.Hide()


class TestPrepararPerfilesAlAbrir(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _abrir(self, preparar, antes_de_terminar=None):
        from tests.test_gui_transmision import GestorFalso

        principal = SimpleNamespace(_config={"obs_microfono": "Mic/Aux"})
        with mock.patch.object(
                panel_obs.VentanaObs, "_en_hilo") as en_hilo, \
                mock.patch.object(panel_obs.OperacionesObs, "en_hilo"), \
                mock.patch.object(
                    panel_obs.obs_lanzador, "asegurar_obs",
                    lambda probar, al_anunciar=None, parada=None: probar()), \
                mock.patch.object(panel_obs, "anunciar"):
            ventana = panel_obs.VentanaObs(
                None, principal, gestor=GestorFalso(),
                pestana=panel_obs.PESTANA_PERFILES, preparar=preparar)
            self.addCleanup(destruir, ventana)
            ventana.Show()
            self.addCleanup(ventana.Hide)
            wx.Yield()
            funcion, al_terminar = en_hilo.call_args.args
            datos = funcion()
            if antes_de_terminar is not None:
                antes_de_terminar(ventana)
            with mock.patch.object(
                    ventana._pagina_perfiles,
                    "preparar_perfiles") as preparar_perfiles:
                al_terminar(datos)
                ventana._preparar_perfiles_prueba = preparar_perfiles
                ventana._datos_prueba = datos
        return ventana

    def _renglones(self, ventana):
        return [hijo.GetName() for hijo in ventana._franja.GetChildren()
                if isinstance(hijo, wx.StaticText)]

    def test_preparar_true_llama_una_vez_a_preparar_perfiles(self):
        ventana = self._abrir(True)
        ventana._preparar_perfiles_prueba.assert_called_once_with(None)

    def test_preparar_con_eleccion_la_entrega_a_preparar_perfiles(self):
        eleccion = (["perfil_vertical"], False)
        ventana = self._abrir(eleccion)
        ventana._preparar_perfiles_prueba.assert_called_once_with(eleccion)

    def test_preparar_falso_no_llama_a_preparar_perfiles(self):
        ventana = self._abrir(False)
        ventana._preparar_perfiles_prueba.assert_not_called()

    def test_preparar_espera_a_que_termine_la_carga_en_vuelo(self):
        ventana = self._abrir(False)
        preparar = mock.Mock()
        ventana._pagina_perfiles.preparar_perfiles = preparar
        ventana._preparar = True
        ventana._operaciones.en_vuelo = True
        with mock.patch.object(panel_obs.OperacionesObs, "en_hilo"), \
                mock.patch.object(
                    panel_obs.obs_preparar.wx, "CallLater") as llamar:
            ventana._inicial_cargada(ventana._datos_prueba)
            preparar.assert_not_called()
            llamar.assert_called_once()
            self.assertEqual(llamar.call_args.args[0], 50)
            self.assertFalse(ventana._preparar)
            funcion = llamar.call_args.args[1]
            argumentos = llamar.call_args.args[2:]
        ventana._operaciones.en_vuelo = False
        funcion(*argumentos)
        preparar.assert_called_once_with(None)

    def test_preparar_funciona_si_cambian_de_pestana_durante_la_carga(self):
        def cambiar_de_pestana(ventana):
            ventana.nb.SetSelection(panel_obs.PESTANA_GENERAL)

        ventana = self._abrir(
            True, antes_de_terminar=cambiar_de_pestana)
        self.assertEqual(ventana.nb.GetSelection(),
                         panel_obs.PESTANA_GENERAL)
        ventana._preparar_perfiles_prueba.assert_called_once_with(None)
        self.assertIn("Sin transmitir", self._renglones(ventana))
        self.assertEqual(ventana._franja._tono, banda.NORMAL)

    def test_abrir_obs_pasa_preparar_a_la_ventana(self):
        from guyrapu.ui import ventana_independiente
        self.addCleanup(ventana_independiente.olvidar, "obs")
        with mock.patch.object(panel_obs, "VentanaObs") as clase:
            dialogo = clase.return_value
            panel_obs.abrir_obs(
                "padre", "principal",
                pestana=panel_obs.PESTANA_PERFILES, preparar=True)
        clase.assert_called_once_with(
            "padre", "principal", None, panel_obs.PESTANA_PERFILES,
            preparar=True)
        dialogo.ShowModal.assert_not_called()
        dialogo.Show.assert_called_once_with()
        dialogo.Destroy.assert_not_called()

    def test_abrir_obs_pasa_la_eleccion_a_la_ventana(self):
        from guyrapu.ui import ventana_independiente
        self.addCleanup(ventana_independiente.olvidar, "obs")
        eleccion = (["perfil_grabar"], True)
        with mock.patch.object(panel_obs, "VentanaObs") as clase:
            dialogo = clase.return_value
            panel_obs.abrir_obs(
                "padre", "principal",
                pestana=panel_obs.PESTANA_PERFILES, preparar=eleccion)
        clase.assert_called_once_with(
            "padre", "principal", None, panel_obs.PESTANA_PERFILES,
            preparar=eleccion)
        dialogo.ShowModal.assert_not_called()
        dialogo.Show.assert_called_once_with()
        dialogo.Destroy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
