# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las claves escritas en Preferencias se guardan con el botón general.

Abre ventanas. Las rutas se redirigen a una carpeta temporal y el almacén
de claves de IA se reemplaza por uno en memoria.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.ai import opciones_ia
from guyrapu.ai import proveedores
from guyrapu.core import config
from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.ui import gui_preferencias
from guyrapu.ui import preferencias_api
from guyrapu.ui import preferencias_claves
from guyrapu.ui import preferencias_ia
from guyrapu.ui import preferencias_ia_clave
from guyrapu.ui import sesion_youtube
from guyrapu.voice import motores
from guyrapu.youtube import credenciales
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, armar_preferencias, destruir

CLAVE_GEMINI = "AIza" + "a" * 35
CLAVE_OPENAI = "sk-" + "a" * 36
FALLO_GUARDADO = (
    "Las preferencias se aplicaron, pero no se pudieron guardar en el "
    "disco. Se perderán al cerrar la aplicación.")
CATALOGO_VACIO = {
    "version": catalogo.VERSION,
    "fecha": None,
    "proveedores": {},
}


class BasePreferenciasClaves(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self.almacen = {}
        for nombre, efecto in (
                ("leer", self._leer),
                ("guardar", self._guardar),
                ("borrar", self._borrar)):
            parche_clave = mock.patch.object(
                preferencias_ia_clave.claves, nombre, side_effect=efecto)
            parche_clave.start()
            self.addCleanup(parche_clave.stop)

    def _leer(self, proveedor):
        return self.almacen.get(proveedor)

    def _guardar(self, proveedor, clave):
        self.almacen[proveedor] = clave

    def _borrar(self, proveedor):
        return self.almacen.pop(proveedor, None) is not None

    def _dialogo(self, *titulos):
        with mock.patch.object(
                preferencias_ia.catalogo, "cargar",
                return_value=CATALOGO_VACIO), \
                mock.patch.object(
                    motores, "listar_voces",
                    return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, *titulos)
        self.addCleanup(destruir, dialogo)
        return dialogo

    @contextlib.contextmanager
    def _al_guardar(self, dialogo):
        with mock.patch.object(dialogo, "EndModal") as fin, \
                mock.patch.object(
                    gui_preferencias._snd, "reproducir") as sonar:
            dialogo._on_guardar(None)
            yield fin, sonar

    @staticmethod
    def _indice(dialogo, titulo):
        for indice in range(dialogo.nb.GetPageCount()):
            if dialogo.nb.GetPageText(indice) == titulo:
                return indice
        raise AssertionError(titulo)

    @staticmethod
    def _disparar(boton):
        boton.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))

    def _guardadas(self):
        return credenciales.leer_archivo(paths.credenciales())


class TestIniciarSesionGuardaClaves(BasePreferenciasClaves):

    def _pagina(self):
        credenciales.guardar_campo("oauth_client_id", "ID-VIEJO")
        credenciales.guardar_campo("oauth_client_secret", "SECRETO-VIEJO")
        return self._dialogo("YouTube").pagina_api

    @contextlib.contextmanager
    def _flujo(self, iniciar):
        hilo = mock.Mock()
        hilo.start.side_effect = lambda: None

        def crear_hilo(target, nombre):
            hilo.start.side_effect = target
            return hilo

        with mock.patch.object(
                preferencias_api.youtube_api, "google_disponible",
                return_value=True), \
                mock.patch.object(
                    sesion_youtube.youtube_api, "iniciar_sesion",
                    side_effect=iniciar), \
                mock.patch.object(
                    sesion_youtube.diagnostico, "crear_hilo",
                    side_effect=crear_hilo), \
                mock.patch.object(
                    sesion_youtube.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)), \
                mock.patch.object(sesion_youtube, "anunciar"), \
                mock.patch.object(sesion_youtube, "avisar"), \
                mock.patch.object(sesion_youtube._snd, "reproducir"):
            yield

    def test_p3_login_usa_el_identificador_nuevo_y_guarda_solo_lo_distinto(
            self):
        pagina = self._pagina()
        pagina.txt_cid.SetValue("ID-NUEVO")
        llamados = []

        def iniciar(cid, secret):
            llamados.append((cid, secret))
            return '{"refresh_token": "x"}'

        with self._flujo(iniciar), \
                mock.patch.object(
                    credenciales, "guardar_campo",
                    wraps=credenciales.guardar_campo) as guardar_campo, \
                mock.patch.object(preferencias_api, "avisar") as avisar:
            self._disparar(pagina.btn_api_login)
        self.assertEqual(llamados, [("ID-NUEVO", "SECRETO-VIEJO")])
        campos = [llamada.args for llamada in guardar_campo.call_args_list
                  if llamada.args[0] != "token"]
        self.assertEqual(campos, [("oauth_client_id", "ID-NUEVO")])
        avisar.assert_not_called()
        self.assertEqual(self._guardadas()["oauth_client_id"], "ID-NUEVO")

    def test_p3_si_no_se_pueden_guardar_no_inicia_y_avisa(self):
        pagina = self._pagina()
        pagina.txt_cid.SetValue("ID-NUEVO")
        with self._flujo(mock.Mock()), \
                mock.patch.object(
                    credenciales, "guardar_campo", return_value=False), \
                mock.patch.object(
                    sesion_youtube.youtube_api, "iniciar_sesion") as iniciar, \
                mock.patch.object(preferencias_api, "avisar") as avisar, \
                mock.patch.object(pagina.btn_api_login, "SetFocus") as foco:
            self._disparar(pagina.btn_api_login)
        iniciar.assert_not_called()
        self.assertFalse(pagina._sesion.en_curso)
        avisar.assert_called_once_with(
            "No se pudieron guardar las claves.", "error", error=True)
        foco.assert_called_once_with()

    def test_p3_con_motivo_no_escribe_nada(self):
        pagina = self._pagina()
        pagina.txt_cid.SetValue("ID-NUEVO")
        with mock.patch.object(
                preferencias_api.youtube_api, "google_disponible",
                return_value=False), \
                mock.patch.object(
                    credenciales, "guardar_campo") as guardar_campo, \
                mock.patch.object(sesion_youtube, "anunciar") as anunciar:
            self._disparar(pagina.btn_api_login)
        guardar_campo.assert_not_called()
        anunciar.assert_called_once_with("Faltan las bibliotecas de Google.")


class TestGuardarGeneralClaves(BasePreferenciasClaves):

    def test_p1_clave_de_youtube_escrita_o_cambiada_queda_guardada(self):
        dialogo = self._dialogo("YouTube")
        pagina = dialogo.pagina_api
        pagina.txt_api.SetValue("  AIzaPRIMERA  ")
        pagina.txt_cid.SetValue("ID-PRIMERO")
        pagina.txt_secret.SetValue("SECRETO-PRIMERO")
        with self._al_guardar(dialogo):
            pass
        guardadas = self._guardadas()
        self.assertEqual(guardadas["api_key"], "AIzaPRIMERA")
        self.assertEqual(guardadas["oauth_client_id"], "ID-PRIMERO")
        self.assertEqual(guardadas["oauth_client_secret"], "SECRETO-PRIMERO")

        otro = self._dialogo("YouTube")
        otro.pagina_api.txt_api.SetValue("AIzaCAMBIADA")
        with self._al_guardar(otro):
            pass
        self.assertEqual(self._guardadas()["api_key"], "AIzaCAMBIADA")

    def test_p2_campo_vaciado_queda_vacio_y_el_no_tocado_no_se_escribe(self):
        credenciales.guardar_campo("api_key", "AIzaVIEJA")
        credenciales.guardar_campo("oauth_client_id", "ID-VIEJO")
        credenciales.guardar_campo("oauth_client_secret", "SECRETO-VIEJO")
        dialogo = self._dialogo("YouTube")
        dialogo.pagina_api.txt_api.SetValue("   ")
        with mock.patch.object(
                credenciales, "guardar_campo",
                wraps=credenciales.guardar_campo) as guardar_campo:
            with self._al_guardar(dialogo):
                pass
        guardar_campo.assert_called_once_with("api_key", "")
        guardadas = self._guardadas()
        self.assertEqual(guardadas["api_key"], "")
        self.assertEqual(guardadas["oauth_client_id"], "ID-VIEJO")
        self.assertEqual(guardadas["oauth_client_secret"], "SECRETO-VIEJO")

    def test_p3_clave_de_ia_valida_se_guarda_para_el_proveedor_elegido(self):
        dialogo = self._dialogo("Inteligencia artificial")
        pagina = dialogo.pagina_ia
        indice = [p.id for p in proveedores.PROVEEDORES].index("openai")
        pagina.cho_ia_proveedor.SetSelection(indice)
        pagina._on_ia_proveedor(None)
        pagina.ia_clave.txt_clave.SetValue(CLAVE_OPENAI)
        with self._al_guardar(dialogo) as (fin, _sonar):
            pass
        self.assertEqual(self.almacen, {"openai": CLAVE_OPENAI})
        fin.assert_called_once_with(wx.ID_OK)

    def test_p4_clave_de_ia_con_formato_invalido_no_guarda_ni_cierra(self):
        dialogo = self._dialogo("YouTube", "Inteligencia artificial")
        dialogo.nb.SetSelection(self._indice(dialogo, "YouTube"))
        dialogo.pagina_api.txt_api.SetValue("AIzaNO-GUARDAR")
        pagina = dialogo.pagina_ia
        seccion = pagina.ia_clave
        clave = "AIza" + "a" * 10 + " b" + "a" * 20
        seccion.txt_clave.SetValue(clave)
        with mock.patch.object(
                gui_preferencias.cfg, "guardar_opciones") as guardar_opciones, \
                mock.patch.object(
                    preferencias_ia_clave, "avisar") as avisar, \
                mock.patch.object(
                    seccion.txt_clave, "SetFocus") as foco:
            with self._al_guardar(dialogo) as (fin, sonar):
                pass
        guardar_opciones.assert_not_called()
        fin.assert_not_called()
        avisar.assert_called_once_with(
            opciones_ia.TEXTO_CLAVE_CARACTERES, "ia_error", error=True)
        self.assertEqual(sonar.call_count, 0)
        foco.assert_called()
        self.assertEqual(self.almacen, {})
        self.assertFalse(paths.credenciales().exists())
        self.assertEqual(
            dialogo.nb.GetSelection(),
            self._indice(dialogo, "Inteligencia artificial"))

    def test_p4_clave_de_ia_con_aviso_corregir_no_guarda_ni_cierra(self):
        dialogo = self._dialogo("YouTube", "Inteligencia artificial")
        dialogo.nb.SetSelection(self._indice(dialogo, "YouTube"))
        dialogo.pagina_api.txt_api.SetValue("AIzaNO-GUARDAR")
        seccion = dialogo.pagina_ia.ia_clave
        seccion.txt_clave.SetValue(CLAVE_OPENAI)
        with mock.patch.object(
                preferencias_ia_clave.confirmar, "preguntar",
                return_value=False) as preguntar, \
                mock.patch.object(
                    gui_preferencias.cfg, "guardar_opciones") as guardar_opciones, \
                mock.patch.object(
                    seccion.txt_clave, "SetFocus") as foco:
            with self._al_guardar(dialogo) as (fin, sonar):
                pass
        preguntar.assert_called_once()
        guardar_opciones.assert_not_called()
        fin.assert_not_called()
        sonar.assert_called_once_with("ia_error")
        foco.assert_called()
        self.assertEqual(self.almacen, {})
        self.assertFalse(paths.credenciales().exists())
        self.assertEqual(
            dialogo.nb.GetSelection(),
            self._indice(dialogo, "Inteligencia artificial"))

    def test_p5_fallo_de_youtube_suena_error_y_avisa_que_no_se_guardo(self):
        dialogo = self._dialogo("YouTube")
        dialogo.pagina_api.txt_api.SetValue("AIzaNUEVA")
        with mock.patch.object(
                credenciales, "guardar_campo", return_value=False), \
                mock.patch.object(
                    gui_preferencias.cfg, "guardar_opciones",
                    return_value=True):
            with self._al_guardar(dialogo) as (_fin, sonar):
                pass
        sonar.assert_called_once_with("error")
        self.assertEqual(dialogo.avisos, [_(FALLO_GUARDADO)])

    def test_p6_cancelar_no_guarda_nada_de_lo_escrito(self):
        dialogo = self._dialogo("YouTube", "Inteligencia artificial")
        dialogo.pagina_api.txt_api.SetValue("AIzaNO")
        dialogo.pagina_ia.ia_clave.txt_clave.SetValue(CLAVE_GEMINI)
        panel = dialogo.btn_buscar.GetParent()
        cancelar = next(
            hijo for hijo in panel.GetChildren()
            if hijo.GetName() == "CancelarPreferencias")
        self.assertEqual(cancelar.GetId(), wx.ID_CANCEL)
        self._disparar(cancelar)
        self.assertEqual(self.almacen, {})
        self.assertFalse(paths.credenciales().exists())

    def test_p6_el_guardar_general_guarda_las_dos_claves_sin_botones_propios(
            self):
        dialogo = self._dialogo("YouTube", "Inteligencia artificial")
        pagina = dialogo.pagina_api
        self.assertFalse(hasattr(pagina, "btn_api_guardar"))
        pagina.txt_api.SetValue("AIzaDIRECTA")
        pagina.txt_cid.SetValue("ID-DIRECTO")
        pagina.txt_secret.SetValue("SECRETO-DIRECTO")
        seccion = dialogo.pagina_ia.ia_clave
        self.assertFalse(hasattr(seccion, "btn_guardar"))
        seccion.txt_clave.SetValue(CLAVE_GEMINI)
        with self._al_guardar(dialogo) as (fin, _sonar):
            pass
        guardadas = self._guardadas()
        self.assertEqual(guardadas["api_key"], "AIzaDIRECTA")
        self.assertEqual(guardadas["oauth_client_id"], "ID-DIRECTO")
        self.assertEqual(guardadas["oauth_client_secret"], "SECRETO-DIRECTO")
        self.assertEqual(self.almacen, {"gemini": CLAVE_GEMINI})
        fin.assert_called_once_with(wx.ID_OK)

    def test_p7_pagina_sin_abrir_no_se_construye_ni_se_toca_al_guardar(self):
        dialogo = self._dialogo()
        indice_ia = self._indice(dialogo, "Inteligencia artificial")
        indice_api = self._indice(dialogo, "YouTube")
        self.assertFalse(dialogo._libro_perezoso.construida(indice_ia))
        self.assertFalse(dialogo._libro_perezoso.construida(indice_api))
        self.assertTrue(preferencias_claves.guardar_ia(dialogo))
        self.assertTrue(preferencias_claves.guardar_api(dialogo))
        with mock.patch.object(
                credenciales, "guardar_campo") as guardar_campo, \
                mock.patch.object(
                    preferencias_ia_clave.claves, "leer") as leer, \
                mock.patch.object(
                    preferencias_ia_clave.claves, "guardar") as guardar:
            with self._al_guardar(dialogo) as (fin, _sonar):
                pass
        guardar_campo.assert_not_called()
        leer.assert_not_called()
        guardar.assert_not_called()
        self.assertFalse(hasattr(dialogo, "pagina_ia"))
        self.assertFalse(hasattr(dialogo, "pagina_api"))
        self.assertFalse(dialogo._libro_perezoso.construida(indice_ia))
        self.assertFalse(dialogo._libro_perezoso.construida(indice_api))
        fin.assert_called_once_with(wx.ID_OK)


if __name__ == "__main__":
    unittest.main()
