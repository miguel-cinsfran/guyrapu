# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del botón de Guy, con ventanas de verdad."""

import time
import unittest
from unittest import mock

import wx

from guyrapu.ui import tema
from guyrapu.ui.guy import boton as modulo_boton
from guyrapu.ui.guy import escena, pintor, textos, vida
from tests.ventanas_prueba import app_de_prueba, destruir


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


class TestBotonGuy(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Frame(None)
        self.addCleanup(destruir, self.ventana)
        self.anuncios = []
        self.sonidos = []

    def _crear(self, mostrar=True, movimiento=vida.TODO, **extra):
        kwargs = dict(anunciar=self.anuncios.append,
                      sonar=self.sonidos.append, movimiento=movimiento)
        kwargs.update(extra)
        boton = modulo_boton.BotonGuy(
            self.ventana, "#0A3634", **kwargs)
        self.addCleanup(destruir, boton)
        if mostrar:
            self.ventana.Show()
            boton.Show()
            wx.Yield()
        return boton

    @staticmethod
    def _pulsar(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)

    @staticmethod
    def _relojes(boton):
        return [valor for valor in vars(boton).values()
                if isinstance(valor, wx.Timer)]

    @staticmethod
    def _pixel(mapa, x, y):
        imagen = mapa.ConvertToImage()
        return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                imagen.GetBlue(x, y))

    def test_tamano_inicial_y_minimo(self):
        boton = self._crear(mostrar=False)
        self.assertEqual(
            wx.Size(boton.FromDIP(236), boton.FromDIP(120)),
            boton.GetMinSize())
        self.assertEqual(
            wx.Size(boton.FromDIP(236), boton.FromDIP(212)),
            boton.GetSize())

    def test_el_cielo_pasa_en_1600_ms_y_si_cambia_empieza_por_el_destino(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                boton.poner_estado("en pausa", vida.EN_PAUSA)
            self.assertEqual(vida.SIN_CONEXION, boton._desde)
            self.assertTrue(boton._reloj_animacion.IsRunning())
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.8
                mapa = boton._dibujar_mapa(236, 212)
            mitad = escena.entre(vida.SIN_CONEXION, vida.EN_PAUSA, .5)[0]
            self.assertEqual(_rgb(mitad), self._pixel(mapa, 0, 0))
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.8
                boton.poner_estado("leyendo el chat", vida.LEYENDO)
                self.assertEqual(vida.EN_PAUSA, boton._desde)
                mapa = boton._dibujar_mapa(236, 212)
            self.assertEqual(
                _rgb(escena.CIELOS[vida.EN_PAUSA][0]),
                self._pixel(mapa, 0, 0))
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1002.4
                boton._al_cuadro(None)
            self.assertIsNone(boton._desde)
            self.assertFalse(boton._reloj_animacion.IsRunning())
            mapa = boton._dibujar_mapa(236, 212)
            self.assertEqual(
                _rgb(escena.CIELOS[vida.LEYENDO][0]),
                self._pixel(mapa, 0, 0))

    def test_sin_animaciones_o_sin_movimiento_todo_el_cielo_cambia_de_golpe(self):
        for animaciones, movimiento in ((False, vida.TODO),
                                        (True, vida.AL_TOCAR)):
            with self.subTest(animaciones=animaciones,
                              movimiento=movimiento):
                with mock.patch.object(modulo_boton,
                                       "_animaciones_activas",
                                       return_value=animaciones):
                    boton = self._crear(mostrar=True,
                                        movimiento=movimiento)
                    boton.poner_estado("en pausa", vida.EN_PAUSA)
                    self.assertIsNone(boton._desde)
                    self.assertFalse(
                        boton._reloj_animacion.IsRunning())
                    mapa = boton._dibujar_mapa(236, 212)
                    self.assertEqual(
                        _rgb(escena.CIELOS[vida.EN_PAUSA][0]),
                        self._pixel(mapa, 0, 0))

    def test_ocultarlo_a_mitad_del_paso_del_cielo_para_el_reloj(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 500.0
                boton.poner_estado("en pausa", vida.EN_PAUSA)
            self.assertEqual(vida.SIN_CONEXION, boton._desde)
            self.assertTrue(boton._reloj_animacion.IsRunning())
            boton.Hide()
            wx.Yield()
            self.assertFalse(any(reloj.IsRunning()
                                 for reloj in self._relojes(boton)))
            self.assertIsNone(boton._desde)
            mapa = boton._dibujar_mapa(236, 212)
            self.assertEqual(
                _rgb(escena.CIELOS[vida.EN_PAUSA][0]),
                self._pixel(mapa, 0, 0))

    def test_el_dibujo_llena_el_ancho_y_se_recorta_solo_por_arriba(self):
        boton = self._crear(mostrar=False)
        entero = boton._dibujar_mapa(236, 212).ConvertToImage()
        recortado = boton._dibujar_mapa(236, 120).ConvertToImage()
        for fila in range(30):
            for x in range(236):
                with self.subTest(fila=fila, x=x):
                    self.assertEqual(
                        (entero.GetRed(x, 211 - fila),
                         entero.GetGreen(x, 211 - fila),
                         entero.GetBlue(x, 211 - fila)),
                        (recortado.GetRed(x, 119 - fila),
                         recortado.GetGreen(x, 119 - fila),
                         recortado.GetBlue(x, 119 - fila)))

    def test_el_anillo_de_foco_se_ve_en_los_cuatro_cielos(self):
        self.assertEqual("#EAF5F3", modulo_boton.COLOR_FOCO)
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=False):
            boton = self._crear(mostrar=False)
            boton.HasFocus = lambda: True
            for situacion in (vida.SIN_CONEXION, vida.EN_PAUSA,
                              vida.LEYENDO, vida.AL_AIRE):
                with self.subTest(situacion=situacion):
                    boton.poner_estado(f"estado {situacion}", situacion)
                    mapa = boton._dibujar_mapa(236, 212)
                    self.assertEqual(
                        _rgb(modulo_boton.COLOR_FOCO),
                        self._pixel(mapa, 118, 1))

    def test_mientras_guy_se_mueve_no_se_redibuja_la_escena(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=False)
            llamadas = []
            original = modulo_boton.figura.fondo

            def contar(*args, **kwargs):
                llamadas.append(1)
                return original(*args, **kwargs)

            with mock.patch.object(modulo_boton.figura, "fondo",
                                   side_effect=contar):
                boton._dibujar_mapa(236, 212)
                self.assertEqual(1, len(llamadas))
                llamadas.clear()
                boton._gesto = "aletear"
                boton._inicio = 100.0
                for ms in range(0, 2201, 33):
                    with mock.patch.object(modulo_boton, "time") as reloj:
                        reloj.monotonic.return_value = (
                            100.0 + ms / 1000.0)
                        boton._dibujar_mapa(236, 212)
                self.assertEqual([], llamadas)

    def test_el_paisaje_guardado_no_se_usa_en_otra_situacion(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=False):
            boton = self._crear(mostrar=False)
            for situacion in (vida.EN_PAUSA, vida.LEYENDO):
                boton.poner_estado(f"estado {situacion}", situacion)
                mapa = boton._dibujar_mapa(236, 212)
                self.assertEqual(_rgb(escena.CIELOS[situacion][0]),
                                 self._pixel(mapa, 0, 0))

    def test_la_gran_campanada_enciende_el_sol(self):
        boton = self._crear(mostrar=False)
        quieta = boton._pose_actual()
        with mock.patch.object(modulo_boton.figura, "fondo",
                               wraps=modulo_boton.figura.fondo) as fondo:
            boton._mapa_escena(236, 212, quieta)
            boton._mapa_escena(236, 212, {**quieta, "gran": .8})
        self.assertEqual([0.0, .8],
                         [llamada.args[3] for llamada in fondo.call_args_list])

    def test_cambiar_de_tamano_no_acumula_escenas(self):
        boton = self._crear(mostrar=False)
        for ancho in range(236, 256):
            boton._dibujar_mapa(ancho, 212)
        self.assertEqual(1, len(boton._escenas))

    def test_el_nombre_exacto_en_cada_estado_y_no_cambia_al_tocarlo(self):
        boton = self._crear(mostrar=False)
        for texto, situacion in (
                ("sin conexión", vida.SIN_CONEXION),
                ("leyendo el chat", vida.LEYENDO),
                ("en pausa", vida.EN_PAUSA),
                ("al aire", vida.AL_AIRE)):
            with self.subTest(texto=texto):
                boton.poner_estado(texto, situacion)
                self.assertEqual(f"Guy: {texto}", boton.GetName())
                self.assertEqual(f"Guy: {texto}", boton.GetLabel())
        boton.poner_estado("leyendo el chat", vida.LEYENDO)
        nombre = boton.GetName()
        self._pulsar(boton)
        self.assertEqual(nombre, boton.GetName())

    def test_al_activarlo_anuncia_y_suena_y_al_esperar_no_llama(self):
        boton = self._crear(mostrar=True)
        self._pulsar(boton)
        self.assertEqual(1, len(self.anuncios))
        frases = {texto for grupo in textos.TEXTOS.values()
                  for texto in grupo}
        frases |= {texto for grupo in textos.FRASES_DE_SITUACION.values()
                   for texto in grupo}
        self.assertIn(self.anuncios[0], frases)
        self.assertEqual(["campana"], self.sonidos)
        boton._proxima_espera = time.monotonic() - 1
        boton._proximo_parpadeo = time.monotonic() + 100
        boton._al_ocio(None)
        self.assertEqual(1, len(self.anuncios))
        self.assertEqual(["campana"], self.sonidos)

    def test_oculto_no_deja_relojes_andando(self):
        boton = self._crear(mostrar=True)
        relojes = self._relojes(boton)
        self.assertEqual(2, len(relojes))
        self.assertTrue(any(reloj.IsRunning() for reloj in relojes))
        boton.Hide()
        wx.Yield()
        self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
        boton.Show()
        wx.Yield()
        self.assertTrue(any(reloj.IsRunning() for reloj in relojes))

    def test_minimizado_no_deja_relojes_andando(self):
        boton = self._crear(mostrar=True)
        relojes = self._relojes(boton)
        self.ventana.Iconize(True)
        wx.Yield()
        self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
        self.ventana.Iconize(False)
        wx.Yield()
        self.assertTrue(any(reloj.IsRunning() for reloj in relojes))

    def test_destruido_no_deja_relojes_andando(self):
        boton = self._crear(mostrar=True)
        relojes = self._relojes(boton)
        boton.Destroy()
        for reloj in relojes:
            self.assertFalse(reloj.IsRunning())

    def test_sin_animaciones_no_se_mueve_pero_responde(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=False):
            boton = self._crear(mostrar=True)
            relojes = self._relojes(boton)
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
            self._pulsar(boton)
            self.assertEqual(1, len(self.anuncios))
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))

    def test_con_movimiento_al_tocar_solo_se_mueve_al_tocarlo(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True, movimiento=vida.AL_TOCAR)
            relojes = self._relojes(boton)
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
            self._pulsar(boton)
            self.assertTrue(boton._reloj_animacion.IsRunning())

    def test_con_movimiento_ninguno_responde_sin_moverse(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True, movimiento=vida.NINGUNO)
            relojes = self._relojes(boton)
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
            self._pulsar(boton)
            self.assertEqual(1, len(self.anuncios))
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))

    def test_el_pintor_reutiliza_los_colores_en_cache(self):
        self.assertIs(pintor._color("#FFFFFF", 1.0),
                      pintor._color("#FFFFFF", 1.0))

    def test_con_alto_contraste_conserva_el_texto_del_boton(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            boton = self._crear(mostrar=False)
            boton.poner_estado("sin conexión", vida.SIN_CONEXION)
            self.assertEqual("Guy: sin conexión", boton.GetName())
            self.assertEqual("Guy: sin conexión", boton.GetLabel())


if __name__ == "__main__":
    unittest.main()
