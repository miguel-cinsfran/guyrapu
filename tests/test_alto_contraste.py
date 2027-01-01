# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Todo se lee con el alto contraste de Windows: colores del sistema y geometría.

Abre ventanas reales con `tema.ALTO_CONTRASTE` encendido.
"""

import importlib.util
import json
import queue
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.capture import redaccion, tiktok_sesion
from guyrapu.core import (config, diagnostico, idioma, primera_vez,
                          voces_naturales_fichas)
from guyrapu.downloads import descargas
from guyrapu.mcp import clientes_equipo
from guyrapu.obs import estilos_aviso
from guyrapu.player import reproductor
from guyrapu.ui import (
    acomodo_principal, boton_motivo, confirmar, descargas_acciones,
    descargas_buscador,
    descargas_listas, estilo_cuadro, gui, gui_aplicar_preferencias,
    gui_descargas, gui_preferencias, interaccion_ventana,
    preferencias_ia, preferencias_ia_clave, preferencias_transmision,
    preparar_uso, preparar_ventana, preparar_voz, recientes_inicio, tema,
    usar_voz, voces_ventana)
from guyrapu.voice import motores as motores_voz, reproductor_pcm
from guyrapu.youtube import credenciales
from qa import galeria
from tests.rutas_temporales import redirigir_rutas
from tests.test_nombre_msaa import _accesible
from tests.ventanas_prueba import app_de_prueba, destruir

_RAIZ = Path(__file__).resolve().parent.parent


class _HiloQuieto:
    def __init__(self, *_args, **_kwargs):
        pass

    def start(self):
        pass


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _colores_de_paleta():
    colores = set()
    for valores in (tema._CLARA, tema._OSCURA):
        for valor in valores.values():
            colores.add(tuple(valor) if not isinstance(valor, wx.Colour)
                        else _rgb(valor))
    return colores


def _colores_del_sistema():
    colores = set()
    for nombre in dir(wx):
        if not nombre.startswith("SYS_COLOUR_"):
            continue
        valor = getattr(wx, nombre)
        if isinstance(valor, int):
            try:
                colores.add(_rgb(wx.SystemSettings.GetColour(valor)))
            except Exception:
                pass
    return colores


def _todos(raiz):
    pendientes = [raiz]
    while pendientes:
        actual = pendientes.pop()
        yield actual
        pendientes.extend(reversed(actual.GetChildren()))


def _colores_prohibidos(ventana):
    paleta, sistema = _colores_de_paleta(), _colores_del_sistema()
    fallos = []
    for control in _todos(ventana):
        nombre = (control.GetName() or control.GetLabel()
                  or control.GetClassName())
        for metodo in ("GetBackgroundColour", "GetForegroundColour"):
            color = getattr(control, metodo)()
            rgb = _rgb(color)
            if rgb in paleta and rgb not in sistema:
                fallos.append(f"{nombre} ({control.GetClassName()}) "
                              f"{metodo} {rgb}")
    return fallos


class BaseAltoContraste(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self._config_ini()
        self._parchear(tema, "ALTO_CONTRASTE", True)

    def _parchear(self, objeto, atributo, valor):
        parche = mock.patch.object(objeto, atributo, valor)
        parche.start()
        self.addCleanup(parche.stop)
        return valor

    def _config_ini(self):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8").replace(
            "asistente_camino =", "asistente_camino = paso", 1)
        ruta.write_text(texto, encoding="utf-8")

    def _principal(self):
        self._parchear(recientes_inicio, "entradas_recientes",
                       lambda *_a, **_k: [])
        self._parchear(reproductor, "disponible", lambda: True)
        self._parchear(diagnostico, "crear_hilo", _HiloQuieto)
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True, "mostrar_total_superchats": True,
            "overlay_activo": False, "programados_activo": False,
            "tamanio_fuente_chat": 12,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100,
            esta_pausado=lambda: False)
        frame = gui.VentanaPrincipal(None, configuracion, queue.Queue(),
                                     stats, worker, threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame

    def _reproductor(self):
        self._parchear(reproductor, "disponible", lambda: True)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        configuracion = {"mostrar_botones_reproductor": True,
                         "reproductor_solo_audio": False}
        panel = reproductor.ReproductorPanel(marco, configuracion)
        self.addCleanup(destruir, panel)
        marco.ShowWithoutActivating()
        wx.Yield()
        return panel

    @staticmethod
    def _botones(panel):
        return (panel.btn_play, panel.btn_retro, panel.btn_avanz,
                panel.btn_stop, panel.btn_mute, panel.btn_fs)


class TestSinColoresDeLaPaleta(BaseAltoContraste):

    def _revisar(self, etiqueta, ventana):
        fallos = _colores_prohibidos(ventana)
        self.assertEqual([], fallos, etiqueta + ": " + "; ".join(fallos[:5]))

    def test_p1_preferencias_con_todas_sus_paginas(self):
        self._parchear(motores_voz, "listar_voces", lambda *_a: [])
        self._parchear(reproductor_pcm, "listar_salidas", lambda *_a: [])
        self._parchear(preferencias_ia_clave.claves, "leer",
                       lambda *_a: "")
        self._parchear(preferencias_ia.catalogo, "cargar", lambda *_a: {
            "version": catalogo.VERSION, "fecha": "2026-12-29",
            "proveedores": {}})
        self._parchear(diagnostico, "crear_hilo", _HiloQuieto)
        self._parchear(preferencias_transmision, "_crear_hilo", _HiloQuieto)
        configuracion = {
            "motor": "sapi", "voz": "Ana", "salida_voz": "Altavoces",
            "musica_salida": "Altavoces", "voz_secundaria": "",
            "voz_respaldo": "", "voz_respaldo_secundaria": "",
            "musica_salida_nombre": "Altavoces"}
        dialogo = gui_preferencias.PreferenciasDialog(
            None, configuracion, perezosa=False)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self._revisar("Preferencias", dialogo)

    def test_p1_reproductor(self):
        self._revisar("Reproductor", self._reproductor())

    def test_p1_interaccion_con_sus_paginas(self):
        padre = wx.Frame(None)
        self.addCleanup(destruir, padre)
        padre._config = {}
        padre.mi_programados_activo = mock.Mock()
        padre.programador = mock.Mock()
        ventana = interaccion_ventana.VentanaInteraccion(
            padre, None, perezosa=False)
        self.addCleanup(destruir, ventana)
        ventana.ShowWithoutActivating()
        ventana.Layout()
        wx.Yield()
        self._revisar("Interacción", ventana)

    def test_p1_editar_estilo(self):
        estilo = dict(estilos_aviso.FABRICA[0], clave="mio", nombre="Mío")
        cuadro = estilo_cuadro.DialogoEstilo(None, estilo, ())
        self.addCleanup(destruir, cuadro)
        cuadro.ShowWithoutActivating()
        wx.Yield()
        self._revisar("Editar estilo", cuadro)

    def test_p1_administrar_voces(self):
        self._parchear(voces_ventana.paquetes_instalacion, "instalados",
                       lambda *_a, **_k: [])
        self._parchear(voces_naturales_fichas, "fichas",
                       lambda *_a, **_k: [])
        self._parchear(voces_naturales_fichas, "instaladas",
                       lambda *_a, **_k: [])
        self._parchear(voces_ventana.red, "pedir_texto",
                       lambda *_a, **_k: json.dumps(
                           {"formato": 1, "paquetes": []}))
        self._parchear(diagnostico, "crear_hilo", _HiloQuieto)
        self._parchear(voces_ventana.wx, "CallAfter",
                       lambda funcion, *args: funcion(*args))
        self._parchear(voces_ventana.voces_disponibles, "idioma_actual",
                       lambda: "es")
        self._parchear(voces_ventana.confirmar, "avisar", mock.Mock())
        self._parchear(voces_ventana._snd, "reproducir", mock.Mock())
        self._parchear(voces_ventana, "anunciar", mock.Mock())
        self._parchear(usar_voz, "anunciar", mock.Mock())
        ventana = voces_ventana.VentanaVoces(
            None, al_usar=lambda *_a, **_k: "")
        self.addCleanup(destruir, ventana)
        ventana.ShowWithoutActivating()
        wx.Yield()
        self._revisar("Administrar voces", ventana)

    def test_p1_descargas(self):
        self._parchear(descargas_listas.historial_descargas, "cargar",
                       lambda *_a, **_k: [])
        self._parchear(descargas_listas.historial_descargas, "guardar",
                       mock.Mock())
        self._parchear(descargas_acciones.historial_descargas, "guardar",
                       mock.Mock())
        self._parchear(descargas_buscador.busquedas_recientes, "cargar",
                       lambda *_a, **_k: [])
        self._parchear(descargas_buscador.busquedas_recientes, "guardar",
                       mock.Mock())
        dialogo = gui_descargas.GestorDescargasDialog(None)
        self.addCleanup(destruir, dialogo)
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        dialogo.ShowWithoutActivating()
        wx.Yield()
        self._revisar("Descargas", dialogo)

    def test_p1_asistente_en_dos_pasos(self):
        self._parchear(preparar_ventana, "anunciar", mock.Mock())
        self._parchear(gui_aplicar_preferencias, "aplicar_cambios",
                       lambda *_a, **_k: None)
        self._parchear(preparar_voz, "idioma_actual", lambda *_a, **_k: "es")
        self._parchear(motores_voz, "listar_voces", lambda *_a, **_k: [])
        self._parchear(preparar_uso.obs_lanzador, "ruta_obs",
                       lambda *_a, **_k: "")
        self._parchear(credenciales, "hay_sesion", lambda *_a, **_k: False)
        self._parchear(tiktok_sesion, "hay_sesion",
                       lambda *_a, **_k: False)
        self._parchear(tiktok_sesion, "usuario", lambda *_a, **_k: "")
        self._parchear(clientes_equipo, "presentes", lambda *_a, **_k: [])
        self._parchear(confirmar, "preguntar", lambda *_a, **_k: False)
        frame = SimpleNamespace(_config=config.cargar_configuracion(),
                                txt_url=mock.Mock(), _accel=lambda _a: "")
        ventana = preparar_ventana.VentanaPreparar(None, frame)
        self.addCleanup(destruir, ventana)
        ventana.Show()
        wx.Yield()
        self._revisar("Asistente paso 1", ventana)
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                 ventana.btn_siguiente.GetId())
        evento.SetEventObject(ventana.btn_siguiente)
        ventana.btn_siguiente.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self._revisar("Asistente paso 2", ventana)


class TestGeometriaAltoContraste(BaseAltoContraste):

    def test_p3_cada_boton_del_reproductor_muestra_su_texto_entero(self):
        panel = self._reproductor()
        panel.SetSize(panel.FromDIP(
            wx.Size(acomodo_principal.ANCHO_ESTRECHO, 700)))
        panel.Layout()
        wx.Yield()
        botones = self._botones(panel)
        anchos = {boton.GetSize().width for boton in botones}
        self.assertEqual(1, len(anchos))
        columnas = {boton.GetPosition().x for boton in botones}
        self.assertEqual(1, len(columnas))
        for boton in botones:
            self.assertGreaterEqual(
                boton.GetSize().width, boton.GetBestSize().width,
                boton.GetLabel())
        self.assertEqual(list(botones),
                         [hijo for hijo in panel.GetChildren()
                          if hijo in botones])
        video = panel.btn_toggle_video
        alternar = panel.btn_toggle_botones
        self.assertEqual(video.GetPosition().x, alternar.GetPosition().x)
        self.assertLessEqual(
            video.GetPosition().y + video.GetSize().height,
            alternar.GetPosition().y)

    def test_p4_columna_entra_en_ventana_de_728(self):
        frame = self._principal()
        frame.SetSize((gui.ANCHO_DEFECTO, 728))
        wx.Yield()
        riel = frame._riel
        botones = [boton for boton in riel.botones if boton.IsShown()]
        alto = botones[0].GetSize().height
        self.assertGreaterEqual(alto, frame.FromDIP(36))
        self.assertEqual(riel.guy.GetSize().height, alto)
        for boton in botones:
            self.assertGreaterEqual(boton.GetSize().height, frame.FromDIP(36),
                                    boton.GetLabel())
            self.assertLessEqual(
                boton.GetPosition().y + boton.GetSize().height,
                riel.panel_secciones.GetClientSize().height, boton.GetLabel())
        self.assertGreaterEqual(riel.botones[-2].GetSize().height,
                                frame.FromDIP(36))
        self.assertLessEqual(
            riel.contenedor.GetSizer().CalcMin().height,
            riel.contenedor.GetClientSize().height + 1)

    def test_p7_sin_alto_contraste_no_cambia_la_geometria(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            panel = self._reproductor()
            panel.SetSize((280, 600))
            panel.Layout()
            wx.Yield()
            botones = self._botones(panel)
            lado = panel.FromDIP(40)
            for boton in botones:
                self.assertEqual(boton.GetMinSize(), (lado, lado))
            self.assertEqual(1, len({b.GetPosition().y for b in botones}))
            self.assertEqual(panel.btn_toggle_video.GetPosition().y,
                             panel.btn_toggle_botones.GetPosition().y)


class TestBotonConMotivoAltoContraste(BaseAltoContraste):

    def test_p5_mide_lo_que_su_accion_y_da_el_nombre_entero(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        base = "&Recargar comentarios"
        motivo = ("falta la clave de API para leer comentarios. Escríbela "
                  "en Preferencias, categoría YouTube")
        solo = wx.Button(panel, label=base, name="Solo")
        con_motivo = wx.Button(panel, label=base, name="ConMotivo")
        completo = redaccion.etiqueta_con_motivo(base, motivo)
        completo_plano = wx.Button(panel, label=completo, name="Completo")
        self.addCleanup(destruir, solo)
        self.addCleanup(destruir, con_motivo)
        self.addCleanup(destruir, completo_plano)
        boton_motivo.poner(solo, base, "")
        boton_motivo.poner(con_motivo, base, motivo)
        marco.ShowWithoutActivating()
        wx.Yield()
        self.assertEqual(con_motivo.GetLabel(), base)
        self.assertEqual(con_motivo.GetToolTipText(), motivo)
        self.assertTrue(con_motivo.IsEnabled())
        self.assertEqual(con_motivo.GetMinSize().width,
                         solo.GetMinSize().width)
        self.assertGreaterEqual(con_motivo.GetMinSize().width,
                                con_motivo.GetTextExtent(base).width)
        accesible = _accesible(con_motivo.GetHandle())
        sin_marca = wx.Control.RemoveMnemonics(completo)
        self.assertEqual(accesible.accName(0), sin_marca)
        self.assertEqual(
            accesible.accName(0),
            _accesible(completo_plano.GetHandle()).accName(0))
        self.assertEqual(accesible.accRole(0),
                         _accesible(solo.GetHandle()).accRole(0))
        boton_motivo.poner(con_motivo, base, "")
        wx.Yield()
        self.assertEqual(con_motivo.GetLabel(), base)
        self.assertEqual(con_motivo.GetToolTipText(), "")
        self.assertEqual(con_motivo.GetName(),
                         wx.Control.RemoveMnemonics(base))
        self.assertEqual(_accesible(con_motivo.GetHandle()).accName(0),
                         wx.Control.RemoveMnemonics(base))


class _ApiFalsa:
    def __init__(self, flags, esquema):
        self.estado = (flags, esquema)
        self.llamadas = []

    def SystemParametersInfoW(self, accion, _tamano, puntero, _extra):
        datos = puntero._obj
        self.llamadas.append((accion, datos.dwFlags,
                              datos.lpszDefaultScheme))
        if accion == 0x42:
            datos.dwFlags, datos.lpszDefaultScheme = self.estado
        return 1


class TestGaleriaConContraste(unittest.TestCase):

    def _modulo(self):
        ruta = _RAIZ / "qa" / "galeria_contraste.py"
        spec = importlib.util.spec_from_file_location(
            "galeria_contraste_prueba", ruta)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        return modulo

    def test_p6_enciende_corre_y_apaga_aunque_falle(self):
        modulo = self._modulo()
        antes = (0x2, "EsquemaQueHabía")
        for falla in (None, RuntimeError("falló la galería")):
            with self.subTest(falla=bool(falla)):
                api = _ApiFalsa(*antes)
                with mock.patch.object(modulo, "_api", return_value=api), \
                        mock.patch("time.sleep"), \
                        mock.patch.object(galeria, "main") as main:
                    if falla:
                        main.side_effect = falla
                        with self.assertRaises(type(falla)):
                            modulo.main(["--solo", "musica"])
                    else:
                        main.return_value = 3
                        self.assertEqual(
                            modulo.main(["--solo", "musica"]), 3)
                    main.assert_called_once_with(["--solo", "musica"])
                self.assertEqual([llamada[0] for llamada in api.llamadas],
                                 [0x42, 0x43, 0x43])
                self.assertEqual(api.llamadas[1][1], antes[0] | 1)
                self.assertEqual(api.llamadas[1][2], "High Contrast Black")
                self.assertEqual(api.llamadas[2][1], antes[0] & ~1)
                self.assertEqual(api.llamadas[2][2], antes[1])
