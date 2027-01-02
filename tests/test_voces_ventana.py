# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana Administrar voces: controles, listas, acciones y vista previa."""

import configparser
import contextlib
import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import (config, idioma, paquetes_instalacion,
                          voces_disponibles, voces_naturales_fichas)
from guyrapu.ui import (abrir_ventanas, formulario, gui,
                        gui_aplicar_preferencias, tema, usar_voz,
                        ventana_espera, voces_acomodo, voces_filas,
                        voces_ventana)
from guyrapu.ui.skin import desplazamiento
from guyrapu.ui.skin import filas as skin_filas
from guyrapu.ui.skin import listas as skin_listas
from guyrapu.ui.skin.filas import Fila
from guyrapu.ui.ventana_espera import VentanaEspera
from guyrapu.voice import motores
from tests.letras_acceso import ingles, letras_repetidas
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible
from tests.dobles import HiloInmediato, capturar

MEGA = 1024 * 1024
SHA = "a" * 64


def _voz(nombre, idioma, genero=None, muestra=None):
    return {"nombre": nombre, "idioma": idioma, "genero": genero,
            "muestra": muestra}


def _paquete(identificador, proveedor, nombre, idioma, voces, version=1):
    return {
        "id": identificador, "tipo": "voz", "proveedor": proveedor,
        "nombre": nombre, "idioma": idioma, "version": version,
        "guyrapu_minima": "0.0.1", "licencia": "CC BY 4.0",
        "licencia_url": "https://ejemplo.test/licencia",
        "origen": "prueba", "voces": voces,
        "archivos": [{"url": "https://ejemplo.test/voz.bin", "bytes": 10 * MEGA,
                      "sha256": SHA, "ruta": "voz.bin"}],
    }


def _catalogo(*paquetes):
    return json.dumps({"formato": 1, "paquetes": list(paquetes)})


def _elegir_voces(dialogo, *indices):
    for indice in indices:
        dialogo.lista_voces.Select(indice)


def _enfocables(ventana):
    orden = []
    for hijo in ventana.GetChildren():
        if isinstance(hijo, (wx.Panel, wx.ScrolledWindow)):
            orden.extend(_enfocables(hijo))
        elif hijo.AcceptsFocusFromKeyboard():
            orden.append(hijo)
    return orden


def _controles_visibles(ventana):
    for hijo in ventana.GetChildren():
        if isinstance(hijo, (wx.Panel, wx.ScrolledWindow)):
            yield from _controles_visibles(hijo)
        elif hijo.IsShown():
            yield hijo


def _tiene_color(imagen, color, zona=None):
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    buscado = (color.Red(), color.Green(), color.Blue())
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if pixel == buscado:
                return True
    return False


class _Instalados:
    def __init__(self, fichas=()):
        self.fichas = list(fichas)

    def __call__(self, _tipo):
        return list(self.fichas)


class HiloQuieto:
    def __init__(self, target, nombre, **kwargs):
        pass

    def start(self):
        pass


class HiloPendiente:
    """Guarda el trabajo para correrlo cuando la prueba lo pida."""

    def __init__(self):
        self.llamadas = []

    def __call__(self, target, nombre, **kwargs):
        self.llamadas.append(target)
        return self

    def start(self):
        pass


class EsperaFalsa:
    instancias = []

    def __init__(self, padre, titulo, texto, parada=None, al_usar=None):
        self.titulo = titulo
        self.texto = texto
        self.parada = parada
        self.al_usar = al_usar
        self.estados = []
        self.final = None
        self.error = None
        self.destruida = False
        EsperaFalsa.instancias.append(self)

    def correr(self, trabajo, nombre):
        try:
            voces_ventana.diagnostico.crear_hilo(trabajo, nombre).start()
            self.ShowModal()
        finally:
            self.Destroy()

    def ShowModal(self):
        return wx.ID_CANCEL

    def Destroy(self):
        self.destruida = True

    def estado(self, texto):
        self.estados.append(texto)

    def terminar(self, texto, error=False, listo=None):
        self.final = texto
        self.error = error


class _Tecla:
    def __init__(self, codigo):
        self.codigo = codigo
        self.saltada = False

    def GetKeyCode(self):
        return self.codigo

    def Skip(self):
        self.saltada = True


class BaseVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        EsperaFalsa.instancias = []

    def _parchear(self, objeto, atributo, valor):
        parche = mock.patch.object(objeto, atributo, valor)
        parche.start()
        self.addCleanup(parche.stop)
        return valor

    def _dialogo(self, paquetes=(), instalados=(), fallo=None, hilo=HiloInmediato,
                 idioma="es", al_usar=None, fichas_naturales=()):
        self.instalados = _Instalados(instalados)
        self._parchear(voces_ventana.paquetes_instalacion, "instalados",
                       self.instalados)
        self._parchear(voces_naturales_fichas, "fichas",
                       lambda: list(fichas_naturales))
        self._parchear(voces_naturales_fichas, "instaladas", lambda: [])
        if fallo is None:
            pedir = mock.Mock(return_value=_catalogo(*paquetes))
        else:
            pedir = mock.Mock(side_effect=fallo)
        self.pedir = self._parchear(voces_ventana.red, "pedir_texto", pedir)
        self._parchear(voces_ventana.diagnostico, "crear_hilo", hilo)
        self._parchear(voces_ventana.wx, "CallAfter",
                       lambda funcion, *args: funcion(*args))
        self._parchear(voces_ventana.voces_disponibles, "idioma_actual",
                       lambda: idioma)
        self.avisar = self._parchear(voces_ventana.confirmar, "avisar",
                                     mock.Mock())
        self.sonido = self._parchear(voces_ventana._snd, "reproducir",
                                     mock.Mock())
        self.anuncios = self._parchear(voces_ventana, "anunciar", mock.Mock())
        self._parchear(usar_voz, "anunciar", self.anuncios)
        al_usar = al_usar or mock.Mock(return_value="")
        dialogo = voces_ventana.VentanaVoces(None, al_usar=al_usar)
        self.addCleanup(destruir, dialogo)
        return dialogo

    @staticmethod
    def _pulsar(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    @staticmethod
    def _elegir_voces(dialogo, *indices):
        for indice in indices:
            dialogo.lista_voces.Select(indice)

    def _dos_piper(self, ids_instalados=()):
        paquetes = [
            _paquete("piper-a", "piper", "Piper A", "es-ES",
                     [_voz("Ana", "es-ES", "female")]),
            _paquete("piper-b", "piper", "Piper B", "es-ES",
                     [_voz("Bruno", "es-ES", "male")])]
        fichas = [dict(p, instalado="2026-11-14T12:00:00-03:00")
                  for p in paquetes if p["id"] in ids_instalados]
        return self._dialogo(paquetes=paquetes, instalados=fichas)

    def _borrar_falso(self):
        def borrar(identificador, _tipo):
            self.instalados.fichas = [
                ficha for ficha in self.instalados.fichas
                if ficha["id"] != identificador]
            return paquetes_instalacion.ResultadoInstalacion(
                True, "paquete borrado")
        return self._parchear(voces_ventana.paquetes_instalacion, "borrar",
                              mock.Mock(side_effect=borrar))


class TestControles(BaseVentana):

    def test_nombres_accesibles(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        dialogo = self._dialogo(paquetes=(paquete,))
        for nombre, control in (
                ("Idioma", dialogo.cho_idioma),
                ("Motor de voz", dialogo.lista_motores),
                ("Buscar voz", dialogo.txt_buscar),
                ("Voces", dialogo.lista_voces),
                ("Detalles", dialogo.txt_detalles),
                ("Instalar", dialogo.btn_instalar),
                ("Usar esta voz", dialogo.btn_usar),
                ("Actualizar", dialogo.btn_actualizar),
                ("Eliminar", dialogo.btn_eliminar),
                ("Vista previa de voz", dialogo.btn_previa),
                ("Reintentar", dialogo.btn_reintentar),
                ("Cerrar", dialogo.btn_cerrar)):
            self.assertEqual(control.GetName(), nombre)

    def test_letras_de_acceso_sin_repetir(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        self.assertEqual(letras_repetidas(self._dialogo(paquetes=(paquete,))), {})

    def test_cargando_mientras_no_hay_instalado(self):
        dialogo = self._dialogo(hilo=HiloQuieto)
        self.assertEqual(dialogo.lista_motores.GetCount(), 1)
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Cargando paquetes de voces. Aquí aparecen los motores "
                         "y las voces disponibles. Espera a que termine la "
                         "carga.")


class TestFilas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)

    def test_fila_campo_crea_el_rotulo_arriba_a_lo_ancho(self):
        panel = wx.Panel(self.marco)
        fila, control = voces_filas.fila_campo(
            panel, "&Texto:", lambda: wx.TextCtrl(panel, name="Campo"))
        hijos = panel.GetChildren()
        self.assertIsInstance(hijos[0], wx.StaticText)
        self.assertEqual(hijos[0].GetLabel(), "&Texto:")
        self.assertIs(hijos[1], control)
        self.assertEqual(fila.GetOrientation(), wx.VERTICAL)
        self.assertIs(fila.GetItem(0).GetWindow(), hijos[0])
        self.assertIs(fila.GetItem(1).GetWindow(), control)
        self.assertTrue(fila.GetItem(0).GetFlag() & wx.EXPAND)
        self.assertTrue(fila.GetItem(1).GetFlag() & wx.EXPAND)
        self.assertTrue(fila.GetItem(1).GetFlag() & wx.TOP)
        self.assertEqual(fila.GetItem(1).GetBorder(),
                         formulario.ETIQUETA_A_CONTROL)


class TestGeometria(BaseVentana):

    def _armar(self, ancho=1920, alto=1032, paquetes=(), instalados=(),
               fallo=None, fichas_naturales=()):
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, ancho, alto)
        with mock.patch.object(wx, "Display", return_value=display):
            dialogo = self._dialogo(paquetes=paquetes, instalados=instalados,
                                    fallo=fallo,
                                    fichas_naturales=fichas_naturales)
        dialogo.Show()
        wx.Yield()
        dialogo.Layout()
        return dialogo

    @staticmethod
    def _rotulo(dialogo, etiqueta):
        return next(hijo for hijo in dialogo.GetChildren()
                    if isinstance(hijo, wx.StaticText)
                    and hijo.GetLabel() == etiqueta)

    def test_p1_dos_columnas_y_rotulos_arriba_a_lo_ancho(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana", "es-ES", "female")])
        dialogo = self._armar(paquetes=(paquete,))
        cliente = dialogo.GetClientSize()
        self.assertEqual((cliente.width, cliente.height), (908, 664))
        for control in (dialogo.cho_idioma, dialogo.lista_motores):
            rect = rect_visible(control)
            self.assertEqual((rect.x, rect.width), (24, 236))
        for control in (dialogo.txt_buscar, dialogo.lista_voces,
                        dialogo.txt_detalles):
            rect = rect_visible(control)
            self.assertEqual((rect.x, rect.width), (284, 600))
        for etiqueta, control in (
                ("&Idioma:", dialogo.cho_idioma),
                ("&Motor de voz:", dialogo.lista_motores),
                ("&Buscar voz:", dialogo.txt_buscar),
                ("&Voces:", dialogo.lista_voces),
                ("De&talles:", dialogo.txt_detalles)):
            rotulo = self._rotulo(dialogo, etiqueta)
            rect_rotulo, rect_control = rotulo.GetRect(), rect_visible(control)
            with self.subTest(etiqueta=etiqueta):
                self.assertEqual(rect_rotulo.x, rect_control.x)
                self.assertEqual(rect_rotulo.width, rect_control.width)
                self.assertEqual(
                    rect_control.y - (rect_rotulo.y + rect_rotulo.height),
                    formulario.ETIQUETA_A_CONTROL)
        motor = self._rotulo(dialogo, "&Motor de voz:").GetRect()
        self.assertEqual(
            motor.y - rect_visible(dialogo.cho_idioma).bottom - 1,
            formulario.CONTROL_A_ETIQUETA)
        voces = self._rotulo(dialogo, "&Voces:").GetRect()
        self.assertEqual(
            voces.y - rect_visible(dialogo.txt_buscar).bottom - 1,
            formulario.CONTROL_A_ETIQUETA)
        detalles = self._rotulo(dialogo, "De&talles:").GetRect()
        self.assertEqual(
            detalles.y - rect_visible(dialogo.lista_voces).bottom - 1,
            formulario.CONTROL_A_ETIQUETA)
        botones = dialogo.btn_instalar.GetRect()
        self.assertEqual(
            botones.y - rect_visible(dialogo.txt_detalles).bottom - 1,
            formulario.CONTROL_A_ETIQUETA)
        self.assertEqual(
            rect_visible(dialogo.lista_motores).bottom,
            dialogo.btn_instalar.GetRect().bottom)
        self.assertEqual(
            dialogo.btn_cerrar.GetRect().y - (botones.y + botones.height),
            formulario.ANTES_DEL_PIE)
        self.assertEqual(
            cliente.width - rect_visible(dialogo.txt_buscar).right - 1,
            formulario.MARGEN)
        self.assertEqual(
            cliente.height - dialogo.btn_cerrar.GetRect().bottom - 1,
            formulario.MARGEN)
        self.assertGreaterEqual(dialogo.txt_detalles.GetMinSize().height,
                                6 * self._renglon_de(dialogo.txt_detalles))

    @staticmethod
    def _renglon_de(campo):
        texto = campo.GetValue()
        normalizado = texto.replace("\r\n", "\n").replace("\r", "\n")
        lineas = max(1, normalizado.count("\n") + 1)
        ancho = max(10000, campo.GetSize().width)
        total = desplazamiento.alto_texto(campo, ancho)
        if total <= 0:
            return campo.GetCharHeight()
        return max(1, round(total / lineas))

    def test_p4_detalles_mide_seis_renglones_y_no_cambia_de_voz(self):
        paquete = _paquete(
            "phonon-es", "phonon", "Phonon español", "es",
            [dict(_voz("Noa", "es-ES", "female"),
                  atributos={"edad": "Young Adult"}),
             dict(_voz("Marc", "es-MX", "male"), atributos={"edad": "Adult"})])
        dialogo = self._armar(paquetes=(paquete,))
        campo = dialogo.txt_detalles
        alto = rect_visible(campo).height
        self.assertEqual(
            alto,
            6 * self._renglon_de(campo) + campo.FromDIP(4)
            + 2 * campo.FromDIP(7))
        boton = dialogo.btn_instalar.GetRect().y
        dialogo.lista_voces.SetSelection(1)
        dialogo._mostrar_seleccion()
        wx.Yield()
        self.assertEqual(rect_visible(campo).height, alto)
        self.assertEqual(dialogo.btn_instalar.GetRect().y, boton)

    def test_p6_detalles_muestra_seis_renglones_enteros(self):
        paquete = _paquete(
            "phonon-es", "phonon", "Phonon español", "es",
            [dict(_voz("Noa", "es-ES", "female"),
                  atributos={"edad": "Young Adult"}),
             dict(_voz("Marc", "es-MX", "male"), atributos={"edad": "Adult"})])
        dialogo = self._armar(paquetes=(paquete,))
        campo = dialogo.txt_detalles
        textos = (
            campo.GetValue(),
            "uno\ndos\ntres\ncuatro\ncinco\nseis",
            "uno\ndos\ntres\ncuatro\ncinco\nseis\nsiete",
        )
        for texto in textos:
            with self.subTest(lineas=len(texto.splitlines())):
                campo.SetValue(texto)
                wx.Yield()
                rect = desplazamiento._rect(campo)
                ancho = max(1, rect.right - rect.left)
                total = desplazamiento.alto_texto(campo, ancho)
                renglon = max(
                    1, round(total / len(texto.splitlines())))
                alto_rect = rect.bottom - rect.top
                self.assertEqual(alto_rect % renglon, 0)
                self.assertEqual(alto_rect, 6 * renglon)
                if len(texto.splitlines()) > 6:
                    self.assertGreater(total, alto_rect)

    def test_p4_detalles_mide_cinco_renglones_con_voz_corta_y_larga(self):
        paquete = _paquete(
            "phonon-es", "phonon", "Phonon español", "es",
            [dict(_voz("Noa", "es-ES", "female"),
                  atributos={"edad": "Young Adult"}),
             dict(_voz("Marc", "es-MX", "male"), atributos={"edad": "Adult"})])
        dialogo = self._armar(
            paquetes=(paquete,),
            fichas_naturales=voces_naturales_fichas.fichas())
        campo = dialogo.txt_detalles
        alto = rect_visible(campo).height
        botones = (dialogo.btn_instalar, dialogo.btn_usar,
                   dialogo.btn_actualizar, dialogo.btn_previa,
                   dialogo.btn_eliminar, dialogo.btn_cerrar)
        rects = [boton.GetRect() for boton in botones]

        def elegir(motor, indice):
            textos = [dialogo.lista_motores.GetString(i)
                      for i in range(dialogo.lista_motores.GetCount())]
            pos = next(i for i, texto in enumerate(textos) if motor in texto)
            dialogo.lista_motores.SetSelection(pos)
            dialogo._al_elegir_motor(_Tecla(0))
            dialogo.lista_voces.SetSelection(indice)
            dialogo._mostrar_seleccion()
            wx.Yield()
            dialogo.Layout()
            wx.Yield()

        elegir("Naturales de Windows", 0)
        self.assertLess(len(campo.GetValue().splitlines()), 5)
        self.assertEqual(rect_visible(campo).height, alto)
        self.assertEqual([boton.GetRect() for boton in botones], rects)
        elegir("Phonon", 0)
        self.assertGreater(len(campo.GetValue().splitlines()), 5)
        self.assertEqual(rect_visible(campo).height, alto)
        self.assertEqual([boton.GetRect() for boton in botones], rects)

    def test_a_880_por_600_y_760_por_520_nada_se_corta(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana con un nombre bastante largo para la fila",
                                 "es-ES", "female")])
        estados = (
            ("sin_paquetes", {}),
            ("con_paquetes", {"paquetes": (paquete,)}),
            ("sin_conexion", {"fallo": OSError("sin red")}),
        )
        for nombre, opciones in estados:
            dialogo = self._armar(**opciones)
            for ancho, alto in ((924, 600), (924, 520)):
                with self.subTest(estado=nombre, tamano=(ancho, alto)):
                    dialogo.SetSize((ancho, alto))
                    dialogo.Layout()
                    wx.Yield()
                    self.assertEqual((dialogo.GetSize().width,
                                      dialogo.GetSize().height), (ancho, alto))
                    cliente = dialogo.GetClientSize()
                    for control in _controles_visibles(dialogo):
                        rect = rect_visible(control)
                        self.assertGreaterEqual(rect.x, 0, control.GetName())
                        self.assertGreaterEqual(rect.y, 0, control.GetName())
                        self.assertLessEqual(rect.x + rect.width,
                                             cliente.width, control.GetName())
                        self.assertLessEqual(rect.y + rect.height,
                                             cliente.height,
                                             control.GetName())
            dialogo.Hide()

    def test_p4_instalar_es_el_principal_y_eliminar_va_en_rojo_separado(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se pinta nada")
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana", "es-ES", "female")])
        dialogo = self._armar(paquetes=(paquete,))
        self.assertEqual(dialogo.btn_instalar.GetBackgroundColour(),
                         tema._T.primary)
        self.assertEqual(dialogo.btn_instalar.GetForegroundColour(),
                         tema._T.primary_t)
        self.assertEqual(dialogo.btn_eliminar.GetBackgroundColour(),
                         tema._T.btn)
        self.assertEqual(dialogo.btn_eliminar.GetForegroundColour(),
                         tema._T.red)
        rects = [boton.GetRect() for boton in (
            dialogo.btn_instalar, dialogo.btn_usar,
            dialogo.btn_actualizar, dialogo.btn_previa,
            dialogo.btn_eliminar)]
        self.assertEqual(len({rect.y for rect in rects}), 1)
        self.assertEqual(rects[1].x - (rects[0].x + rects[0].width),
                         formulario.ENTRE_BOTONES)
        self.assertEqual(rects[2].x - (rects[1].x + rects[1].width),
                         formulario.ENTRE_BOTONES)
        self.assertEqual(rects[3].x - (rects[2].x + rects[2].width),
                         formulario.ENTRE_BOTONES)
        self.assertEqual(rects[4].x - (rects[3].x + rects[3].width), 16)
        self.assertEqual(
            [control.GetName() for control in _enfocables(dialogo)], [
                "Idioma", "Motor de voz", "Buscar voz", "Voces", "Detalles",
                "Instalar", "Usar esta voz", "Actualizar",
                "Vista previa de voz", "Eliminar", "Cerrar"])

    def test_p5_instalar_es_el_primer_boton_y_el_primero_con_tab(self):
        dialogo = self._armar()
        botones = (dialogo.btn_instalar, dialogo.btn_usar,
                   dialogo.btn_actualizar, dialogo.btn_previa,
                   dialogo.btn_eliminar)
        xs = [boton.GetRect().x for boton in botones]
        self.assertEqual(xs, sorted(xs))
        nombres = [control.GetName() for control in _enfocables(dialogo)]
        inicio = nombres.index("Voces") + 1
        self.assertEqual(nombres[inicio:inicio + 2],
                         ["Instalar", "Usar esta voz"])

    def test_p6_con_el_tamano_de_fabrica_la_lista_muestra_cuatro_filas(self):
        paquetes = tuple(
            _paquete(f"piper-{letra}", "piper", f"Piper {letra}", "es-ES",
                     [_voz(nombre, "es-ES")])
            for letra, nombre in zip("abcd", ("Ana", "Beto", "Cris", "Dani")))
        dialogo = self._armar(paquetes=paquetes)
        lista = dialogo.lista_voces
        alto_fila = skin_filas.alto(lista)
        self.assertGreaterEqual(rect_visible(lista).height, 4 * alto_fila)

    def test_ventana_abre_cliente_908_por_664_con_botones_enteros(self):
        dialogo = self._armar()
        self.assertEqual(dialogo.GetClientSize(), wx.Size(908, 664))
        self.assertEqual(dialogo.GetMinSize(), wx.Size(924, 520))
        self.assertTrue(dialogo.GetWindowStyleFlag() & wx.RESIZE_BORDER)
        for boton in (dialogo.btn_instalar, dialogo.btn_usar,
                      dialogo.btn_actualizar, dialogo.btn_previa,
                      dialogo.btn_eliminar, dialogo.btn_cerrar):
            self.assertGreaterEqual(boton.GetSize().height,
                                    boton.GetBestSize().height)
        self.assertLessEqual(
            dialogo.GetSizer().GetMinSize().height,
            dialogo.GetClientSize().height)
        self.assertEqual(
            [control.GetName() for control in _enfocables(dialogo)], [
                "Idioma", "Motor de voz", "Buscar voz", "Voces",
                "Instalar", "Usar esta voz", "Actualizar",
                "Vista previa de voz", "Eliminar", "Cerrar"])
        self.assertIs(wx.Window.FindFocus(), dialogo.lista_motores)

    def test_p4_cinco_botones_en_un_renglon_en_los_dos_idiomas(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana", "es-ES")])
        for codigo, contexto, idioma in (
                ("es", contextlib.nullcontext, "es"),
                ("en", ingles, "en")):
            with self.subTest(idioma=codigo), contexto():
                dialogo = self._dialogo(paquetes=(paquete,), idioma=idioma)
                self.addCleanup(destruir, dialogo)
                dialogo.Show()
                try:
                    dialogo.SetSize(
                        (voces_acomodo.ANCHO_MINIMO,
                         voces_acomodo.ALTO_MINIMO))
                    dialogo.Layout()
                    wx.Yield()
                    botones = (dialogo.btn_usar, dialogo.btn_instalar,
                               dialogo.btn_actualizar, dialogo.btn_previa,
                               dialogo.btn_eliminar)
                    rects = [boton.GetRect() for boton in botones]
                    self.assertEqual(len({rect.y for rect in rects}), 1)
                    self.assertLessEqual(
                        rects[-1].x + rects[-1].width,
                        dialogo.GetClientSize().width - formulario.MARGEN)
                    for boton in botones:
                        self.assertGreaterEqual(
                            boton.GetSize().width,
                            boton.GetBestSize().width,
                            boton.GetName())
                finally:
                    dialogo.Hide()

    def test_la_columna_de_motores_entra_con_236_en_los_dos_idiomas(self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es-ES",
                       [_voz("Noa", "es-ES")])
        piper = _paquete("piper-a", "piper", "Piper A", "es-ES",
                         [_voz("Ana", "es-ES")])
        for codigo, contexto, idioma in (
                ("es", contextlib.nullcontext, "es"),
                ("en", ingles, "en")):
            with self.subTest(idioma=codigo), contexto():
                with mock.patch.object(
                        motores, "motivo_no_disponible", return_value=""):
                    dialogo = self._dialogo(paquetes=(fon, piper),
                                            idioma=idioma)
                self.addCleanup(destruir, dialogo)
                dialogo.Show()
                try:
                    dialogo.SetSize(
                        (voces_acomodo.ANCHO_MINIMO,
                         voces_acomodo.ALTO_MINIMO))
                    dialogo.Layout()
                    wx.Yield()
                    dc = wx.ClientDC(dialogo.lista_motores)
                    ancho = (rect_visible(dialogo.lista_motores).width
                             - dialogo.lista_motores.FromDIP(26))
                    for fila in dialogo._motores:
                        for texto, negrita in ((fila.principal, True),
                                               (fila.detalle, False)):
                            dc.SetFont(skin_filas._fuente(
                                dialogo.lista_motores, 1 if negrita else 0,
                                negrita))
                            self.assertLessEqual(
                                dc.GetTextExtent(texto)[0], ancho, texto)
                finally:
                    dialogo.Hide()

    def test_p7_voces_no_aprieta_sus_controles(self):
        for ancho, alto in ((1920, 1032), (1360, 720)):
            dialogo = self._armar(ancho, alto)
            with self.subTest(area=(ancho, alto)):
                self.assertLessEqual(
                    dialogo.GetSizer().GetMinSize().height,
                    dialogo.GetClientSize().height)
                for control in _controles_visibles(dialogo):
                    minimo = control.GetMinSize().height
                    if not isinstance(control, wx.ListBox):
                        minimo = max(minimo, control.GetBestSize().height)
                    alto = rect_visible(control).height
                    self.assertGreaterEqual(
                        alto, minimo,
                        f"{control.GetName()} mide {alto}")


class TestListasYFiltros(BaseVentana):

    def _dos(self):
        piper = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                         [_voz("Davefx", "es-ES")])
        phonon = _paquete("phonon-en", "phonon", "Phonon inglés", "en",
                          [_voz("Ana", "en-US")])
        return piper, phonon

    def test_las_filas_de_motores_dicen_las_cuentas(self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es",
                       [_voz("Noa", "es-ES"), _voz("Marc", "es-ES"),
                        _voz("Lia", "es-ES")])
        a = _paquete("piper-a", "piper", "Piper A", "es-ES",
                     [_voz("Ana", "es-ES")])
        b = _paquete("piper-b", "piper", "Piper B", "es-ES",
                     [_voz("Bruno", "es-ES")])
        instalados = [dict(fon, instalado="2026-11-14T12:00:00-03:00"),
                      dict(b, instalado="2026-11-14T12:00:00-03:00")]
        dialogo = self._dialogo(paquetes=(fon, a, b), instalados=instalados)
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Phonon, 3 voces, 3 instaladas")
        self.assertEqual(dialogo.lista_motores.GetString(1),
                         "Piper, 2 voces, 1 instalada")

    def test_la_lista_de_voces_muestra_el_estado_de_cada_una(self):
        dialogo = self._dos_piper(("piper-b",))
        self.assertEqual(
            [dialogo.lista_voces.GetString(i)
             for i in range(dialogo.lista_voces.GetCount())],
            ["Ana, femenina, español (España), sin instalar",
             "Bruno, masculina, español (España), instalado"])

    def test_detalles_de_una_voz_de_phonon_dicen_que_instala_todas(self):
        paquete = _paquete(
            "phonon-es", "phonon", "Phonon español", "es",
            [_voz("Noa", "es-ES", "female"), _voz("Marc", "es-MX", "male")])
        dialogo = self._dialogo(paquetes=(paquete,))
        detalles = dialogo.txt_detalles.GetValue()
        self.assertNotIn("Nombre: Phonon español", detalles)
        self.assertTrue(detalles.startswith("Tamaño: "))
        self.assertIn("Phonon instala todas las voces del idioma juntas.",
                      detalles)

    def test_la_busqueda_filtra_y_flecha_abajo_enfoca_la_lista(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ángela", "es-ES"), _voz("Bruno", "es-ES")])
        dialogo = self._dialogo(paquetes=(paquete,))
        dialogo.txt_buscar.SetValue("ANGELA")
        dialogo._al_buscar(None)
        self.assertEqual(
            [dialogo.lista_voces.GetString(i)
             for i in range(dialogo.lista_voces.GetCount())],
            ["Ángela, español (España), sin instalar"])
        tecla = _Tecla(wx.WXK_DOWN)
        dialogo._tecla_buscar(tecla)
        self.assertFalse(tecla.saltada)
        dialogo.Show()
        try:
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        finally:
            dialogo.Hide()

    def test_cambiar_el_idioma_y_el_motor_rehace_las_listas(self):
        piper, phonon = self._dos()
        piper_en = _paquete("piper-en", "piper", "Piper Inglés", "en-US",
                            [_voz("Elena", "en-US")])
        dialogo = self._dialogo(paquetes=(piper, phonon, piper_en))
        dialogo.cho_idioma.SetSelection(dialogo._valores_idioma.index("en"))
        dialogo._al_cambiar_idioma()
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Phonon, 1 voz, 0 instaladas")
        dialogo.lista_motores.SetSelection(1)
        dialogo._al_elegir_motor(mock.Mock())
        self.assertEqual(dialogo.lista_voces.GetString(0),
                         "Elena, inglés (Estados Unidos), sin instalar")


class TestFilasDibujadas(BaseVentana):

    def test_p2_cada_motor_se_dibuja_con_su_nombre_y_sus_cuentas(self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es",
                       [_voz("Noa", "es-ES"), _voz("Marc", "es-ES")])
        a = _paquete("piper-a", "piper", "Piper A", "es-ES",
                     [_voz("Ana", "es-ES")])
        b = _paquete("piper-b", "piper", "Piper B", "es-ES",
                     [_voz("Bruno", "es-ES")])
        instalado = dict(b, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(paquetes=(fon, a, b),
                                instalados=(instalado,))
        funcion = skin_filas.funcion(dialogo.lista_motores)
        self.assertTrue(skin_filas.titulo_negrita(dialogo.lista_motores))
        self.assertEqual(funcion(0), Fila("Phonon", "2 voces, 0 instaladas"))
        self.assertEqual(funcion(1), Fila("Piper", "2 voces, 1 instalada"))
        self.assertIsNone(funcion(2))
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Phonon, 2 voces, 0 instaladas")
        self.assertEqual(dialogo.lista_motores.GetString(1),
                         "Piper, 2 voces, 1 instalada")

    def test_p3_cada_voz_se_dibuja_con_estado_aviso_y_datos(self):
        instalada = dict(
            _paquete("piper-a", "piper", "Piper A", "es-ES",
                     [dict(_voz("Ana, la cantante", "es-ES", "female"),
                           atributos={"calidad": "high"})]),
            uso="no_comercial")
        ficha_a = dict(instalada, instalado="2026-11-14T12:00:00-03:00")
        viejo = _paquete("piper-b", "piper", "Piper B", "es-ES",
                         [_voz("Bruno", "es-ES", "male")], version=1)
        nuevo = dict(viejo, version=2)
        ficha_b = dict(viejo, instalado="2026-11-14T12:00:00-03:00")
        libre = _paquete("piper-c", "piper", "Piper C", "es-ES",
                         [_voz("Carla", "es-ES", "female")])
        dialogo = self._dialogo(
            paquetes=(instalada, nuevo, libre),
            instalados=(ficha_a, ficha_b))
        funcion = skin_filas.funcion(dialogo.lista_voces)
        self.assertTrue(skin_filas.titulo_negrita(dialogo.lista_voces))
        self.assertEqual(
            funcion(0),
            Fila("Ana, la cantante",
                 "Femenina, español (España), calidad alta",
                 "Uso no comercial", "", "acento", "Instalada"))
        self.assertEqual(
            funcion(1),
            Fila("Bruno", "Masculina, español (España)", "", "", "acento",
                 "Actualización disponible"))
        self.assertEqual(
            funcion(2),
            Fila("Carla", "Femenina, español (España)", "", "", "",
                 "Sin instalar"))
        self.assertIsNone(funcion(3))
        self.assertEqual(
            [dialogo.lista_voces.GetString(i)
             for i in range(dialogo.lista_voces.GetCount())],
            ["Ana, la cantante, femenina, español (España), calidad alta, "
             "instalado, uso no comercial",
             "Bruno, masculina, español (España), actualización disponible",
             "Carla, femenina, español (España), sin instalar"])

    def test_con_contraste_alto_las_listas_conservan_la_barra_y_el_texto(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana con un nombre largo", "es-ES", "female")])
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            dialogo = self._dialogo(paquetes=(paquete,))
            self.assertTrue(
                dialogo.lista_motores.GetWindowStyleFlag() & wx.LB_HSCROLL)
            self.assertTrue(
                dialogo.lista_voces.GetWindowStyleFlag() & wx.LB_HSCROLL)
            self.assertFalse(hasattr(dialogo.lista_voces, "_pintar_skin"))
            self.assertEqual(
                dialogo.lista_voces.GetString(0),
                "Ana con un nombre largo, femenina, español (España), "
                "sin instalar")

    def test_dos_voces_elegidas_se_distinguen_con_el_dibujo_de_filas(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste manda el dibujo de Windows")
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana", "es-ES"), _voz("Bruno", "es-ES"),
                            _voz("Carla", "es-ES")])
        dialogo = self._dialogo(paquetes=(paquete,))
        dialogo.Show()
        try:
            wx.Yield()
            dialogo.Layout()
            _elegir_voces(dialogo, 2)
            self.assertEqual(
                list(dialogo.lista_voces.GetSelections()), [0, 2])
            imagen = capturar(dialogo.lista_voces)
            for indice in (0, 1, 2):
                rect = skin_listas._rect_fila(dialogo.lista_voces, indice)
                zona = (0, rect.top, imagen.GetWidth(), rect.bottom)
                if indice in (0, 2):
                    self.assertTrue(
                        _tiene_color(imagen, tema._T.chosen_idle, zona),
                        f"fila {indice} sin fondo elegido")
                else:
                    self.assertFalse(
                        _tiene_color(imagen, tema._T.chosen_idle, zona),
                        f"fila {indice} con fondo elegido")
        finally:
            dialogo.Hide()


class TestP5SinVoces(BaseVentana):

    def test_p5_sin_voces_oculta_detalles_y_voces_dice_su_papel(self):
        for hilo, texto_motor in (
                (HiloQuieto, voces_disponibles.texto_vacio(True, False, False)),
                (HiloInmediato, voces_disponibles.texto_vacio(False, False, False))):
            with self.subTest(hilo=hilo.__name__):
                dialogo = self._dialogo(hilo=hilo)
                self.assertFalse(dialogo.txt_detalles.IsShown())
                self.assertFalse(dialogo.rotulo_detalles.IsShown())
                self.assertNotIn(dialogo.txt_detalles, _enfocables(dialogo))
                self.assertEqual(dialogo.lista_motores.GetString(0), texto_motor)
                self.assertEqual(
                    dialogo.lista_voces.GetString(0),
                    "Aquí aparecen las voces del motor elegido.")

    def test_p5_busqueda_sin_resultados_usa_el_texto_de_hoy_y_oculta_detalles(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana", "es-ES", "female")])
        dialogo = self._dialogo(paquetes=(paquete,))
        self.assertTrue(dialogo.txt_detalles.IsShown())
        dialogo.txt_buscar.SetValue("zzz")
        dialogo._al_buscar(None)
        self.assertEqual(
            dialogo.lista_voces.GetString(0),
            voces_disponibles.texto_vacio_con_busqueda("zzz"))
        self.assertFalse(dialogo.txt_detalles.IsShown())
        self.assertNotIn(dialogo.txt_detalles, _enfocables(dialogo))
        dialogo.txt_buscar.ChangeValue("")
        dialogo._al_buscar(None)
        self.assertTrue(dialogo.txt_detalles.IsShown())

    def test_p5_si_detalles_se_oculta_con_el_foco_pasa_a_voces(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana", "es-ES", "female")])
        dialogo = self._dialogo(paquetes=(paquete,))
        dialogo.Show()
        try:
            dialogo.txt_detalles.SetFocus()
            wx.Yield()
            self.assertIs(wx.Window.FindFocus(), dialogo.txt_detalles)
            dialogo.txt_buscar.SetValue("zzz")
            dialogo._al_buscar(None)
            wx.Yield()
            self.assertFalse(dialogo.txt_detalles.IsShown())
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        finally:
            dialogo.Hide()


class TestP6Reintentar(BaseVentana):

    def test_p6_reintentar_nace_despues_de_motores_y_sin_fallo_no_existe(self):
        for hilo in (HiloQuieto, HiloInmediato):
            with self.subTest(hilo=hilo.__name__):
                dialogo = self._dialogo(hilo=hilo)
                hijos = dialogo.GetChildren()
                self.assertEqual(hijos.index(dialogo.btn_reintentar),
                                 hijos.index(dialogo.lista_motores) + 1)
                self.assertEqual(dialogo.btn_reintentar.GetName(), "Reintentar")
                dialogo.Show()
                try:
                    wx.Yield()
                    self.assertFalse(dialogo.btn_reintentar.IsShown())
                    self.assertNotIn(dialogo.btn_reintentar,
                                     _enfocables(dialogo))
                    self.assertFalse(dialogo.txt_detalles.IsShown())
                finally:
                    dialogo.Hide()

    def test_p6_fallo_muestra_reintentar_y_cambia_el_texto_del_motor(self):
        dialogo = self._dialogo(fallo=OSError("sin red"))
        self.assertTrue(dialogo.btn_reintentar.IsShown())
        self.assertEqual(
            [control.GetName() for control in _enfocables(dialogo)],
            ["Idioma", "Motor de voz", "Reintentar", "Buscar voz", "Voces",
             "Instalar", "Usar esta voz", "Actualizar",
             "Vista previa de voz", "Eliminar", "Cerrar"])
        self.assertTrue(dialogo.lista_motores.GetString(0).endswith(
            "Comprueba la conexión y usa Reintentar."))

    def test_p6_reintentar_carga_y_no_lanza_dos_cargas(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ana", "es-ES", "female")])
        dialogo = self._dialogo(fallo=OSError("sin red"))
        fabrica = HiloPendiente()
        self._parchear(voces_ventana.diagnostico, "crear_hilo", fabrica)
        self.pedir.side_effect = None
        self.pedir.return_value = _catalogo(paquete)
        dialogo.Show()
        try:
            dialogo.btn_reintentar.SetFocus()
            dialogo._al_reintentar(None)
            self.assertFalse(dialogo.btn_reintentar.IsShown())
            self.assertEqual(
                dialogo.lista_motores.GetString(0),
                voces_disponibles.texto_vacio(True, False, False))
            self.assertEqual(
                dialogo.lista_voces.GetString(0),
                "Aquí aparecen las voces del motor elegido.")
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_motores)
            self.assertEqual(len(fabrica.llamadas), 1)
            dialogo._leer_catalogo()
            self.assertEqual(len(fabrica.llamadas), 1)
            self.anuncios.reset_mock()
            fabrica.llamadas[0]()
            self.assertEqual(
                [dialogo.lista_voces.GetString(i)
                 for i in range(dialogo.lista_voces.GetCount())],
                ["Ana, femenina, español (España), sin instalar"])
            self.anuncios.assert_called_with("1 voz")
            self.assertFalse(dialogo.btn_reintentar.IsShown())
            self.assertTrue(dialogo.txt_detalles.IsShown())
        finally:
            dialogo.Hide()

    def test_p6_reintentar_que_vuelve_a_fallar_muestra_el_boton_y_avisa(self):
        dialogo = self._dialogo(fallo=OSError("sin red"))
        fabrica = HiloPendiente()
        self._parchear(voces_ventana.diagnostico, "crear_hilo", fabrica)
        self.pedir.side_effect = OSError("sigue sin red")
        dialogo.Show()
        try:
            dialogo._al_reintentar(None)
            self.assertFalse(dialogo.btn_reintentar.IsShown())
            self.assertEqual(
                dialogo.lista_motores.GetString(0),
                voces_disponibles.texto_vacio(True, False, False))
            fabrica.llamadas[0]()
            self.assertTrue(dialogo.btn_reintentar.IsShown())
            self.assertEqual(self.avisar.call_count, 2)
            self.assertIn("sigue sin red", self.avisar.call_args.args[1])
            self.assertEqual(self.sonido.call_count, 2)
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_motores)
            self.assertTrue(dialogo.lista_motores.GetString(0).endswith(
                "Comprueba la conexión y usa Reintentar."))
        finally:
            dialogo.Hide()


class TestInstalarYActualizar(BaseVentana):

    def _paquete_base(self, version=1):
        return _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                        [_voz("Davefx", "es-ES")], version=version)

    def _preparar_instalacion(self, dialogo, resultado, actualizar=True):
        def instalar(paquete, aviso=None, cancelar=None):
            self.instalados.fichas = [dict(paquete, instalado=(
                "2026-11-14T12:00:00-03:00"))]
            if aviso is not None:
                aviso(10)
            return resultado
        self.instalar = self._parchear(
            voces_ventana.paquetes_instalacion, "instalar",
            mock.Mock(side_effect=instalar))
        self._parchear(voces_ventana, "VentanaEspera", EsperaFalsa)
        return dialogo

    def test_instalar_llama_y_al_terminar_la_fila_queda_instalada(self):
        paquete = self._paquete_base()
        dialogo = self._dialogo(paquetes=(paquete,))
        self._preparar_instalacion(
            dialogo, paquetes_instalacion.ResultadoInstalacion(
                True, "paquete instalado"))
        dialogo._voces.ejecutar("instalar")
        self.instalar.assert_called_once()
        self.assertEqual(self.instalar.call_args.args[0], paquete)
        self.assertIn("instalado", dialogo.lista_voces.GetString(0))
        self.assertEqual(EsperaFalsa.instancias[-1].final,
                         "Instalación completada: Piper Davefx.")
        self.assertEqual(self.sonido.call_args_list, [mock.call("listo")])

    def test_instalar_varias_voces_agrupa_por_paquete(self):
        fon = _paquete("phonon-es", "phonon", "Phonon", "es",
                       [_voz("Noa", "es-ES"), _voz("Marc", "es-ES")])
        a = _paquete("piper-a", "piper", "Piper A", "es-ES", [_voz("Ana", "es-ES")])
        b = _paquete("piper-b", "piper", "Piper B", "es-ES", [_voz("Bruno", "es-ES")])
        for paquetes, esperados in (
                ((fon,), ["phonon-es"]), ((a, b), ["piper-a", "piper-b"])):
            with self.subTest(esperados=esperados):
                instalados = []
                def instalar(paquete, aviso=None, cancelar=None):
                    instalados.append(paquete["id"])
                    return paquetes_instalacion.ResultadoInstalacion(True, "ok")
                self._parchear(voces_ventana.paquetes_instalacion, "instalar",
                               mock.Mock(side_effect=instalar))
                self._parchear(voces_ventana, "VentanaEspera", EsperaFalsa)
                dialogo = self._dialogo(paquetes=paquetes)
                _elegir_voces(dialogo, 0, 1)
                dialogo._voces.ejecutar("instalar")
                self.assertEqual(instalados, esperados)

    def test_instalar_con_ya_instalado_no_llama(self):
        paquete = self._paquete_base()
        instalado = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(paquetes=(paquete,), instalados=(instalado,))
        instalar = self._parchear(
            voces_ventana.paquetes_instalacion, "instalar", mock.Mock())
        dialogo._voces.ejecutar("instalar")
        instalar.assert_not_called()
        self.anuncios.assert_called_with("Piper Davefx ya está instalado.")

    def test_actualizar_sin_actualizacion_no_llama(self):
        paquete = self._paquete_base()
        instalado = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(paquetes=(paquete,), instalados=(instalado,))
        instalar = self._parchear(
            voces_ventana.paquetes_instalacion, "instalar", mock.Mock())
        dialogo._voces.ejecutar("actualizar")
        instalar.assert_not_called()
        self.anuncios.assert_called_with(
            "No hay actualización disponible para Piper Davefx.")

    def test_actualizar_con_version_nueva_llama(self):
        instalado = self._paquete_base()
        nuevo = self._paquete_base(version=2)
        ficha = dict(instalado, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(paquetes=(nuevo,), instalados=(ficha,))
        self._preparar_instalacion(
            dialogo, paquetes_instalacion.ResultadoInstalacion(
                True, "paquete instalado"))
        dialogo._voces.ejecutar("actualizar")
        self.instalar.assert_called_once()
        self.assertEqual(EsperaFalsa.instancias[-1].final,
                         "Actualización completada: Piper Davefx.")

    def test_el_texto_cambia_al_cruzar_una_decena(self):
        dialogo = self._dialogo()
        espera = EsperaFalsa(None, "t", "t")
        dialogo._espera = espera
        dialogo._ultimo_porcentaje = None
        dialogo._aviso_porcentaje(0, "Piper Davefx")
        espera.estados.clear()
        dialogo._aviso_porcentaje(9, "Piper Davefx")
        self.assertEqual(espera.estados, [])
        dialogo._aviso_porcentaje(10, "Piper Davefx")
        dialogo._aviso_porcentaje(15, "Piper Davefx")
        dialogo._aviso_porcentaje(20, "Piper Davefx")
        self.assertEqual(
            espera.estados,
            ["Descargando Piper Davefx: 10 por ciento",
             "Descargando Piper Davefx: 20 por ciento"])


class TestEliminar(BaseVentana):

    def _con_instalado(self, en_catalogo=True):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        ficha = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        paquetes = (paquete,) if en_catalogo else ()
        return self._dialogo(paquetes=paquetes, instalados=(ficha,))

    def test_cancelar_no_llama_a_borrar(self):
        dialogo = self._con_instalado()
        preguntar = self._parchear(
            voces_ventana.confirmar, "preguntar", mock.Mock(return_value=False))
        borrar = self._borrar_falso()
        dialogo._eliminar_voces()
        self.assertFalse(borrar.called)
        self.assertEqual(preguntar.call_args.kwargs["predeterminado_si"], False)

    def test_eliminar_llama_a_borrar_y_anuncia(self):
        dialogo = self._con_instalado(en_catalogo=False)
        self._parchear(voces_ventana.confirmar, "preguntar",
                       mock.Mock(return_value=True))

        borrar = self._borrar_falso()
        dialogo._eliminar_voces()
        borrar.assert_called_once_with("piper-davefx", "voz")
        self.anuncios.assert_called_with("Paquete eliminado: Piper Davefx.")
        self.assertEqual(dialogo.lista_voces.GetString(0),
                         "Aquí aparecen las voces del motor elegido.")

    def test_eliminar_varias_pide_una_sola_confirmacion(self):
        dialogo = self._dos_piper(("piper-a", "piper-b"))
        preguntar = self._parchear(voces_ventana.confirmar, "preguntar",
                                   mock.Mock(return_value=True))
        borrar = self._borrar_falso()
        _elegir_voces(dialogo, 0, 1)
        dialogo._eliminar_voces()
        self.assertEqual([llamada.args[0] for llamada in borrar.call_args_list],
                         ["piper-a", "piper-b"])
        self.assertIn("2 paquetes de voces", preguntar.call_args.args[1])
        self.anuncios.assert_any_call("2 paquetes eliminados.")

    def test_si_sigue_en_el_catalogo_la_fila_queda_sin_instalar(self):
        dialogo = self._con_instalado(en_catalogo=True)
        self._parchear(voces_ventana.confirmar, "preguntar",
                       mock.Mock(return_value=True))

        def borrar(_identificador, _tipo):
            self.instalados.fichas = []
            return paquetes_instalacion.ResultadoInstalacion(
                True, "paquete borrado")
        self._parchear(voces_ventana.paquetes_instalacion, "borrar",
                       mock.Mock(side_effect=borrar))
        dialogo._eliminar_voces()
        self.assertIn("sin instalar", dialogo.lista_voces.GetString(0))


class TestFalloYVistaPrevia(BaseVentana):

    def test_catalogo_que_falla_muestra_lo_instalado(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        ficha = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(instalados=(ficha,),
                                fallo=OSError("sin conexión"))
        self.assertEqual(dialogo.lista_voces.GetCount(), 1)
        self.assertIn("instalado", dialogo.lista_voces.GetString(0))
        self.avisar.assert_called_once()
        self.assertIn("sin conexión", self.avisar.call_args.args[1])
        self.sonido.assert_called_with("error")

    def test_vista_previa_reproduce_la_muestra(self):
        paquete = _paquete(
            "piper-davefx", "piper", "Piper Davefx", "es-ES",
            [_voz("Davefx", "es-ES", muestra="https://ejemplo.test/davefx.mp3")])
        dialogo = self._dialogo(paquetes=(paquete,))
        reproducir = self._parchear(
            voces_ventana.muestra_voz, "reproducir", mock.Mock())
        dialogo._voces.ejecutar("previa")
        reproducir.assert_called_once_with("https://ejemplo.test/davefx.mp3")

    def test_sin_muestra_lo_anuncia(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        dialogo = self._dialogo(paquetes=(paquete,))
        dialogo._voces.ejecutar("previa")
        self.anuncios.assert_called_with("Esta voz no tiene vista previa.")

    def test_si_libvlc_falla_muestra_el_motivo(self):
        paquete = _paquete(
            "piper-davefx", "piper", "Piper Davefx", "es-ES",
            [_voz("Davefx", "es-ES", muestra="https://ejemplo.test/davefx.mp3")])
        dialogo = self._dialogo(paquetes=(paquete,))
        self._parchear(voces_ventana.muestra_voz, "reproducir",
                       mock.Mock(side_effect=RuntimeError("sin libVLC")))
        dialogo._vista_previa()
        self.avisar.assert_called_once()
        self.assertIn("sin libVLC", self.avisar.call_args.args[1])


class _EsperaReal(VentanaEspera):
    """La espera de verdad, que deja anotado lo que muestra al terminar."""

    datos = {}
    accion = "cerrar"
    instancias = []
    eventos = []

    @classmethod
    def preparar(cls, accion="cerrar"):
        cls.datos = {}
        cls.accion = accion
        cls.instancias = []
        cls.eventos.clear()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _EsperaReal.instancias.append(self)
        self._reloj = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._revisar, self._reloj)
        self._reloj.Start(50)
        self._limite = time.monotonic() + 8.0

    def Destroy(self):
        _EsperaReal.eventos.append("espera_cerrada")
        return super().Destroy()

    def _revisar(self, _evento=None):
        if not self._terminada:
            if time.monotonic() < self._limite:
                return
            self._reloj.Stop()
            self.EndModal(wx.ID_CANCEL)
            return
        self._reloj.Stop()
        foco = wx.Window.FindFocus()
        ofrece = (self._btn_usar is not None
                  and self._btn_usar.IsShown())
        _EsperaReal.datos.update({
            "texto": self.txt_estado.GetValue(),
            "ofrece": ofrece,
            "etiqueta_usar": (self._btn_usar.GetLabel()
                              if self._btn_usar is not None else None),
            "etiqueta_cerrar": (self._btn.GetLabel()
                                if self._btn is not None else None),
            "foco_en_usar": ofrece and foco is self._btn_usar,
            "foco_en_cerrar": self._btn is not None and foco is self._btn,
        })
        try:
            if _EsperaReal.accion == "usar" and ofrece:
                self._al_usar_uso(None)
            elif self._btn is not None:
                self._al_boton(None)
            else:
                self.EndModal(wx.ID_CANCEL)
        except RuntimeError:
            pass


class TestUsarVoz(BaseVentana):

    def setUp(self):
        super().setUp()
        self.listar = self._parchear(
            motores, "listar_voces",
            mock.Mock(side_effect=lambda motor: {
                "piper": ["Voz vieja, español (España)",
                          "Ana, español (España)",
                          "Bruno, español (España)"],
                "sapi": ["Dalia, femenina, español (México)"],
                "phonon": ["Noa, español (España)"],
            }.get(motor, [])))
        self.motivo = self._parchear(
            motores, "motivo_no_disponible", mock.Mock(return_value=""))
        self._parchear(ventana_espera, "anunciar", mock.Mock())

    def _instalado(self, *voces, proveedor="piper"):
        paquete = _paquete(
            "piper-a", proveedor, "Piper A", "es-ES",
            [_voz(nombre, "es-ES") for nombre in voces or ("Ana",)])
        return paquete, dict(paquete, instalado="2026-11-14T12:00:00-03:00")

    def test_p1_boton_usa_voz_resuelta_no_cierra_y_enfoca_la_lista(self):
        paquete, ficha = self._instalado("Ana")
        al_usar = mock.Mock(
            return_value="Voz principal: Ana, español (España)")
        dialogo = self._dialogo(
            paquetes=(paquete,), instalados=(ficha,), al_usar=al_usar)
        dialogo.Show()
        try:
            _elegir_voces(dialogo, 0)
            dialogo.lista_voces.SetFocus()
            wx.Yield()
            self.assertTrue(dialogo.btn_usar.IsEnabled())
            self.anuncios.reset_mock()
            self._pulsar(dialogo.btn_usar)
            al_usar.assert_called_once_with(
                "piper", "Ana, español (España)")
            self.anuncios.assert_called_once_with(
                "Voz principal: Ana, español (España)")
            self.assertIn(mock.call("listo"), self.sonido.call_args_list)
            self.assertTrue(dialogo.IsShown())
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
            self.assertEqual(dialogo._voces.indice(), 0)
        finally:
            dialogo.Hide()

    def test_p1_menu_de_aplicaciones_tiene_las_cinco_acciones(self):
        from guyrapu.ui.preferencias_comun import letra_de_acceso
        paquete, ficha = self._instalado("Ana")
        dialogo = self._dialogo(
            paquetes=(paquete,), instalados=(ficha,))
        acciones = dialogo._voces._acciones
        self.assertEqual(
            [accion.clave for accion in acciones],
            ["usar", "instalar", "actualizar", "previa", "eliminar"])
        etiquetas = [accion.etiqueta for accion in acciones]
        letras = [letra_de_acceso(etiqueta).lower()
                  for etiqueta in etiquetas]
        self.assertEqual(len(letras), len(set(letras)), etiquetas)
        previa = next(a for a in acciones if a.clave == "previa")
        self.assertEqual(previa.tecla, "intro")

    def test_boton_usar_sin_voces_usa_el_texto_de_la_ventana(self):
        dialogo = self._dialogo()
        dialogo.Show()
        try:
            dialogo._texto_vacio_voces = lambda: "Vacío de la ventana."
            self.anuncios.reset_mock()
            self.sonido.reset_mock()
            self._pulsar(dialogo.btn_usar)
            self.anuncios.assert_called_once_with("Vacío de la ventana.")
            self.assertIn(mock.call("error"), self.sonido.call_args_list)
        finally:
            dialogo.Hide()

    def test_p6_sin_instalar_varias_o_sin_motor_no_cambia_nada(self):
        paquete, ficha = self._instalado("Ana")
        al_usar = mock.Mock(return_value="Voz principal: Ana")
        dialogo = self._dialogo(
            paquetes=(paquete,), al_usar=al_usar)
        dialogo.Show()
        try:
            _elegir_voces(dialogo, 0)
            self.anuncios.reset_mock()
            self._pulsar(dialogo.btn_usar)
            al_usar.assert_not_called()
            self.anuncios.assert_called_once_with(
                "Piper A no está instalado.")
            self.assertIn(mock.call("error"), self.sonido.call_args_list)
            self.assertTrue(dialogo.btn_usar.IsEnabled())
        finally:
            dialogo.Hide()

        paquete2, ficha2 = self._instalado("Ana", "Bruno")
        dialogo = self._dialogo(
            paquetes=(paquete2,), instalados=(ficha2,), al_usar=al_usar)
        dialogo.Show()
        try:
            _elegir_voces(dialogo, 0, 1)
            self.anuncios.reset_mock()
            self._pulsar(dialogo.btn_usar)
            al_usar.assert_not_called()
            self.anuncios.assert_called_once_with(
                "Elige un solo elemento para esta acción.")
            self.assertIn(mock.call("error"), self.sonido.call_args_list)
            self.assertTrue(dialogo.btn_usar.IsEnabled())
        finally:
            dialogo.Hide()

        fon = _paquete(
            "phonon-es", "phonon", "Phonon español", "es-ES",
            [_voz("Noa", "es-ES")])
        ficha_fon = dict(fon, instalado="2026-11-14T12:00:00-03:00")
        motivo = ("El procesador de este equipo no admite las voces de "
                  "Phonon.")
        self.motivo.side_effect = (
            lambda motor: motivo if motor == "phonon" else "")
        dialogo = self._dialogo(
            paquetes=(fon,), instalados=(ficha_fon,), al_usar=al_usar)
        dialogo.Show()
        try:
            _elegir_voces(dialogo, 0)
            self.anuncios.reset_mock()
            self._pulsar(dialogo.btn_usar)
            al_usar.assert_not_called()
            self.anuncios.assert_called_once_with(motivo)
            self.assertIn(mock.call("error"), self.sonido.call_args_list)
            self.assertTrue(dialogo.btn_usar.IsEnabled())
        finally:
            dialogo.Hide()

    def _instalar_con_espera(self, paquetes, resultado, accion="instalar",
                              al_usar=None, al_preparar=None):
        dialogo = self._dialogo(
            paquetes=paquetes, al_usar=al_usar)
        _EsperaReal.preparar("usar" if resultado.correcta else "cerrar")
        self._parchear(voces_ventana, "VentanaEspera", _EsperaReal)
        relacionados = {p["id"]: p for p in paquetes}

        def instalar(paquete, aviso=None, cancelar=None):
            if resultado.correcta:
                self.instalados.fichas = [
                    ficha for ficha in self.instalados.fichas
                    if ficha.get("id") != paquete.get("id")]
                self.instalados.fichas.append(dict(
                    paquete, instalado="2026-11-14T12:00:00-03:00"))
            return resultado

        self._parchear(voces_ventana.paquetes_instalacion, "instalar",
                       mock.Mock(side_effect=instalar))
        if al_preparar is not None:
            al_preparar(dialogo)
        dialogo.Show()
        _elegir_voces(dialogo, *range(len(relacionados)))
        self.anuncios.reset_mock()
        dialogo._voces.ejecutar(accion)
        wx.Yield()
        return dialogo

    def test_al_usar_en_la_espera_primero_cierra_rehace_y_enfoca(self):
        paquete, _ficha = self._instalado("Ana")
        al_usar = mock.Mock(
            return_value="Voz principal: Ana, español (España)")
        eventos = _EsperaReal.eventos

        def preparar(dialogo):
            original = dialogo._rehacer

            def rehacer(*args, **kwargs):
                eventos.append("listas")
                return original(*args, **kwargs)

            dialogo._rehacer = rehacer

            def anunciar(texto):
                eventos.append((
                    "anuncio", texto, dialogo._espera is None,
                    wx.Window.FindFocus() is dialogo.lista_voces,
                    bool(dialogo._filtradas)
                    and dialogo._filtradas[dialogo._voces.indice()]
                    .paquete.instalado is not None))

            self.anuncios.side_effect = anunciar

        dialogo = self._instalar_con_espera(
            (paquete,), paquetes_instalacion.ResultadoInstalacion(
                True, "instalado"), al_usar=al_usar,
            al_preparar=preparar)
        anuncios = [i for i, evento in enumerate(eventos)
                    if isinstance(evento, tuple) and evento[0] == "anuncio"]
        self.assertEqual(len(anuncios), 1, eventos)
        indice = anuncios[0]
        self.assertIn("espera_cerrada", eventos[:indice])
        self.assertIn("listas", eventos[:indice])
        _tipo, texto, cerrada, foco_lista, instalada = eventos[indice]
        self.assertEqual(texto, "Voz principal: Ana, español (España)")
        self.assertTrue(cerrada)
        self.assertTrue(foco_lista)
        self.assertTrue(instalada)
        al_usar.assert_called_once_with("piper", "Ana, español (España)")
        self.assertEqual(self.anuncios.call_count, 1)
        self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        self.assertEqual(dialogo._voces.indice(), 0)

    def test_p2_con_un_paquete_bien_ofrece_usar_y_lo_usa(self):
        paquete, _ficha = self._instalado("Ana")
        al_usar = mock.Mock(
            return_value="Voz principal: Ana, español (España)")
        dialogo = self._instalar_con_espera(
            (paquete,), paquetes_instalacion.ResultadoInstalacion(
                True, "instalado"), al_usar=al_usar)
        self.assertTrue(_EsperaReal.datos["ofrece"])
        self.assertEqual(_EsperaReal.datos["etiqueta_usar"],
                         "&Usar esta voz")
        self.assertEqual(_EsperaReal.datos["etiqueta_cerrar"], "&Cerrar")
        self.assertTrue(_EsperaReal.datos["foco_en_usar"])
        al_usar.assert_called_once_with("piper", "Ana, español (España)")
        self.assertEqual(self.anuncios.call_count, 1)
        self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        self.assertEqual(dialogo._voces.indice(), 0)

    def test_p2_con_dos_paquetes_no_ofrece_usar(self):
        a, _ = self._instalado("Ana")
        b = _paquete("piper-b", "piper", "Piper Bruno", "es-ES",
                     [_voz("Bruno", "es-ES")])
        al_usar = mock.Mock()
        self._instalar_con_espera(
            (a, b), paquetes_instalacion.ResultadoInstalacion(
                True, "instalados"), al_usar=al_usar)
        self.assertFalse(_EsperaReal.datos["ofrece"])
        self.assertTrue(_EsperaReal.datos["foco_en_cerrar"])
        al_usar.assert_not_called()

    def test_p2_con_fallo_o_cancelada_no_ofrece_usar(self):
        paquete, _ = self._instalado("Ana")
        casos = (
            paquetes_instalacion.ResultadoInstalacion(False, "sin red"),
            paquetes_instalacion.ResultadoInstalacion(
                False, "cancelada", cancelada=True),
        )
        for resultado in casos:
            with self.subTest(cancelada=resultado.cancelada):
                al_usar = mock.Mock()
                self._instalar_con_espera(
                    (paquete,), resultado, al_usar=al_usar)
                self.assertFalse(_EsperaReal.datos["ofrece"])
                self.assertTrue(_EsperaReal.datos["foco_en_cerrar"])
                al_usar.assert_not_called()


class TestUsarVozDesdeElMenu(BaseVentana):

    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self._parchear(
            motores, "listar_voces",
            mock.Mock(side_effect=lambda motor: [
                "Ana, español (España)"] if motor == "piper"
                else ["Voz vieja, español (España)"]))
        self.frame = gui.VentanaPrincipal.__new__(gui.VentanaPrincipal)
        self.frame._config = config.cargar_configuracion()
        self.frame._config.update({
            "motor": "sapi", "voz": "Voz vieja, español (España)",
            "velocidad_voz": 70, "volumen": 0.8, "tono": 40,
            "motor_secundaria": "sapi",
            "voz_secundaria": "Voz vieja, español (España)"})
        self.frame._conectado = False
        self.frame._voz_idx = 0
        self.frame._voces_menu = ["Voz vieja, español (España)"]
        self.frame.lb_chat = mock.Mock()
        self.frame._rep_panel = mock.Mock()
        for metodo in ("_build_menubar", "poblar_voces", "_aplicar_voz",
                       "_sincronizar_checks", "_set_conectado_ui",
                       "_actualizar_estado_online", "set_metadatos_visible",
                       "_actualizar_vigilante_obs"):
            setattr(self.frame, metodo, mock.Mock())
        self.frame._chat_acciones = mock.Mock()
        self.frame.chat_vivo = mock.Mock()
        self.frame.chat_vivo.reconstruir = mock.Mock()
        self.frame._worker = mock.Mock()
        self.frame._worker.motor_activo.return_value = "sapi"

    def test_p3_desde_el_menu_guarda_motor_y_voz_y_aplica_una_vez(self):
        paquete = _paquete(
            "piper-a", "piper", "Piper A", "es-ES",
            [_voz("Ana", "es-ES")])
        ficha = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        with mock.patch.object(voces_ventana, "abrir") as abrir:
            abrir_ventanas.voces(self.frame)
        args, kwargs = abrir.call_args
        self.assertIs(args[0], self.frame)
        al_usar = kwargs["al_usar"]
        dialogo = self._dialogo(
            paquetes=(paquete,), instalados=(ficha,), al_usar=al_usar)
        dialogo.Show()
        try:
            _elegir_voces(dialogo, 0)
            with mock.patch.object(
                    gui_aplicar_preferencias, "aplicar_cambios",
                    wraps=gui_aplicar_preferencias.aplicar_cambios) as aplicar:
                self._pulsar(dialogo.btn_usar)
        finally:
            dialogo.Hide()
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(self.ruta / "config.ini", encoding="utf-8")
        self.assertEqual(parser.get("voz", "motor"), "piper")
        self.assertEqual(parser.get("voz", "voz"), "Ana, español (España)")
        self.assertEqual(self.frame._config["motor"], "piper")
        self.assertEqual(self.frame._config["voz"],
                         "Ana, español (España)")
        self.assertEqual(self.frame._config["velocidad_voz"], 70)
        self.assertEqual(self.frame._config["tono"], 40)
        self.assertEqual(self.frame._config["motor_secundaria"], "sapi")
        self.assertEqual(self.frame._config["voz_secundaria"],
                         "Voz vieja, español (España)")
        self.assertEqual(aplicar.call_count, 1)
        self.frame._worker.cambiar_motor.assert_called_once_with(
            "piper", "Ana, español (España)")


class TestLetrasEnIngles(BaseVentana):

    def test_la_ventana_no_repite_letras_en_ingles(self):
        with ingles():
            paquete = _paquete("piper-davefx", "piper", "Piper Davefx",
                               "es-ES", [_voz("Davefx", "es-ES")])
            dialogo = self._dialogo(paquetes=(paquete,), idioma="en")
            self.assertEqual(letras_repetidas(dialogo), {})

    def test_los_textos_nuevos_se_traducen_al_ingles(self):
        with ingles():
            paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                               [_voz("Ana", "es-ES")])
            ficha = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
            dialogo = self._dialogo(paquetes=(paquete,), instalados=(ficha,),
                                    idioma="en")
            self.assertEqual(dialogo.btn_usar.GetName(), "Use this voice")
            self.assertIn("&", dialogo.btn_usar.GetLabel())
            viejo = _paquete("piper-b", "piper", "Piper B", "es-ES",
                             [_voz("Bruno", "es-ES", "male")], version=1)
            nuevo = dict(viejo, version=2)
            ficha = dict(viejo, instalado="2026-11-14T12:00:00-03:00")
            dialogo = self._dialogo(paquetes=(nuevo,), instalados=(ficha,),
                                    idioma="en")
            self.assertEqual(dialogo.btn_reintentar.GetName(), "Retry")
            fila = skin_filas.funcion(dialogo.lista_voces)(0)
            self.assertEqual((fila.nota, fila.detalle),
                             ("Update available", "Male, Spanish (Spain)"))
            instalado = _paquete("piper-c", "piper", "Piper C", "es-ES",
                                 [_voz("Carla", "es-ES", "female")])
            ficha_inst = dict(instalado,
                              instalado="2026-11-14T12:00:00-03:00")
            dialogo = self._dialogo(paquetes=(instalado,),
                                    instalados=(ficha_inst,), idioma="en")
            self.assertEqual(
                skin_filas.funcion(dialogo.lista_voces)(0).nota, "Installed")
            dialogo = self._dialogo(fallo=OSError("sin red"), idioma="en")
            self.assertEqual(
                dialogo.lista_voces.GetString(0),
                "Voices of the chosen engine appear here.")
            self.assertTrue(dialogo.lista_motores.GetString(0).endswith(
                "Check your connection and use Retry."))


if __name__ == "__main__":
    unittest.main()
