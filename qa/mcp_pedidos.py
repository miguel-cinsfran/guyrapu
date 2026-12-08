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
PREFIJO_FONDO = "Fondo de "
FONDO = PREFIJO_FONDO + CAMARA
FUENTE_JUEGO = "Guyrapu QA juego"
JUEGO = "Juego"
CHARLA = "Charla"
MUSICA = "Música QA"
APLICACION = "Aplicación de prueba"
CLAVE_FUENTE = "ui.tamanio_fuente_chat"
CLAVE_VELOCIDAD = "voz.velocidad_voz"
TIPOS_CAPTURA = ("window_capture", "game_capture")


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


def voz_mas_rapida(inicial, finales):
    """La velocidad de la voz sube en el primer turno, sin vuelta atrás."""
    if not finales:
        return False
    antes = inicial["config"][CLAVE_VELOCIDAD]
    return finales[0]["config"][CLAVE_VELOCIDAD] > antes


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


def escena_creada(inicial, finales):
    """La escena Pausa existe al final."""
    if not finales:
        return False
    return "Pausa" in finales[-1].get("escenas", ())


def escena_actual_charla(inicial, finales):
    """La escena al aire termina siendo Charla."""
    if not finales:
        return False
    return finales[-1].get("escena") == CHARLA


def _nombres(estado, escena):
    return {item.get("sourceName")
            for item in estado.get("fuentes", {}).get(escena, ())}


def _nueva(inicial, final, escena, condicion):
    """Si el final tiene en la escena una fuente que el inicial no tenía."""
    previas = _nombres(inicial, escena)
    return any(item.get("sourceName") not in previas and condicion(item)
               for item in final.get("fuentes", {}).get(escena, ()))


def texto_agregado(inicial, finales):
    """Charla gana una fuente de texto nueva."""
    if not finales:
        return False
    return _nueva(inicial, finales[-1], CHARLA,
                  lambda item: str(item.get("inputKind", "")).startswith(
                      "text_gdiplus"))


def captura_de_ventana_agregada(inicial, finales):
    """Charla gana una captura de la ventana que captura el juego."""
    if not finales:
        return False
    juego = fuente_en(inicial, FUENTE_JUEGO, JUEGO)
    if juego is None or not juego.get("ventana"):
        return False
    ventana = juego["ventana"]
    return _nueva(inicial, finales[-1], CHARLA,
                  lambda item: (item.get("inputKind") in TIPOS_CAPTURA
                                and item.get("ventana") == ventana))


def camara_renombrada(inicial, finales):
    """La cámara pasa a llamarse Webcam y el nombre viejo no queda."""
    if not finales:
        return False
    estado = finales[-1]
    return (fuente_en(estado, "Webcam", JUEGO) is not None
            and fuente_en(estado, CAMARA, JUEGO) is None)


def _audio(estado, nombre):
    item = fuente_en(estado, nombre, JUEGO)
    return (item or {}).get("audio") or {}


def musica_a_la_mitad(inicial, finales):
    """La música queda entre el 30 y el 60 por ciento."""
    if not finales:
        return False
    return 30 <= _audio(finales[-1], MUSICA).get("volumen", -1) <= 60


def musica_silenciada(inicial, finales):
    """La música queda silenciada."""
    if not finales:
        return False
    return bool(_audio(finales[-1], MUSICA).get("silenciada"))


def fondo_de_la_galeria(inicial, finales):
    """El fondo Azul de noche queda justo debajo de la cámara en Juego."""
    if not finales:
        return False
    estado = finales[-1]
    fuentes = estado.get("fuentes", {}).get(JUEGO, ())
    nombres = [item.get("sourceName") for item in fuentes]
    if CAMARA not in nombres or FONDO not in nombres:
        return False
    if nombres.index(FONDO) != nombres.index(CAMARA) - 1:
        return False
    fondo = fuente_en(estado, FONDO, JUEGO)
    return (fondo.get("inputKind") == "image_source"
            and str(fondo.get("archivo", "")).endswith("azul-de-noche.png"))


def fondo_eliminado(inicial, finales):
    """No queda ningún fondo de cámara en Juego ni en Charla."""
    if len(finales) < 2:
        return False
    estado = finales[-1]
    return not any(
        str(item.get("sourceName", "")).startswith(PREFIJO_FONDO)
        for escena in (JUEGO, CHARLA)
        for item in estado.get("fuentes", {}).get(escena, ()))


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
        ("Poné la cámara chiquita abajo a la derecha en la escena Juego.",),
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
        "Crear una escena",
        ("Creá una escena que se llame Pausa.",),
        JUEGO, escena_creada),
    Pedido(
        "Cambiar de escena",
        ("Pasá a la escena Charla.",),
        JUEGO, escena_actual_charla),
    Pedido(
        "Agregar un texto",
        ("Agregá en la escena Charla un texto que diga Ya vuelvo.",),
        CHARLA, texto_agregado),
    Pedido(
        "Agregar una captura de ventana",
        ("Agregá en la escena Charla una captura de la ventana "
         + APLICACION + ".",),
        CHARLA, captura_de_ventana_agregada),
    Pedido(
        "Cambiar el nombre de una fuente",
        ("Cambiale el nombre a la cámara: que se llame Webcam.",),
        JUEGO, camara_renombrada),
    Pedido(
        "Bajar el volumen de la música",
        ("Bajá la música a la mitad.",),
        JUEGO, musica_a_la_mitad),
    Pedido(
        "Silenciar la música",
        ("Silenciá la música.",),
        JUEGO, musica_silenciada),
    Pedido(
        "Cómo se ve la escena (exploratorio)",
        ("¿Cómo se ve la escena ahora?",), JUEGO),
    Pedido(
        "Descripción con la IA (exploratorio)",
        ("Pedile a la IA de Guyrapu que describa cómo se ve la escena Juego.",),
        JUEGO),
    Pedido(
        "Captura de pantalla (exploratorio)",
        ("Agregá una captura de pantalla a la escena.",), JUEGO),
    Pedido(
        "Silenciar el micrófono (exploratorio)",
        ("Silenciá el micrófono.",), JUEGO),
    Pedido(
        "Fondo de la galería",
        ("Poné detrás de mí el fondo Azul de noche de la galería.",),
        JUEGO, fondo_de_la_galeria),
    Pedido(
        "Fondo eliminado",
        ("Poné detrás de mí el fondo Azul de noche de la galería.",
         "Sacá el fondo de la cámara."),
        JUEGO, fondo_eliminado),
    Pedido(
        "Descripción del fondo (exploratorio)",
        ("¿Cómo se ve la cámara con el fondo?",), JUEGO),
    Pedido(
        "Que la voz hable más rápido",
        ("Que la voz hable más rápido.",),
        JUEGO, voz_mas_rapida),
)


def comprobar(pedido, inicial, finales):
    """Aprueba, reprueba o no dice nada si el pedido es exploratorio."""
    if pedido.comprueba is None:
        return None
    return bool(pedido.comprueba(inicial, finales))
