# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana de participación en el chat.

Abren ventanas: quedan escritas para correrlas en la PC de pruebas. Toda
ventana de primer nivel se libera con `tests/ventanas_prueba.destruir`.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core.config import TIPO_SUPERCHAT, TIPO_TEXTO
from guyrapu.ui import chat_acciones, chat_participacion, formulario
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.lista_chat import MensajeChat
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


class Evento:
    """Doble mínimo de un evento de teclado de wx."""

    def __init__(self, keycode=0):
        self._keycode = keycode
        self.skipped = False

    def GetKeyCode(self):
        return self._keycode

    def Skip(self):
        self.skipped = True


def _mensaje(autor="Ana", identificador="C", tipo=TIPO_TEXTO, monto=""):
    return MensajeChat(plataforma="youtube", autor=autor,
                       identificador=identificador, texto="hola",
                       hora="12:00", tipo=tipo, monto=monto, rol="")


@unittest.skipUnless(_HAY_WX, "wx no está instalado")
class TestVentanaParticipacion(unittest.TestCase):

    def setUp(self):
        app_de_prueba()
        self.frame = wx.Frame(None)
        self.lb = wx.ListBox(self.frame)
        self.chat = ControladorChat(
            self.lb, 500, activo=lambda: True,
            autor_oculto=lambda autor: False,
            formatear=lambda *args: "", al_superchat=lambda monto: None)
        self.acciones = chat_acciones.AccionesChat(
            self.lb, self.chat, mock.Mock(), {}, lambda: None, self.frame)
        self.addCleanup(destruir, self.frame)

    def _sumar(self, autor="Ana", identificador="C"):
        self.chat.participacion.sumar(_mensaje(autor, identificador))

    def _sumar_regalo(self, autor, identificador, monto):
        self.chat.participacion.sumar(_mensaje(
            autor, identificador, TIPO_SUPERCHAT, monto))

    def _abrir(self):
        dialogo = chat_participacion.VentanaParticipacion(
            self.frame, self.acciones)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _cuadro_archivo(self, ruta):
        cuadro = mock.MagicMock()
        cuadro.ShowModal.return_value = wx.ID_OK
        cuadro.GetPath.return_value = str(ruta)
        crear = mock.patch.object(chat_participacion.wx, "FileDialog",
                                  return_value=cuadro)
        parche = crear.start()
        self.addCleanup(parche.stop)
        cuadro.__enter__.return_value = cuadro
        return cuadro

    def test_el_foco_queda_en_la_lista_al_abrir(self):
        self._sumar()
        dialogo = self._abrir()
        self.assertIs(dialogo.FindFocus(), dialogo.lb_participacion)

    def test_la_lista_tiene_el_nombre_accesible_exacto(self):
        dialogo = self._abrir()
        self.assertEqual(dialogo.lb_participacion.GetName(), "Participación")

    def test_sin_mensajes_muestra_la_linea_vacia(self):
        dialogo = self._abrir()
        self.assertTrue(dialogo.lista_vacia.vacia())
        self.assertEqual(
            dialogo.lb_participacion.GetString(0),
            "No hay mensajes. Aquí aparece cuántos mensajes y regalos envió "
            "cada persona. Conecta un directo para verlo.")

    def test_p7_con_directo_conectado_sin_mensajes_dice_su_texto(self):
        self.frame._conectado = True
        dialogo = self._abrir()
        self.assertTrue(dialogo.lista_vacia.vacia())
        self.assertEqual(
            dialogo.lb_participacion.GetString(0),
            "No hay mensajes en este directo. Aquí aparece cuántos mensajes y "
            "regalos envió cada persona a medida que llegan.")

    def test_muestra_las_lineas_ordenadas(self):
        self._sumar("Beto", "B")
        self._sumar("Ana", "A")
        self._sumar("Ana", "A")
        dialogo = self._abrir()
        self.assertEqual(list(dialogo.lb_participacion.GetStrings()),
                         ["Ana: 2 mensajes", "Beto: 1 mensaje"])

    def test_p7_cada_persona_ocupa_una_fila_con_puesto_nombre_y_mensajes(self):
        import wx
        from guyrapu.ui.skin import filas as skin_filas
        self._sumar("Beto", "B")
        self._sumar("Ana", "A")
        self._sumar("Ana", "A")
        dialogo = self._abrir()
        lista = dialogo.lb_participacion
        self.assertIsNotNone(skin_filas.funcion(lista))
        self.assertTrue(skin_filas.titulo_negrita(lista))
        primera = skin_filas.funcion(lista)(0)
        self.assertEqual((primera.principal, primera.detalle, primera.derecha),
                         ("1. Ana", "Sin regalos", "2 mensajes"))
        segunda = skin_filas.funcion(lista)(1)
        self.assertEqual((segunda.principal, segunda.derecha),
                         ("2. Beto", "1 mensaje"))
        self.assertEqual(dialogo.GetSize(), wx.Size(560, 560))

    def test_p7_el_regalo_va_en_la_segunda_linea_de_la_fila(self):
        from guyrapu.ui.skin import filas as skin_filas
        self._sumar_regalo("Beto", "B", "$5")
        dialogo = self._abrir()
        fila = skin_filas.funcion(dialogo.lb_participacion)(0)
        regalos = self.chat.participacion.filas(
            chat_participacion.ORDEN_MENSAJES)[0].regalos
        self.assertEqual(fila.detalle, regalos)

    def test_el_cuadro_de_orden_existe_con_su_nombre(self):
        dialogo = self._abrir()
        self.assertEqual(dialogo.cb_orden.GetName(), "Ordenar por")
        self.assertEqual(list(dialogo.cb_orden.GetStrings()),
                         ["Mensajes", "Regalos"])

    def test_hay_8_px_entre_la_lista_y_la_fila_de_orden(self):
        dialogo = self._abrir()
        dialogo.Layout()
        lista = rect_visible(dialogo.lb_participacion)
        orden = rect_visible(dialogo.cb_orden)
        separacion = orden.y - lista.y - lista.height
        self.assertEqual(separacion, 8)

    def test_el_rotulo_queda_arriba_de_la_lista_con_la_separacion_comun(self):
        self._sumar()
        dialogo = self._abrir()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.SafeYield()
        rotulo = dialogo._panel.GetChildren()[0]
        lista = rect_visible(dialogo.lb_participacion)
        self.assertEqual(
            lista.y - (rotulo.GetPosition().y
                       + rotulo.GetSize().height),
            formulario.ETIQUETA_A_CONTROL)
        self.assertEqual(rotulo.GetPosition().x, formulario.MARGEN)
        self.assertEqual(rotulo.GetPosition().y, formulario.MARGEN)
        self.assertEqual(lista.x, formulario.MARGEN)
        self.assertEqual(
            dialogo._panel.GetClientSize().width - lista.x - lista.width,
            formulario.MARGEN)
        cliente = dialogo.GetClientSize()
        cerrar = dialogo.btn_cerrar
        self.assertEqual(
            cliente.width - cerrar.GetPosition().x - cerrar.GetSize().width,
            formulario.MARGEN)
        self.assertEqual(
            cliente.height - cerrar.GetPosition().y - cerrar.GetSize().height,
            formulario.MARGEN)

    def test_el_boton_de_resumenes_existe_con_su_nombre(self):
        dialogo = self._abrir()
        self.assertEqual(dialogo.btn_resumenes.GetName(),
                         "Abrir carpeta de resúmenes")

    def test_guardar_y_resumenes_a_la_izquierda_y_cerrar_solo_a_la_derecha(
            self):
        self._sumar()
        dialogo = self._abrir()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.SafeYield()
        panel = dialogo._panel
        ancho = panel.GetClientSize().width
        guardar = rect_visible(dialogo.btn_guardar)
        resumenes = rect_visible(dialogo.btn_resumenes)
        cerrar = rect_visible(dialogo.btn_cerrar)
        self.assertEqual(guardar.x, formulario.MARGEN)
        self.assertEqual(resumenes.x,
                         guardar.x + guardar.width
                         + formulario.ENTRE_BOTONES)
        self.assertGreater(cerrar.x,
                           resumenes.x + resumenes.width)
        self.assertEqual(
            ancho - cerrar.x - cerrar.width, formulario.MARGEN)
        self.assertEqual(guardar.y, resumenes.y)
        self.assertEqual(guardar.y, cerrar.y)

    def test_cambiar_el_orden_reordena_y_deja_el_foco_en_la_lista(self):
        self._sumar("Ana", "A")
        self._sumar_regalo("Beto", "B", "200 diamantes")
        self._sumar_regalo("Carla", "C", "US$50.00")
        dialogo = self._abrir()
        self.assertEqual(list(dialogo.lb_participacion.GetStrings()),
                         ["Ana: 1 mensaje",
                          "Beto: 1 mensaje, 200 diamantes",
                          "Carla: 1 mensaje, 50,00 US$"])
        dialogo.cb_orden.SetSelection(1)
        dialogo._cambiar_orden()
        self.assertEqual(list(dialogo.lb_participacion.GetStrings()),
                         ["Beto: 1 mensaje, 200 diamantes",
                          "Carla: 1 mensaje, 50,00 US$",
                          "Ana: 1 mensaje"])
        self.assertIs(dialogo.FindFocus(), dialogo.lb_participacion)
        self.assertEqual(dialogo.lb_participacion.GetSelection(), 0)

    def test_abrir_resumenes_usa_el_explorador(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        carpeta = Path(temporal.name) / "resumenes_sesion"
        dialogo = self._abrir()
        with mock.patch.object(chat_participacion.paths, "resumenes_sesion",
                               return_value=carpeta), \
                mock.patch.object(chat_participacion.os, "startfile") as abrir:
            dialogo._abrir_resumenes()
        abrir.assert_called_once_with(str(carpeta))
        self.assertTrue(carpeta.is_dir())

    def test_guarda_las_lineas_y_anuncia(self):
        self._sumar("Ana", "A")
        self._sumar("Ana", "A")
        self._sumar("Beto", "B")
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        ruta = Path(temporal.name) / "participacion.txt"
        self._cuadro_archivo(ruta)
        dialogo = self._abrir()
        with mock.patch.object(chat_participacion._snd, "reproducir") as sonar, \
                mock.patch.object(chat_participacion, "anunciar") as anunciar:
            dialogo._guardar()
        self.assertEqual(ruta.read_text(encoding="utf-8"),
                         "Ana: 2 mensajes\nBeto: 1 mensaje\n")
        sonar.assert_called_once_with("listo")
        anunciar.assert_called_once_with("Participación guardada.")

    def test_guardar_vacio_no_abre_el_cuadro_y_lo_dice(self):
        dialogo = self._abrir()
        with mock.patch.object(chat_participacion.wx, "FileDialog") as crear, \
                mock.patch.object(chat_participacion, "anunciar") as anunciar:
            dialogo._guardar()
        crear.assert_not_called()
        anunciar.assert_called_once_with(
            "No hay mensajes. Aquí aparece cuántos mensajes y regalos envió "
            "cada persona. Conecta un directo para verlo.")

    def test_si_falla_avisa_con_el_sonido_de_error(self):
        self._sumar()
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self._cuadro_archivo(Path(temporal.name) / "participacion.txt")
        dialogo = self._abrir()
        with mock.patch.object(dialogo, "_escribir",
                               side_effect=OSError("disco lleno")), \
                mock.patch.object(chat_participacion._snd,
                                  "reproducir") as sonar, \
                mock.patch.object(chat_participacion.confirmar,
                                  "avisar") as avisar:
            dialogo._guardar()
        sonar.assert_called_once_with("error")
        self.assertIs(avisar.call_args.kwargs["icono"],
                      chat_participacion.confirmar.ICON_ERROR)

    def test_escape_cierra(self):
        dialogo = self._abrir()
        with mock.patch.object(dialogo, "EndModal") as cerrar:
            dialogo._tecla_dialogo(Evento(wx.WXK_ESCAPE))
        cerrar.assert_called_once_with(wx.ID_CANCEL)

    def test_la_foto_no_cambia_mientras_la_ventana_esta_abierta(self):
        self._sumar("Ana", "A")
        dialogo = self._abrir()
        self._sumar("Beto", "B")
        self.assertEqual(list(dialogo.lb_participacion.GetStrings()),
                         ["Ana: 1 mensaje"])

    def test_nombres_y_orden_de_tab(self):
        dialogo = self._abrir()
        controles = [
            control for control in dialogo._panel.GetChildren()
            if isinstance(control, (wx.ListBox, wx.Choice, wx.Button))]
        self.assertEqual([control.GetName() for control in controles],
                         ["Participación", "Ordenar por", "Guardar",
                          "Abrir carpeta de resúmenes", "Cerrar"])

    def test_letras_de_acceso_sin_repetir(self):
        dialogo = self._abrir()
        etiquetas = [
            control.GetLabel() for control in dialogo._panel.GetChildren()
            if isinstance(control, (wx.StaticText, wx.Button))]
        letras = [etiqueta[etiqueta.index("&") + 1].lower()
                  for etiqueta in etiquetas if "&" in etiqueta]
        self.assertEqual(len(letras), len(set(letras)))
        self.assertEqual(letras, ["p", "d", "g", "a", "c"])

    def test_letras_de_acceso_sin_repetir_en_ingles(self):
        from tests.letras_acceso import ingles

        with ingles():
            dialogo = self._abrir()
            etiquetas = [
                control.GetLabel() for control in dialogo._panel.GetChildren()
                if isinstance(control, (wx.StaticText, wx.Button))]
            letras = [etiqueta[etiqueta.index("&") + 1].lower()
                      for etiqueta in etiquetas if "&" in etiqueta]
        self.assertEqual(len(letras), len(set(letras)))
        self.assertEqual(letras, ["p", "t", "s", "o", "c"])

    def test_el_orden_de_los_hijos_es_el_de_main(self):
        dialogo = self._abrir()

        def firma(hijo):
            if isinstance(hijo, wx.StaticText):
                return (type(hijo).__name__, hijo.GetLabel())
            return (type(hijo).__name__, hijo.GetName())

        self.assertEqual(
            [firma(hijo) for hijo in dialogo._panel.GetChildren()],
            [("StaticText", "&Participación:"),
             ("ListBox", "Participación"),
             ("StaticText", "Or&denar por:"),
             ("Choice", "Ordenar por"),
             ("Button", "Guardar"),
             ("Button", "Abrir carpeta de resúmenes"),
             ("Button", "Cerrar")])


if __name__ == "__main__":
    unittest.main()


class TestFilaParticipacion(unittest.TestCase):
    """La fila de una persona, sin ventana: solo sus partes."""

    def test_p7_puesto_y_nombre_con_el_mensaje_a_la_derecha(self):
        from guyrapu.ui import fila_participacion
        from guyrapu.ui.participacion_chat import FilaParticipacion
        from guyrapu.ui.skin.filas import Fila
        fila = fila_participacion.fila(
            FilaParticipacion(1, "Ana", 12, "", "Ana: 12 mensajes"))
        self.assertEqual(fila, Fila("1. Ana", "Sin regalos", "12 mensajes"))

    def test_p7_con_regalos_muestra_lo_que_regalo_y_el_singular(self):
        from guyrapu.ui import fila_participacion
        from guyrapu.ui.participacion_chat import FilaParticipacion
        fila = fila_participacion.fila(FilaParticipacion(
            2, "Beto", 1, "30 diamantes", "Beto: 1 mensaje, 30 diamantes"))
        self.assertEqual((fila.principal, fila.detalle, fila.derecha),
                         ("2. Beto", "30 diamantes", "1 mensaje"))
