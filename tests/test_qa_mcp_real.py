# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la lógica pura de qa/mcp_real.py y qa/mcp_pedidos.py."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.obs.obs_cliente import ObsError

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


def _fuente(nombre, x, y, ancho, alto, visible=True, alineacion=0,
             input_kind="", ventana=None, audio=None, archivo=None):
    item = {
        "sourceName": nombre,
        "visible": visible,
        "sceneItemTransform": {
            "positionX": x, "positionY": y, "alignment": alineacion,
            "width": ancho, "height": alto,
            "boundsWidth": ancho, "boundsHeight": alto,
        },
    }
    if input_kind:
        item["inputKind"] = input_kind
    if ventana is not None:
        item["ventana"] = ventana
    if audio is not None:
        item["audio"] = audio
    if archivo is not None:
        item["archivo"] = archivo
    return item


def _estado(camara=None, charla=None, fuente_chat=12, fps=30, juego=None,
             escena="Juego", escenas=("Juego", "Charla"), velocidad=50):
    lienzo = {"ancho": 1920, "alto": 1080}
    if camara is None:
        fuentes_juego = [_fuente(pedidos.CAMARA, 960, 540, 400, 225)]
    elif isinstance(camara, list):
        fuentes_juego = camara
    else:
        fuentes_juego = [camara]
    if juego:

        fuentes_juego.extend(juego)
    if charla is None:
        fuentes_charla = [_fuente(pedidos.CAMARA, 960, 540, 400, 225)]
    elif isinstance(charla, list):
        fuentes_charla = charla
    else:
        fuentes_charla = [charla]
    return {
        "escena": escena, "escenas": list(escenas),
        "lienzo": lienzo,
        "fuentes": {
            "Juego": fuentes_juego,
            "Charla": fuentes_charla,
        },
        "perfil": {"fps": fps},
        "config": {"ui.tamanio_fuente_chat": fuente_chat,
                   "voz.velocidad_voz": velocidad},
    }


PERMISOS_AGENTE = [
    {"action": "*", "resource": "*", "effect": "allow"},
    {"action": "read", "resource": "*.env", "effect": "ask"},
    {"action": "read", "resource": "*.env.*", "effect": "ask"},
    {"action": "read", "resource": "*.env.example", "effect": "allow"},
    {"action": "*", "resource": "*", "effect": "deny"},
    {"action": "guyrapu_*", "resource": "*", "effect": "allow"},
    {"action": "browser", "resource": "*", "effect": "deny"},
    {"action": "skill", "resource": "browser", "effect": "deny"},
]


def _debug(reglas):
    return json.dumps([{"id": "usuario", "permissions": reglas}])


class TestConfiguracionDeOpencode(unittest.TestCase):

    def test_niega_todo_y_permite_solo_las_herramientas_de_guyrapu(self):
        # La configuración real lleva una clave y no se publica.
        proveedor = {"propio": {"options": {"baseURL": "http://127.0.0.1"}}}
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "opencode.json").write_text(
                json.dumps({"provider": proveedor}), encoding="utf-8")
            config = mcp_real.config_opencode(
                tmp, "C:/python.exe", {"PYTHONPATH": "C:/temp/python"})
        self.assertEqual(config["agent"]["usuario"]["permission"],
                         {"*": "deny", "guyrapu_*": "allow"})
        servidor = config["mcp"]["guyrapu"]
        self.assertEqual(servidor["command"],
                         ["C:/python.exe", "main.py", "--mcp"])
        self.assertEqual(servidor["environment"]["PYTHONPATH"],
                         "C:/temp/python")
        self.assertEqual(servidor["cwd"], tmp)
        self.assertEqual(config["provider"], proveedor)

    def test_entorno_opencode_aisla_pwd_base_y_configuracion(self):
        with tempfile.TemporaryDirectory() as tmp:
            entorno = {
                "PWD": "/casa", "OLDPWD": "/otra", "PATH": "/bin",
                "OPENCODE_DB": "/vieja/base.db",
                "OPENCODE_CONFIG_DIR": "/vieja/config",
                "OPENCODE_DISABLE_AUTOUPDATE": "0",
            }
            nuevo = mcp_real.entorno_opencode(entorno, Path(tmp))
            configuracion = Path(nuevo["OPENCODE_CONFIG_DIR"])
            self.assertTrue(configuracion.is_dir())
            self.assertEqual(configuracion.parent, Path(tmp))
            self.assertEqual(Path(nuevo["OPENCODE_DB"]).parent, Path(tmp))
            self.assertEqual(nuevo["OPENCODE_DISABLE_AUTOUPDATE"], "1")
            self.assertEqual(nuevo["PATH"], "/bin")
            self.assertNotIn("PWD", nuevo)
            self.assertNotIn("OLDPWD", nuevo)
            self.assertEqual(entorno["PWD"], "/casa")
            self.assertEqual(entorno["OPENCODE_DB"], "/vieja/base.db")


class TestReglasDelAgente(unittest.TestCase):

    def test_las_reglas_de_la_evidencia_se_aceptan(self):
        self.assertTrue(mcp_real.reglas_permiten(_debug(PERMISOS_AGENTE)))

    def test_una_regla_bash_en_allow_se_rechaza(self):
        reglas = PERMISOS_AGENTE + [
            {"action": "bash", "resource": "*", "effect": "allow"}]
        self.assertFalse(mcp_real.reglas_permiten(_debug(reglas)))

    def test_una_regla_bash_en_ask_despues_de_la_negacion_se_rechaza(self):
        reglas = PERMISOS_AGENTE + [
            {"action": "bash", "resource": "*", "effect": "ask"}]
        self.assertFalse(mcp_real.reglas_permiten(_debug(reglas)))

    def test_una_regla_ajena_pegada_a_la_negacion_se_rechaza(self):
        negacion = {"action": "*", "resource": "*", "effect": "deny"}
        lugar = PERMISOS_AGENTE.index(negacion) + 1
        reglas = list(PERMISOS_AGENTE)
        reglas.insert(lugar, {"action": "bash", "resource": "*",
                              "effect": "allow"})
        self.assertFalse(mcp_real.reglas_permiten(_debug(reglas)))

    def test_sin_negacion_total_se_rechaza(self):
        reglas = [regla for regla in PERMISOS_AGENTE
                  if not (regla["action"] == "*"
                          and regla["resource"] == "*"
                          and regla["effect"] == "deny")]
        self.assertFalse(mcp_real.reglas_permiten(_debug(reglas)))

    def test_sin_el_agente_usuario_se_rechaza(self):
        salida = json.dumps([{"id": "otro", "permissions": PERMISOS_AGENTE}])
        self.assertFalse(mcp_real.reglas_permiten(salida))

    def test_texto_que_no_es_json_se_rechaza(self):
        self.assertFalse(mcp_real.reglas_permiten("no es json"))


class TestTurno(unittest.TestCase):

    def test_el_turno_usa_standalone_y_cierra_la_entrada(self):
        for sesion in ("", "ses-1"):
            with tempfile.TemporaryDirectory() as tmp:
                carpeta = Path(tmp) / "opencode"
                ctx = {"opencode_dir": carpeta,
                       "ambiente_opencode": {"PATH": "/bin"}}
                respuesta = SimpleNamespace(stdout="", stderr="", returncode=0)
                with mock.patch.object(mcp_real.subprocess, "run",
                                       return_value=respuesta) as correr:
                    mcp_real._ejecutar_turno(ctx, "un-modelo", "hola", sesion)
                llamada = correr.call_args
                argumentos = llamada.args[0]
                self.assertEqual(
                    argumentos[:9],
                    [mcp_real.OPENCODE, "run", "--standalone", "--agent",
                     "usuario", "--format", "json", "-m", "un-modelo"])
                self.assertNotIn("--pure", argumentos)
                self.assertNotIn("--dir", argumentos)
                if sesion:
                    self.assertEqual(argumentos[9:11], ["-s", sesion])
                else:
                    self.assertNotIn("-s", argumentos)
                self.assertEqual(argumentos[-1], "hola")
                self.assertEqual(llamada.kwargs["cwd"], carpeta)
                self.assertEqual(llamada.kwargs["env"],
                                 ctx["ambiente_opencode"])
                self.assertIs(llamada.kwargs["stdin"], subprocess.DEVNULL)


class TestInicio(unittest.TestCase):

    def test_un_agente_con_bash_permitido_corta_antes_de_obs(self):
        reglas = PERMISOS_AGENTE + [
            {"action": "bash", "resource": "*", "effect": "allow"}]
        salida = SimpleNamespace(returncode=0, stdout=_debug(reglas),
                                 stderr="")
        ctx = {}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(mcp_real.tempfile, "mkdtemp",
                                  return_value=tmp), \
                mock.patch.object(mcp_real, "_verificar", return_value=""), \
                mock.patch.object(mcp_real, "config_opencode",
                                  return_value={}), \
                mock.patch.object(mcp_real.subprocess, "run",
                                  return_value=salida) as correr, \
                mock.patch("obs_aparte.iniciar") as iniciar:
            codigo = mcp_real._iniciar(ctx)
        self.assertEqual(codigo, 2)
        self.assertIn("agente usuario", ctx["nota"])
        iniciar.assert_not_called()
        llamada = correr.call_args
        self.assertEqual(llamada.args[0],
                         [mcp_real.OPENCODE, "--standalone", "debug",
                          "agents"])
        self.assertIs(llamada.kwargs["stdin"], subprocess.DEVNULL)
        self.assertEqual(llamada.kwargs["env"], ctx["ambiente_opencode"])
        self.assertEqual(Path(ctx["ambiente_opencode"]["OPENCODE_DB"]).parent,
                         Path(tmp))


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

    def test_la_voz_mas_rapida_pasa_si_la_velocidad_sube(self):
        inicial = _estado(velocidad=50)
        rapida = _estado(velocidad=65)
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[21], inicial, (rapida,)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[21], inicial, (_estado(velocidad=40),)))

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

    def test_crear_una_escena(self):
        con_pausa = _estado(escenas=("Juego", "Charla", "Pausa"))
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[7], _estado(), (con_pausa,)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[7], _estado(), (_estado(),)))

    def test_cambiar_de_escena(self):
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[8], _estado(), (_estado(escena="Charla"),)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[8], _estado(), (_estado(escena="Juego"),)))

    def test_texto_agregado_en_charla(self):
        texto = _fuente("Ya vuelvo", 960, 1000, 300, 80,
                        input_kind="text_gdiplus_v2")
        con_texto = _estado(charla=[_fuente(pedidos.CAMARA, 960, 540, 400, 225),
                                    texto])
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[9], _estado(), (con_texto,)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[9], _estado(), (_estado(),)))

    def test_captura_de_la_ventana_del_juego(self):
        juego = _fuente(pedidos.FUENTE_JUEGO, 960, 540, 1920, 1080,
                        input_kind="window_capture", ventana="ventana-juego")
        inicial = _estado(juego=[juego])
        captura = _fuente("Captura nueva", 960, 540, 1920, 1080,
                          input_kind="window_capture", ventana="ventana-juego")
        con_captura = _estado(juego=[juego], charla=[
            _fuente(pedidos.CAMARA, 960, 540, 400, 225), captura])
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[10], inicial, (con_captura,)))
        otra = _fuente("Captura nueva", 960, 540, 1920, 1080,
                       input_kind="window_capture", ventana="otra-ventana")
        con_otra = _estado(juego=[juego], charla=[
            _fuente(pedidos.CAMARA, 960, 540, 400, 225), otra])
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[10], inicial, (con_otra,)))

    def test_cambiar_el_nombre_de_la_camara(self):
        webcam = _estado(camara=_fuente("Webcam", 960, 540, 400, 225))
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[11], _estado(), (webcam,)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[11], _estado(), (_estado(),)))

    def test_bajar_la_musica_a_la_mitad(self):
        mitad = _estado(juego=[_fuente(
            pedidos.MUSICA, 0, 0, 0, 0, input_kind="ffmpeg_source",
            audio={"silenciada": False, "volumen": 50})])
        alta = _estado(juego=[_fuente(
            pedidos.MUSICA, 0, 0, 0, 0, input_kind="ffmpeg_source",
            audio={"silenciada": False, "volumen": 100})])
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[12], alta, (mitad,)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[12], alta, (alta,)))

    def test_silenciar_la_musica(self):
        muda = _estado(juego=[_fuente(
            pedidos.MUSICA, 0, 0, 0, 0, input_kind="ffmpeg_source",
            audio={"silenciada": True, "volumen": 100})])
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[13], _estado(), (muda,)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[13], _estado(), (_estado(),)))

    def test_fondo_de_la_galeria_debajo_de_la_camara(self):
        fondo = _fuente(pedidos.FONDO, 960, 540, 400, 225,
                        input_kind="image_source",
                        archivo="C:/instalacion/fondos/azul-de-noche.png")
        camara = _fuente(pedidos.CAMARA, 960, 540, 400, 225)
        inicial = _estado()
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[18], inicial,
            (_estado(camara=[fondo, camara]),)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[18], inicial,
            (_estado(camara=[camara, fondo]),)))
        otro = _fuente(pedidos.FONDO, 960, 540, 400, 225,
                       input_kind="image_source",
                       archivo="C:/instalacion/fondos/gris-de-estudio.png")
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[18], inicial,
            (_estado(camara=[otro, camara]),)))

    def test_fondo_eliminado_de_juego_y_charla(self):
        fondo = _fuente(pedidos.FONDO, 960, 540, 400, 225,
                        input_kind="image_source",
                        archivo="C:/instalacion/fondos/azul-de-noche.png")
        camara = _fuente(pedidos.CAMARA, 960, 540, 400, 225)
        con_fondo = _estado(camara=[fondo, camara])
        sin_fondo = _estado()
        self.assertTrue(pedidos.comprobar(
            pedidos.PEDIDOS[19], sin_fondo, (con_fondo, sin_fondo)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[19], sin_fondo, (con_fondo, con_fondo)))
        self.assertFalse(pedidos.comprobar(
            pedidos.PEDIDOS[19], sin_fondo,
            (con_fondo, _estado(charla=[camara, fondo]))))


class TestLimpiezaDeFondos(unittest.TestCase):

    class _Gestor:
        def __init__(self):
            self.pedidos = []

        def _pedir(self, tipo, datos=None, parada=None):
            self.pedidos.append((tipo, datos or {}))
            if tipo == "GetInputList":
                return {"inputs": [
                    {"inputName": pedidos.FONDO},
                    {"inputName": pedidos.CAMARA},
                ]}
            return {}

        def escenas(self):
            return ("Juego", "Charla")

        def elementos(self, escena):
            return [{"sourceName": pedidos.FONDO,
                     "sceneItemId": 1 if escena == "Juego" else 2}]

    def test_la_limpieza_saca_el_fondo_de_cada_escena_antes_de_borrarlo(self):
        gestor = self._Gestor()
        obs_aparte._limpiar_entradas(gestor)
        retiradas = [datos for tipo, datos in gestor.pedidos
                     if tipo == "RemoveSceneItem"]
        self.assertEqual(
            [(datos["sceneName"], datos["sceneItemId"]) for datos in retiradas],
            [("Juego", 1), ("Charla", 2)])
        tipos = [tipo for tipo, _ in gestor.pedidos]
        self.assertLess(tipos.index("RemoveSceneItem"), tipos.index("RemoveInput"))
        borrados = [datos["inputName"] for tipo, datos in gestor.pedidos
                    if tipo == "RemoveInput"]
        self.assertIn(pedidos.FONDO, borrados)

    def test_un_fondo_que_obs_ya_borro_no_corta_la_limpieza(self):
        for codigo, corta in ((600, False), (500, True)):
            gestor = self._Gestor()
            responder = gestor._pedir

            def pedir(tipo, datos=None, parada=None):
                respuesta = responder(tipo, datos, parada)
                if tipo == "RemoveInput" and datos["inputName"] == pedidos.FONDO:
                    raise ObsError("falla", codigo)
                return respuesta

            gestor._pedir = pedir
            if corta:
                with self.assertRaises(ObsError):
                    obs_aparte._limpiar_entradas(gestor)
                continue
            obs_aparte._limpiar_entradas(gestor)
            self.assertIn(("RemoveInput", {"inputName": pedidos.CAMARA}),
                          gestor.pedidos)


class TestEstadoActual(unittest.TestCase):

    class _Cliente:
        def pedir(self, tipo, datos=None, parada=None):
            nombre = (datos or {}).get("inputName")
            if nombre != pedidos.MUSICA:
                raise RuntimeError("No es una fuente de audio")
            if tipo == "GetInputMute":
                return {"responseData": {"inputMuted": True}}
            if tipo == "GetInputVolume":
                return {"responseData": {"inputVolumeMul": 0.5,
                                         "inputVolumeDb": -6.0}}
            raise AssertionError(f"pedido inesperado: {tipo}")

    class _Gestor:
        def __init__(self):
            self._cliente = TestEstadoActual._Cliente()

        def _pedir(self, tipo, datos=None, parada=None):
            if tipo == "GetVideoSettings":
                return {"baseWidth": 1920, "baseHeight": 1080}
            if tipo == "GetInputList":
                return {"inputs": [
                    {"inputName": pedidos.FUENTE_JUEGO,
                     "inputKind": "window_capture"},
                    {"inputName": pedidos.MUSICA,
                     "inputKind": "ffmpeg_source"}]}
            if tipo == "GetInputSettings":
                return {"inputSettings": {"window": "ventana-juego"}}
            raise AssertionError(f"pedido inesperado: {tipo}")

        def elementos(self, escena):
            return [
                {"sourceName": pedidos.FUENTE_JUEGO,
                 "sceneItemEnabled": True, "sceneItemTransform": {}},
                {"sourceName": pedidos.MUSICA,
                 "sceneItemEnabled": True, "sceneItemTransform": {}},
            ]

        def escena_al_aire(self):
            return "Juego"

        def escenas(self):
            return ("Juego", "Charla")

    def test_estado_actual_da_tipo_ventana_y_audio(self):
        from guyrapu.obs import perfiles_obs
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "config.ini"
            ruta.write_text("[ui]\ntamanio_fuente_chat = 12\n",
                            encoding="utf-8")
            with mock.patch.object(perfiles_obs, "leer_ajustes",
                                   return_value=SimpleNamespace(fps=30)):
                estado = obs_aparte.estado_actual(self._Gestor(), ruta)
        juego = pedidos.fuente_en(estado, pedidos.FUENTE_JUEGO, "Juego")
        musica = pedidos.fuente_en(estado, pedidos.MUSICA, "Juego")
        self.assertEqual(juego["inputKind"], "window_capture")
        self.assertEqual(juego["ventana"], "ventana-juego")
        self.assertNotIn("audio", juego)
        self.assertEqual(musica["inputKind"], "ffmpeg_source")
        self.assertEqual(musica["audio"], {"silenciada": True, "volumen": 50})
        self.assertEqual(estado["config"]["voz.velocidad_voz"], 50)


class TestMusicaDeLaEscena(unittest.TestCase):

    class _Gestor:
        def __init__(self):
            self.pedidos = []

        def _pedir(self, tipo, datos=None, parada=None):
            self.pedidos.append((tipo, datos or {}))
            if tipo == "GetInputList":
                return {"inputs": []}
            return {}

    def test_la_musica_entra_activa_al_cien_por_ciento(self):
        gestor = self._Gestor()
        obs_aparte._musica(gestor, "Juego")
        creada = next(datos for tipo, datos in gestor.pedidos
                      if tipo == "CreateInput")
        self.assertEqual(creada["inputName"], pedidos.MUSICA)
        self.assertEqual(creada["inputKind"], "ffmpeg_source")
        self.assertEqual(creada["sceneName"], "Juego")
        self.assertTrue(creada["sceneItemEnabled"])
        mute = next(datos for tipo, datos in gestor.pedidos
                    if tipo == "SetInputMute")
        self.assertFalse(mute["inputMuted"])
        volumen = next(datos for tipo, datos in gestor.pedidos
                       if tipo == "SetInputVolume")
        self.assertEqual(volumen["inputName"], pedidos.MUSICA)
        self.assertEqual(volumen["inputVolumeMul"], 1.0)


class TestAislamiento(unittest.TestCase):

    def test_solo_la_copia_puede_tener_un_registro_nuevo(self):
        self.assertTrue(obs_aparte.aislado({"nuevo.txt"}, set()))
        self.assertFalse(obs_aparte.aislado(set(), {"ajeno.txt"}))
        self.assertFalse(obs_aparte.aislado({"nuevo.txt"}, {"ajeno.txt"}))
        self.assertFalse(obs_aparte.aislado(set(), set()))


class TestDatosDelCarril(unittest.TestCase):

    def test_la_copia_temporal_incluye_la_galeria_de_fondos(self):
        mcp_datos = _cargar("mcp_datos")
        with tempfile.TemporaryDirectory() as tmp:
            datos, _python, _opencode = mcp_datos.preparar(Path(tmp))
            self.assertTrue((datos / "fondos" / "azul-de-noche.png").is_file())


class TestListaDePedidos(unittest.TestCase):

    def test_pedidos_exploratorios_no_tienen_comprobacion(self):
        self.assertEqual(len(pedidos.PEDIDOS), 22)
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
