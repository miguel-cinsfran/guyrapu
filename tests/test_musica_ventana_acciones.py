# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los diálogos de listas de la ventana de música, sin abrirlos
en el caso de los diálogos y con la ventana real para los menús."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from tests.pseudo_prueba import con_pseudo
from tests.ventanas_prueba import app_de_prueba, destruir
from guyrapu.core.idioma import _
from guyrapu.music import listas
from guyrapu.music.modelo import Tema
from guyrapu.ui import lista_acciones, musica_ventana
from guyrapu.ui import musica_ventana_acciones as acciones


class DoblePedirTexto:
    """pedir_texto falso: captura sus argumentos y devuelve un texto."""

    ultimo = None
    respuesta = "Mi lista"

    def __init__(self, padre, titulo, rotulo, inicial="", *, accion,
                 validar=None, nota=""):
        self.padre = padre
        self.titulo = titulo
        self.rotulo = rotulo
        self.inicial = inicial
        self.accion = accion
        self.validar = validar
        self.nota = nota
        DoblePedirTexto.ultimo = self


class DoblePedirTextoCancelado(DoblePedirTexto):
    """pedir_texto falso que vuelve como si se hubiera cancelado."""

    respuesta = None


def _doble_pedir_texto(*args, **kwargs):
    return DoblePedirTexto(*args, **kwargs).respuesta


def _doble_pedir_texto_cancelado(*args, **kwargs):
    return DoblePedirTextoCancelado(*args, **kwargs).respuesta


class DobleConfirmar:
    """MessageDialog falso: captura el mensaje y el título, sin ventana."""

    respuesta = wx.ID_OK
    ultimo = None

    def __init__(self, parent, mensaje, titulo, estilo):
        self.mensaje = mensaje
        self.titulo = titulo
        self.estilo = estilo
        self.etiquetas = None
        self.destruida = False
        DobleConfirmar.ultimo = self

    def SetOKCancelLabels(self, si, no):
        self.etiquetas = (si, no)

    def ShowModal(self):
        return self.respuesta

    def Destroy(self):
        self.destruida = True


class DobleCarpeta:
    """DirDialog falso: captura el mensaje, sin ventana."""

    dialogo = None

    def __init__(self, parent, mensaje, defaultPath=""):
        self.mensaje = mensaje
        self.ruta_defecto = defaultPath
        DobleCarpeta.dialogo = self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def ShowModal(self):
        return wx.ID_OK

    def GetPath(self):
        return "C:/musica"


class DobleControl:
    """Control falso: solo guarda la carpeta que se le pide."""

    def __init__(self):
        self.cambiada = None

    def _carpeta(self):
        return "C:/vieja"

    def cambiar_carpeta(self, ruta):
        self.cambiada = ruta


class DobleVentana:
    """Ventana falsa: solo arma lo que `_cambiar_carpeta` necesita."""

    def __init__(self):
        self._control = DobleControl()

    def _reload_colecciones(self):
        return None

    def _cargar_fuente(self):
        return None


class TestConstantesAcciones(unittest.TestCase):
    """Las constantes de los diálogos salen marcadas donde se usan."""

    def test_constantes_salen_marcadas(self):
        nombres = ("TITULO", "TITULO_NUEVA", "TITULO_RENOMBRAR")
        with con_pseudo():
            for nombre in nombres:
                with self.subTest(nombre=nombre):
                    self.assertTrue(
                        _(getattr(acciones, nombre)).startswith("[¡"),
                        nombre)


class DobleVentanaCanciones:
    """Ventana falsa: solo lo que `Nueva lista…` necesita de las canciones."""

    def __init__(self, temas):
        self.temas = temas
        self.nueva = None

    def _con_temas(self):
        return self.temas

    def _leer_nombres(self):
        return ["Rock"]

    def _nueva_lista(self, temas):
        self.nueva = temas


class TestOpcionesAgregarALista(unittest.TestCase):
    """La opción de crear una lista recibe todas las canciones elegidas."""

    def test_nueva_lista_recibe_todas_las_canciones_elegidas(self):
        temas = [object(), object(), object()]
        ventana = DobleVentanaCanciones(temas)
        opciones = dict(
            acciones.AccionesVentanaMusica._opciones_agregar_a_lista(ventana))
        opciones["&Nueva lista…"]()
        self.assertIs(ventana.nueva, temas)


class TestAccionesDelMenu(unittest.TestCase):
    """Las tres acciones que viven en «Más acciones»."""

    def test_p6_las_tres_acciones_van_en_el_menu(self):
        class Ventana(acciones.AccionesVentanaMusica):
            def __init__(self):
                self._cargando = False
                self.hechas = []

            def _cambiar_carpeta(self, cargando):
                self.hechas.append(("cambiar", cargando))

            def alternar_igualacion(self):
                self.hechas.append(("igualar",))

            def examinar_carpeta(self):
                self.hechas.append(("examinar",))

            @property
            def cargando_carpeta(self):
                return self._cargando

        ventana = Ventana()
        lista = ventana._acciones_del_menu()
        self.assertEqual(
            [accion.etiqueta for accion in lista],
            ["Cambiar car&peta…", "&Igualar volumen",
             "Actuali&zar carpeta"])
        for accion in lista:
            accion.manejador()
        ventana._cargando = True
        lista[0].manejador()
        self.assertEqual(ventana.hechas, [
            ("cambiar", False), ("igualar",), ("examinar",),
            ("cambiar", True)])


class TestDialogosAcciones(unittest.TestCase):
    """Los diálogos muestran el mensaje y el título marcados, sin abrirse."""

    def test_pedir_nombre_muestra_rotulo_y_titulo_marcados(self):
        with mock.patch.object(acciones, "pedir_texto",
                               _doble_pedir_texto):
            with con_pseudo():
                nombre = acciones._pedir_nombre(
                    None, _(acciones.TITULO_NUEVA), "Vieja")
        dialogo = DoblePedirTexto.ultimo
        self.assertEqual(nombre, "Mi lista")
        self.assertTrue(dialogo.rotulo.startswith("[¡"), dialogo.rotulo)
        self.assertTrue(dialogo.titulo.startswith("[¡"), dialogo.titulo)
        self.assertEqual(dialogo.inicial, "Vieja")
        self.assertIn("&Crear", dialogo.accion)

    def test_pedir_nombre_renombrado_usa_cambiar_nombre(self):
        with mock.patch.object(acciones, "pedir_texto",
                               _doble_pedir_texto):
            with con_pseudo():
                acciones._pedir_nombre(
                    None, _(acciones.TITULO_RENOMBRAR), "Rock")
        self.assertIn("Cambiar &nombre", DoblePedirTexto.ultimo.accion)

    def test_validar_nombre_de_lista_dice_los_errores(self):
        with mock.patch.object(acciones, "pedir_texto",
                               _doble_pedir_texto):
            acciones._pedir_nombre(None, acciones._("Nueva lista"))
        validar = DoblePedirTexto.ultimo.validar
        self.assertEqual(validar("   "), "Escribe un nombre.")
        self.assertEqual(
            validar("a/b"),
            "El nombre no puede tener \\ / : * ? \" < > |")

    def test_pedir_nombre_cancelado_devuelve_none(self):
        with mock.patch.object(acciones, "pedir_texto",
                               _doble_pedir_texto_cancelado):
            with con_pseudo():
                self.assertIsNone(
                    acciones._pedir_nombre(None, _(acciones.TITULO_NUEVA)))

    def test_confirmar_borrar_muestra_pregunta_y_titulo_marcados(self):
        DobleConfirmar.respuesta = wx.ID_OK
        with mock.patch.object(acciones.confirmar, "MessageDialog",
                               DobleConfirmar):
            with con_pseudo():
                self.assertTrue(
                    acciones._confirmar_borrar(None, "Rock"))
        dialogo = DobleConfirmar.ultimo
        self.assertTrue(dialogo.mensaje.startswith("[¡"), dialogo.mensaje)
        self.assertIn("Rock", dialogo.mensaje)
        self.assertTrue(dialogo.titulo.startswith("[¡"), dialogo.titulo)
        self.assertTrue(dialogo.etiquetas[0].startswith("[¡"),
                        dialogo.etiquetas)
        self.assertIn("&Eliminar", dialogo.etiquetas[0])
        self.assertIn("&Cancelar", dialogo.etiquetas[1])
        self.assertTrue(dialogo.destruida)

    def test_confirmar_borrar_con_no_devuelve_falso(self):
        DobleConfirmar.respuesta = wx.ID_CANCEL
        self.addCleanup(setattr, DobleConfirmar, "respuesta", wx.ID_OK)
        with mock.patch.object(acciones.confirmar, "MessageDialog",
                               DobleConfirmar):
            with con_pseudo():
                self.assertFalse(
                    acciones._confirmar_borrar(None, "Rock"))

    def test_cambiar_carpeta_muestra_mensaje_marcado_y_cambia(self):
        ventana = DobleVentana()
        with mock.patch.object(acciones.wx, "DirDialog", DobleCarpeta):
            with con_pseudo():
                acciones.AccionesVentanaMusica._cambiar_carpeta(ventana)
        dialogo = DobleCarpeta.dialogo
        self.assertTrue(dialogo.mensaje.startswith("[¡"), dialogo.mensaje)
        self.assertEqual(ventana._control.cambiada, "C:/musica")


class TestMenusReales(unittest.TestCase):
    """Menús de la ventana real de Música: órdenes por fila y Suprimir."""

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = str(Path(self.tmp.name) / "listas")
        parche = mock.patch.object(
            musica_ventana, "anunciar",
            lambda texto, urgente=True: None)
        parche.start()
        self.addCleanup(parche.stop)
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            destruir(self.ventana)

    def _abrir(self, abrir_listas=False, estado=None):
        from tests.test_musica_ventana import ControlFalso, _biblioteca_de
        temas = (Tema("C:/Musica/rock.mp3", "Rock"),)
        listas.guardar(self.carpeta, "Mía", temas)
        control = ControlFalso(
            biblioteca=_biblioteca_de("Rock"),
            carpeta_listas=self.carpeta,
            temas_listas={"Mía": temas},
            estado=estado)
        if estado is not None:
            control.cola = estado.cola
        self.ventana = musica_ventana.VentanaMusica(
            None, control, abrir_listas=abrir_listas)

    def _items(self, pieza):
        menu = pieza._construir_menu()
        self.addCleanup(menu.Destroy)
        return menu.GetMenuItems()

    def test_p1_menu_de_colecciones_en_biblioteca_oculta_las_de_lista_propia(
            self):
        self._abrir()
        self.ventana.lb_colecciones.SetSelection(0)
        items = self._items(self.ventana._colecciones)
        self.assertEqual(
            [item.GetItemLabel() for item in items],
            ["&Reproducir\tEnter", "A&gregar a la cola\tCtrl+Enter", "",
             "&Nueva lista…"])
        self.assertTrue(all(item.IsEnabled() for item in items))

    def test_p1_menu_de_colecciones_en_lista_propia_muestra_sus_ordenes(self):
        self._abrir(abrir_listas=True)
        items = self._items(self.ventana._colecciones)
        self.assertEqual(
            [item.GetItemLabel() for item in items if not item.IsSeparator()],
            ["&Reproducir\tEnter", "A&gregar a la cola\tCtrl+Enter",
             "&Editar lista…", "Cambiar n&ombre…\tF2",
             "&Nueva lista…", "E&liminar lista…\tDel"])
        self.assertTrue(items[-2].IsSeparator())
        self.assertEqual(items[-1].GetItemLabel(), "E&liminar lista…\tDel")

    def test_p1_f2_en_biblioteca_anuncia_el_motivo(self):
        self._abrir()
        self.ventana.lb_colecciones.SetSelection(0)
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.KeyCode = wx.WXK_F2
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.ventana.lb_colecciones.GetEventHandler().ProcessEvent(evento)
        anunciar.assert_called_once_with("Solo en una lista propia.")

    def test_p2_cola_vacia_apaga_lo_pasajero_con_su_motivo(self):
        self._abrir()
        items = {item.GetItemLabel(): item
                 for item in self._items(self.ventana._cola)
                 if not item.IsSeparator()}
        self.assertFalse(
            items["&Mezclar (la cola está vacía)"].IsEnabled())
        self.assertFalse(
            items["&Vaciar (la cola está vacía)"].IsEnabled())
        self.assertFalse(
            items["&Ir al que suena (no suena ningún tema)"].IsEnabled())
        self.assertTrue(items["&Guardar como lista…"].IsEnabled())

    def test_p4_en_la_cola_suprimir_va_ultima_detras_de_un_separador(self):
        from tests.test_musica_ventana import _estado
        self._abrir(estado=_estado("Rock", "Jazz"))
        self.ventana.lb_cola.SetSelection(0)
        items = self._items(self.ventana._cola)
        self.assertEqual(items[-1].GetItemLabel(), "&Eliminar\tDel")
        self.assertTrue(items[-2].IsSeparator())


if __name__ == "__main__":
    unittest.main()
