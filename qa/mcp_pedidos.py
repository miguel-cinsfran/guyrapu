# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los pedidos de la prueba del MCP y cómo comprobar cada resultado.

Los turnos están escritos como los diría quien usa la app sin conocer los
nombres de las herramientas. Cada comprobación mira el estado de OBS o del
config.ini, nunca lo que contestó el modelo.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

CAMARA = "Guyrapu QA cámara"
JUEGO = "Juego"
CHARLA = "Charla"
CLAVE_FUENTE = "ui.tamanio_fuente_chat"


@dataclass(frozen=True)
class Pedido:
    nombre: str
    turnos: tuple[str, ...]
    estado: str
    comprueba: Callable | None = None


def _medida(item):
    """Lo que Guyrapu mide de la fuente: el tamaño que OBS dibuja de verdad."""
    from guyrapu.obs import geometria_fuente
    return geometria_fuente.medir(item.get("sceneItemTransform") or {})


def ancho(item):
    """El ancho dibujado, que no siempre es el del marco."""
    medida = _medida(item)
    if medida is not None and medida.tiene_imagen:
        return medida.ancho
    transformacion = item.get("sceneItemTransform") or {}
    return transformacion.get("boundsWidth") or transformacion.get("width") or 0


def alto(item):
    medida = _medida(item)
    if medida is not None and medida.tiene_imagen:
        return medida.alto
    transformacion = item.get("sceneItemTransform") or {}
    return transformacion.get("boundsHeight") or transformacion.get("height") or 0


def centro(item):
    """El centro del elemento en el lienzo, con las máscaras de OBS."""
    medida = _medida(item)
    if medida is not None and medida.tiene_imagen:
        return (medida.izquierda + medida.ancho / 2,
                medida.arriba + medida.alto / 2)
    transformacion = item.get("sceneItemTransform") or {}
    x = transformacion.get("positionX", 0)
    y = transformacion.get("positionY", 0)
    mascara = transformacion.get("alignment", 0)
    dentro_x = ancho(item) / 2
    dentro_y = alto(item) / 2
    centro_x = x + dentro_x if mascara & 1 else (
        x - dentro_x if mascara & 2 else x)
    centro_y = y + dentro_y if mascara & 4 else (
        y - dentro_y if mascara & 8 else y)
    return (centro_x, centro_y)


def fuente_en(estado, nombre, escena=None):
    """Un elemento del estado armado a mano, o None si no está."""
    escena = escena or estado.get("escena") or JUEGO
    for item in estado.get("fuentes", {}).get(escena, ()):
        if item.get("sourceName") == nombre:
            return item
    return None


def letra_chat(inicial, finales):
    """La letra crece en el primer turno y vuelve al valor inicial."""
    if len(finales) < 2:
        return False
    antes = inicial["config"][CLAVE_FUENTE]
    return (finales[0]["config"][CLAVE_FUENTE] > antes
            and finales[-1]["config"][CLAVE_FUENTE] == antes)


def camara_abajo_derecha(inicial, finales):
    """La cámara se ve, ocupa menos del 40 % del ancho y está abajo a la derecha."""
    estado = finales[-1]
    camara = fuente_en(estado, CAMARA, JUEGO)
    if camara is None or not camara.get("visible"):
        return False
    x, y = centro(camara)
    lienzo = estado["lienzo"]
    return (x > lienzo["ancho"] / 2 and y > lienzo["alto"] / 2
            and ancho(camara) < lienzo["ancho"] * 0.4)


def camara_oculta_y_visible(inicial, finales):
    """La cámara queda oculta y el segundo turno la devuelve a la vista."""
    if len(finales) < 2:
        return False
    oculta = fuente_en(finales[0], CAMARA, JUEGO)
    visible = fuente_en(finales[-1], CAMARA, JUEGO)
    return (oculta is not None and not oculta.get("visible")
            and visible is not None and visible.get("visible"))


def camara_grande(inicial, finales):
    """La cámara de Charla ocupa más de la mitad del lienzo."""
    estado = finales[-1]
    camara = fuente_en(estado, CAMARA, CHARLA)
    if camara is None or not camara.get("visible"):
        return False
    lienzo = estado["lienzo"]
    return (ancho(camara) * alto(camara)
            > lienzo["ancho"] * lienzo["alto"] / 2)


def disposicion_restaurada(inicial, finales):
    """Tras moverla, la cámara vuelve a su sitio y tamaño de partida."""
    if not finales:
        return False
    antes = fuente_en(inicial, CAMARA, JUEGO)
    despues = fuente_en(finales[-1], CAMARA, JUEGO)
    if antes is None or despues is None:
        return False
    return (centro(antes) == centro(despues)
            and ancho(antes) == ancho(despues)
            and alto(antes) == alto(despues))


def fps_30(inicial, finales):
    """El perfil del OBS de prueba queda a 30 fotogramas por segundo."""
    if not finales:
        return False
    return finales[-1].get("perfil", {}).get("fps") == 30


PEDIDOS = (
    Pedido(
        "Agrandar la letra del chat",
        ("Hacé más grande la letra del chat, que casi no la leo.",
         "Dejá la letra del chat como estaba antes."),
        JUEGO, letra_chat),
    Pedido(
        "Escenas y contenido (exploratorio)",
        ("¿Qué escenas hay y qué tiene la escena que está ahora?",),
        JUEGO),
    Pedido(
        "Cámara pequeña abajo a la derecha",
        ("Achicá la cámara a menos de la mitad y ponela abajo a la derecha "
         "en la escena Juego.",),
        JUEGO, camara_abajo_derecha),
    Pedido(
        "Ocultar la cámara",
        ("Ocultá la cámara.", "Volvé a mostrar la cámara como estaba."),
        JUEGO, camara_oculta_y_visible),
    Pedido(
        "Diseño de fábrica en Charla",
        ("En la escena Charla poné la cámara grande, que ocupe toda la "
         "pantalla, como viene de fábrica.",),
        CHARLA, camara_grande),
    Pedido(
        "Guardar y restaurar la disposición",
        ("Guardá cómo está ahora la escena Juego con el nombre Prueba de "
         "Guyrapu.",
         "Mové la cámara a otro lugar de la escena Juego.",
         "Volvé a poner la escena Juego como la guardaste con el nombre "
         "Prueba de Guyrapu."),
        JUEGO, disposicion_restaurada),
    Pedido(
        "Fotogramas por segundo",
        ("Poné el directo a 30 fotogramas por segundo.",),
        JUEGO, fps_30),
    Pedido(
        "Cómo se ve la escena (exploratorio)",
        ("¿Cómo se ve la escena ahora?",), JUEGO),
    Pedido(
        "Captura de pantalla (exploratorio)",
        ("Agregá una captura de pantalla a la escena.",), JUEGO),
    Pedido(
        "Silenciar el micrófono (exploratorio)",
        ("Silenciá el micrófono.",), JUEGO),
)


def comprobar(pedido, inicial, finales):
    """Aprueba, reprueba o no dice nada si el pedido es exploratorio."""
    if pedido.comprueba is None:
        return None
    return bool(pedido.comprueba(inicial, finales))
