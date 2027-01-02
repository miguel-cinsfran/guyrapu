# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuántos renglones ocupa un texto en un cuadro y qué alto le toca.

La cuenta de renglones es pura. `a_medida` la une a un cuadro de solo
lectura y lo vuelve a medir cuando cambia su texto o su ancho, sin
temporizador ni repeticiones si nada cambió.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import formulario
from guyrapu.ui.skin import campos, desplazamiento, lienzo

logger = diagnostico.obtener_logger(__name__)
AIRE = 4
ALTO_DE_UNO = 36
ANCHO_SIN_CORTE = 10000


def partir_en_renglones(texto: str, ancho: int, medir) -> list[str]:
    """Parte `texto` en renglones para un ancho de píxeles.

    Respeta los saltos de línea y corta por letras una palabra más ancha
    que el cuadro.
    """
    if not texto:
        return [""]
    normalizado = texto.replace("\r\n", "\n").replace("\r", "\n")
    lineas = []
    for parrafo in normalizado.split("\n"):
        lineas.extend(_renglones_parrafo(parrafo, ancho, medir))
    return lineas or [""]


def renglones(texto: str, ancho: int, medir) -> int:
    """Cuántos renglones ocupa `texto` en un ancho de píxeles."""
    return max(1, len(partir_en_renglones(texto, ancho, medir)))


def _renglones_parrafo(parrafo: str, ancho: int, medir) -> list[str]:
    palabras = parrafo.split()
    if not palabras:
        return [""]
    if ancho <= 0:
        return palabras
    lineas = []
    actual = ""
    for palabra in palabras:
        if not actual:
            if medir(palabra) <= ancho:
                actual = palabra
                continue
            trozos = _cortar(palabra, ancho, medir)
            lineas.extend(trozos[:-1])
            actual = trozos[-1]
            continue
        candidato = actual + " " + palabra
        if medir(candidato) <= ancho:
            actual = candidato
            continue
        lineas.append(actual)
        if medir(palabra) <= ancho:
            actual = palabra
        else:
            trozos = _cortar(palabra, ancho, medir)
            lineas.extend(trozos[:-1])
            actual = trozos[-1]
    lineas.append(actual)
    return lineas


def _cortar(palabra: str, ancho: int, medir) -> list[str]:
    trozos = []
    resto = palabra
    while resto:
        if medir(resto) <= ancho:
            trozos.append(resto)
            break
        corte = 1
        for indice in range(1, len(resto) + 1):
            if medir(resto[:indice]) <= ancho:
                corte = indice
            else:
                break
        trozos.append(resto[:corte])
        resto = resto[corte:]
    return trozos


def _ancho_disponible(control) -> int:
    try:
        ancho = desplazamiento.ancho_texto(control)
    except Exception as exc:
        logger.debug("sin ancho del texto, se usa el del control: %s", exc)
        ancho = -1
    if ancho <= 0:
        ancho = control.GetClientSize().width
    if ancho <= 0:
        ancho = control.GetSize().width
    return ancho


def _margen_y(control) -> int:
    padre = control.GetParent()
    for hijo, _dx, dy in getattr(padre, "_marcos", ()):
        if hijo is control:
            return dy
    if getattr(control, "_marco_sizer", None) is not None:
        return control.FromDIP(campos.MARGEN_Y)
    return 0


def _es_rico(control) -> bool:
    estilo = control.GetWindowStyleFlag()
    return bool(estilo & (wx.TE_RICH | wx.TE_RICH2))


def _alto_renglon(control, texto: str, ancho: int) -> int:
    alto = control.GetCharHeight()
    if not _es_rico(control) or not texto:
        return alto
    normalizado = texto.replace("\r\n", "\n").replace("\r", "\n")
    duras = max(1, normalizado.count("\n") + 1)
    try:
        total = desplazamiento.alto_texto(
            control, max(ancho, control.FromDIP(ANCHO_SIN_CORTE)))
    except Exception as exc:
        logger.debug("sin alto real del renglón, se usa el del carácter: %s",
                     exc)
        return alto
    if total > 0:
        return max(1, round(total / duras))
    return alto


def _alto_visible(control, lineas: int, minimo: int, dy: int,
                  alto_renglon: int) -> int:
    if minimo == 1 and lineas == 1:
        return control.FromDIP(ALTO_DE_UNO)
    return (lineas * alto_renglon
            + control.FromDIP(AIRE) + 2 * dy)


def _recortar_a_renglones(control, alto: int, renglon: int) -> None:
    if (not _es_rico(control) or renglon <= 0 or alto <= 0
            or control.GetContainingSizer() is None):
        return
    try:
        rect = desplazamiento._rect(control)
        visible = max(renglon, (alto // renglon) * renglon)
        if rect.bottom - rect.top == visible:
            return
        rect.bottom = rect.top + visible
        desplazamiento._poner_rect(control, rect)
    except Exception as exc:
        logger.debug("no se pudo recortar el texto a renglones enteros: %s",
                     exc)


def _lineas_en(control, texto: str, ancho: int) -> int:
    dc = wx.ClientDC(control)
    dc.SetFont(control.GetFont())
    return renglones(texto, ancho, lambda t: dc.GetTextExtent(t).width)


def _medir_tramos(control, texto, ancho, tramos, minimo, maximo):
    pares = tramos(texto) or []
    if not pares:
        return None
    medidas = []
    dc = wx.ClientDC(control)
    for trozo, fuente in pares:
        dc.SetFont(fuente)
        alto = dc.GetCharHeight()
        if alto <= 0:
            continue
        lineas = renglones(
            trozo, ancho, lambda t: dc.GetTextExtent(t).width)
        medidas.append((lineas, alto))
    if not medidas:
        return None
    restante = maximo
    lineas_total = 0
    alto_total = 0
    for lineas, alto in medidas:
        usadas = min(lineas, restante)
        if usadas > 0:
            lineas_total += usadas
            alto_total += usadas * alto
            restante -= usadas
    if lineas_total < minimo:
        alto_total += (minimo - lineas_total) * medidas[0][1]
        lineas_total = minimo
    return lineas_total, alto_total


def _aplicar_alto(control, alto: int) -> bool:
    minimo = control.GetMinSize()
    if minimo.height == alto:
        return False
    cursor = control.GetInsertionPoint()
    seleccion = control.GetSelection()
    control.SetMinSize((minimo.width, alto))
    control.InvalidateBestSize()
    contenedor = control.GetContainingSizer()
    if contenedor is not None:
        contenedor.SetItemMinSize(control, minimo.width, alto)
    control.SetSize((max(1, control.GetSize().width), alto))
    control._alto_texto = alto
    if control.GetInsertionPoint() != cursor:
        control.SetInsertionPoint(cursor)
    if control.GetSelection() != seleccion:
        control.SetSelection(*seleccion)
    return True


def _alto_texto_control(control, texto, ancho, minimo, maximo, tramos, dy):
    if tramos is not None:
        medido = _medir_tramos(
            control, texto, ancho, tramos, minimo, maximo)
        if medido is not None:
            return medido[1] + control.FromDIP(AIRE), None
    lineas = _lineas_en(control, texto, ancho)
    renglon = _alto_renglon(control, texto, ancho)
    lineas = max(minimo, min(maximo, lineas))
    alto = max(
        1, _alto_visible(control, lineas, minimo, dy, renglon) - 2 * dy)
    if minimo == 1 and lineas == 1:
        return alto, None
    return alto, renglon


def _medir_control(control) -> None:
    try:
        ancho = _ancho_disponible(control)
        char = control.GetCharHeight()
        if ancho <= 0 or char <= 0:
            return
        texto = control.GetValue()
        minimo = getattr(control, "_minimo_renglones", 2)
        maximo = getattr(control, "_maximo_renglones", 8)
        piso = getattr(control, "_piso_alto", None)
        tramos = getattr(control, "_tramos_texto", None)
        clave = (texto, ancho, char, minimo, maximo, piso, id(tramos))
        if clave == getattr(control, "_medida_texto", None):
            return
        alto, renglon = _alto_texto_control(
            control, texto, ancho, minimo, maximo, tramos, _margen_y(control))
        if piso is not None and alto < piso:
            alto = piso
        if piso is not None and alto > piso:
            control._piso_alto = alto
        control._medida_texto = (
            texto, ancho, char, minimo, maximo,
            getattr(control, "_piso_alto", piso), id(tramos))
        cambio = _aplicar_alto(control, alto)
        if renglon is not None:
            _recortar_a_renglones(control, alto, renglon)
        if not cambio:
            return
        padre = control.GetParent()
        if padre is not None and lienzo.sigue(padre):
            sizer = padre.GetSizer()
            if sizer is not None:
                sizer.CalcMin()
            padre.Layout()
            if control.GetSize().height != alto and lienzo.sigue(control):
                control.SetSize((max(1, control.GetSize().width), alto))
        aviso = getattr(control, "_al_cambiar_alto", None)
        if aviso is not None:
            aviso(alto)
    except Exception as exc:
        logger.warning("No se pudo medir el texto del cuadro: %s", exc)


def _remedir(control) -> None:
    if getattr(control, "_midiendo_texto", False):
        return
    if not lienzo.sigue(control):
        return
    control._midiendo_texto = True
    try:
        _medir_control(control)
    finally:
        control._midiendo_texto = False


def _al_fijar(original, medir):
    def cambiar(*args, **kwargs):
        resultado = original(*args, **kwargs)
        medir()
        return resultado
    return cambiar


def _instalar_medida(control, medir) -> None:
    control.SetValue = _al_fijar(control.SetValue, medir)
    control.ChangeValue = _al_fijar(control.ChangeValue, medir)
    control._remedir_texto = medir

    def al_evento(evento) -> None:
        evento.Skip()
        medir()

    def al_mostrar(evento) -> None:
        evento.Skip()
        if evento.IsShown():
            medir()

    control.Bind(wx.EVT_SIZE, al_evento)
    control.Bind(wx.EVT_TEXT, al_evento)
    control.Bind(wx.EVT_SHOW, al_mostrar)


def a_medida(control, minimo: int = 2, maximo: int = 8,
             tramos=None) -> None:
    """Le da a `control` el alto de su texto, entre `minimo` y `maximo` renglones.

    Con `tramos`, cada tramo del texto se mide con la letra que le toca.
    """
    minimo = max(1, int(minimo))
    maximo = max(minimo, int(maximo))
    control._minimo_renglones = minimo
    control._maximo_renglones = maximo
    control._tramos_texto = tramos
    existente = getattr(control, "_remedir_texto", None)
    if existente is not None:
        existente()
        return
    control._medida_texto = None

    def medir() -> None:
        _remedir(control)

    _instalar_medida(control, medir)
    medir()


def acomodar_ventana(cuadro) -> None:
    """Ajusta el alto del cuadro a su contenido, sin achicarlo de ancho."""
    sizer = cuadro.GetSizer()
    if sizer is None:
        return
    ancho, alto = sizer.CalcMin()
    ancho = max(formulario.ANCHO_MINIMO, ancho)
    borde = cuadro.GetSize().height - cuadro.GetClientSize().height
    alto = min(alto, formulario.ALTO_MAXIMO - max(0, borde))
    cuadro.SetMinSize((ancho, -1))
    cuadro.SetClientSize((ancho, max(1, alto)))
    cuadro.Layout()


# Lo menos que ocupa el cuadro de Información: seis renglones, aunque el texto sea corto.
MINIMO_INFO = 6


def acomodar_info(cuadro, pag, vs) -> None:
    """Mide el cuadro de Información y lo vuelve a medir al cambiar la pestaña.

    Le da su texto, con seis renglones de mínimo y el alto libre de la
    pestaña como máximo.
    """
    a_medida(cuadro, MINIMO_INFO, MINIMO_INFO)
    pag.Bind(wx.EVT_SIZE,
             lambda evento: _ajustar_info(cuadro, pag, vs, evento))


def _ajustar_info(cuadro, pag, vs, evento) -> None:
    evento.Skip()
    libre = pag.GetClientSize().height - (vs.CalcMin().height
                                          - cuadro.GetMinSize().height)
    aire = cuadro.FromDIP(AIRE)
    renglones = (libre - aire) // max(1, cuadro.GetCharHeight())
    a_medida(cuadro, MINIMO_INFO, max(MINIMO_INFO, renglones))
