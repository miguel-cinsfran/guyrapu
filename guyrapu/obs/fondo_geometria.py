# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde va la fuente de fondo detrás de la cámara, sin OBS ni wx.

Recibe la `sceneItemTransform` de la cámara y arma la de la fuente de fondo:
el mismo rectángulo que OBS dibuja de la cámara, llenándolo sin deformarse
y recortando lo que sobra. La fuente de fondo se dibuja recién alineada
cuando el fondo cambia, así que `alineado` mide la diferencia en píxeles.
"""

from __future__ import annotations

from guyrapu.obs import geometria_fuente

_LADO_A_LA_DERECHA = 2
_LADO_ABAJO = 8
_ALINEACION = 0
_TOLERANCIA = 1.0


def _ancla(alineacion, tamano) -> float:
    if alineacion & _LADO_A_LA_DERECHA:
        return tamano
    if alineacion & 1:
        return 0.0
    return tamano / 2


def _ancla_vertical(alineacion, tamano) -> float:
    if alineacion & _LADO_ABAJO:
        return tamano
    if alineacion & 4:
        return 0.0
    return tamano / 2


def transformacion_fondo(camara):
    """La transformación de la fuente de fondo, o None si la cámara no mide.

    Usa el rectángulo sin giro de la cámara como marco del tamaño del fondo,
    con `OBS_BOUNDS_SCALE_OUTER` y `cropToBounds`, y lo corre para que el
    rectángulo girado caiga sobre el que dibuja la cámara. Conserva la misma
    posición, alineación y giro.
    """
    if not isinstance(camara, dict):
        return None
    sin_giro = dict(camara)
    sin_giro["rotation"] = 0.0
    medida = geometria_fuente.medir(sin_giro)
    if medida is None or not medida.tiene_imagen:
        return None
    alineacion = int(camara.get("alignment") or _ALINEACION)
    giro = float(camara.get("rotation") or 0.0)
    fondo = dict(camara)
    fondo["boundsType"] = "OBS_BOUNDS_SCALE_OUTER"
    fondo["cropToBounds"] = True
    fondo["boundsWidth"] = medida.ancho
    fondo["boundsHeight"] = medida.alto
    fondo["boundsAlignment"] = alineacion
    esquina = geometria_fuente._caja_girada(
        (0.0, 0.0), -_ancla(alineacion, medida.ancho),
        -_ancla_vertical(alineacion, medida.alto),
        medida.ancho, medida.alto, giro)
    dibujado = geometria_fuente.rectangulo_dibujado(camara)
    fondo["positionX"] = dibujado[0] - esquina[0]
    fondo["positionY"] = dibujado[1] - esquina[1]
    return fondo


def alineado(camara, fondo) -> bool:
    """¿El fondo ya dibuja el mismo rectángulo que la cámara?

    La diferencia se mira píxel por píxel en los cuatro lados, con
    tolerancia de un píxel.
    """
    if not isinstance(fondo, dict):
        return False
    dibujado = geometria_fuente.rectangulo_dibujado(camara)
    del_fondo = geometria_fuente.rectangulo_dibujado(fondo)
    return all(abs(valor - referencia) <= _TOLERANCIA
               for valor, referencia in zip(dibujado, del_fondo))


def pedidos_fondo(elementos, camara, fondo) -> list:
    """Los pedidos que dejan el fondo justo debajo de su cámara.

    Recibe los `sceneItems` de la escena y los nombres de la cámara y el
    fondo. Devuelve solo los pedidos que cambian algo, como pares
    (tipo, datos) listos para OBS. Los datos llevan el `sceneItemId` del
    fondo; la escena la agrega quien los manda.
    """
    por_nombre = {elemento.get("sourceName"): elemento
                  for elemento in elementos or ()}
    item_camara = por_nombre.get(camara)
    item_fondo = por_nombre.get(fondo)
    if item_camara is None or item_fondo is None:
        return []
    resultado = []
    transformacion = transformacion_fondo(
        item_camara.get("sceneItemTransform") or {})
    if transformacion is not None and not alineado(
            item_camara.get("sceneItemTransform") or {},
            item_fondo.get("sceneItemTransform") or {}):
        resultado.append(("SetSceneItemTransform", {
            "sceneItemId": item_fondo["sceneItemId"],
            "sceneItemTransform": transformacion}))
    ordenados = sorted(elementos, key=lambda e: e.get("sceneItemIndex", 0))
    sin_fondo = [elemento for elemento in ordenados
                 if elemento.get("sourceName") != fondo]
    destino = next((posicion for posicion, elemento in enumerate(sin_fondo)
                    if elemento.get("sourceName") == camara), 0)
    if item_fondo.get("sceneItemIndex") != destino:
        resultado.append(("SetSceneItemIndex", {
            "sceneItemId": item_fondo["sceneItemId"],
            "sceneItemIndex": destino}))
    visible = bool(item_camara.get("sceneItemEnabled", True))
    if bool(item_fondo.get("sceneItemEnabled", True)) != visible:
        resultado.append(("SetSceneItemEnabled", {
            "sceneItemId": item_fondo["sceneItemId"],
            "sceneItemEnabled": visible}))
    return resultado
