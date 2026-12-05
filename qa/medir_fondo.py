# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Mide el fondo virtual de la cámara con las dos versiones del complemento.

Instala cada versión de obs-backgroundremoval en la carpeta portátil del OBS
de prueba, comprueba que cargó con `GetSourceFilterKindList`, mide 20
segundos por configuración con `GetStats` y guarda una captura PNG de la
fuente sola para saber si conserva el canal alfa. Al terminar quita el
complemento y deja `qa/salida/fondo-medicion.txt`. Se corre a mano:

    .venv/Scripts/python.exe qa/medir_fondo.py
"""

from __future__ import annotations

import base64
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "qa"))

import obs_aparte  # noqa: E402
from guyrapu.obs import obs_png  # noqa: E402

SALIDA = RAIZ / "qa" / "salida" / "fondo-medicion.txt"
RETRATO = RAIZ / "qa" / "datos" / "retrato-nasa.jpg"
PORTATIL = obs_aparte.DESTINO
ESCENA = "Fondo virtual"
FUENTE = "Retrato de prueba"
FILTRO = "Quitar fondo"
SEGUNDOS = 20
ANCHO_CAPTURA = 480
CONFIGS = ("sin filtro", "quitar el fondo", "desenfocar el fondo")
_URL = ("https://github.com/royshil/obs-backgroundremoval/releases/download/"
        "{tag}/obs-backgroundremoval-{tag}-windows-x64.zip")
# La 1.4.1 comparte estos ajustes; el desenfoque cambia solo su intensidad.
_BASE_141 = {"model_select": "models/mediapipe.with_runtime_opt.ort",
             "useGPU": "cpu", "mask_every_x_frames": 1,
             "enable_image_similarity": False}
VERSIONES = (
    {
        "etiqueta": "1.4.1",
        "suma": "7f9c0118c348111bf384c71e23fd056fd26e999bce90132d91db3017c6fa1b94",
        "ajustes": {
            "quitar el fondo": {**_BASE_141, "blur_background": 0},
            "desenfocar el fondo": {**_BASE_141, "blur_background": 4},
        },
    },
    {
        "etiqueta": "2.0.0-beta.0",
        "suma": "6581755deefc31f4f3dc2bed81f7f57da9793bd8efbe5e38d5a7d27b57a88e87",
        "ajustes": {
            "quitar el fondo": {"v2_PipelineId": 0, "v2_BlurBg": False},
            "desenfocar el fondo": {"v2_PipelineId": 0, "v2_BlurBg": True,
                                    "v2_BlurBg_Factor": 4.0},
        },
    },
)


def _dentro(ruta, base):
    """¿La ruta queda dentro de la base, con las mayúsculas de Windows?"""
    ruta = os.path.normcase(os.path.abspath(str(ruta)))
    base = os.path.normcase(os.path.abspath(str(base)))
    try:
        return os.path.commonpath([ruta, base]) == base
    except ValueError:
        return False


def rutas_destino(portatil, entradas):
    """A qué archivo de la carpeta portátil va cada entrada del zip.

    Este OBS portátil carga los complementos de `obs-plugins/64bit/` y sus
    datos de `data/obs-plugins/<módulo>/`, no de `config/obs-studio/plugins`
    (medido el 05/12/2026). Una entrada que salga de ahí detiene todo.
    """
    portatil = Path(portatil)
    destinos = []
    for entrada in entradas:
        partes = Path(entrada).parts
        if "bin" in partes and "64bit" in partes:
            destino = portatil / "obs-plugins" / "64bit" / partes[-1]
        elif "data" in partes:
            indice = partes.index("data")
            plugin = partes[indice - 1]
            resto = partes[indice + 1:]
            destino = portatil / "data" / "obs-plugins" / plugin / Path(*resto)
        else:
            continue
        if not _dentro(destino, portatil):
            raise RuntimeError(
                f"la entrada {entrada} apunta fuera de {portatil}")
        destinos.append((destino, entrada))
    return destinos


def instalar_version(ruta_zip, etiqueta, portatil, suma):
    """Copia el complemento a la carpeta portátil si la suma coincide."""
    contenido = Path(ruta_zip).read_bytes()
    obtenida = hashlib.sha256(contenido).hexdigest()
    if obtenida != suma:
        raise RuntimeError(
            f"la suma de {etiqueta} no coincide: se esperaba {suma} y "
            f"llegó {obtenida}")
    creados = []
    with zipfile.ZipFile(ruta_zip) as paquete:
        entradas = [n for n in paquete.namelist() if not n.endswith("/")]
        for destino, entrada in rutas_destino(portatil, entradas):
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(paquete.read(entrada))
            creados.append(destino)
    return creados


def desinstalar(creados):
    """Quita lo instalado y poda las carpetas que quedaron vacías.

    El complemento, además, deja su carpeta de ajustes al arrancar.
    """
    for ruta in creados:
        try:
            ruta.unlink()
        except FileNotFoundError:
            pass
    ajustes = (PORTATIL / "config" / "obs-studio" / "plugin_config"
               / "obs-backgroundremoval")
    if ajustes.is_dir():
        shutil.rmtree(ajustes)
    for carpeta in sorted({ruta.parent for ruta in creados},
                          key=lambda c: len(c.parts), reverse=True):
        actual = carpeta
        while actual != PORTATIL and _dentro(actual, PORTATIL):
            try:
                actual.rmdir()
            except OSError:
                break
            actual = actual.parent


def esperar_puerto_libre(plazo=900):
    """Espera a que el OBS de prueba que usa el puerto lo suelte."""
    fin = time.monotonic() + plazo
    while True:
        conexion = socket.socket()
        conexion.settimeout(1)
        try:
            conexion.connect(("127.0.0.1", obs_aparte.PUERTO))
            ocupado = True
        except OSError:
            ocupado = False
        finally:
            conexion.close()
        if not ocupado:
            return
        if time.monotonic() >= fin:
            raise RuntimeError(
                f"el puerto {obs_aparte.PUERTO} sigue ocupado por otro OBS")
        time.sleep(5)


def placa_video():
    """El nombre de la placa de video, como lo informa Windows."""
    try:
        salida = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_VideoController | "
             "Select-Object -ExpandProperty Name) -join ', '"],
            capture_output=True, text=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return salida.stdout.strip() or "desconocida"
    except Exception:
        return "desconocida"


def _opacos(ancho, alto, color, crudo):
    """Cuenta píxeles opacos y el rectángulo que ocupan en un PNG crudo."""
    por_pixel = 4 if color == 6 else 3
    paso = ancho * por_pixel
    if len(crudo) != alto * (1 + paso):
        return None, None, None
    previo = bytearray(paso)
    posicion = 0
    opacos = 0
    minx, miny, maxx, maxy = ancho, alto, -1, -1
    for y in range(alto):
        codigo = crudo[posicion]
        posicion += 1
        linea = bytearray(crudo[posicion:posicion + paso])
        posicion += paso
        if not obs_png._revertir_filtro(codigo, linea, previo, por_pixel):
            return None, None, None
        for x in range(ancho):
            alfa = linea[x * por_pixel + 3] if color == 6 else 255
            if alfa == 255:
                opacos += 1
                minx, miny = min(minx, x), min(miny, y)
                maxx, maxy = max(maxx, x), max(maxy, y)
        previo = linea
    rectangulo = (None if maxx < 0
                  else (minx, miny, maxx - minx + 1, maxy - miny + 1))
    return opacos, ancho * alto, rectangulo


def analizar_png(datos):
    """El canal alfa, la fracción opaca y el rectángulo de un PNG."""
    vacio = {"alfa": False, "fraccion": 0.0, "rectangulo": None}
    trozos = obs_png._trozos_png(datos)
    if trozos is None:
        return vacio
    ancho, alto, profundidad, color, compresion, filtro, entre, idat = trozos
    if (profundidad != 8 or color not in (2, 6) or compresion != 0
            or filtro != 0 or entre != 0 or ancho <= 0 or alto <= 0):
        return vacio
    try:
        crudo = zlib.decompress(idat)
    except zlib.error:
        return vacio
    opacos, total, rectangulo = _opacos(ancho, alto, color, crudo)
    if total is None:
        return vacio
    return {"alfa": color == 6, "fraccion": opacos / total,
            "rectangulo": rectangulo}


def informe(datos):
    """El texto completo de `qa/salida/fondo-medicion.txt`."""
    lineas = [
        "Medición del fondo virtual de la cámara",
        "Fecha: " + datos["fecha"],
        "OBS: " + datos["obs"],
        "Placa de video: " + datos["placa"],
        f"Medición de {datos['segundos']} s por configuración.", ""]
    for item in datos["configuraciones"]:
        alfa = "PNG con alfa" if item["alfa"] else "PNG sin canal alfa"
        if item["rectangulo"]:
            x, y, ancho, alto = item["rectangulo"]
            rectangulo = f"rectángulo {x},{y} {ancho}x{alto}"
        else:
            rectangulo = "sin píxeles opacos"
        lineas.append(
            f"{item['version']} · {item['config']}: "
            f"dibujo {item['tiempo']:.2f} ms, CPU {item['cpu']:.1f} %, "
            f"salteados {item['salteados']}/{item['totales']}, {alfa}, "
            f"{item['fraccion'] * 100:.1f} % opaco, {rectangulo}")
    return "\n".join(lineas) + "\n"


def preparar_escena(gestor):
    """Deja una escena propia con el retrato como fuente de imagen al aire."""
    for nombre in gestor.escenas():
        gestor._pedir("RemoveScene", {"sceneName": nombre})
    entradas = [entrada.get("inputName") for entrada in
                gestor._pedir("GetInputList").get("inputs", ()) or ()]
    for nombre in entradas:
        gestor._pedir("RemoveInput", {"inputName": nombre})
    gestor._pedir("CreateScene", {"sceneName": ESCENA})
    gestor.poner_escena_al_aire(ESCENA)
    gestor._pedir("CreateInput", {
        "sceneName": ESCENA, "inputName": FUENTE,
        "inputKind": "image_source",
        "inputSettings": {"file": str(RETRATO)},
        "sceneItemEnabled": True})


def quitar_filtro(gestor):
    """Borra el filtro de la fuente si quedó de una configuración anterior."""
    filtros = gestor._pedir(
        "GetSourceFilterList", {"sourceName": FUENTE}).get("filters", ())
    for filtro in filtros or ():
        if filtro.get("filterName") == FILTRO:
            gestor._pedir("RemoveSourceFilter", {
                "sourceName": FUENTE, "filterName": FILTRO})


def aplicar_filtro(gestor, configuracion, version):
    """Pone el filtro `background_removal` con los ajustes de la versión."""
    quitar_filtro(gestor)
    gestor._pedir("CreateSourceFilter", {
        "sourceName": FUENTE, "filterName": FILTRO,
        "filterKind": "background_removal",
        "filterSettings": version["ajustes"][configuracion]})


def medir(gestor, segundos=SEGUNDOS):
    """Los contadores de GetStats durante la ventana de medición."""
    inicio = gestor._pedir("GetStats")
    lecturas = []
    for _sin_uso in range(segundos):
        time.sleep(1)
        lecturas.append(float(gestor._pedir("GetStats").get("cpuUsage", 0) or 0))
    fin = gestor._pedir("GetStats")
    totales = fin.get("renderTotalFrames", 0) - inicio.get(
        "renderTotalFrames", 0)
    salteados = fin.get("renderSkippedFrames", 0) - inicio.get(
        "renderSkippedFrames", 0)
    return {
        "tiempo": float(fin.get("averageFrameRenderTime", 0) or 0),
        "cpu": sum(lecturas) / len(lecturas) if lecturas else 0.0,
        "salteados": salteados, "totales": totales,
    }


def exige_complemento(gestor, etiqueta):
    """Detiene la corrida si el OBS de prueba no cargó el complemento."""
    clases = gestor._pedir("GetSourceFilterKindList").get(
        "sourceFilterKinds") or ()
    if "background_removal" not in clases:
        raise RuntimeError(
            f"el OBS de prueba no cargó el complemento {etiqueta}")


def medir_version(gestor, version):
    """Mide las tres configuraciones de una versión del complemento."""
    preparar_escena(gestor)
    time.sleep(2)
    filas = []
    for configuracion in CONFIGS:
        if configuracion != "sin filtro":
            aplicar_filtro(gestor, configuracion, version)
        time.sleep(2)
        medida = medir(gestor)
        datos = gestor._pedir("GetSourceScreenshot", {
            "sourceName": FUENTE, "imageFormat": "png",
            "imageWidth": ANCHO_CAPTURA})
        imagen = str(datos.get("imageData", "")).split(",")[-1]
        captura = analizar_png(base64.b64decode(imagen))
        filas.append({"version": version["etiqueta"],
                      "config": configuracion, **medida, **captura})
        quitar_filtro(gestor)
    return filas


def _correr_version(version, carpeta):
    """Instala, mide con el OBS de prueba y desinstala una versión."""
    paquete = Path(carpeta) / (version["etiqueta"] + ".zip")
    if not paquete.is_file():
        pedido = urllib.request.Request(
            _URL.format(tag=version["etiqueta"]),
            headers={"User-Agent": "Guyrapu-QA/1.0"})
        with urllib.request.urlopen(pedido, timeout=300) as respuesta:
            paquete.write_bytes(respuesta.read())
    esperar_puerto_libre()
    obs_aparte.asegurar_copia(destino=PORTATIL)
    creados = instalar_version(paquete, version["etiqueta"], PORTATIL,
                              version["suma"])
    try:
        proceso, nota = obs_aparte.iniciar(destino=PORTATIL)
        if proceso is None:
            raise RuntimeError(nota)
        try:
            gestor = obs_aparte.conectar(destino=PORTATIL, plazo=60)
            try:
                exige_complemento(gestor, version["etiqueta"])
                obs_version = gestor._pedir("GetVersion").get("obsVersion", "")
                filas = medir_version(gestor, version)
                for nombre in gestor.escenas():
                    gestor._pedir("RemoveScene", {"sceneName": nombre})
                gestor._pedir("RemoveInput", {"inputName": FUENTE})
                return obs_version, filas
            finally:
                gestor.cerrar()
        finally:
            obs_aparte.detener(proceso)
    finally:
        desinstalar(creados)


def main():
    carpeta = tempfile.mkdtemp(prefix="fondo-medicion-")
    configuraciones = []
    obs_version = ""
    for version in VERSIONES:
        obs_version, filas = _correr_version(version, carpeta)
        configuraciones.extend(filas)
    texto = informe({
        "fecha": time.strftime("%Y-%m-%d %H:%M"),
        "obs": obs_version, "placa": placa_video(),
        "segundos": SEGUNDOS, "configuraciones": configuraciones})
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
