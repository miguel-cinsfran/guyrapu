# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las cuatro listas del Panel de OBS dibujan la fila de su elemento.

Abre ventanas.
"""

import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.obs import filtros_microfono, nombres_escena, usos_perfil
from guyrapu.obs.obs_escena import FilaFuente
from guyrapu.ui import (
    escena_pagina_audio, escena_pagina_escena, fila_audio, gui_microfono,
    obs_pagina_general, obs_pagina_perfiles, paleta, tema)
from guyrapu.ui.skin import filas
from guyrapu.ui.skin.filas import Fila
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


ESCENAS = (("Principal", 3), ("Juego", 1), ("Charla", 0),
           ("Vertical", 2))
FUENTES = (
    FilaFuente(
        "Cámara", "Cámara, oculta, abajo a la izquierda, "
        "29 por ciento del ancho, cámara", False, False, tipo="cámara",
        posicion="abajo a la izquierda", tamano="29 por ciento del ancho",
        detalle="abajo a la izquierda, 29 por ciento del ancho, cámara"),
    FilaFuente(
        "Juego", "Juego, en todo el vídeo, captura de juego, visible",
        True, False, tipo="captura de juego", posicion="en todo el vídeo",
        detalle="en todo el vídeo, captura de juego"),
    FilaFuente(
        "Panel de chat con un nombre bastante largo para la lista",
        "Panel de chat con un nombre bastante largo para la lista, "
        "navegador, visible", True, False, tipo="navegador",
        detalle="navegador"),
)
CONFIG_PERFILES = {"perfil_horizontal": "Casa", "perfil_grabar": "Grabación"}
PERFILES = ["Casa", "Grabación", "Vertical"]


def _filtro(tipo, activo=True, **ajustes):
    return {"filterKind": tipo, "filterEnabled": activo,
            "filterSettings": ajustes}


FILTROS_AUDIO = {
    "Mic/Aux": (
        _filtro(filtros_microfono.TIPO_RUIDO),
        _filtro(filtros_microfono.TIPO_GANANCIA, db=6)),
    "Audio del escritorio": (),
    "Música": (_filtro(filtros_microfono.TIPO_PUERTA),),
}
AUDIO = (
    ("Mic/Aux", False, FILTROS_AUDIO["Mic/Aux"]),
    ("Audio del escritorio", False, ()),
    ("Música", True, FILTROS_AUDIO["Música"]),
)


class OperacionesFalsas:

    en_vuelo = False
    cerrando = False

    def puede_correr(self, necesita_conexion=True):
        return True

    def sin_conexion(self):
        return False

    def motivo_para_no_correr(self, necesita_conexion=True):
        return None

    def en_hilo(self, funcion, al_terminar=None):
        resultado = funcion()
        if al_terminar is not None:
            al_terminar(resultado)


class GestorEscena:

    def poner_escena_al_aire(self, escena, parada=None):
        return escena


class GestorAudio:

    def __init__(self, fuentes=AUDIO):
        self._fuentes = tuple(fuentes)
        self.silencios = {nombre: silenciada
                          for nombre, silenciada, _filtros in self._fuentes}

    def fuentes_audio(self, parada=None):
        return tuple(nombre for nombre, _s, _f in self._fuentes)

    def silenciada(self, fuente, parada=None):
        return bool(self.silencios.get(fuente, False))

    def alternar_silencio(self, fuente, parada=None):
        self.silencios[fuente] = not self.silencios.get(fuente, False)
        return self.silencios[fuente]

    def entradas_audio(self, parada=None):
        return tuple((nombre, "wasapi_input_capture")
                     for nombre in self.fuentes_audio())

    def microfono_especial(self, parada=None):
        return ""

    def dispositivo(self, fuente, predeterminado, parada=None):
        return "", False


class BasePaginas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        parches = (
            mock.patch.object(escena_pagina_escena, "anunciar"),
            mock.patch.object(escena_pagina_audio, "anunciar"),
            mock.patch.object(gui_microfono, "anunciar"),
            mock.patch.object(
                escena_pagina_audio.filtros_microfono, "leer_filtros_de",
                side_effect=lambda nombres: {
                    nombre: FILTROS_AUDIO.get(nombre, ())
                    for nombre in nombres}),
            mock.patch.object(
                escena_pagina_audio.filtros_microfono, "leer_filtros",
                side_effect=lambda nombre: FILTROS_AUDIO.get(nombre, ())),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def _pagina_escena(self, escenas=ESCENAS, actual="Principal",
                       filas_fuentes=FUENTES):
        pagina = escena_pagina_escena.PaginaEscena(
            self.marco, SimpleNamespace(_principal=SimpleNamespace(
                _config={})), GestorEscena(), OperacionesFalsas(),
            object(), lambda: "", lambda nombre: None, lambda: None)
        self.addCleanup(destruir, pagina)
        pagina.cargar(escenas, actual, actual, filas_fuentes,
                      filas_fuentes[0].nombre if filas_fuentes else "")
        return pagina

    def _pagina_fuentes(self):
        return self._pagina_escena().pagina_fuentes

    def _pagina_audio(self, datos=AUDIO):
        principal = SimpleNamespace(_config={"obs_microfono": "Mic/Aux"})
        pagina = escena_pagina_audio.PaginaAudio(
            self.marco, principal, GestorAudio(datos), OperacionesFalsas())
        self.addCleanup(destruir, pagina)
        pagina._poner_filas(
            tuple((nombre, silenciada, filtros)
                  for nombre, silenciada, filtros in datos), "Mic/Aux")
        return pagina

    def _pagina_perfiles(self, perfiles=PERFILES, actual="Casa"):
        principal = SimpleNamespace(_config=dict(CONFIG_PERFILES))
        gestor = SimpleNamespace(_cliente=object())
        pagina = obs_pagina_perfiles.PaginaPerfiles(
            self.marco, principal, gestor, OperacionesFalsas())
        self.addCleanup(destruir, pagina)
        pagina.fijar(list(perfiles), actual)
        return pagina

    def _pagina_general(self):
        pagina = obs_pagina_general.PaginaGeneral(
            self.marco, lambda: None, lambda: None, lambda: None)
        self.addCleanup(destruir, pagina)
        return pagina

    def _hueco_lista_botones(self, pagina, lista, boton):
        pagina.SetSize((700, 600))
        pendientes = [pagina]
        while pendientes:
            actual = pendientes.pop()
            if actual.GetSizer() is not None:
                actual.Layout()
            pendientes.extend(actual.GetChildren())
        return (rect_visible(boton).y
                - (rect_visible(lista).y + rect_visible(lista).height))


class TestFilasDeObs(BasePaginas):

    def test_p1_cada_indice_dibuja_el_elemento_de_ese_indice(self):
        pagina_escena = self._pagina_escena()
        escenas = pagina_escena.lst_escenas
        funcion = filas.funcion(escenas)
        self.assertTrue(filas.compacta(escenas))
        esperadas = [
            Fila("Principal", nombres_escena.detalle_de_fila(3), "", "",
                 "acento", "Escena actual"),
            Fila("Juego", nombres_escena.detalle_de_fila(1)),
            Fila("Charla", "sin fuentes"),
            Fila("Vertical", nombres_escena.detalle_de_fila(2)),
        ]
        for indice, esperada in enumerate(esperadas):
            self.assertEqual(funcion(indice), esperada)

        pagina_fuentes = self._pagina_fuentes()
        funcion = filas.funcion(pagina_fuentes.lst_fuentes)
        self.assertFalse(filas.compacta(pagina_fuentes.lst_fuentes))
        tipos = ("", "captura de juego", "navegador")
        for indice, (fila, tipo) in enumerate(zip(FUENTES, tipos, strict=True)):
            nota = "Oculta" if not fila.visible else ""
            self.assertEqual(
                funcion(indice),
                Fila(fila.nombre, fila.detalle, tipo, "", "", nota))

        pagina_audio = self._pagina_audio()
        funcion = filas.funcion(pagina_audio.lst_audio)
        self.assertFalse(filas.compacta(pagina_audio.lst_audio))
        for indice, (nombre, silenciada, filtros) in enumerate(AUDIO):
            self.assertEqual(
                funcion(indice),
                Fila(nombre, ", ".join(fila_audio.filtros_de(filtros)),
                     "", "", "", "Silenciada" if silenciada else ""))

        pagina_perfiles = self._pagina_perfiles()
        funcion = filas.funcion(pagina_perfiles.lista)
        self.assertTrue(filas.compacta(pagina_perfiles.lista))
        for indice, nombre in enumerate(PERFILES):
            usos = usos_perfil.usos_de(nombre, CONFIG_PERFILES)
            en_uso = nombre == "Casa"
            self.assertEqual(
                funcion(indice),
                Fila(nombre, usos_perfil.texto_para(usos) if usos else "",
                     "", "", "acento" if en_uso else "",
                     "En uso" if en_uso else ""))

    def test_p5_el_texto_de_las_listas_sigue_siendo_el_de_hoy(self):
        pagina_escena = self._pagina_escena()
        self.assertEqual(
            pagina_escena.lst_escenas.GetStrings(),
            [nombres_escena.texto_de_fila(
                nombre, cantidad, nombre == "Principal")
             for nombre, cantidad in ESCENAS])

        pagina_fuentes = self._pagina_fuentes()
        self.assertEqual(
            pagina_fuentes.lst_fuentes.GetStrings(),
            [fila.texto for fila in FUENTES])

        pagina_audio = self._pagina_audio()
        self.assertEqual(
            pagina_audio.lst_audio.GetStrings(),
            [fila_audio.texto(nombre, silenciada, filtros)
             for nombre, silenciada, filtros in AUDIO])

        pagina_perfiles = self._pagina_perfiles()
        self.assertEqual(
            pagina_perfiles.lista.GetStrings(),
            [usos_perfil.etiqueta_fila(
                nombre, nombre == "Casa",
                usos_perfil.usos_de(nombre, CONFIG_PERFILES))
             for nombre in PERFILES])

    def test_p6_cambiar_la_escena_al_aire_actualiza_la_fila_dibujada(self):
        pagina = self._pagina_escena()
        pagina.lst_escenas.SetSelection(1)
        pagina._cambiar_al_aire()
        self.assertEqual(pagina._al_aire, "Juego")
        funcion = filas.funcion(pagina.lst_escenas)
        self.assertEqual(
            funcion(0), Fila("Principal", nombres_escena.detalle_de_fila(3)))
        self.assertEqual(
            funcion(1), Fila("Juego", nombres_escena.detalle_de_fila(1),
                             "", "", "acento", "Escena actual"))

    def test_p6_silenciar_actualiza_la_fila_dibujada(self):
        pagina = self._pagina_audio()
        self.assertEqual(pagina.lst_audio.GetSelection(), 0)
        pagina.chk_silenciar.SetValue(True)
        pagina.chk_silenciar.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHECKBOX.typeId,
                            pagina.chk_silenciar.GetId()))
        funcion = filas.funcion(pagina.lst_audio)
        self.assertEqual(
            funcion(0),
            Fila("Mic/Aux", "eliminación de ruido, ganancia +6 dB",
                 "", "", "", "Silenciada"))
        self.assertEqual(
            pagina.lst_audio.GetString(0),
            fila_audio.texto("Mic/Aux", True, FILTROS_AUDIO["Mic/Aux"]))

    def test_p6_ordenar_eliminar_y_actualizar_actualizan_la_fila(self):
        pagina = self._pagina_escena()
        funcion = filas.funcion(pagina.pagina_fuentes.lst_fuentes)
        cambiadas = (FUENTES[1], FUENTES[0])
        pagina.cargar(ESCENAS, "Principal", "Principal", cambiadas,
                      "Juego")
        self.assertEqual(
            funcion(0),
            Fila("Juego", FUENTES[1].detalle, "captura de juego"))
        self.assertEqual(
            funcion(1),
            Fila("Cámara", FUENTES[0].detalle, "", "", "", "Oculta"))

        borrada = (FilaFuente("Juego", "Juego, visible", True, False,
                              detalle="visible"),)
        pagina.cargar(ESCENAS, "Principal", "Principal", borrada, "Juego")
        self.assertEqual(funcion(0), Fila("Juego", "visible"))
        self.assertEqual(funcion(1), None)

        actualizada = (FilaFuente(
            "Juego", "Juego, oculta, captura de juego", False, False,
            detalle="captura de juego"),)
        pagina.cargar(ESCENAS, "Principal", "Principal", actualizada,
                      "Juego")
        self.assertEqual(
            funcion(0),
            Fila("Juego", "captura de juego", "", "", "", "Oculta"))

        pagina_perfiles = self._pagina_perfiles()
        pagina_perfiles.fijar(list(PERFILES), "Grabación")
        funcion = filas.funcion(pagina_perfiles.lista)
        self.assertEqual(
            funcion(0),
            Fila("Casa", "para transmitir en horizontal", "", "", "",
                 ""))
        self.assertEqual(
            funcion(1),
            Fila("Grabación", "para grabar", "", "", "acento", "En uso"))

    def test_p7_sin_contraste_alto_perfiles_no_tiene_barra_horizontal(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            pagina = self._pagina_perfiles()
        self.assertFalse(
            pagina.lista.GetWindowStyleFlag() & wx.LB_HSCROLL)

    def test_p7_con_contraste_alto_todo_queda_como_hoy(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            pagina_escena = self._pagina_escena()
            pagina_audio = self._pagina_audio()
            pagina_perfiles = self._pagina_perfiles()
            self.assertTrue(
                pagina_perfiles.lista.GetWindowStyleFlag() & wx.LB_HSCROLL)
            for pagina in (pagina_escena, pagina_audio, pagina_perfiles):
                paleta.pintar_ventana(pagina)
        listas = (
            pagina_escena.lst_escenas,
            pagina_escena.pagina_fuentes.lst_fuentes,
            pagina_audio.lst_audio, pagina_perfiles.lista)
        for lista in listas:
            self.assertFalse(getattr(lista, "_vestido", False))
            self.assertIsNone(getattr(lista, "_pintar_skin", None))
        self.assertEqual(
            pagina_escena.lst_escenas.GetStrings(),
            [nombres_escena.texto_de_fila(
                nombre, cantidad, nombre == "Principal")
             for nombre, cantidad in ESCENAS])

    def test_p5_hueco_de_doce_entre_la_lista_y_sus_botones(self):
        escena = self._pagina_escena()
        fuentes = escena.pagina_fuentes
        audio = self._pagina_audio()
        perfiles = self._pagina_perfiles()
        general = self._pagina_general()
        casos = (
            ("General", general, general.lista, general.btn_actualizar),
            ("Escena", escena, escena.lst_escenas, escena.btn_cambiar),
            ("Fuentes", escena, fuentes.lst_fuentes, fuentes.btn_diseno),
            ("Audio", audio, audio.lst_audio, audio.btn_microfono),
            ("Perfiles", perfiles, perfiles.lista, perfiles.btn_usar),
        )
        for nombre, pagina, lista, boton in casos:
            with self.subTest(pagina=nombre):
                hueco = self._hueco_lista_botones(pagina, lista, boton)
                if nombre == "Audio":
                    abajo = max(
                        fila.row_sizer.GetPosition().y
                        + fila.row_sizer.GetSize().height
                        for fila in pagina._filas_ajuste.filas)
                    hueco = rect_visible(boton).y - abajo
                self.assertEqual(hueco, lista.FromDIP(12))

    def test_lista_vacia_y_fuera_de_rango_devuelven_none(self):
        pagina_escena = self._pagina_escena()
        funcion = filas.funcion(pagina_escena.lst_escenas)
        self.assertIsNone(funcion(-1))
        self.assertIsNone(funcion(len(ESCENAS)))
        pagina_escena.cargar((), "", "", (), "")
        self.assertEqual(pagina_escena.lst_escenas.GetCount(), 1)
        self.assertIsNone(funcion(0))
        self.assertIsNone(funcion(1))

        pagina_fuentes = self._pagina_fuentes()
        funcion = filas.funcion(pagina_fuentes.lst_fuentes)
        self.assertIsNone(funcion(-1))
        self.assertIsNone(funcion(len(FUENTES)))
        pagina_fuentes.cargar((), "")
        self.assertEqual(pagina_fuentes.lst_fuentes.GetCount(), 1)
        self.assertIsNone(funcion(0))
        self.assertIsNone(funcion(1))

        pagina_audio = self._pagina_audio()
        funcion = filas.funcion(pagina_audio.lst_audio)
        self.assertIsNone(funcion(-1))
        self.assertIsNone(funcion(len(AUDIO)))
        pagina_audio._poner_filas((), "")
        self.assertEqual(pagina_audio.lst_audio.GetCount(), 1)
        self.assertIsNone(funcion(0))
        self.assertIsNone(funcion(1))

        pagina_perfiles = self._pagina_perfiles()
        funcion = filas.funcion(pagina_perfiles.lista)
        self.assertIsNone(funcion(-1))
        self.assertIsNone(funcion(len(PERFILES)))
        pagina_perfiles.fijar([], "")
        self.assertEqual(pagina_perfiles.lista.GetCount(), 1)
        self.assertIsNone(funcion(0))
        self.assertIsNone(funcion(1))


if __name__ == "__main__":
    unittest.main()
