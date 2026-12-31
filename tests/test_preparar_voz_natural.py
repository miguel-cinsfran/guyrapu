# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Oferta de la voz natural en el paso Voz, con ventanas reales."""

from __future__ import annotations

import configparser
import contextlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import (config, naturales_registro, naturales_windows,
                          paquetes_instalacion, primera_vez,
                          voces_naturales_fichas)
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import (gui_aplicar_preferencias, preparar_uso,
                        preparar_ventana, preparar_voz, preparar_voz_natural)
from guyrapu.voice import motores
from guyrapu.youtube import credenciales
from tests.letras_acceso import ingles
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

MEGA = 1024 * 1024
SHA = "a" * 64
MENSAJE = "El procesador de este equipo no admite las voces de Phonon."
SUGERENCIA = "Te conviene una voz natural de Windows. También hay voces de Piper."


def _voz(nombre, idioma_voz="es-ES"):
    return {"nombre": nombre, "idioma": idioma_voz, "genero": None}


def _paquete(identificador, proveedor, nombre, idioma_paquete, voces,
             bytes_=78 * MEGA, uso=None):
    ficha = {
        "id": identificador, "tipo": "voz", "proveedor": proveedor,
        "nombre": nombre, "idioma": idioma_paquete, "version": 1,
        "guyrapu_minima": "0.0.1", "licencia": "CC BY-NC 4.0",
        "licencia_url": "https://ejemplo.test/licencia",
        "origen": "prueba", "voces": voces,
        "archivos": [{"url": "https://ejemplo.test/voz.bin",
                      "bytes": bytes_, "sha256": SHA, "ruta": "voz.bin"}],
    }
    if uso:
        ficha["uso"] = uso
    return ficha


def _phonon(idioma_paquete="es-ES", nombre="Phonon español",
            identificador="phonon-es"):
    return _paquete(identificador, "phonon", nombre, idioma_paquete,
                    [_voz("Noa"), _voz("Marc")], uso="no_comercial")


def _catalogo(*paquetes):
    return json.dumps({"formato": 1, "paquetes": list(paquetes)})


def _ficha_natural(nombre="Dalia"):
    return next(ficha for ficha in voces_naturales_fichas.fichas()
                if ficha["nombre"] == nombre)


class EsperaFalsa:
    instancias = []

    def __init__(self, padre, titulo, texto, parada=None, al_usar=None):
        self.padre = padre
        self.titulo = titulo
        self.texto = texto
        self.parada = parada
        self.al_usar = al_usar
        self.estados = []
        self.final = None
        self.error = None
        self.modal = None
        EsperaFalsa.instancias.append(self)

    def correr(self, trabajo, nombre):
        trabajo()

    def estado(self, texto):
        self.estados.append(texto)

    def terminar(self, texto, error=False, listo=None):
        self.final = texto
        self.error = error

    def EndModal(self, codigo):
        self.modal = codigo


def _enfocables(ventana):
    orden = []
    for hijo in ventana.GetChildren():
        if isinstance(hijo, (wx.Panel, wx.ScrolledWindow)):
            orden.extend(_enfocables(hijo))
        elif hijo.AcceptsFocusFromKeyboard():
            orden.append(hijo)
    return orden


class BaseVozNatural(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        EsperaFalsa.instancias = []
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        self.codigo_idioma = "es"
        self.motivos = {"phonon": ""}
        self.voces = {
            "sapi": ["Voz vieja, español (España)",
                     "Otra voz, español (España)"],
            "phonon": ["Noa, español (España)", "Marc, español (España)"],
        }
        self.instalados = []
        self.sonidos = []
        self.confirmar = mock.Mock(return_value=True)
        self.instalar_paquete = mock.Mock(return_value=(
            paquetes_instalacion.ResultadoInstalacion(True, "paquete instalado")))
        self.instalar_natural = mock.Mock(return_value=(
            naturales_windows.Resultado(
                True, "Las voces naturales se instalaron y su configuración "
                "quedó lista.", naturales_windows.INSTALADO)))
        self.prueba = mock.Mock()
        self.anunciar = mock.Mock()
        self.falta = mock.Mock()
        self._parches = [
            mock.patch.object(preparar_ventana, "anunciar", self.anunciar),
            mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"),
            mock.patch.object(preparar_voz, "idioma_actual",
                              side_effect=lambda: self.codigo_idioma),
            mock.patch.object(preparar_voz_natural, "idioma_actual",
                              side_effect=lambda: self.codigo_idioma),
            mock.patch.object(motores, "listar_voces",
                              side_effect=lambda motor, *_a: list(
                                  self.voces.get(motor, []))),
            mock.patch.object(motores, "motivo_no_disponible",
                              side_effect=lambda motor: self.motivos.get(
                                  motor, "")),
            mock.patch.object(preparar_voz_natural, "VentanaEspera",
                              EsperaFalsa),
            mock.patch.object(preparar_voz_natural.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(paquetes_instalacion, "instalados",
                              side_effect=lambda _tipo: list(self.instalados)),
            mock.patch.object(voces_naturales_fichas, "instaladas",
                              return_value=[]),
            mock.patch.object(paquetes_instalacion, "instalar",
                              self.instalar_paquete),
            mock.patch.object(naturales_windows, "instalar",
                              self.instalar_natural),
            mock.patch.object(naturales_registro, "adaptador_registrado",
                              return_value="C:/Guyrapu/adaptador.dll"),
            mock.patch.object(preparar_voz_natural.confirmar, "preguntar",
                              self.confirmar),
            mock.patch.object(preparar_voz_natural.confirmar, "avisar",
                              mock.Mock()),
            mock.patch.object(preparar_voz_natural._snd, "reproducir",
                              side_effect=self.sonidos.append),
            mock.patch.object(preparar_voz, "PruebaVoz",
                              return_value=self.prueba),
            mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                              return_value=""),
            mock.patch.object(credenciales, "hay_sesion", return_value=False),
            mock.patch.object(tiktok_sesion, "hay_sesion", return_value=False),
            mock.patch.object(tiktok_sesion, "usuario", return_value=""),
            mock.patch.object(clientes_equipo, "presentes", return_value=[]),
        ]
        for parche_activo in self._parches:
            parche_activo.start()
        self.addCleanup(self._cerrar_parches)
        self.frame = SimpleNamespace(_config=None, txt_url=mock.Mock())
        self._cargar()

    def _cerrar_parches(self):
        for parche_activo in reversed(self._parches):
            parche_activo.stop()

    def _cargar(self):
        self.frame._config = config.cargar_configuracion()

    def _ini(self):
        parser = configparser.ConfigParser(interpolation=None,
                                           default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser

    def _ventana(self):
        ventana = preparar_ventana.VentanaPreparar(None, self.frame)
        self.addCleanup(destruir, ventana)
        ventana.Show()
        wx.Yield()
        return ventana

    def _abrir_voz(self):
        ventana = self._ventana()
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        return ventana, ventana.pasos[2]

    @staticmethod
    def _click(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _catalogo_ok(self, *paquetes):
        self._parches.append(mock.patch.object(
            preparar_voz_natural.red, "pedir_texto",
            return_value=_catalogo(*paquetes)))
        self._parches[-1].start()

    def _paso_directo(self, motor):
        contexto = SimpleNamespace(frame=SimpleNamespace(_config={
            "motor": motor, "voz": "", "velocidad_voz": 50,
            "volumen": 100, "tono": 50}))
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        paso = preparar_voz.PasoVoz(contexto)
        panel = paso.construir(marco)
        self.addCleanup(destruir, panel)
        return paso


class TestOferta(BaseVozNatural):

    def test_p1_texto_boton_nombre_accesible_y_orden_de_tab(self):
        ventana, paso = self._abrir_voz()
        oferta = paso._oferta
        self.assertEqual(
            oferta._texto,
            "Una voz natural se entiende mejor que las que trae Windows. "
            "La recomendada para este equipo es Phonon español.")
        self.assertEqual(oferta.boton.GetLabel(), "&Instalar voz natural")
        self.assertEqual(
            oferta.boton.GetName(),
            "Instalar voz natural, una voz natural se entiende mejor que "
            "las que trae Windows. La recomendada para este equipo es "
            "Phonon español")
        self.assertEqual(paso.cho_voz.GetName(), "Voz")
        self.assertEqual(paso.sp_velocidad.GetName(), "Velocidad")
        self.assertEqual(paso.btn_escuchar.GetName(), "Escuchar")
        self.assertIsNot(ventana.GetDefaultItem(), oferta.boton)
        orden = _enfocables(ventana)
        esperados = (paso.cho_voz, paso.sp_velocidad, paso.btn_escuchar,
                     oferta.boton, ventana.btn_atras, ventana.btn_siguiente,
                     ventana.btn_omitir)
        indices = [orden.index(control) for control in esperados]
        self.assertEqual(indices, sorted(indices))

    def test_p1_sin_voces_administrar_va_despues_del_boton_nuevo(self):
        self.voces["sapi"] = []
        ventana, paso = self._abrir_voz()
        oferta = paso._oferta
        self.assertIsNone(paso.cho_voz)
        self.assertIsNotNone(oferta.boton)
        orden = _enfocables(ventana)
        esperados = (oferta.boton, paso.btn_admin, ventana.btn_atras,
                     ventana.btn_siguiente, ventana.btn_omitir)
        indices = [orden.index(control) for control in esperados]
        self.assertEqual(indices, sorted(indices))

    def test_p1_sin_avx2_ofrece_la_natural_de_windows(self):
        self.motivos["phonon"] = MENSAJE
        _ventana, paso = self._abrir_voz()
        self.assertEqual(
            paso._oferta._texto,
            "Una voz natural se entiende mejor que las que trae Windows. "
            "La recomendada para este equipo es Dalia, natural de Windows.")
        self.assertEqual(paso._oferta.boton.GetLabel(), "&Instalar voz natural")

    def test_p1_en_ingles_texto_boton_y_nombre_accesible(self):
        with ingles():
            self.codigo_idioma = "en"
            _ventana, paso = self._abrir_voz()
            oferta = paso._oferta
            self.assertEqual(
                oferta._texto,
                "A natural voice is easier to understand than the ones built "
                "into Windows. The one recommended for this PC is "
                "Phonon English.")
            self.assertEqual(oferta.boton.GetLabel(), "&Install natural voice")
            self.assertEqual(
                oferta.boton.GetName(),
                "Install natural voice, a natural voice is easier to "
                "understand than the ones built into Windows. The one "
                "recommended for this PC is Phonon English")

    def test_p5_oculta_el_boton_si_no_hay_voz_o_ya_se_usa(self):
        self.codigo_idioma = "fr"
        self.assertIsNone(self._paso_directo("sapi")._oferta.boton)
        self.codigo_idioma = "es"
        self.instalados = [_phonon()]
        self.assertIsNone(self._paso_directo("phonon")._oferta.boton)
        self.motivos["phonon"] = MENSAJE
        self.instalados = [_ficha_natural("Dalia")]
        self.assertIsNone(self._paso_directo("sapi")._oferta.boton)

    def test_p5_boton_usar_cuando_ya_esta_instalada_y_el_motor_es_otro(self):
        self.instalados = [_phonon()]
        ventana, paso = self._abrir_voz()
        oferta = paso._oferta
        self.assertEqual(oferta.boton.GetLabel(), "&Usar voz natural")
        self._click(oferta.boton)
        self.assertFalse(oferta.panel.IsShown())
        self.assertEqual(paso._motor, "phonon")
        self.assertEqual(paso.cho_voz.GetStringSelection(),
                         "Noa, español (España)")
        self.assertIs(wx.Window.FindFocus(), paso.cho_voz)
        self.confirmar.assert_not_called()
        self.instalar_paquete.assert_not_called()
        self.assertIn("listo", self.sonidos)
        self.assertEqual(self._ini().get("voz", "motor"), "sapi")

    def test_paso_entra_en_su_alto_sin_barra_de_desplazamiento(self):
        ventana, paso = self._abrir_voz()
        wx.Yield()
        rect = rect_visible(paso._oferta.boton)
        self.assertLessEqual(rect.GetBottom(),
                             paso.panel.GetClientSize().height)
        self.assertEqual(ventana.GetClientSize(), wx.Size(760, 520))


class TestInstalarPhonon(BaseVozNatural):

    def test_p2_p3_p4_instalar_phonon_escuchar_y_guardar_al_siguiente(self):
        self._catalogo_ok(_phonon())
        def instalar(paquete, aviso=None, cancelar=None):
            aviso(42)
            return paquetes_instalacion.ResultadoInstalacion(True, "instalado")
        self.instalar_paquete.side_effect = instalar
        ventana, paso = self._abrir_voz()
        oferta = paso._oferta
        self._click(oferta.boton)
        args = self.confirmar.call_args.args
        datos = self.confirmar.call_args.kwargs
        self.assertIn("Se va a descargar Phonon español. Son 78 MB. "
                      "Uso no comercial.", args[1])
        self.assertEqual(args[2], "Instalar Phonon español")
        self.assertEqual(args[3:5], ("&Instalar", "&Cancelar"))
        self.assertIs(datos.get("predeterminado_si", True), True)
        self.assertIn("Instalar Phonon español",
                      [espera.titulo for espera in EsperaFalsa.instancias])
        espera = EsperaFalsa.instancias[-1]
        self.assertIn("Descargando Phonon español: 42 por ciento",
                      espera.estados)
        self.assertEqual(espera.final,
                         "Instalación completada: Phonon español.")
        self.assertFalse(espera.error)
        self.assertEqual(paso._motor, "phonon")
        self.assertEqual(paso.cho_voz.GetStringSelection(),
                         "Noa, español (España)")
        self.assertFalse(oferta.panel.IsShown())
        self.assertIs(wx.Window.FindFocus(), paso.cho_voz)
        self.assertIn("listo", self.sonidos)
        self.assertEqual(self._ini().get("voz", "motor"), "sapi")
        self._click(paso.btn_escuchar)
        self.prueba.probar_motor.assert_called_once_with(
            "phonon", 0, 50, 100, 50)
        self._click(ventana.btn_siguiente)
        self.assertEqual(self._ini().get("voz", "motor"), "phonon")
        self.assertEqual(self._ini().get("voz", "voz"),
                         "Noa, español (España)")

    def test_p2_cancelar_pregunta_no_descarga_ni_cambia_nada(self):
        self._catalogo_ok(_phonon())
        self.confirmar.return_value = False
        _ventana, paso = self._abrir_voz()
        oferta = paso._oferta
        self._click(oferta.boton)
        self.instalar_paquete.assert_not_called()
        self.assertEqual(paso._motor, "sapi")
        self.assertEqual(paso.cho_voz.GetStringSelection(),
                         "Voz vieja, español (España)")
        self.assertTrue(oferta.panel.IsShown())
        self.assertIs(wx.Window.FindFocus(), oferta.boton)
        self.assertEqual(self._ini().get("voz", "motor"), "sapi")

    def test_p6_falla_la_conexion_dice_el_motivo_y_vuelve_al_boton(self):
        self._parches.append(mock.patch.object(
            preparar_voz_natural.red, "pedir_texto",
            side_effect=OSError("sin red")))
        self._parches[-1].start()
        _ventana, paso = self._abrir_voz()
        oferta = paso._oferta
        self._click(oferta.boton)
        espera = EsperaFalsa.instancias[-1]
        self.assertIn("sin red", espera.final)
        self.assertTrue(espera.error)
        self.instalar_paquete.assert_not_called()
        self.assertEqual(paso._motor, "sapi")
        self.assertTrue(oferta.panel.IsShown())
        self.assertIs(wx.Window.FindFocus(), oferta.boton)

    def test_p6_fallo_o_cancelacion_de_la_instalacion_deja_el_paso(self):
        self._catalogo_ok(_phonon())
        casos = (
            (paquetes_instalacion.ResultadoInstalacion(False, "sin red"),
             "sin red", True, "error"),
            (paquetes_instalacion.ResultadoInstalacion(
                False, "instalación cancelada", cancelada=True),
             "Instalación cancelada.", False, None),
        )
        for resultado, final, error, sonido in casos:
            with self.subTest(final=final):
                EsperaFalsa.instancias = []
                self.sonidos.clear()
                self.instalar_paquete.return_value = resultado
                _ventana, paso = self._abrir_voz()
                oferta = paso._oferta
                self._click(oferta.boton)
                espera = EsperaFalsa.instancias[-1]
                self.assertIn(final, espera.final)
                self.assertEqual(espera.error, error)
                if sonido:
                    self.assertIn(sonido, self.sonidos)
                else:
                    self.assertNotIn("error", self.sonidos)
                    self.assertNotIn("listo", self.sonidos)
                self.assertEqual(paso._motor, "sapi")
                self.assertTrue(oferta.panel.IsShown())
                self.assertIs(wx.Window.FindFocus(), oferta.boton)

    def test_p4_omitir_no_guarda_motor_ni_voz(self):
        self._catalogo_ok(_phonon())
        ventana, paso = self._abrir_voz()
        self._click(paso._oferta.boton)
        self.assertEqual(paso._motor, "phonon")
        self._click(ventana.btn_omitir)
        self.assertEqual(self._ini().get("voz", "motor"), "sapi")
        self.assertEqual(self._ini().get("voz", "voz"), "")

    def test_p4_atras_y_cerrar_no_guardan_motor_ni_voz(self):
        self._catalogo_ok(_phonon())
        ventana, paso = self._abrir_voz()
        self._click(paso._oferta.boton)
        self._click(ventana.btn_atras)
        self.assertEqual(self._ini().get("voz", "motor"), "sapi")
        self.assertEqual(self._ini().get("voz", "voz"), "")
        ventana.Close()
        wx.Yield()
        self.assertEqual(self._ini().get("voz", "motor"), "sapi")
        self.assertEqual(self._ini().get("voz", "voz"), "")


class TestInstalarNatural(BaseVozNatural):

    def setUp(self):
        super().setUp()
        self.motivos["phonon"] = MENSAJE

    def test_p3_p5_p6_instalar_dalia_sin_mandar_a_preferencias(self):
        def instalar(voces, **kwargs):
            self.voces["sapi"] = ["Voz vieja, español (España)",
                                  "Dalia, femenina, español (México)"]
            return naturales_windows.Resultado(
                True, "Las voces naturales se instalaron y su configuración "
                "quedó lista.", naturales_windows.INSTALADO)
        self.instalar_natural.side_effect = instalar
        _ventana, paso = self._abrir_voz()
        oferta = paso._oferta
        self._click(oferta.boton)
        self.confirmar.assert_called_once()
        self.assertIn("Las voces naturales son de Microsoft",
                      self.confirmar.call_args.args[1])
        self.assertEqual(self.instalar_natural.call_args.args[0][0].nombre,
                         "Dalia")
        espera = EsperaFalsa.instancias[-1]
        self.assertEqual(
            espera.final,
            "Las voces naturales se instalaron y su configuración quedó lista.")
        self.assertNotIn("Preferencias", espera.final)
        self.assertFalse(espera.error)
        self.assertEqual(paso._motor, "sapi")
        self.assertEqual(paso.cho_voz.GetStringSelection(),
                         "Dalia, femenina, español (México)")
        self.assertIs(wx.Window.FindFocus(), paso.cho_voz)
        self.assertFalse(oferta.panel.IsShown())
        self.assertIn("listo", self.sonidos)

    def test_p6_fallo_o_cancelar_en_natural_deja_el_paso_y_el_foco(self):
        for resultado, final in (
                (naturales_windows.Resultado(
                    False, "Sin conexión. Comprueba la conexión y vuelve a "
                    "intentarlo.", naturales_windows.SIN_CONEXION),
                 "Sin conexión. Comprueba la conexión y vuelve a intentarlo."),
                (naturales_windows.Resultado(
                    False, "Instalación cancelada.",
                    naturales_windows.CANCELADO),
                 "Instalación cancelada.")):
            with self.subTest(final=final):
                EsperaFalsa.instancias = []
                self.sonidos.clear()
                self.instalar_natural.return_value = resultado
                _ventana, paso = self._abrir_voz()
                oferta = paso._oferta
                self._click(oferta.boton)
                espera = EsperaFalsa.instancias[-1]
                self.assertEqual(espera.final, final)
                self.assertEqual(paso._motor, "sapi")
                self.assertEqual(paso.cho_voz.GetStringSelection(),
                                 "Voz vieja, español (España)")
                self.assertTrue(oferta.panel.IsShown())
                self.assertIs(wx.Window.FindFocus(), oferta.boton)

    def test_p5_instalada_con_otro_motor_se_usa_sin_descargar(self):
        self.instalados = [_ficha_natural("Dalia")]
        self.voces["sapi"] = ["Voz vieja, español (España)",
                              "Dalia, femenina, español (México)"]
        paso = self._paso_directo("phonon")
        self.assertEqual(paso._oferta.boton.GetLabel(), "&Usar voz natural")
        self._click(paso._oferta.boton)
        self.assertEqual(paso._motor, "sapi")
        self.assertEqual(paso.cho_voz.GetStringSelection(),
                         "Dalia, femenina, español (México)")
        self.instalar_natural.assert_not_called()
        self.confirmar.assert_not_called()
        self.assertIs(wx.Window.FindFocus(), paso.cho_voz)
        self.assertIn("listo", self.sonidos)
        self.assertIsNone(self._paso_directo("sapi")._oferta.boton)

class TestLetrasIdiomas(BaseVozNatural):

    def test_botones_nuevos_no_chocan_en_los_dos_idiomas(self):
        from tests.letras_acceso import letras_de_contenedor

        idiomas = (("es", contextlib.nullcontext), ("en", ingles))
        for codigo, contexto in idiomas:
            with self.subTest(idioma=codigo), contexto():
                self.codigo_idioma = codigo
                ventana, _paso = self._abrir_voz()
                contenedor = SimpleNamespace(
                    GetChildren=lambda v=ventana: [
                        v.pasos[v._indice].panel, v.btn_atras,
                        v.btn_siguiente, v.btn_omitir])
                letras = letras_de_contenedor(contenedor)
                self.assertEqual(
                    {letra: rotulos for letra, rotulos in letras.items()
                     if len(rotulos) > 1}, {})

if __name__ == "__main__":
    unittest.main()
