# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Rejilla común y orden de Tab de los cinco cuadros de edición.

Abre ventanas.
"""

import contextlib
import copy
import tempfile
import unittest
from unittest import mock

import wx

from guyrapu.core import paths
from guyrapu.interaction import medios_guardados
from guyrapu.obs import descripcion_estilo, estilos_aviso
from guyrapu.ui import (comando_cuadro, disparador_cuadro, estilo_cuadro,
                        formulario, mensaje_automatico_cuadro, meta_cuadro)
from guyrapu.ui.skin import letra
from tests.letras_acceso import ingles
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

AYUDA_TARJETA = ("Puedes usar {usuario}, {cantidad}, {regalo}, {texto} y "
                 "{contador}.")


def _campos(cuadro):
    panel = cuadro.GetChildren()[0]
    return [hijo for hijo in panel.GetChildren()
            if not isinstance(hijo, (wx.StaticText, wx.CheckBox, wx.Button))]


def _fondo(panel, controles, notas=()):
    altura = 0
    for control in controles:
        rect = rect_visible(control)
        altura = max(altura, rect.y + rect.height)
    for hijo in panel.GetChildren():
        if (isinstance(hijo, wx.StaticText)
                and hijo.GetLabel() in notas):
            altura = max(altura, hijo.GetPosition().y
                         + hijo.GetSize().height)
    return altura


def _control_del_foco(foco, esperados):
    for control in esperados:
        actual = foco
        while actual is not None:
            if actual is control:
                return control
            actual = actual.GetParent()
    return None


class BaseRejilla(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        medios_guardados.guardar(paths.medios(), [{
            "nombre": "aplauso.gif", "tipo": "imagen",
            "archivo": "aplauso.gif"}])

    def _armar(self, cuadro):
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        cuadro.Layout()
        self.addCleanup(cuadro.Hide)
        return cuadro

    def _comando(self, datos=None):
        return self._armar(
            comando_cuadro.DialogoComando(None, datos or {}, ()))

    def _alerta(self, datos=None):
        return self._armar(
            disparador_cuadro.DialogoDisparador(None, datos or {}, ()))

    def _estilo(self, datos=None):
        return self._armar(estilo_cuadro.DialogoEstilo(None, datos, ()))

    def _meta(self, datos=None):
        return self._armar(meta_cuadro.DialogoMeta(None, datos or {}, ()))

    def _mensaje(self, datos=None):
        return self._armar(
            mensaje_automatico_cuadro.DialogoMensaje(
                None, datos or {}, ()))

    def _tab(self, cuadro, esperados):
        cuadro.Show()
        try:
            wx.Yield()
            for indice, control in enumerate(esperados):
                foco = wx.Window.FindFocus()
                self.assertIs(
                    _control_del_foco(foco, esperados), control,
                    control.GetName())
                if indice < len(esperados) - 1:
                    self.assertTrue(
                        foco.Navigate(wx.NavigationKeyEvent.IsForward),
                        control.GetName())
                    wx.Yield()
        finally:
            cuadro.Hide()

    def _aceptar(self, cuadro):
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._al_aceptar(None)
        cerrar.assert_called_once_with(wx.ID_OK)


class TestP1Celdas(BaseRejilla):

    def test_p1_los_cinco_cuadros_usan_la_misma_rejilla(self):
        self.assertEqual(formulario.ANCHO_CELDA, 228)
        self.assertEqual(formulario.ANCHO_COLUMNA, 472)
        self.assertEqual(formulario.ENTRE_COLUMNAS_DE_CUADRO, 24)
        izquierda = formulario.MARGEN
        derecha = formulario.MARGEN + formulario.ANCHO_COLUMNA + 24
        inicios = {
            izquierda,
            izquierda + formulario.ANCHO_CELDA + formulario.ENTRE_COLUMNAS,
            derecha,
            derecha + formulario.ANCHO_CELDA + formulario.ENTRE_COLUMNAS,
        }
        anchos = {formulario.ANCHO_CELDA, formulario.ANCHO_COLUMNA,
                  formulario.ANCHO_NUMERICO}
        casos = (("comando", self._comando()),
                 ("alerta", self._alerta()),
                 ("estilo", self._estilo()),
                 ("meta", self._meta()),
                 ("mensaje", self._mensaje()))
        for nombre, cuadro in casos:
            for control in _campos(cuadro):
                rect = rect_visible(control)
                with self.subTest(cuadro=nombre, control=control.GetName()):
                    self.assertIn(rect.x, inicios,
                                  f"{nombre}/{control.GetName()}")
                    self.assertIn(rect.width, anchos,
                                  f"{nombre}/{control.GetName()}")

    def test_p1_el_valor_de_fabrica_de_cada_desplegable_cabe_en_su_campo(self):
        for codigo, contexto in (("es", contextlib.nullcontext),
                                 ("en", ingles)):
            with self.subTest(idioma=codigo), contexto():
                casos = (("comando", self._comando()),
                         ("alerta", self._alerta()),
                         ("estilo", self._estilo()),
                         ("meta", self._meta()),
                         ("mensaje", self._mensaje()))
                for nombre, cuadro in casos:
                    for control in _campos(cuadro):
                        if not isinstance(control, wx.Choice):
                            continue
                        dc = wx.ClientDC(control)
                        dc.SetFont(letra.fuente(16))
                        sel = control.GetStringSelection()
                        largo = dc.GetTextExtent(sel).x + control.FromDIP(52)
                        ancho = rect_visible(control).width
                        with self.subTest(cuadro=nombre,
                                          control=control.GetName()):
                            self.assertLessEqual(
                                largo, ancho, f"{sel!r} en {codigo}")


class TestP2Columnas(BaseRejilla):

    def _bordes(self, cuadro, izquierda, derecha, notas_izq=(),
                notas_der=()):
        panel = cuadro.GetChildren()[0]
        return (_fondo(panel, izquierda, notas_izq),
                _fondo(panel, derecha, notas_der))

    def test_p2_las_columnas_terminan_a_la_misma_altura(self):
        comando = self._comando()
        izquierda, derecha = self._bordes(
            comando,
            (comando.txt_palabra, comando.txt_alias,
             comando.cho_ubicacion, comando.cho_atajo),
            (comando.txt_respuesta, comando.cho_destino, comando.cho_medio,
             comando.sp_segundos, comando.cho_estilo))
        self.assertLessEqual(abs(izquierda - derecha), 4)

        alerta = self._alerta()
        izquierda, derecha = self._bordes(
            alerta,
            (alerta.txt_nombre, alerta.cho_evento, alerta.txt_minimo,
             alerta.txt_regalo),
            (alerta.txt_tarjeta, alerta.cho_destino, alerta.cho_medio,
             alerta.sp_segundos, alerta.cho_estilo),
            notas_izq=("Déjalo vacío para cualquier regalo.",),
            notas_der=(AYUDA_TARJETA,))
        self.assertLessEqual(abs(izquierda - derecha), 4)

        estilo = self._estilo()
        izquierda, derecha = self._bordes(
            estilo,
            (estilo.txt_nombre, estilo.cho_fuente, estilo.sp_tamano,
             estilo.cho_color_texto, estilo.chk_negrita),
            (estilo.cho_color_contorno, estilo.sp_ancho,
             estilo.cho_color_fondo, estilo.sp_opacidad,
             estilo.chk_esquinas, estilo.chk_sombra,
             estilo.cho_alineacion, estilo.cho_zona))
        self.assertLessEqual(abs(izquierda - derecha), 4)

    def test_p2_la_ultima_seccion_va_debajo_con_cuatro_campos_en_un_renglon(
            self):
        casos = ((self._comando(), "Permiso y espera",
                  ("cho_permiso", "txt_nombres", "sp_espera", "sp_persona")),
                 (self._alerta(), "Permiso y espera",
                  ("cho_permiso", "txt_nombres", "sp_espera", "sp_persona")),
                 (self._estilo(), "Animación",
                  ("cho_entrada", "sp_ms_entrada", "cho_salida",
                   "sp_ms_salida")))
        for cuadro, titulo, nombres in casos:
            panel = cuadro.GetChildren()[0]
            with self.subTest(cuadro=type(cuadro).__name__):
                rotulo = next(
                    hijo for hijo in panel.GetChildren()
                    if isinstance(hijo, wx.StaticText)
                    and hijo.GetLabel() == titulo)
                controles = [getattr(cuadro, nombre) for nombre in nombres]
                rects = [rect_visible(control) for control in controles]
                self.assertEqual(len({rect.y for rect in rects}), 1)
                self.assertGreater(rects[0].y, rotulo.GetPosition().y)
                for control in controles:
                    self.assertGreater(
                        rect_visible(control).y,
                        rotulo.GetPosition().y + rotulo.GetSize().height)

    def test_p2_p3_entre_secciones_hay_veintiocho_pixeles(self):
        self.assertEqual(formulario.ANTES_DE_TITULO, 28)
        comando = self._comando()
        panel = comando.GetChildren()[0]
        titulos = {
            hijo.GetLabel(): hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and formulario.es_titulo_de_seccion(hijo)}
        fondo = max(
            _fondo(panel, (comando.txt_palabra, comando.txt_alias,
                           comando.cho_ubicacion, comando.cho_atajo)),
            _fondo(panel, (comando.txt_respuesta, comando.cho_destino,
                           comando.cho_medio, comando.sp_segundos,
                           comando.cho_estilo)))
        self.assertEqual(
            titulos["Permiso y espera"].GetPosition().y - fondo, 28)

        alerta = self._alerta()
        panel = alerta.GetChildren()[0]
        titulos = {
            hijo.GetLabel(): hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and formulario.es_titulo_de_seccion(hijo)}
        fondo = max(
            _fondo(panel, (alerta.txt_nombre, alerta.cho_evento,
                           alerta.txt_minimo, alerta.txt_regalo),
                   ("Déjalo vacío para cualquier regalo.",)),
            _fondo(panel, (alerta.txt_tarjeta, alerta.cho_destino,
                           alerta.cho_medio, alerta.sp_segundos,
                           alerta.cho_estilo), (AYUDA_TARJETA,)))
        self.assertEqual(
            titulos["Permiso y espera"].GetPosition().y - fondo, 28)

        estilo = self._estilo()
        panel = estilo.GetChildren()[0]
        titulos = {
            hijo.GetLabel(): hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and formulario.es_titulo_de_seccion(hijo)}
        self.assertEqual(titulos["Texto"].GetPosition().y
                         - _fondo(panel, (estilo.txt_nombre,)), 28)
        self.assertEqual(
            titulos["Posición"].GetPosition().y
            - _fondo(panel, (estilo.chk_esquinas, estilo.chk_sombra)),
            28)
        fondo = max(
            _fondo(panel, (estilo.chk_negrita,)),
            _fondo(panel, (estilo.cho_zona,)))
        self.assertEqual(
            titulos["Animación"].GetPosition().y - fondo, 28)

        mensaje = self._mensaje()
        panel = mensaje.GetChildren()[0]
        titulos = {
            hijo.GetLabel(): hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and formulario.es_titulo_de_seccion(hijo)}
        self.assertEqual(titulos["Contenido"].GetPosition().y
                         - _fondo(panel, (mensaje.txt_nombre,)), 28)
        self.assertEqual(
            titulos["Frecuencia"].GetPosition().y
            - _fondo(panel, (mensaje.cho_estilo, mensaje.sp_segundos)),
            28)

    def test_p3_las_casillas_van_al_final_encima_de_aceptar(self):
        comando = self._comando()
        campos = (comando.cho_permiso, comando.txt_nombres,
                  comando.sp_espera, comando.sp_persona)
        self._casillas_al_final(
            comando, (comando.chk_activo, comando.chk_en_lista), campos,
            apiladas=False)
        alerta = self._alerta()
        self._casillas_al_final(
            alerta, (alerta.chk_avisar,),
            (alerta.cho_permiso, alerta.txt_nombres,
             alerta.sp_espera, alerta.sp_persona), apiladas=False)
        meta = self._meta()
        self._casillas_al_final(
            meta, (meta.chk_en_video, meta.chk_avisar),
            (meta.sp_objetivo, meta.cho_estilo, meta.cho_festejo),
            apiladas=True)
        mensaje = self._mensaje()
        self._casillas_al_final(
            mensaje, (mensaje.chk_activo,),
            (mensaje.sp_min, mensaje.sp_max, mensaje.sp_entre),
            apiladas=False)

    def _casillas_al_final(self, cuadro, casillas, campos, *, apiladas):
        panel = cuadro.GetChildren()[0]
        fondo = _fondo(panel, campos)
        rects = [rect_visible(casilla) for casilla in casillas]
        if apiladas:
            for anterior, siguiente in zip(rects, rects[1:]):
                self.assertGreaterEqual(
                    siguiente.y, anterior.y + anterior.height)
                self.assertEqual(anterior.x, siguiente.x)
        else:
            self.assertEqual(len({rect.y for rect in rects}), 1)
        for rect in rects:
            self.assertGreater(rect.y, fondo)
            self.assertLessEqual(
                rect.y + rect.height, cuadro.btn_aceptar.GetRect().y)


class TestCasillasAlineadas(BaseRejilla):

    def test_la_segunda_casilla_empieza_donde_su_campo_de_columna(self):
        comando = self._comando()
        self.assertLessEqual(
            abs(rect_visible(comando.chk_activo).x
                - rect_visible(comando.txt_palabra).x), 2)
        self.assertLessEqual(
            abs(rect_visible(comando.chk_en_lista).x
                - rect_visible(comando.txt_respuesta).x), 2)
        estilo = self._estilo()
        self.assertLessEqual(
            abs(rect_visible(estilo.chk_esquinas).x
                - rect_visible(estilo.cho_color_contorno).x), 2)
        self.assertLessEqual(
            abs(rect_visible(estilo.chk_sombra).x
                - rect_visible(estilo.sp_ancho).x), 2)


class TestP4P5P6Textos(BaseRejilla):

    def test_p4_los_cinco_comparten_los_nombres_de_ajustes(self):
        comando = self._comando()
        alerta = self._alerta()
        self.assertEqual(comando.txt_nombres.GetName(), "Nombres permitidos")
        self.assertEqual(comando.sp_espera.GetName(),
                         "Espera general (segundos)")
        self.assertEqual(comando.txt_nombres.GetName(),
                         alerta.txt_nombres.GetName())
        self.assertEqual(comando.sp_espera.GetName(),
                         alerta.sp_espera.GetName())
        etiquetas = [hijo.GetLabel()
                     for hijo in comando.GetChildren()[0].GetChildren()
                     if isinstance(hijo, wx.StaticText)]
        self.assertIn("Nombres &permitidos:", etiquetas)
        self.assertIn("Espera &general (segundos):", etiquetas)
        mensaje = self._mensaje()
        self.assertEqual(mensaje.chk_activo.GetName(), "Activado")
        self.assertEqual(mensaje.chk_activo.GetLabel(), "Acti&vado")

    def test_p5_las_ayudas_se_ven_y_quedan_en_el_nombre(self):
        comando = self._comando()
        self.assertEqual(comando.txt_alias.GetName(),
                         "Alias. Separa los alias con comas.")
        panel = comando.GetChildren()[0]
        nota = next(hijo for hijo in panel.GetChildren()
                    if isinstance(hijo, wx.StaticText)
                    and hijo.GetLabel() == "Separa los alias con comas.")
        self.assertTrue(nota.IsShown())
        rect = rect_visible(comando.txt_alias)
        self.assertGreater(nota.GetPosition().y, rect.y + rect.height)
        self.assertLess(nota.GetPosition().y,
                        comando.cho_ubicacion.GetRect().y)

        alerta = self._alerta()
        self.assertEqual(alerta.txt_tarjeta.GetName(),
                         "Texto. " + AYUDA_TARJETA)
        panel = alerta.GetChildren()[0]
        nota = next(hijo for hijo in panel.GetChildren()
                    if isinstance(hijo, wx.StaticText)
                    and hijo.GetLabel() == AYUDA_TARJETA)
        self.assertTrue(nota.IsShown())
        rect = rect_visible(alerta.txt_tarjeta)
        self.assertGreater(nota.GetPosition().y, rect.y + rect.height)
        nota_regalo = next(
            hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "Déjalo vacío para cualquier regalo.")
        self.assertGreater(
            nota_regalo.GetPosition().y,
            alerta.txt_regalo.GetRect().y
            + alerta.txt_regalo.GetRect().height)

    def test_p6_el_estilo_junta_posicion_y_cambia_sus_rotulos(self):
        estilo = self._estilo()
        self.assertEqual(estilo.sp_tamano.GetName(),
                         "Tamaño (% del vídeo)")
        self.assertEqual(estilo.sp_ms_entrada.GetName(),
                         "Entrada (milisegundos)")
        self.assertEqual(estilo.sp_ms_salida.GetName(),
                         "Salida (milisegundos)")
        self.assertEqual(estilo.cho_zona.GetString(0),
                         "Según la orientación")
        panel = estilo.GetChildren()[0]
        etiquetas = [hijo.GetLabel() for hijo in panel.GetChildren()
                     if isinstance(hijo, wx.StaticText)]
        self.assertIn("&Tamaño (% del vídeo):", etiquetas)
        self.assertIn("Ent&rada (milisegundos):", etiquetas)
        self.assertIn("Sal&ida (milisegundos):", etiquetas)
        titulos = {
            hijo.GetLabel(): hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and formulario.es_titulo_de_seccion(hijo)}
        self.assertEqual(
            set(titulos),
            {"Estilo", "Texto", "Contorno y fondo", "Posición",
             "Animación"})
        self.assertEqual(titulos["Posición"].GetPosition().x,
                         titulos["Contorno y fondo"].GetPosition().x)
        self.assertGreater(titulos["Posición"].GetPosition().y,
                           titulos["Contorno y fondo"].GetPosition().y)
        rect_alineacion = rect_visible(estilo.cho_alineacion)
        rect_zona = rect_visible(estilo.cho_zona)
        self.assertEqual(rect_alineacion.y, rect_zona.y)
        self.assertGreater(rect_alineacion.y,
                           titulos["Posición"].GetPosition().y)
        texto = descripcion_estilo.describir(estilos_aviso.FABRICA[0])
        self.assertIn("Según la orientación del vídeo", texto)
        self.assertIn("5 % del lado menor del vídeo", texto)


class TestOrdenDeTab(BaseRejilla):

    def test_comando_sigue_el_orden_visual(self):
        cuadro = self._comando()
        self._tab(cuadro, [
            cuadro.txt_palabra, cuadro.txt_alias, cuadro.cho_ubicacion,
            cuadro.cho_atajo, cuadro.txt_respuesta, cuadro.cho_destino,
            cuadro.cho_medio, cuadro.sp_segundos, cuadro.cho_estilo,
            cuadro.cho_permiso, cuadro.txt_nombres, cuadro.sp_espera,
            cuadro.sp_persona, cuadro.chk_activo, cuadro.chk_en_lista,
            cuadro.btn_aceptar, cuadro.btn_cancelar])

    def test_alerta_sigue_el_orden_visual(self):
        cuadro = self._alerta()
        self._tab(cuadro, [
            cuadro.txt_nombre, cuadro.cho_evento, cuadro.txt_minimo,
            cuadro.txt_regalo, cuadro.txt_tarjeta, cuadro.cho_destino,
            cuadro.cho_medio, cuadro.sp_segundos, cuadro.cho_estilo,
            cuadro.cho_permiso, cuadro.txt_nombres, cuadro.sp_espera,
            cuadro.sp_persona, cuadro.chk_avisar, cuadro.btn_aceptar,
            cuadro.btn_cancelar])

    def test_estilo_sigue_el_orden_visual(self):
        cuadro = self._estilo()
        self._tab(cuadro, [
            cuadro.txt_nombre, cuadro.cho_fuente, cuadro.sp_tamano,
            cuadro.cho_color_texto, cuadro.chk_negrita,
            cuadro.cho_color_contorno, cuadro.sp_ancho,
            cuadro.cho_color_fondo, cuadro.sp_opacidad,
            cuadro.chk_esquinas, cuadro.chk_sombra, cuadro.cho_alineacion,
            cuadro.cho_zona, cuadro.cho_entrada, cuadro.sp_ms_entrada,
            cuadro.cho_salida, cuadro.sp_ms_salida, cuadro.btn_aceptar,
            cuadro.btn_cancelar])

    def test_meta_sigue_el_orden_visual(self):
        cuadro = self._meta()
        self._tab(cuadro, [
            cuadro.txt_nombre, cuadro.cho_que_cuenta, cuadro.sp_objetivo,
            cuadro.cho_estilo, cuadro.cho_festejo, cuadro.chk_en_video,
            cuadro.chk_avisar, cuadro.btn_aceptar, cuadro.btn_cancelar])

    def test_mensaje_sigue_el_orden_visual(self):
        cuadro = self._mensaje()
        self._tab(cuadro, [
            cuadro.txt_nombre, cuadro.txt_texto, cuadro.cho_destino,
            cuadro.cho_medio, cuadro.sp_segundos, cuadro.cho_estilo,
            cuadro.sp_min, cuadro.sp_max, cuadro.sp_entre,
            cuadro.chk_activo, cuadro.btn_aceptar, cuadro.btn_cancelar])


class TestP7Guardado(BaseRejilla):

    def test_p7_el_comando_vuelve_como_entro(self):
        original = {
            "nombre": "hola", "alias": ["hi"], "respuesta": "Hola",
            "medio": "", "destino": "video", "permiso": "todos",
            "nombres": [], "espera_general": 5.0, "espera_persona": 30.0,
            "activo": True, "estilo": "clasico", "segundos": 8,
            "especial": "", "en_lista": True, "ubicacion": "principio",
            "atajo": 0,
        }
        cuadro = self._comando(copy.deepcopy(original))
        self._aceptar(cuadro)
        self.assertEqual(cuadro.datos(), original)

    def test_p7_la_alerta_vuelve_como_entro(self):
        original = {
            "nombre": "aviso", "cuando": "evento", "evento": "superchat",
            "minimo": 5.0, "regalo": "Lion", "medio": "", "destino": "video",
            "tarjeta": "Gracias", "estilo": "clasico", "segundos": 8,
            "permiso": "todos", "nombres": [], "espera_general": 5.0,
            "espera_persona": 30.0, "activo": True, "avisar": False,
        }
        cuadro = self._alerta(copy.deepcopy(original))
        self._aceptar(cuadro)
        self.assertEqual(cuadro.datos(), original)

    def test_p7_el_estilo_vuelve_como_entro(self):
        original = dict(estilos_aviso.FABRICA[0], clave="mio", nombre="Mío")
        cuadro = self._estilo(copy.deepcopy(original))
        self._aceptar(cuadro)
        self.assertEqual(cuadro.datos(), original)

    def test_p7_la_meta_vuelve_como_entro(self):
        original = {
            "nombre": "Viaje", "que_cuenta": "regalos", "objetivo": 42,
            "estilo": "clasico", "festejo": "", "activa": True,
            "en_video": True, "avisar": True,
        }
        cuadro = self._meta(copy.deepcopy(original))
        self._aceptar(cuadro)
        self.assertEqual(cuadro.datos(), original)

    def test_p7_el_mensaje_vuelve_como_entro(self):
        original = {
            "nombre": "aviso", "texto": "Hola", "destino": "video",
            "medio": "", "estilo": "banda", "segundos_pantalla": 25,
            "minutos_min": 10, "minutos_max": 20, "mensajes_entre": 3,
            "activo": False,
        }
        cuadro = self._mensaje(copy.deepcopy(original))
        self._aceptar(cuadro)
        self.assertEqual(cuadro.datos(), original)


if __name__ == "__main__":
    unittest.main()
