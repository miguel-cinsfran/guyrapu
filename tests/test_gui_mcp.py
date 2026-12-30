# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del canal de la IA atado a la ventana principal."""

import json
import queue
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.core import paths
from guyrapu.mcp import puerta
from guyrapu.player import reproductor
from guyrapu.ui import comando_interaccion
from guyrapu.ui import encuadre_camara
from guyrapu.ui import gui
from guyrapu.ui import gui_aplicar_preferencias
from guyrapu.ui import gui_cierre
from guyrapu.ui import gui_mcp
from guyrapu.ui import gui_sesion
from guyrapu.voice import sound_player
from tests.ventanas_prueba import app_de_prueba, destruir


def _pedir(puerto, clave, herramienta, argumentos=None, timeout=10):
    with socket.create_connection(
            ("127.0.0.1", puerto), timeout=timeout) as conexion:
        conexion.settimeout(timeout)
        pedido = json.dumps({
            "key": clave,
            "tool": herramienta,
            "arguments": argumentos or {},
        })
        conexion.sendall((pedido + "\n").encode("utf-8"))
        datos = b""
        while b"\n" not in datos:
            trozo = conexion.recv(65536)
            if not trozo:
                break
            datos += trozo
    return json.loads(datos.split(b"\n", 1)[0].decode("utf-8"))


class TestGuiMcp(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.datos = Path(self._tmp.name)
        (self.datos / "config.ini").write_text(
            "[mcp]\nactivo = true\nsolo_mirar = false\n", encoding="utf-8")
        parche = mock.patch.object(
            paths, "carpeta_datos", return_value=self.datos)
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": False, "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100)
        with mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        self.addCleanup(gui_mcp.apagar, frame)
        frame.ShowWithoutActivating()
        self.app.Yield()
        return frame

    def _escribir_activo(self, activo):
        (self.datos / "config.ini").write_text(
            "[mcp]\n"
            f"activo = {str(activo).lower()}\n"
            "solo_mirar = false\n",
            encoding="utf-8")

    def _escribir_avisos(self, avisos):
        (self.datos / "config.ini").write_text(
            "[mcp]\n"
            "activo = true\n"
            "solo_mirar = false\n"
            f"avisos = {avisos}\n",
            encoding="utf-8")

    def _bombear_hasta(self, hilo, limite=10):
        tope = time.monotonic() + limite
        while hilo.is_alive() and time.monotonic() < tope:
            self.app.Yield()
            time.sleep(0.01)
        hilo.join(1)
        self.assertFalse(hilo.is_alive(), "la interfaz no atendió a tiempo")

    def test_la_ventana_abre_el_canal_y_el_cierre_lo_apaga(self):
        frame = self._ventana()
        abierta = puerta.leer()
        self.assertIsNotNone(abierta)
        puerto, clave = abierta
        resultado = {}

        def pedir():
            try:
                resultado["valor"] = _pedir(puerto, clave, "status_get")
            except Exception as error:
                resultado["error"] = error

        hilo = threading.Thread(target=pedir)
        hilo.start()
        self._bombear_hasta(hilo)
        self.assertNotIn("error", resultado, resultado.get("error"))
        respuesta = resultado["valor"]
        self.assertIs(respuesta["ok"], True)
        self.assertIn("Version:", respuesta["parts"][0]["text"])

        with mock.patch.object(gui_cierre, "comprobar_cierre"), \
                mock.patch.object(gui_cierre.overlay_servidor, "apagar"), \
                mock.patch.object(gui_cierre._snd, "cerrar"), \
                mock.patch.object(gui_cierre.finalizar_aparte, "lanzar"), \
                mock.patch.object(gui_cierre.fin_pendiente, "leer",
                                  return_value=False), \
                mock.patch.object(gui_sesion, "guardar_resumen_sesion"), \
                mock.patch.object(
                    gui_cierre.diagnostico, "hilos_vivos_de_la_aplicacion",
                    return_value=()):
            gui_cierre.apagar(frame)

        self.assertIsNone(puerta.leer())
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", puerto), timeout=1).close()

    def test_despachar_corre_en_el_hilo_de_la_interfaz(self):
        resultado = {}

        def correr():
            resultado["valor"] = gui_mcp._despachar(
                {"tool": "status_get", "arguments": {}},
                time.monotonic() + 5)

        hilo = threading.Thread(target=correr)
        hilo.start()
        self._bombear_hasta(hilo)
        self.assertIs(resultado["valor"]["ok"], True)
        self.assertIn("Version:", resultado["valor"]["parts"][0]["text"])

    def test_el_contexto_lleva_el_aviso_con_su_sonido(self):
        capturado = {}

        def falso(_pedido, contexto, **_opciones):
            capturado["contexto"] = contexto
            return {"ok": True, "parts": [{"text": "listo"}]}

        with mock.patch.object(gui_mcp.atender, "atender", falso), \
                mock.patch.object(
                    gui_mcp, "anunciar_con_sonido") as anunciar:
            gui_mcp._atender(
                {"tool": "status_get", "arguments": {}},
                time.monotonic() + 5)
            capturado["contexto"]["avisar"]("Hola.")
        anunciar.assert_called_once_with("Hola.", "aviso")

    def test_p3_con_sonido_y_texto_anuncia_y_suena(self):
        self._escribir_avisos("sonido_y_texto")
        with mock.patch.object(gui_mcp, "anunciar_con_sonido") as anunciar, \
                mock.patch.object(gui_mcp._snd, "reproducir") as sonar:
            gui_mcp._avisar("Hola.")
        anunciar.assert_called_once_with("Hola.", "aviso")
        sonar.assert_not_called()

    def test_p3_solo_con_sonido_suena_sin_anunciar_texto(self):
        self._escribir_avisos("sonido")
        with mock.patch.object(gui_mcp, "anunciar_con_sonido") as anunciar, \
                mock.patch.object(gui_mcp._snd, "reproducir") as sonar:
            gui_mcp._avisar("Hola.")
        sonar.assert_called_once_with("aviso")
        anunciar.assert_not_called()

    def test_p3_sin_aviso_no_suena_ni_anuncia(self):
        self._escribir_avisos("ninguno")
        with mock.patch.object(gui_mcp, "anunciar_con_sonido") as anunciar, \
                mock.patch.object(gui_mcp._snd, "reproducir") as sonar:
            gui_mcp._avisar("Hola.")
        sonar.assert_not_called()
        anunciar.assert_not_called()

    def test_una_herramienta_de_trabajo_no_bloquea_la_interfaz(self):
        self._ventana()
        entro = threading.Event()
        liberar = threading.Event()

        def lento(_pedido, _contexto, **_opciones):
            entro.set()
            liberar.wait(5)
            return {"ok": True, "parts": [{"text": "listo"}]}

        resultado = {}

        def correr():
            resultado["valor"] = gui_mcp._despachar(
                {"tool": "scene_list", "arguments": {}},
                time.monotonic() + 10)

        with mock.patch.object(gui_mcp.atender, "atender", lento):
            hilo = threading.Thread(target=correr)
            hilo.start()
            self.assertTrue(entro.wait(5), "no llegó al hilo de trabajo")
            marcador = threading.Event()
            inicio = time.monotonic()
            wx.CallAfter(marcador.set)
            while not marcador.is_set() and time.monotonic() - inicio < 3:
                self.app.Yield()
                time.sleep(0.01)
            self.assertTrue(
                marcador.is_set(),
                "la interfaz no atendió mientras la herramienta esperaba")
            self.assertLess(time.monotonic() - inicio, 3.0)
            liberar.set()
            hilo.join(5)
        self.assertEqual(resultado["valor"]["parts"][0]["text"], "listo")

    def _aplicar_en_caliente(self, frame):
        apartes = (
            "_reconstruir_atajos_y_menu",
            "_aplicar_voz",
            "_aplicar_ajustes_de_voz",
            "_aplicar_interfaz_y_vista",
            "_aplicar_reproductor",
            "_aplicar_musica",
            "_aplicar_recientes",
            "_aplicar_camara_atajos",
            "_aplicar_escena_atajos",
        )
        dobles = {nombre: mock.DEFAULT for nombre in apartes}
        with mock.patch.multiple(gui_aplicar_preferencias, **dobles), \
                mock.patch.object(encuadre_camara, "aplicar_preferencia"), \
                mock.patch.object(frame, "_actualizar_vigilante_obs"), \
                mock.patch.object(gui, "anunciar"):
            gui_aplicar_preferencias.aplicar_en_caliente(frame)

    def test_aplicar_en_caliente_abre_y_cierra_el_canal(self):
        frame = self._ventana()
        self.assertIsNotNone(puerta.leer())

        self._escribir_activo(False)
        self._aplicar_en_caliente(frame)
        self.assertIsNone(puerta.leer())

        self._escribir_activo(True)
        self._aplicar_en_caliente(frame)
        abierta = puerta.leer()
        self.assertIsNotNone(abierta)
        puerto, clave = abierta
        resultado = {}

        def pedir():
            try:
                resultado["valor"] = _pedir(puerto, clave, "status_get")
            except Exception as error:
                resultado["error"] = error

        hilo = threading.Thread(target=pedir)
        hilo.start()
        self._bombear_hasta(hilo)
        self.assertNotIn("error", resultado, resultado.get("error"))
        self.assertIs(resultado["valor"]["ok"], True)

    def test_atender_pasa_el_avisador_al_contexto(self):
        capturado = {}

        def falso(_pedido, contexto, **_opciones):
            capturado.update(contexto)
            return {"ok": True, "parts": [{"text": "listo"}]}

        with mock.patch.object(gui_mcp.atender, "atender", falso), \
                mock.patch.object(gui_mcp, "anunciar_con_sonido") as anunciar:
            respuesta = gui_mcp._atender(
                {"tool": "status_get", "arguments": {}},
                time.monotonic() + 5)
            capturado["avisar"]("Hola")
        self.assertIs(respuesta["ok"], True)
        anunciar.assert_called_once_with("Hola", "aviso")

    def test_p1_el_contexto_lleva_el_estado_de_la_sesion(self):
        from guyrapu.capture import estado_sesion
        frame = SimpleNamespace(
            _snapshot_sesion=lambda: estado_sesion.SnapshotSesion())
        capturado = {}

        def falso(_pedido, contexto, **_opciones):
            capturado.update(contexto)
            return {"ok": True, "parts": [{"text": "listo"}]}

        with mock.patch.object(gui_mcp.atender, "atender", falso):
            gui_mcp._atender(
                {"tool": "status_get", "arguments": {}},
                time.monotonic() + 5, frame)
        esperadas = estado_sesion.formatear_estado(
            estado_sesion.SnapshotSesion(), estado_sesion.COMPONENTES,
            "largo").splitlines()
        self.assertEqual(capturado["estado_sesion"](), esperadas)

    def test_el_contexto_lleva_la_musica_de_la_ventana(self):
        control = object()
        frame = SimpleNamespace(_musica=control)
        capturado = {}

        def falso(_pedido, contexto, **_opciones):
            capturado.update(contexto)
            return {"ok": True, "parts": [{"text": "listo"}]}

        with mock.patch.object(gui_mcp.atender, "atender", falso):
            gui_mcp._atender(
                {"tool": "music_get", "arguments": {}},
                time.monotonic() + 5, frame)
        self.assertIs(capturado["musica"](), control)

    def test_el_contexto_llega_a_las_funciones_de_la_encuesta_en_vivo(self):
        from guyrapu.ui import encuesta_en_vivo
        frame = SimpleNamespace(_conectado=False, _ensayo=False)
        capturado = {}

        def falso(_pedido, contexto, **_opciones):
            capturado.update(contexto)
            return {"ok": True, "parts": [{"text": "listo"}]}

        with mock.patch.object(gui_mcp.atender, "atender", falso):
            gui_mcp._atender(
                {"tool": "poll_live_get", "arguments": {}},
                time.monotonic() + 5, frame)
        acceso = capturado["encuesta"]()
        self.assertFalse(acceso.abierta())
        self.assertEqual(acceso.estado(), "")
        self.assertEqual(
            acceso.motivo(),
            "Conecta un directo o empieza un ensayo para iniciar una "
            "encuesta.")
        with mock.patch.object(
                encuesta_en_vivo, "iniciar") as iniciar, \
                mock.patch.object(
                    encuesta_en_vivo, "cerrar",
                    return_value="Cerrada.") as cerrar:
            acceso.iniciar({"pregunta": "¿Qué?"})
            self.assertEqual(acceso.cerrar(), "Cerrada.")
        iniciar.assert_called_once_with(frame, {"pregunta": "¿Qué?"})
        cerrar.assert_called_once_with(frame)

    def test_p5_pedido_que_empezo_y_no_termina_dice_que_sigue(self):
        entro = threading.Event()
        liberar = threading.Event()

        def lento(_pedido, _contexto, **_opciones):
            entro.set()
            liberar.wait(5)
            return {"ok": True, "parts": [{"text": "listo"}]}

        resultado = {}

        def correr():
            try:
                resultado["valor"] = gui_mcp._despachar(
                    {"tool": "status_get", "arguments": {}},
                    time.monotonic() + 1)
            finally:
                liberar.set()

        with mock.patch.object(gui_mcp.atender, "atender", lento):
            hilo = threading.Thread(target=correr)
            hilo.start()
            self._bombear_hasta(hilo)
        self.assertTrue(entro.is_set(), "el pedido no empezó")
        self.assertIsNotNone(resultado.get("valor"))
        self.assertIs(resultado["valor"]["ok"], False)
        texto = resultado["valor"]["parts"][0]["text"]
        self.assertIn("still", texto.lower())
        self.assertIn("status_get", texto)

    def test_p5_pedido_que_no_empezo_dice_que_se_reintente_y_no_lo_ejecuta(self):
        llamadas = []

        def espia(_pedido, _contexto, **_opciones):
            llamadas.append(True)
            return {"ok": True, "parts": [{"text": "no debía"}]}

        with mock.patch.object(gui_mcp.atender, "atender", espia):
            respuesta = gui_mcp._despachar(
                {"tool": "status_get", "arguments": {}},
                time.monotonic() - 1)
            marcador = threading.Event()
            wx.CallAfter(marcador.set)
            tope = time.monotonic() + 5
            while not marcador.is_set() and time.monotonic() < tope:
                self.app.Yield()
                time.sleep(0.01)
        self.assertTrue(marcador.is_set())
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("nothing was done", texto)
        self.assertIn("try again", texto)
        self.assertEqual(llamadas, [])

    def test_el_contexto_lleva_el_aplicador_de_ajustes(self):
        frame = self._ventana()
        capturado = {}

        def falso(_pedido, contexto, **_opciones):
            capturado.update(contexto)
            return {"ok": True, "parts": [{"text": "listo"}]}

        with mock.patch.object(gui_mcp.atender, "atender", falso):
            gui_mcp._atender(
                {"tool": "settings_list", "arguments": {}},
                time.monotonic() + 5, frame)
        self.assertTrue(callable(capturado["aplicar_ajuste"]))
        self.assertTrue(callable(capturado["leer_ajuste"]))
        self.assertIs(capturado["preferencias_abiertas"](), False)

    def test_el_contexto_lleva_la_ventana_de_interaccion_y_su_recarga(self):
        frame = SimpleNamespace(programador=mock.Mock())
        capturado = {}

        def falso(_pedido, contexto, **_opciones):
            capturado.update(contexto)
            return {"ok": True, "parts": [{"text": "listo"}]}

        with mock.patch.object(gui_mcp.atender, "atender", falso), \
                mock.patch.object(comando_interaccion, "abierta",
                                  return_value=True):
            gui_mcp._atender(
                {"tool": "interaction_list", "arguments": {}},
                time.monotonic() + 5, frame)
        self.assertIs(capturado["interaccion_abierta"](), True)
        with mock.patch.object(comando_interaccion.programados, "cargar",
                               return_value=[{"nombre": "a"}]) as cargar, \
                mock.patch.object(comando_interaccion.paths,
                                  "mensajes_programados",
                                  return_value="ruta"):
            capturado["recargar_programador"]()
        cargar.assert_called_once_with("ruta")
        frame.programador.recargar.assert_called_once_with([{"nombre": "a"}])

    def test_p3_settings_set_cambia_la_fuente_como_guardar(self):
        frame = self._ventana()
        apartes = (
            "_reconstruir_atajos_y_menu",
            "_aplicar_voz",
            "_aplicar_ajustes_de_voz",
            "_aplicar_reproductor",
            "_aplicar_musica",
            "_aplicar_recientes",
            "_aplicar_camara_atajos",
            "_aplicar_escena_atajos",
        )
        dobles = {nombre: mock.DEFAULT for nombre in apartes}
        resultado = {}

        def correr():
            try:
                resultado["valor"] = gui_mcp._despachar(
                    {"tool": "settings_set",
                     "arguments": {"key": "ui.tamanio_fuente_chat",
                                   "value": "18"}},
                    time.monotonic() + 10, frame=frame)
            except Exception as error:
                resultado["error"] = error

        with mock.patch.multiple(gui_aplicar_preferencias, **dobles), \
                mock.patch.object(encuadre_camara, "aplicar_preferencia"), \
                mock.patch.object(frame, "_actualizar_vigilante_obs"), \
                mock.patch.object(gui_mcp, "anunciar_con_sonido"), \
                mock.patch.object(gui, "anunciar"):
            hilo = threading.Thread(target=correr)
            hilo.start()
            self._bombear_hasta(hilo)
        self.assertNotIn("error", resultado, resultado.get("error"))
        respuesta = resultado["valor"]
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(frame._config["tamanio_fuente_chat"], 18)
        self.assertEqual(frame.lb_chat.GetFont().GetPointSize(), 18)
        self.assertIn(
            "tamanio_fuente_chat = 18",
            (self.datos / "config.ini").read_text(encoding="utf-8"))

    def _restaurar_sonidos(self):
        estado = {nombre: getattr(sound_player, nombre) for nombre in (
            "_eventos", "_tomas", "_selector", "_volumen", "_activo")}
        def restaurar():
            for nombre, valor in estado.items():
                setattr(sound_player, nombre, valor)
        self.addCleanup(restaurar)

    def test_checklist_set_por_la_puerta_calla_sonido_y_recarga(self):
        self._restaurar_sonidos()
        ruta = self.datos / "sounds.ini"
        ruta.write_text(
            "# comentario de sonidos\n[sonidos]\nactivar = false\n"
            "volumen = 0.7\ntema = suave\n# final\n", encoding="utf-8")
        sound_player.cargar(config.cargar_sonidos())
        self.assertIn("copiar", sound_player._eventos)
        self._ventana()
        puerto, clave = puerta.leer()
        resultado = {}

        def pedir():
            try:
                resultado["valor"] = _pedir(
                    puerto, clave, "checklist_set",
                    {"list": "sounds", "items": {"copiar": False}})
            except Exception as error:
                resultado["error"] = error

        with mock.patch.object(
                gui_mcp, "anunciar_con_sonido") as avisar:
            hilo = threading.Thread(target=pedir)
            hilo.start()
            self._bombear_hasta(hilo)
        self.assertNotIn("error", resultado, resultado.get("error"))
        respuesta = resultado["valor"]
        self.assertIs(respuesta["ok"], True)
        self.assertIn("copiar from on to off",
                      respuesta["parts"][0]["text"])
        texto = ruta.read_text(encoding="utf-8")
        self.assertIn("copiar =", texto)
        for linea in ("# comentario de sonidos", "activar = false",
                      "volumen = 0.7", "tema = suave", "# final"):
            self.assertIn(linea, texto)
        self.assertNotIn("copiar", sound_player._eventos)
        avisar.assert_called_once_with(
            "Una aplicación de IA cambió qué sonidos suenan.", "aviso")

    def test_checklist_set_estado_escribe_config_ini_y_actualiza_f2(self):
        ruta = self.datos / "config.ini"
        ruta.write_text(
            "# comentario de config\n[mcp]\nactivo = true\n"
            "solo_mirar = false\n[estado]\ntitulo = true\ncanal = true\n",
            encoding="utf-8")
        frame = self._ventana()
        frame._config["estado_toggles"] = {"estado", "titulo", "canal"}
        resultado = {}

        def correr():
            resultado["valor"] = gui_mcp._despachar(
                {"tool": "checklist_set",
                 "arguments": {
                     "list": "status_f2",
                     "items": {"canal": False, "titulo": False}}},
                time.monotonic() + 10, frame=frame)

        with mock.patch.object(gui_mcp, "anunciar_con_sonido") as avisar:
            hilo = threading.Thread(target=correr)
            hilo.start()
            self._bombear_hasta(hilo)
        respuesta = resultado["valor"]
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(frame._config["estado_toggles"], {"estado"})
        texto = ruta.read_text(encoding="utf-8")
        self.assertIn("# comentario de config", texto)
        self.assertIn("canal = false", texto)
        self.assertIn("titulo = false", texto)
        parser = config._mk_parser()
        parser.read(ruta, encoding="utf-8")
        activos = config._estado_toggles(parser)
        self.assertNotIn("canal", activos)
        self.assertNotIn("titulo", activos)
        self.assertIn("estado", activos)
        avisar.assert_called_once_with(
            "Una aplicación de IA cambió lo que dice F2.", "aviso")
        deshacer = json.loads(
            respuesta["parts"][0]["text"].split(
                "with: ", 1)[1].rstrip("."))
        self.assertEqual(deshacer["list"], "status_f2")
        self.assertEqual(deshacer["items"],
                         {"canal": True, "titulo": True})

    def test_checklist_set_vuelve_a_encender_un_sonido_callado(self):
        self._restaurar_sonidos()
        ruta = self.datos / "sounds.ini"
        ruta.write_text(
            "[sonidos]\nactivar = false\nvolumen = 0.7\ntema = default\n"
            "copiar =\nlisto =\n", encoding="utf-8")
        sound_player.cargar(config.cargar_sonidos())
        self.assertNotIn("copiar", sound_player._eventos)
        frame = self._ventana()
        with mock.patch.object(gui_mcp, "anunciar_con_sonido"):
            respuesta = gui_mcp._atender(
                {"tool": "checklist_set",
                 "arguments": {"list": "sounds", "items": {"copiar": True}}},
                time.monotonic() + 5, frame)
        self.assertIs(respuesta["ok"], True, respuesta)
        self.assertIn("copiar", sound_player._eventos)
        self.assertNotIn("listo", sound_player._eventos)
        self.assertEqual(
            gui_mcp.sonidos_ini.leer_silenciados(ruta), {"listo"})

    def test_checklist_set_falla_al_escribir_y_deja_la_memoria(self):
        self._restaurar_sonidos()
        ruta = self.datos / "sounds.ini"
        ruta.write_text(
            "[sonidos]\nactivar = false\nvolumen = 0.7\ntema = default\n",
            encoding="utf-8")
        sound_player.cargar(config.cargar_sonidos())
        frame = self._ventana()
        frame._config["estado_toggles"] = {"estado", "titulo"}
        with mock.patch.object(
                gui_mcp, "anunciar_con_sonido") as avisar, \
                mock.patch.object(
                    gui_mcp.sonidos_ini, "guardar_silenciados",
                    side_effect=OSError("disco lleno")):
            sonido = gui_mcp._atender(
                {"tool": "checklist_set",
                 "arguments": {
                     "list": "sounds", "items": {"copiar": False}}},
                time.monotonic() + 5, frame)
        self.assertIs(sonido["ok"], False)
        self.assertIn("disco lleno", sonido["parts"][0]["text"])
        self.assertIn("copiar", sound_player._eventos)
        avisar.assert_not_called()

        with mock.patch.object(
                gui_mcp, "anunciar_con_sonido") as avisar, \
                mock.patch.object(
                    gui_mcp.config, "guardar_opciones",
                    return_value=False):
            fallo = gui_mcp._atender(
                {"tool": "checklist_set",
                 "arguments": {
                     "list": "status_f2", "items": {"titulo": False}}},
                time.monotonic() + 5, frame)
        self.assertIs(fallo["ok"], False)
        self.assertIn("config.ini", fallo["parts"][0]["text"])
        self.assertEqual(
            frame._config["estado_toggles"], {"estado", "titulo"})
        avisar.assert_not_called()

    def test_settings_set_no_anuncia_preferencias_y_si_el_aviso_de_la_ia(self):
        frame = self._ventana()
        apartes = (
            "_reconstruir_atajos_y_menu",
            "_aplicar_voz",
            "_aplicar_ajustes_de_voz",
            "_aplicar_interfaz_y_vista",
            "_aplicar_reproductor",
            "_aplicar_musica",
            "_aplicar_recientes",
            "_aplicar_camara_atajos",
            "_aplicar_escena_atajos",
        )
        dobles = {nombre: mock.DEFAULT for nombre in apartes}
        resultado = {}

        def correr():
            resultado["valor"] = gui_mcp._despachar(
                {"tool": "settings_set",
                 "arguments": {"key": "ui.tamanio_fuente_chat",
                               "value": "18"}},
                time.monotonic() + 10, frame=frame)

        with mock.patch.multiple(gui_aplicar_preferencias, **dobles), \
                mock.patch.object(encuadre_camara, "aplicar_preferencia"), \
                mock.patch.object(frame, "_actualizar_vigilante_obs"), \
                mock.patch.object(gui, "anunciar") as anunciar, \
                mock.patch.object(gui_mcp, "anunciar_con_sonido") as avisar:
            hilo = threading.Thread(target=correr)
            hilo.start()
            self._bombear_hasta(hilo)
        self.assertIs(resultado["valor"]["ok"], True)
        anunciar.assert_not_called()
        avisar.assert_called_once_with(
            "Una aplicación de IA cambió Tamaño de letra del chat, en "
            "Interfaz, a 18.", "aviso")


if __name__ == "__main__":
    unittest.main()
