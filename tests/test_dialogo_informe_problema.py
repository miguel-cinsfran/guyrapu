# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro de Informar de un problema, con la ventana real y el informe falso."""

import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from unittest import mock

from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible
from guyrapu.core.idioma import _
from guyrapu.ui import formulario

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

try:
    from guyrapu.ui import dialogo_informe_problema as modulo
    _HAY_DIALOGO = True
except ImportError:
    modulo = None  # type: ignore
    _HAY_DIALOGO = False

TEXTO = "INFORME CONOCIDO"


class CuadroGuardar:
    """Doble del cuadro de guardar: devuelve una ruta y finge el nativo."""

    def __init__(self, resultado=True, ruta=""):
        self.resultado = resultado
        self.ruta = ruta

    def __enter__(self):
        return self

    def __exit__(self, *_argumentos):
        return False

    def ShowModal(self):
        return modulo.wx.ID_OK if self.resultado else modulo.wx.ID_CANCEL

    def GetPath(self):
        return self.ruta


@unittest.skipUnless(_HAY_WX and _HAY_DIALOGO, "wxPython no está instalado")
class TestDialogoInformeProblema(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.base = Path(self.temporal.name)

    def _dialogo(self, informe=TEXTO):
        parche = mock.patch.object(
            modulo.informe_problema, "leer", return_value=informe)
        parche.start()
        self.addCleanup(parche.stop)
        dialogo = modulo.DialogoInformeProblema(None)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_nombres_orden_de_tab_y_foco_inicial(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.GetTitle(), "Informar de un problema")
        self.assertEqual(dialogo.campo_descripcion.GetName(),
                         "Descripción del problema")
        self.assertEqual(dialogo.campo_esperado.GetName(),
                         "Resultado esperado")
        self.assertEqual(dialogo.campo_informe.GetName(),
                         "Informe de Guyrapu")
        self.assertEqual(dialogo.btn_github.GetName(), "Abrir en GitHub")
        self.assertEqual(dialogo.btn_copiar.GetName(), "Copiar informe")
        self.assertEqual(dialogo.btn_guardar.GetName(), "Guardar en archivo…")
        self.assertEqual(dialogo.btn_cerrar.GetName(), "Cerrar")
        navegables = [
            hijo.GetName() for hijo in dialogo.panel.GetChildren()
            if isinstance(hijo, (wx.TextCtrl, wx.Button))]
        self.assertEqual(navegables, [
            "Descripción del problema", "Resultado esperado",
            "Informe de Guyrapu", "Abrir en GitHub", "Copiar informe",
            "Guardar en archivo…", "Cerrar"])
        self.assertEqual(dialogo.campo_descripcion.GetValue(), "")
        self.assertEqual(dialogo.campo_esperado.GetValue(), "")
        for campo in (dialogo.campo_descripcion, dialogo.campo_esperado,
                      dialogo.campo_informe):
            self.assertTrue(campo.GetWindowStyle() & wx.TE_MULTILINE)
            self.assertFalse(campo.GetWindowStyle() & wx.TE_PROCESS_TAB)
        dialogo.Show()
        try:
            self.assertIs(wx.Window.FindFocus(), dialogo.campo_descripcion)
        finally:
            dialogo.Hide()

    def test_p4_acciones_a_la_izquierda_y_cerrar_a_la_derecha(self):
        dialogo = self._dialogo()
        dialogo.Show()
        try:
            wx.Yield()
            dialogo.Layout()
            panel = dialogo.panel
            acciones = (dialogo.btn_github, dialogo.btn_copiar,
                        dialogo.btn_guardar)
            self.assertEqual(rect_visible(acciones[0]).x,
                             formulario.MARGEN)
            for boton in acciones:
                self.assertEqual(
                    boton.GetSize().width,
                    max(formulario.ANCHO_MINIMO_BOTON,
                        boton.GetBestSize().GetWidth()))
            for anterior, siguiente in zip(acciones, acciones[1:]):
                self.assertEqual(
                    siguiente.GetPosition().x
                    - (anterior.GetPosition().x
                       + anterior.GetSize().width),
                    formulario.ENTRE_BOTONES)
            cerrar = rect_visible(dialogo.btn_cerrar)
            self.assertEqual(
                cerrar.x + cerrar.width,
                panel.GetClientSize().width - formulario.MARGEN)
            ultimo = acciones[-1]
            self.assertGreaterEqual(
                cerrar.x, ultimo.GetPosition().x + ultimo.GetSize().width)
            self.assertEqual(
                len({b.GetPosition().y for b in
                     acciones + (dialogo.btn_cerrar,)}), 1)
        finally:
            dialogo.Hide()

    def test_el_informe_se_ve_en_el_campo_de_solo_lectura(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.campo_informe.GetValue(), TEXTO)
        self.assertTrue(
            dialogo.campo_informe.GetWindowStyle() & wx.TE_READONLY)

    def test_cada_campo_tiene_su_rotulo_justo_antes(self):
        dialogo = self._dialogo()
        pares = (
            (dialogo.campo_descripcion, _("&Descripción del problema:")),
            (dialogo.campo_esperado, _("Resultado &esperado:")),
            (dialogo.campo_informe, _("&Informe de Guyrapu:")),
        )
        hijos = list(dialogo.panel.GetChildren())
        for campo, rotulo in pares:
            with self.subTest(campo=rotulo):
                posicion = hijos.index(campo)
                self.assertGreater(posicion, 0)
                anterior = hijos[posicion - 1]
                self.assertIsInstance(anterior, wx.StaticText)
                self.assertEqual(anterior.GetLabel(), rotulo)

    def test_copiar_lleva_lo_escrito_y_el_informe_y_lo_anuncia(self):
        dialogo = self._dialogo()
        dialogo.campo_descripcion.SetValue("No abre el chat")
        dialogo.campo_esperado.SetValue("Que abra")
        with mock.patch.object(modulo, "_copiar") as copiar, \
                mock.patch.object(modulo, "anunciar_con_sonido") as anunciar:
            dialogo._on_copiar(None)
        copiar.assert_called_once_with(
            "Descripción del problema:\nNo abre el chat\n\n"
            "Resultado esperado:\nQue abra\n\n" + TEXTO)
        anunciar.assert_called_once_with("Informe copiado.", "copiar")

    def test_abrir_en_github_lleva_los_campos_y_el_informe(self):
        dialogo = self._dialogo()
        dialogo.campo_descripcion.SetValue("No abre el chat")
        dialogo.campo_esperado.SetValue("Que abra")
        with mock.patch.object(modulo.webbrowser, "open") as abrir, \
                mock.patch.object(modulo, "_copiar") as copiar, \
                mock.patch.object(modulo, "anunciar_con_sonido") as anunciar:
            dialogo._on_github(None)
        datos = parse_qs(urlparse(abrir.call_args.args[0]).query)
        self.assertEqual(datos["que-paso"], ["No abre el chat"])
        self.assertEqual(datos["que-esperabas"], ["Que abra"])
        self.assertEqual(datos["informe"], [TEXTO])
        copiar.assert_not_called()
        anunciar.assert_called_once_with(
            "Formulario abierto en el navegador.", "listo")

    def test_abrir_en_github_sin_el_informe_lo_copia_y_avisa(self):
        grande = "x" * 9000
        dialogo = self._dialogo(grande)
        with mock.patch.object(modulo.webbrowser, "open") as abrir, \
                mock.patch.object(modulo, "_copiar") as copiar, \
                mock.patch.object(modulo, "anunciar_con_sonido") as anunciar:
            dialogo._on_github(None)
        self.assertNotIn("informe",
                         parse_qs(urlparse(abrir.call_args.args[0]).query))
        copiar.assert_called_once_with(grande)
        anunciar.assert_called_once_with(
            "El informe no entra en el enlace: está en el portapapeles. "
            "Pégalo en el campo Informe de Guyrapu del formulario.", "listo")

    def test_si_el_informe_no_se_arma_lo_dice_y_los_botones_siguen(self):
        parche = mock.patch.object(
            modulo.informe_problema, "leer", side_effect=OSError("sin registro"))
        parche.start()
        self.addCleanup(parche.stop)
        dialogo = modulo.DialogoInformeProblema(None)
        self.addCleanup(destruir, dialogo)
        self.assertIn("sin registro", dialogo.campo_informe.GetValue())
        self.assertNotIn("\n", dialogo.campo_informe.GetValue())
        with mock.patch.object(modulo, "_copiar") as copiar, \
                mock.patch.object(modulo, "anunciar_con_sonido"):
            dialogo.campo_descripcion.SetValue("No abre")
            dialogo._on_copiar(None)
        copiar.assert_called_once()

    def test_guardar_escribe_lo_escrito_y_el_informe_y_anuncia(self):
        dialogo = self._dialogo()
        dialogo.campo_descripcion.SetValue("No abre el chat")
        dialogo.campo_esperado.SetValue("Que abra")
        ruta = self.base / "informe.txt"
        with mock.patch.object(
                modulo.wx, "FileDialog",
                return_value=CuadroGuardar(ruta=str(ruta))) as cuadro, \
                mock.patch.object(dialogo.btn_guardar, "SetFocus") as foco, \
                mock.patch.object(modulo, "anunciar") as anunciar, \
                mock.patch.object(modulo, "reproducir") as reproducir:
            dialogo._on_guardar(None)
        self.assertEqual(ruta.read_text(encoding="utf-8"),
                         "Descripción del problema:\nNo abre el chat\n\n"
                         "Resultado esperado:\nQue abra\n\n" + TEXTO)
        opciones = cuadro.call_args.kwargs
        self.assertEqual(opciones["wildcard"],
                         "Archivos de texto (*.txt)|*.txt")
        self.assertEqual(opciones["style"],
                         wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        self.assertRegex(opciones["defaultFile"],
                         r"^informe-guyrapu \d{4}-\d{2}-\d{2} "
                         r"\d{2}-\d{2}\.txt$")
        reproducir.assert_called_once_with("listo")
        anunciar.assert_called_once_with("Informe guardado en informe.txt.")
        foco.assert_called_once_with()

    def test_guardar_si_falla_avisa_y_devuelve_el_foco(self):
        dialogo = self._dialogo()
        ruta = self.base / "sin-carpeta" / "informe.txt"
        with mock.patch.object(
                modulo.wx, "FileDialog",
                return_value=CuadroGuardar(ruta=str(ruta))), \
                mock.patch.object(dialogo.btn_guardar, "SetFocus") as foco, \
                mock.patch.object(modulo, "anunciar") as anunciar, \
                mock.patch.object(modulo, "reproducir") as reproducir:
            dialogo._on_guardar(None)
        reproducir.assert_called_once_with("ia_error")
        anunciar.assert_called_once_with("No se pudo guardar el informe.")
        foco.assert_called_once_with()

    def test_escape_y_cerrar_cierran_el_cuadro(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.GetEscapeId(), wx.ID_CANCEL)
        self.assertEqual(dialogo.btn_cerrar.GetId(), wx.ID_CANCEL)

    def test_al_cerrar_devuelve_el_foco_anterior(self):
        padre = mock.Mock()
        anterior = mock.Mock()
        with mock.patch.object(modulo, "_ventana_con_foco",
                               return_value=anterior), \
                mock.patch.object(modulo, "DialogoInformeProblema") as clase:
            modulo.abrir(padre)
        clase.return_value.ShowModal.assert_called_once_with()
        clase.return_value.Destroy.assert_called_once_with()
        anterior.SetFocus.assert_called_once_with()
        padre.SetFocus.assert_not_called()


if __name__ == "__main__":
    unittest.main()
