# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del botón de Guy, con ventanas de verdad."""

import datetime
import random
import time
import unittest
from unittest import mock

import wx

from guyrapu.core import ventana_tapada
from guyrapu.ui import tema
from guyrapu.ui.guy import boton as modulo_boton
from guyrapu.ui.guy import dibujo as modulo_dibujo
from guyrapu.ui.guy import (
    escena, estados, figura, momento, movimiento, pintor, textos, utileria,
    vida, visitas)
from guyrapu.ui.guy.gestos_monte import SUENA_A
from tests.ventanas_prueba import app_de_prueba, destruir


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def _color_del_cielo(par, desde=None, t=1.0, y=0, alto=212):
    arriba, medio, abajo = escena.entre(desde or par, par, t)[:3]
    paradas = (arriba, escena._tono(arriba, medio, .72), medio, abajo)
    escena_y = y - (alto - figura.ARRIBA - figura.ALTO)
    pos = max(0.0, min(1.0, (escena_y + 148) / (128 + 148)))
    tramo = pos * (len(paradas) - 1)
    i = min(len(paradas) - 2, int(tramo))
    a, b = _rgb(paradas[i]), _rgb(paradas[i + 1])
    return tuple(round(x + (z - x) * (tramo - i)) for x, z in zip(a, b))


class TestBotonGuy(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Frame(None)
        self.addCleanup(destruir, self.ventana)
        self.anuncios = []
        self.sonidos = []

    def _crear(self, mostrar=True, movimiento=vida.TODO, **extra):
        kwargs = dict(anunciar=self.anuncios.append,
                      sonar=self.sonidos.append, movimiento=movimiento,
                      reloj=lambda: datetime.time(12, 0))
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

    def _afirmar_cielo(self, mapa, par, desde=None, t=1.0):
        esperado = _color_del_cielo(par, desde, t)
        visto = self._pixel(mapa, 0, 0)
        for canal, (uno, otro) in enumerate(zip(esperado, visto)):
            self.assertLessEqual(
                abs(uno - otro), 2,
                f"canal {canal}: esperado {esperado}, visto {visto}")

    @staticmethod
    def _mapa_escena(boton, ancho, alto, pose):
        par, desde, t = boton._cielo.ver(modulo_boton.time.monotonic())
        return boton._dibujo.mapa_escena(
            ancho, alto, pose, par, desde, t, boton._color, boton._otro)

    def test_tamano_inicial_y_minimo(self):
        boton = self._crear(mostrar=False)
        self.assertEqual(
            wx.Size(boton.FromDIP(236), boton.FromDIP(160)),
            boton.GetMinSize())
        self.assertEqual(
            wx.Size(boton.FromDIP(236), boton.FromDIP(330)),
            boton.GetSize())

    def test_cruzar_las_18_30_cambia_el_cielo_en_1600_ms_sin_mover_a_guy(self):
        hora = [datetime.time(18, 29)]
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True, reloj=lambda: hora[0])
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                boton.poner_estado("sin conexión", vida.SIN_CONEXION)
                vista = boton._pose_actual(1000.0)
                nombre = boton.GetName()
                boton._proximo_parpadeo = 3000.0
                boton._proxima_espera = 3000.0
                boton._fin_parpadeo = None
                hora[0] = datetime.time(18, 30)
                reloj.monotonic.return_value = 2000.0
                boton._al_ocio(None)
                self.assertEqual(momento.NOCHE, boton._vida.momento)
                self.assertEqual((momento.NOCHE, vida.SIN_CONEXION),
                                 boton._cielo.par)
                self.assertEqual((momento.DIA, vida.SIN_CONEXION),
                                 boton._cielo.desde)
                self.assertEqual(vista, boton._pose_actual(2000.0))
                self.assertEqual(nombre, boton.GetName())
                self.assertEqual([], self.anuncios)
                self.assertEqual([], self.sonidos)
                self.assertTrue(boton._reloj_animacion.IsRunning())
                reloj.monotonic.return_value = 2000.8
                mapa = boton._dibujar_mapa(236, 212)
                t = boton._cielo.ver(2000.8)[2]
                self.assertAlmostEqual(.5, t)
                self._afirmar_cielo(
                    mapa, (momento.NOCHE, vida.SIN_CONEXION),
                    (momento.DIA, vida.SIN_CONEXION), t)
                reloj.monotonic.return_value = 2002.0
                boton._al_cuadro(None)
                self.assertIsNone(boton._cielo.desde)
                mapa = boton._dibujar_mapa(236, 212)
                self._afirmar_cielo(
                    mapa, (momento.NOCHE, vida.SIN_CONEXION))

    def test_el_cielo_pasa_en_1600_ms_y_si_cambia_empieza_por_el_destino(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                boton.poner_estado("en pausa", vida.EN_PAUSA)
            self.assertEqual((momento.DIA, vida.SIN_CONEXION),
                             boton._cielo.desde)
            self.assertTrue(boton._reloj_animacion.IsRunning())
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.8
                mapa = boton._dibujar_mapa(236, 212)
            t = boton._cielo.ver(1000.8)[2]
            self._afirmar_cielo(
                mapa, (momento.DIA, vida.EN_PAUSA),
                (momento.DIA, vida.SIN_CONEXION), t)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.8
                boton.poner_estado("leyendo el chat", vida.LEYENDO)
                self.assertEqual((momento.DIA, vida.EN_PAUSA),
                                 boton._cielo.desde)
                mapa = boton._dibujar_mapa(236, 212)
            self._afirmar_cielo(mapa, (momento.DIA, vida.EN_PAUSA))
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1002.4
                boton._al_cuadro(None)
            self.assertIsNone(boton._cielo.desde)
            self.assertFalse(boton._reloj_animacion.IsRunning())
            mapa = boton._dibujar_mapa(236, 212)
            self._afirmar_cielo(mapa, (momento.DIA, vida.LEYENDO))

    def test_sin_animaciones_o_sin_movimiento_todo_el_cielo_cambia_de_golpe(self):
        for animaciones, movimiento in ((False, vida.TODO),
                                        (True, vida.NINGUNO)):
            with self.subTest(animaciones=animaciones,
                              movimiento=movimiento):
                with mock.patch.object(modulo_boton,
                                       "_animaciones_activas",
                                       return_value=animaciones):
                    boton = self._crear(mostrar=True,
                                        movimiento=movimiento)
                    boton.poner_estado("en pausa", vida.EN_PAUSA)
                    self.assertIsNone(boton._cielo.desde)
                    self.assertFalse(
                        boton._reloj_animacion.IsRunning())
                    mapa = boton._dibujar_mapa(236, 212)
                    self._afirmar_cielo(mapa, (momento.DIA, vida.EN_PAUSA))

    def test_ocultarlo_a_mitad_del_paso_del_cielo_para_el_reloj(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 500.0
                boton.poner_estado("en pausa", vida.EN_PAUSA)
            self.assertEqual((momento.DIA, vida.SIN_CONEXION),
                             boton._cielo.desde)
            self.assertTrue(boton._reloj_animacion.IsRunning())
            boton.Hide()
            wx.Yield()
            self.assertFalse(any(reloj.IsRunning()
                                 for reloj in self._relojes(boton)))
            self.assertIsNone(boton._cielo.desde)
            mapa = boton._dibujar_mapa(236, 212)
            self._afirmar_cielo(mapa, (momento.DIA, vida.EN_PAUSA))

    def test_la_escena_llena_el_ancho_y_se_recorta_solo_por_arriba(self):
        boton = self._crear(mostrar=False)
        entero = self._mapa_escena(boton, 236, 212, {}).ConvertToImage()
        recortado = self._mapa_escena(boton, 236, 120, {}).ConvertToImage()
        for fila in range(30):
            for x in range(236):
                with self.subTest(fila=fila, x=x):
                    arriba = (entero.GetRed(x, 211 - fila),
                              entero.GetGreen(x, 211 - fila),
                              entero.GetBlue(x, 211 - fila))
                    abajo = (recortado.GetRed(x, 119 - fila),
                             recortado.GetGreen(x, 119 - fila),
                             recortado.GetBlue(x, 119 - fila))
                    for canal, (uno, otro) in enumerate(zip(arriba, abajo)):
                        self.assertLessEqual(abs(uno - otro), 2,
                                             f"canal {canal}")

    def test_el_anillo_de_foco_se_ve_en_los_ocho_cielos(self):
        self.assertEqual("#EAF5F3", modulo_dibujo.COLOR_FOCO)
        horas = {momento.DIA: datetime.time(12, 0),
                 momento.NOCHE: datetime.time(22, 0)}
        for m, hora in horas.items():
            with mock.patch.object(modulo_boton, "_animaciones_activas",
                                   return_value=False):
                boton = self._crear(mostrar=False, reloj=lambda: hora)
                boton.HasFocus = lambda: True
                for situacion in (vida.SIN_CONEXION, vida.EN_PAUSA,
                                  vida.LEYENDO, vida.AL_AIRE):
                    with self.subTest(momento=m, situacion=situacion):
                        boton.poner_estado(f"estado {situacion}", situacion)
                        mapa = boton._dibujar_mapa(236, 212)
                        self.assertEqual(
                            _rgb(modulo_dibujo.COLOR_FOCO),
                            self._pixel(mapa, 118, 1))

    def test_mientras_guy_se_mueve_no_se_redibuja_la_escena(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=False)
            llamadas = []
            original = modulo_dibujo.figura.fondo

            def contar(*args, **kwargs):
                llamadas.append(1)
                return original(*args, **kwargs)

            with mock.patch.object(modulo_dibujo.figura, "fondo",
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
                self._afirmar_cielo(mapa, (momento.DIA, situacion))

    def test_la_gran_campanada_enciende_el_sol(self):
        boton = self._crear(mostrar=False)
        quieta = boton._pose_actual()
        with mock.patch.object(modulo_dibujo.figura, "fondo",
                               wraps=modulo_dibujo.figura.fondo) as fondo:
            self._mapa_escena(boton, 236, 212, quieta)
            self._mapa_escena(boton, 236, 212, {**quieta, "gran": .8})
        self.assertEqual([0.0, .8],
                         [llamada.args[3] for llamada in fondo.call_args_list])

    def test_cambiar_de_tamano_no_acumula_escenas(self):
        boton = self._crear(mostrar=False)
        for ancho in range(236, 256):
            boton._dibujar_mapa(ancho, 212)
        self.assertEqual(1, len(boton._dibujo.escenas))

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

    def test_al_cambiar_la_situacion_la_postura_llega_en_450_ms(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=False)
            vista = boton._pose_actual(1000.0)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                boton.poner_estado("en pausa", vida.EN_PAUSA)
                primero = boton._pose_actual()
                self.assertEqual(vista, primero)
                reloj.monotonic.return_value = 1000.225
                medio = boton._pose_actual()
                self.assertNotEqual(primero, medio)
                reloj.monotonic.return_value = 1000.45
                boton._al_cuadro(None)
                final = boton._pose_actual()
            self.assertEqual(
                movimiento.pose(None, 0, estados.BASES[vida.EN_PAUSA]),
                final)

    def test_al_cortar_un_gesto_el_dibujo_sigue_desde_lo_que_se_veia(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=False)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                self._pulsar(boton)
                self.assertEqual("cantar", boton._gesto)
                reloj.monotonic.return_value = 1002.2
                vista = boton._pose_actual()
                self._pulsar(boton)
                primero = boton._pose_actual()
                for previo, actual in zip(figura.puntos_de_control(vista),
                                          figura.puntos_de_control(primero)):
                    self.assertAlmostEqual(previo[0], actual[0])
                    self.assertAlmostEqual(previo[1], actual[1])
                gesto = boton._gesto
                self.assertNotEqual("cantar", gesto)
                reloj.monotonic.return_value = 1002.65
                final = boton._pose_actual()
            esperada = movimiento.pose(gesto, 450.0, boton._vida.base())
            for clave, valor in esperada.items():
                if clave in ("rumbo", "cara"):
                    modulo = (final[clave] - valor) % 360
                    self.assertTrue(modulo < 1e-4 or modulo > 360 - 1e-4)
                else:
                    self.assertAlmostEqual(valor, final[clave], places=4)

    def test_mudarse_termina_en_el_color_nuevo(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=False)
            boton._azar = boton._vida.azar = random.Random(5)
            boton._empezar_gesto("mudarse", 1000.0)
            self.assertEqual("rosa", boton._color)
            self.assertIn(boton._otro, ("amarillo", "blanco"))
            nuevo = boton._otro
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = (
                    1000.0 + movimiento.GESTOS["mudarse"][0] / 1000)
                boton._al_cuadro(None)
                reloj.monotonic.return_value += .6
                pose = boton._pose_actual()
            self.assertEqual(nuevo, boton._color)
            self.assertIsNone(boton._otro)
            self.assertIsNone(boton._gesto)
            with mock.patch.object(modulo_dibujo.figura, "fondo",
                                   wraps=modulo_dibujo.figura.fondo) as fondo:
                boton._dibujo.escenas = {}
                self._mapa_escena(boton, 236, 212, pose)
                self.assertEqual(nuevo, fondo.call_args.args[5])

    def test_mudarse_cortada_antes_y_despues_de_la_mitad_decide_el_color(self):
        for ms, cambia in ((1200.0, False), (2500.0, True)):
            with self.subTest(ms=ms):
                with mock.patch.object(modulo_boton, "_animaciones_activas",
                                       return_value=True):
                    boton = self._crear(mostrar=True)
                    boton._azar = boton._vida.azar = random.Random(11)
                    boton._empezar_gesto("mudarse", 1000.0)
                    viejo, nuevo = boton._color, boton._otro
                    self.assertNotIn(nuevo, (viejo, None))
                    with mock.patch.object(modulo_boton, "time") as reloj:
                        reloj.monotonic.return_value = (
                            1000.0 + ms / 1000)
                        boton.Hide()
                        wx.Yield()
                    self.assertEqual(nuevo if cambia else viejo, boton._color)
                    self.assertIsNone(boton._otro)

    def test_con_un_largo_en_curso_tocar_anuncia_y_no_corta_el_gesto(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            boton.poner_estado("leyendo el chat", vida.LEYENDO)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                boton._empezar_gesto("arpa", 1000.0)
                frases = set(textos.FRASES_DE_SITUACION[vida.LEYENDO])
                self._pulsar(boton)
                self.assertIn(self.anuncios[-1], frases)
                self.assertEqual("arpa", boton._gesto)
                self.assertEqual(1000.0, boton._inicio)
                self.assertEqual([], self.sonidos)
                self.assertIsNone(boton.festejar())
                reloj.monotonic.return_value = 1000.02
                boton.poner_estado("al aire", vida.AL_AIRE)
                self.assertEqual("arpa", boton._gesto)

    def test_el_fondo_se_guarda_por_color_y_solo_se_redibuja_en_la_mudanza(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=False)
            boton._color = "amarillo"
            with mock.patch.object(modulo_dibujo.figura, "fondo",
                                   wraps=modulo_dibujo.figura.fondo) as fondo:
                quieta = boton._pose_actual()
                self._mapa_escena(boton, 236, 212, quieta)
                self._mapa_escena(boton, 236, 212, quieta)
                self.assertEqual(1, fondo.call_count)
                self.assertEqual("amarillo", fondo.call_args.args[5])
                en_vuelo = {**quieta, "mudanza": .5}
                self._mapa_escena(boton, 236, 212, en_vuelo)
                self._mapa_escena(boton, 236, 212, en_vuelo)
                self.assertEqual(3, fondo.call_count)

    def test_el_pintor_reutiliza_los_colores_en_cache(self):
        self.assertIs(pintor._color("#FFFFFF", 1.0),
                      pintor._color("#FFFFFF", 1.0))

    def test_con_alto_contraste_conserva_el_texto_del_boton(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            boton = self._crear(mostrar=False)
            boton.poner_estado("sin conexión", vida.SIN_CONEXION)
            self.assertEqual("Guy: sin conexión", boton.GetName())
            self.assertEqual("Guy: sin conexión", boton.GetLabel())

    def test_p2_por_su_cuenta_suena_solo_si_la_app_lo_permite(self):
        for permitido, esperado in ((True, ["coro"]), (False, []),
                                    (None, [])):
            with self.subTest(permitido=permitido):
                self.sonidos.clear()
                extra = {}
                if permitido is not None:
                    extra["puede_sonar_solo"] = lambda p=permitido: p
                with mock.patch.object(modulo_boton, "_animaciones_activas",
                                       return_value=True):
                    boton = self._crear(mostrar=True, **extra)
                    with mock.patch.object(modulo_boton, "time") as reloj:
                        reloj.monotonic.return_value = 1000.0
                        reloj.perf_counter.return_value = 1000.0
                        boton._proxima_espera = 1000.0
                        boton._proximo_parpadeo = 2000.0
                        with mock.patch.object(
                                boton._vida, "esperar",
                                side_effect=lambda ahora, sonar=False: (
                                    "coro" if sonar else "ladear", 12.0)), \
                                mock.patch.object(
                                    boton.ritmo, "toca_sonar",
                                    return_value=True):
                            boton._al_ocio(None)
                self.assertEqual(esperado, self.sonidos)
                self.assertEqual("coro" if permitido else "ladear",
                                 boton._gesto)

    def test_p3_tras_un_sonido_de_la_app_calla_cinco_segundos(self):
        boton = self._crear(mostrar=False, puede_sonar_solo=lambda: True)
        lejos = boton.ritmo._sonar_en + 100.0
        self.assertTrue(boton._permite_sonar(lejos))
        boton.ritmo.sono_la_app(lejos)
        self.assertFalse(boton._permite_sonar(lejos + 4.0))
        self.assertTrue(boton._permite_sonar(lejos + 6.0))

    def test_p2_despues_de_sonar_vuelve_a_esperar_veinte_segundos(self):
        boton = self._crear(mostrar=False, puede_sonar_solo=lambda: True)
        lejos = boton.ritmo._sonar_en + 100.0
        boton._sonido.pedir("coro", "coro", lejos, True)
        self.assertEqual(["coro"], self.sonidos)
        self.assertFalse(boton._permite_sonar(lejos + 19.0))
        self.assertTrue(boton._permite_sonar(lejos + 41.0))

    def test_p4_el_sonido_de_arpa_terere_y_trueno_espera_a_suena_a_al_tocarlo(self):
        for gesto in ("arpa", "terere", "trueno"):
            with self.subTest(gesto=gesto):
                self.sonidos.clear()
                self.anuncios.clear()
                with mock.patch.object(
                        modulo_boton, "_animaciones_activas",
                        return_value=True):
                    boton = self._crear(mostrar=False)
                    with mock.patch.object(modulo_boton, "time") as reloj:
                        reloj.monotonic.return_value = 1000.0
                        reloj.perf_counter.return_value = 1000.0
                        boton._vida._bolsa = [gesto]
                        boton._vida._primero = False
                        boton._vida._mudo_anterior = True
                        self._pulsar(boton)
                        self.assertEqual(1, len(self.anuncios))
                        self.assertEqual([], self.sonidos)
                        self.assertEqual(gesto, boton._gesto)
                        demora = SUENA_A[gesto] / 1000.0
                        reloj.monotonic.return_value = (
                            1000.0 + demora - .001)
                        boton._al_cuadro(None)
                        self.assertEqual([], self.sonidos)
                        self.assertEqual(1, len(self.anuncios))
                        reloj.monotonic.return_value = 1000.0 + demora
                        boton._al_cuadro(None)
                        self.assertEqual([gesto], self.sonidos)
                        self.assertEqual(1, len(self.anuncios))

    def test_p4_el_sonido_de_arpa_terere_y_trueno_por_su_cuenta_espera_a_suena_a(self):
        for gesto in ("arpa", "terere", "trueno"):
            with self.subTest(gesto=gesto):
                self.sonidos.clear()
                with mock.patch.object(
                        modulo_boton, "_animaciones_activas",
                        return_value=True):
                    boton = self._crear(
                        mostrar=True, puede_sonar_solo=lambda: True)
                    with mock.patch.object(
                            modulo_boton, "time") as reloj:
                        reloj.monotonic.return_value = 1000.0
                        reloj.perf_counter.return_value = 1000.0
                        boton._proxima_espera = 1000.0
                        boton._proximo_parpadeo = 2000.0
                        with mock.patch.object(
                                boton._vida, "esperar",
                                return_value=(gesto, 12.0)), \
                                mock.patch.object(
                                    boton.ritmo, "toca_sonar",
                                    return_value=True):
                            boton._al_ocio(None)
                            self.assertEqual(gesto, boton._gesto)
                            self.assertEqual([], self.sonidos)
                            reloj.monotonic.return_value = (
                                1000.0 + SUENA_A[gesto] / 1000.0)
                            boton._al_cuadro(None)
                            self.assertEqual([gesto], self.sonidos)

    def test_p9_el_sonido_demorado_se_cancela_al_cortar_ocultar_o_destruir(self):
        for modo in ("corte", "ocultar", "destruir"):
            with self.subTest(modo=modo):
                self.sonidos.clear()
                with mock.patch.object(modulo_boton, "_animaciones_activas",
                                       return_value=True):
                    boton = self._crear(mostrar=True)
                    with mock.patch.object(modulo_boton, "time") as reloj:
                        reloj.monotonic.return_value = 1000.0
                        reloj.perf_counter.return_value = 1000.0
                        boton._vida._bolsa = ["arpa"]
                        boton._vida._primero = False
                        boton._vida._mudo_anterior = True
                        self._pulsar(boton)
                        self.assertTrue(boton._sonido.hay())
                        if modo == "corte":
                            boton._empezar_gesto("ladear", 1000.0)
                        elif modo == "ocultar":
                            boton.Hide()
                            wx.Yield()
                        else:
                            boton.Destroy()
                        self.assertFalse(boton._sonido.hay())
                        if modo != "destruir":
                            reloj.monotonic.return_value = (
                                1000.0 + SUENA_A["arpa"] / 1000.0 + 1.0)
                            boton._al_cuadro(None)
                        self.assertEqual([], self.sonidos)

    def test_p8_mientras_habla_mueve_el_pico_y_va_a_30_cuadros(self):
        estado = [False]
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=False, hablando=lambda: estado[0])
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                reloj.perf_counter.return_value = 1000.0
                sin_voz = boton._pose_actual(1000.0)["pico"]
                estado[0] = True
                self.assertAlmostEqual(
                    sin_voz + estados.boca(0),
                    boton._pose_actual(1000.0)["pico"])
                self.assertAlmostEqual(
                    sin_voz + estados.boca(250),
                    boton._pose_actual(1000.25)["pico"])
                boton._reloj_animacion.Stop()
                boton._al_cuadro(None)
                self.assertTrue(boton._reloj_animacion.IsRunning())
                self.assertEqual(
                    modulo_boton.INTERVALO,
                    boton._reloj_animacion.GetInterval())
                estado[0] = False
                reloj.monotonic.return_value = 1000.5
                boton._al_cuadro(None)
                self.assertFalse(boton._reloj_animacion.IsRunning())
                self.assertEqual(
                    sin_voz, boton._pose_actual(1000.5)["pico"])
                estado[0] = True
                boton._gesto = "cantar"
                boton._inicio = 1000.0
                esperado = movimiento.pose(
                    "cantar", 250, boton._vida.base())["pico"]
                self.assertAlmostEqual(
                    esperado, boton._pose_actual(1000.25)["pico"])

    def test_p6_reaccionar_hace_el_gesto_sin_anunciar_ni_sonar(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            # Con menos alto, Guy canta en la rama de abajo.
            boton.SetSize(boton.FromDIP(wx.Size(236, 330)))
            nombre = boton.GetName()
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                reloj.perf_counter.return_value = 1000.0
                self.assertEqual(
                    "cantar_alto", boton.reaccionar("conectado", 1000.0))
                self.assertEqual("cantar_alto", boton._gesto)
                self.assertEqual([], self.anuncios)
                self.assertEqual([], self.sonidos)
                self.assertEqual(nombre, boton.GetName())

    def test_p6_reaccionar_corta_un_gesto_de_espera_sin_saltar_de_pose(self):
        excluidas = ("fase", "mudanza") + utileria.CLAVES + visitas.CLAVES
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            with mock.patch.object(modulo_boton, "time") as reloj:
                duracion = movimiento.GESTOS["ladear"][0] / 1000.0
                mitad = 1000.0 + duracion * .5
                reloj.monotonic.return_value = mitad
                reloj.perf_counter.return_value = mitad
                boton._empezar_gesto("ladear", 1000.0)
                vista = boton._pose_actual(mitad)
                self.assertEqual(
                    "gran_campanada_alto", boton.reaccionar("regalo", mitad))
                primera = boton._pose_actual(mitad)
                for clave, valor in vista.items():
                    if clave in excluidas:
                        continue
                    if clave in ("rumbo", "cara"):
                        modulo = (valor - primera[clave]) % 360
                        self.assertTrue(
                            modulo < 1e-4 or modulo > 360 - 1e-4, clave)
                    else:
                        self.assertAlmostEqual(valor, primera[clave],
                                               msg=clave)

    def test_p6_reaccionar_no_hace_nada_si_la_ventana_no_esta_en_pantalla(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                reloj.perf_counter.return_value = 1000.0
                boton.Hide()
                wx.Yield()
                self.assertIsNone(boton.reaccionar("regalo", 1000.0))
                self.assertIsNone(boton._gesto)
                boton.Show()
                self.ventana.Iconize(True)
                wx.Yield()
                self.assertIsNone(boton.reaccionar("regalo", 1000.0))
                self.assertIsNone(boton._gesto)

    def _taparlo(self, boton):
        cubierta = wx.Frame(None, style=wx.FRAME_NO_TASKBAR | wx.STAY_ON_TOP)
        self.addCleanup(destruir, cubierta)
        rect = boton.GetScreenRect()
        cubierta.SetPosition(rect.GetTopLeft() - wx.Point(20, 20))
        cubierta.SetSize(rect.GetSize() + wx.Size(40, 40))
        cubierta.Show()
        cubierta.Raise()
        wx.Yield()
        limite = time.monotonic() + 1.0
        while (not ventana_tapada.tapado(
                boton.GetHandle(), *boton.GetClientSize())
                and time.monotonic() < limite):
            wx.Yield()
            time.sleep(0.01)
        self.assertTrue(ventana_tapada.tapado(
            boton.GetHandle(), *boton.GetClientSize()))
        return cubierta

    def test_p4_tapado_salta_cuadros_intermedios_y_pide_el_ultimo(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True)
            cubierta = self._taparlo(boton)
            with mock.patch.object(boton, "Refresh",
                                   wraps=boton.Refresh) as refresco, \
                    mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                reloj.perf_counter.return_value = 1000.0
                boton._empezar_gesto("ladear", 1000.0)
                refresco.reset_mock()
                for ms in (0, 42, 84, 126):
                    reloj.monotonic.return_value = 1000.0 + ms / 1000.0
                    boton._al_cuadro(None)
                self.assertEqual(refresco.call_count, 0)
                reloj.monotonic.return_value = 1003.3
                boton._al_cuadro(None)
                self.assertEqual(refresco.call_count, 1)
            cubierta.Hide()
            wx.Yield()
            self.assertFalse(ventana_tapada.tapado(
                boton.GetHandle(), *boton.GetClientSize()))
            with mock.patch.object(boton, "Refresh",
                                   wraps=boton.Refresh) as refresco, \
                    mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 2000.0
                reloj.perf_counter.return_value = 2000.0
                boton._empezar_gesto("ladear", 2000.0)
                refresco.reset_mock()
                reloj.monotonic.return_value = 2000.042
                boton._al_cuadro(None)
                self.assertEqual(refresco.call_count, 1)

    def test_p4_tapado_no_cambia_nombre_avisos_ni_sonidos(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True,
                                puede_sonar_solo=lambda: True)
            nombre = boton.GetName()
            self._taparlo(boton)
            with mock.patch.object(modulo_boton, "time") as reloj:
                reloj.monotonic.return_value = 1000.0
                reloj.perf_counter.return_value = 1000.0
                boton._proxima_espera = 1000.0
                boton._proximo_parpadeo = 2000.0
                with mock.patch.object(
                        boton._vida, "esperar",
                        return_value=("coro", 12.0)), \
                        mock.patch.object(boton.ritmo, "toca_sonar",
                                          return_value=True):
                    boton._al_ocio(None)
            self.assertEqual(nombre, boton.GetName())
            self.assertEqual(["coro"], self.sonidos)

    def test_punto8_sin_todo_o_sin_animaciones_no_hay_gesto_sonido_ni_pico(self):
        for mov, animaciones in ((vida.NINGUNO, True),
                                 (vida.TODO, False),
                                 (vida.AL_TOCAR, True)):
            with self.subTest(movimiento=mov, animaciones=animaciones):
                self.sonidos.clear()
                with mock.patch.object(
                        modulo_boton, "_animaciones_activas",
                        return_value=animaciones):
                    boton = self._crear(
                        mostrar=True, movimiento=mov,
                        puede_sonar_solo=lambda: True,
                        hablando=lambda: True)
                    with mock.patch.object(modulo_boton, "time") as reloj:
                        reloj.monotonic.return_value = 1000.0
                        reloj.perf_counter.return_value = 1000.0
                        boton._proxima_espera = 1000.0
                        boton._proximo_parpadeo = 2000.0
                        with mock.patch.object(
                                boton._vida, "esperar",
                                return_value=("coro", 12.0)) as esperar, \
                                mock.patch.object(
                                    boton.ritmo, "toca_sonar",
                                    return_value=True):
                            boton._al_ocio(None)
                    esperar.assert_not_called()
                    self.assertEqual([], self.sonidos)
                    self.assertIsNone(boton._gesto)
                    pico = boton._pose_actual(1000.0)["pico"]
                    base = movimiento.pose(
                        None, 0, boton._vida.base())["pico"]
                    self.assertAlmostEqual(base, pico)


if __name__ == "__main__":
    unittest.main()
