# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana genérica de actualización.

Crea diálogos reales sin llamar a `Show()` ni a `ShowModal()`, así que no
abre nada en pantalla y se corre en esta máquina.
"""

import types
import unittest
from unittest import mock

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

from guyrapu.ui import espera_sonora
from guyrapu.ui import gui_actualizacion as actualizacion
from guyrapu.ui import formulario, tema
from guyrapu.ui.skin import campos
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestDialogoActualizacion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self, titulo="Actualizar algo"):
        dialogo = actualizacion.DialogoActualizacion(None, titulo)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_nombres_accesibles_y_cerrar(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.GetName(), "DialogoActualizacion")
        self.assertEqual(dialogo.txt_estado.GetName(), "Estado")
        self.assertEqual(dialogo.gauge.GetName(), "Progreso")
        self.assertEqual(dialogo.txt_notas.GetName(), "Novedades")
        self.assertEqual(dialogo.btn_accion.GetName(), "Acción")
        self.assertEqual(dialogo.btn_cerrar.GetName(), "Cerrar")
        self.assertEqual(dialogo.btn_cerrar.GetLabel(), "&Cerrar")
        self.assertEqual(dialogo.btn_cerrar.GetId(), wx.ID_CANCEL)

    def test_el_nombre_de_cada_boton_sigue_a_su_rotulo(self):
        dialogo = self._dialogo()
        dialogo.ofrecer_accion("&Instalar", lambda: None)
        self.assertEqual(dialogo.btn_accion.GetName(), "Instalar")
        dialogo.etiqueta_cerrar("&Recordármelo la próxima vez")
        self.assertGreaterEqual(dialogo.btn_cerrar.GetMinSize().width,
                                dialogo.btn_cerrar.GetBestSize().width)
        dialogo.etiqueta_cerrar("&Más tarde")
        self.assertEqual(dialogo.btn_cerrar.GetName(), "Más tarde")

    def test_estado_en_una_linea_con_ancho_minimo(self):
        dialogo = self._dialogo()
        self.assertGreaterEqual(dialogo.GetSize().width, 380)
        self.assertGreaterEqual(
            dialogo.txt_estado._marco_sizer.CalcMin().width, 380)
        estilo = dialogo.txt_estado.GetWindowStyleFlag()
        self.assertTrue(estilo & wx.TE_NO_VSCROLL)

    def test_orden_de_tab(self):
        dialogo = self._dialogo()
        self.assertEqual(
            [hijo for hijo in dialogo.panel.GetChildren()
             if hijo is not dialogo.estampa],
            [dialogo.txt_estado, dialogo.gauge, dialogo.txt_notas,
             dialogo.btn_accion, dialogo.btn_cerrar])

    def test_estado_escribe_y_anuncia(self):
        dialogo = self._dialogo()
        with mock.patch.object(actualizacion, "anunciar") as anunciar:
            dialogo.estado("Buscando la última versión.")
        self.assertEqual(dialogo.txt_estado.GetValue(),
                         "Buscando la última versión.")
        anunciar.assert_called_once_with("Buscando la última versión.")

    def test_el_primer_estado_arranca_la_espera_y_un_tic_suena(self):
        dialogo = self._dialogo()
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            dialogo.estado("Buscando la última versión.")
            self.assertTrue(dialogo._espera._timer.IsRunning())
            dialogo._espera._al_tiempo(None)
        sonar.assert_called_once_with("espera")

    def test_progreso_final_termina_la_espera_sin_sumar_sonido(self):
        dialogo = self._dialogo()
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            dialogo.estado("Buscando la última versión.")
            dialogo._espera._al_tiempo(None)
            sonar.reset_mock()
            dialogo.progreso(100)
        self.assertFalse(dialogo._espera._timer.IsRunning())
        sonar.assert_not_called()

    def test_ofrecer_accion_termina_la_espera_sin_sumar_sonido(self):
        dialogo = self._dialogo()
        dialogo.estado("Buscando la última versión.")
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            dialogo._espera._al_tiempo(None)
            sonar.reset_mock()
            dialogo.ofrecer_accion("&Descargar", lambda: None)
        self.assertFalse(dialogo._espera._timer.IsRunning())
        sonar.assert_not_called()

    def test_quitar_accion_rearma_y_el_estado_vuelve_a_arrancar(self):
        dialogo = self._dialogo()
        dialogo.estado("Buscando la última versión.")
        dialogo.progreso(100)
        self.assertFalse(dialogo._espera._timer.IsRunning())
        dialogo.quitar_accion()
        dialogo.estado("Descargando la versión.")
        self.assertTrue(dialogo._espera._timer.IsRunning())

    def test_estado_con_sonido_termina_la_espera_y_suena_error(self):
        dialogo = self._dialogo()
        dialogo.estado("Buscando la última versión.")
        with mock.patch.object(
                espera_sonora.sound_player, "reproducir") as sonar:
            dialogo.estado("No se puede usar el paquete.", "error")
        self.assertFalse(dialogo._espera._timer.IsRunning())
        sonar.assert_called_once_with("error")

    def test_cerrar_la_ventana_detiene_la_espera(self):
        dialogo = self._dialogo()
        dialogo.estado("Buscando la última versión.")
        dialogo._al_cerrar(mock.Mock())
        self.assertFalse(dialogo._espera._timer.IsRunning())

    def test_progreso_por_valor_y_por_pulso(self):
        dialogo = self._dialogo()
        dialogo.progreso(40)
        self.assertEqual(dialogo.gauge.GetValue(), 40)
        with mock.patch.object(dialogo.gauge, "Pulse") as pulso:
            dialogo.progreso(None)
        pulso.assert_called_once_with()

    def test_avanzar_cambia_barra_y_texto_cada_decena_sin_anunciar(self):
        dialogo = self._dialogo()
        frase = "Descargando: {porcentaje} por ciento"
        with mock.patch.object(actualizacion, "anunciar") as anunciar:
            dialogo.avanzar(0, frase)
            self.assertEqual(dialogo.gauge.GetValue(), 0)
            self.assertEqual(dialogo.txt_estado.GetValue(),
                             "Descargando: 0 por ciento")
            dialogo.avanzar(9, frase)
            self.assertEqual(dialogo.gauge.GetValue(), 9)
            self.assertEqual(dialogo.txt_estado.GetValue(),
                             "Descargando: 0 por ciento")
            dialogo.avanzar(10, frase)
            self.assertEqual(dialogo.txt_estado.GetValue(),
                             "Descargando: 10 por ciento")
            dialogo.avanzar(19, frase)
            self.assertEqual(dialogo.gauge.GetValue(), 19)
            self.assertEqual(dialogo.txt_estado.GetValue(),
                             "Descargando: 10 por ciento")
            dialogo.avanzar(90, frase)
            self.assertEqual(dialogo.txt_estado.GetValue(),
                             "Descargando: 90 por ciento")
            dialogo.avanzar(95, frase)
            self.assertEqual(dialogo.txt_estado.GetValue(),
                             "Descargando: 90 por ciento")
            dialogo.avanzar(100, frase)
            self.assertEqual(dialogo.txt_estado.GetValue(),
                             "Descargando: 100 por ciento")
            with mock.patch.object(dialogo.gauge, "Pulse") as pulso:
                dialogo.avanzar(None, frase)
        pulso.assert_called_once_with()
        self.assertEqual(dialogo.txt_estado.GetValue(),
                         "Descargando: 100 por ciento")
        anunciar.assert_not_called()

    def test_notas_muestra_y_oculta(self):
        dialogo = self._dialogo()
        self.assertFalse(dialogo.txt_notas.IsShown())
        dialogo.notas("Novedades de la versión")
        self.assertTrue(dialogo.txt_notas.IsShown())
        self.assertEqual(dialogo.txt_notas.GetValue(),
                         "Novedades de la versión")
        dialogo.notas("")
        self.assertFalse(dialogo.txt_notas.IsShown())
        self.assertEqual(dialogo.txt_notas.GetValue(), "")

    def test_ofrecer_accion_muestra_y_su_manejador_ejecuta(self):
        dialogo = self._dialogo()
        self.assertFalse(dialogo.btn_accion.IsShown())
        llamada = mock.Mock()
        dialogo.ofrecer_accion("&Reintentar", llamada)
        self.assertTrue(dialogo.btn_accion.IsShown())
        self.assertEqual(dialogo.btn_accion.GetLabel(), "&Reintentar")
        evento = wx.CommandEvent(wx.wxEVT_BUTTON,
                                 dialogo.btn_accion.GetId())
        dialogo.btn_accion.GetEventHandler().ProcessEvent(evento)
        llamada.assert_called_once_with()
        dialogo.quitar_accion()
        self.assertFalse(dialogo.btn_accion.IsShown())

    def test_cerrar_marca_cerrado_y_cancelado(self):
        dialogo = self._dialogo()
        self.assertFalse(dialogo.cerrado)
        self.assertFalse(dialogo.cancelado.is_set())
        dialogo._al_cerrar(mock.Mock())
        self.assertTrue(dialogo.cerrado)
        self.assertTrue(dialogo.cancelado.is_set())

    def test_en_hilo_principal_no_ejecuta_si_la_ventana_se_destruyo(self):
        dialogo = self._dialogo()
        llamada = mock.Mock()
        with mock.patch.object(actualizacion.wx, "CallAfter") as despues:
            dialogo.en_hilo_principal(llamada)
        destruir(dialogo)
        despues.call_args.args[0]()
        llamada.assert_not_called()

    def test_en_hilo_principal_no_ejecuta_despues_del_cierre(self):
        dialogo = self._dialogo()
        with mock.patch.object(actualizacion.wx, "CallAfter",
                               side_effect=lambda fn: fn()):
            llamada = mock.Mock()
            dialogo.en_hilo_principal(llamada, "a", "b")
            llamada.assert_called_once_with("a", "b")
            dialogo._al_cerrar(mock.Mock())
            llamada.reset_mock()
            dialogo.en_hilo_principal(llamada)
            llamada.assert_not_called()

    def test_la_ventana_no_conoce_ytdlp(self):
        with open(actualizacion.__file__, encoding="utf-8") as archivo:
            fuente = archivo.read()
        self.assertNotIn("ytdlp", fuente)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPseudoVentanaPropia(unittest.TestCase):
    # Pseudotraducción de los textos propios.

    def setUp(self):
        self.app = app_de_prueba()

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        titulo = "Título de ejemplo"
        with con_pseudo():
            dialogo = actualizacion.DialogoActualizacion(None, titulo)
            self.addCleanup(destruir, dialogo)
            sin_marcar = textos_sin_marcar(dialogo, propios=(titulo,))
        self.assertEqual([], sin_marcar)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestReajuste(unittest.TestCase):
    """Reajuste a su contenido: abren ventanas."""

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self, titulo="Actualizar algo"):
        dialogo = actualizacion.DialogoActualizacion(None, titulo)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _visibles_con_alto_y_dentro(self, dialogo):
        area = dialogo.GetClientSize()
        for control in (dialogo.txt_estado, dialogo.gauge,
                        dialogo.txt_notas, dialogo.btn_accion,
                        dialogo.btn_cerrar):
            with self.subTest(control=control.GetName() or control.GetLabel()):
                if not control.IsShown():
                    continue
                self.assertGreater(control.GetSize().GetHeight(), 0)
                pos = control.GetPosition()
                tam = control.GetSize()
                self.assertGreaterEqual(pos.x, 0)
                self.assertGreaterEqual(pos.y, 0)
                self.assertLessEqual(pos.x + tam.width, area.width)
                self.assertLessEqual(pos.y + tam.height, area.height)

    def _orden_tab(self, dialogo):
        self.assertEqual(
            [hijo for hijo in dialogo.panel.GetChildren()
             if hijo is not dialogo.estampa],
            [dialogo.txt_estado, dialogo.gauge, dialogo.txt_notas,
             dialogo.btn_accion, dialogo.btn_cerrar])

    def test_notas_y_accion_reajustan_y_caben(self):
        dialogo = self._dialogo()
        dialogo.notas("Una novedad larga. " * 20)
        dialogo.ofrecer_accion("&Descargar e instalar", lambda: None)
        dialogo.Layout()
        self._visibles_con_alto_y_dentro(dialogo)
        self._orden_tab(dialogo)

    def test_quitar_accion_y_mas_tarde_reajustan_y_caben(self):
        dialogo = self._dialogo()
        dialogo.notas("Una novedad larga. " * 20)
        dialogo.ofrecer_accion("&Descargar e instalar", lambda: None)
        dialogo.quitar_accion()
        dialogo.etiqueta_cerrar("&Más tarde")
        dialogo.Layout()
        self._visibles_con_alto_y_dentro(dialogo)
        self._orden_tab(dialogo)

    def test_botones_en_una_misma_fila_y_redimensionable(self):
        dialogo = self._dialogo()
        dialogo.notas("Una novedad larga. " * 20)
        dialogo.ofrecer_accion("&Descargar e instalar", lambda: None)
        dialogo.Layout()
        self.assertTrue(dialogo.GetWindowStyleFlag() & wx.RESIZE_BORDER)
        self.assertEqual(dialogo.btn_accion.GetPosition().y,
                         dialogo.btn_cerrar.GetPosition().y)
        self.assertLess(dialogo.btn_accion.GetPosition().x,
                        dialogo.btn_cerrar.GetPosition().x)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestDisenioComun(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_geometria_del_cuadro(self):
        cuadro = actualizacion.DialogoActualizacion(None, "Actualizar algo")
        self.addCleanup(destruir, cuadro)
        ancho, alto = cuadro.GetSize()
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO)
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO)
        cuadro.progreso(42)
        cuadro.Layout()
        self.assertLess(rect_visible(cuadro.txt_estado).y,
                        cuadro.gauge.GetPosition().y)
        cuadro.ofrecer_accion("&Descargar", lambda: None)
        cliente = cuadro.GetClientSize()
        botones = [cuadro.btn_accion, cuadro.btn_cerrar]
        self.assertEqual(len({b.GetPosition().y for b in botones}), 1)
        self.assertEqual(
            cliente.width - max(b.GetPosition().x + b.GetSize().width
                                for b in botones),
            24)
        self.assertEqual(
            cliente.height - (botones[0].GetPosition().y
                              + botones[0].GetSize().height),
            24)
        self.assertEqual(cuadro.btn_accion.GetBackgroundColour(),
                         tema._T.primary)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestAcabado(unittest.TestCase):
    """Acabado de la ventana real y mostrada."""

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self, con_novedades=True):
        dialogo = actualizacion.DialogoActualizacion(
            None, "Actualizar algo", con_novedades=con_novedades)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _mostrar(self, dialogo):
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        wx.Yield()
        dialogo.Layout()
        wx.Yield()
        return dialogo

    def _fuera_del_panel(self, dialogo):
        area = dialogo.panel.GetClientSize()
        fuera = []
        for control in dialogo.panel.GetChildren():
            if not control.IsShown():
                continue
            pos = control.GetPosition()
            tam = control.GetSize()
            if (pos.x < 0 or pos.y < 0
                    or pos.x + tam.width > area.width
                    or pos.y + tam.height > area.height):
                fuera.append(control.GetName() or type(control).__name__)
        return fuera

    def test_ventana_fija_de_860_por_560_y_320_sin_novedades(self):
        cuadro = self._dialogo()
        self.assertEqual(cuadro.GetClientSize(), wx.Size(860, 560))
        corto = self._dialogo(con_novedades=False)
        self.assertEqual(corto.GetClientSize(), wx.Size(860, 320))
        self._mostrar(cuadro)
        cuadro.notas("Una novedad.")
        cuadro.ofrecer_accion("&Descargar e instalar", lambda: None)
        cuadro.Layout()
        wx.Yield()
        self.assertEqual(cuadro.GetClientSize(), wx.Size(860, 560))

    def test_p5_la_barra_se_ve_solo_con_avance_parcial_y_toma_lugar_de_novedades(
            self):
        dialogo = self._dialogo()
        dialogo.notas("Una novedad." * 20)
        dialogo.ofrecer_accion("&Descargar e instalar", lambda: None)
        self._mostrar(dialogo)
        self.assertFalse(dialogo.gauge.IsShown())
        tamano = dialogo.GetSize()
        estado = rect_visible(dialogo.txt_estado)
        notas_y = dialogo.txt_notas.GetPosition().y
        notas_alto = dialogo.txt_notas.GetSize().height
        botones = (dialogo.btn_accion, dialogo.btn_cerrar)
        botones_y = [boton.GetPosition() for boton in botones]
        self.assertLessEqual(
            notas_y - (estado.y + estado.height),
            formulario.ENTRE_CASILLAS + formulario.CONTROL_A_ETIQUETA
            + dialogo.txt_notas.FromDIP(campos.MARGEN_Y))

        dialogo.progreso(42)
        dialogo.Layout()
        wx.Yield()
        self.assertTrue(dialogo.gauge.IsShown())
        self.assertEqual(dialogo.GetSize(), tamano)
        estado = rect_visible(dialogo.txt_estado)
        self.assertGreaterEqual(
            dialogo.gauge.GetPosition().y, estado.y + estado.height)
        self.assertGreaterEqual(
            dialogo.txt_notas.GetPosition().y,
            dialogo.gauge.GetPosition().y
            + dialogo.gauge.GetSize().height)
        self.assertGreater(dialogo.txt_notas.GetPosition().y, notas_y)
        self.assertLess(dialogo.txt_notas.GetSize().height, notas_alto)
        self.assertEqual([boton.GetPosition() for boton in botones],
                         botones_y)

        dialogo.progreso(100)
        dialogo.Layout()
        wx.Yield()
        self.assertFalse(dialogo.gauge.IsShown())
        self.assertEqual(dialogo.GetSize(), tamano)
        self.assertEqual([boton.GetPosition() for boton in botones],
                         botones_y)

        dialogo.progreso(0)
        dialogo.Layout()
        wx.Yield()
        self.assertFalse(dialogo.gauge.IsShown())

        for valor in (1, 99):
            dialogo.progreso(valor)
            dialogo.Layout()
            wx.Yield()
            self.assertTrue(dialogo.gauge.IsShown(), valor)

        dialogo.progreso(None)
        dialogo.Layout()
        wx.Yield()
        self.assertTrue(dialogo.gauge.IsShown())
        self.assertEqual([boton.GetPosition() for boton in botones],
                         botones_y)

    def test_p3_novedades_sin_borde_ocupan_el_lugar_y_siguen_a_la_vista(self):
        dialogo = self._dialogo()
        self._mostrar(dialogo)
        texto = "\n".join([
            "- Corrige la lectura del chat",
            "- Mejora la voz",
            "- Suma atajos",
            "- Arregla descargas",
            "- Actualiza yt-dlp",
            "- Evita un cierre inesperado",
        ])
        esperado = actualizacion.notas_legibles(texto)
        dialogo.notas(texto)
        dialogo.ofrecer_accion("&Descargar e instalar", lambda: None)
        dialogo.Layout()
        wx.Yield()
        self.assertTrue(dialogo.txt_notas.IsShown())
        self.assertEqual(dialogo.txt_notas.GetValue(), esperado)
        self.assertEqual(esperado.count("\n"), 5)
        self.assertTrue(getattr(dialogo.txt_notas, "_sin_borde", False))
        self.assertTrue(getattr(dialogo.txt_estado, "_sin_borde", False))
        alto = dialogo.txt_notas.GetSize().height
        self.assertGreater(alto, 3 * dialogo.txt_notas.GetCharHeight())
        self.assertLess(
            dialogo.txt_notas.GetPosition().y + alto,
            dialogo.btn_cerrar.GetPosition().y)
        self.assertEqual(self._fuera_del_panel(dialogo), [])

        dialogo.progreso(42)
        dialogo.avance("Descargando la versión 1.2.3: 42 por ciento")
        dialogo.Layout()
        wx.Yield()
        self.assertEqual(
            dialogo.txt_estado.GetPosition().x,
            dialogo.gauge.GetPosition().x)
        self.assertTrue(dialogo.txt_notas.IsShown())
        self.assertEqual(dialogo.txt_notas.GetValue(), esperado)
        self.assertLess(dialogo.txt_notas.GetSize().height, alto)
        self.assertEqual(self._fuera_del_panel(dialogo), [])

    def _abajo_del_ultimo_renglon(self, dialogo):
        campo = dialogo.txt_estado
        valor = campo.GetValue()
        self.assertTrue(valor)
        posicion = campo.PositionToCoords(len(valor) - 1)
        atributo = wx.TextAttr()
        self.assertTrue(campo.GetStyle(len(valor) - 1, atributo))
        dc = wx.ClientDC(campo)
        dc.SetFont(atributo.GetFont())
        alto = dc.GetCharHeight()
        del dc
        return posicion.y + alto

    def test_r1_el_ultimo_renglon_del_estado_entra_entero(self):
        version = ("Hay una versión nueva, la 1.2.3. La instalada es la "
                   "1.1.0. La descarga pesa 12 MB.")
        descarga = "Descargando la versión 1.2.3: 42 por ciento."
        dos_lineas = ("Hay una versión nueva con un texto bastante largo que "
                      "ocupa dos renglones en el estado. La instalada es la "
                      "1.1.0.")
        textos = (version, descarga, dos_lineas)
        dialogo = self._dialogo()
        dialogo.avance(version)
        self._mostrar(dialogo)
        self.assertLessEqual(
            self._abajo_del_ultimo_renglon(dialogo),
            dialogo.txt_estado.GetClientSize().height)
        for angosto in (False, True):
            if angosto:
                ancho, alto = dialogo.GetClientSize()
                dialogo.SetClientSize((max(620, ancho - 100), alto))
                dialogo.Layout()
                wx.Yield()
            for texto in textos:
                for barra in (False, True):
                    dialogo.progreso(42 if barra else 100)
                    dialogo.avance(texto)
                    dialogo.Layout()
                    wx.Yield()
                    self.assertEqual(dialogo.gauge.IsShown(), barra)
                    self.assertLessEqual(
                        self._abajo_del_ultimo_renglon(dialogo),
                        dialogo.txt_estado.GetClientSize().height,
                        (angosto, barra))

    def test_p5_en_320_entran_estampa_botones_y_barra_con_cinco_renglones(
            self):
        dialogo = self._dialogo(con_novedades=False)
        self._mostrar(dialogo)
        dialogo.avance("uno\ndos\ntres\ncuatro\ncinco")
        dialogo.progreso(42)
        dialogo.ofrecer_accion("&Instalar OBS", lambda: None)
        dialogo.Layout()
        wx.Yield()
        self.assertEqual(dialogo.GetClientSize(), wx.Size(860, 320))
        self.assertIsNotNone(dialogo.estampa)
        self.assertEqual(dialogo.estampa.GetSize().height,
                         dialogo.panel.GetClientSize().height)
        self.assertTrue(dialogo.gauge.IsShown())
        self.assertEqual(self._fuera_del_panel(dialogo), [])

    def test_el_estado_mide_de_uno_a_cuatro_renglones(self):
        from guyrapu.ui.skin import letra

        dialogo = self._dialogo()
        self._mostrar(dialogo)
        campo = dialogo.txt_estado
        dc = wx.ClientDC(campo)
        dc.SetFont(letra.fuente(24, True))
        alto_24 = dc.GetCharHeight()
        dc.SetFont(letra.fuente(16, False))
        alto_16 = dc.GetCharHeight()
        del dc
        aire = campo.FromDIP(4) + 2 * campo.FromDIP(7)
        dialogo.avance("Una línea.")
        dialogo.Layout()
        wx.Yield()
        self.assertEqual(rect_visible(campo).height, alto_24 + aire)
        dialogo.avance("uno\ndos\ntres")
        dialogo.Layout()
        wx.Yield()
        self.assertEqual(rect_visible(campo).height,
                         alto_24 + 2 * alto_16 + aire
                         + campo.FromDIP(12))
        dialogo.avance("\n".join(f"Línea {n}" for n in range(20)))
        dialogo.Layout()
        wx.Yield()
        self.assertEqual(rect_visible(campo).height,
                         alto_24 + 3 * alto_16 + aire
                         + campo.FromDIP(12))

    def test_traer_al_frente_enfoca_accion_si_se_ve_y_sino_cerrar(self):
        dialogo = self._dialogo()
        self._mostrar(dialogo)
        frame = types.SimpleNamespace(_ventana_prueba=dialogo)
        self.assertTrue(actualizacion.traer_al_frente(
            frame, "_ventana_prueba"))
        self.assertIs(wx.Window.FindFocus(), dialogo.btn_cerrar)
        dialogo.ofrecer_accion("&Instalar", lambda: None)
        wx.Yield()
        self.assertTrue(actualizacion.traer_al_frente(
            frame, "_ventana_prueba"))
        self.assertIs(wx.Window.FindFocus(), dialogo.btn_accion)
        self.assertTrue(actualizacion.traer_al_frente(
            frame, "_ventana_prueba", "btn_cerrar"))
        self.assertIs(wx.Window.FindFocus(), dialogo.btn_cerrar)
        self.assertFalse(actualizacion.traer_al_frente(
            frame, "_no_existe"))
        dialogo._al_cerrar(mock.Mock())
        self.assertFalse(actualizacion.traer_al_frente(
            frame, "_ventana_prueba"))

    def test_p4_franja_a_la_izquierda_entera_y_sin_foco_ni_nombre(self):
        dialogo = self._dialogo()
        self._mostrar(dialogo)
        self.assertIsNotNone(dialogo.estampa)
        self.assertEqual(dialogo.estampa.GetSize().width, 260)
        self.assertEqual(
            dialogo.estampa.GetSize().height,
            dialogo.panel.GetClientSize().height)
        self.assertEqual(dialogo.estampa.GetName(), "")
        self.assertFalse(dialogo.estampa.AcceptsFocus())
        self.assertFalse(dialogo.estampa.AcceptsFocusFromKeyboard())
        self.assertFalse(dialogo.estampa.AcceptsFocusRecursively())

    def test_accion_principal_deja_secundario_el_cierre_con_foco_previo(self):
        dialogo = self._dialogo()
        self._mostrar(dialogo)
        dialogo.btn_cerrar.SetFocus()
        wx.Yield()
        dialogo.ofrecer_accion("&Instalar OBS", lambda: None)
        wx.Yield()
        self.assertEqual(dialogo.btn_accion.GetBackgroundColour(),
                         tema._T.primary)
        self.assertEqual(dialogo.btn_cerrar.GetBackgroundColour(),
                         tema._T.btn)

    def test_con_alto_contraste_ofrecer_accion_no_repinta_el_cierre(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            dialogo = self._dialogo()
            self._mostrar(dialogo)
            dialogo.btn_cerrar.SetFocus()
            wx.Yield()
            antes_accion = dialogo.btn_accion.GetBackgroundColour()
            antes_cierre = dialogo.btn_cerrar.GetBackgroundColour()
            dialogo.ofrecer_accion("&Instalar OBS", lambda: None)
            wx.Yield()
        self.assertEqual(dialogo.btn_accion.GetBackgroundColour(),
                         antes_accion)
        self.assertEqual(dialogo.btn_cerrar.GetBackgroundColour(),
                         antes_cierre)

    def test_p5_botones_abajo_a_la_derecha_y_su_texto_entra(self):
        dialogo = self._dialogo()
        dialogo.notas("Una novedad.")
        dialogo.ofrecer_accion("&Descargar e instalar", lambda: None)
        self._mostrar(dialogo)
        area = dialogo.GetClientSize()
        cambios = (
            ("&Descargar e instalar", "&Cerrar"),
            ("&Instalar y reiniciar", "&Más tarde"),
            ("&Abrir página", "&Cerrar"),
        )
        for etiqueta_accion, etiqueta_cierre in cambios:
            with self.subTest(accion=etiqueta_accion,
                              cierre=etiqueta_cierre):
                dialogo.ofrecer_accion(etiqueta_accion, lambda: None)
                dialogo.etiqueta_cerrar(etiqueta_cierre)
                dialogo.Layout()
                wx.Yield()
                botones = (dialogo.btn_accion, dialogo.btn_cerrar)
                self.assertEqual(
                    len({boton.GetPosition().y for boton in botones}), 1)
                self.assertLess(botones[0].GetPosition().x,
                                botones[1].GetPosition().x)
                self.assertEqual(
                    area.width - max(
                        boton.GetPosition().x + boton.GetSize().width
                        for boton in botones),
                    24)
                self.assertEqual(
                    area.height - (
                        botones[1].GetPosition().y
                        + botones[1].GetSize().height),
                    24)
                for boton in botones:
                    dc = wx.ClientDC(boton)
                    dc.SetFont(boton.GetFont())
                    texto = wx.Control.RemoveMnemonics(boton.GetLabel())
                    self.assertGreater(
                        boton.GetSize().width,
                        dc.GetTextExtent(texto).x, texto)
                self.assertEqual(self._fuera_del_panel(dialogo), [])

    def test_avance_cambia_el_estado_con_formato_sin_anunciar_ni_sonar(self):
        dialogo = self._dialogo()
        with mock.patch.object(actualizacion, "anunciar") as anunciar, \
                mock.patch.object(
                    espera_sonora.sound_player, "reproducir") as sonar:
            dialogo.estado("Buscando la última versión.")
            dialogo.progreso(100)
            sonar.reset_mock()
            with mock.patch.object(
                    actualizacion.texto_vestido, "estado",
                    wraps=actualizacion.texto_vestido.estado) as formatear:
                dialogo.avance("Primera frase. Segunda frase.")
            anunciar.assert_called_once_with(
                "Buscando la última versión.")
        formatear.assert_called_once_with(
            dialogo.txt_estado, "Primera frase. Segunda frase.")
        self.assertEqual(dialogo.txt_estado.GetValue(),
                         "Primera frase.\nSegunda frase.")
        sonar.assert_not_called()
        self.assertFalse(dialogo._espera._timer.IsRunning())

    def test_p7_alto_contraste_sin_franja_y_colores_del_sistema(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            dialogo = self._dialogo()
            self._mostrar(dialogo)
            self.assertIsNone(dialogo.estampa)
            self.assertNotIn(
                "EstampaGuy",
                [type(hijo).__name__
                 for hijo in dialogo.panel.GetChildren()])
            dialogo.avance("Primera frase. Segunda frase.")
            dialogo.notas("Una novedad.\nOtra novedad.")
            sistema = wx.SystemSettings.GetColour(
                wx.SYS_COLOUR_WINDOWTEXT)
            for control in (dialogo.txt_estado, dialogo.txt_notas):
                with self.subTest(control=control.GetName()):
                    atributo = wx.TextAttr()
                    self.assertTrue(control.GetStyle(0, atributo))
                    self.assertEqual(atributo.GetTextColour(), sistema)
                    self.assertEqual(
                        control.GetForegroundColour(), sistema)


if __name__ == "__main__":
    unittest.main()
