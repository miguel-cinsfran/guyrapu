# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro de mensaje propio: aspecto, teclado, sonido y pantalla.

Abre ventanas con wx. Se corre en la PC sin dueño.
"""

import ctypes
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.ui import confirmar, cuadro_mensaje, tema
from guyrapu.ui.cuadro_mensaje import CuadroMensaje
from tests import cuadros_reales_permitidos
from tests.ventanas_prueba import app_de_prueba, destruir

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.PostMessageW.argtypes = (
    ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)
_user32.PostMessageW.restype = ctypes.c_int
_user32.MapVirtualKeyW.argtypes = (ctypes.c_uint, ctypes.c_uint)
_user32.MapVirtualKeyW.restype = ctypes.c_uint

VK_RETURN = 0x0D
VK_TAB = 0x09
VK_SPACE = 0x20
VK_LEFT = 0x25
VK_DOWN = 0x28
VK_E = 0x45


def _postear_tecla(handle, codigo):
    mapa = _user32.MapVirtualKeyW(codigo, 0)
    abajo = 1 | (mapa << 16)
    arriba = (1 | (3 << 30) | (mapa << 16)) - (1 << 32)
    _user32.PostMessageW(handle, 0x0100, codigo, abajo)
    _user32.PostMessageW(handle, 0x0101, codigo, arriba)


def _descendientes(ventana):
    for hijo in ventana.GetChildren():
        yield hijo
        yield from _descendientes(hijo)


def _botones(ventana):
    return [hijo for hijo in _descendientes(ventana)
            if isinstance(hijo, wx.Button)]


def _estaticos(ventana):
    return [hijo for hijo in _descendientes(ventana)
            if isinstance(hijo, wx.StaticText)]


def _campos(ventana):
    return [hijo for hijo in _descendientes(ventana)
            if isinstance(hijo, wx.TextCtrl)]


def _contenedor(cuadro):
    return next(hijo for hijo in cuadro.GetChildren()
                if isinstance(hijo, wx.Panel))


def _evento(codigo, mods=wx.MOD_NONE):
    return SimpleNamespace(
        GetKeyCode=lambda: codigo,
        GetModifiers=lambda: mods,
        Skip=lambda: None)


def _pulsar(boton):
    evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
    evento.SetEventObject(boton)
    boton.GetEventHandler().ProcessEvent(evento)


class BaseCuadro(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.enterContext(cuadros_reales_permitidos())
        self.beep = mock.Mock()
        parche = mock.patch.object(cuadro_mensaje.winsound, "MessageBeep",
                                   self.beep)
        parche.start()
        self.addCleanup(parche.stop)

    def _cuadro(self, mensaje="¿Seguir?", titulo="Prueba",
                estilo=wx.OK | wx.CANCEL | wx.ICON_QUESTION):
        cuadro = CuadroMensaje(None, mensaje, titulo, estilo)
        self.addCleanup(destruir, cuadro)
        return cuadro

    def _mostrar(self, cuadro):
        cuadro.Show()
        wx.Yield()
        cuadro.Layout()
        return cuadro

    def _modal(self, crear, accion):
        """Abre el modal y ejecuta `accion(cuadro)` cuando ya está visible."""
        estado = {}

        def buscar(intentos=500):
            cuadro = next(
                (ventana for ventana in wx.GetTopLevelWindows()
                 if isinstance(ventana, CuadroMensaje)
                 and ventana.IsShown()),
                None)
            if cuadro is None:
                if intentos:
                    wx.CallLater(10, buscar, intentos - 1)
                return
            try:
                accion(cuadro)
            except Exception as exc:
                estado["error"] = exc
                try:
                    cuadro.EndModal(wx.ID_CANCEL)
                except Exception:
                    pass

        wx.CallLater(10, buscar)
        resultado = crear()
        if "error" in estado:
            raise estado["error"]
        return resultado

    def _modal_cuadro(self, cuadro, accion):
        return self._modal(cuadro.ShowModal, accion)

    def _modal_teclas(self, cuadro, teclas, despues=None):
        estado = {}
        temporizadores = []

        def enviar(indice=0):
            if indice >= len(teclas):
                if despues is not None:
                    despues(cuadro, estado)
                return
            foco = wx.Window.FindFocus()
            ventana = foco if foco is not None else cuadro
            _postear_tecla(int(ventana.GetHandle()), teclas[indice])
            temporizadores.append(wx.CallLater(120, enviar, indice + 1))

        def vencer():
            if cuadro.IsModal():
                estado["vencido"] = True
                cuadro.EndModal(wx.ID_CANCEL)

        temporizadores.append(wx.CallLater(200, enviar, 0))
        temporizadores.append(wx.CallLater(3000, vencer))
        try:
            resultado = cuadro.ShowModal()
        finally:
            for temporizador in temporizadores:
                temporizador.Stop()
        self.assertFalse(
            estado.get("vencido", False),
            "el cuadro siguió abierto a los 3 segundos")
        return resultado, estado

    @staticmethod
    def _mirar_foco(cuadro, estado):
        foco = wx.Window.FindFocus()
        estado["foco"] = foco.GetId() if foco is not None else None
        cuadro.EndModal(wx.ID_CANCEL)


class TestP1(BaseCuadro):

    def test_confirmar_usa_el_cuadro_propio(self):
        self.assertIs(confirmar.MessageDialog, CuadroMensaje)

    def test_preguntar_devuelve_verdadero_o_falso(self):
        def crear():
            return confirmar.preguntar(
                None, "¿Seguir?", "Prueba", "&Sí", "&No",
                predeterminado_si=True)

        self.assertTrue(self._modal(
            crear, lambda cuadro: _pulsar(_botones(cuadro)[0])))
        self.assertFalse(self._modal(
            crear, lambda cuadro: _pulsar(_botones(cuadro)[1])))

    def test_preguntar_tres_devuelve_cada_boton(self):
        def crear():
            return confirmar.preguntar_tres(
                None, "¿Igualar?", "Prueba", "&Igualar ahora",
                "&No volver a preguntar", "&Más tarde")

        for indice, esperado in enumerate((
                confirmar.ID_YES, confirmar.ID_NO, confirmar.ID_CANCEL)):
            with self.subTest(indice=indice):
                self.assertEqual(
                    self._modal(
                        crear,
                        lambda cuadro, i=indice:
                        _pulsar(_botones(cuadro)[i])),
                    esperado)

    def test_avisar_cierra_con_su_boton(self):
        resultado = self._modal(
            lambda: confirmar.avisar(
                None, "Listo.", "Prueba", "&Aceptar"),
            lambda cuadro: _pulsar(_botones(cuadro)[0]))
        self.assertIsNone(resultado)


class TestP3(BaseCuadro):

    def test_la_accion_principal_es_el_boton_relleno(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            cuadro = CuadroMensaje(
                None, "¿Seguir?", "Prueba",
                wx.OK | wx.CANCEL | wx.ICON_QUESTION)
            self.addCleanup(destruir, cuadro)
            cuadro.SetOKCancelLabels("&Sí", "&No")
        primero, segundo = _botones(cuadro)
        self.assertEqual(primero.GetBackgroundColour(), tema._T.primary)
        self.assertEqual(primero.GetForegroundColour(), tema._T.primary_t)
        self.assertEqual(segundo.GetBackgroundColour(), tema._T.btn)
        self.assertEqual(segundo.GetForegroundColour(), tema._T.btn_t)

    def test_el_peligro_pone_el_primer_boton_rojo_sin_relleno(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            cuadro = self._cuadro(
                estilo=(wx.OK | wx.CANCEL | wx.ICON_WARNING
                        | wx.CANCEL_DEFAULT | cuadro_mensaje.PELIGRO))
            cuadro.SetOKCancelLabels("&Eliminar", "&Cancelar")
        primero, segundo = _botones(cuadro)
        self.assertEqual(primero.GetBackgroundColour(), tema._T.btn)
        self.assertEqual(primero.GetForegroundColour(), tema._T.red)
        self.assertNotEqual(primero.GetBackgroundColour(), tema._T.primary)
        self.assertNotEqual(segundo.GetBackgroundColour(), tema._T.primary)

    def test_en_tres_botones_el_primero_es_el_relleno(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            cuadro = self._cuadro(
                estilo=(wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT
                        | wx.ICON_QUESTION))
            cuadro.SetYesNoCancelLabels("&Sí", "&No", "&Cancelar")
        primero, segundo, tercero = _botones(cuadro)
        self.assertEqual(primero.GetBackgroundColour(), tema._T.primary)
        self.assertNotEqual(segundo.GetBackgroundColour(), tema._T.primary)
        self.assertNotEqual(tercero.GetBackgroundColour(), tema._T.primary)


class TestP4(BaseCuadro):

    def _cuadro_eliminar(
            self, mensaje="¿Quieres eliminar el comando «hola»? "
                          "No se puede deshacer."):
        cuadro = self._cuadro(
            mensaje, "Eliminar",
            wx.OK | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION
            | cuadro_mensaje.PELIGRO)
        cuadro.SetOKCancelLabels("&Eliminar", "&Cancelar")
        return cuadro

    def _cuadro_largo(self):
        mensaje = "No se pudo. " + " ".join(
            ["Detalle largo del error que ocupa mucho.\n"] * 70)
        return self._cuadro_eliminar(mensaje)

    def test_intro_activa_el_predeterminado(self):
        for estilo, esperado in (
                (wx.OK | wx.CANCEL | wx.ICON_QUESTION, wx.ID_OK),
                (wx.OK | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION,
                 wx.ID_CANCEL)):
            with self.subTest(esperado=esperado):
                cuadro = self._cuadro("¿Seguir?", "Prueba", estilo)
                cuadro.SetOKCancelLabels("&Eliminar", "&Cancelar")
                resultado, _estado = self._modal_teclas(
                    cuadro, [VK_RETURN])
                self.assertEqual(resultado, esperado)

    def test_escape_equivale_a_cancelar_o_al_unico_boton(self):
        cuadro = self._cuadro("¿Seguir?", "Prueba",
                              wx.OK | wx.CANCEL | wx.ICON_QUESTION)
        cuadro.SetOKCancelLabels("&Sí", "&No")
        self.assertEqual(
            self._modal_cuadro(
                cuadro, lambda c: c._al_tecla(_evento(wx.WXK_ESCAPE))),
            wx.ID_CANCEL)
        cuadro = self._cuadro(
            "Listo.", "Prueba", wx.OK | wx.ICON_INFORMATION)
        cuadro.SetOKLabel("&Aceptar")
        self.assertEqual(
            self._modal_cuadro(
                cuadro, lambda c: c._al_tecla(_evento(wx.WXK_ESCAPE))),
            wx.ID_OK)

    def test_cerrar_con_alt_f4_equivale_a_escape(self):
        cuadro = self._cuadro("¿Seguir?", "Prueba",
                              wx.OK | wx.CANCEL | wx.ICON_QUESTION)
        cuadro.SetOKCancelLabels("&Sí", "&No")
        self.assertEqual(
            self._modal_cuadro(cuadro, lambda c: c.Close()),
            wx.ID_CANCEL)

    def test_tab_e_intro_activan_el_siguiente_boton(self):
        cuadro = self._cuadro_eliminar()
        resultado, _estado = self._modal_teclas(
            cuadro, [VK_TAB, VK_RETURN])
        self.assertEqual(resultado, wx.ID_OK)

    def test_flecha_izquierda_e_intro_activan_el_anterior(self):
        cuadro = self._cuadro_eliminar()
        resultado, _estado = self._modal_teclas(
            cuadro, [VK_LEFT, VK_RETURN])
        self.assertEqual(resultado, wx.ID_OK)

    def test_la_letra_de_acceso_sola_activa_su_boton(self):
        cuadro = self._cuadro_eliminar()
        resultado, _estado = self._modal_teclas(cuadro, [VK_E])
        self.assertEqual(resultado, wx.ID_OK)

    def test_espacio_activa_el_boton_enfocado(self):
        cuadro = self._cuadro_eliminar()
        resultado, _estado = self._modal_teclas(cuadro, [VK_SPACE])
        self.assertEqual(resultado, wx.ID_CANCEL)

    def test_mensaje_largo_tab_llega_al_campo(self):
        cuadro = self._cuadro_largo()
        campo = _campos(cuadro)[0]
        _resultado, estado = self._modal_teclas(
            cuadro, [VK_TAB], self._mirar_foco)
        self.assertEqual(estado["foco"], campo.GetId())

    def test_mensaje_largo_flecha_abajo_queda_en_el_campo(self):
        cuadro = self._cuadro_largo()
        campo = _campos(cuadro)[0]
        _resultado, estado = self._modal_teclas(
            cuadro, [VK_TAB, VK_DOWN], self._mirar_foco)
        self.assertEqual(estado["foco"], campo.GetId())

    def test_ctrl_c_copia_titulo_y_mensaje_sin_anunciar(self):
        titulo = "Título de prueba"
        mensaje = "¿Seguir? Todo el mensaje."
        cuadro = self._mostrar(self._cuadro(mensaje, titulo))
        with mock.patch("guyrapu.ui.accesibilidad.anunciar") as anunciar:
            cuadro._al_tecla(_evento(ord("C"), wx.MOD_CONTROL))
        anunciar.assert_not_called()
        self.assertTrue(wx.TheClipboard.Open())
        try:
            dato = wx.TextDataObject()
            self.assertTrue(wx.TheClipboard.GetData(dato))
            copiado = dato.GetText()
        finally:
            wx.TheClipboard.Close()
        self.assertEqual(copiado, titulo + "\n\n" + mensaje)

    def test_ctrl_c_en_el_campo_copia_la_seleccion_o_el_cuadro(self):
        cuadro = self._cuadro_largo()
        campo = _campos(cuadro)[0]
        self._mostrar(cuadro)
        campo.SetFocus()
        wx.Yield()
        cuadro._al_tecla(_evento(ord("C"), wx.MOD_CONTROL))
        self.assertTrue(wx.TheClipboard.Open())
        try:
            dato = wx.TextDataObject()
            self.assertTrue(wx.TheClipboard.GetData(dato))
            self.assertEqual(
                dato.GetText(),
                "Eliminar\n\n" + cuadro._mensaje)
        finally:
            wx.TheClipboard.Close()
        campo.SetSelection(0, 7)
        cuadro._al_tecla(_evento(ord("C"), wx.MOD_CONTROL))
        self.assertTrue(wx.TheClipboard.Open())
        try:
            dato = wx.TextDataObject()
            self.assertTrue(wx.TheClipboard.GetData(dato))
            self.assertEqual(dato.GetText(), campo.GetValue()[:7])
        finally:
            wx.TheClipboard.Close()


class TestP5(BaseCuadro):

    def test_suena_el_mismo_tipo_que_el_icono_y_una_sola_vez(self):
        for estilo, esperado in (
            (wx.OK | wx.CANCEL | wx.ICON_QUESTION,
             cuadro_mensaje.winsound.MB_ICONQUESTION),
            (wx.OK | wx.CANCEL | wx.ICON_INFORMATION,
             cuadro_mensaje.winsound.MB_ICONINFORMATION),
            (wx.OK | wx.CANCEL | wx.ICON_WARNING,
             cuadro_mensaje.winsound.MB_ICONWARNING),
            (wx.OK | wx.CANCEL | wx.ICON_ERROR,
             cuadro_mensaje.winsound.MB_ICONERROR),
        ):
            with self.subTest(estilo=estilo):
                self.beep.reset_mock()
                cuadro = self._cuadro("¿Seguir?", "Prueba", estilo)
                cuadro.SetOKCancelLabels("&Sí", "&No")
                self._modal_cuadro(
                    cuadro,
                    lambda c: _pulsar(_botones(c)[0]))
                self.beep.assert_called_once_with(esperado)

    def test_si_winsound_falla_el_cuadro_se_abre_igual(self):
        self.beep.side_effect = RuntimeError("sin audio")
        cuadro = self._cuadro("¿Seguir?", "Prueba",
                              wx.OK | wx.CANCEL | wx.ICON_QUESTION)
        cuadro.SetOKCancelLabels("&Sí", "&No")
        resultado = self._modal_cuadro(
            cuadro, lambda c: _pulsar(_botones(c)[0]))
        self.assertEqual(resultado, wx.ID_OK)


class TestP6(BaseCuadro):

    def test_con_alto_contraste_no_pinta_la_paleta(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            cuadro = self._cuadro("¿Seguir?", "Prueba",
                                  wx.OK | wx.CANCEL | wx.ICON_QUESTION)
            cuadro.SetOKCancelLabels("&Sí", "&No")
        panel = _contenedor(cuadro)
        self.assertFalse(cuadro.UseBackgroundColour())
        self.assertFalse(panel.UseBackgroundColour())
        for control in (*_estaticos(cuadro), *_botones(cuadro)):
            self.assertFalse(control.UseForegroundColour())
        for boton in _botones(cuadro):
            self.assertFalse(boton.UseBackgroundColour())
        self.assertFalse(getattr(panel, "_vestido", False))

    def test_los_colores_pintados_son_del_sistema(self):
        colores = {}

        def color(rol):
            valor = wx.Colour(10 + len(colores) * 20, 20, 30)
            colores[rol] = valor
            return valor

        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(wx.SystemSettings, "GetColour",
                                  side_effect=color):
            relleno, signo, borde = cuadro_mensaje.colores_de_icono(
                "pregunta")
        self.assertIsNone(borde)
        self.assertIn(relleno, colores.values())
        self.assertIn(signo, colores.values())


class TestP7(BaseCuadro):

    def _con_pantalla(self, alto, construir):
        with mock.patch.object(
                wx.Display, "GetClientArea",
                return_value=wx.Rect(0, 0, 1366, alto)):
            return construir()

    def test_mensaje_largo_entra_en_768_y_el_resto_va_en_campo(self):
        principal = "No se pudo iniciar la transmisión."
        resto = " ".join(["Detalle del problema."] * 120)
        mensaje = principal + " " + resto
        cuadro = self._con_pantalla(
            768,
            lambda: self._cuadro(
                mensaje, "Error", wx.OK | wx.ICON_ERROR))
        cuadro.SetOKLabel("&Aceptar")
        self._mostrar(cuadro)
        self.assertLessEqual(cuadro.GetSize().height, 768)
        textos = _estaticos(cuadro)
        self.assertEqual(len(textos), 1)
        self.assertEqual(textos[0].GetLabel(), principal)
        campos = _campos(cuadro)
        self.assertEqual(len(campos), 1)
        campo = campos[0]
        self.assertEqual(campo.GetValue(), resto)
        self.assertEqual(campo.GetName(), "Mensaje")
        self.assertFalse(campo.IsEditable())
        self.assertTrue(campo.GetWindowStyleFlag() & wx.TE_READONLY)
        self.assertFalse(campo.GetWindowStyleFlag() & wx.TE_NO_VSCROLL)
        self.assertEqual(
            campo.GetWindowStyleFlag() & wx.BORDER_MASK,
            wx.BORDER_NONE)

    def test_mensaje_corto_no_tiene_campo(self):
        cuadro = self._cuadro("¿Seguir?", "Prueba",
                              wx.OK | wx.CANCEL | wx.ICON_QUESTION)
        cuadro.SetOKCancelLabels("&Sí", "&No")
        self._mostrar(cuadro)
        self.assertEqual(_campos(cuadro), [])


class TestTextosYAccesibilidad(BaseCuadro):

    def test_estaticos_antes_de_botones_y_sin_control_vacio(self):
        cuadro = self._mostrar(self._cuadro(
            "Primera frase. Segunda frase.", "Prueba"))
        contenedor = _contenedor(cuadro)
        hijos = list(contenedor.GetChildren())
        textos = [h for h in hijos if isinstance(h, wx.StaticText)]
        botones = [h for h in hijos if isinstance(h, wx.Button)]
        self.assertEqual(len(textos), 2)
        self.assertEqual(textos[0].GetLabel(), "Primera frase.")
        self.assertEqual(textos[1].GetLabel(), "Segunda frase.")
        self.assertLess(hijos.index(textos[0]), hijos.index(botones[0]))
        self.assertLess(hijos.index(textos[1]), hijos.index(botones[0]))
        cuadro_corto = self._mostrar(self._cuadro("Hola.", "Prueba"))
        self.assertEqual(len(_estaticos(cuadro_corto)), 1)

    def test_el_ampersand_del_mensaje_se_ve_y_se_lee_como_uno(self):
        cuadro = self._mostrar(self._cuadro("Listo & hecho.", "Prueba"))
        texto = _estaticos(cuadro)[0]
        self.assertEqual(
            wx.Control.RemoveMnemonics(texto.GetLabel()), "Listo & hecho.")

    def test_nombre_de_cada_boton_sin_ampersand(self):
        cuadro = self._cuadro("¿Seguir?", "Prueba",
                              wx.OK | wx.CANCEL | wx.ICON_QUESTION)
        cuadro.SetOKCancelLabels("&Sí", "&No")
        self.assertEqual(
            [boton.GetName() for boton in _botones(cuadro)],
            ["Sí", "No"])

    def test_el_foco_inicial_es_el_predeterminado(self):
        cuadro = self._mostrar(self._cuadro(
            "¿Seguir?", "Prueba",
            wx.OK | wx.CANCEL | wx.ICON_QUESTION | wx.CANCEL_DEFAULT))
        cuadro.SetOKCancelLabels("&Sí", "&No")
        self.assertIs(wx.Window.FindFocus(), _botones(cuadro)[1])
        cuadro = self._mostrar(self._cuadro(
            "¿Igualar?", "Prueba",
            wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION))
        cuadro.SetYesNoCancelLabels("&Sí", "&No", "&Cancelar")
        self.assertIs(wx.Window.FindFocus(), _botones(cuadro)[2])

    def test_centrado_y_sin_redimensionar(self):
        with mock.patch.object(CuadroMensaje, "Centre") as centrar, \
                mock.patch.object(CuadroMensaje, "CentreOnParent") as sobre:
            cuadro = self._cuadro()
        centrar.assert_called_once_with()
        sobre.assert_not_called()
        estilo = cuadro.GetWindowStyleFlag()
        self.assertFalse(estilo & wx.RESIZE_BORDER)
        self.assertTrue(estilo & wx.FRAME_NO_TASKBAR)
        padre = wx.Frame(None)
        self.addCleanup(destruir, padre)
        with mock.patch.object(CuadroMensaje, "Centre") as centrar, \
                mock.patch.object(CuadroMensaje, "CentreOnParent") as sobre:
            CuadroMensaje(padre, "¿Seguir?", "Prueba",
                          wx.OK | wx.CANCEL | wx.ICON_QUESTION)
        centrar.assert_not_called()
        sobre.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
