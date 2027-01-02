# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cuadro de diseños de escena, sin conectar con OBS."""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import idioma
from guyrapu.obs import (catalogo_disenos, disenos_escena, disenos_fabrica,
                         disenos_guardados, disposiciones_propias)
from guyrapu.obs.fuente_chat import NOMBRE_FUENTE
from guyrapu.ui import disenos_nombres
from guyrapu.ui import escena_disenos
from guyrapu.ui import escena_disenos_listas
from guyrapu.ui import escena_disenos_opciones
from guyrapu.ui import formulario
from guyrapu.ui import paleta
from guyrapu.ui import tema
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _fuentes():
    return [
        disenos_escena.Fuente("Juego", "otra", 1600, 900),
        disenos_escena.Fuente("Cámara", "camara", 1280, 720),
        disenos_escena.Fuente(NOMBRE_FUENTE, "chat", 460, 620),
    ]


def _textos(ventana):
    """Los rótulos de texto de la ventana, en el orden en que se crearon."""
    for hijo in ventana.GetChildren():
        if isinstance(hijo, wx.StaticText):
            yield hijo
        yield from _textos(hijo)


def _disposicion(escena="Principal"):
    return {"escena": escena, "ancho": 1600, "alto": 900, "fuentes": []}


def _indice(clave):
    return next(indice for indice, fabrica
                in enumerate(disenos_fabrica.FABRICA)
                if fabrica.clave == clave)


class NombresDeDisenosTest(unittest.TestCase):

    def test_busca_el_guardado_sin_importar_mayusculas(self):
        guardados = [("Uno", None), ("Dos", None)]
        self.assertEqual(disenos_nombres.buscar_guardado(guardados, "dos"), 1)
        self.assertIsNone(
            disenos_nombres.buscar_guardado(guardados, "tres"))


class DisenoEscenaDialogTest(unittest.TestCase):

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = redirigir_rutas(Path(self.temporal.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self.anuncios = []
        aviso = mock.patch.object(
            escena_disenos, "anunciar",
            lambda texto, *args, **kwargs: self.anuncios.append(texto))
        aviso.start()
        self.addCleanup(aviso.stop)

    def _dialogo(self, guardados=None, fuentes=None, vertical=False,
                 disposiciones=()):
        dialogo = escena_disenos.DisenoEscenaDialog(
            None, _fuentes() if fuentes is None else fuentes, guardados or [],
            vertical, disposiciones)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _elegir(self, dialogo, indice):
        dialogo.cho_diseno.SetSelection(indice)
        evento = wx.CommandEvent(
            wx.EVT_CHOICE.typeId, dialogo.cho_diseno.GetId())
        dialogo.cho_diseno.GetEventHandler().ProcessEvent(evento)
        wx.SafeYield()

    def test_elegir_un_diseno_acomoda_la_pagina_una_vez_y_no_por_fila(self):
        dialogo = self._dialogo()
        panel = dialogo._panel
        with mock.patch.object(panel, "Layout", wraps=panel.Layout) as acomodar:
            self._elegir(dialogo, _indice("dividida"))
        self.assertLessEqual(acomodar.call_count, 3)

    def test_elegir_un_diseno_abre_y_cierra_el_lugar_de_cada_fila(self):
        dialogo = self._dialogo()
        filas = [fila for fila in dialogo._panel._filas_ajuste.filas
                 if fila.sizer is not None]
        self.assertTrue(filas)
        for clave in ("dividida", "imagen_en_imagen", "pantalla_completa"):
            self._elegir(dialogo, _indice(clave))
            for fila in filas:
                with self.subTest(clave=clave, fila=fila.control.GetName()):
                    self.assertEqual(
                        fila.sizer.IsShown(fila.row_sizer),
                        fila.control.IsShown())

    def _cambiar_chat(self, dialogo, indice):
        dialogo.cho_chat.SetSelection(indice)
        evento = wx.CommandEvent(wx.EVT_CHOICE.typeId, dialogo.cho_chat.GetId())
        dialogo.cho_chat.GetEventHandler().ProcessEvent(evento)
        wx.SafeYield()

    def test_elegir_cada_clase_muestra_solo_sus_controles(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        self.assertTrue(dialogo.cho_principal.IsShown())
        self.assertTrue(dialogo.cho_ajuste_principal.IsShown())
        self.assertTrue(dialogo.cho_secundaria.IsShown())
        self.assertTrue(dialogo.cho_ajuste_secundaria.IsShown())
        self.assertFalse(dialogo.cho_izquierda.IsShown())
        self.assertFalse(dialogo.cho_derecha.IsShown())
        self.assertTrue(dialogo.cho_esquina.IsShown())
        self.assertTrue(dialogo.cho_tamano.IsShown())
        self.assertFalse(dialogo.cho_reparto.IsShown())

        self._elegir(dialogo, _indice("pantalla_completa"))
        self.assertTrue(dialogo.cho_principal.IsShown())
        self.assertFalse(dialogo.cho_secundaria.IsShown())
        self.assertFalse(dialogo.cho_izquierda.IsShown())
        self.assertFalse(dialogo.cho_derecha.IsShown())
        self.assertFalse(dialogo.cho_esquina.IsShown())
        self.assertFalse(dialogo.cho_tamano.IsShown())
        self.assertFalse(dialogo.cho_reparto.IsShown())

        self._elegir(dialogo, _indice("dividida"))
        self.assertFalse(dialogo.cho_principal.IsShown())
        self.assertFalse(dialogo.cho_secundaria.IsShown())
        self.assertTrue(dialogo.cho_izquierda.IsShown())
        self.assertTrue(dialogo.cho_derecha.IsShown())
        self.assertFalse(dialogo.cho_esquina.IsShown())
        self.assertFalse(dialogo.cho_tamano.IsShown())
        self.assertTrue(dialogo.cho_reparto.IsShown())

    def test_el_chat_encima_muestra_su_esquina(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("pantalla_completa"))
        self.assertFalse(dialogo.cho_esquina_chat.IsShown())
        self._cambiar_chat(dialogo, 1)
        self.assertTrue(dialogo.cho_esquina_chat.IsShown())

    def test_al_elegir_completa_los_lugares_con_las_fuentes(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        self.assertEqual(dialogo.cho_principal.GetStringSelection(), "Juego")
        self.assertEqual(dialogo.cho_secundaria.GetStringSelection(), "Cámara")
        self.assertNotIn(NOMBRE_FUENTE, dialogo.cho_principal.GetStrings())

    def test_el_ajuste_ofrece_cubrir(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.cho_ajuste_principal.GetStrings(),
                         ["Automático", "Ajustar", "Cubrir"])

    def test_las_listas_del_cuadro_buscan_y_leen_su_valor(self):
        dialogo = self._dialogo()
        control = dialogo.cho_ajuste_principal
        escena_disenos_listas.seleccionar_valor(
            control, "llenar", escena_disenos_opciones._OPCIONES_AJUSTE)
        self.assertEqual(
            escena_disenos_listas.valor(
                control, escena_disenos_opciones._OPCIONES_AJUSTE), "llenar")
        escena_disenos_listas.seleccionar_valor(
            control, "no-existe", escena_disenos_opciones._OPCIONES_AJUSTE)
        self.assertEqual(
            escena_disenos_listas.valor(
                control, escena_disenos_opciones._OPCIONES_AJUSTE), "")
        escena_disenos_listas.seleccionar_fuente(
            dialogo.cho_principal, "No está")
        self.assertEqual(dialogo.cho_principal.GetSelection(), wx.NOT_FOUND)
        escena_disenos_listas.seleccionar_fondo(dialogo.cho_fondo, "")
        self.assertEqual(dialogo.cho_fondo.GetSelection(), 0)

    def test_los_controles_ajustan_el_diseno(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        dialogo.cho_principal.SetStringSelection("Cámara")
        dialogo.cho_secundaria.SetStringSelection("Juego")
        dialogo.cho_ajuste_principal.SetSelection(2)
        dialogo.cho_ajuste_secundaria.SetSelection(1)
        dialogo.cho_esquina.SetSelection(0)
        dialogo.cho_tamano.SetSelection(2)
        dialogo.cho_chat.SetSelection(1)
        dialogo.cho_esquina_chat.SetSelection(1)
        diseno = dialogo._diseno_actual()
        self.assertEqual((diseno.principal, diseno.secundaria),
                         ("Cámara", "Juego"))
        self.assertEqual(diseno.modos,
                         {"Cámara": "llenar", "Juego": "ajustar"})
        self.assertEqual((diseno.esquina, diseno.tamano),
                         ("superior-izquierda", "grande"))
        self.assertEqual((diseno.chat, diseno.esquina_chat),
                         ("superpuesto", "superior-derecha"))
        self._elegir(dialogo, _indice("dividida"))
        dialogo.cho_reparto.SetSelection(1)
        self.assertEqual(dialogo._diseno_actual().proporcion, "dos_tercios")

    def test_eliminar_es_boton_destructivo(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            dialogo = self._dialogo()
            paleta.pintar_ventana(dialogo)
        self.assertEqual(dialogo.btn_eliminar.GetForegroundColour(),
                         tema._T.red)
        self.assertNotEqual(dialogo.btn_guardar.GetForegroundColour(),
                            tema._T.red)

    def test_con_alto_contraste_eliminar_queda_como_hoy(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            dialogo = self._dialogo()
            paleta.pintar_ventana(dialogo)
        boton = dialogo.btn_eliminar
        self.assertFalse(boton.UseForegroundColour())
        self.assertFalse(boton.UseBackgroundColour())

    def test_aceptar_devuelve_el_nombre_y_el_diseno_completo(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        dialogo.EndModal = mock.Mock()
        dialogo._al_aplicar(None)
        nombre, diseno = dialogo.diseno_elegido()
        self.assertEqual(
            nombre, disenos_fabrica.FABRICA[_indice("imagen_en_imagen")].nombre)
        self.assertEqual((diseno.principal, diseno.secundaria),
                         ("Juego", "Cámara"))
        dialogo.EndModal.assert_called_once_with(wx.ID_OK)

    def test_aceptar_con_una_fuente_repetida_no_cierra_y_enfoca_la_segunda(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("dividida"))
        dialogo.cho_izquierda.SetStringSelection("Juego")
        dialogo.cho_derecha.SetStringSelection("Juego")
        dialogo.EndModal = mock.Mock()
        with mock.patch.object(dialogo.cho_derecha, "SetFocus") as foco:
            dialogo._al_aplicar(None)
        dialogo.EndModal.assert_not_called()
        foco.assert_called_once_with()
        self.assertIn("Juego está en dos lugares. Elige otra.", self.anuncios)
        self.assertIsNone(dialogo.diseno_elegido())

    def test_guardar_y_eliminar_un_diseno_guardado(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        with mock.patch.object(escena_disenos, "_pedir_nombre",
                               return_value="Mi diseño"):
            dialogo._al_guardar(None)
        cargados = disenos_guardados.cargar()
        self.assertEqual([nombre for nombre, _diseno in cargados],
                         ["Mi diseño"])
        self.assertEqual(dialogo.cho_diseno.GetStringSelection(), "Mi diseño")
        self.assertIn("Diseño guardado: Mi diseño", self.anuncios)
        dialogo._al_eliminar(None)
        self.assertEqual(disenos_guardados.cargar(), [])
        self.assertEqual(dialogo.cho_diseno.GetStringSelection(),
                         disenos_fabrica.FABRICA[0].nombre)
        self.assertIn("Diseño eliminado: Mi diseño", self.anuncios)

    def test_un_nombre_de_fabrica_no_se_guarda(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        with mock.patch.object(
                escena_disenos, "_pedir_nombre",
                return_value=disenos_fabrica.FABRICA[
                    _indice("pantalla_completa")].nombre):
            dialogo._al_guardar(None)
        self.assertEqual(disenos_guardados.cargar(), [])
        self.assertIn("Ese nombre es de un diseño de fábrica. Elige otro.",
                      self.anuncios)

    def test_los_disenos_de_fabrica_no_se_eliminan(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        dialogo._al_eliminar(None)
        self.assertIn("Los diseños de fábrica no se eliminan.", self.anuncios)

    def test_elegir_un_diseno_que_pide_mas_fuentes_avisa(self):
        dialogo = self._dialogo(
            fuentes=[disenos_escena.Fuente("Juego", "otra", 1600, 900)])
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        self.assertEqual(
            self.anuncios,
            ["Imagen en imagen necesita 2 fuentes y esta escena tiene 1. "
             "Agrega otra con Agregar fuente."])

    def test_con_cero_fuentes_el_aviso_dice_que_no_hay_ninguna(self):
        dialogo = self._dialogo(fuentes=[
            disenos_escena.Fuente(NOMBRE_FUENTE, "chat", 460, 620)])
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        self.assertEqual(
            self.anuncios,
            ["Imagen en imagen necesita 2 fuentes y esta escena no tiene "
             "ninguna. Agrega una con Agregar fuente."])

    def test_pantalla_completa_sin_fuentes_usa_el_singular(self):
        dialogo = self._dialogo(fuentes=[
            disenos_escena.Fuente(NOMBRE_FUENTE, "chat", 460, 620)])
        self._elegir(dialogo, _indice("pantalla_completa"))
        self.assertEqual(
            self.anuncios,
            ["Pantalla completa necesita una fuente y esta escena no tiene "
             "ninguna. Agrega una con Agregar fuente."])

    def test_aceptar_con_fuentes_faltantes_avisa_y_no_cierra(self):
        dialogo = self._dialogo(
            fuentes=[disenos_escena.Fuente("Juego", "otra", 1600, 900)])
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        self.anuncios.clear()
        dialogo.EndModal = mock.Mock()
        dialogo._al_aplicar(None)
        dialogo.EndModal.assert_not_called()
        self.assertEqual(
            self.anuncios,
            ["Imagen en imagen necesita 2 fuentes y esta escena tiene 1. "
             "Agrega otra con Agregar fuente."])
        self.assertIsNone(dialogo.diseno_elegido())

    def test_aceptar_sin_la_fuente_de_la_esquina_avisa_y_enfoca_ese_lugar(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("imagen_en_imagen"))
        self.anuncios.clear()
        dialogo.EndModal = mock.Mock()
        with mock.patch.object(
                dialogo, "_diseno_actual",
                return_value=disenos_escena.Diseno(
                    clase="imagen_en_imagen", principal="Juego")), \
                mock.patch.object(dialogo.cho_secundaria, "SetFocus") as foco:
            dialogo._al_aplicar(None)
        dialogo.EndModal.assert_not_called()
        foco.assert_called_once_with()
        self.assertEqual(self.anuncios, ["Falta la fuente de la esquina."])
        self.assertIsNone(dialogo.diseno_elegido())

    def test_un_guardado_con_nombre_de_fabrica_sigue_como_guardado(self):
        guardado = disenos_escena.Diseno(
            clase="dividida", izquierda="Juego", derecha="Cámara")
        dialogo = self._dialogo([("Imagen en imagen", guardado)])
        nombres = dialogo.cho_diseno.GetStrings()
        self.assertEqual(nombres.count("Imagen en imagen"), 2)
        self.assertEqual(nombres[-1], "Imagen en imagen")
        self._elegir(dialogo, len(nombres) - 1)
        self.assertEqual(dialogo._diseno_actual().clase, "dividida")
        dialogo.EndModal = mock.Mock()
        dialogo._al_aplicar(None)
        nombre, diseno = dialogo.diseno_elegido()
        self.assertEqual(nombre, "Imagen en imagen")
        self.assertEqual(diseno.clase, "dividida")

    def test_p4_las_disposiciones_van_despues_de_los_guardados(self):
        guardado = disenos_escena.Diseno(clase="pantalla_completa")
        dialogo = self._dialogo(
            [("Mío", guardado)], disposiciones=[("Foto", _disposicion())])
        nombres = dialogo.cho_diseno.GetStrings()
        self.assertEqual(nombres[-2:], ["Mío", "Foto, disposición guardada"])
        self.assertEqual(dialogo._entradas[-1].tipo,
                         catalogo_disenos.DISPOSICION)

    def test_p10_las_opciones_van_en_dos_tarjetas_con_titulo(self):
        dialogo = self._dialogo()
        dialogo.Show()
        wx.SafeYield()
        titulos = [texto.GetLabel() for texto in _textos(dialogo)]
        self.assertIn("Fuentes", titulos)
        self.assertIn("Fondo y chat", titulos)
        self.assertEqual(dialogo.btn_aplicar.GetName(), "Aplicar")
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")

    def test_p10_el_fondo_se_crea_despues_del_reparto(self):
        dialogo = self._dialogo()
        hijos = list(dialogo._panel.GetChildren())
        orden = [dialogo.cho_principal, dialogo.cho_derecha, dialogo.cho_esquina,
                 dialogo.cho_tamano, dialogo.cho_reparto, dialogo.cho_fondo,
                 dialogo.cho_ajuste_fondo, dialogo.cho_chat,
                 dialogo.cho_esquina_chat]
        indices = [hijos.index(control) for control in orden]
        self.assertEqual(indices, sorted(indices))

    def test_p10_con_una_disposicion_se_ocultan_las_dos_tarjetas_y_sus_titulos(
            self):
        dialogo = self._dialogo(disposiciones=[("Foto", _disposicion())])
        dialogo.Show()
        wx.SafeYield()
        self._elegir(dialogo, len(dialogo._entradas) - 1)
        wx.SafeYield()
        for texto in _textos(dialogo):
            if texto.GetLabel() in ("Fuentes", "Fondo y chat"):
                self.assertFalse(texto.IsShown(), texto.GetLabel())
        self._elegir(dialogo, 0)
        wx.SafeYield()
        for texto in _textos(dialogo):
            if texto.GetLabel() in ("Fuentes", "Fondo y chat"):
                self.assertTrue(texto.IsShown(), texto.GetLabel())
        dialogo.Hide()

    def test_p5_con_una_disposicion_elegida_no_quedan_filas_visibles(self):
        dialogo = self._dialogo(disposiciones=[("Foto", _disposicion())])
        self._elegir(dialogo, len(dialogo._entradas) - 1)
        dialogo.Show()
        wx.SafeYield()
        ocultos = (
            dialogo.cho_principal, dialogo.cho_ajuste_principal,
            dialogo.cho_secundaria, dialogo.cho_ajuste_secundaria,
            dialogo.cho_izquierda, dialogo.cho_ajuste_izquierda,
            dialogo.cho_derecha, dialogo.cho_ajuste_derecha,
            dialogo.cho_fondo, dialogo.cho_ajuste_fondo,
            dialogo.cho_esquina, dialogo.cho_tamano, dialogo.cho_reparto,
            dialogo.cho_chat, dialogo.cho_esquina_chat)
        for control in ocultos:
            self.assertFalse(control.IsShownOnScreen(), control.GetName())
        self.assertTrue(dialogo.cho_diseno.IsShownOnScreen())
        self.assertTrue(dialogo.btn_aplicar.IsShownOnScreen())
        dialogo.cho_diseno.SetFocus()
        dialogo.cho_diseno.Navigate()
        self.assertIs(wx.Window.FindFocus(), dialogo.btn_guardar)
        dialogo.Hide()

    def _alto_del_contenido(self, dialogo):
        borde = dialogo.GetSize().height - dialogo.GetClientSize().height
        return min(dialogo.GetSizer().GetMinSize().height,
                   formulario.ALTO_MAXIMO - borde)

    def test_la_disposicion_ajusta_el_alto_y_muestra_la_nota(self):
        dialogo = self._dialogo(disposiciones=[("Foto", _disposicion())])
        dialogo.Show()
        wx.SafeYield()
        dialogo.Layout()
        tamano = dialogo.GetClientSize()
        self._elegir(dialogo, len(dialogo._entradas) - 1)
        dialogo.Layout()
        self.assertEqual(dialogo.GetClientSize().width, tamano.width)
        self.assertLess(dialogo.GetClientSize().height, tamano.height)
        self.assertEqual(dialogo.GetClientSize().height,
                         self._alto_del_contenido(dialogo))
        self.assertEqual(dialogo._panel.GetSize(), dialogo.GetClientSize())
        self.assertTrue(dialogo.nota_disposicion.IsShownOnScreen())
        self._elegir(dialogo, 0)
        dialogo.Layout()
        self.assertFalse(dialogo.nota_disposicion.IsShownOnScreen())
        dialogo.Hide()

    def test_p4_el_alto_sigue_al_contenido_al_cambiar_de_clase_o_chat(self):
        dialogo = self._dialogo(disposiciones=[("Foto", _disposicion())])
        dialogo.Show()
        wx.SafeYield()
        dialogo.Layout()
        ancho = dialogo.GetSize().width
        alto_inicial = dialogo.GetClientSize().height
        self.assertEqual(alto_inicial,
                         self._alto_del_contenido(dialogo))

        self._elegir(dialogo, len(dialogo._entradas) - 1)
        dialogo.Layout()
        alto_disposicion = dialogo.GetClientSize().height
        self.assertEqual(alto_disposicion,
                         self._alto_del_contenido(dialogo))
        self.assertNotEqual(alto_disposicion, alto_inicial)

        self._elegir(dialogo, _indice("imagen_en_imagen"))
        dialogo.Layout()
        alto_imagen = dialogo.GetClientSize().height
        self.assertEqual(alto_imagen, self._alto_del_contenido(dialogo))
        self.assertNotEqual(alto_imagen, alto_disposicion)
        self.assertEqual(dialogo.GetSize().width, ancho)

        self._elegir(dialogo, _indice("pantalla_completa"))
        self._cambiar_chat(dialogo, 0)
        dialogo.Layout()
        alto_sin_esquina = dialogo.GetClientSize().height
        self.assertEqual(alto_sin_esquina,
                         self._alto_del_contenido(dialogo))
        self._cambiar_chat(dialogo, 1)
        dialogo.Layout()
        alto_con_esquina = dialogo.GetClientSize().height
        self.assertEqual(alto_con_esquina,
                         self._alto_del_contenido(dialogo))
        self.assertGreater(alto_con_esquina, alto_sin_esquina)
        self.assertEqual(dialogo.GetSize().width, ancho)
        dialogo.Hide()

    def test_p4_pegado_abajo_no_se_sale_de_la_pantalla(self):
        @contextlib.contextmanager
        def pantalla():
            display = mock.Mock()
            display.GetClientArea.return_value = wx.Rect(0, 0, 1200, 900)
            with mock.patch.object(wx, "Display", return_value=display):
                yield

        with pantalla():
            dialogo = self._dialogo(
                disposiciones=[("Foto", _disposicion())])
            dialogo.Show()
            wx.SafeYield()
            dialogo.Layout()
            self._elegir(dialogo, len(dialogo._entradas) - 1)
            dialogo.Layout()
            wx.SafeYield()
            dialogo.SetPosition(
                (40, 900 - dialogo.GetSize().height))
            wx.Yield()
            x = dialogo.GetPosition().x
            self._elegir(dialogo, _indice("imagen_en_imagen"))
            dialogo.Layout()
            posicion = dialogo.GetPosition()
            self.assertEqual(posicion.x, x)
            self.assertLessEqual(
                posicion.y + dialogo.GetSize().height, 900)
            self.assertEqual(
                posicion.y, 900 - dialogo.GetSize().height)
            dialogo.Hide()

    def test_p5_aceptar_con_una_disposicion_la_devuelve(self):
        dialogo = self._dialogo(disposiciones=[("Foto", _disposicion())])
        self._elegir(dialogo, len(dialogo._entradas) - 1)
        dialogo.EndModal = mock.Mock()
        dialogo._al_aplicar(None)
        self.assertEqual(dialogo.diseno_elegido().tipo,
                         catalogo_disenos.DISPOSICION)
        self.assertEqual(dialogo.diseno_elegido().nombre, "Foto")
        dialogo.EndModal.assert_called_once_with(wx.ID_OK)

    def test_p7_eliminar_una_disposicion_la_borra(self):
        disposiciones_propias.guardar("Foto", _disposicion())
        dialogo = self._dialogo(
            disposiciones=disposiciones_propias.cargar())
        self._elegir(dialogo, len(dialogo._entradas) - 1)
        dialogo._al_eliminar(None)
        self.assertEqual(disposiciones_propias.cargar(), [])
        self.assertNotIn("Foto, disposición guardada",
                         dialogo.cho_diseno.GetStrings())
        self.assertEqual(dialogo.cho_diseno.GetSelection(), 0)
        self.assertIn("Disposición eliminada: Foto.", self.anuncios)

    def test_p8_guardar_como_con_una_disposicion_no_guarda(self):
        dialogo = self._dialogo(disposiciones=[("Foto", _disposicion())])
        self._elegir(dialogo, len(dialogo._entradas) - 1)
        with mock.patch.object(escena_disenos, "_pedir_nombre") as pedir:
            dialogo._al_guardar(None)
        pedir.assert_not_called()
        self.assertEqual(disenos_guardados.cargar(), [])
        self.assertIn("Para guardar una disposición, usa Guardar "
                      "disposición…, en la página Escena.", self.anuncios)

    def test_p9_en_vertical_no_aparecen_disposiciones(self):
        disposiciones_propias.guardar("Foto", _disposicion())
        dialogo = self._dialogo(vertical=True)
        self.assertFalse(any(
            entrada.tipo == catalogo_disenos.DISPOSICION
            for entrada in dialogo._entradas))

    def test_el_fondo_empieza_en_ninguno_y_viaja_en_el_diseno(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.cho_fondo.GetStrings()[0],
                         escena_disenos_opciones._OPCION_NINGUNO)
        self.assertEqual(dialogo.cho_fondo.GetStringSelection(),
                         escena_disenos_opciones._OPCION_NINGUNO)
        self._elegir(dialogo, _indice("pantalla_completa"))
        dialogo.cho_fondo.SetStringSelection("Cámara")
        dialogo.cho_ajuste_fondo.SetSelection(1)
        diseno = dialogo._diseno_actual()
        self.assertEqual(diseno.fondo, "Cámara")
        self.assertEqual(diseno.modo_fondo, "ajustar")
        dialogo.EndModal = mock.Mock()
        dialogo._al_aplicar(None)
        _nombre, elegido = dialogo.diseno_elegido()
        self.assertEqual(elegido.fondo, "Cámara")

    def test_el_fondo_repetido_no_cierra_y_enfoca_el_fondo(self):
        dialogo = self._dialogo()
        self._elegir(dialogo, _indice("pantalla_completa"))
        dialogo.cho_fondo.SetStringSelection("Juego")
        dialogo.EndModal = mock.Mock()
        with mock.patch.object(dialogo.cho_fondo, "SetFocus") as foco:
            dialogo._al_aplicar(None)
        dialogo.EndModal.assert_not_called()
        foco.assert_called_once_with()
        self.assertIn("Juego está en dos lugares. Elige otra.", self.anuncios)

    def test_nombres_accesibles(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.cho_diseno.GetName(), "Diseño")
        self.assertEqual(dialogo.cho_principal.GetName(), "Fuente principal")
        self.assertEqual(dialogo.cho_secundaria.GetName(),
                         "Fuente en la esquina")
        self.assertEqual(dialogo.cho_izquierda.GetName(),
                         "Fuente a la izquierda")
        self.assertEqual(dialogo.cho_derecha.GetName(), "Fuente a la derecha")
        self.assertEqual(dialogo.cho_ajuste_principal.GetName(),
                         "Ajuste de la fuente principal")
        self.assertEqual(dialogo.cho_ajuste_secundaria.GetName(),
                         "Ajuste de la fuente en la esquina")
        self.assertEqual(dialogo.cho_ajuste_izquierda.GetName(),
                         "Ajuste de la fuente a la izquierda")
        self.assertEqual(dialogo.cho_ajuste_derecha.GetName(),
                         "Ajuste de la fuente a la derecha")
        self.assertEqual(dialogo.cho_fondo.GetName(), "Fondo")
        self.assertEqual(dialogo.cho_ajuste_fondo.GetName(),
                         "Ajuste del fondo")
        self.assertEqual(dialogo.cho_esquina.GetName(), "Esquina")
        self.assertEqual(dialogo.cho_tamano.GetName(), "Tamaño")
        self.assertEqual(dialogo.cho_reparto.GetName(), "Reparto")
        self.assertEqual(dialogo.cho_chat.GetName(), "Chat")
        self.assertEqual(dialogo.cho_esquina_chat.GetName(), "Esquina del chat")
        self.assertEqual(dialogo.btn_guardar.GetName(), "Guardar como…")
        self.assertEqual(dialogo.btn_eliminar.GetName(), "Eliminar")
        self.assertEqual(dialogo.btn_cancelar.GetName(), "Cancelar")

    def test_a_la_vista_cada_ajuste_dice_de_que_fuente_es(self):
        dialogo = self._dialogo()
        self.assertEqual(
            {lugar: grupo[2].GetLabel()
             for lugar, grupo in dialogo._lugares.items()},
            {"principal": "Ajuste de la fuente principal:",
             "secundaria": "Ajuste de la fuente en la esquina:",
             "izquierda": "Ajuste de la fuente a la izquierda:",
             "derecha": "Ajuste de la fuente a la derecha:",
             "fondo": "Ajuste del fondo:"})

    def test_en_vertical_los_rotulos_dicen_superior_e_inferior(self):
        dialogo = self._dialogo(vertical=True)
        self.assertEqual(dialogo.cho_izquierda.GetName(), "Fuente superior")
        self.assertEqual(dialogo.cho_derecha.GetName(), "Fuente inferior")
        self.assertEqual(dialogo.cho_ajuste_izquierda.GetName(),
                         "Ajuste de la fuente superior")
        self.assertEqual(dialogo.cho_ajuste_derecha.GetName(),
                         "Ajuste de la fuente inferior")
        self.assertIn("En una franja inferior", dialogo.cho_chat.GetStrings())

    def test_en_vertical_avisa_que_falta_la_fuente_inferior(self):
        dialogo = self._dialogo(vertical=True)
        self._elegir(dialogo, _indice("dividida"))
        self.anuncios.clear()
        dialogo.EndModal = mock.Mock()
        vertical = disenos_escena.Diseno(
            clase="dividida", izquierda="Juego", derecha="")
        with mock.patch.object(
                dialogo, "_diseno_actual", return_value=vertical), \
                mock.patch.object(dialogo.cho_derecha, "SetFocus") as foco:
            dialogo._al_aplicar(None)
        dialogo.EndModal.assert_not_called()
        foco.assert_called_once_with()
        self.assertEqual(self.anuncios, ["Falta la fuente inferior."])

    def test_geometria_y_pie_del_cuadro(self):
        dialogo = self._dialogo()
        dialogo.Layout()
        ancho, alto = dialogo.GetSize()
        mensaje = f"Tamaño {ancho} x {alto}"
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO, mensaje)
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO, mensaje)
        pares = [(dialogo.rotulo_diseno, dialogo.cho_diseno)]
        for lugar in ("principal", "secundaria", "izquierda", "derecha",
                      "fondo"):
            grupo = dialogo._lugares[lugar]
            for rotulo, control in ((grupo[0], grupo[1]), (grupo[2], grupo[3])):
                if control.IsShown():
                    pares.append((rotulo, control))
        for grupo in dialogo._opciones.values():
            if grupo[1].IsShown():
                pares.append((grupo[0], grupo[1]))
        for rotulo, control in pares:
            self.assertLessEqual(
                rotulo.GetScreenRect().right, control.GetScreenRect().left)
        botones = [dialogo.btn_guardar, dialogo.btn_eliminar,
                   dialogo.btn_aplicar, dialogo.btn_cancelar]
        self.assertEqual([boton.GetLabel() for boton in botones],
                         ["&Guardar como…", "Eli&minar", "&Aplicar",
                          "Cance&lar"])
        for anterior, siguiente in zip(botones, botones[1:]):
            self.assertEqual(anterior.GetPosition().y, siguiente.GetPosition().y)
        self.assertEqual(botones[2].GetSize().width,
                         botones[3].GetSize().width)
        panel = botones[-1].GetParent()
        self.assertEqual(
            panel.GetClientSize().width - botones[-1].GetPosition().x
            - botones[-1].GetSize().width, formulario.MARGEN)
        self.assertEqual(
            panel.GetClientSize().height - botones[-1].GetPosition().y
            - botones[-1].GetSize().height, formulario.MARGEN)
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(dialogo.btn_aplicar.GetBackgroundColour(),
                             tema._T.primary)

    def test_p1_hay_24_px_entre_eliminar_y_aceptar_con_diseno_y_disposicion(
            self):
        dialogo = self._dialogo(disposiciones=[("Foto", _disposicion())])
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        wx.SafeYield()

        def hueco():
            dialogo.Layout()
            wx.SafeYield()
            izquierda = dialogo.btn_eliminar.ClientToScreen(
                wx.Point(0, 0)).x
            derecha = dialogo.btn_aplicar.ClientToScreen(wx.Point(0, 0)).x
            return derecha - (
                izquierda + dialogo.btn_eliminar.GetSize().width)

        self.assertGreaterEqual(hueco(), 24)
        self._elegir(dialogo, len(dialogo._entradas) - 1)
        self.assertGreaterEqual(hueco(), 24)

    def test_p1_guardar_y_eliminar_a_la_izquierda_y_aceptar_y_cancelar_a_la_derecha(self):
        dialogo = self._dialogo()
        dialogo.Show()
        wx.SafeYield()
        dialogo.Layout()

        def x(boton):
            return boton.ClientToScreen(wx.Point(0, 0)).x

        self.assertLess(x(dialogo.btn_guardar), x(dialogo.btn_eliminar))
        self.assertLess(x(dialogo.btn_eliminar), x(dialogo.btn_aplicar))
        self.assertLess(x(dialogo.btn_aplicar), x(dialogo.btn_cancelar))
        self.assertGreaterEqual(
            x(dialogo.btn_aplicar) - (
                x(dialogo.btn_eliminar)
                + dialogo.btn_eliminar.GetSize().width),
            formulario.ENTRE_BOTONES)
        panel = dialogo.btn_cancelar.GetParent()
        self.assertEqual(x(dialogo.btn_guardar) - panel.ClientToScreen(
            wx.Point(0, 0)).x, formulario.MARGEN)
        self.assertEqual(
            panel.ClientToScreen(wx.Point(0, 0)).x
            + panel.GetClientSize().width
            - (x(dialogo.btn_cancelar)
               + dialogo.btn_cancelar.GetSize().width),
            formulario.MARGEN)

        dialogo.btn_guardar.SetFocus()
        wx.SafeYield()
        actual = dialogo.btn_guardar
        for siguiente in (dialogo.btn_eliminar, dialogo.btn_aplicar,
                          dialogo.btn_cancelar):
            self.assertTrue(actual.Navigate())
            self.assertIs(wx.Window.FindFocus(), siguiente)
            actual = siguiente


if __name__ == "__main__":
    unittest.main()
