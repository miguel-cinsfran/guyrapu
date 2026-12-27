# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del reparto de mensajes entre redes y del aviso de cuenta."""

import types
import unittest
from unittest import mock

from guyrapu.capture import chat_adicional, deteccion, tiktok_escritura
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.core import plataformas
from guyrapu.ui import envio_redes, gui, gui_envio_chat
from guyrapu.ui.sesion_conectada import SesionConectada


def _sesion(**datos):
    datos.setdefault("tipo_video", deteccion.LIVE)
    return SesionConectada(**datos)


def _frame(panel=None, **sesion):
    frame = types.SimpleNamespace(
        _conectado=True, sesion=_sesion(**sesion), _config={},
        _sesion_api_disponible=lambda: True,
        _panel_redactar=panel)
    return frame


class PanelFalso:
    def __init__(self, elegidas=()):
        self.elegidas = tuple(elegidas)
        self.reinicios = 0
        self.actual = None
        self.devuelto = None
        self.nombre = "Mensaje para TikTok"

    def redes_elegidas(self):
        return self.elegidas

    def reiniciar_destino(self):
        self.reinicios += 1

    def actualizar_redes(self, redes, motivos, maximos,
                         motivo_sin_redes=""):
        self.actual = (tuple(redes), dict(motivos), dict(maximos),
                       motivo_sin_redes)

    def devolver(self, texto, red=""):
        self.devuelto = (texto, red)
        return True

    def nombre_cuadro(self):
        return self.nombre


class TestRedesActuales(unittest.TestCase):

    def test_sin_conexion_no_hay_redes(self):
        frame = _frame()
        frame._conectado = False
        self.assertEqual(envio_redes.redes_actuales(frame), ())

    def test_un_directo_ajeno_solo_escribe_en_la_principal(self):
        frame = _frame(conexion_propia=False, chat_propio=False)
        with mock.patch.object(chat_adicional, "activo", return_value=True):
            self.assertEqual(envio_redes.redes_actuales(frame),
                             (plataformas.YOUTUBE,))

    def test_el_propio_con_adicional_escribe_en_las_dos(self):
        frame = _frame(conexion_propia=True)
        with mock.patch.object(chat_adicional, "activo", return_value=True):
            self.assertEqual(
                envio_redes.redes_actuales(frame),
                (plataformas.YOUTUBE, plataformas.TIKTOK))

    def test_el_propio_de_tiktok_escribe_en_tiktok(self):
        frame = _frame(es_tiktok=True, chat_propio=True,
                       usuario_tiktok="pepe")
        self.assertEqual(envio_redes.redes_actuales(frame),
                         (plataformas.TIKTOK,))

    def test_el_directo_ajeno_de_tiktok_escribe_en_tiktok(self):
        frame = _frame(es_tiktok=True, usuario_tiktok="pepe")
        self.assertEqual(envio_redes.redes_actuales(frame),
                         (plataformas.TIKTOK,))


class TestMotivosDeRed(unittest.TestCase):

    def test_tiktok_sin_sesion_pide_iniciarla(self):
        frame = _frame(es_tiktok=True)
        with mock.patch("guyrapu.capture.tiktok_sesion.hay_sesion",
                        return_value=False):
            self.assertEqual(
                envio_redes.motivo_red(frame, plataformas.TIKTOK),
                "Inicia sesión en Preferencias, categoría TikTok, para "
                "escribir en el chat")

    def test_tiktok_con_sesion_se_puede_usar(self):
        frame = _frame(es_tiktok=True)
        with mock.patch("guyrapu.capture.tiktok_sesion.hay_sesion",
                        return_value=True):
            self.assertEqual(
                envio_redes.motivo_red(frame, plataformas.TIKTOK), "")

    def test_youtube_sin_sesion_pide_iniciar_la_suya(self):
        frame = _frame(live_chat_id="LCID")
        frame._sesion_api_disponible = lambda: False
        with mock.patch.object(gui.youtube_api, "google_disponible",
                               return_value=True):
            self.assertEqual(
                envio_redes.motivo_red(frame, plataformas.YOUTUBE),
                "Inicia sesión en Preferencias, categoría YouTube, para "
                "escribir en el chat")

    def test_youtube_desconectado_pide_conectarse(self):
        frame = _frame()
        frame._conectado = False
        with mock.patch.object(gui.youtube_api, "google_disponible",
                               return_value=True):
            self.assertEqual(
                envio_redes.motivo_red(frame, plataformas.YOUTUBE),
                "Conéctate a un directo para escribir en el chat")


class TestTablaDeEnvio(unittest.TestCase):

    def test_cada_plataforma_del_registro_tiene_su_forma_de_enviar(self):
        self.assertEqual(set(envio_redes.FORMAS),
                         set(plataformas.PLATAFORMAS))

    def test_agregar_una_plataforma_al_registro_y_a_la_tabla_alcanza(self):
        nueva = plataformas.Plataforma(
            "twitch", "Twitch", "mensaje_nuevo", False, "horizontal", 500)
        forma = envio_redes.FormaEnvio(
            motivo=lambda _f: "", enviar=lambda _f, _t: None,
            texto_error=lambda e: str(e),
            caducada=lambda _e: False)
        panel = PanelFalso((plataformas.YOUTUBE, "twitch"))
        frame = _frame(panel=panel, live_chat_id="LCID")
        with mock.patch.dict(plataformas.PLATAFORMAS, {"twitch": nueva}), \
                mock.patch.dict(envio_redes.FORMAS, {"twitch": forma}), \
                mock.patch.object(envio_redes, "_enviar_varias") as varias:
            envio_redes.enviar(frame, "hola")
        varias.assert_called_once_with(
            frame, "hola", (plataformas.YOUTUBE, "twitch"))


class TestPrepararTikTok(unittest.TestCase):

    def test_prepara_solo_si_tiktok_esta_elegido_y_se_puede(self):
        escritor = mock.Mock()
        with mock.patch.object(tiktok_escritura, "compartido",
                               return_value=escritor), \
                mock.patch.object(envio_redes, "motivo_red", return_value=""):
            envio_redes.preparar(_frame(
                panel=PanelFalso((plataformas.YOUTUBE,))))
            self.assertEqual(escritor.preparar.call_count, 0)
            envio_redes.preparar(_frame(
                panel=PanelFalso((plataformas.TIKTOK,))))
            self.assertEqual(escritor.preparar.call_count, 1)

    def test_con_motivo_no_prepara(self):
        escritor = mock.Mock()
        with mock.patch.object(tiktok_escritura, "compartido",
                               return_value=escritor), \
                mock.patch.object(envio_redes, "motivo_red",
                                  return_value="Sin sesión"):
            envio_redes.preparar(_frame(
                panel=PanelFalso((plataformas.TIKTOK,))))
        self.assertEqual(escritor.preparar.call_count, 0)

    def test_ver_un_directo_de_tiktok_no_prepara(self):
        escritor = mock.Mock()
        frame = _frame(es_tiktok=True, conexion_propia=True,
                       usuario_tiktok="pepe", panel=PanelFalso(
                           (plataformas.TIKTOK,)))
        with mock.patch.object(tiktok_escritura, "compartido",
                               return_value=escritor), \
                mock.patch("guyrapu.capture.tiktok_sesion.hay_sesion",
                           return_value=True), \
                mock.patch("guyrapu.capture.tiktok_sesion.usuario",
                           return_value=""), \
                mock.patch.object(envio_redes, "motivo_red", return_value=""):
            envio_redes.refrescar(frame)
        self.assertEqual(escritor.preparar.call_count, 0)


class TestReparto(unittest.TestCase):

    def test_todas_las_redes_usa_solo_las_que_se_pueden(self):
        panel = PanelFalso((plataformas.YOUTUBE, plataformas.TIKTOK))
        frame = _frame(panel=panel)
        with mock.patch.object(
                envio_redes, "motivo_red",
                side_effect=lambda _f, red: (
                    "Sin sesión" if red == plataformas.TIKTOK else "")), \
                mock.patch("guyrapu.ui.gui_envio_chat.enviar_live_redactado"
                           ) as solo_youtube:
            envio_redes.enviar(frame, "hola")
        solo_youtube.assert_called_once_with(frame, "hola")

    def test_una_sola_red_de_tiktok_va_por_el_reparto_nuevo(self):
        panel = PanelFalso((plataformas.TIKTOK,))
        frame = _frame(es_tiktok=True, usuario_tiktok="pepe", panel=panel)
        with mock.patch.object(envio_redes, "motivo_red", return_value=""), \
                mock.patch.object(envio_redes, "_enviar_varias") as varias:
            envio_redes.enviar(frame, "hola")
        varias.assert_called_once_with(
            frame, "hola", (plataformas.TIKTOK,))


class TestResultadoDeEnvio(unittest.TestCase):

    def test_p5_falla_una_sola_red_y_el_texto_vuelve_con_esa_red(self):
        fallo = ErrorEscritura(Motivo.RECHAZADO, "texto")
        casos = (
            ((plataformas.YOUTUBE, plataformas.TIKTOK),
             {plataformas.YOUTUBE: None, plataformas.TIKTOK: fallo}),
            ((plataformas.TIKTOK,), {plataformas.TIKTOK: fallo}),
        )
        for redes, resultados in casos:
            with self.subTest(redes=redes):
                panel = PanelFalso(redes)
                frame = _frame(panel=panel, live_chat_id="LCID")
                with mock.patch.object(envio_redes, "_avisar_error"), \
                        mock.patch.object(envio_redes, "refrescar") as refrescar:
                    envio_redes._terminar_envio(
                        frame, "hola", redes, resultados)
                self.assertEqual(panel.devuelto, ("hola", plataformas.TIKTOK))
                refrescar.assert_called_once_with(frame)

    def test_p5_si_fallan_todas_no_cambia_el_destino(self):
        fallo = ErrorEscritura(Motivo.RECHAZADO, "texto")
        panel = PanelFalso((plataformas.YOUTUBE, plataformas.TIKTOK))
        frame = _frame(panel=panel, live_chat_id="LCID")
        resultados = {plataformas.YOUTUBE: fallo,
                      plataformas.TIKTOK: fallo}
        with mock.patch.object(envio_redes, "_avisar_error"), \
                mock.patch.object(envio_redes, "refrescar"):
            envio_redes._terminar_envio(
                frame, "hola",
                (plataformas.YOUTUBE, plataformas.TIKTOK), resultados)
        self.assertEqual(panel.devuelto, ("hola", ""))

    def test_p5_el_titulo_del_cuadro_de_error_es_del_envio(self):
        frame = _frame()
        with mock.patch.object(gui._snd, "reproducir"), \
                mock.patch.object(gui, "anunciar"), \
                mock.patch.object(envio_redes.confirmar, "avisar") as caja:
            envio_redes._avisar_error(frame, "falló")
        self.assertEqual(caja.call_args.args[2], "Error al enviar el mensaje")

    def test_las_redes_se_unen_con_el_texto_traducido(self):
        with mock.patch.object(
                envio_redes, "_",
                side_effect=lambda texto: texto.replace(" y ", " and ")):
            self.assertEqual(
                envio_redes._unir((plataformas.YOUTUBE,
                                   plataformas.TIKTOK)),
                "YouTube and TikTok")

    def test_p5_api_err_devuelve_con_youtube_y_refresca_el_motivo(self):
        panel = types.SimpleNamespace(
            devoluciones=[],
            nombre="Mensaje para YouTube",
            devolver=lambda texto, red="": (
                panel.devoluciones.append((texto, red)) or True),
            nombre_cuadro=lambda: panel.nombre)
        frame = types.SimpleNamespace(
            _panel_redactar=panel, _config={},
            _actualizar_estado_online=mock.Mock())
        with mock.patch.object(gui.youtube_api, "mensaje_error_api",
                               return_value="falla"), \
                mock.patch.object(gui.youtube_api, "sesion_caducada",
                                  return_value=False), \
                mock.patch.object(gui._snd, "reproducir"), \
                mock.patch.object(gui, "anunciar") as anunciar, \
                mock.patch.object(gui_envio_chat.confirmar, "avisar"), \
                mock.patch.object(
                    gui_envio_chat, "actualizar_motivo_redaccion") as refrescar:
            gui_envio_chat.api_err(frame, RuntimeError("x"), "hola")
        self.assertEqual(panel.devoluciones,
                         [("hola", plataformas.YOUTUBE)])
        refrescar.assert_called_once_with(frame)
        self.assertIn("El texto volvió al cuadro Mensaje para YouTube.",
                      anunciar.call_args.args[0])

    def test_p10_alt_enter_refresca_el_motivo_antes_de_decidir(self):
        frame = types.SimpleNamespace(_panel_redactar=mock.Mock())
        frame._panel_redactar.motivo.return_value = "Sin sesión"
        with mock.patch.object(
                gui_envio_chat, "actualizar_motivo_redaccion") as refrescar, \
                mock.patch.object(gui, "anunciar") as anunciar:
            gui_envio_chat.on_enviar_live(frame, None)
        refrescar.assert_called_once_with(frame)
        anunciar.assert_called_once_with("Sin sesión")
        frame._panel_redactar.enfocar.assert_not_called()


class TestCuentaAviso(unittest.TestCase):

    def _revisar(self, frame, cuenta):
        with mock.patch("guyrapu.capture.tiktok_sesion.usuario",
                        return_value=cuenta), \
                mock.patch.object(gui._snd, "reproducir") as sonar, \
                mock.patch.object(gui, "anunciar") as anunciar:
            envio_redes.refrescar(frame)
        return sonar, anunciar

    def test_avisa_una_vez_por_conexion_si_la_cuenta_no_coincide(self):
        frame = _frame(es_tiktok=True, conexion_propia=True,
                       usuario_tiktok="Directo")
        with mock.patch("guyrapu.capture.tiktok_sesion.usuario",
                        return_value="Otra"), \
                mock.patch.object(gui._snd, "reproducir") as sonar, \
                mock.patch.object(gui, "anunciar") as anunciar:
            envio_redes.refrescar(frame)
            envio_redes.refrescar(frame)
        sonar.assert_called_once_with("aviso")
        anunciar.assert_called_once_with(
            "La sesión de TikTok es de Otra y el directo es de Directo. "
            "Tus mensajes van a salir con la cuenta Otra.")
        frame.sesion = _sesion(es_tiktok=True, conexion_propia=True,
                               usuario_tiktok="Directo")
        with mock.patch("guyrapu.capture.tiktok_sesion.usuario",
                        return_value="Otra"), \
                mock.patch.object(gui._snd, "reproducir") as sonar, \
                mock.patch.object(gui, "anunciar"):
            envio_redes.refrescar(frame)
        sonar.assert_called_once_with("aviso")

    def test_no_avisa_si_la_cuenta_coincide_sin_mayusculas(self):
        frame = _frame(es_tiktok=True, conexion_propia=True,
                       usuario_tiktok="Directo")
        sonar, anunciar = self._revisar(frame, "directo")
        sonar.assert_not_called()
        anunciar.assert_not_called()

    def test_no_avisa_en_un_directo_ajeno(self):
        frame = _frame(es_tiktok=True, usuario_tiktok="Directo")
        sonar, anunciar = self._revisar(frame, "Otra")
        sonar.assert_not_called()
        anunciar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
