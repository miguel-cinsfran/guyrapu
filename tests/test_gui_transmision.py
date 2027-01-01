# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la pestaña Transmisión dentro del panel de OBS."""

import pathlib
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.obs import consultas_transmision
from guyrapu.obs import obs_cliente
from guyrapu.obs import obs_disposicion
from guyrapu.obs import obs_prevuelo
from guyrapu.obs import transmision_directa
from guyrapu.obs.fuente_chat import NOMBRE_FUENTE
from guyrapu.obs.obs_escena import FilaFuente
from guyrapu.ui import confirmar_transmision as modulo_confirmar
from guyrapu.ui import control_grabacion
from guyrapu.ui import comando_directo
from guyrapu.ui import cuadro_edicion
from guyrapu.ui import escena_pagina_escena
from guyrapu.ui import escena_pagina_fuentes
from guyrapu.ui import gui_grabaciones
from guyrapu.ui import gui as modulo_gui
from guyrapu.ui import gui_microfono
from guyrapu.ui import gui_transmision
from guyrapu.ui import menu_transmision
from guyrapu.ui import mover_con_flechas
from guyrapu.ui import obs_ventana
from guyrapu.ui import operaciones_obs
from guyrapu.ui import tema
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible
from tests.dobles import HiloInmediato, avisar_de as _avisar_de

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


class GestorFalso:

    def __init__(self, fallo=False):
        self.fallo = fallo
        self.llamadas = []
        self.fuentes_enviadas = []
        self.snap = obs_disposicion.SnapshotPanel(
            conectado=True, escena="Principal", ancho=460, alto=620,
            lienzo_ancho=1600, lienzo_alto=900, izquierda=32, arriba=18,
            visible=True, bloqueada=False)
        self.tiene_panel = True
        self.perfil = ""
        self.transmitiendo = False
        self.grabando = False
        self.grabacion_en_pausa = False
        self.ruta_grabacion = ""
        self.silenciado = False
        self.escena_resultante = "Principal"
        self.problemas_revision = ()
        self.escalable = True
        self.instantaneas = []
        self.snap_nuevo = self.snap
        self.transformacion_inicial = {"positionX": 32, "positionY": 18,
                                       "alignment": 5}
        self.opciones_ventana = (("Champions, de juego.exe",
                                  "Champions:Ventana:juego.exe"),
                                 ("Charla, de otro.exe",
                                  "Charla:Ventana:otro.exe"))
        self.actual_ventana = "Champions:Ventana:juego.exe"

    def conectar(self):
        if self.fallo:
            raise obs_cliente.ObsError("OBS no está disponible")
        self.llamadas.append(("conectar",))

    def cerrar(self): self.llamadas.append(("cerrar",))
    @property
    def conectado(self): return not self.fallo
    def escenas(self): return ("Principal", "Juego")
    def escena_al_aire(self): return self.escena_resultante
    def poner_escena_al_aire(self, escena):
        self.llamadas.append(("poner_escena_al_aire", escena))
        return self.escena_resultante
    def fuentes(self, escena):
        return {"Principal": tuple(fuente for fuente in ("Cámara", "Chat en el vídeo", "Juego")
                                    if fuente != "Chat en el vídeo" or self.tiene_panel),
                "Juego": ("Captura",)}.get(escena, ())

    def filas_escena(self, escena, parada=None):
        return tuple(FilaFuente(nombre, nombre, True, False)
                     for nombre in self.fuentes(escena))
    def asegurar_fuente(self, *args):
        self.llamadas.append(("asegurar_fuente",) + args)
        self.tiene_panel = True
    def estado_transmision(self):
        return {"outputActive": self.transmitiendo, "outputDuration": 61,
                "outputSkippedFrames": 0, "outputTotalFrames": 100}
    def estado_grabacion(self):
        return {"outputActive": self.grabando, "outputPaused": self.grabacion_en_pausa,
                "outputTimecode": "00:01:02.000"}
    def alternar_grabacion(self):
        self.grabando = not self.grabando
        self.llamadas.append(("alternar_grabacion",))
        return self.grabando
    def alternar_grabacion_con_ruta(self):
        self.grabando = not self.grabando
        self.llamadas.append(("alternar_grabacion_con_ruta",))
        return self.grabando, "" if self.grabando else self.ruta_grabacion
    def alternar_pausa_grabacion(self):
        anterior = self.grabacion_en_pausa
        self.grabacion_en_pausa = not self.grabacion_en_pausa
        self.llamadas.append(("alternar_pausa_grabacion",))
        return self.grabacion_en_pausa, anterior
    def alternar_transmision(self):
        self.transmitiendo = not self.transmitiendo
        self.llamadas.append(("alternar_transmision",))
        return self.transmitiendo
    def perfil_actual(self, parada=None): return self.perfil
    def estadisticas(self, parada=None):
        return {"cpuUsage": 12.6, "outputSkippedFrames": 3,
                "outputTotalFrames": 100, "renderSkippedFrames": 5,
                "renderTotalFrames": 200, "availableDiskSpace": 2048}
    def preparar_destino(self, destino, parada=None):
        self.llamadas.append(("preparar_destino", destino))
        self.perfil = destino
        return {"destino": destino, "perfil": destino,
                "coleccion": destino, "ancho": 720, "alto": 1280}
    def revisar(self, destino, parada=None):
        return obs_prevuelo.Revision(
            destino, destino, destino, 720, 1280, "Principal",
            (), (), None, tuple(self.problemas_revision))
    def entradas_audio(self):
        return (("Mic/Aux", "wasapi_input_capture"),)
    def microfono_especial(self):
        return ""
    def _pedir(self, tipo, datos=None, parada=None):
        return {}
    def silenciada(self, fuente):
        return self.silenciado
    def alternar_silencio(self, fuente):
        self.silenciado = not self.silenciado
        self.llamadas.append(("alternar_silencio", fuente))
        return self.silenciado
    def dispositivo(self, fuente, predeterminado):
        return "", False
    def elementos(self, escena, parada=None):
        return [{"sceneItemId": indice + 1, "sourceName": nombre,
                 "sceneItemIndex": indice,
                 "sceneItemTransform": {
                     "positionX": 32, "positionY": 18, "alignment": 5,
                     "rotation": 0, "scaleX": 1, "scaleY": 1,
                     "boundsType": "OBS_BOUNDS_NONE",
                     "boundsAlignment": 0, "boundsWidth": 0, "boundsHeight": 0,
                     "cropLeft": 0, "cropRight": 0, "cropTop": 0,
                     "cropBottom": 0}}
                for indice, nombre in enumerate(self.fuentes(escena))]
    def _llamar(self, nombre, args, kwargs):
        self.llamadas.append((nombre,) + args)
        self.fuentes_enviadas.append((nombre, kwargs.get("fuente")))
        self.snap = self.snap_nuevo
    def colocar(self, *args, **kwargs): self._llamar("colocar", args, kwargs)
    def transformar(self, escena, transformacion, parada=None, *, fuente=""):
        self._llamar("transformar", (escena, transformacion), {"fuente": fuente})
    def posicionar(self, *args, **kwargs): self._llamar("posicionar", args, kwargs)
    def transformacion(self, *args, **kwargs): return self.transformacion_inicial
    def mover(self, *args, **kwargs): self._llamar("mover", args, kwargs)
    def redimensionar(self, *args, **kwargs): self._llamar("redimensionar", args, kwargs)
    def escalar(self, *args, **kwargs):
        self._llamar("escalar", args, kwargs)
        return self.escalable
    def mostrar(self, *args, **kwargs): self._llamar("mostrar", args, kwargs)
    def fijar(self, *args, **kwargs): self._llamar("fijar", args, kwargs)
    def al_frente(self, *args, **kwargs): self._llamar("al_frente", args, kwargs)
    def instantanea(self, *args, **kwargs):
        self.instantaneas.append((args, kwargs.get("fuente")))
        return self.snap
    def descripcion_escena(self, escena=None, parada=None):
        if escena:
            return (f"Escena: {escena}. 1 fuente, de adelante hacia atrás.\n"
                    "1: Juego, captura de pantalla, ocupa todo el vídeo, se ve.")
        return ("Escena actual: Principal. 1 fuente, de adelante hacia atrás.\n"
                "1: Juego, captura de pantalla, ocupa todo el vídeo, se ve.")
    def captura_de_escena(self, *args):
        self.llamadas.append(("captura_de_escena",) + args)
    def ventanas(self, escena, parada=None):
        self.llamadas.append(("ventanas", escena))
        return tuple(self.opciones_ventana), self.actual_ventana
    def usar_ventana(self, escena, valor, parada=None):
        self.llamadas.append(("usar_ventana", escena, valor))
        return "Ahora se captura Champions, de juego.exe."


class Evento:
    def Skip(self): pass


class EventoTecla:

    def __init__(self, codigo, ctrl=False, shift=False):
        self.codigo = codigo
        self.ctrl = ctrl
        self.shift = shift
        self.se_omitio = False

    def GetKeyCode(self): return self.codigo
    def ControlDown(self): return self.ctrl
    def ShiftDown(self): return self.shift
    def Skip(self): self.se_omitio = True


def _asegurar_sin_obs(*args, **kwargs):
    return False


def _asegurar_conecta(probar_conexion, al_anunciar=None, parada=None):
    return probar_conexion()


def _revision(problemas=()):
    return obs_prevuelo.Revision(
        "TikTok", "TikTok", "TikTok", 720, 1280, "Principal",
        (), (), None, tuple(problemas))


def _perfil_restream(nombre="Uno", orientacion="vertical", canales=(1,)):
    from guyrapu.restream.perfiles import Perfil
    return Perfil(nombre=nombre, canales=canales, orientacion=orientacion)


class PrincipalFalsa:

    def __init__(self, config=None):
        self._config = {"tiktok_usuario": "", "obs_microfono": "Mic/Aux",
                        "grabar_al_transmitir": False}
        self._config.update(config or {})
        self._atajos = {}
        self._alive = True
        self._obs_transmitiendo = False
        self.alternar_panel = mock.Mock(return_value=True)
        self.supervisar = mock.Mock(return_value=False)
        self.guardar_usuario = mock.Mock(side_effect=lambda usuario: usuario)
        self.guardar_destino = mock.Mock(side_effect=lambda destino: destino)

    def _cambiar_overlay(self, encender):
        return self.alternar_panel(encender)

    def _supervisar_transmision(self, *args, **kwargs):
        return self.supervisar(*args, **kwargs)

    def _guardar_usuario_tiktok(self, usuario):
        return self.guardar_usuario(usuario)

    def _guardar_destino_transmision(self, destino):
        return self.guardar_destino(destino)

    def _actualizar_boton_directo(self):
        pass


class OperacionesFalsas:

    def __init__(self):
        self.cerrando = False
        self.en_vuelo = False
        self.mensajes = []

    def en_hilo(self, funcion, al_terminar=None):
        self.en_vuelo = True
        try:
            resultado = funcion()
        except Exception as error:
            self.fallo(str(error))
            return
        self.en_vuelo = False
        if al_terminar is not None:
            al_terminar(resultado)

    def fallo(self, mensaje):
        self.en_vuelo = False
        self.mensajes.append(mensaje)

    def cerrar(self):
        self.cerrando = True


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPanelTransmision(unittest.TestCase):

    # Las pruebas de solo lectura comparten una ventana armada una sola vez.
    COMPARTIDAS = frozenset({
        "test_boton_directo_se_pinta_como_principal",
        "test_no_queda_texto_con_preparar_destino_ni_panel",
        "test_titulo_y_grupos",
        "test_f1_abre_el_manual_de_uso",
        "test_orden_de_tab_de_la_pestana",
        "test_la_pestana_no_tiene_lista_ni_campo_de_destino",
        "test_al_abrir_en_transmision_enfoca_el_boton_del_directo",
        "test_general_tiene_una_lista_de_estado",
        "test_ventana_mide_al_menos_600_de_ancho",
        "test_tras_un_fallo_el_foco_queda_donde_estaba",
        "test_la_casilla_del_chat_no_existe",
        "test_la_pestana_no_tiene_el_panel_de_grabacion",
        "test_la_pestana_no_tiene_campo_de_estado_ni_actualizar",
        "test_la_pestana_no_tiene_los_botones_que_salieron",
        "test_el_panel_ya_no_tiene_los_controles_que_salieron",
        "test_letras_de_atajo_unicas_y_ascii",
        "test_los_botones_tienen_sus_nombres_accesibles",
        "test_botones_de_prueba_llaman_a_su_callback",
    })

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.anuncios = []
        cls.categorias = []
        cls.sonar = mock.Mock()

        def anunciar(texto, categoria=""):
            cls.anuncios.append(texto)
            cls.categorias.append(categoria)

        cls.encender = mock.Mock()
        cls.apagar = mock.Mock()
        cls.sonido = mock.Mock()
        cls.recargar = mock.Mock()
        cls.guardar_opcion = mock.Mock()
        cls.diagnostico = mock.Mock()
        parches = [
            mock.patch.object(threading, "Thread", HiloInmediato),
            mock.patch.object(gui_transmision.overlay_servidor,
                              "esta_encendido", return_value=False),
            mock.patch.object(gui_transmision.overlay_servidor, "encender",
                              cls.encender),
            mock.patch.object(gui_transmision.overlay_servidor, "apagar",
                              cls.apagar),
            mock.patch.object(gui_transmision, "sound_player", cls.sonido),
            mock.patch.object(gui_transmision.obs_panel_recarga,
                              "recargar_fuente_panel", cls.recargar),
            mock.patch.object(gui_transmision, "diagnostico",
                              cls.diagnostico),
            mock.patch.object(modulo_gui, "guardar_opcion",
                              cls.guardar_opcion),
            mock.patch.object(obs_ventana.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(gui_transmision.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(obs_ventana, "anunciar", anunciar),
            mock.patch.object(gui_transmision, "anunciar", anunciar),
            mock.patch.object(gui_transmision.ganchos, "cargar_perfiles",
                              return_value=[]),
            mock.patch.object(operaciones_obs, "anunciar", anunciar),
            mock.patch.object(gui_microfono, "anunciar", anunciar),
            mock.patch.object(escena_pagina_escena, "anunciar", anunciar),
            mock.patch.object(escena_pagina_fuentes, "anunciar", anunciar),
            mock.patch.object(cuadro_edicion, "anunciar", anunciar),
            mock.patch.object(mover_con_flechas, "anunciar", anunciar),
            mock.patch.object(comando_directo, "anunciar", anunciar),
            mock.patch.object(operaciones_obs, "avisar",
                              _avisar_de(anunciar, cls.sonar)),
            mock.patch.object(control_grabacion, "avisar",
                              _avisar_de(anunciar, cls.sonar)),
            mock.patch.object(comando_directo, "avisar",
                              _avisar_de(anunciar, cls.sonar)),
            mock.patch.object(comando_directo._snd, "reproducir"),
            mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                              return_value=[]),
            mock.patch.object(gui_microfono, "abrir_microfono_obs"),
        ]
        for parche in parches:
            parche.start()
            cls.addClassCleanup(parche.stop)
        cls.asegurar = mock.patch.object(
            obs_ventana.obs_lanzador, "asegurar_obs", _asegurar_sin_obs)
        cls.asegurar_mock = cls.asegurar.start()
        cls.addClassCleanup(cls.asegurar.stop)
        cls.principal = PrincipalFalsa()
        cls.gestor = GestorFalso()
        cls.ventana = obs_ventana.VentanaObs(
            None, cls.principal, gestor=cls.gestor)
        cls.dialogo = cls.ventana._pagina_transmision

    @classmethod
    def tearDownClass(cls):
        destruir(cls.ventana)
        del cls.ventana
        del cls.dialogo
        del cls.principal
        del cls.gestor
        del cls.asegurar
        del cls.asegurar_mock
        del cls.diagnostico
        del cls.guardar_opcion
        del cls.recargar
        del cls.sonido
        del cls.apagar
        del cls.encender
        del cls.sonar
        del cls.categorias
        del cls.anuncios
        del cls.app

    def setUp(self):
        if self._testMethodName in self.COMPARTIDAS:
            self.principal = type(self).principal
            self.gestor = type(self).gestor
            self.anuncios = type(self).anuncios
            self.categorias = type(self).categorias
            self.sonar = type(self).sonar
            self.encender = type(self).encender
            self.apagar = type(self).apagar
            self.sonido = type(self).sonido
            self.recargar = type(self).recargar
            self.guardar_opcion = type(self).guardar_opcion
            self.diagnostico = type(self).diagnostico
            self.asegurar = type(self).asegurar
            self.asegurar_mock = type(self).asegurar_mock
            self.ventana = type(self).ventana
            self.dialogo = type(self).dialogo
            self.anuncios.clear()
            self.categorias.clear()
            return
        self.app = app_de_prueba()
        self.anuncios = []
        self.categorias = []
        self.sonar = mock.Mock()
        def anunciar(texto, categoria=""):
            self.anuncios.append(texto)
            self.categorias.append(categoria)
        self.encender = mock.Mock()
        self.apagar = mock.Mock()
        self.sonido = mock.Mock()
        self.recargar = mock.Mock()
        self.guardar_opcion = mock.Mock()
        self.diagnostico = mock.Mock()
        self.parches = [
            mock.patch.object(threading, "Thread", HiloInmediato),
            mock.patch.object(gui_transmision.overlay_servidor,
                              "esta_encendido", return_value=False),
            mock.patch.object(gui_transmision.overlay_servidor, "encender",
                              self.encender),
            mock.patch.object(gui_transmision.overlay_servidor, "apagar",
                              self.apagar),
            mock.patch.object(gui_transmision, "sound_player", self.sonido),
            mock.patch.object(gui_transmision.obs_panel_recarga,
                              "recargar_fuente_panel", self.recargar),
            mock.patch.object(gui_transmision, "diagnostico",
                              self.diagnostico),
            mock.patch.object(modulo_gui, "guardar_opcion",
                              self.guardar_opcion),
            mock.patch.object(obs_ventana.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(gui_transmision.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(obs_ventana, "anunciar", anunciar),
            mock.patch.object(gui_transmision, "anunciar", anunciar),
            mock.patch.object(gui_transmision.ganchos, "cargar_perfiles",
                              return_value=[]),
            mock.patch.object(operaciones_obs, "anunciar", anunciar),
            mock.patch.object(gui_microfono, "anunciar", anunciar),
            mock.patch.object(escena_pagina_escena, "anunciar", anunciar),
            mock.patch.object(escena_pagina_fuentes, "anunciar", anunciar),
            mock.patch.object(cuadro_edicion, "anunciar", anunciar),
            mock.patch.object(mover_con_flechas, "anunciar", anunciar),
            mock.patch.object(comando_directo, "anunciar", anunciar),
            mock.patch.object(operaciones_obs, "avisar",
                              _avisar_de(anunciar, self.sonar)),
            mock.patch.object(control_grabacion, "avisar",
                              _avisar_de(anunciar, self.sonar)),
            mock.patch.object(comando_directo, "avisar",
                              _avisar_de(anunciar, self.sonar)),
            mock.patch.object(comando_directo._snd, "reproducir"),
            mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                              return_value=[]),
            mock.patch.object(gui_microfono, "abrir_microfono_obs"),
        ]
        for parche in self.parches:
            parche.start()
        self.addCleanup(self._frenar)
        self.asegurar = mock.patch.object(
            obs_ventana.obs_lanzador, "asegurar_obs", _asegurar_sin_obs)
        self.asegurar_mock = self.asegurar.start()
        self.addCleanup(self.asegurar.stop)
        self.principal = PrincipalFalsa()
        self.gestor = GestorFalso()
        self.ventana = self._crear()
        self.dialogo = self.ventana._pagina_transmision

    def _frenar(self):
        for parche in reversed(self.parches):
            parche.stop()

    def _crear(self, gestor=None, principal=None,
               pestana=obs_ventana.PESTANA_TRANSMISION, alternar_panel=None,
               supervisar=None, guardar_usuario=None, guardar_destino=None,
               usuario_tiktok=None, asegurar=None):
        principal = principal or self.principal
        if alternar_panel is not None:
            principal.alternar_panel = alternar_panel
        if supervisar is not None:
            principal.supervisar = supervisar
        if guardar_usuario is not None:
            principal.guardar_usuario = guardar_usuario
        if guardar_destino is not None:
            principal.guardar_destino = guardar_destino
        if usuario_tiktok is not None:
            principal._config["tiktok_usuario"] = usuario_tiktok
        self.asegurar_mock.side_effect = asegurar or _asegurar_sin_obs
        ventana = obs_ventana.VentanaObs(
            None, principal, gestor=self.gestor if gestor is None else gestor,
            pestana=pestana)
        self.addCleanup(destruir, ventana)
        return ventana

    def _nombres_en_orden(self, ventana):
        nombres = []
        for hijo in ventana.GetChildren():
            if isinstance(hijo, (wx.Choice, wx.TextCtrl, wx.Button,
                                 wx.CheckBox, wx.SpinCtrl)) and hijo.IsShown():
                nombres.append(hijo.GetName())
            nombres.extend(self._nombres_en_orden(hijo))
        return nombres

    def _pulsar(self, boton_):
        boton_.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, boton_.GetId()))

    def _elegir(self, destino):
        self.dialogo._destino_guardado = destino

    def test_boton_directo_se_pinta_como_principal(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        self.assertEqual(self.dialogo.btn_directo.GetBackgroundColour(),
                         tema._T.primary)

    def test_finalizar_directo_no_se_pinta_como_principal(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        boton = self.dialogo.btn_directo
        for transmitiendo, deteniendo, fondo, letra in (
                (True, False, tema._T.btn, tema._T.red),
                (True, True, tema._T.btn, tema._T.btn_t),
                (False, False, tema._T.primary, tema._T.primary_t)):
            with self.subTest(transmitiendo=transmitiendo,
                              deteniendo=deteniendo):
                self.gestor.transmitiendo = transmitiendo
                self.dialogo._directo.sincronizar(transmitiendo, deteniendo)
                self.assertEqual(
                    (boton.GetBackgroundColour(), boton.GetForegroundColour()),
                    (wx.Colour(fondo), wx.Colour(letra)))

    def test_no_queda_texto_con_preparar_destino_ni_panel(self):
        raiz = pathlib.Path(__file__).resolve().parents[1]
        for relativo in ("guyrapu/ui/gui_transmision.py",
                         "guyrapu/obs/obs_prevuelo.py",
                         "guyrapu/obs/obs_destinos.py",
                         "guyrapu/obs/obs_disposicion.py"):
            with self.subTest(archivo=relativo):
                texto = (raiz / relativo).read_text(encoding="utf-8")
                self.assertNotIn("Preparar destino", texto)
                self.assertNotIn("Preparar panel", texto)

    def test_titulo_y_grupos(self):
        self.assertEqual(self.ventana.GetTitle(), "Panel de OBS")
        titulos = [caja.GetLabel() for caja in self._titulos(self.dialogo)]
        self.assertEqual(
            titulos, ["Directo", "Antes de transmitir", "Varias plataformas"])

    def test_el_panel_abre_en_general_y_general_es_la_pagina_cero(self):
        ventana = self._crear(pestana=obs_ventana.PESTANA_GENERAL)
        self.assertEqual(ventana.nb.GetSelection(), 0)
        self.assertEqual(
            [ventana.nb.GetPageText(i)
             for i in range(ventana.nb.GetPageCount())],
            ["General", "Escena", "Transmisión", "Audio", "Grabación",
             "Perfiles"])

    def test_pasar_a_general_vuelve_a_leer_el_estado(self):
        self.gestor.grabando = True
        evento = wx.BookCtrlEvent(
            wx.EVT_NOTEBOOK_PAGE_CHANGED.typeId, self.ventana.nb.GetId())
        evento.SetSelection(obs_ventana.PESTANA_GENERAL)
        self.ventana.nb.GetEventHandler().ProcessEvent(evento)
        self.assertIn("Grabación: en curso, 00:01:02",
                      self.ventana._pagina_general.texto())

    def test_f1_abre_el_manual_de_uso(self):
        from guyrapu.ui import gui_menu

        with mock.patch.object(gui_menu, "abrir_documento_paquete") as abrir:
            self.ventana._al_tecla(EventoTecla(wx.WXK_F1))
        abrir.assert_called_once_with(
            self.ventana, "MANUAL", "Manual de uso", "panel-obs")

    def _titulos(self, ventana):
        titulos = []
        for hijo in ventana.GetChildren():
            if (isinstance(hijo, wx.StaticText)
                    and hijo.GetFont().GetWeight() == wx.FONTWEIGHT_BOLD):
                titulos.append(hijo)
            titulos.extend(self._titulos(hijo))
        return titulos

    def test_orden_de_tab_de_la_pestana(self):
        self.assertEqual(self._nombres_en_orden(self.dialogo), [
            "Transmitir en directo", "Probar equipo…", "Probar conexión…",
            "Restream…"])

    def test_la_pestana_no_tiene_lista_ni_campo_de_destino(self):
        for nombre in ("Transmitir a", "Usuario de TikTok"):
            with self.subTest(nombre=nombre):
                self.assertIsNone(
                    self._control_por_nombre(self.dialogo, nombre))

    def test_intro_con_el_foco_en_cualquier_control_no_transmite(self):
        supervisar = mock.Mock(return_value=False)
        ventana = self._crear(supervisar=supervisar)
        pagina = ventana._pagina_transmision
        for control in (pagina.btn_directo, pagina.btn_restream):
            with self.subTest(control=control.GetName()):
                control.SetFocus()
                evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
                evento.KeyCode = wx.WXK_RETURN
                control.GetEventHandler().ProcessEvent(evento)
        supervisar.assert_not_called()

    def test_al_abrir_no_anuncia_el_estado(self):
        self.anuncios.clear()
        ventana = self._crear()
        self.assertEqual(self.anuncios, [])
        self.assertEqual(ventana._pagina_general.texto().splitlines()[0],
                         "Elige a dónde transmitir")

    def test_si_cambia_de_pestana_durante_la_carga_el_foco_no_va_a_general(self):
        with mock.patch.object(obs_ventana.VentanaObs, "_inicial_cargada"):
            ventana = self._crear(pestana=obs_ventana.PESTANA_GENERAL)
        ventana.nb.SetSelection(obs_ventana.PESTANA_TRANSMISION)
        ventana._pagina_transmision.btn_directo.SetFocus()
        ventana._inicial_cargada(ventana._cargar_inicial())
        self.assertIs(ventana.FindFocus(),
                      ventana._pagina_transmision.btn_directo)

    def test_al_abrir_en_transmision_enfoca_el_boton_del_directo(self):
        pagina = self.dialogo
        with mock.patch.object(pagina.btn_directo, "SetFocus") as foco:
            pagina.enfocar_inicial()
        foco.assert_called_once_with()

    def test_general_tiene_una_lista_de_estado(self):
        lista = self.ventana._pagina_general.lista
        self.assertIsInstance(lista, wx.ListBox)
        self.assertEqual(lista.GetName(), "Estado")
        hijos = list(lista.GetParent().GetChildren())
        indice = hijos.index(lista)
        self.assertEqual(hijos[indice - 1].GetLabel(), "&Estado:")

    def test_ventana_mide_al_menos_600_de_ancho(self):
        self.assertGreaterEqual(self.ventana.GetSize().GetWidth(), 600)

    def test_actualizar_estado_anuncia_el_cuadro_entero(self):
        self._elegir("YouTube")
        self.anuncios.clear()
        self._pulsar(self.ventana._pagina_general.btn_actualizar)
        self.assertEqual(len(self.anuncios), 1)
        self.assertIn("Preparado para transmitir a YouTube", self.anuncios[0])
        self.assertIn("Escena actual: Principal", self.anuncios[0])
        self.assertIn("Grabación: detenida", self.anuncios[0])

    def test_fallo_se_escribe_en_estado(self):
        self.ventana._escribir_fallo("OBS no contesta")
        self.assertEqual(self.ventana._pagina_general.texto(),
                         "OBS no contesta")

    def test_tras_un_fallo_el_foco_queda_donde_estaba(self):
        with mock.patch.object(self.ventana.btn_cerrar, "SetFocus") as cerrar, \
                mock.patch.object(
                    self.ventana._pagina_general.lista,
                    "SetFocus") as estado:
            self.ventana._anotar_trabajo()
        cerrar.assert_not_called()
        estado.assert_not_called()

    def test_fallo_al_abrir_deja_los_controles_habilitados_y_muestra_error(self):
        gestor = GestorFalso(fallo=True)
        ventana = self._crear(gestor=gestor, asegurar=_asegurar_conecta)
        pagina = ventana._pagina_transmision
        self.assertEqual(
            ventana._pagina_general.texto(),
            "OBS no está disponible. Abre OBS y elige Conectar.")
        self.assertTrue(pagina.btn_restream.IsEnabled())
        self.assertIn("(sin conexión con OBS)",
                      ventana._pagina_escena.btn_cambiar.GetLabel())

    def test_una_excepcion_no_prevista_libera_el_dialogo_y_avisa(self):
        def falla():
            raise TypeError("'NoneType' object is not subscriptable")
        with mock.patch.object(operaciones_obs.logger, "warning"), \
                mock.patch.object(obs_cliente.logger, "warning"):
            self.ventana._en_hilo(falla)
        self.assertFalse(self.ventana._operaciones.en_vuelo)
        self.assertIn("OBS no pudo completar la operación",
                      self.ventana._pagina_general.texto())
        self.assertTrue(any("OBS no pudo completar la operación" in aviso
                            for aviso in self.anuncios))

    def _estado_chat(self, tiene_chat):
        return SimpleNamespace(
            escena="Principal", transmision={"outputActive": False},
            grabacion={"outputActive": False}, perfil="", problemas=(),
            microfono="", silenciado=False, tiene_chat=tiene_chat)

    def test_estado_con_fuente_y_servicio_apagado_enciende_sin_anunciar(self):
        self.principal._config["overlay_puerto"] = 9100
        self.anuncios.clear()
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=False):
            self.dialogo.sincronizar_chat(self._estado_chat(True))
        self.encender.assert_called_once_with(9100)
        self.assertEqual(self.anuncios, [])
        self.assertTrue(self.principal._config["overlay_activo"])
        self.guardar_opcion.assert_called_once_with(
            modulo_gui.RUTA_CONFIG, "overlay", "activo", "true")
        self.diagnostico.crear_hilo.assert_called_once_with(
            self.recargar, "RecargarPanelObs")

    def test_estado_sin_fuente_y_servicio_encendido_apaga_y_guarda(self):
        self.anuncios.clear()
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=True):
            self.dialogo.sincronizar_chat(self._estado_chat(False))
        self.apagar.assert_called_once_with()
        self.assertEqual(self.anuncios, [])
        self.assertFalse(self.principal._config["overlay_activo"])
        self.guardar_opcion.assert_called_once_with(
            modulo_gui.RUTA_CONFIG, "overlay", "activo", "false")

    def test_puerto_ocupado_anuncia_una_sola_vez(self):
        self.encender.side_effect = (
            gui_transmision.overlay_servidor.OverlayPuertoOcupadoError("ocupado"))
        self.anuncios.clear()
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=False):
            self.dialogo.sincronizar_chat(self._estado_chat(True))
            self.dialogo.sincronizar_chat(self._estado_chat(True))
        self.assertEqual(
            self.anuncios,
            ["No se pudo activar el chat en el vídeo: el puerto 8730 está en "
             "uso. Cámbialo en Preferencias, categoría OBS."])
        self.sonido.reproducir.assert_called_once_with("error")
        self.guardar_opcion.assert_not_called()

    def test_la_casilla_del_chat_no_existe(self):
        self.assertFalse(hasattr(self.dialogo, "chk_chat"))
        self.assertIsNone(self._control_por_nombre(
            self.dialogo, "Mostrar chat en el vídeo"))

    def test_sin_obs_conectado_no_toca_el_servicio(self):
        self.gestor.fallo = True
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=False):
            self.dialogo.sincronizar_chat(self._estado_chat(True))
        self.encender.assert_not_called()
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=True):
            self.dialogo.sincronizar_chat(self._estado_chat(False))
        self.apagar.assert_not_called()

    def test_una_lectura_de_general_con_fuente_enciende(self):
        self.anuncios.clear()
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=False):
            self.ventana._general_leida((self._estado_chat(True), {}))
        self.encender.assert_called_once_with(8730)
        self.assertEqual(self.anuncios, [])

    def test_una_lectura_de_general_actualizada_con_fuente_enciende(self):
        self.anuncios.clear()
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=False):
            self.ventana._general_actualizada((self._estado_chat(True), {}))
        self.encender.assert_called_once_with(8730)

    def test_una_lectura_de_grabacion_con_fuente_enciende(self):
        self.anuncios.clear()
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=False):
            self.ventana._grabacion_leida(self._estado_chat(True))
        self.encender.assert_called_once_with(8730)

    def test_al_encender_por_p3_recarga_la_fuente(self):
        self.diagnostico.crear_hilo.side_effect = (
            lambda funcion, nombre: HiloInmediato(funcion))
        with mock.patch.object(gui_transmision.overlay_servidor,
                               "esta_encendido", return_value=False):
            self.dialogo.sincronizar_chat(self._estado_chat(True))
        self.recargar.assert_called_once_with()

    def test_el_estado_de_general_dice_microfono_y_escena_al_aire(self):
        self.ventana._general_leida((SimpleNamespace(
            escena="Principal", transmision={"outputActive": False},
            grabacion={"outputActive": False}, perfil="", problemas=(),
            microfono="Mic/Aux", silenciado=True), {}))
        texto = self.ventana._pagina_general.texto()
        self.assertIn("Escena actual: Principal", texto)
        self.assertIn("Micrófono Mic/Aux: silenciado", texto)

    def test_la_pestana_no_tiene_el_panel_de_grabacion(self):
        for nombre in ("_grabacion", "btn_grabar", "btn_pausar",
                       "btn_grabaciones"):
            with self.subTest(nombre=nombre):
                self.assertFalse(hasattr(self.dialogo, nombre))

    def test_la_pestana_no_tiene_campo_de_estado_ni_actualizar(self):
        self.assertFalse(hasattr(self.dialogo, "txt_estado"))
        self.assertFalse(hasattr(self.dialogo, "btn_actualizar"))

    def test_el_estado_de_general_sigue_diciendo_si_se_graba(self):
        self.ventana._general_leida((SimpleNamespace(
            escena="Principal", transmision={"outputActive": False},
            grabacion={"outputActive": True, "outputPaused": False,
                       "outputTimecode": "00:01:02.000"},
            microfono="Mic/Aux", silenciado=False, perfil="", problemas=()),
            {}))
        self.assertIn("Grabación: en curso, 00:01:02",
                      self.ventana._pagina_general.texto())

    def test_tras_una_operacion_de_transmision_se_relee_general(self):
        self.gestor.grabando = True
        self.dialogo._al_cambiar_directo()
        self.assertIn("Grabación: en curso, 00:01:02",
                      self.ventana._pagina_general.texto())

    def test_consulta_rapida_no_anuncia_la_espera(self):
        self._pulsar(self.ventana._pagina_general.btn_actualizar)
        self.assertFalse(
            self.ventana._operaciones._temporizador_consulta.IsRunning())
        self.assertNotIn("Consultando OBS", self.anuncios)

    def test_la_pestana_no_tiene_los_botones_que_salieron(self):
        for nombre in ("btn_escena", "btn_grabacion", "btn_mostrar_obs",
                       "btn_actualizar", "btn_cerrar"):
            with self.subTest(nombre=nombre):
                self.assertFalse(hasattr(self.dialogo, nombre))

    def test_restream_abre_la_ventana_como_el_menu(self):
        with mock.patch.object(menu_transmision, "abrir_restream") as abrir:
            self._pulsar(self.dialogo.btn_restream)
        abrir.assert_called_once_with(self.principal)

    def test_el_panel_ya_no_tiene_los_controles_que_salieron(self):
        for nombre in ("Preparar destino", "Preparar panel",
                       "Panel de chat para transmitir", "Estado del panel",
                       "Poner al aire", "Transmitir"):
            with self.subTest(nombre=nombre):
                self.assertIsNone(
                    self._control_por_nombre(self.dialogo, nombre))

    def _control_por_nombre(self, ventana, nombre):
        for hijo in ventana.GetChildren():
            if hijo.GetName() == nombre:
                return hijo
            encontrado = self._control_por_nombre(hijo, nombre)
            if encontrado is not None:
                return encontrado
        return None

    def test_letras_de_atajo_unicas_y_ascii(self):
        letras = [self._letra_de_atajo(etiqueta)
                  for etiqueta in self._etiquetas(self.dialogo)]
        letras = [letra for letra in letras if letra]
        self.assertEqual(len(letras), len(set(letras)), letras)
        for letra in letras:
            self.assertTrue(letra.isascii(), letra)

    @staticmethod
    def _letra_de_atajo(etiqueta):
        posicion = etiqueta.find("&")
        if posicion < 0 or posicion + 1 >= len(etiqueta):
            return ""
        return etiqueta[posicion + 1].upper()

    def _etiquetas(self, ventana):
        etiquetas = []
        for hijo in ventana.GetChildren():
            if isinstance(hijo, (wx.Button, wx.CheckBox, wx.StaticText)):
                etiquetas.append(hijo.GetLabel())
            etiquetas.extend(self._etiquetas(hijo))
        return etiquetas

    def test_foco_inicial_en_el_boton_del_directo(self):
        self.assertIs(self.dialogo.FindFocus(), self.dialogo.btn_directo)

    def test_los_botones_tienen_sus_nombres_accesibles(self):
        self.assertEqual(self.dialogo.btn_directo.GetName(),
                         "Transmitir en directo")
        self.assertEqual(self.dialogo.btn_probar_equipo.GetName(),
                         "Probar equipo…")
        self.assertEqual(self.dialogo.btn_probar_conexion.GetName(),
                         "Probar conexión…")
        self.assertEqual(self.dialogo.btn_restream.GetName(), "Restream…")

    def _estaticas(self, ventana):
        estaticas = []
        for hijo in ventana.GetChildren():
            if isinstance(hijo, wx.StaticText):
                estaticas.append(hijo)
            estaticas.extend(self._estaticas(hijo))
        return estaticas

    def _acomodar(self, control):
        if control.GetSizer() is not None:
            control.Layout()
        for hijo in control.GetChildren():
            self._acomodar(hijo)

    def _filas_de_transmision(self, pagina):
        return (
            ("Pregunta a dónde transmitir antes de empezar.",
             pagina.btn_directo),
            ("Graba unos segundos para comprobar si el perfil en uso "
             "funciona bien en este equipo.", pagina.btn_probar_equipo),
            ("Hace un directo privado en YouTube, que nadie ve, para medir "
             "la conexión.", pagina.btn_probar_conexion),
            ("Transmite a varias plataformas a la vez con una cuenta de "
             "Restream.", pagina.btn_restream),
        )

    def test_cada_boton_va_en_una_fila_con_su_frase_a_la_izquierda(self):
        ventana = self._crear()
        pagina = ventana._pagina_transmision
        self._acomodar(pagina)
        self.assertEqual(
            pagina.acciones,
            (pagina.btn_directo, pagina.btn_probar_equipo,
             pagina.btn_probar_conexion, pagina.btn_restream))
        etiquetas = {h.GetLabel(): h for h in self._estaticas(pagina)}
        for frase, control in self._filas_de_transmision(pagina):
            with self.subTest(frase=frase):
                etiqueta = etiquetas.get(frase)
                self.assertIsNotNone(etiqueta)
                self.assertFalse(etiqueta.AcceptsFocusFromKeyboard())
                rect_frase = rect_visible(etiqueta)
                rect_boton = rect_visible(control)
                self.assertLessEqual(
                    rect_frase.x + rect_frase.width, rect_boton.x)
                self.assertLessEqual(
                    abs((rect_frase.y + rect_frase.height / 2)
                        - (rect_boton.y + rect_boton.height / 2)), 2)

    def test_entre_un_grupo_y_el_titulo_siguiente_hay_aire(self):
        pagina = self._crear()._pagina_transmision
        self._acomodar(pagina)
        titulos = {h.GetLabel(): h for h in self._estaticas(pagina)}
        for boton, titulo in (
                (pagina.btn_directo, "Antes de transmitir"),
                (pagina.btn_probar_conexion, "Varias plataformas")):
            with self.subTest(titulo=titulo):
                self.assertGreaterEqual(
                    titulos[titulo].GetRect().y
                    - boton.GetRect().GetBottom(), pagina.FromDIP(24))

    def test_frases_en_dos_renglones_sin_cortar_ni_empujar_el_boton(
            self):
        ventana = self._crear()
        pagina = ventana._pagina_transmision
        pagina.SetSize((712, 600))
        self._acomodar(pagina)
        etiquetas = {h.GetLabel(): h for h in self._estaticas(pagina)}
        for frase, control in self._filas_de_transmision(pagina):
            with self.subTest(frase=frase):
                etiqueta = etiquetas[frase]
                self.assertEqual(etiqueta.GetLabel(), frase)
                self.assertNotIn("\n", etiqueta.GetLabel())
                dc = wx.ClientDC(etiqueta)
                try:
                    dc.SetFont(etiqueta.GetFont())
                    alto_linea = max(
                        etiqueta.GetCharHeight(),
                        dc.GetTextExtent("Ag").height)
                finally:
                    del dc
                self.assertLessEqual(
                    etiqueta.GetSize().height, 2 * alto_linea)
                rect_boton = rect_visible(control)
                self.assertGreaterEqual(rect_boton.x, 0)
                self.assertLessEqual(
                    rect_boton.x + rect_boton.width,
                    pagina.GetClientSize().width)

    def test_el_rotulo_cambiado_del_boton_directo_se_ve_entero(self):
        self.gestor.transmitiendo = True
        ventana = self._crear()
        pagina = ventana._pagina_transmision
        self._acomodar(pagina)
        for transmitiendo, deteniendo in ((True, False), (True, True)):
            with self.subTest(deteniendo=deteniendo):
                pagina._directo.sincronizar(transmitiendo, deteniendo)
                self._acomodar(pagina)
                boton_ = pagina.btn_directo
                rect_boton = rect_visible(boton_)
                self.assertEqual(
                    rect_boton.width, boton_.GetBestSize().width)
                esperada = transmision_directa.explicacion(
                    transmitiendo, deteniendo)
                frase = next(
                    h for h in self._estaticas(pagina)
                    if h.GetLabel() == esperada)
                self.assertLessEqual(
                    rect_visible(frase).x + rect_visible(frase).width,
                    rect_boton.x)

    def test_botones_de_prueba_llaman_a_su_callback(self):
        pagina = self.dialogo
        with mock.patch.object(pagina, "_al_probar_equipo") as equipo, \
                mock.patch.object(pagina, "_al_probar_conexion") as conexion:
            self._pulsar(pagina.btn_probar_equipo)
            equipo.assert_called_once_with()
            conexion.assert_not_called()
            equipo.reset_mock()
            self._pulsar(pagina.btn_probar_conexion)
            conexion.assert_called_once_with()
            equipo.assert_not_called()

    def _pedir(self, resultado):
        return mock.patch(
            "guyrapu.ui.gui_elegir_destino.pedir_destino",
            return_value=resultado)

    def test_el_boton_abre_el_cuadro_con_lo_guardado(self):
        pagina = self.dialogo
        self.principal._config["transmision_destino"] = "YouTube"
        self.principal._config["tiktok_usuario"] = "amigo"
        with self._pedir(None) as pedir:
            self._pulsar(pagina.btn_directo)
        pedir.assert_called_once_with(pagina, "YouTube", "amigo")

    def test_cancelar_no_transmite_anuncia_y_no_guarda(self):
        pagina = self.dialogo
        with self._pedir(None), \
                mock.patch.object(comando_directo.transmision_directa,
                                  "preparar") as preparar:
            self._pulsar(pagina.btn_directo)
        preparar.assert_not_called()
        self.assertIn("No se transmitió.", self.anuncios)
        self.principal.guardar_destino.assert_not_called()
        self.principal.guardar_usuario.assert_not_called()

    def test_continuar_guarda_y_prepara_con_lo_elegido(self):
        pagina = self.dialogo
        preparacion = SimpleNamespace(ya_transmitiendo=False,
                                      revision=mock.sentinel.revision)
        with self._pedir(("TikTok", "usuario")), \
                mock.patch.object(comando_directo.transmision_directa,
                                  "preparar", return_value=preparacion) as preparar, \
                mock.patch.object(comando_directo, "confirmar_transmision",
                                  return_value=True):
            self._pulsar(pagina.btn_directo)
        self.principal.guardar_destino.assert_any_call("TikTok")
        self.principal.guardar_usuario.assert_any_call("usuario")
        args, _ = preparar.call_args
        self.assertEqual(args[1], "TikTok")
        self.principal.supervisar.assert_any_call(
            "iniciar", "TikTok", "usuario")

    def test_destino_actual_usa_el_guardado_y_relee_los_perfiles(self):
        with self._con_perfiles(_perfil_restream("Uno", "vertical")) as cargar:
            self.dialogo._destino_guardado = "restream:Uno"
            self.assertEqual(self.dialogo.destino_actual(), "TikTok")
            cargar.assert_called()

    def _con_perfiles(self, *perfiles):
        return mock.patch.object(gui_transmision.ganchos, "cargar_perfiles",
                                 return_value=list(perfiles))

    def test_restream_sin_cuenta_no_transmite(self):
        pagina = self.dialogo
        with self._con_perfiles(_perfil_restream()), \
                self._pedir(("restream:Uno", "")), \
                mock.patch("guyrapu.restream.ganchos.cuenta_conectada",
                           return_value=False), \
                mock.patch.object(comando_directo, "avisar") as avisar:
            self._pulsar(pagina.btn_directo)
        self.assertEqual(
            avisar.call_args.args[0],
            "Para transmitir con un perfil de Restream hace falta conectar "
            "la cuenta, en el cuadro Restream, pestaña Cuenta.")
        self.assertEqual(avisar.call_args.args[1], "error")
        self.assertTrue(avisar.call_args.kwargs["error"])
        self.principal.supervisar.assert_not_called()

    def test_continuar_con_restream_prepara_y_supervisa(self):
        pagina = self.dialogo
        preparacion = SimpleNamespace(ya_transmitiendo=False,
                                      revision=mock.sentinel.revision)
        with self._con_perfiles(_perfil_restream("Vertical", "vertical")), \
                self._pedir(("restream:Vertical", "")), \
                mock.patch("guyrapu.restream.ganchos.cuenta_conectada",
                           return_value=True), \
                mock.patch.object(comando_directo.transmision_directa,
                                  "preparar",
                                  return_value=preparacion) as preparar:
            self._pulsar(pagina.btn_directo)
        args, _ = preparar.call_args
        self.assertEqual(args[1], "TikTok")
        self.principal.supervisar.assert_any_call(
            "iniciar", "restream:Vertical", "")
        self.principal.guardar_destino.assert_any_call("restream:Vertical")
        self.principal.guardar_usuario.assert_not_called()

    def test_cerrar_no_anuncia_ni_depende_del_error_de_obs(self):
        with mock.patch.object(obs_ventana, "GestorPanelObs",
                               return_value=self.gestor):
            ventana = obs_ventana.VentanaObs(None, self.principal)
        self.addCleanup(destruir, ventana)
        self.gestor.cerrar = mock.Mock(side_effect=obs_cliente.ObsError("sin red"))
        ventana._cerrar(Evento())
        self.gestor.cerrar.assert_called_once_with()
        self.assertNotIn("Consultando OBS", self.anuncios)

    def test_cerrar_detiene_el_aviso_pendiente(self):
        temporizador = mock.Mock()
        self.ventana._operaciones._temporizador_consulta = temporizador
        self.ventana._cerrar(Evento())
        temporizador.Stop.assert_called_once_with()

    def test_cerrar_el_panel_cierra_el_directo_de_la_pestana(self):
        with mock.patch.object(self.dialogo._directo, "cerrar") as cerrar:
            self.ventana._cerrar(Evento())
        cerrar.assert_called_once_with()

    def test_consulta_lenta_anuncia_la_espera(self):
        self.ventana._operaciones.en_vuelo = True
        self.ventana._operaciones._anunciar_consulta(Evento())
        self.assertIn("Consultando OBS", self.anuncios)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPseudoTransmisionVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.sonar = mock.Mock()
        self.parches = [
            mock.patch.object(threading, "Thread", HiloInmediato),
            mock.patch.object(gui_transmision.overlay_servidor,
                              "esta_encendido", return_value=False),
            mock.patch.object(gui_transmision.overlay_servidor, "encender"),
            mock.patch.object(gui_transmision.overlay_servidor, "apagar"),
            mock.patch.object(gui_transmision, "diagnostico"),
            mock.patch.object(modulo_gui, "guardar_opcion"),
            mock.patch.object(gui_transmision.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(gui_transmision, "anunciar",
                              lambda *args, **kwargs: None),
            mock.patch.object(operaciones_obs, "avisar",
                              lambda *args, **kwargs: None),
            mock.patch.object(control_grabacion, "avisar",
                              lambda *args, **kwargs: None),
            mock.patch.object(comando_directo, "anunciar",
                              lambda *args, **kwargs: None),
            mock.patch.object(comando_directo, "avisar",
                              lambda *args, **kwargs: None),
            mock.patch.object(gui_transmision.ganchos, "cargar_perfiles",
                              return_value=[]),
        ]
        for parche in self.parches:
            parche.start()
            self.addCleanup(parche.stop)

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        with con_pseudo():
            pagina = gui_transmision.PaginaTransmision(
                marco, PrincipalFalsa(), GestorFalso(), OperacionesFalsas())
            sin_marcar = textos_sin_marcar(pagina, propios=(
                "TikTok", "YouTube", "Principal", "Juego", "Mic/Aux",
                "Finalizando el directo", "Finalizando el directo, esperando a OBS"))
        self.addCleanup(destruir, pagina)
        self.assertEqual([], sin_marcar)


class TestPanelSinConsultasDeFuente(unittest.TestCase):

    def test_leer_estado_no_pide_ventanas_ni_descripcion(self):
        gestor = mock.Mock()
        gestor.escena_al_aire.return_value = "Principal"
        gestor.estado_transmision.return_value = {}
        gestor.estado_grabacion.return_value = {}
        gestor.perfil_actual.return_value = ""
        gestor.entradas_audio.return_value = ()
        gestor.microfono_especial.return_value = ""
        gestor._pedir.return_value = {}
        datos = consultas_transmision.leer_estado(gestor, "")
        self.assertEqual(datos.escena, "Principal")
        gestor.ventanas.assert_not_called()
        gestor.descripcion_escena.assert_not_called()


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestEnfocarInicialDeLaPagina(unittest.TestCase):

    def test_enfocar_inicial_no_anuncia_el_estado(self):
        app = app_de_prueba()
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        with mock.patch.object(gui_transmision, "anunciar") as anunciar, \
                mock.patch.object(gui_transmision.ganchos, "cargar_perfiles",
                                  return_value=[]), \
                mock.patch.object(gui_transmision.overlay_servidor,
                                  "esta_encendido", return_value=False):
            pagina = gui_transmision.PaginaTransmision(
                marco, PrincipalFalsa(), mock.Mock(), OperacionesFalsas())
            self.addCleanup(destruir, pagina)
            datos = SimpleNamespace(
                escenas=("Principal",), escena="Principal",
                al_aire="Principal", fuentes=(),
                transmision={"outputActive": False},
                grabacion={"outputActive": False}, perfil="",
                problemas=(), microfono="", silenciado=False)
            pagina.cargar(datos)
            pagina.enfocar_inicial()
        anunciar.assert_not_called()
        self.assertIsNotNone(app)


class TestConfirmarFinalizarSinVentana(unittest.TestCase):

    def _confirmar(self, resultado):
        creados = []

        def fabrica(*args, **kwargs):
            dialogo = mock.Mock()
            dialogo.ShowModal.return_value = resultado
            creados.append((args, dialogo))
            return dialogo

        with mock.patch.object(modulo_confirmar.confirmar, "MessageDialog",
                               fabrica):
            acepta = modulo_confirmar.confirmar_finalizar(mock.sentinel.padre)
        return acepta, creados

    def test_aceptar_devuelve_verdadero_con_los_textos_de_siempre(self):
        acepta, creados = self._confirmar(wx.ID_OK)
        self.assertTrue(acepta)
        args, dialogo = creados[0]
        self.assertEqual(args[0], mock.sentinel.padre)
        self.assertEqual(
            args[1],
            "¿Finalizar el directo? Quienes te están viendo dejarán de verte.")
        self.assertEqual(args[2], "Finalizar directo")
        self.assertTrue(args[3] & wx.OK)
        self.assertTrue(args[3] & wx.CANCEL)
        self.assertTrue(args[3] & wx.CANCEL_DEFAULT)
        self.assertTrue(args[3] & modulo_confirmar.confirmar.PELIGRO)
        dialogo.SetOKCancelLabels.assert_called_once_with(
            "&Finalizar directo", "&Seguir transmitiendo")
        dialogo.Destroy.assert_called_once_with()

    def test_no_devuelve_falso_y_cierra(self):
        acepta, creados = self._confirmar(wx.ID_CANCEL)
        self.assertFalse(acepta)
        creados[0][1].Destroy.assert_called_once_with()


class TestConfirmarTransmisionSinVentana(unittest.TestCase):

    def _confirmar(self, revision, destinos=(), resultado=True):
        with mock.patch.object(modulo_confirmar.confirmar, "preguntar",
                               return_value=resultado) as preguntar, \
                mock.patch.object(modulo_confirmar.sound_player,
                                  "reproducir") as sonar:
            acepta = modulo_confirmar.confirmar_transmision(
                mock.sentinel.padre, revision, destinos)
        return acepta, preguntar, sonar

    def test_sin_destinos_queda_como_hoy(self):
        revision = _revision()
        acepta, preguntar, sonar = self._confirmar(revision)
        self.assertTrue(acepta)
        preguntar.assert_called_once_with(
            mock.sentinel.padre, obs_prevuelo.frase_revision(revision),
            "Antes de transmitir", "&Transmitir", "&Cancelar",
            icono=wx.ICON_INFORMATION, predeterminado_si=True)
        sonar.assert_not_called()

    def test_con_destinos_suena_y_el_mensaje_nombra_los_destinos(self):
        canales = [
            SimpleNamespace(plataforma="YouTube", nombre="Canal"),
            SimpleNamespace(plataforma="Facebook", nombre="Página"),
        ]
        revision = _revision()
        acepta, preguntar, sonar = self._confirmar(revision, canales)
        self.assertTrue(acepta)
        esperado = (
            "Restream también va a transmitir este directo a: "
            "YouTube (Canal), Facebook (Página). Para elegir los destinos, "
            "usa un perfil de Restream en Transmitir a. ¿Quieres transmitir "
            "de todos modos?"
            "\n\n" + obs_prevuelo.frase_revision(revision))
        preguntar.assert_called_once_with(
            mock.sentinel.padre, esperado, "Antes de transmitir",
            "&Transmitir", "&Cancelar", icono=wx.ICON_INFORMATION,
            predeterminado_si=False)
        sonar.assert_called_once_with("destinos_de_mas")

    def test_con_destinos_y_cancelar_devuelve_falso(self):
        canales = [SimpleNamespace(plataforma="YouTube", nombre="Canal")]
        acepta, _preguntar, _sonar = self._confirmar(
            _revision(), canales, resultado=False)
        self.assertFalse(acepta)


class TestPseudoConfirmarTransmision(unittest.TestCase):

    def test_titulo_mensaje_y_botones_pasan_por_gettext(self):
        revision = _revision()
        captado = {}

        def caja(padre, mensaje, titulo, etiqueta_si, etiqueta_no, **kwargs):
            captado["mensaje"] = mensaje
            captado["titulo"] = titulo
            captado["etiqueta_si"] = etiqueta_si
            captado["etiqueta_no"] = etiqueta_no
            return True

        with con_pseudo(), \
                mock.patch.object(modulo_confirmar.confirmar, "preguntar", caja):
            esperada = obs_prevuelo.frase_revision(revision)
            modulo_confirmar.confirmar_transmision(mock.sentinel.padre, revision)
        self.assertEqual(captado["mensaje"], esperada)
        self.assertTrue(captado["mensaje"].startswith("[¡"))
        self.assertTrue(captado["titulo"].startswith("[¡"))
        self.assertTrue(captado["etiqueta_si"].startswith("[¡"))
        self.assertTrue(captado["etiqueta_no"].startswith("[¡"))

    def test_finalizar_pasa_por_gettext(self):
        captado = {}
        creados = []

        def fabrica(padre, mensaje, titulo, estilo):
            captado["mensaje"] = mensaje
            captado["titulo"] = titulo
            dialogo = mock.Mock()
            dialogo.ShowModal.return_value = wx.ID_NO
            creados.append(dialogo)
            return dialogo

        with con_pseudo(), \
                mock.patch.object(modulo_confirmar.confirmar,
                                  "MessageDialog", fabrica):
            modulo_confirmar.confirmar_finalizar(mock.sentinel.padre)
        self.assertTrue(captado["mensaje"].startswith("[¡"))
        self.assertTrue(captado["titulo"].startswith("[¡"))
        for etiqueta in creados[0].SetOKCancelLabels.call_args.args:
            self.assertTrue(etiqueta.startswith("[¡"))


class TestElegirFuente(unittest.TestCase):

    def test_prefiere_la_del_chat_si_esta(self):
        self.assertEqual(
            consultas_transmision.elegir_fuente(
                ("Cámara", NOMBRE_FUENTE), {NOMBRE_FUENTE}),
            NOMBRE_FUENTE)

    def test_sin_la_del_chat_devuelve_la_primera(self):
        self.assertEqual(
            consultas_transmision.elegir_fuente(
                ("Cámara", "Juego"), frozenset()), "Cámara")

    def test_lista_vacia_devuelve_vacio(self):
        self.assertEqual(
            consultas_transmision.elegir_fuente((), frozenset()), "")


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestOperacionesObsEnHilo(unittest.TestCase):

    def test_dos_operaciones_seguidas_dejan_un_solo_aviso(self):
        activos = []

        class CallLaterFalso:
            def __init__(self, ms, funcion, *args):
                self.funcion = funcion
                self.args = args
                self.activo = True
                activos.append(self)

            def Stop(self):
                self.activo = False

            def IsRunning(self):
                return self.activo

        ventana = SimpleNamespace(Bind=mock.Mock())
        with mock.patch.object(
                operaciones_obs.temporizador.wx, "CallLater",
                CallLaterFalso), \
                mock.patch.object(
                    operaciones_obs.diagnostico, "crear_hilo",
                    return_value=mock.Mock()), \
                mock.patch.object(operaciones_obs, "anunciar") as anunciar:
            operaciones = operaciones_obs.OperacionesObs(
                ventana, lambda: None, lambda _mensaje: None, lambda: None)
            operaciones.en_hilo(lambda: None)
            operaciones.en_hilo(lambda: None)
            for reloj in activos:
                if reloj.IsRunning():
                    reloj.funcion(*reloj.args)
            operaciones.cerrar()
        anunciar.assert_called_once()
        self.assertEqual(anunciar.call_args.args[0], "Consultando OBS")


if __name__ == "__main__":
    unittest.main()
