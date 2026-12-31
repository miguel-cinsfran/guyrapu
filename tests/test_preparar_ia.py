# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso Aplicación de IA del Asistente de configuración inicial.

Abre ventanas. Las aplicaciones del equipo son dobles: ninguna prueba lee ni
escribe su configuración real.
"""

from __future__ import annotations

import configparser
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import config, diagnostico, primera_vez
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import (gui_aplicar_preferencias, gui_mcp,
                        preferencias_mcp_conexion, preparar_uso,
                        preparar_ventana, preparar_voz)
from guyrapu.voice import motores
from tests.letras_acceso import letras_de_contenedor
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

VOCES = [
    "Voz inglesa, English (United States)",
    "Voz española, español (España)",
]

NOMBRE_CASILLA = "Permitir que una aplicación de IA use Guyrapu"
ANUNCIO_IA = (
    "Paso 7 de 8. Conecta una aplicación de IA. Si le das permiso, puede "
    "manejar Guyrapu cuando se lo pidas. No hace falta para describir "
    "imágenes.")
AVISO_SIGUIENTE = (
    "Se marcó el permiso para usar Guyrapu. Elige Siguiente para aplicarlo.")


class _HiloFalso:
    """Hilo que anota que arrancó y corre cuando la prueba lo pide."""

    def __init__(self, target, nombre, **kwargs):
        self.target = target
        self.nombre = nombre
        self.iniciado = False

    def start(self):
        self.iniciado = True


def _resultado(codigo, ok=True, texto=""):
    return clientes_equipo.Resultado(ok, texto, codigo)


class TestPrepararIA(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self._preparar_config()
        self.frame = SimpleNamespace(
            _config=None, txt_url=mock.Mock(),
            _actualizar_vigilante_obs=mock.Mock())
        self._cargar()
        self._presentes = []
        self._agregadas = set()
        self._agregar_ok = True
        self._presentes_llamadas = 0
        self._parches = []
        self._parchear(clientes_equipo, "presentes",
                       side_effect=self._leer_presentes)
        self._parchear(clientes_equipo, "estado",
                       side_effect=self._leer_estado)
        self._parchear(clientes_equipo, "agregar", side_effect=self._agregar)
        self._parchear(clientes_equipo, "quitar", side_effect=self._quitar)
        self.anunciar = self._parchear(preparar_ventana, "anunciar")
        self._parchear(preparar_voz, "idioma_actual", return_value="es")
        self._parchear(motores, "listar_voces", return_value=list(VOCES))
        self._parchear(preparar_uso.obs_lanzador, "ruta_obs",
                       return_value="")
        for nombre in (
                "_aplicar_ajustes_de_voz", "_aplicar_camara_atajos",
                "_aplicar_diseno_chat", "_aplicar_escena_atajos",
                "_aplicar_guy", "_aplicar_interfaz_y_vista",
                "_aplicar_musica", "_aplicar_recientes",
                "_aplicar_reproductor", "_aplicar_voz"):
            self._parchear(gui_aplicar_preferencias, nombre)
        self._parchear(gui_aplicar_preferencias, "_reconstruir_atajos_y_menu",
                       return_value=[])
        self._parchear(gui_aplicar_preferencias.encuadre_camara,
                       "aplicar_preferencia")
        self.encender = self._parchear(
            gui_mcp, "encender",
            side_effect=lambda frame: setattr(frame, "_mcp", ("falso", "k")))
        self.apagar = self._parchear(
            gui_mcp, "apagar",
            side_effect=lambda frame: setattr(frame, "_mcp", None))
        self.anunciar_conexion = self._parchear(
            preferencias_mcp_conexion, "anunciar_con_sonido")
        self._parchear(preferencias_mcp_conexion._snd, "reproducir")
        self._parchear(preferencias_mcp_conexion, "copiar_al_portapapeles")
        self.hilos = []
        self.inmediato = True

        def crear_hilo(target, nombre, **kwargs):
            hilo = _HiloFalso(target, nombre, **kwargs)
            self.hilos.append(hilo)
            if self.inmediato:
                hilo.start()
                hilo.target()
            return hilo

        self._parchear(diagnostico, "crear_hilo", side_effect=crear_hilo)
        self._parchear(
            wx, "CallAfter",
            side_effect=lambda funcion, *args, **kwargs:
            funcion(*args, **kwargs))

    def _parchear(self, objeto, nombre, **kwargs):
        parche = mock.patch.object(objeto, nombre, **kwargs)
        reemplazo = parche.start()
        self.addCleanup(parche.stop)
        return reemplazo

    def _preparar_config(self, activo=False, paso=""):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8").replace(
            "asistente_camino =", "asistente_camino = paso", 1)
        if activo:
            texto = texto.replace(
                "[mcp]\nactivo = false", "[mcp]\nactivo = true", 1)
        if paso:
            texto = texto.replace(
                "asistente_paso =", f"asistente_paso = {paso}", 1)
        ruta.write_text(texto, encoding="utf-8")

    def _cargar(self):
        self.frame._config = config.cargar_configuracion()

    def _leer_presentes(self):
        self._presentes_llamadas += 1
        return list(self._presentes)

    def _leer_estado(self, identificador):
        codigo = (clientes_equipo.CON_ESTA_ORDEN
                  if identificador in self._agregadas
                  else clientes_equipo.SIN_AGREGAR)
        return _resultado(codigo)

    def _agregar(self, identificador):
        if not self._agregar_ok:
            return _resultado(
                clientes_equipo.ERROR, False,
                "No se pudo cambiar la configuración de Claude Code. Usa "
                "Copiar configuración y pégala a mano.")
        self._agregadas.add(identificador)
        return _resultado(clientes_equipo.AGREGADO, True,
                          "Guyrapu se agregó a Claude Code.")

    def _quitar(self, identificador):
        self._agregadas.discard(identificador)
        return _resultado(clientes_equipo.QUITADO, True,
                          "Guyrapu se eliminó de Claude Code.")

    def _ventana(self):
        ventana = preparar_ventana.VentanaPreparar(None, self.frame)
        self.addCleanup(destruir, ventana)
        ventana.Show()
        wx.Yield()
        return ventana

    def _ini(self):
        parser = configparser.ConfigParser(interpolation=None,
                                           default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser

    @staticmethod
    def _click(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _mostrar(self, ventana, paso_id):
        indice = ventana._indice_de(paso_id)
        self.assertGreaterEqual(indice, 0)
        ventana._mostrar_paso(indice)
        wx.Yield()
        return ventana.pasos[indice]

    @staticmethod
    def _casilla(paso):
        return next(hijo for hijo in paso.panel.GetChildren()
                    if isinstance(hijo, wx.CheckBox))

    @staticmethod
    def _hijo_por_nombre(paso, nombre):
        return next(hijo for hijo in paso.panel.GetChildren()
                    if hijo.GetName() == nombre)

    def _click_accion(self, paso):
        self._click(self._hijo_por_nombre(paso, "Agregar Guyrapu"))

    def test_p1_con_aplicaciones_aparece_entre_lectura_y_resumen(self):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura",
                          "descripciones", "aspecto", "ia", "final"])
        self.assertEqual(self._presentes_llamadas, 1)
        ventana._recalcular()
        ventana._recalcular()
        self.assertEqual(self._presentes_llamadas, 1)

    def test_p1_sin_aplicaciones_no_aparece_ni_cuenta(self):
        self._presentes = []
        ventana = self._ventana()
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura",
                          "descripciones", "aspecto", "final"])
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 7, Uso. Asistente de configuración inicial")
        self._mostrar(ventana, "final")
        self.assertNotIn("Permitir que una aplicación de IA",
                         ventana.pasos[-1].txt_resumen.GetValue())

    def test_p2_pieza_conexion_controles_letras_y_orden_de_tab(self):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        for _ in range(6):
            self._click(ventana.btn_siguiente)
        paso = ventana.pasos[ventana._indice]
        self.assertEqual(paso.id, "ia")
        self.assertEqual(paso.nombre, "Aplicación de IA")
        self.assertEqual(paso.titulo, "Conecta una aplicación de IA")
        self.assertEqual(
            paso.frase,
            "Si le das permiso, puede manejar Guyrapu cuando se lo pidas. "
            "No hace falta para describir imágenes.")
        casilla = self._casilla(paso)
        self.assertEqual(casilla.GetName(), NOMBRE_CASILLA)
        self.assertEqual(casilla.GetLabel(),
                         "&Permitir que una aplicación de IA use Guyrapu")
        self.assertFalse(casilla.GetValue())
        self.assertIs(paso.primer_control(), casilla)
        self.assertEqual(wx.Window.FindFocus(), casilla)
        self.assertEqual(self.anunciar.call_args.args[0], ANUNCIO_IA)
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 7 de 8, Aplicación de IA. Asistente de configuración "
            "inicial")
        self.assertEqual(
            casilla.GetFont().GetFaceName(),
            ventana.pasos[0].rad_uso.GetFont().GetFaceName())
        enfocables = [hijo.GetName() for hijo in paso.panel.GetChildren()
                      if hijo.AcceptsFocus()]
        self.assertEqual(enfocables, [
            NOMBRE_CASILLA,
            "Aplicación de IA, Guyrapu no está agregado",
            "Agregar Guyrapu",
            "Copiar configuración",
        ])
        pie = [ventana.btn_atras.GetName(), ventana.btn_siguiente.GetName(),
               ventana.btn_omitir.GetName()]
        self.assertEqual(pie, ["Atrás", "Siguiente", "Omitir"])
        panel_completo = SimpleNamespace(GetChildren=lambda: [
            paso.panel, ventana.btn_atras, ventana.btn_siguiente,
            ventana.btn_omitir])
        letras = letras_de_contenedor(panel_completo)
        self.assertEqual(
            {letra: rotulos for letra, rotulos in letras.items()
             if len(rotulos) > 1}, {})
        eleccion = next(
            hijo for hijo in paso.panel.GetChildren()
            if isinstance(hijo, wx.Choice))
        self.assertEqual(
            [eleccion.GetString(i) for i in range(eleccion.GetCount())],
            ["Claude Code", "Codex", "opencode", "Claude Desktop", "Cursor",
             "Otra aplicación"])
        estado = next(
            hijo for hijo in paso.panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "Guyrapu no está agregado.")
        self.assertTrue(estado)

    def test_p3_siguiente_guarda_el_permiso_y_lo_activa_en_el_momento(self):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        paso = self._mostrar(ventana, "ia")
        casilla = self._casilla(paso)
        self.assertFalse(casilla.GetValue())
        casilla.SetValue(True)
        self._click(ventana.btn_siguiente)
        self.assertEqual(self._ini().get("mcp", "activo"), "true")
        self.assertIs(self.frame._config["mcp_activo"], True)
        self.encender.assert_called_once_with(self.frame)
        self.assertEqual(ventana.pasos[ventana._indice].id, "final")

    def test_p3_siguiente_al_desmarcar_guarda_y_apaga_en_el_momento(self):
        self._preparar_config(activo=True)
        self._cargar()
        self._presentes = ["claude_code"]
        self.frame._mcp = ("falso", "k")
        ventana = self._ventana()
        paso = self._mostrar(ventana, "ia")
        casilla = self._casilla(paso)
        self.assertTrue(casilla.GetValue())
        casilla.SetValue(False)
        self._click(ventana.btn_siguiente)
        self.assertEqual(self._ini().get("mcp", "activo"), "false")
        self.apagar.assert_called_once_with(self.frame)

    def test_p4_agregar_marca_la_casilla_y_avisa_elegir_siguiente(self):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        paso = self._mostrar(ventana, "ia")
        casilla = self._casilla(paso)
        self.assertFalse(casilla.GetValue())
        self._click_accion(paso)
        self.assertTrue(casilla.GetValue())
        self.assertEqual(
            self.anunciar_conexion.call_args.args,
            ("Guyrapu se agregó a Claude Code. " + AVISO_SIGUIENTE,
             "listo"))
        self.assertEqual(self._ini().get("mcp", "activo"), "false")
        estado = self._hijo_por_nombre(paso, "EstadoAplicacionIA")
        self.assertEqual(estado.GetLabel(), "Guyrapu está agregado.")
        self.assertEqual(
            self._hijo_por_nombre(paso, "Eliminar Guyrapu").GetLabel(),
            "Eliminar G&uyrapu")

    def test_p5_resumen_dice_el_permiso_solo_si_corresponde(self):
        casos = (
            (["claude_code"], False, "No", True),
            (["claude_code"], True, "Sí", True),
            ([], False, None, False),
        )
        for presentes, activo, valor, corresponde in casos:
            with self.subTest(presentes=presentes, activo=activo):
                self._preparar_config(activo=activo)
                self._cargar()
                self._presentes = presentes
                ventana = self._ventana()
                final = self._mostrar(ventana, "final")
                lineas = final.txt_resumen.GetValue().splitlines()
                lineas_ia = [linea for linea in lineas
                             if linea.startswith("Permitir que una "
                                                 "aplicación de IA")]
                if corresponde:
                    self.assertEqual(
                        lineas_ia,
                        [f"Permitir que una aplicación de IA use Guyrapu: "
                         f"{valor}"])
                    self.assertLess(
                        lineas.index(
                            "Guy suena por su cuenta de vez en cuando: Sí"),
                        lineas.index(lineas_ia[0]))
                    self.assertIn(
                        "Se cambia en Preferencias, Voces, Lectura, Guy y "
                        "Aplicaciones de IA.", lineas)
                else:
                    self.assertEqual(lineas_ia, [])
                    self.assertIn(
                        "Se cambia en Preferencias, Voces, Lectura y Guy.",
                        lineas)
                destruir(ventana)

    def test_p6_omitir_no_cambia_el_permiso(self):
        for activo, marca in ((False, True), (True, False)):
            with self.subTest(activo=activo):
                self._preparar_config(activo=activo)
                self._cargar()
                self._presentes = ["claude_code"]
                ventana = self._ventana()
                paso = self._mostrar(ventana, "ia")
                self._casilla(paso).SetValue(marca)
                self._click(ventana.btn_omitir)
                self.assertEqual(
                    self._ini().get("mcp", "activo"),
                    "true" if activo else "false")
                self.assertEqual(ventana.pasos[ventana._indice].id, "final")
                destruir(ventana)

    def test_p7_agregar_escribe_al_momento_y_omitir_no_lo_deshace(self):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        paso = self._mostrar(ventana, "ia")
        self._click_accion(paso)
        self._click(ventana.btn_omitir)
        self.assertEqual(self._ini().get("mcp", "activo"), "false")
        self.assertEqual(self._agregadas, {"claude_code"})
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "ia")
        paso = ventana.pasos[ventana._indice]
        estado = self._hijo_por_nombre(paso, "EstadoAplicacionIA")
        self.assertEqual(estado.GetLabel(), "Guyrapu está agregado.")
        self.assertEqual(
            self._hijo_por_nombre(paso, "Eliminar Guyrapu").GetName(),
            "Eliminar Guyrapu")


if __name__ == "__main__":
    unittest.main()
