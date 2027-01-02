# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prueba la escena propia de Guyrapu contra el OBS real de esta PC.

Abre OBS si está cerrado, arma la capa, muestra cada estilo de fábrica con
la misma frase, guarda la captura de la escena del programa, comprueba que
la tarjeta cae dentro del área segura y oculta. Después prueba un texto de
200 caracteres con el estilo Tarjeta. Al final quita todo y comprueba que no
quedó ninguna escena, entrada ni PNG.

Con `--dibujos` no abre OBS: dibuja las cinco piezas con los cinco estilos de
fábrica en qa/salida/1577, para revisar cómo quedan y cuánto tarda una encuesta.

Se corre a mano, porque abre ventanas:

    python qa/escena_guyrapu_real.py
    python qa/escena_guyrapu_real.py --dibujos
"""

from __future__ import annotations

import base64
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from guyrapu.core import paths, plataformas  # noqa: E402
from guyrapu.core.config import TIPO_TEXTO  # noqa: E402
from guyrapu.core.tipos_mensaje import TIPO_ME_GUSTA  # noqa: E402
from guyrapu.interaction import encuestas, metas, partes_tarjeta  # noqa: E402
from guyrapu.interaction import zonas  # noqa: E402
from guyrapu.interaction.evento import desde_entrante  # noqa: E402
from guyrapu.obs import dibujo_tarjeta  # noqa: E402
from guyrapu.obs import escena_guyrapu  # noqa: E402
from guyrapu.obs import estilos_aviso  # noqa: E402
from guyrapu.obs import fuentes_windows  # noqa: E402
from guyrapu.obs import obs_activacion  # noqa: E402
from guyrapu.obs import obs_cliente  # noqa: E402
from guyrapu.obs import obs_lanzador  # noqa: E402

FRASE = ("Seguime en Instagram: @guyrapu. Directo nuevo todos los viernes "
         "a las 21.")
TEXTO_LARGO = ("Seguime en Instagram y no te pierdas el directo de los "
               "viernes a las 21. " * 3)[:200]
SALIDA = RAIZ / "qa" / "salida" / "capa"
SALIDA_1577 = RAIZ / "qa" / "salida" / "1577"
# Cuarenta letras y un emoji: lo que más cuesta acomodar en la alerta.
NOMBRE_LARGO = "Anna María de los Ángeles Gómez Hernández Núñez 🎉"
ESPERA_TRAS_ABRIR = 5.0


def _datos(respuesta):
    return (respuesta or {}).get("responseData", respuesta or {})


def _pedir(cliente, tipo, datos=None, parada=None):
    return _datos(cliente.pedir(tipo, datos, parada))


def _programa(cliente):
    datos = _pedir(cliente, "GetCurrentProgramScene")
    return datos.get("currentProgramSceneName", "") or ""


def _capturar(cliente, fuente):
    datos = _pedir(cliente, "GetSourceScreenshot", {
        "sourceName": fuente, "imageFormat": "png"})
    imagen = str(datos.get("imageData", "") or "")
    if "," in imagen:
        imagen = imagen.split(",", 1)[1]
    return base64.b64decode(imagen)


def _guardar(png, clave):
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / f"{clave}.png").write_bytes(png)


def _dentro_del_area(area, tarjeta):
    x, y, ancho, alto = area
    return (tarjeta.x >= x and tarjeta.y >= y
            and tarjeta.x + tarjeta.ancho <= x + ancho
            and tarjeta.alto + tarjeta.y <= y + alto)


def _evento(texto, autor_id="1"):
    return desde_entrante("Ana", texto, TIPO_TEXTO, "", autor_id, "",
                          plataformas.YOUTUBE)


def imagen_visible(pedir) -> str:
    """El archivo de la imagen encendida de la tarjeta, o "" si no hay."""
    items = pedir("GetSceneItemList", {
        "sceneName": escena_guyrapu.TARJETA}).get("sceneItems", ())
    for item in items:
        if (item.get("sourceName") in escena_guyrapu.FONDOS
                and item.get("sceneItemEnabled")):
            ajustes = pedir("GetInputSettings",
                            {"inputName": item["sourceName"]})
            return str(ajustes.get("inputSettings", {}).get("file", "") or "")
    return ""


def _imagenes_visibles(cliente):
    """Cuántas de las dos imágenes de la tarjeta están encendidas a la vez."""
    items = _pedir(cliente, "GetSceneItemList", {
        "sceneName": escena_guyrapu.TARJETA}).get("sceneItems", ())
    return sum(1 for item in items
               if item.get("sourceName") in escena_guyrapu.FONDOS
               and item.get("sceneItemEnabled"))


def _restos(cliente):
    escenas = {escena.get("sceneName", "") for escena in
               _pedir(cliente, "GetSceneList").get("scenes", ())}
    entradas = {entrada.get("inputName", "") for entrada in
                _pedir(cliente, "GetInputList").get("inputs", ())}
    nuestras = sorted({escena_guyrapu.ESCENA, escena_guyrapu.TARJETA}
                      & escenas)
    fuentes = sorted({escena_guyrapu.TEXTO, *escena_guyrapu.FONDOS}
                     & entradas)
    pngs = sorted(ruta.name for ruta in
                  paths.fondos_de_avisos().glob("*.png"))
    restos = []
    if nuestras:
        restos.append("escenas: " + ", ".join(nuestras))
    if fuentes:
        restos.append("entradas: " + ", ".join(fuentes))
    if pngs:
        restos.append("PNG: " + ", ".join(pngs))
    return restos


def _esperar_restos(cliente, esperar=time.sleep):
    limite = time.monotonic() + 5
    while True:
        restos = _restos(cliente)
        if not restos or time.monotonic() >= limite:
            return restos
        esperar(0.5)


def _comprobar(nombre, bien, fallos):
    if bien:
        print(f"Bien: {nombre}.")
    else:
        print(f"Falla: {nombre}.")
        fallos.append(nombre)


def _probar(cliente, capa, fallos):
    capa.preparar()
    lienzo = _pedir(cliente, "GetVideoSettings")
    area = zonas.area_segura(int(lienzo.get("baseWidth") or 0),
                             int(lienzo.get("baseHeight") or 0))
    for estilo in estilos_aviso.FABRICA:
        tarjeta = capa.mostrar(partes_tarjeta.de_texto(FRASE), estilo)
        _guardar(_capturar(cliente, _programa(cliente)), estilo["clave"])
        _comprobar(f"estilo {estilo['clave']}: tarjeta dentro del área segura",
                   _dentro_del_area(area, tarjeta), fallos)
        capa.ocultar()
    # Dos tarjetas seguidas del mismo tamaño: la segunda entra en la imagen
    # que no se ve, y al terminar solo una queda encendida.
    estilo = estilos_aviso.buscar("guyrapu", [])
    capa.mostrar(partes_tarjeta.de_texto(FRASE), estilo)
    capa.mostrar(partes_tarjeta.de_texto(FRASE.upper()), estilo)
    _comprobar("dos tarjetas seguidas: queda una sola imagen encendida",
               _imagenes_visibles(cliente) == 1, fallos)
    capa.ocultar()
    tarjeta = capa.mostrar(partes_tarjeta.de_texto(TEXTO_LARGO),
                           estilos_aviso.buscar("tarjeta", []))
    _comprobar("texto largo: tarjeta dentro del área segura",
               _dentro_del_area(area, tarjeta), fallos)
    capa.ocultar()
    capa.quitar_todo()
    restos = _esperar_restos(cliente)
    if restos:
        print("Quedó: " + " ".join(restos))
    _comprobar("quitar todo: no queda nada de Guyrapu",
               not restos, fallos)


def _piezas():
    """Las cinco piezas que se miran: alerta, pregunta, encuesta, su resultado y metas."""
    abierta = encuestas.Encuesta("¿Qué jugamos?",
                                 ["Minecraft", "Fortnite", "Roblox", "Tacos"])
    abierta.abrir(0)
    for autor in ("1", "2", "3"):
        abierta.votar(_evento("!1", autor), 0)
    abierta.votar(_evento("!2", "4"), 0)
    resultado = encuestas.Encuesta("¿Qué jugamos?",
                                   ["Minecraft", "Fortnite", "Roblox", "Tacos"])
    resultado.abrir(0)
    for autor in ("1", "2", "3"):
        resultado.votar(_evento("!1", autor), 0)
    resultado.votar(_evento("!2", "4"), 0)
    for autor in ("5", "6"):
        resultado.votar(_evento("!3", autor), 0)
    resultado.cerrar()
    return {
        "alerta": partes_tarjeta.de_plantilla(
            "{usuario} envió un Super Chat de {cantidad}: {texto}",
            {"usuario": NOMBRE_LARGO, "cantidad": "$5",
             "texto": "¡Gracias por los directos!"}),
        "pregunta": partes_tarjeta.de_plantilla(
            "{usuario} pregunta: {texto}",
            {"usuario": "Ana", "texto": "¿Cuándo es el próximo directo?"}),
        "encuesta": encuestas.partes_en_video(abierta, 0),
        "resultado": encuestas.partes_resultado(resultado),
        "metas": metas.partes_en_video([
            _meta_con_avance("Risa", 10, 4),
            _meta_con_avance("Seguidores", 1000, 850)]),
    }


def _meta_con_avance(nombre, objetivo, valor):
    """Una meta de me gusta a medio camino, con su avance fijado."""
    progreso = metas.Progreso(metas.Meta(
        nombre=nombre, que_cuenta="me_gusta", objetivo=objetivo))
    progreso.sumar(desde_entrante("Ana", "", TIPO_ME_GUSTA, "", "1", "",
                                  plataformas.TIKTOK), total_me_gusta=valor)
    return progreso


def dibujos():
    """Dibuja cada pieza con cada estilo de fábrica, sin tocar OBS."""
    SALIDA_1577.mkdir(parents=True, exist_ok=True)
    familias = fuentes_windows.familias()
    for clave, partes in _piezas().items():
        for estilo in estilos_aviso.FABRICA:
            fuente, _aviso = estilos_aviso.fuente_para(estilo, familias)
            dibujo = dibujo_tarjeta.dibujar(partes, estilo, fuente, 1920, 1080)
            (SALIDA_1577 / f"{clave}__{estilo['clave']}.png").write_bytes(
                dibujo.png)
            print(f"{clave} con {estilo['clave']}: {dibujo.ancho_tarjeta} por "
                  f"{dibujo.alto_tarjeta}.")


def main():
    if "--dibujos" in sys.argv:
        dibujos()
        return 0
    estaba_abierto = obs_activacion.obs_esta_en_ejecucion()
    cliente = obs_cliente.ClienteObs(obs_cliente.leer_ajustes())
    capa = escena_guyrapu.EscenaGuyrapu(cliente)
    fallos = []
    codigo = 0
    try:
        obs_lanzador.asegurar_obs(cliente.conectar)
        if not estaba_abierto:
            time.sleep(ESPERA_TRAS_ABRIR)
        if not cliente.conectado:
            cliente.conectar()
        _probar(cliente, capa, fallos)
    except Exception as error:
        print(f"Falla: {error}")
        codigo = 1
    finally:
        try:
            cliente.cerrar()
        except Exception as error:
            print(f"Aviso: no se pudo cerrar la conexión con OBS: {error}")
        if not estaba_abierto:
            obs_lanzador.cerrar_obs()
    return codigo or (1 if fallos else 0)


if __name__ == "__main__":
    sys.exit(main())
