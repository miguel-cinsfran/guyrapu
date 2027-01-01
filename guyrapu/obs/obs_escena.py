# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Descripción hablada de la escena al aire de OBS.

Arma, solo con los datos que ya entrega OBS, la frase que dice cómo está
armada la escena: qué fuentes tiene, en qué orden (qué está adelante de
qué), dónde está cada una, si se ve y si algo la tapa. Es lógica pura, sin
wx ni red: la usan el atajo Ctrl+F2 y la ventana Transmisión.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core.idioma import _, ngettext
from guyrapu.obs import geometria_fuente, obs_disposicion, tipos_obs, transformar_fuente


# Cubre este porcentaje del lienzo o más y se considera imagen completa.
_UMBRAL_TODO = 95.0
# Los tipos que OBS solo dibuja cuando la escena está al aire; fuera de él
# no informan tamaño.
_TIPOS_SIN_DIBUJO = tuple(
    tipos_obs.de_nombre(tipo).etiqueta for tipo in tipos_obs.CAPTURAS)
# Tapada en este porcentaje o más por una fuente visible de más adelante,
# se considera que no aparece en la imagen.
_UMBRAL_TAPA_ENTERA = 95.0
# Por debajo de este porcentaje de tapa o de recorte no se dice nada.
_UMBRAL_AVISO = 10.0


def _medida_de(elemento):
    """Lo que dibuja OBS de la fuente, o None si la transformación no sirve."""
    return geometria_fuente.medir(elemento.get("sceneItemTransform"))


def _rectangulo_de(elemento):
    """Rectángulo visible (izquierda, arriba, ancho, alto) o None.

    None cuando la transformación no sirve o la fuente no muestra imagen.
    Sale de la cuenta de OBS: recorte, escala, marco, alineación y giro.
    """
    medida = _medida_de(elemento)
    if medida is None or not medida.tiene_imagen:
        return None
    return medida.rectangulo


def _visible(elemento) -> bool:
    return bool(elemento.get("sceneItemEnabled", True))


def zona_cercana(rect, lienzo_ancho, lienzo_alto) -> str:
    """Nombre del anclaje más cercano por el centro del rectángulo.

    Los nueve anclajes forman una cuadrícula de tres por tres sobre el
    lienzo. Cuando el rectángulo no calza en ninguno (anclaje_de pide el
    margen del 2 %), se elige el más cercano comparando centros: el del
    rectángulo contra el que tendría ese mismo tamaño puesto en cada
    anclaje. Así un panel grande en la esquina sigue diciendo esa
    esquina aunque su centro caiga en otra celda.
    """
    try:
        if not rect or not lienzo_ancho or not lienzo_alto:
            return ""
        centro_x = float(rect[0]) + float(rect[2]) / 2
        centro_y = float(rect[1]) + float(rect[3]) / 2
    except (TypeError, ValueError, IndexError):
        return ""
    mejor, mejor_distancia = "", None
    for nombre in obs_disposicion.ANCLAJES:
        x, y, alineacion = obs_disposicion.coordenadas(
            nombre, lienzo_ancho, lienzo_alto)
        esperado = obs_disposicion.rectangulo(
            x, y, rect[2], rect[3], alineacion)
        esperado_x = esperado[0] + esperado[2] / 2
        esperado_y = esperado[1] + esperado[3] / 2
        distancia = ((centro_x - esperado_x) ** 2
                     + (centro_y - esperado_y) ** 2)
        if mejor_distancia is None or distancia < mejor_distancia:
            mejor, mejor_distancia = nombre, distancia
    return mejor


def _texto_de_anclaje(nombre, rect, lienzo_ancho, lienzo_alto) -> str:
    """Texto en minúscula del anclaje dado, con los mismos textos de siempre.

    Arma un rectángulo de ese mismo tamaño puesto justo en el anclaje y
    lo describe con el panel: si esa tabla cambia, esta frase la sigue.
    """
    x, y, alineacion = obs_disposicion.coordenadas(
        nombre, lienzo_ancho, lienzo_alto)
    esperado = obs_disposicion.rectangulo(
        x, y, rect[2], rect[3], alineacion)
    snap = obs_disposicion.SnapshotPanel(
        conectado=True, izquierda=esperado[0], arriba=esperado[1],
        ancho=int(round(esperado[2])), alto=int(round(esperado[3])),
        lienzo_ancho=lienzo_ancho, lienzo_alto=lienzo_alto)
    texto = obs_disposicion.describir(snap, ("posicion",), "corto")
    if not texto:
        return ""
    texto = texto[:-1] if texto.endswith(".") else texto
    return texto[:1].lower() + texto[1:]


def _texto_anclaje(rect, lienzo_ancho, lienzo_alto) -> str:
    """Texto del anclaje en minúscula, o el de la zona más cercana si no calza.

    Reusa la descripción de posición del panel en vez de copiar su tabla:
    si esa tabla cambia, esta frase la sigue.
    """
    if not obs_disposicion.anclaje_de(rect, lienzo_ancho, lienzo_alto):
        nombre = zona_cercana(rect, lienzo_ancho, lienzo_alto)
        if not nombre:
            return ""
        return _texto_de_anclaje(nombre, rect, lienzo_ancho, lienzo_alto)
    snap = obs_disposicion.SnapshotPanel(
        conectado=True, izquierda=rect[0], arriba=rect[1],
        ancho=int(round(rect[2])), alto=int(round(rect[3])),
        lienzo_ancho=lienzo_ancho, lienzo_alto=lienzo_alto)
    texto = obs_disposicion.describir(snap, ("posicion",), "corto")
    if not texto:
        return ""
    texto = texto[:-1] if texto.endswith(".") else texto
    return texto[:1].lower() + texto[1:]


def _quien_mas_tapa(rect, delanteros) -> tuple:
    """(nombre, porcentaje) de la fuente visible que más tapa a rect.

    Solo cuentan las fuentes visibles de más adelante. Si ninguna tapa
    nada, devuelve (None, 0.0).
    """
    nombre = None
    maximo = 0.0
    for otro_nombre, otro_rect in delanteros:
        porcentaje = obs_disposicion.solape(otro_rect, rect)
        if porcentaje > maximo:
            nombre, maximo = otro_nombre, porcentaje
    return nombre, maximo


@dataclass(frozen=True)
class FilaFuente:
    nombre: str
    texto: str
    visible: bool
    bloqueada: bool
    tipo: str = ""
    posicion: str = ""
    tamano: str = ""
    detalle: str = ""


def _partes_sin_imagen(nombre, tipo, visible, al_aire) -> list:
    """La fuente no muestra imagen: no se le inventa posición ni tamaño."""
    if not visible:
        estado = _("oculta")
    elif not al_aire and tipo in {_(texto) for texto in _TIPOS_SIN_DIBUJO}:
        estado = _("sin medir, no está al aire")
    else:
        estado = _("sin imagen")
    partes = [nombre]
    if tipo and str(tipo).casefold() != nombre.casefold():
        partes.append(str(tipo))
    partes.append(estado)
    return partes


def _problema_de(elemento, rect, delanteros, lienzo_ancho, lienzo_alto) -> tuple:
    """Lo que falla en la fuente: si está oculta y qué la tapa o la saca."""
    if not _visible(elemento):
        problema = ""
    else:
        tapa, porcentaje = _quien_mas_tapa(rect, delanteros) if rect is not None else (None, 0.0)
        if tapa is not None and porcentaje >= _UMBRAL_TAPA_ENTERA:
            problema = _("tapada entera por {tapa}").format(tapa=tapa)
        elif tapa is not None and porcentaje >= _UMBRAL_AVISO:
            problema = _("tapada en parte por {nombre}, {porcentaje} por ciento").format(
                nombre=tapa, porcentaje=int(round(porcentaje)))
        else:
            problema = ""
    if rect is not None and lienzo_ancho and lienzo_alto:
        fuera = obs_disposicion.fuera_del_lienzo(rect, lienzo_ancho, lienzo_alto)
        if fuera >= _UMBRAL_AVISO:
            if problema:
                # Traductores: {p} es un porcentaje.
                problema += _(" y fuera del vídeo: {p} por ciento").format(
                    p=int(round(fuera)))
            else:
                # Traductores: {p} es un porcentaje.
                problema = _("fuera del vídeo: {p} por ciento").format(
                    p=int(round(fuera)))
    return not _visible(elemento), problema


def _partes_fuente(elemento, rect, delanteros, lienzo_ancho,
                   lienzo_alto, tipos) -> tuple:
    nombre = str(elemento.get("sourceName") or _("sin nombre"))
    tipo = (tipos or {}).get(nombre, "")
    if rect is None or not lienzo_ancho or not lienzo_alto:
        posicion, tamano = _("sin posición"), ""
    elif rect[2] * rect[3] / (lienzo_ancho * lienzo_alto) * 100 >= _UMBRAL_TODO:
        posicion, tamano = _("en todo el vídeo"), ""
    else:
        posicion = _texto_anclaje(rect, lienzo_ancho, lienzo_alto) or _("posición libre")
        tamano = transformar_fuente.texto_de_tamano(rect[2], lienzo_ancho)
    oculta, problema = _problema_de(elemento, rect, delanteros,
                                    lienzo_ancho, lienzo_alto)
    partes = [nombre, _("oculta")] if oculta else [nombre]
    partes.append(posicion)
    if tamano:
        partes.append(tamano)
    if tipo and str(tipo).casefold() != nombre.casefold():
        partes.append(str(tipo))
    if problema:
        partes.append(problema)
    if not oculta and not problema:
        partes.append(_("visible"))
    return partes, posicion, tamano


def _tipo_visible(nombre, tipo) -> str:
    """El tipo tal como sale en el texto, o vacío si repite el nombre."""
    if tipo and str(tipo).casefold() != nombre.casefold():
        return str(tipo)
    return ""


def _filas_base(elementos, lienzo_ancho, lienzo_alto, tipos,
                al_aire=True) -> list:
    ordenados = sorted(elementos or (),
                       key=lambda elemento: elemento.get("sceneItemIndex", 0),
                       reverse=True)
    medidas = [_medida_de(elemento) for elemento in ordenados]
    rects = [_rectangulo_de(elemento) for elemento in ordenados]
    filas = []
    delanteros = []
    for elemento, rect, medida in zip(ordenados, rects, medidas):
        nombre = str(elemento.get("sourceName") or _("sin nombre"))
        tipo = (tipos or {}).get(nombre, "")
        visible = _visible(elemento)
        if medida is not None and not medida.tiene_imagen:
            partes = _partes_sin_imagen(nombre, tipo, visible, al_aire)
            posicion, tamano = "", ""
        else:
            partes, posicion, tamano = _partes_fuente(
                elemento, rect, delanteros, lienzo_ancho, lienzo_alto, tipos)
        texto = ", ".join(partes)
        sin_tipo = _tipo_visible(nombre, tipo)
        detalle = ", ".join(
            parte for parte in partes[1:]
            if parte not in (_("oculta"), _("visible"), sin_tipo))
        bloqueada = bool(elemento.get("sceneItemLocked", False))
        filas.append((nombre, texto, detalle, visible, bloqueada, tipo,
                      posicion, tamano))
        if visible and rect is not None:
            delanteros.append((nombre, rect))
    return filas


def filas_de_escena(elementos, lienzo_ancho, lienzo_alto, tipos,
                    al_aire=True) -> tuple:
    """Una fila por fuente, de adelante hacia atrás, con todo lo que se dice.

    El texto es el de la descripción sin número ni punto; si la fuente está
    bloqueada, se agrega «posición bloqueada» al final. Fuera del aire, una
    captura que OBS no dibuja queda sin medir porque no está al aire.
    """
    def con_bloqueo(partes_texto, bloqueada):
        return ", ".join(
            parte for parte in (
                partes_texto, _("posición bloqueada") if bloqueada else "")
            if parte)

    return tuple(
        FilaFuente(
            nombre=nombre,
            texto=con_bloqueo(texto, bloqueada), visible=visible,
            bloqueada=bloqueada, tipo=tipo, posicion=posicion,
            tamano=tamano, detalle=con_bloqueo(detalle, bloqueada))
        for nombre, texto, detalle, visible, bloqueada, tipo, posicion,
        tamano
        in _filas_base(elementos, lienzo_ancho, lienzo_alto, tipos, al_aire))


def describir_escena(escena, elementos, lienzo_ancho, lienzo_alto, tipos,
                     actual=True) -> str:
    """Frase con la escena y una oración por fuente.

    Con `actual=True` la escena es la que está al aire. Las fuentes salen de
    adelante hacia atrás (sceneItemIndex más alto primero). Cada oración trae
    nombre, tipo, posición, tamaño y estado, una por línea para que NVDA la
    recorra por partes.
    """
    filas = _filas_base(elementos, lienzo_ancho, lienzo_alto, tipos)
    if not filas:
        if actual:
            return _("Escena actual: {escena}. Sin fuentes.").format(
                escena=escena)
        return _("Escena: {escena}. Sin fuentes.").format(escena=escena)
    # Traductores: {n} es la cantidad de fuentes de la escena.
    palabra = ngettext("1 fuente", "{n} fuentes", len(filas)).format(
        n=len(filas))
    if actual:
        primera = _("Escena actual: {escena}. {palabra}, "
                    "del frente al fondo.").format(
                        escena=escena, palabra=palabra)
    else:
        primera = _("Escena: {escena}. {palabra}, "
                    "del frente al fondo.").format(
                        escena=escena, palabra=palabra)
    lineas = [primera]
    for numero, fila in enumerate(filas, 1):
        lineas.append(f"{numero}: {fila[1]}.")
    return "\n".join(lineas)


def nombres_de_escena(elementos) -> tuple:
    """Los nombres de las fuentes, de adelante hacia atrás."""
    return tuple(
        elemento.get("sourceName", "")
        for elemento in sorted(
            elementos or (),
            key=lambda elemento: elemento.get("sceneItemIndex", 0),
            reverse=True))
