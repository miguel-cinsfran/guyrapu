# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la lógica pura de qa/mcp_real.py y qa/mcp_pedidos.py."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre):
    ruta = RAIZ / "qa" / (nombre + ".py")
    espec = importlib.util.spec_from_file_location("qa_" + nombre, ruta)
    modulo = importlib.util.module_from_spec(espec)
    sys.modules[espec.name] = modulo
    espec.loader.exec_module(modulo)
    return modulo


mcp_real = _cargar("mcp_real")
pedidos = _cargar("mcp_pedidos")
obs_aparte = _cargar("obs_aparte")


def _fuente(nombre, x, y, ancho, alto, visible=True, alineacion=0):
    return {
        "sourceName": nombre,
        "visible": visible,
        "sceneItemTransform": {
            "positionX": x, "positionY": y, "alignment": alineacion,
            "width": ancho, "height": alto,
            "boundsWidth": ancho, "boundsHeight": alto,
        },
    }


def _estado(camara=None, charla=None, fuente_chat=12, fps=30):
    lienzo = {"ancho": 1920, "alto": 1080}
    return {
        "escena": "Juego", "escenas": ["Juego", "Charla"],
        "lienzo": lienzo,
        "fuentes": {
            "Juego": [_fuente(pedidos.CAMARA, 960, 540, 400, 225)
                      if camara is None else camara],
            "Charla": [_fuente(pedidos.CAMARA, 960, 540, 400, 225)
                       if charla is None else charla],
        },
        "perfil": {"fps": fps},
        "config": {"ui.tamanio_fuente_chat": fuente_chat},
    }


def _debug(permisos):
    base = [
        {"permission": "bash", "action": "allow", "pattern": "*"},
        {"permission": "*", "action": "deny", "pattern": "*"},
    ]
    reglas = base + [
        {"permission": clave, "action": valor, "pattern": "*"}
        for clave, valor in permisos.items()]
    reglas.append({"permission": "external_directory", "action": "allow",
                   "pattern": "C:\\tool-output\\*"})
    return json.dumps({"permission": reglas})


class TestConfiguracionDeOpencode(unittest.TestCase):

    def test_niega_todo_y_permite_solo_las_herramientas_de_guyrapu(self):
        config = mcp_real.config_opencode(
            RAIZ, "C:/python.exe", {"PYTHONPATH": "C:/temp/python"})
        self.assertEqual(config["agent"]["usuario"]["permission"],
                         {"*": "deny", "guyrapu_*": "allow"})
        servidor = config["mcp"]["guyrapu"]
        self.assertEqual(servidor["command"],
                         ["C:/python.exe", "main.py", "--mcp"])
        self.assertEqual(servidor["environment"]["PYTHONPATH"],
                         "C:/temp/python")
        propio = json.loads(
            (RAIZ / "opencode.json").read_text(encoding="utf-8"))
        self.assertEqual(config["provider"], propio["provider"])

    def test_entorno_opencode_no_tiene_pwd_ni_oldpwd(self):
        entorno = {"PWD": "/casa", "OLDPWD": "/otra", "PATH": "/bin"}
        self.assertEqual(mcp_real.entorno_opencode(entorno), {"PATH": "/bin"})
        self.assertEqual(entorno["PWD"], "/casa")


class TestReglasDelAgente(unittest.TestCase):

    def test_las_reglas_de_la_configuracion_dejan_fuera_bash(self):
        config = mcp_real.config_opencode(RAIZ, "python", {})
        permisos = config["agent"]["usuario"]["permission"]
        self.assertTrue(mcp_real.reglas_permiten(_debug(permisos)))

    def test_una_regla_bash_en_allow_se_rechaza(self):
        permisos = {"*": "deny", "guyrapu_*": "allow", "bash": "allow"}
        self.assertFalse(mcp_real.reglas_permiten(_debug(permisos)))


class TestEventosDeOpencode(unittest.TestCase):

    def test_llamadas_errores_texto_tokens_y_costo(self):
        lineas = [
            json.dumps({"type": "tool_use", "sessionID": "ses-1", "part": {
                "tool": "guyrapu_settings_set",
                "state": {"input": {"key": "ui.tamanio_fuente_chat"},
                          "output": "Antes: 12"}}}),
            json.dumps({"type": "tool_use", "sessionID": "ses-1", "part": {
                "tool": "guyrapu_scene_get",
                "state": {"input": {}, "error": "sin escena"}}}),
            json.dumps({"type": "text", "sessionID": "ses-1", "part": {
                "text": "Listo."}}),
            json.dumps({"type": "step_finish", "sessionID": "ses-1", "part": {
                "tokens": {"input": 100, "output": 20}, "cost": 0.0012}}),
        ]
        leido = mcp_real.leer_eventos(lineas)
        self.assertEqual(leido["sesion"], "ses-1")
        self.assertEqual(leido["llamadas"], [
            {"herramienta": "guyrapu_settings_set",
             "argumentos": {"key": "ui.tamanio_fuente_chat"},
             "respuesta": "Antes: 12"},
            {"herramienta": "guyrapu_scene_get",
             "argumentos": {}, "respuesta": ""}])
        self.assertEqual(leido["errores"], ["sin escena"])
        self.assertEqual(leido["texto"], "Listo.")
        self.assertEqual(leido["tokens"], {"input": 100, "output": 20})
        self.assertEqual(leido["costo"], 0.0012)


class TestComprobaciones(unittest.TestCase):

    def test_el_centro_respeta_las_mascaras_de_obs(self):
        centro = pedidos.centro
        self.assertEqual(
            centro(_fuente(pedidos.CAMARA, 800, 450, 960, 540)), (800, 450))
        self.assertEqual(
            centro(_fuente(pedidos.CAMARA, 100, 100, 200, 100, alineacion=5)),
            (200, 150))
        self.assertEqual(
            centro(_fuente(pedidos.CAMARA, 1500, 800, 200, 100, alineacion=10)),
            (1400, 750))

    def test_letra_del_chat_crece_y_vuelve_a_su_valor(self):
        inicial = _estado(fuente_chat=12)
        mayor = _estado(fuente_chat=18)
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[0], inicial, (mayor, _estado(fuente_chat=12))))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[0], inicial, (_estado(fuente_chat=12), mayor)))

    def test_la_camara_chica_se_mide_por_lo_dibujado(self):
        transformacion = {
            "alignment": 10, "boundsAlignment": 0,
            "boundsType": "OBS_BOUNDS_NONE",
            "boundsWidth": 960.0, "boundsHeight": 540.0,
            "width": 320.0, "height": 180.0,
            "sourceWidth": 640.0, "sourceHeight": 360.0,
            "scaleX": 0.5, "scaleY": 0.5,
            "positionX": 1568.0, "positionY": 882.0,
        }
        item = {"sourceName": pedidos.CAMARA, "visible": True,
                "sceneItemTransform": transformacion}
        estado = _estado(camara=item)
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[2], _estado(), (estado,)))

    def test_camara_pequena_abajo_a_la_derecha(self):
        inicial = _estado()
        querido = _estado(camara=_fuente(pedidos.CAMARA, 1500, 850, 300, 169))
        self.assertTrue(pedidos.comprobar(pedidos.PEDIDOS[2], inicial,
                                          (querido,)))
        izquierda = _estado(camara=_fuente(pedidos.CAMARA, 300, 850, 300, 169))
        self.assertFalse(pedidos.comprobar(pedidos.PEDIDOS[2], inicial,
                                           (izquierda,)))
        ancha = _estado(camara=_fuente(pedidos.CAMARA, 1500, 850, 800, 169))
        self.assertFalse(pedidos.comprobar(pedidos.PEDIDOS[2], inicial,
                                           (ancha,)))

    def test_ocultar_la_camara_y_deshacer(self):
        oculta = _estado(camara=_fuente(pedidos.CAMARA, 960, 540, 400, 225,
                                        visible=False))
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[3], _estado(), (oculta, _estado())))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[3], _estado(), (_estado(), oculta)))

    def test_camara_grande_en_la_escena_de_charla(self):
        grande = _estado(charla=_fuente(pedidos.CAMARA, 960, 540, 1500, 900))
        self.assertTrue(pedidos.comprobar(pedidos.PEDIDOS[4], _estado(),
                                          (grande,)))
        self.assertFalse(pedidos.comprobar(pedidos.PEDIDOS[4], _estado(),
                                           (_estado(),)))

    def test_disposicion_guardada_y_restaurada(self):
        inicial = _estado()
        movida = _estado(camara=_fuente(pedidos.CAMARA, 200, 200, 400, 225))
        self.assertTrue(pedidos.comprobar(pedidos.PEDIDOS[5], inicial,
                                          (movida, inicial)))
        self.assertFalse(pedidos.comprobar(pedidos.PEDIDOS[5], inicial,
                                           (movida, movida)))

    def test_fotogramas_por_segundo(self):
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[6], _estado(fps=24), (_estado(fps=30),)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[6], _estado(fps=24), (_estado(fps=24),)))


class TestAislamiento(unittest.TestCase):

    def test_solo_la_copia_puede_tener_un_registro_nuevo(self):
        self.assertTrue(obs_aparte.aislado({"nuevo.txt"}, set()))
        self.assertFalse(obs_aparte.aislado(set(), {"ajeno.txt"}))
        self.assertFalse(obs_aparte.aislado({"nuevo.txt"}, {"ajeno.txt"}))
        self.assertFalse(obs_aparte.aislado(set(), set()))


class TestListaDePedidos(unittest.TestCase):

    def test_pedidos_exploratorios_no_tienen_comprobacion(self):
        self.assertEqual(len(pedidos.PEDIDOS), 10)
        nombres = [pedido.nombre for pedido in pedidos.PEDIDOS]
        self.assertEqual(len(nombres), len(set(nombres)))
        for pedido in pedidos.PEDIDOS:
            self.assertTrue(pedido.turnos)
            self.assertTrue(pedido.estado)
            if "exploratorio" in pedido.nombre:
                self.assertIsNone(pedido.comprueba)
            else:
                self.assertTrue(callable(pedido.comprueba))


class TestInforme(unittest.TestCase):

    def test_informe_lleva_fecha_modelo_resumen_y_costo(self):
        texto = mcp_real.informe({
            "fecha": "2026-12-05 10:00", "modelo": "un-modelo",
            "version": "1.19.6",
            "corridas": [{"nombre": "letra", "corrida": 1,
                          "resultado": "aprobado", "llamadas": [],
                          "errores": [], "texto": "Hecho", "segundos": 9,
                          "tokens": {}, "costo": 0.001}],
            "resumen": ["letra: 1/1"], "costo": 0.001,
        })
        self.assertIn("2026-12-05 10:00", texto)
        self.assertIn("un-modelo", texto)
        self.assertIn("1.19.6", texto)
        self.assertIn("aprobado", texto)
        self.assertIn("letra: 1/1", texto)
        self.assertIn("Costo total: 0.001", texto)


if __name__ == "__main__":
    unittest.main()
