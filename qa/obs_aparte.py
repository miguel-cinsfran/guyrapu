# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""OBS de prueba aparte, con su configuración y su websocket en el puerto 4466.

Copia la instalación con enlaces duros bajo `%LOCALAPPDATA%\\guyrapu-qa`, la
arranca en modo portátil sin tocar el OBS del dueño, arma las escenas conocidas
por websocket y lo cierra por árbol de procesos cuando termina la corrida.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from mcp_pedidos import APLICACION, CAMARA as FUENTE_CAMARA
from mcp_pedidos import MUSICA, PREFIJO_FONDO

ORIGEN = Path("C:/Program Files/obs-studio")
LOCAL = Path(os.environ.get("LOCALAPPDATA")
             or Path.home() / "AppData" / "Local")
DESTINO = LOCAL / "guyrapu-qa" / "obs-portatil"
PUERTO = 4466
ARGUMENTOS = ("--portable", "--multi", "--minimize-to-tray",
              "--disable-updater", "--disable-shutdown-check")
JUEGO = "Juego"
CHARLA = "Charla"
CAMARA = "Cámara de prueba"
FUENTE_JUEGO = "Guyrapu QA juego"
COLOR_CAMARA = "00C000"
COLOR_JUEGO = "C000C0"
PANEL = "Chat en el vídeo"


def version_instalada(origen=ORIGEN):
    """La versión del ejecutable instalado, o sus fecha y tamaño."""
    exe = Path(origen) / "bin" / "64bit" / "obs64.exe"
    if not exe.is_file():
        return ""
    try:
        import win32api
        datos = win32api.GetFileVersionInfo(str(exe), "\\")
        alta, baja = datos["FileVersionMS"], datos["FileVersionLS"]
        return "{}.{}.{}.{}".format(
            alta >> 16, alta & 0xffff, baja >> 16, baja & 0xffff)
    except Exception:
        estado = exe.stat()
        return f"{estado.st_size}-{estado.st_mtime_ns}"


def copiar_enlaces(origen, destino):
    """Copia los archivos como enlaces duros, sin la configuración."""
    origen, destino = Path(origen), Path(destino)
    cantidad = 0
    for fuente in origen.rglob("*"):
        relativa = fuente.relative_to(origen)
        if relativa.parts and relativa.parts[0] == "config":
            continue
        destino_archivo = destino / relativa
        if fuente.is_dir():
            destino_archivo.mkdir(parents=True, exist_ok=True)
            continue
        destino_archivo.parent.mkdir(parents=True, exist_ok=True)
        if destino_archivo.exists() or destino_archivo.is_symlink():
            destino_archivo.unlink()
        try:
            os.link(fuente, destino_archivo)
        except OSError:
            shutil.copy2(fuente, destino_archivo)
        cantidad += 1
    return cantidad


def asegurar_copia(origen=ORIGEN, destino=DESTINO):
    """Rehace la copia si la versión instalada cambió."""
    version = version_instalada(origen)
    if not version:
        raise RuntimeError(f"no está el OBS en {origen}")
    sello = destino / ".guyrapu-version"
    if sello.is_file() and sello.read_text(encoding="utf-8") == version:
        return destino
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True, exist_ok=True)
    copiar_enlaces(origen, destino)
    sello.write_text(version, encoding="utf-8")
    return destino


def carpeta_config(destino=DESTINO):
    """La raíz de configuración que OBS usa en modo portátil."""
    return Path(destino) / "config"


def carpeta_logs(destino=DESTINO):
    """Los registros de la copia portátil."""
    return carpeta_config(destino) / "obs-studio" / "logs"


def logs_del_dueno():
    """Los registros que el OBS del dueño escribe en AppData."""
    base = Path(os.environ.get("APPDATA")
                or Path.home() / "AppData" / "Roaming")
    return base / "obs-studio" / "logs"


def aislado(nuevos_copia, nuevos_appdata):
    """El arranque escribió su registro en la copia y no en AppData."""
    return bool(nuevos_copia) and not nuevos_appdata


def _nombres(carpeta):
    try:
        return {ruta.name for ruta in Path(carpeta).iterdir() if ruta.is_file()}
    except OSError:
        return set()


def ruta_config(destino=DESTINO):
    """El archivo de ajustes del websocket dentro de la copia portátil."""
    return (carpeta_config(destino) / "obs-studio" / "plugin_config"
            / "obs-websocket" / "config.json")


def asegurar_config(destino=DESTINO):
    """Prende el websocket en 4466 sin contraseña y marca el modo portátil."""
    destino = Path(destino)
    # OBS busca la marca junto al ejecutable, no en la raíz de la copia.
    marca = destino / "bin" / "64bit" / "portable_mode.txt"
    marca.parent.mkdir(parents=True, exist_ok=True)
    marca.write_text("", encoding="utf-8")
    ajustes = {"server_enabled": True, "server_port": PUERTO,
               "server_password": "", "auth_required": False}
    config = ruta_config(destino)
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps(ajustes, ensure_ascii=False), encoding="utf-8")
    return config


def iniciar(destino=DESTINO, plazo=30):
    """Arranca la copia portátil; devuelve (proceso, problema de aislamiento)."""
    destino = asegurar_copia(destino=destino)
    asegurar_config(destino)
    copia, dueno = carpeta_logs(destino), logs_del_dueno()
    antes_copia, antes_dueno = _nombres(copia), _nombres(dueno)
    exe = destino / "bin" / "64bit" / "obs64.exe"
    proceso = subprocess.Popen([str(exe), *ARGUMENTOS], cwd=str(exe.parent))
    fin = time.monotonic() + plazo
    while time.monotonic() < fin:
        nuevas_copia = _nombres(copia) - antes_copia
        nuevas_dueno = _nombres(dueno) - antes_dueno
        if nuevas_dueno:
            detener(proceso)
            return (None, "el OBS de prueba escribió en %APPDATA% y no está "
                         "aislado")
        if aislado(nuevas_copia, nuevas_dueno):
            return (proceso, "")
        time.sleep(1)
    detener(proceso)
    return (None, "el OBS de prueba no escribió su registro en la copia")


def detener(proceso):
    """Mata el árbol de procesos del OBS de prueba, nunca el del dueño."""
    if proceso is None or proceso.poll() is not None:
        return
    subprocess.run(["taskkill", "/PID", str(proceso.pid), "/T", "/F"],
                   capture_output=True, text=True)
    try:
        proceso.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proceso.kill()


def conectar(destino=DESTINO, plazo=30):
    """Gestor conectado al websocket de la copia, no al del dueño."""
    from guyrapu.obs import obs_cliente
    from guyrapu.obs.obs_panel import GestorPanelObs
    ajustes = obs_cliente.AjustesObs(puerto=PUERTO)
    gestor = GestorPanelObs(cliente=obs_cliente.ClienteObs(ajustes))
    fin = time.monotonic() + plazo
    while True:
        try:
            gestor.conectar()
            return gestor
        except Exception:
            if time.monotonic() >= fin:
                gestor.cerrar()
                raise
            time.sleep(1)


def _valores_ventanas(gestor, plazo=15):
    """Valor `window` de OBS para las dos ventanas de color, por título."""
    fin = time.monotonic() + plazo
    while True:
        opciones = []
        try:
            opciones, _ = gestor.ventanas(JUEGO)
        except Exception:
            opciones = []
        valores = {}
        for legible, valor in opciones or ():
            for titulo in (CAMARA, APLICACION):
                if titulo in (legible or "") or titulo in (valor or ""):
                    valores[titulo] = valor
        if len(valores) == 2 or time.monotonic() >= fin:
            return valores
        time.sleep(1)


def _colocar(gestor, escena, nombre, x, y, ancho, alto):
    """Centra y escala una fuente de la escena de prueba."""
    for item in gestor.elementos(escena):
        if item.get("sourceName") != nombre:
            continue
        gestor._pedir("SetSceneItemTransform", {
            "sceneName": escena, "sceneItemId": item.get("sceneItemId"),
            "sceneItemTransform": {
                "positionX": x, "positionY": y, "alignment": 0,
                "boundsType": "OBS_BOUNDS_SCALE_INNER",
                "boundsAlignment": 0,
                "boundsWidth": ancho, "boundsHeight": alto}})
        return


def _captura(gestor, escena, nombre, valor, x, y, ancho, alto):
    entradas = {entrada.get("inputName") for entrada in
                gestor._pedir("GetInputList").get("inputs", ()) or ()}
    if nombre in entradas:
        gestor._pedir("CreateSceneItem", {
            "sceneName": escena, "sourceName": nombre})
    else:
        gestor._pedir("CreateInput", {
            "sceneName": escena, "inputName": nombre,
            "inputKind": "window_capture",
            "inputSettings": {"window": valor},
            "sceneItemEnabled": True})
    gestor.al_frente(escena, fuente=nombre)
    _colocar(gestor, escena, nombre, x, y, ancho, alto)


def _borrar_entrada(gestor, nombre):
    """OBS ya borró sola la fuente que se quitó de su última escena."""
    from guyrapu.obs import obs_cliente
    try:
        gestor._pedir("RemoveInput", {"inputName": nombre})
    except obs_cliente.ObsError as error:
        if str(error.codigo) != "600":
            raise


def _limpiar_entradas(gestor):
    """Quita las entradas de la corrida anterior, que OBS conserva."""
    entradas = gestor._pedir("GetInputList").get("inputs", ()) or ()
    nombres = {entrada.get("inputName") for entrada in entradas}
    for entrada in entradas:
        nombre = entrada.get("inputName", "")
        if not nombre.startswith(PREFIJO_FONDO):
            continue
        for escena in gestor.escenas():
            for elemento in gestor.elementos(escena):
                if elemento.get("sourceName") == nombre:
                    gestor._pedir("RemoveSceneItem", {
                        "sceneName": escena,
                        "sceneItemId": elemento.get("sceneItemId")})
        _borrar_entrada(gestor, nombre)
    for nombre in (FUENTE_CAMARA, FUENTE_JUEGO, PANEL, MUSICA):
        if nombre in nombres:
            gestor._pedir("RemoveInput", {"inputName": nombre})


def _musica(gestor, escena):
    """Un archivo multimedia vacío como fuente de audio, activa y al 100 %."""
    entradas = {entrada.get("inputName") for entrada in
                gestor._pedir("GetInputList").get("inputs", ()) or ()}
    if MUSICA in entradas:
        gestor._pedir("CreateSceneItem", {
            "sceneName": escena, "sourceName": MUSICA})
    else:
        gestor._pedir("CreateInput", {
            "sceneName": escena, "inputName": MUSICA,
            "inputKind": "ffmpeg_source",
            "inputSettings": {"is_local_file": True, "local_file": ""},
            "sceneItemEnabled": True})
    gestor._pedir("SetInputMute", {"inputName": MUSICA, "inputMuted": False})
    gestor._pedir("SetInputVolume", {"inputName": MUSICA,
                                     "inputVolumeMul": 1.0})


def _fijar_fps(gestor, fps):
    video = gestor._pedir("GetVideoSettings") or {}
    gestor._pedir("SetVideoSettings", {
        "baseWidth": video.get("baseWidth", 1600),
        "baseHeight": video.get("baseHeight", 900),
        "outputWidth": video.get("outputWidth", 1280),
        "outputHeight": video.get("outputHeight", 720),
        "fpsNumerator": fps, "fpsDenominator": 1})


def preparar_estado(gestor, nombre=JUEGO):
    """Deja las dos escenas conocidas, sin fuentes del usuario."""
    _limpiar_entradas(gestor)
    for escena in gestor.escenas():
        gestor._pedir("RemoveScene", {"sceneName": escena})
    for escena in (JUEGO, CHARLA):
        gestor._pedir("CreateScene", {"sceneName": escena})
    gestor.poner_escena_al_aire(CHARLA if nombre == CHARLA else JUEGO)
    _fijar_fps(gestor, 60)
    valores = _valores_ventanas(gestor)
    if len(valores) != 2:
        raise RuntimeError("OBS no ve las dos ventanas de color de la prueba")
    video = gestor._pedir("GetVideoSettings") or {}
    ancho, alto = video.get("baseWidth", 1600), video.get("baseHeight", 900)
    camara_ancho = round(ancho * 0.6)
    for escena in (JUEGO, CHARLA):
        _captura(gestor, escena, FUENTE_JUEGO, valores[APLICACION],
                 ancho // 2, alto // 2, ancho, alto)
        gestor.asegurar_fuente(escena, "http://127.0.0.1:8730/chat", 460, 300)
        _colocar(gestor, escena, PANEL, ancho - 240, alto // 2, 420, 280)
        _captura(gestor, escena, FUENTE_CAMARA, valores[CAMARA],
                 ancho // 2, alto // 2, camara_ancho,
                 round(camara_ancho * 9 / 16))
        gestor.al_frente(escena, fuente=FUENTE_CAMARA)
    _musica(gestor, JUEGO)


def _audio_de(gestor, nombre):
    """El silencio y el volumen de la fuente, o None si no es de audio."""
    from guyrapu.obs import obs_entradas_audio
    try:
        silenciada = obs_entradas_audio.silenciada(gestor._cliente, nombre)
        multiplicador, _db = obs_entradas_audio.volumen(
            gestor._cliente, nombre)
    except Exception:
        return None
    return {"silenciada": silenciada,
            "volumen": int(round(multiplicador * 100))}


def _fuente(item, entradas, gestor):
    """Una fuente del estado: visibilidad, tipo, ventana y audio."""
    nombre = item.get("sourceName", "")
    clase = entradas.get(nombre, {}).get("inputKind", "")
    fuente = {
        "sourceName": nombre,
        "visible": bool(item.get("sceneItemEnabled", True)),
        "sceneItemTransform": dict(item.get("sceneItemTransform") or {}),
        "inputKind": clase,
    }
    if clase in ("window_capture", "game_capture"):
        ajustes = gestor._pedir("GetInputSettings", {"inputName": nombre})
        fuente["ventana"] = (ajustes.get("inputSettings") or {}).get(
            "window", "")
    if clase == "image_source":
        ajustes = gestor._pedir("GetInputSettings", {"inputName": nombre})
        fuente["archivo"] = (ajustes.get("inputSettings") or {}).get(
            "file", "")
    audio = _audio_de(gestor, nombre)
    if audio is not None:
        fuente["audio"] = audio
    return fuente


def estado_actual(gestor, ruta_ini):
    """Lo que comprueban los pedidos: fuentes, perfil y config.ini."""
    from guyrapu.obs import perfiles_obs
    import configparser
    lienzo = gestor._pedir("GetVideoSettings") or {}
    entradas = {entrada.get("inputName", ""): entrada for entrada in
                gestor._pedir("GetInputList").get("inputs", ()) or ()}
    fuentes = {}
    for escena in (JUEGO, CHARLA):
        fuentes[escena] = [_fuente(item, entradas, gestor)
                           for item in gestor.elementos(escena)]
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(ruta_ini, encoding="utf-8")
    return {
        "escena": gestor.escena_al_aire(),
        "escenas": list(gestor.escenas()),
        "lienzo": {"ancho": lienzo.get("baseWidth", 0),
                   "alto": lienzo.get("baseHeight", 0)},
        "fuentes": fuentes,
        "perfil": {"fps": perfiles_obs.leer_ajustes(
            gestor._cliente).fps},
        "config": {"ui.tamanio_fuente_chat": parser.getint(
            "ui", "tamanio_fuente_chat", fallback=0),
            "voz.velocidad_voz": parser.getint(
                "voz", "velocidad_voz", fallback=50)},
    }


def abrir_ventanas(raiz, python):
    """Abre las dos ventanas de color que captura el OBS de prueba."""
    guion = Path(raiz) / "qa" / "ventana_de_prueba.py"
    return [subprocess.Popen([str(python), str(guion), "--titulo", titulo,
                              "--color", color])
            for titulo, color in ((CAMARA, COLOR_CAMARA),
                                  (APLICACION, COLOR_JUEGO))]


def cerrar_ventanas(procesos):
    for proceso in procesos or ():
        if proceso is not None and proceso.poll() is None:
            proceso.terminate()
