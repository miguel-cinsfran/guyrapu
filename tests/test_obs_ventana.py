# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la búsqueda y el primer plano de la ventana de OBS."""

import ctypes
import unittest
from ctypes import wintypes
from types import SimpleNamespace
from unittest import mock

import wx

from tests.pseudo_prueba import con_pseudo
from tests.ventanas_prueba import app_de_prueba, destruir
from guyrapu.core.idioma import _
from guyrapu.obs import obs_ventana
from guyrapu.ui import gui_grabaciones
from guyrapu.ui import gui_transmision
from guyrapu.ui import obs_pagina_general
from guyrapu.ui import obs_ventana as panel_obs
from guyrapu.ui import operaciones_obs
from guyrapu.ui import banda, tema
from guyrapu.ui.preferencias_comun import CampoEstado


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
            al_cerrar or (lambda: None), lambda: None, lambda: None)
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
            dialogo._pagina_fuentes.btn_restaurar,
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
            self._pulsar(dialogo._pagina_general.btn_probar_equipo)
        anunciar.assert_called_once_with("Consultando OBS.")
        panel.assert_not_called()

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
            self._pulsar(dialogo._pagina_general.btn_probar_equipo)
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

    def _crear(self):
        principal = SimpleNamespace(_config={})
        with mock.patch.object(panel_obs.VentanaObs, "_en_hilo"), \
                mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                                  return_value=[]), \
                mock.patch.object(gui_transmision.ganchos,
                                  "cargar_perfiles", return_value=[]):
            dialogo = panel_obs.VentanaObs(
                None, principal, gestor=GestorConectado())
        self.addCleanup(destruir, dialogo)
        return dialogo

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
        self.assertIn("Transmisión activa desde hace 1 min", renglones)
        self.assertIn(
            "Micrófono activado. Grabación detenida. Escena: Principal",
            renglones)
        self.assertEqual(ventana._franja._tono, banda.VIVO)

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
            "Estado", "Actualizar estado", "Mostrar OBS", "Cerrar OBS",
            "Probar equipo…", "Probar conexión…"])
        self.assertEqual(nombres["Transmisión"], [
            "Transmitir en directo", "Restream…"])
        self.assertEqual(nombres["Audio"], [
            "Fuentes de audio", "Silenciar", "Elegir micrófono…",
            "Probar nivel", "Filtros…", "Escuchar"])
        self.assertEqual(nombres["Grabación"], [
            "Iniciar grabación", "Grabar también al transmitir",
            "Grabaciones y clips"])
        self.assertEqual(nombres["Perfiles"], [
            "Perfiles de OBS", "Usar este perfil", "Usar para…", "Nuevo…",
            "Duplicar…", "Eliminar perfil", "Editar ajustes…",
            "Preparar perfiles…"])
        self.assertEqual(nombres["Escena"], [
            "Escenas", "Cambiar escena", "Agregar escena…", "Fuentes",
            "Aplicar diseño…", "Guardar disposición…", "Agregar fuente…",
            "Deshacer todos los cambios"])

    def test_general_usa_campo_estado_con_el_resumen_ordenado(self):
        ventana = self._crear()
        ventana._pagina_transmision._destino_guardado = "YouTube"
        ventana._general_leida((self._estado(
            problemas=("El micrófono está silenciado.",), perfil="Perfil"),
            {"cpuUsage": 12.6}))
        campo = ventana._pagina_general.txt_estado
        self.assertIsInstance(campo, CampoEstado)
        self.assertEqual(campo.GetValue().splitlines(), [
            "Revisa antes de transmitir: El micrófono está silenciado.",
            "Escena actual: Principal",
            "Micrófono Mic/Aux: activado",
            "Grabación: detenida",
            "Conectado con OBS. Perfil: Perfil.",
            "Uso de CPU: 13 %.",
        ])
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
                    if boton.GetBackgroundColour() == tema._T.primary]
                if principal is not None:
                    self.assertEqual(
                        principal.GetBackgroundColour(), tema._T.primary)
                    self.assertEqual(primarios, [principal])
                else:
                    self.assertEqual(primarios, [])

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
