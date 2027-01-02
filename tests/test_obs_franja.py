# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la franja superior del Panel de OBS."""

import queue
import time
import unittest
from contextlib import nullcontext
from unittest import mock

import wx

from guyrapu.core.tiempo import TiempoDoble
from guyrapu.obs import estado_panel
from guyrapu.ui import banda, obs_franja, tema
from guyrapu.ui.obs_franja import FranjaEstado
from guyrapu.ui.skin import letra
from tests.letras_acceso import ingles
from tests.ventanas_prueba import app_de_prueba, destruir


def _estado(**cambios):
    datos = {
        "destino": "YouTube",
        "transmision": {"outputActive": False, "outputDuration": 0},
        "grabacion": {"outputActive": False, "outputPaused": False,
                      "outputTimecode": "00:00:00.000"},
        "escena": "Principal",
        "microfono": "Mic/Aux",
        "silenciado": False,
        "problemas": (),
    }
    datos.update(cambios)
    return estado_panel.resumir(**datos)


def _evento(pico, fuente="Mic/Aux"):
    return {"inputs": [{"inputName": fuente,
                        "inputLevelsMul": [[pico, pico, pico]]}]}


class ClienteEspera:
    """Cliente doble que no entrega niveles y espera la parada."""

    def __init__(self):
        self.conectado = False
        self.cerrado = False
        self.intervalos = []

    def conectar(self, parada=None):
        self.conectado = True

    def escuchar(self, tipo_evento, segundos, parada=None):
        self.intervalos.append((tipo_evento, segundos))
        if parada is not None:
            parada.wait(segundos)
        else:
            time.sleep(segundos)
        return []

    def cerrar(self):
        self.cerrado = True


class ClienteControlado:
    """Cliente doble al que la prueba le entrega cada tramo."""

    def __init__(self, tiempo):
        self.tiempo = tiempo
        self.entradas = queue.Queue()
        self.conectado = False
        self.cerrado = False
        self.consumidas = 0
        self.intervalos = []

    def conectar(self, parada=None):
        self.conectado = True

    def escuchar(self, tipo_evento, segundos, parada=None):
        self.intervalos.append((tipo_evento, segundos))
        while parada is None or not parada.is_set():
            try:
                eventos = self.entradas.get(timeout=0.01)
            except queue.Empty:
                continue
            self.consumidas += 1
            self.tiempo.avanzar(segundos)
            return eventos
        return []

    def cerrar(self):
        self.cerrado = True

    def alimentar(self, eventos=()):
        self.entradas.put(list(eventos))


class TestFranjaEstado(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, crear_cliente=None, tiempo=None, ancho=400):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        franja = FranjaEstado(
            marco, crear_cliente=crear_cliente or ClienteEspera,
            tiempo=tiempo)
        self.addCleanup(destruir, franja)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(franja, 0, wx.EXPAND)
        marco.SetSizer(sizer)
        marco.SetClientSize((ancho, 100))
        marco.Layout()
        return marco, franja

    def _procesar(self, condicion, segundos=3.0):
        limite = time.monotonic() + segundos
        while time.monotonic() < limite:
            wx.SafeYield()
            if condicion():
                return True
            time.sleep(0.002)
        wx.SafeYield()
        return condicion()

    def test_muestra_el_mismo_titular_y_detalle_que_estado_panel(self):
        _marco, franja = self._crear()
        casos = (
            (_estado(transmision={"outputActive": True,
                                  "outputDuration": 30}),
             {"outputActive": True, "outputDuration": 30}, True),
            (_estado(), {"outputActive": False}, True),
            (_estado(problemas=("Algo que revisar.",)),
             {"outputActive": False}, True),
            (None, {}, False),
        )
        for estado, transmision, conectado in casos:
            with self.subTest(conectado=conectado):
                _simbolo, titular, detalle = estado_panel.franja(
                    estado, transmision, conectado)
                franja.mostrar(estado, transmision, conectado)
                self.assertEqual(franja._titular.GetName(), titular)
                self.assertEqual(franja._detalle.GetName(), detalle)
                self.assertEqual(franja._detalle.IsShown(), bool(detalle))

    def test_conectando_muestra_su_titular_apagado_sin_detalle(self):
        _marco, franja = self._crear()
        franja.mostrar(None, None, estado_panel.CONEXION_CONECTANDO)
        self.assertEqual(franja._titular.GetName(), "Conectando con OBS")
        self.assertEqual(franja._detalle.GetName(), "")
        self.assertFalse(franja._detalle.IsShown())
        self.assertEqual(franja._tono, banda.APAGADO)

    def test_cada_estado_usa_su_tono(self):
        _marco, franja = self._crear()
        casos = (
            (_estado(transmision={"outputActive": True,
                                  "outputDuration": 30}),
             {"outputActive": True, "outputDuration": 30}, True, banda.VIVO),
            (_estado(), {"outputActive": False}, True, banda.NORMAL),
            (_estado(problemas=("Algo que revisar.",)),
             {"outputActive": False}, True, banda.AVISO),
            (None, {}, False, banda.APAGADO),
        )
        for estado, transmision, conectado, tono in casos:
            with self.subTest(tono=tono):
                franja.mostrar(estado, transmision, conectado)
                self.assertEqual(franja._tono, tono)

    def test_sin_detalle_el_titular_queda_centrado_y_el_alto_no_cambia(self):
        marco, franja = self._crear()
        marco.Show()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        marco.Layout()
        alto = franja.GetSize().height
        self.assertTrue(franja._detalle.IsShown())
        franja.mostrar(None, None, False)
        marco.Layout()
        self.assertFalse(franja._detalle.IsShown())
        self.assertEqual(franja.GetSize().height, alto)
        titular = franja._titular.GetRect()
        self.assertAlmostEqual(
            titular.y + titular.height / 2, alto / 2, delta=1)

    def test_p5_en_general_con_conexion_solo_titular_y_mismo_alto(self):
        marco, franja = self._crear()
        marco.Show()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        marco.Layout()
        alto = franja.GetSize().height
        detalle = franja._detalle.GetName()
        franja.fijar_en_general(True)
        self.assertEqual(franja._titular.GetName(), "Sin transmitir")
        self.assertEqual(franja._detalle.GetName(), "")
        self.assertFalse(franja._detalle.IsShown())
        self.assertEqual(franja.GetSize().height, alto)
        titular = franja._titular.GetRect()
        self.assertAlmostEqual(
            titular.y + titular.height / 2, alto / 2, delta=1)
        franja.fijar_en_general(False)
        self.assertEqual(franja._detalle.GetName(), detalle)
        self.assertTrue(franja._detalle.IsShown())
        self.assertEqual(franja.GetSize().height, alto)

    def test_p5_sin_conexion_o_conectando_general_conserva_su_estado(self):
        _marco, franja = self._crear()
        franja.fijar_en_general(True)
        franja.mostrar(None, None, estado_panel.CONEXION_CONECTANDO)
        self.assertEqual(franja._titular.GetName(), "Conectando con OBS")
        self.assertEqual(franja._detalle.GetName(), "")
        self.assertFalse(franja._detalle.IsShown())
        franja.mostrar(None, None, estado_panel.CONEXION_SIN_CONEXION)
        self.assertEqual(franja._titular.GetName(), "Sin conexión con OBS")
        self.assertFalse(franja._detalle.IsShown())

    def test_el_reloj_avanza_y_se_detiene_al_dejar_de_transmitir(self):
        marco, franja = self._crear()
        marco.Show()
        wx.Yield()
        transmision = {"outputActive": True, "outputDuration": 30}
        estado = _estado(transmision=transmision)
        reloj = [100.0]
        with mock.patch.object(
                obs_franja.time, "monotonic",
                side_effect=lambda: reloj[0]):
            franja.mostrar(estado, transmision, True)
            self.assertTrue(franja._timer.IsRunning())
            reloj[0] = 130.0
            franja._al_tiempo(None)
            self.assertEqual(
                franja._titular.GetName(),
                "En directo en YouTube: 1 min")
            reloj[0] = 190.0
            franja._al_tiempo(None)
            self.assertEqual(
                franja._titular.GetName(),
                "En directo en YouTube: 2 min")
            franja.mostrar(_estado(), {"outputActive": False}, True)
            self.assertFalse(franja._timer.IsRunning())
            franja.mostrar(estado, transmision, True)
            self.assertTrue(franja._timer.IsRunning())
            franja.detener()
            self.assertFalse(franja._timer.IsRunning())

    def test_el_reloj_solo_corre_con_la_ventana_visible(self):
        marco, franja = self._crear()
        transmision = {"outputActive": True, "outputDuration": 30}
        franja.mostrar(_estado(transmision=transmision), transmision, True)
        self.assertFalse(franja._timer.IsRunning())
        marco.Show()
        wx.Yield()
        self.assertTrue(franja._timer.IsRunning())
        marco.Hide()
        wx.Yield()
        self.assertFalse(franja._timer.IsRunning())

    def _imagen(self, franja, estado, transmision, conectado):
        franja.mostrar(estado, transmision, conectado)
        ancho, alto = 400, 76
        mapa = wx.Bitmap(ancho, alto)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.Brush(franja.GetParent().GetBackgroundColour()))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        franja._pintar_skin(dc, gc, wx.Size(ancho, alto))
        del gc
        dc.SelectObject(wx.NullBitmap)
        gris = mapa.ConvertToImage().ConvertToGreyscale()
        return tuple(gris.GetRed(x, y)
                     for y in range(16, 60) for x in range(20, 64))

    def test_los_cuatro_tonos_son_distintos_tambien_en_gris(self):
        _marco, franja = self._crear()
        estados = (
            (_estado(transmision={"outputActive": True,
                                  "outputDuration": 30}),
             {"outputActive": True, "outputDuration": 30}, True),
            (_estado(), {"outputActive": False}, True),
            (_estado(problemas=("Algo que revisar.",)),
             {"outputActive": False}, True),
            (None, {}, False),
        )
        imagenes = []
        titulos = []
        for estado, transmision, conectado in estados:
            imagenes.append(
                self._imagen(franja, estado, transmision, conectado))
            titulos.append(franja._titular.GetName())
        self.assertEqual(len(set(imagenes)), 4)
        self.assertEqual(len(set(titulos)), 4)

    def test_al_destruir_detiene_el_reloj(self):
        marco, franja = self._crear()
        marco.Show()
        wx.Yield()
        transmision = {"outputActive": True, "outputDuration": 30}
        franja.mostrar(_estado(transmision=transmision), transmision, True)
        self.assertTrue(franja._timer.IsRunning())
        franja.Destroy()
        wx.SafeYield()
        self.assertFalse(franja._timer.IsRunning())

    def _abrir_con_guion(self, ancho=700):
        tiempo = TiempoDoble()
        cliente = ClienteControlado(tiempo)
        marco, franja = self._crear(
            crear_cliente=lambda: cliente, tiempo=tiempo, ancho=ancho)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        self.assertTrue(self._procesar(lambda: cliente.conectado))
        return marco, franja, tiempo, cliente

    def test_cliente_doble_cambia_el_ancho_y_dice_sin_sonido_a_los_cinco_segundos(
            self):
        marco, franja, _tiempo, cliente = self._abrir_con_guion()
        cliente.alimentar([_evento(0.5)])
        self.assertTrue(self._procesar(
            lambda: franja._medidor_nivel.ancho_relleno() > 0))
        self.assertGreater(franja._medidor_nivel.ancho_relleno(), 0)
        self.assertEqual(
            franja._detalle.GetName(),
            "Grabación detenida. Escena: Principal")
        for _ in range(50):
            cliente.alimentar()
        self.assertTrue(self._procesar(lambda: cliente.consumidas >= 51))
        wx.SafeYield()
        self.assertEqual(
            franja._detalle.GetName(),
            "Grabación detenida. Escena: Principal")
        cliente.alimentar()
        self.assertTrue(self._procesar(lambda: cliente.consumidas >= 52))
        self.assertTrue(self._procesar(
            lambda: franja._detalle.GetName() ==
            "Grabación detenida. Escena: Principal"))
        cliente.alimentar([_evento(0.5)])
        self.assertTrue(self._procesar(lambda: cliente.consumidas >= 53))
        self.assertTrue(self._procesar(
            lambda: franja._detalle.GetName() ==
            "Grabación detenida. Escena: Principal"))
        franja.detener()

    def test_microfono_silenciado_deja_el_medidor_vacio_y_lo_dice(self):
        tiempo = TiempoDoble()
        cliente = ClienteControlado(tiempo)
        marco, franja = self._crear(
            crear_cliente=lambda: cliente, tiempo=tiempo, ancho=700)
        marco.Show()
        wx.Yield()
        franja.mostrar(
            _estado(silenciado=True), {"outputActive": False}, True)
        self.assertTrue(self._procesar(lambda: cliente.conectado))
        cliente.alimentar([_evento(0.5)])
        self.assertTrue(self._procesar(lambda: cliente.consumidas >= 1))
        wx.SafeYield()
        self.assertEqual(
            franja._detalle.GetName(),
            "Grabación detenida. Escena: Principal")
        self.assertEqual(franja._rotulo_medidor.GetLabel(),
                         "Micrófono silenciado")
        self.assertEqual(franja._medidor_nivel.ancho_relleno(), 0)
        self.assertTrue(franja._medidor_nivel.IsShown())
        franja.detener()

    def test_p7_con_el_rotulo_a_la_vista_el_detalle_no_nombra_el_microfono(
            self):
        marco, franja = self._crear(ancho=1200)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        franja.SetSize((1200, 76))
        franja.ajustar_textos()
        self.assertTrue(franja._rotulo_medidor.IsShown())
        self.assertEqual(franja._rotulo_medidor.GetLabel(), "Micrófono")
        self.assertEqual(franja._detalle.GetName(),
                         "Grabación detenida. Escena: Principal")
        franja.detener()

    def test_p7_si_el_rotulo_no_entra_el_detalle_sigue_nombrando_el_microfono(
            self):
        marco, franja = self._crear(ancho=400)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        self.assertFalse(franja._rotulo_medidor.IsShown())
        self.assertEqual(
            franja._detalle.GetName(),
            "Micrófono activado. Grabación detenida. Escena: Principal")
        franja.detener()

    def test_p7_sin_sonido_el_rotulo_lo_dice_y_el_detalle_no_lo_repite(self):
        marco, franja, _tiempo, cliente = self._abrir_con_guion(ancho=1200)
        cliente.alimentar([_evento(0.5)])
        self.assertTrue(self._procesar(
            lambda: franja._medidor_nivel.ancho_relleno() > 0))
        for _ in range(50):
            cliente.alimentar()
        self.assertTrue(self._procesar(lambda: cliente.consumidas >= 51))
        cliente.alimentar()
        self.assertTrue(self._procesar(
            lambda: franja._rotulo_medidor.GetLabel() ==
            "Micrófono sin sonido"))
        self.assertEqual(franja._detalle.GetName(),
                         "Grabación detenida. Escena: Principal")
        franja.detener()

    def test_sin_microfono_no_hay_medidor(self):
        _marco, franja = self._crear()
        franja.mostrar(_estado(microfono=""), {"outputActive": False}, True)
        self.assertFalse(franja._medidor_nivel.IsShown())
        self.assertFalse(franja._rotulo_medidor.IsShown())
        self.assertIsNone(franja._medidor)

    def test_p5_con_el_microfono_silenciado_el_rotulo_lo_dice(self):
        marco, franja = self._crear(ancho=1200)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(silenciado=True), {"outputActive": False}, True)
        self.assertEqual(franja._rotulo_medidor.GetLabel(),
                         "Micrófono silenciado")
        franja.mostrar(_estado(silenciado=False), {"outputActive": False}, True)
        self.assertEqual(franja._rotulo_medidor.GetLabel(), "Micrófono")
        franja.detener()

    def test_p5_el_rotulo_microfono_se_ve_a_la_izquierda_de_la_barra(self):
        marco, franja = self._crear(ancho=1200)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        franja.SetSize((1200, 76))
        franja.ajustar_textos()
        rotulo = franja._rotulo_medidor
        medidor = franja._medidor_nivel
        self.assertTrue(medidor.IsShown())
        self.assertTrue(rotulo.IsShown())
        self.assertEqual(rotulo.GetLabel(), "Micrófono")
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(rotulo.GetForegroundColour(), tema._T.rail_dim)
        self.assertAlmostEqual(
            rotulo.GetFont().GetFractionalPointSize(),
            letra.fuente(13).GetFractionalPointSize(), places=1)
        titulo = franja._titular.GetRect()
        caja_rotulo = rotulo.GetRect()
        caja_medidor = medidor.GetRect()
        self.assertLessEqual(titulo.x + titulo.width, caja_rotulo.x)
        self.assertLessEqual(caja_rotulo.x + caja_rotulo.width,
                             caja_medidor.x)
        self.assertEqual(
            caja_medidor.x - (caja_rotulo.x + caja_rotulo.width),
            franja.FromDIP(8))
        self.assertAlmostEqual(
            caja_rotulo.y + caja_rotulo.height / 2,
            caja_medidor.y + caja_medidor.height / 2, delta=1)

    def test_p5_el_rotulo_entra_o_no_segun_la_reserva_derecha(self):
        marco, franja = self._crear(ancho=1200)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        franja.SetSize((1200, 76))
        franja.ajustar_textos()
        rotulo = franja._rotulo_medidor
        with mock.patch.object(
                franja, "_reserva_derecha",
                return_value=franja.FromDIP(2000)):
            franja.ajustar_textos()
            self.assertFalse(rotulo.IsShown())
            self.assertTrue(franja._medidor_nivel.IsShown())
        with mock.patch.object(franja, "_reserva_derecha", return_value=0):
            franja.ajustar_textos()
            self.assertTrue(rotulo.IsShown())

    def test_p5_el_rotulo_no_toca_el_titular_ni_la_barra_en_los_dos_idiomas(
            self):
        for en_ingles in (False, True):
            contexto = ingles() if en_ingles else nullcontext()
            with contexto, self.subTest(ingles=en_ingles):
                marco, franja = self._crear(ancho=2400)
                marco.Show()
                wx.Yield()
                estado = _estado(
                    problemas=("El micrófono Mic/Aux está silenciado.",))
                franja.mostrar(estado, {"outputActive": False}, True)
                franja.SetSize((2400, 76))
                franja.ajustar_textos()
                titulo = franja._titular.GetRect()
                rotulo = franja._rotulo_medidor.GetRect()
                medidor = franja._medidor_nivel.GetRect()
                self.assertTrue(franja._rotulo_medidor.IsShown())
                self.assertLess(titulo.x + titulo.width, rotulo.x)
                self.assertLess(rotulo.x + rotulo.width, medidor.x)
                self.assertGreaterEqual(
                    medidor.x - (rotulo.x + rotulo.width),
                    franja.FromDIP(8))
                marco.Hide()

    def test_p5_en_alto_contraste_el_rotulo_usa_colores_del_sistema(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            marco, franja = self._crear(ancho=1200)
            marco.Show()
            wx.Yield()
            franja.mostrar(_estado(), {"outputActive": False}, True)
            franja.SetSize((1200, 76))
            franja.ajustar_textos()
            self.assertTrue(franja._rotulo_medidor.IsShown())
            self.assertFalse(
                franja._rotulo_medidor.UseForegroundColour())
            self.assertFalse(
                franja._rotulo_medidor.UseBackgroundColour())

    def test_p8_en_directo_el_rotulo_microfono_entra_con_el_ancho_de_fabrica(
            self):
        marco, franja = self._crear(ancho=760)
        marco.Show()
        wx.Yield()
        transmision = {"outputActive": True, "outputDuration": 4360}
        franja.mostrar(_estado(transmision=transmision), transmision, True)
        franja.SetSize((760, 76))
        franja.ajustar_textos()
        self.assertEqual(franja._titular.GetName(),
                         "En directo en YouTube: 1 h 12 min")
        self.assertTrue(franja._rotulo_medidor.IsShown())
        self.assertTrue(franja._medidor_nivel.IsShown())
        rotulo = franja._rotulo_medidor.GetRect()
        medidor = franja._medidor_nivel.GetRect()
        self.assertLessEqual(rotulo.x + rotulo.width, medidor.x)
        franja.detener()

    def test_el_medidor_queda_entero_y_solo_se_corta_la_escena(self):
        marco, franja = self._crear(ancho=900)
        marco.Show()
        wx.Yield()
        transmision = {"outputActive": True, "outputDuration": 30}
        estado = _estado(
            destino="Un destino con un nombre muy largo " * 4,
            transmision=transmision,
            escena="Escena con un nombre muy largo " * 8)
        franja.mostrar(estado, transmision, True)
        franja.SetSize((900, 76))
        franja.ajustar_textos()
        medidor = franja._medidor_nivel
        self.assertTrue(medidor.IsShown())
        self.assertFalse(franja._rotulo_medidor.IsShown())
        self.assertEqual(medidor.GetSize().width, medidor.FromDIP(140))
        self.assertEqual(medidor.GetSize().height, medidor.FromDIP(8))
        titulo = franja._titular.GetRect()
        self.assertEqual(medidor.GetRect().x,
                         titulo.x + titulo.width + franja.FromDIP(16))
        self.assertAlmostEqual(
            medidor.GetRect().y + medidor.GetRect().height / 2,
            titulo.y + titulo.height / 2, delta=1)
        self.assertNotEqual(
            franja._titular.GetLabel(), franja._titular.GetName())
        detalle = franja._detalle.GetLabel()
        self.assertTrue(detalle.startswith(
            "Micrófono activado. Grabación detenida. Escena: "))
        self.assertTrue(detalle.endswith(("...", "…")))
        self.assertNotEqual(detalle, franja._detalle.GetName())

    def test_destruir_la_ventana_sin_cerrarla_detiene_el_medidor(self):
        marco, franja, _tiempo, _cliente = self._abrir_con_guion()
        medidor = franja._medidor
        self.assertTrue(medidor.activo)
        marco.Destroy()
        self.assertTrue(self._procesar(lambda: not medidor.activo))

    def test_p5_minimizar_detiene_el_hilo_y_restaurar_lo_vuelve_a_arrancar(
            self):
        tiempo = TiempoDoble()
        clientes = []

        def crear():
            cliente = ClienteControlado(tiempo)
            clientes.append(cliente)
            return cliente

        marco, franja = self._crear(
            crear_cliente=crear, tiempo=tiempo, ancho=700)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        self.assertTrue(self._procesar(
            lambda: len(clientes) == 1 and clientes[0].conectado))
        medidor = franja._medidor
        self.assertTrue(medidor.activo)
        marco.Iconize(True)
        wx.Yield()
        self.assertTrue(self._procesar(lambda: not medidor.activo))
        self.assertIsNone(franja._medidor)
        marco.Iconize(False)
        wx.Yield()
        self.assertTrue(self._procesar(
            lambda: len(clientes) == 2 and clientes[1].conectado))
        self.assertTrue(franja._medidor.activo)
        franja.detener()

    def test_p5_cerrar_detiene_el_hilo(self):
        marco, franja, _tiempo, _cliente = self._abrir_con_guion()
        medidor = franja._medidor
        self.assertTrue(medidor.activo)
        franja.detener()
        self.assertTrue(self._procesar(lambda: not medidor.activo))
        self.assertIsNone(franja._medidor)

    def test_p5_perder_conexion_detiene_y_reconectar_vuelve(self):
        tiempo = TiempoDoble()
        clientes = []

        def crear():
            cliente = ClienteControlado(tiempo)
            clientes.append(cliente)
            return cliente

        marco, franja = self._crear(
            crear_cliente=crear, tiempo=tiempo, ancho=700)
        marco.Show()
        wx.Yield()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        self.assertTrue(self._procesar(
            lambda: len(clientes) == 1 and clientes[0].conectado))
        medidor = franja._medidor
        franja.mostrar(_estado(), {"outputActive": False}, False)
        self.assertTrue(self._procesar(lambda: not medidor.activo))
        self.assertIsNone(franja._medidor)
        self.assertFalse(franja._medidor_nivel.IsShown())
        self.assertFalse(franja._rotulo_medidor.IsShown())
        self.assertEqual(franja._detalle.GetName(), "")
        franja.mostrar(_estado(), {"outputActive": False}, True)
        self.assertTrue(self._procesar(
            lambda: len(clientes) == 2 and clientes[1].conectado))
        self.assertTrue(franja._medidor.activo)
        self.assertTrue(franja._medidor_nivel.IsShown())
        franja.detener()

    def test_el_medidor_no_toma_foco_ni_anuncia(self):
        with mock.patch("guyrapu.ui.accesibilidad.anunciar") as anunciar:
            _marco, franja = self._crear()
            medidor = franja._medidor_nivel
            self.assertFalse(franja.AcceptsFocus())
            self.assertFalse(franja.AcceptsFocusFromKeyboard())
            self.assertFalse(franja.AcceptsFocusRecursively())
            self.assertFalse(medidor.AcceptsFocus())
            self.assertFalse(medidor.AcceptsFocusFromKeyboard())
            self.assertFalse(medidor.AcceptsFocusRecursively())
            self.assertEqual(medidor.GetName(), "")
            rotulo = franja._rotulo_medidor
            self.assertFalse(rotulo.AcceptsFocus())
            self.assertFalse(rotulo.AcceptsFocusFromKeyboard())
            self.assertFalse(rotulo.AcceptsFocusRecursively())
            self.assertEqual(rotulo.GetName(), "")
            anunciar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
