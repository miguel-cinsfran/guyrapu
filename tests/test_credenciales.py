# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Tests del almacén de credenciales (credenciales.py)."""

import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import idioma, paths
from guyrapu.youtube import credenciales, youtube_api
from tests.rutas_temporales import redirigir_rutas


class TestCredenciales(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        # credenciales.ruta() sale de paths: se redirigen sus raíces.
        self._rutas = redirigir_rutas(self._tmp.name)
        self._rutas.__enter__()
        self.addCleanup(self._rutas.__exit__, None, None, None)

    def test_cargar_sin_archivo_devuelve_defaults(self):
        d = credenciales.cargar()
        self.assertEqual(d["api_key"], "")
        self.assertIsNone(d["token"])
        self.assertIsNone(d["restream_token"])

    def test_guardar_y_cargar(self):
        self.assertTrue(credenciales.guardar_campo("api_key", "AIzaTEST"))
        self.assertEqual(credenciales.cargar()["api_key"], "AIzaTEST")

    def test_guardar_y_cargar_restream_token(self):
        datos = {"acceso": "a", "renovacion": "r", "vence": 1000.0,
                 "permisos": ""}
        self.assertTrue(credenciales.guardar_campo("restream_token", datos))
        self.assertEqual(credenciales.cargar()["restream_token"], datos)

    def test_guardar_campo_desconocido_falla(self):
        self.assertFalse(credenciales.guardar_campo("inexistente", "x"))

    def test_estado_lectura(self):
        self.assertFalse(credenciales.hay_lectura())
        credenciales.guardar_campo("api_key", "AIzaTEST")
        self.assertTrue(credenciales.hay_lectura())

    def test_estado_oauth_configurado(self):
        self.assertFalse(credenciales.hay_oauth_configurado())
        credenciales.guardar_campo("oauth_client_id", "id")
        credenciales.guardar_campo("oauth_client_secret", "secret")
        self.assertTrue(credenciales.hay_oauth_configurado())

    def test_sesion_y_cierre(self):
        self.assertFalse(credenciales.hay_sesion())
        credenciales.guardar_campo("token", '{"refresh_token": "x"}')
        self.assertTrue(credenciales.hay_sesion())
        credenciales.cerrar_sesion()
        self.assertFalse(credenciales.hay_sesion())
        # cerrar_sesion no borra la api_key
        credenciales.guardar_campo("api_key", "AIzaTEST")
        credenciales.guardar_campo("token", '{"refresh_token": "x"}')
        credenciales.cerrar_sesion()
        self.assertEqual(credenciales.cargar()["api_key"], "AIzaTEST")

    def test_archivo_corrupto_no_revienta(self):
        (Path(self._tmp.name) / "credenciales.json").write_text("{roto", encoding="utf-8")
        d = credenciales.cargar()
        self.assertEqual(d["api_key"], "")

    def test_guardar_no_deja_temporales(self):
        credenciales.guardar_campo("api_key", "AIzaTEST")
        self.assertEqual(list(Path(self._tmp.name).glob("*.tmp")), [])

    def test_guardar_campo_desde_varios_hilos_no_pisa_los_otros_campos(self):
        # guardar_campo es leer-modificar-escribir: sin candado, dos hilos que
        # escriben campos distintos a la vez se pisan el uno al otro.
        def escribir(clave, valor):
            for _ in range(15):
                credenciales.guardar_campo(clave, valor)
        hilos = [threading.Thread(target=escribir, args=("api_key", "K")),
                 threading.Thread(target=escribir, args=("oauth_client_id", "ID"))]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        d = credenciales.cargar()
        self.assertEqual((d["api_key"], d["oauth_client_id"]), ("K", "ID"))


class TestClienteApp(unittest.TestCase):
    """El cliente de Google que viaja con la app (cliente_app.json)."""

    VACIO = {"oauth_client_id": "", "oauth_client_secret": "", "api_key": ""}

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._rutas = redirigir_rutas(self._tmp.name)
        self._rutas.__enter__()
        self.addCleanup(self._rutas.__exit__, None, None, None)

    def _ruta_app(self):
        return Path(self._tmp.name) / "cliente_app.json"

    def test_ausente_devuelve_vacio(self):
        self.assertEqual(credenciales.cliente_app(), self.VACIO)

    def test_roto_devuelve_vacio(self):
        self._ruta_app().write_text("{roto", encoding="utf-8")
        self.assertEqual(credenciales.cliente_app(), self.VACIO)

    def test_no_dict_devuelve_vacio(self):
        self._ruta_app().write_text('["lista", 1]', encoding="utf-8")
        self.assertEqual(credenciales.cliente_app(), self.VACIO)

    def test_sin_claves_devuelve_vacio(self):
        self._ruta_app().write_text('{"otra": "x"}', encoding="utf-8")
        self.assertEqual(credenciales.cliente_app(), self.VACIO)

    def test_completo_devuelve_las_tres(self):
        self._ruta_app().write_text(json.dumps({
            "oauth_client_id": "ID-APP",
            "oauth_client_secret": "SEC-APP",
            "api_key": "KEY-APP",
            "token": "no-debe-salir",
        }), encoding="utf-8")
        self.assertEqual(credenciales.cliente_app(), {
            "oauth_client_id": "ID-APP",
            "oauth_client_secret": "SEC-APP",
            "api_key": "KEY-APP",
        })

    def test_ruta_apunta_a_la_instalacion(self):
        self.assertEqual(paths.cliente_app(),
                         paths.carpeta_instalacion() / "cliente_app.json")

    def test_nunca_lanza_si_la_ruta_falla(self):
        with mock.patch.object(paths, "cliente_app",
                               side_effect=RuntimeError("disco")):
            self.assertEqual(credenciales.cliente_app(), self.VACIO)


class TestEfectivas(unittest.TestCase):
    """Mezcla de credenciales propias con las de la app, sin escribir nada."""

    APP = {"oauth_client_id": "ID-APP", "oauth_client_secret": "SEC-APP",
           "api_key": "KEY-APP"}

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._rutas = redirigir_rutas(self._tmp.name)
        self._rutas.__enter__()
        self.addCleanup(self._rutas.__exit__, None, None, None)
        (Path(self._tmp.name) / "cliente_app.json").write_text(
            json.dumps(self.APP), encoding="utf-8")

    def _ruta_usuario(self):
        return Path(self._tmp.name) / "credenciales.json"

    def test_sin_nada_propio_toma_las_tres_de_la_app(self):
        ef = credenciales.efectivas()
        self.assertEqual(ef["oauth_client_id"], "ID-APP")
        self.assertEqual(ef["oauth_client_secret"], "SEC-APP")
        self.assertEqual(ef["api_key"], "KEY-APP")
        self.assertIsNone(ef["token"])

    def test_con_id_y_secreto_propios_solo_completa_la_api_key(self):
        credenciales.guardar_campo("oauth_client_id", "ID-MIO")
        credenciales.guardar_campo("oauth_client_secret", "SEC-MIO")
        ef = credenciales.efectivas()
        self.assertEqual(ef["oauth_client_id"], "ID-MIO")
        self.assertEqual(ef["oauth_client_secret"], "SEC-MIO")
        self.assertEqual(ef["api_key"], "KEY-APP")

    def test_con_solo_el_id_propio_no_mezcla(self):
        credenciales.guardar_campo("oauth_client_id", "ID-MIO")
        ef = credenciales.efectivas()
        self.assertEqual(ef["oauth_client_id"], "ID-MIO")
        self.assertEqual(ef["oauth_client_secret"], "")
        self.assertEqual(ef["api_key"], "KEY-APP")

    def test_con_solo_el_secreto_propio_no_mezcla(self):
        credenciales.guardar_campo("oauth_client_secret", "SEC-MIO")
        ef = credenciales.efectivas()
        self.assertEqual(ef["oauth_client_id"], "")
        self.assertEqual(ef["oauth_client_secret"], "SEC-MIO")

    def test_el_token_se_conserva(self):
        credenciales.guardar_campo("token", '{"refresh_token": "x"}')
        ef = credenciales.efectivas()
        self.assertEqual(ef["token"], '{"refresh_token": "x"}')
        self.assertEqual(ef["api_key"], "KEY-APP")

    def test_no_escribe_el_archivo_del_usuario(self):
        credenciales.efectivas()
        self.assertFalse(self._ruta_usuario().exists())
        credenciales.guardar_campo("api_key", "KEY-MIA")
        antes = self._ruta_usuario().read_text(encoding="utf-8")
        credenciales.efectivas()
        self.assertEqual(self._ruta_usuario().read_text(encoding="utf-8"), antes)

    def test_no_modifica_el_dict_de_entrada(self):
        datos = {"api_key": "", "oauth_client_id": "", "oauth_client_secret": "",
                 "token": None}
        credenciales.efectivas(datos)
        self.assertEqual(datos["api_key"], "")

    def test_hay_lectura_con_solo_la_app(self):
        self.assertTrue(credenciales.hay_lectura())

    def test_hay_oauth_con_solo_la_app(self):
        self.assertTrue(credenciales.hay_oauth_configurado())

    def test_usa_cliente_de_la_app(self):
        self.assertTrue(credenciales.usa_cliente_de_la_app())
        credenciales.guardar_campo("oauth_client_id", "ID-MIO")
        credenciales.guardar_campo("oauth_client_secret", "SEC-MIO")
        self.assertFalse(credenciales.usa_cliente_de_la_app())

    def test_usa_cliente_de_la_app_falso_sin_app(self):
        (Path(self._tmp.name) / "cliente_app.json").unlink()
        self.assertFalse(credenciales.usa_cliente_de_la_app())
        self.assertFalse(credenciales.hay_lectura())
        self.assertFalse(credenciales.hay_oauth_configurado())


class TestCifrado(unittest.TestCase):
    """El archivo guardado va cifrado con DPAPI."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._rutas = redirigir_rutas(self._tmp.name)
        self._rutas.__enter__()
        self.addCleanup(self._rutas.__exit__, None, None, None)
        credenciales._aviso_ilegible = False

    def _ruta(self):
        return Path(self._tmp.name) / "credenciales.json"

    def test_guardar_no_deja_el_token_en_texto_plano(self):
        self.assertTrue(credenciales.guardar({"token": "ya29.prueba"}))
        crudo = json.loads(self._ruta().read_text(encoding="utf-8"))
        self.assertEqual(list(crudo), ["dpapi"])
        self.assertNotIn("ya29.prueba",
                         self._ruta().read_text(encoding="utf-8"))
        self.assertEqual(credenciales.cargar()["token"], "ya29.prueba")

    def test_texto_plano_se_lee_y_queda_cifrado(self):
        self._ruta().write_text(
            json.dumps({"api_key": "AIzaPLANA", "token": "ya29.plano"}),
            encoding="utf-8")
        self.assertEqual(credenciales.cargar()["token"], "ya29.plano")
        crudo = json.loads(self._ruta().read_text(encoding="utf-8"))
        self.assertEqual(list(crudo), ["dpapi"])

    def test_cifrado_ilegible_da_defaults_y_no_escribe(self):
        self._ruta().write_text('{"dpapi": "AAAA"}', encoding="utf-8")
        antes = self._ruta().read_bytes()
        with mock.patch.object(credenciales.logger, "warning") as aviso:
            datos = credenciales.cargar()
        self.assertEqual(datos["api_key"], "")
        self.assertIsNone(datos["token"])
        self.assertEqual(self._ruta().read_bytes(), antes)
        aviso.assert_called_once()

    def test_cifrado_ilegible_avisa_una_sola_vez_por_proceso(self):
        self._ruta().write_text('{"dpapi": "AAAA"}', encoding="utf-8")
        with mock.patch.object(credenciales.logger, "warning") as aviso:
            credenciales.cargar()
            credenciales.cargar()
        aviso.assert_called_once()

    def test_guardar_bien_limpia_la_marca_del_aviso(self):
        self._ruta().write_text('{"dpapi": "AAAA"}', encoding="utf-8")
        with mock.patch.object(credenciales.logger, "warning") as aviso:
            credenciales.cargar()
            credenciales.guardar({"api_key": "AIzaNUEVA"})
            self._ruta().write_text('{"dpapi": "AAAA"}', encoding="utf-8")
            credenciales.cargar()
        self.assertEqual(aviso.call_count, 2)

    def test_si_cifrar_falla_guardar_devuelve_false_y_no_escribe(self):
        self._ruta().write_text('{"api_key": "seteada"}', encoding="utf-8")
        antes = self._ruta().read_bytes()
        with mock.patch.object(credenciales.dpapi, "cifrar",
                               side_effect=credenciales.dpapi.DpapiError(5)):
            self.assertFalse(credenciales.guardar({"token": "ya29.x"}))
        self.assertEqual(self._ruta().read_bytes(), antes)

    def test_leer_archivo_lee_texto_plano_y_cifrado(self):
        otra = Path(self._tmp.name) / "otra.json"
        otra.write_text(json.dumps({"token": "ya29.texto"}), encoding="utf-8")
        self.assertEqual(credenciales.leer_archivo(otra)["token"],
                         "ya29.texto")
        credenciales.guardar({"token": "ya29.cifrado"})
        self.assertEqual(credenciales.leer_archivo(self._ruta())["token"],
                         "ya29.cifrado")

    def test_leer_archivo_vacio_si_falta_o_esta_roto(self):
        self.assertEqual(
            credenciales.leer_archivo(Path(self._tmp.name) / "falta.json"), {})
        roto = Path(self._tmp.name) / "roto.json"
        roto.write_text("{roto", encoding="utf-8")
        self.assertEqual(credenciales.leer_archivo(roto), {})


def _importar_gui():
    """Importa los módulos de GUI sin crear ventanas. None si no se puede."""
    try:
        import wx  # noqa: F401
        from guyrapu.ui import gui  # noqa: F401
        from guyrapu.ui import gui_comentarios  # noqa: F401
        from guyrapu.ui import gui_preferencias  # noqa: F401
        from guyrapu.ui import preferencias_api  # noqa: F401
        from guyrapu.ui import sesion_youtube  # noqa: F401
        from guyrapu.youtube import youtube_api  # noqa: F401
    except Exception:
        return None
    import wx
    from guyrapu.ui import gui
    from guyrapu.ui import gui_comentarios
    from guyrapu.ui import gui_preferencias
    from guyrapu.ui import preferencias_api
    from guyrapu.ui import sesion_youtube
    from guyrapu.youtube import youtube_api
    return (wx, gui, gui_comentarios, gui_preferencias, preferencias_api,
            sesion_youtube, youtube_api)


class TestCableadoClienteApp(unittest.TestCase):
    """Los clientes se construyen con las efectivas (llega la app al llamar)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._rutas = redirigir_rutas(self._tmp.name)
        self._rutas.__enter__()
        self.addCleanup(self._rutas.__exit__, None, None, None)
        (Path(self._tmp.name) / "cliente_app.json").write_text(json.dumps({
            "oauth_client_id": "ID-APP", "oauth_client_secret": "SEC-APP",
            "api_key": "KEY-APP"}), encoding="utf-8")
        modulos = _importar_gui()
        if modulos is None:
            self.skipTest("wx no disponible")
        self.wx, self.gui, self.gui_comentarios, self.gui_preferencias, \
            self.preferencias_api, self.sesion_youtube, self.youtube_api = \
            modulos

    def test_comentarios_construye_con_las_efectivas(self):
        panel = self.gui_comentarios.ComentariosPanel.__new__(
            self.gui_comentarios.ComentariosPanel)
        with mock.patch.object(self.youtube_api, "ClienteYouTube") as cliente:
            panel._cliente()
        cliente.assert_called_once()
        dados = cliente.call_args.args[0]
        self.assertEqual(dados["oauth_client_id"], "ID-APP")
        self.assertEqual(dados["oauth_client_secret"], "SEC-APP")
        self.assertEqual(dados["api_key"], "KEY-APP")

    def test_supervisar_transmision_youtube_construye_con_las_efectivas(self):
        from guyrapu.youtube import emision
        # Sesión iniciada pero sin cliente propio: solo token en el archivo.
        credenciales.guardar_campo("token", '{"refresh_token": "x"}')
        frame = self.gui.VentanaPrincipal.__new__(self.gui.VentanaPrincipal)
        frame._config = {}
        frame._supervisor = None
        pedido = {"titulo": "T", "descripcion": "D",
                  "privacidad": emision.PRIVACIDAD_INICIAL}
        with mock.patch.object(self.youtube_api, "ClienteYouTube") as cliente, \
                mock.patch("guyrapu.ui.gui_directo_youtube.pedir_datos_directo",
                           return_value=dict(pedido)), \
                mock.patch.object(frame, "_guardar_datos_directo_youtube",
                                  return_value=dict(pedido)), \
                 mock.patch.object(emision, "ganchos_youtube",
                                   return_value=(mock.Mock(), mock.Mock(),
                                                 mock.Mock())), \
                mock.patch("guyrapu.obs.obs_supervisor.SupervisorTransmision"):
            frame._supervisar_transmision("iniciar", destino="YouTube")
        cliente.assert_called_once()
        dados = cliente.call_args.args[0]
        self.assertEqual(dados["oauth_client_id"], "ID-APP")
        self.assertEqual(dados["oauth_client_secret"], "SEC-APP")
        self.assertEqual(dados["token"], '{"refresh_token": "x"}')


class TestApiLoginClienteApp(unittest.TestCase):
    """Iniciar sesión con campos vacíos usa el cliente de la app, sin ventanas."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._rutas = redirigir_rutas(self._tmp.name)
        self._rutas.__enter__()
        self.addCleanup(self._rutas.__exit__, None, None, None)
        modulos = _importar_gui()
        if modulos is None:
            self.skipTest("wx no disponible")
        self.wx, self.gui, self.gui_comentarios, self.gui_preferencias, \
            self.preferencias_api, self.sesion_youtube, self.youtube_api = \
            modulos

    def _dialogo(self, cid="", secret=""):
        api = self.preferencias_api
        modulo = self.sesion_youtube
        with mock.patch.object(modulo, "EsperaSonora", mock.Mock()):
            sesion = modulo.SesionYouTube(mock.Mock(), lambda: None)
        pagina = api.PaginaApi.__new__(api.PaginaApi)
        pagina._ventana = mock.Mock()
        pagina._sesion = sesion
        pagina._guardadas = {}
        pagina.txt_api = mock.Mock()
        pagina.txt_api.GetValue.return_value = ""
        pagina.txt_cid = mock.Mock()
        pagina.txt_cid.GetValue.return_value = cid
        pagina.txt_secret = mock.Mock()
        pagina.txt_secret.GetValue.return_value = secret
        pagina.btn_api_login = mock.Mock()
        pagina.btn_api_logout = mock.Mock()
        pagina.lbl_estado_api = mock.Mock()
        return pagina

    def _escribir_app(self):
        (Path(self._tmp.name) / "cliente_app.json").write_text(json.dumps({
            "oauth_client_id": "ID-APP", "oauth_client_secret": "SEC-APP",
            "api_key": "KEY-APP"}), encoding="utf-8")

    def _correr_login(self, pagina):
        """Ejecuta _api_login capturando el hilo, sin navegador ni ventanas."""
        modulo = self.sesion_youtube
        hilos = []
        with mock.patch.object(modulo.youtube_api, "iniciar_sesion",
                               return_value='{"refresh_token": "x"}') as login, \
                mock.patch.object(modulo.youtube_api, "google_disponible",
                                  return_value=True), \
                mock.patch.object(modulo.diagnostico, "crear_hilo",
                                  side_effect=lambda t, n: mock.Mock(
                                      start=lambda: hilos.append(t))), \
                mock.patch.object(modulo, "anunciar"), \
                mock.patch.object(modulo.wx, "CallAfter"), \
                mock.patch.object(modulo.confirmar, "avisar") as aviso:
            pagina._api_login(None)
            for objetivo in hilos:
                objetivo()
        return login, aviso

    def test_campos_vacios_usan_el_cliente_de_la_app_sin_guardar(self):
        self._escribir_app()
        pagina = self._dialogo()
        with mock.patch.object(
                credenciales, "guardar_campo",
                wraps=credenciales.guardar_campo) as guardar_campo:
            login, _aviso = self._correr_login(pagina)
        login.assert_called_once_with("ID-APP", "SEC-APP")
        self.assertEqual(
            [llamada.args[0] for llamada in guardar_campo.call_args_list],
            ["token"])
        self.assertTrue(credenciales.hay_sesion())

    def test_sin_nadie_avisa_y_no_llama_a_iniciar_sesion(self):
        pagina = self._dialogo()
        login, aviso = self._correr_login(pagina)
        login.assert_not_called()
        aviso.assert_called_once()
        self.assertIn("Rellena el ID", aviso.call_args.args[1])

    def test_campos_propios_guardan_como_hoy(self):
        pagina = self._dialogo(cid="ID-MIO", secret="SEC-MIO")
        login, _aviso = self._correr_login(pagina)
        guardadas = credenciales.leer_archivo(credenciales.ruta())
        self.assertEqual(guardadas["oauth_client_id"], "ID-MIO")
        self.assertEqual(guardadas["oauth_client_secret"], "SEC-MIO")
        login.assert_called_once_with("ID-MIO", "SEC-MIO")

    def test_estado_anuncia_el_cliente_de_la_app(self):
        self._escribir_app()
        pagina = self._dialogo()
        pagina._api_refrescar_estado()
        texto = pagina.lbl_estado_api.SetLabel.call_args.args[0]
        self.assertIn("Se usa el cliente de Google de la aplicación.", texto)

    def test_estado_sin_app_no_agrega_nada(self):
        pagina = self._dialogo()
        pagina._api_refrescar_estado()
        texto = pagina.lbl_estado_api.SetLabel.call_args.args[0]
        self.assertNotIn("cliente de Google", texto)


class TestIniciarSesionIdioma(unittest.TestCase):
    """El consentimiento de Google se pide en el idioma de la interfaz."""

    def tearDown(self):
        idioma._reiniciar()

    def _correr(self, codigo):
        registro = {}

        class _Credenciales:
            def to_json(self):
                return "{}"

        class _Flujo:
            @classmethod
            def from_client_config(cls, configuración, scopes):
                return cls()

            def run_local_server(self, **opciones):
                registro.update(opciones)
                return _Credenciales()

        idioma.instalar(codigo)
        with mock.patch("google_auth_oauthlib.flow.InstalledAppFlow",
                        _Flujo):
            youtube_api.iniciar_sesion("ID", "SECRETO")
        return registro

    def test_en_ingles_usa_hl_en(self):
        opciones = self._correr("en")
        self.assertEqual(opciones.get("hl"), "en")
        self.assertEqual(opciones.get("prompt"), "consent")
        self.assertEqual(opciones.get("port"), 0)

    def test_en_espanol_usa_hl_es(self):
        opciones = self._correr("es")
        self.assertEqual(opciones.get("hl"), "es")


if __name__ == "__main__":
    unittest.main()
