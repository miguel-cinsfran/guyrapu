# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana de mensajes automáticos: lista, acciones y cableado.

Abre ventanas.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.capture import programados
from guyrapu.core import paths
from guyrapu.interaction import paquetes
from guyrapu.obs import estilos_aviso
from guyrapu.ui import comando_mensajes_automaticos
from guyrapu.ui import cuadro_edicion
from guyrapu.ui import gui
from guyrapu.ui import mensaje_automatico_cuadro
from guyrapu.ui import mensajes_automaticos_ventana
from guyrapu.ui import panel_de_coleccion
from tests.letras_acceso import letras_repetidas
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _mensaje(nombre, texto=None, destino="chat", activo=True, estilo="clasico",
             medio=""):
    return {
        "nombre": nombre, "texto": texto or nombre, "medio": medio,
        "minutos_min": 10,
        "minutos_max": 10, "activo": activo, "proximo": 0.0,
        "destino": destino, "estilo": estilo, "segundos_pantalla": 10,
        "mensajes_entre": 0,
    }


class FrameDoble:
    def __init__(self):
        self._config = {"programados_activo": False}
        self.mi_programados_activo = mock.Mock()
        self.programador = mock.Mock()
        self._bind_menu = mock.Mock()

    def _accel(self, _accion):
        return "\tCtrl+Mayús+A"


class BaseVentana(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _padre(self):
        padre = wx.Frame(None)
        padre._config = {"programados_activo": False}
        padre.mi_programados_activo = mock.Mock()
        padre.programador = mock.Mock()
        self.addCleanup(destruir, padre)
        return padre

    def _panel(self, mensajes=None):
        if mensajes is not None:
            programados.guardar(paths.mensajes_programados(), mensajes)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = mensajes_automaticos_ventana.PanelMensajesAutomaticos(
            marco, self._padre())
        self.addCleanup(destruir, panel)
        return panel

    def _nombres_en_disco(self):
        return [m["nombre"] for m in programados.cargar(
            paths.mensajes_programados())]

    def _cuadro(self, mensaje=None, otros=()):
        cuadro = mensaje_automatico_cuadro.DialogoMensaje(
            None, mensaje or {}, otros)
        self.addCleanup(destruir, cuadro)
        return cuadro

    def _paquete(self, elementos):
        ruta = Path(self.tmp.name) / "paquete.zip"
        paquetes.exportar(ruta, "avisos", elementos)
        return ruta


class TestContratos(BaseVentana):

    def test_el_panel_funciona_dentro_de_un_frame(self):
        programados.guardar(paths.mensajes_programados(),
                            [_mensaje("A", texto="Hola", destino="chat")])
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = mensajes_automaticos_ventana.PanelMensajesAutomaticos(
            marco, self._padre())
        self.addCleanup(destruir, panel)
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar") as decir:
            panel._escuchar()
        decir.assert_called_once_with("Hola")

    def test_el_mensaje_nuevo_nace_activo(self):
        cuadro = mensaje_automatico_cuadro.DialogoMensaje(None, {}, [])
        self.addCleanup(destruir, cuadro)
        self.assertTrue(cuadro.chk_activo.GetValue())

    def test_el_cuadro_tiene_todos_los_campos_en_su_rango(self):
        cuadro = mensaje_automatico_cuadro.DialogoMensaje(None, {}, [])
        self.addCleanup(destruir, cuadro)
        self.assertEqual(cuadro.cho_destino.GetStrings(),
                         ["Chat", "Vídeo", "Chat y vídeo"])
        self.assertEqual(cuadro.cho_estilo.GetCount(), 6)
        self.assertEqual((cuadro.sp_segundos.GetMin(), cuadro.sp_segundos.GetMax()),
                         (3, 60))
        self.assertEqual((cuadro.sp_min.GetMin(), cuadro.sp_min.GetMax()),
                         (5, 240))
        self.assertEqual((cuadro.sp_entre.GetMin(), cuadro.sp_entre.GetMax()),
                          (0, 100))

    def test_la_seccion_contenido_tiene_sus_rotulos_en_orden(self):
        cuadro = self._cuadro()
        self.assertEqual(
            tuple(cuadro._contenido.rotulos()),
            ("&Texto:", "&Mostrar en:", "Me&dio:", "&Segundos en pantalla:",
             "&Estilo:"))

    def test_p3_el_cuadro_ofrece_la_eleccion_de_medio(self):
        self.assertEqual(self._cuadro().cho_medio.GetStrings(), ["Ninguno"])

    def test_p3_un_mensaje_guardado_sin_medio_se_abre_sin_medio(self):
        cuadro = self._cuadro({"nombre": "aviso", "texto": "Hola",
                               "destino": "video"})
        self.assertEqual(cuadro.cho_medio.GetSelection(), 0)
        self.assertEqual(cuadro.datos()["medio"], "")

    def test_abrir_y_devolver_el_modelo_conserva_todo_el_contenido(self):
        mensaje = _mensaje("aviso", texto="Hola {usuario}", destino="ambos",
                           estilo="banda")
        mensaje["segundos_pantalla"] = 25
        esperado = {"texto": "Hola {usuario}", "destino": "ambos",
                    "estilo": "banda", "segundos_pantalla": 25}
        guardados = self._cuadro(mensaje).datos()
        reabierto = self._cuadro(guardados).datos()
        for datos in (guardados, reabierto):
            with self.subTest(datos=datos):
                self.assertEqual(
                    {clave: datos[clave] for clave in esperado}, esperado)

    def test_el_cuadro_no_guarda_con_nombre_vacio_o_repetido(self):
        cuadro = self._cuadro()
        cuadro.txt_texto.SetValue("Hola")
        with mock.patch.object(cuadro_edicion, "anunciar") as decir, \
                mock.patch.object(cuadro, "EndModal") as cerrar, \
                mock.patch.object(cuadro.txt_nombre, "SetFocus") as foco:
            cuadro._al_aceptar(None)
        cerrar.assert_not_called()
        decir.assert_called_once_with("El mensaje necesita un nombre.")
        foco.assert_called_once()
        repetido = self._cuadro(otros=[{"nombre": "A"}])
        repetido.txt_nombre.SetValue("A")
        with mock.patch.object(cuadro_edicion, "anunciar") as decir, \
                mock.patch.object(repetido, "EndModal") as cerrar:
            repetido._al_aceptar(None)
        cerrar.assert_not_called()
        decir.assert_called_once_with("Ya hay un mensaje llamado A.")

    def test_el_cuadro_no_guarda_con_texto_o_intervalo_rechazado(self):
        cuadro = self._cuadro()
        cuadro.txt_nombre.SetValue("A")
        with mock.patch.object(cuadro_edicion, "anunciar") as decir, \
                mock.patch.object(cuadro, "EndModal") as cerrar, \
                mock.patch.object(cuadro.txt_texto, "SetFocus") as foco:
            cuadro._al_aceptar(None)
        cerrar.assert_not_called()
        decir.assert_called_once_with(
            "El mensaje automático necesita un texto o un medio.")
        foco.assert_called_once()
        cuadro.txt_texto.SetValue("Hola")
        with mock.patch.object(cuadro.sp_min, "GetValue", return_value=10), \
                mock.patch.object(cuadro.sp_max, "GetValue", return_value=4), \
                mock.patch.object(cuadro_edicion, "anunciar") as decir, \
                mock.patch.object(cuadro, "EndModal") as cerrar, \
                mock.patch.object(cuadro.sp_max, "SetFocus") as foco:
            cuadro._al_aceptar(None)
        cerrar.assert_not_called()
        decir.assert_called_once_with(
            "El intervalo máximo no puede ser menor que el mínimo.")
        foco.assert_called_once()

    def test_p3_la_eleccion_empieza_por_el_predeterminado(self):
        cuadro = mensaje_automatico_cuadro.DialogoMensaje(None, {}, [])
        self.addCleanup(destruir, cuadro)
        self.assertEqual(cuadro.cho_estilo.GetString(0),
                         "Predeterminado (Guyrapu)")
        self.assertEqual(cuadro.cho_estilo.GetSelection(), 0)
        self.assertEqual(cuadro.datos()["estilo"], "")

    def test_p3_el_predeterminado_lleva_el_nombre_del_estilo_del_tipo(self):
        estilos_aviso.guardar_por_tipo(
            paths.estilos_avisos(), {"mensaje": "banda"})
        cuadro = mensaje_automatico_cuadro.DialogoMensaje(None, {}, [])
        self.addCleanup(destruir, cuadro)
        self.assertEqual(cuadro.cho_estilo.GetString(0),
                         "Predeterminado (Banda)")

    def test_p3_elegir_predeterminado_guarda_el_estilo_vacio(self):
        cuadro = self._cuadro(
            _mensaje("A", texto="Hola", destino="video", estilo="tarjeta"))
        self.assertEqual(cuadro.cho_estilo.GetSelection(), 4)
        cuadro.cho_estilo.SetSelection(0)
        self.assertEqual(cuadro.datos()["estilo"], "")

    def test_las_letras_de_acceso_no_se_repiten_en_el_cuadro(self):
        cuadro = mensaje_automatico_cuadro.DialogoMensaje(None, {}, [])
        self.addCleanup(destruir, cuadro)
        self.assertEqual(letras_repetidas(cuadro), {})


class TestAcciones(BaseVentana):

    def test_p3_tiene_las_acciones_con_sus_teclas(self):
        panel = self._panel([])
        claves = [(accion.clave, accion.tecla) for accion in panel._acciones]
        self.assertEqual(claves, [
            ("agregar", None), ("editar", "intro"), ("renombrar", "f2"),
            ("duplicar", "ctrl+d"), ("subir", "alt+flecha_arriba"),
            ("bajar", "alt+flecha_abajo"),
            ("pausar", None), ("escuchar", None), ("probar", None),
            ("eliminar", "suprimir"), ("exportar", None), ("importar", None)])
        sin_elemento = {accion.clave for accion in panel._acciones
                        if not accion.necesita_elemento}
        self.assertEqual(sin_elemento, {"agregar", "exportar", "importar"})

    def test_renombrar_valida_el_nombre_con_pedir_texto(self):
        panel = self._panel([_mensaje("A"), _mensaje("B")])
        panel.lista.SetSelection(0)
        captado = {}

        def pedir(padre, titulo, rotulo, inicial="", *, accion, validar=None,
                  nota=""):
            captado.update(titulo=titulo, rotulo=rotulo, inicial=inicial,
                           accion=accion, validar=validar)
            return "nuevo"

        with mock.patch.object(panel_de_coleccion, "pedir_texto",
                               pedir), \
                mock.patch.object(panel_de_coleccion,
                                  "anunciar") as decir:
            panel.renombrar()
        validar = captado["validar"]
        self.assertEqual(validar(""), "El mensaje necesita un nombre.")
        self.assertEqual(validar("B"), "Ya hay un mensaje llamado B.")
        self.assertEqual(validar("nuevo"), "")
        self.assertEqual(captado["titulo"], "Cambiar nombre")
        self.assertEqual(captado["rotulo"], "&Nombre:")
        self.assertEqual(captado["accion"], "Cambiar &nombre")
        self.assertEqual(captado["inicial"], "A")
        self.assertEqual(self._nombres_en_disco(), ["nuevo", "B"])
        decir.assert_called_once_with("Nombre cambiado")

    def test_duplicar_deja_la_copia_debajo_del_original(self):
        panel = self._panel([_mensaje("A"), _mensaje("B")])
        panel.lista.SetSelection(0)
        with mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.duplicar()
        self.assertEqual(self._nombres_en_disco(), ["A", "A (copia)", "B"])
        self.assertEqual(panel.lista.GetSelection(), 1)
        decir.assert_called_once_with("Mensaje duplicado")

    def test_p5_alt_flecha_arriba_y_abajo_mueven_el_mensaje(self):
        panel = self._panel([_mensaje("A"), _mensaje("B"), _mensaje("C")])
        panel.lista.SetSelection(1)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar"):
            for tecla, esperado, elegido in (
                    (wx.WXK_DOWN, ["A", "C", "B"], 2),
                    (wx.WXK_UP, ["A", "B", "C"], 1)):
                with self.subTest(tecla=tecla):
                    evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
                    evento.KeyCode = tecla
                    evento.SetAltDown(True)
                    panel.lista.GetEventHandler().ProcessEvent(evento)
                    self.assertEqual(self._nombres_en_disco(), esperado)
                    self.assertEqual(panel.lista.GetSelection(), elegido)

    def test_subir_y_bajar_mueven_y_guardan_el_orden(self):
        panel = self._panel([_mensaje("A"), _mensaje("B"), _mensaje("C")])
        panel.lista.SetSelection(2)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar"):
            panel._mover(-1)
        self.assertEqual(self._nombres_en_disco(), ["A", "C", "B"])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar") as decir:
            panel._mover(-1)
        decir.assert_called_once_with("Posición 1 de 3")
        self.assertEqual(self._nombres_en_disco(), ["A", "C", "B"])

    def test_escuchar_dice_el_estilo_si_sale_en_el_video(self):
        panel = self._panel([
            _mensaje("A", texto="Hola", destino="video", estilo="clasico")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar") as decir:
            panel._escuchar()
        decir.assert_called_once_with("Hola. Estilo: Clásico.")

    def test_p4_escuchar_usa_el_predeterminado_del_tipo(self):
        estilos_aviso.guardar_por_tipo(
            paths.estilos_avisos(), {"mensaje": "banda"})
        panel = self._panel([
            _mensaje("A", texto="Hola", destino="video", estilo="")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar") as decir:
            panel._escuchar()
        decir.assert_called_once_with("Hola. Estilo: Banda.")

    def test_p6_escuchar_nombra_el_medio_con_las_palabras_de_la_alerta(self):
        panel = self._panel([_mensaje(
            "A", texto="Hola", destino="video", medio="aplauso.gif")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar") as decir:
            panel._escuchar()
        decir.assert_called_once_with(
            "Hola. muestra el medio aplauso.gif. Estilo: Clásico.")

    def test_escuchar_solo_el_texto_si_no_sale_en_el_video(self):
        panel = self._panel([_mensaje("A", texto="Hola", destino="chat")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana, "anunciar") as decir:
            panel._escuchar()
        decir.assert_called_once_with("Hola")

    def test_p2_probar_un_mensaje_solo_de_chat_no_toca_la_capa(self):
        panel = self._panel([_mensaje("A", texto="Hola", destino="chat")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana.probar_aviso,
                               "probar") as probar:
            panel._probar()
        probar.assert_called_once_with(None, None, al_chat="Hola")

    def test_p2_probar_arma_el_texto_con_el_estilo_elegido(self):
        panel = self._panel([_mensaje("A", texto="Hola", destino="video",
                                      estilo="tarjeta")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana.probar_aviso,
                               "probar") as probar:
            panel._probar()
        probar.assert_called_once_with(
            "Hola", estilos_aviso.buscar("tarjeta", []))

    def test_p4_probar_usa_el_predeterminado_del_tipo(self):
        estilos_aviso.guardar_por_tipo(
            paths.estilos_avisos(), {"mensaje": "banda"})
        panel = self._panel([
            _mensaje("A", texto="Hola", destino="video", estilo="")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana.probar_aviso,
                               "probar") as probar:
            panel._probar()
        probar.assert_called_once_with(
            "Hola", estilos_aviso.buscar("banda", []))

    def test_p4_escuchar_y_probar_siguen_al_diseno_del_chat(self):
        paths.config_ini().write_text(
            "[overlay]\ndiseno_chat = burbujas\n"
            "[sesion]\navisos_siguen_chat = true\n", encoding="utf-8")
        panel = self._panel([
            _mensaje("A", texto="Hola", destino="video", estilo="")])
        panel.lista.SetSelection(0)
        with mock.patch.object(
                mensajes_automaticos_ventana, "anunciar") as decir:
            panel._escuchar()
        decir.assert_called_once_with("Hola. Estilo: Tarjeta.")
        with mock.patch.object(mensajes_automaticos_ventana.probar_aviso,
                               "probar") as probar:
            panel._probar()
        probar.assert_called_once_with(
            "Hola", estilos_aviso.buscar("tarjeta", []))

    def test_p2_probar_lo_que_va_al_video_y_al_chat_dice_la_frase(self):
        panel = self._panel([_mensaje("A", texto="Hola", destino="ambos")])
        panel.lista.SetSelection(0)
        with mock.patch.object(mensajes_automaticos_ventana.probar_aviso,
                               "probar") as probar:
            panel._probar()
        probar.assert_called_once_with(
            "Hola", estilos_aviso.buscar("clasico", []), al_chat="Hola")

    def test_p2_probar_esta_en_el_menu_con_su_etiqueta(self):
        panel = self._panel([_mensaje("A", texto="Hola")])
        panel.lista.SetSelection(0)
        accion = next(accion for accion in panel._acciones
                      if accion.clave == "probar")
        self.assertEqual(accion.etiqueta, "Pro&bar")
        menu = panel.lista_acciones._construir_menu()
        try:
            self.assertIn(
                "Pro&bar",
                [item.GetItemLabel() for item in menu.GetMenuItems()])
        finally:
            menu.Destroy()

    def test_los_botones_de_la_pagina_son_los_cinco_pedidos(self):
        panel = self._panel([])
        botones = [hijo for hijo in panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertEqual(
            [boton.GetLabel() for boton in botones],
            ["A&gregar", "&Editar", "&Pausar o reanudar",
             "Más accio&nes", "E&liminar"])

    def test_los_botones_nunca_se_deshabilitan(self):
        panel = self._panel([])
        botones = [hijo for hijo in panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertTrue(botones)
        self.assertTrue(all(boton.IsEnabled() for boton in botones))

    def test_sin_seleccion_las_acciones_dicen_por_que(self):
        panel = self._panel([])
        with mock.patch("guyrapu.ui.lista_acciones.anunciar") as decir:
            panel.lista_acciones.ejecutar("editar")
        decir.assert_called_once_with(
            "No hay mensajes automáticos. Aquí aparecen los mensajes que se "
            "envían solos cada cierto tiempo, como tus redes. Pueden ir al "
            "chat, al vídeo o a los dos. Usa Agregar para crear uno.")

    def test_escape_cierra_el_cuadro(self):
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_ESCAPE
        cuadro = self._cuadro()
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._al_tecla(evento)
        cerrar.assert_called_once_with(wx.ID_CANCEL)

    def test_eliminar_pide_confirmacion_con_no_predeterminado(self):
        panel = self._panel([_mensaje("A"), _mensaje("B")])
        panel.lista.SetSelection(0)
        with mock.patch.object(
                panel_de_coleccion.confirmar, "preguntar",
                return_value=True) as preguntar, \
                mock.patch.object(panel_de_coleccion,
                                  "anunciar") as decir:
            panel.eliminar()
        pregunta = preguntar.call_args
        self.assertFalse(pregunta.kwargs["predeterminado_si"])
        self.assertEqual(self._nombres_en_disco(), ["B"])
        decir.assert_called_once_with("Mensaje eliminado")


class TestImportarExportar(BaseVentana):

    def _importar(self, ruta, reemplazar):
        panel = self._panel([_mensaje("A"), _mensaje("B")])
        with mock.patch.object(panel, "_pedir_ruta", return_value=ruta), \
                mock.patch.object(panel, "_preguntar_reemplazo",
                                  return_value=reemplazar), \
                mock.patch.object(panel_de_coleccion,
                                  "anunciar") as decir:
            panel.importar()
        return panel, decir

    def test_importar_con_reemplazo_reemplaza_en_el_lugar(self):
        ruta = self._paquete([_mensaje("A", texto="nuevoA"),
                              _mensaje("Nuevo")])
        panel, _ = self._importar(ruta, True)
        self.assertEqual([m["nombre"] for m in panel._elementos],
                         ["A", "B", "Nuevo"])
        self.assertEqual(panel._elementos[0]["texto"], "nuevoA")
        self.assertFalse(panel._elementos[0]["activo"])

    def test_importar_sin_reemplazo_agrega_con_nombre_de_copia(self):
        ruta = self._paquete([_mensaje("A"), _mensaje("Nuevo")])
        panel, decir = self._importar(ruta, False)
        self.assertEqual([m["nombre"] for m in panel._elementos],
                         ["A", "B", "A (copia)", "Nuevo"])
        decir.assert_called_once_with("Se importaron 2 mensajes.")

    def test_lo_importado_queda_pausado_y_sin_proximo(self):
        ruta = self._paquete([_mensaje("A"), _mensaje("Nuevo")])
        panel, _ = self._importar(ruta, False)
        importados = [m for m in panel._elementos
                      if m["nombre"] in ("A (copia)", "Nuevo")]
        self.assertEqual([m["activo"] for m in importados], [False, False])
        self.assertEqual([m["proximo"] for m in importados], [0.0, 0.0])

    def test_un_paquete_rechazado_se_informa_con_su_motivo(self):
        ruta = Path(self.tmp.name) / "estilos.zip"
        paquetes.exportar(ruta, "estilos", [{"nombre": "Oscuro"}])
        with self.assertRaises(paquetes.PaqueteRechazado) as error:
            paquetes.leer(ruta, "avisos")
        panel = self._panel([])
        with mock.patch.object(panel, "_pedir_ruta", return_value=ruta), \
                mock.patch.object(panel_de_coleccion.confirmar,
                                  "avisar") as avisar:
            panel.importar()
        avisar.assert_called_once_with(
            panel, str(error.exception), "Importar mensajes automáticos",
            "Aceptar", icono=panel_de_coleccion.confirmar.ICON_ERROR)

    def test_exportar_con_la_lista_vacia_no_abre_nada(self):
        panel = self._panel([])
        with mock.patch.object(panel, "_pedir_ruta") as pedir, \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.exportar()
        pedir.assert_not_called()
        decir.assert_called_once_with(
            "No hay mensajes automáticos para exportar.")

    def test_exportar_escribe_todos_los_mensajes(self):
        panel = self._panel([_mensaje("A"), _mensaje("B")])
        ruta = Path(self.tmp.name) / "salida.zip"
        with mock.patch.object(panel, "_pedir_ruta", return_value=ruta):
            panel.exportar()
        self.assertEqual([m["nombre"] for m in
                          paquetes.leer(ruta, "avisos").elementos],
                         ["A", "B"])

    def test_un_error_al_exportar_sale_en_un_cuadro(self):
        panel = self._panel([_mensaje("A")])
        with mock.patch.object(panel, "_pedir_ruta",
                               return_value="salida.zip"), \
                mock.patch.object(panel_de_coleccion.paquetes,
                                  "exportar", side_effect=OSError("disco lleno")), \
                mock.patch.object(panel_de_coleccion.confirmar,
                                  "avisar") as avisar:
            panel.exportar()
        avisar.assert_called_once()
        self.assertIn("disco lleno", avisar.call_args.args[1])


class TestCableado(BaseVentana):

    def test_alternar_guarda_marca_la_casilla_y_suena(self):
        frame = FrameDoble()
        with mock.patch.object(gui, "guardar_opcion") as guardar, \
                mock.patch.object(gui, "anunciar_con_sonido") as decir:
            comando_mensajes_automaticos.alternar(frame)
            self.assertTrue(frame._config["programados_activo"])
            guardar.assert_called_once_with(
                gui.RUTA_CONFIG, "programados", "activo", "true")
            frame.mi_programados_activo.Check.assert_called_once_with(True)
            decir.assert_called_once_with(
                "Mensajes automáticos activados",
                "mensajes_automaticos_activados")
            comando_mensajes_automaticos.alternar(frame)
        self.assertFalse(frame._config["programados_activo"])
        decir.assert_called_with(
            "Mensajes automáticos desactivados",
            "mensajes_automaticos_desactivados")

    def test_la_casilla_de_la_ventana_relee_el_valor(self):
        frame = FrameDoble()
        panel = self._panel([])
        panel._padre = frame
        with mock.patch.object(gui, "guardar_opcion"), \
                mock.patch.object(gui, "anunciar_con_sonido"):
            panel._al_alternar(None)
        self.assertTrue(panel.chk_programados.GetValue())
        with mock.patch.object(gui, "guardar_opcion"), \
                mock.patch.object(gui, "anunciar_con_sonido"):
            panel._al_alternar(None)
        self.assertFalse(panel.chk_programados.GetValue())


if __name__ == "__main__":
    unittest.main()
