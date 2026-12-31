# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro Fondo de la cámara y su apertura desde la pestaña Escena.

Abre ventanas: se corre en la PC de pruebas, no en la del dueño.
"""

import unittest
from unittest import mock

import wx

from guyrapu.core import idioma
from guyrapu.obs import fondo_opciones
from guyrapu.obs.fondo_camara import Estado
from guyrapu.ui import escena_fondo, escena_fondo_dialogo
from guyrapu.ui import espera_sonora, ventana_espera
from guyrapu.ui.ventana_espera import VentanaEspera
from tests.letras_acceso import letras_repetidas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

TODO = ("background_removal", "chroma_key_filter",
        "nv_greenscreen_filter", "nv_background_blur_filter")


def _dialogo(estado=None, tipos=TODO, instalado=True):
    return escena_fondo_dialogo.FondoCamaraDialog(
        None, "Cámara", estado or Estado(), "Se te ve en la mitad.", tipos,
        instalado)


class TestFondoCamaraDialog(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _abrir(self, **datos):
        dialogo = _dialogo(**datos)
        self.addCleanup(destruir, dialogo)
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        wx.Yield()
        return dialogo

    def test_titulo_con_la_camara(self):
        dialogo = self._abrir()
        self.assertEqual(dialogo.GetTitle(), "Fondo de la cámara: Cámara")

    def test_abre_en_sin_cambios_con_el_foco_en_el_fondo(self):
        dialogo = self._abrir()
        self.assertEqual(dialogo.cho_fondo.GetStringSelection(), "Sin cambios")
        self.assertIs(wx.Window.FindFocus(), dialogo.cho_fondo)

    def test_muestra_la_comprobacion_recibida(self):
        dialogo = self._abrir()
        self.assertEqual(dialogo.txt_comprobacion.GetValue(),
                         "Se te ve en la mitad.")

    def test_nombres_accesibles_exactos(self):
        dialogo = self._abrir()
        esperados = (
            (dialogo.cho_fondo, "Fondo"),
            (dialogo.des_desenfoque, "Desenfoque"),
            (dialogo.lst_galeria, "Galería"),
            (dialogo.txt_archivo, "Archivo"),
            (dialogo.btn_examinar, "Examinar…"),
            (dialogo.cho_forma, "Forma de eliminar el fondo"),
            (dialogo.btn_instalar, "Instalar complemento de IA…"),
            (dialogo.txt_comprobacion, "Comprobación"),
            (dialogo.btn_aceptar, "Aceptar"),
            (dialogo.btn_cancelar, "Cancelar"),
        )
        for control, nombre in esperados:
            self.assertEqual(control.GetName(), nombre)

    def test_la_ventana_no_repite_letras_de_acceso(self):
        dialogo = self._abrir()
        self.assertEqual(letras_repetidas(dialogo), {})

    def test_con_sin_cambios_solo_se_ven_el_fondo_y_la_comprobacion(self):
        dialogo = self._abrir()
        self.assertFalse(dialogo.des_desenfoque.IsShown())
        self.assertFalse(dialogo.lst_galeria.IsShown())
        self.assertFalse(dialogo.txt_archivo.IsShown())
        self.assertFalse(dialogo.cho_forma.IsShown())
        self.assertTrue(dialogo.txt_comprobacion.IsShown())

    def test_desenfocar_muestra_el_desenfoque_y_la_forma(self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Desenfocar el fondo")
        self.assertTrue(dialogo.des_desenfoque.IsShown())
        self.assertFalse(dialogo.lst_galeria.IsShown())
        self.assertTrue(dialogo.cho_forma.IsShown())
        self.assertNotIn("Tela verde", dialogo.cho_forma.GetStrings())

    def test_imagen_muestra_galeria_archivo_y_forma(self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Imagen")
        self.assertTrue(dialogo.lst_galeria.IsShown())
        self.assertTrue(dialogo.txt_archivo.IsShown())
        self.assertTrue(dialogo.cho_forma.IsShown())
        self.assertFalse(dialogo.des_desenfoque.IsShown())
        self.assertIn("Tela verde", dialogo.cho_forma.GetStrings())

    def test_video_llena_la_galeria_con_los_videos(self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Vídeo")
        self.assertEqual(len(dialogo.lst_galeria.GetStrings()), 2)

    def test_sin_complemento_ofrece_instalar(self):
        dialogo = self._abrir(instalado=False)
        self.assertTrue(dialogo.btn_instalar.IsShown())

    def test_con_complemento_no_ofrece_instalar(self):
        dialogo = self._abrir(instalado=True)
        self.assertFalse(dialogo.btn_instalar.IsShown())

    def test_sin_ninguna_forma_la_lista_dice_que_falta(self):
        dialogo = self._abrir(tipos=())
        self._elegir_modo(dialogo, "Eliminar el fondo")
        self.assertTrue(dialogo.cho_forma.IsShown())
        self.assertEqual(len(dialogo.cho_forma.GetStrings()), 3)
        for texto in dialogo.cho_forma.GetStrings():
            self.assertIn("este OBS no la tiene", texto)

    def test_el_archivo_es_multilinea_sin_dontwrap_y_sin_barras(self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Imagen")
        estilo = dialogo.txt_archivo.GetWindowStyleFlag()
        self.assertFalse(estilo & wx.TE_DONTWRAP)
        self.assertTrue(estilo & wx.TE_MULTILINE)
        self.assertTrue(estilo & wx.TE_NO_VSCROLL)
        self.assertEqual(
            rect_visible(dialogo.txt_archivo).height,
            dialogo.txt_archivo.FromDIP(36))

    def test_p1_el_archivo_y_la_comprobacion_miden_de_uno_a_dos_renglones(
            self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Imagen")
        archivo = dialogo.txt_archivo
        comprobacion = dialogo.txt_comprobacion
        self.assertEqual(rect_visible(comprobacion).height,
                         comprobacion.FromDIP(36))
        comprobacion.SetValue(
            "\n".join(f"Línea {n}" for n in range(10)))
        wx.Yield()
        self.assertEqual(
            rect_visible(comprobacion).height,
            2 * comprobacion.GetCharHeight() + comprobacion.FromDIP(4)
            + 2 * comprobacion.FromDIP(7))
        comprobacion.SetValue("Corto.")
        wx.Yield()
        self.assertEqual(rect_visible(comprobacion).height,
                         comprobacion.FromDIP(36))
        archivo.SetValue(
            "C:/una/ruta/muy/larga/que/se/parte\nsegunda línea")
        wx.Yield()
        self.assertEqual(
            rect_visible(archivo).height,
            2 * archivo.GetCharHeight() + archivo.FromDIP(4)
            + 2 * archivo.FromDIP(7))

    def test_aceptar_imagen_sin_archivo_dice_que_falta_y_no_cierra(self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Imagen")
        dialogo.EndModal = mock.Mock()
        with mock.patch.object(escena_fondo_dialogo, "anunciar") as anunciar:
            dialogo._al_aceptar(None)
        dialogo.EndModal.assert_not_called()
        anunciar.assert_called_once()
        self.assertIs(wx.Window.FindFocus(), dialogo.lst_galeria)

    def test_aceptar_una_forma_no_disponible_no_aplica(self):
        dialogo = self._abrir(tipos=("chroma_key_filter",))
        self._elegir_modo(dialogo, "Eliminar el fondo")
        dialogo.cho_forma.SetSelection(0)
        dialogo.EndModal = mock.Mock()
        with mock.patch.object(escena_fondo_dialogo, "anunciar"):
            dialogo._al_aceptar(None)
        dialogo.EndModal.assert_not_called()

    def test_aceptar_devuelve_lo_elegido(self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Desenfocar el fondo")
        dialogo.des_desenfoque.SetValue(40)
        dialogo.EndModal = mock.Mock()
        dialogo._al_aceptar(None)
        dialogo.EndModal.assert_called_once_with(wx.ID_OK)
        self.assertEqual(dialogo.eleccion_elegida(),
                         fondo_opciones.Eleccion(
                             modo="desenfocar", forma="ia", intensidad=40.0))

    def test_sin_archivo_la_galeria_no_deja_una_fila_elegida(self):
        dialogo = self._abrir(estado=Estado(modo="imagen"))
        self.assertEqual(dialogo.txt_archivo.GetValue(), "")
        self.assertEqual(dialogo.lst_galeria.GetSelection(), wx.NOT_FOUND)

    def test_elegir_una_fila_llena_el_archivo_con_su_ruta(self):
        dialogo = self._abrir()
        self._elegir_modo(dialogo, "Imagen")
        dialogo.lst_galeria.SetSelection(1)
        dialogo.lst_galeria.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_LISTBOX.typeId,
                            dialogo.lst_galeria.GetId()))
        fila = fondo_opciones.filas_galeria("imagen")[1]
        self.assertEqual(
            dialogo.txt_archivo.GetValue(),
            str(fondo_opciones.ruta_de_fila("imagen", fila[0])))

    def test_abrir_con_imagen_de_la_galeria_deja_fila_y_archivo(self):
        fila = fondo_opciones.filas_galeria("imagen")[1]
        ruta = str(fondo_opciones.ruta_de_fila("imagen", fila[0]))
        dialogo = self._abrir(estado=Estado(
            modo="imagen", forma="ia", archivo=ruta))
        self.assertEqual(dialogo.txt_archivo.GetValue(), ruta)
        self.assertEqual(dialogo.lst_galeria.GetSelection(), 1)
        self.assertEqual(dialogo.lst_galeria.GetStringSelection(), fila[1])

    def test_una_forma_sin_complemento_dice_ia_falta_el_complemento(self):
        dialogo = self._abrir(instalado=False, tipos=())
        self._elegir_modo(dialogo, "Eliminar el fondo")
        self.assertEqual(dialogo.cho_forma.GetStringSelection(),
                         "IA, falta el complemento")

    @staticmethod
    def _elegir_modo(dialogo, texto):
        indice = dialogo.cho_fondo.FindString(texto)
        dialogo.cho_fondo.SetSelection(indice)
        dialogo.cho_fondo.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHOICE.typeId, dialogo.cho_fondo.GetId()))


class _Operaciones:
    cerrando = False
    en_vuelo = False

    def puede_correr(self):
        return True

    def en_hilo(self, funcion, al_terminar=None):
        resultado = funcion()
        if al_terminar is not None:
            al_terminar(resultado)


class _Gestor:

    def _pedir(self, tipo, datos=None, parada=None):
        return {"responseData": {"sourceFilterKinds": list(TODO)}}


class _Lista:
    def __init__(self):
        self.foco = 0

    def SetFocus(self):
        self.foco += 1


class _Pagina:

    def __init__(self):
        self._gestor = _Gestor()
        self._operaciones = _Operaciones()
        self.lst_fuentes = _Lista()


class _Fila:
    nombre = "Cámara"
    tipo = "cámara"


class TestEscenaFondo(unittest.TestCase):

    def test_aceptar_aplica_lo_elegido_y_anuncia_la_frase(self):
        pagina = _Pagina()
        elegido = fondo_opciones.Eleccion(
            modo="imagen", archivo="C:/fondos/noche.png", forma="ia",
            intensidad=30.0)
        with mock.patch.object(escena_fondo.fondo_camara, "estado",
                               return_value=Estado()), \
                mock.patch.object(escena_fondo.fondo_camara,
                                  "medir_con_espera",
                                  return_value=(Estado(modo="imagen"),
                                                "Se te ve.")), \
                mock.patch.object(escena_fondo.fondo_camara, "aplicar") as \
                aplicar, \
                mock.patch.object(escena_fondo_dialogo, "pedir_fondo",
                                  return_value=elegido), \
                mock.patch.object(escena_fondo, "anunciar") as anunciar:
            escena_fondo.abrir(pagina, _Fila())
        aplicar.assert_called_once()
        argumentos = aplicar.call_args.args
        self.assertEqual(argumentos[1], "Cámara")
        self.assertEqual(argumentos[2], "imagen")
        self.assertEqual(argumentos[3], "C:/fondos/noche.png")
        self.assertEqual(argumentos[4], "ia")
        self.assertEqual(argumentos[5], 30.0)
        self.assertEqual(anunciar.call_args.args[0],
                         "Fondo de Cámara: Imagen de fondo: noche.png. "
                         "Se te ve.")

    def test_aceptar_mide_esperando_a_que_obs_dibuje(self):
        pagina = _Pagina()
        elegido = fondo_opciones.Eleccion(modo="quitar", forma="ia")
        with mock.patch.object(escena_fondo.fondo_camara, "estado",
                               return_value=Estado()), \
                mock.patch.object(escena_fondo.fondo_camara, "aplicar"), \
                mock.patch.object(escena_fondo.fondo_camara,
                                  "medir_con_espera",
                                  return_value=(Estado(modo="quitar"),
                                                "Se te ve.")) as medir, \
                mock.patch.object(escena_fondo_dialogo, "pedir_fondo",
                                  return_value=elegido), \
                mock.patch.object(escena_fondo, "anunciar"):
            escena_fondo.abrir(pagina, _Fila())
        medir.assert_called_once()
        self.assertEqual(medir.call_args.args[1], "Cámara")
        self.assertEqual(medir.call_args.args[2], "quitar")

    def test_cancelar_no_aplica_nada_y_devuelve_el_foco(self):
        pagina = _Pagina()
        with mock.patch.object(escena_fondo.fondo_camara, "estado",
                               return_value=Estado()), \
                mock.patch.object(escena_fondo.fondo_camara, "medir",
                                  return_value=(None, "Se te ve.")), \
                mock.patch.object(escena_fondo.fondo_camara, "aplicar") as \
                aplicar, \
                mock.patch.object(escena_fondo_dialogo, "pedir_fondo",
                                  return_value=None):
            escena_fondo.abrir(pagina, _Fila())
        aplicar.assert_not_called()
        self.assertGreaterEqual(pagina.lst_fuentes.foco, 1)


class TestInstalarComplemento(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def test_p4_instalar_con_fallo_inesperado_conserva_su_mensaje_y_cierra(
            self):
        nombres = []
        original = VentanaEspera.correr

        def correr(ventana, trabajo, nombre):
            nombres.append(nombre)
            return original(ventana, trabajo, nombre)

        with mock.patch.object(
                escena_fondo.complemento_fondo, "instalar",
                mock.Mock(side_effect=RuntimeError("falla inesperada"))), \
                mock.patch.object(VentanaEspera, "correr", correr), \
                mock.patch.object(ventana_espera, "anunciar") as anunciar, \
                mock.patch.object(
                    espera_sonora.sound_player, "reproducir") as sonar:
            resultado = escena_fondo._instalar(None)
        self.assertFalse(resultado)
        self.assertEqual(nombres, ["InstalarComplemento"])
        self.assertEqual(anunciar.call_args_list,
                         [mock.call("No se pudo instalar el complemento.")])
        self.assertIn(mock.call("error"), sonar.call_args_list)


if __name__ == "__main__":
    unittest.main()
