# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dobles de la cortina de pantalla de NVDA para el carril.

Mientras dura la entrada, la pantalla tiene puesto el efecto real de la
cortina, que la aplicación reconoce con la biblioteca Magnification, y el
comando de transmitir habla con un OBS inventado en memoria. El destino es
TikTok con un usuario inventado para que el comando llegue a la pregunta.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import threading
from contextlib import contextmanager

ESTADO = "cortina_captura_puesta"
SOLTAR = "cortina_captura_limpia"
DESTINO = "TikTok"
USUARIO = "usuario_inventado"
NOMBRE_CAPTURA = "Captura de pantalla"
PLAZO_LISTA_S = 10.0
PLAZO_CIERRE_S = 5.0
SUPERVISIONES = []
_SIN_ATRIBUTO = object()
_CAMBIOS = []
_RAIZ = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _EfectoDeColor(ctypes.Structure):
    _fields_ = [("transform", ctypes.c_float * 25)]


def _magnificacion():
    biblioteca = ctypes.WinDLL("Magnification.dll")
    biblioteca.MagInitialize.argtypes = []
    biblioteca.MagInitialize.restype = ctypes.c_bool
    biblioteca.MagSetFullscreenColorEffect.argtypes = [
        ctypes.POINTER(_EfectoDeColor)]
    biblioteca.MagSetFullscreenColorEffect.restype = ctypes.c_bool
    biblioteca.MagGetFullscreenColorEffect.argtypes = [
        ctypes.POINTER(_EfectoDeColor)]
    biblioteca.MagGetFullscreenColorEffect.restype = ctypes.c_bool
    return biblioteca


def _servir_cortina():
    """Pone la cortina en su proceso y la repone al cerrarse la entrada."""
    biblioteca = _magnificacion()
    if not biblioteca.MagInitialize():
        raise OSError("MagInitialize falló")
    actual = _EfectoDeColor()
    if not biblioteca.MagGetFullscreenColorEffect(ctypes.byref(actual)):
        raise OSError("MagGetFullscreenColorEffect falló")
    cortina = _EfectoDeColor()
    cortina.transform[24] = 1.0
    if not biblioteca.MagSetFullscreenColorEffect(ctypes.byref(cortina)):
        raise OSError("MagSetFullscreenColorEffect falló")
    sys.stdout.write("lista\n")
    sys.stdout.flush()
    sys.stdin.read()
    efecto = _EfectoDeColor()
    for indice, valor in enumerate(actual.transform):
        efecto.transform[indice] = valor
    if not biblioteca.MagSetFullscreenColorEffect(ctypes.byref(efecto)):
        raise OSError("MagSetFullscreenColorEffect falló")


def _motivo_de(proceso):
    if proceso.poll() is None:
        proceso.kill()
    try:
        proceso.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proceso.kill()
    try:
        texto = proceso.stderr.read().strip()
    except (OSError, ValueError):
        texto = ""
    if texto:
        return texto.splitlines()[-1]
    return f"terminó con código {proceso.returncode}"


def _poner_efecto():
    guion = (
        "import sys; sys.path.insert(0, sys.argv[1]); "
        "from qa.nvda import dobles_cortina; "
        "dobles_cortina._servir_cortina()")
    try:
        proceso = subprocess.Popen(
            [sys.executable, "-c", guion, _RAIZ],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as error:
        raise RuntimeError(
            f"No se pudo poner la cortina de pantalla: {error}") from error
    linea = []
    evento = threading.Event()

    def leer():
        try:
            linea.append(proceso.stdout.readline())
        finally:
            evento.set()

    threading.Thread(target=leer, daemon=True).start()
    if not evento.wait(PLAZO_LISTA_S):
        motivo = _motivo_de(proceso)
        raise RuntimeError(
            f"No se pudo poner la cortina de pantalla: no avisó en "
            f"{PLAZO_LISTA_S:.0f} s ({motivo})")
    if not linea or linea[0].strip() != "lista":
        motivo = _motivo_de(proceso)
        raise RuntimeError(f"No se pudo poner la cortina de pantalla: {motivo}")
    return proceso


def _cerrar_efecto(proceso):
    try:
        proceso.stdin.close()
    except (OSError, ValueError):
        pass
    try:
        proceso.wait(timeout=PLAZO_CIERRE_S)
    except subprocess.TimeoutExpired:
        proceso.kill()
        proceso.wait(timeout=PLAZO_CIERRE_S)


class ObsInventado:
    """OBS en memoria con una captura de pantalla en automático."""

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.pedidos = []
        self.ajustes = {NOMBRE_CAPTURA: {"method": 0}}
        self.perfil = DESTINO
        self.escena = "Escena"
        self.coleccion = DESTINO
        self.conectado = False

    def conectar(self, parada=None):
        self.conectado = True

    def cerrar(self):
        self.conectado = False

    def _respuesta_fija(self, tipo):
        if tipo == "GetProfileList":
            return {"profiles": [self.perfil],
                    "currentProfileName": self.perfil}
        if tipo == "GetSceneCollectionList":
            return {"sceneCollections": [self.coleccion],
                    "currentSceneCollectionName": self.coleccion}
        if tipo == "GetVideoSettings":
            return {"baseWidth": 720, "baseHeight": 1280,
                    "outputWidth": 720, "outputHeight": 1280}
        if tipo == "GetCurrentProgramScene":
            return {"currentProgramSceneName": self.escena}
        if tipo == "GetSceneList":
            return {"scenes": [{"sceneName": self.escena}]}
        if tipo == "GetSourceScreenshot":
            return {"imageData": ""}
        if tipo == "GetStreamServiceSettings":
            return {"streamServiceType": "rtmp_custom",
                    "streamServiceSettings": {
                        "server": "rtmp://inventado",
                        "key": "clave-inventada"}}
        if tipo == "GetStreamStatus":
            return {"outputActive": False, "outputDuration": 0,
                    "outputSkippedFrames": 0, "outputTotalFrames": 0,
                    "outputReconnecting": False}
        if tipo == "GetRecordStatus":
            return {"outputActive": False, "outputPaused": False,
                    "outputTimecode": "00:00:00"}
        if tipo == "GetReplayBufferStatus":
            return {"outputActive": False}
        if tipo == "GetProfileParameter":
            return {"parameterValue": "", "defaultParameterValue": ""}
        return None

    def _respuesta_escena(self, tipo, datos):
        if tipo == "GetSceneItemList":
            return {"sceneItems": [{
                "sourceName": NOMBRE_CAPTURA,
                "sceneItemId": 1,
                "sceneItemIndex": 0,
                "sceneItemEnabled": True,
                "sceneItemTransform": _transformacion(),
            }]}
        if tipo == "GetInputList":
            return {"inputs": [{"inputName": NOMBRE_CAPTURA,
                                "inputKind": "monitor_capture"}]}
        if tipo == "GetInputSettings":
            nombre = datos.get("inputName", "")
            return {"inputSettings": dict(self.ajustes.get(nombre, {}))}
        if tipo == "SetInputSettings":
            nombre = datos.get("inputName", "")
            cambios = dict(datos.get("inputSettings") or {})
            self.ajustes.setdefault(nombre, {}).update(cambios)
            return {}
        if tipo == "SetCurrentProfile":
            self.perfil = datos.get("profileName", self.perfil)
            return {}
        if tipo == "SetCurrentProgramScene":
            self.escena = datos.get("sceneName", self.escena)
            return {}
        return None

    def _respuesta(self, tipo, datos):
        respuesta = self._respuesta_fija(tipo)
        if respuesta is None:
            respuesta = self._respuesta_escena(tipo, datos)
        return respuesta if respuesta is not None else {}

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        self.pedidos.append((tipo, datos))
        return {"responseData": self._respuesta(tipo, datos)}


def _transformacion():
    return {
        "positionX": 0, "positionY": 0,
        "width": 720, "height": 1280,
        "sourceWidth": 720, "sourceHeight": 1280,
        "scaleX": 1, "scaleY": 1, "rotation": 0, "alignment": 5,
        "boundsType": "OBS_BOUNDS_NONE", "boundsAlignment": 0,
        "boundsWidth": 0, "boundsHeight": 0,
        "cropLeft": 0, "cropRight": 0, "cropTop": 0, "cropBottom": 0,
        "cropToBounds": False,
    }


OBS = ObsInventado()


@contextmanager
def _abierta_inventada(crear=None):
    OBS.conectar()
    try:
        yield OBS
    finally:
        OBS.cerrar()


def _reemplazar(modulo, nombre, valor):
    _CAMBIOS.append(("modulo", modulo, nombre, getattr(modulo, nombre)))
    setattr(modulo, nombre, valor)


def _reemplazar_atributo(objeto, nombre, valor):
    anterior = getattr(objeto, nombre, _SIN_ATRIBUTO)
    _CAMBIOS.append(("atributo", objeto, nombre, anterior))
    setattr(objeto, nombre, valor)


def _supervisar_inventado(accion, *_args, **_kwargs):
    SUPERVISIONES.append(accion)
    return False


def poner(ventana=None):
    """Pone la cortina y reemplaza lo necesario para llegar a la pregunta."""
    from guyrapu.obs import conexion_corta, obs_lanzador, obs_panel
    from guyrapu.restream import ganchos
    from guyrapu.ui import comando_directo, gui_elegir_destino, gui_transmitir

    _CAMBIOS.append(("cortina", _poner_efecto()))
    OBS.reiniciar()
    SUPERVISIONES.clear()
    _reemplazar(comando_directo, "GestorPanelObs",
                lambda: obs_panel.GestorPanelObs(cliente=OBS))
    _reemplazar(conexion_corta, "abierta", _abierta_inventada)
    _reemplazar(gui_elegir_destino, "pedir_destino",
                lambda *_args, **_kwargs: (DESTINO, USUARIO))
    _reemplazar(gui_transmitir, "guardar_destino_transmision",
                lambda _frame, destino: destino)
    _reemplazar(gui_transmitir, "guardar_usuario_tiktok",
                lambda _frame, _usuario: USUARIO)
    _reemplazar(ganchos, "cuenta_conectada",
                lambda *_args, **_kwargs: False)
    _reemplazar(obs_lanzador, "asegurar_obs",
                lambda *_args, **_kwargs: None)
    if ventana is not None:
        comando = getattr(ventana, "_comando_directo", None)
        if comando is not None and hasattr(comando, "_supervisar"):
            _reemplazar_atributo(comando, "_supervisar",
                                 _supervisar_inventado)


def devolver(_ventana=None):
    """Repone la pantalla y la aplicación en orden inverso."""
    while _CAMBIOS:
        cambio = _CAMBIOS.pop()
        if cambio[0] == "cortina":
            _cerrar_efecto(cambio[1])
            continue
        _tipo, objeto, nombre, anterior = cambio
        if anterior is _SIN_ATRIBUTO:
            delattr(objeto, nombre)
        else:
            setattr(objeto, nombre, anterior)


ESTADOS = {
    ESTADO: poner,
    SOLTAR: devolver,
}
