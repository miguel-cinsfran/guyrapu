# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibujo y medidas del panel para buscar en Guyrapu."""

from __future__ import annotations

import unicodedata

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import tema
from guyrapu.ui.guy import laminas
from guyrapu.ui.skin import iconos_categorias, iconos_riel, letra, lienzo, listas
from guyrapu.ui.tema import _T

ANCHO, MARGEN_LATERAL, Y_ARRIBA = 640, 24, 80
ALTO_CAMPO, MARGEN_CAMPO, LUPA, HUECO_LUPA, LETRA_CAMPO = 60, 20, 22, 12, 20
ALTO_FILA, MARGEN_FILA, INTERIOR_FILA, ICONO_FILA, HUECO_ICONO = 56, 8, 12, 22, 12
LETRA_NOMBRE, LETRA_LUGAR = 17, 15
LETRA_ESTADO, LETRA_TECLA, MARGEN_TECLA, HUECO_TECLA = 15, 14, 7, 4
MARGEN_TECLA_ALTO = 3
HUECO_DERECHA, MAX_FILAS, PIE, LETRA_PIE, HUECO_PIE = 12, 7, 36, 14, 8
TITULO_ARRIBA, TITULO_ABAJO, TITULO_FUENTE = 12, 8, 15
FLOR, FLOR_HUECO, VACIO_ARRIBA, VACIO_ABAJO = 36, 8, 28, 24
LETRA_FRASE, LETRA_AYUDA, HUECO_AYUDA, SALTO = 17, 15, 4, 7
RADIO_FILA, RADIO_TECLA, GROSOR_BARRA, GROSOR_LINEA = 8, 4, 3, 1

# Traductores: estado de un comando que no se puede usar ahora.
NO_DISPONIBLE = N_("No disponible ahora")


def texto_resultado(resultado) -> str:
    partes = [resultado.nombre, resultado.lugar]
    estado = resultado.estado if resultado.disponible else _(NO_DISPONIBLE)
    if estado:
        partes.append(estado)
    if resultado.atajo:
        partes.append(resultado.atajo)
    return ", ".join(partes)


# Traductores: posición en la lista; {fila} es el resultado y {n} de {total}.
POSICION = N_("{fila}, {n} de {total}")


def texto_con_posicion(resultado, indice, total) -> str:
    return _(POSICION).format(
        fila=texto_resultado(resultado), n=indice + 1, total=total)


def color_borde():
    """El borde del panel: adorno en claro y el gris verdoso en oscuro."""
    if _T.surface.GetLuminance() >= 0.5:
        return _T.edge
    return wx.Colour(red=0x4A, green=0x60, blue=0x63)


def palabras_consulta(texto) -> list[str]:
    """Palabras normalizadas de lo escrito, para marcar coincidencias."""
    return _normal_para_marcar(str(texto or ""))[0].split()


def _normal_para_marcar(texto: str) -> tuple[str, list[int]]:
    """Texto comparable carácter a carácter, con el índice original de cada uno."""
    letras = []
    indices = []
    for indice, caracter in enumerate(texto):
        base = "".join(
            parte for parte in unicodedata.normalize("NFKD", caracter)
            if not unicodedata.combining(parte))
        base = base.casefold()
        for uno in base:
            letras.append(uno)
            indices.append(indice)
    return "".join(letras), indices


def marcas_de(nombre: str, palabras) -> list[bool]:
    """Marca las letras del nombre que coinciden con alguna palabra buscada."""
    normal, indices = _normal_para_marcar(nombre)
    marcas = [False] * len(nombre)
    for palabra in palabras:
        palabra = _normal_para_marcar(str(palabra))[0]
        if not palabra:
            continue
        inicio = 0
        while True:
            posicion = normal.find(palabra, inicio)
            if posicion < 0:
                break
            for uno in range(posicion, posicion + len(palabra)):
                original = indices[uno]
                if 0 <= original < len(marcas):
                    marcas[original] = True
            inicio = posicion + 1
    return marcas


def _tramos_marcados(nombre: str, palabras) -> list[tuple[str, bool]]:
    marcas = marcas_de(nombre, palabras)
    tramos = []
    inicio = 0
    for indice in range(1, len(nombre) + 1):
        if indice == len(nombre) or marcas[indice] != marcas[inicio]:
            tramos.append((nombre[inicio:indice], marcas[inicio]))
            inicio = indice
    return tramos


def _ancho_tramos(dc, tramos, normal, negrita) -> int:
    total = 0
    for texto, es_negrita in tramos:
        dc.SetFont(negrita if es_negrita else normal)
        total += dc.GetTextExtent(texto)[0]
    return total


def _recortar_marcado(dc, nombre: str, palabras, ancho: int):
    if ancho <= 0:
        return "", []
    normal = letra.fuente(LETRA_NOMBRE)
    negrita = letra.fuente(LETRA_NOMBRE, True)
    tramos = _tramos_marcados(nombre, palabras)
    if _ancho_tramos(dc, tramos, normal, negrita) <= ancho:
        return nombre, marcas_de(nombre, palabras)
    puntos = "…"
    dc.SetFont(normal)
    limite = max(0, ancho - dc.GetTextExtent(puntos)[0])
    corte = len(nombre)
    while corte > 0:
        corte -= 1
        prueba = _tramos_marcados(nombre[:corte], palabras)
        if _ancho_tramos(dc, prueba, normal, negrita) <= limite:
            break
    return nombre[:corte].rstrip() + puntos, marcas_de(nombre[:corte], palabras) + [False]


def _medir_teclas(w, dc, atajo):
    teclas = tuple(parte.strip() for parte in str(atajo or "").split("+")
                   if parte.strip())
    if not teclas:
        return (), [], 0, 0
    dc.SetFont(letra.fuente(LETRA_TECLA))
    alto = dc.GetCharHeight()
    anchos = [dc.GetTextExtent(tecla)[0] + 2 * w.FromDIP(MARGEN_TECLA)
              for tecla in teclas]
    total = sum(anchos) + w.FromDIP(HUECO_TECLA) * (len(teclas) - 1)
    return teclas, anchos, total, alto


def _estado_de(resultado) -> str:
    if not resultado.disponible:
        return _(NO_DISPONIBLE)
    return resultado.estado


def _dibujar_derecha(w, dc, gc, rect, resultado, tamano, color,
                     elegida=False):
    d = w.FromDIP
    fin = tamano.x - d(INTERIOR_FILA)
    datos = _medir_teclas(w, dc, resultado.atajo)
    teclas, anchos = datos[0], datos[1]
    x_izquierda = fin
    if teclas:
        total, alto = datos[2], datos[3]
        alto_caja = alto + 2 * d(MARGEN_TECLA_ALTO)
        x = fin - total
        y = rect.top + (rect.height - alto_caja) // 2
        borde = _T.dim if elegida else color_borde()
        dc.SetFont(letra.fuente(LETRA_TECLA))
        dc.SetTextForeground(color)
        for tecla, ancho in zip(teclas, anchos):
            lienzo.redondo(gc, x, y, ancho, alto_caja,
                           d(RADIO_TECLA), None, borde, d(1))
            texto_ancho = dc.GetTextExtent(tecla)[0]
            dc.DrawText(tecla, x + (ancho - texto_ancho) // 2,
                        y + d(MARGEN_TECLA_ALTO))
            x += ancho + d(HUECO_TECLA)
        x_izquierda = fin - total - d(HUECO_DERECHA)
    estado = _estado_de(resultado)
    if estado:
        dc.SetFont(letra.fuente(LETRA_ESTADO))
        ancho_estado = dc.GetTextExtent(estado)[0]
        x_estado = x_izquierda - ancho_estado
        dc.SetTextForeground(_T.text if resultado.disponible else _T.dim)
        alto_linea = dc.GetCharHeight()
        dc.DrawText(estado, x_estado,
                    rect.top + (rect.height - alto_linea) // 2)
        x_izquierda = x_estado - d(HUECO_DERECHA)
    return x_izquierda


def _dibujar_texto(w, dc, rect, resultado, palabras, x, limite, color,
                   color_lugar):
    disponible = max(0, limite - x)
    dc.SetFont(letra.fuente(LETRA_NOMBRE))
    alto_nombre = dc.GetCharHeight()
    dc.SetFont(letra.fuente(LETRA_LUGAR))
    alto_lugar = dc.GetCharHeight()
    y = rect.top + (rect.height - (alto_nombre + alto_lugar)) // 2
    texto, marcas = _recortar_marcado(dc, resultado.nombre, palabras,
                                      disponible)
    dc.SetTextForeground(color)
    cursor, inicio = x, 0
    for indice in range(1, len(texto) + 1):
        if indice == len(texto) or marcas[indice] != marcas[inicio]:
            trozo = texto[inicio:indice]
            dc.SetFont(letra.fuente(LETRA_NOMBRE, marcas[inicio]))
            dc.DrawText(trozo, cursor, y)
            cursor += dc.GetTextExtent(trozo)[0]
            inicio = indice
    dc.SetFont(letra.fuente(LETRA_LUGAR))
    dc.SetTextForeground(color_lugar)
    lugar = wx.Control.Ellipsize(resultado.lugar, dc, wx.ELLIPSIZE_END,
                                 disponible)
    dc.DrawText(lugar, x, y + alto_nombre)


def _dibujar_icono(dc, gc, nombre, x, y, lado, color):
    """Dibuja un icono de categorías o, si vive en el riel, su mapa."""
    if nombre in iconos_categorias.TRAZOS:
        iconos_categorias.dibujar(gc, nombre, x, y, lado, color)
    elif nombre in iconos_riel.TRAZOS:
        dc.DrawBitmap(iconos_riel.icono(nombre, color, lado), x, y, True)


def _pintar_fila(w, dc, gc, tamano, indice, rect):
    resultados = getattr(w, "_resultados_vista", ())
    if not (0 <= indice < len(resultados)):
        return
    rect = wx.Rect(rect.left, rect.top, rect.right - rect.left,
                   rect.bottom - rect.top)
    resultado = resultados[indice]
    d = w.FromDIP
    elegida = w.GetSelection() == indice
    hover = getattr(w, "_hover_vista", -1) == indice
    disponible = resultado.disponible
    if elegida:
        fondo = _T.chosen if disponible else _T.soft
        barra = _T.accent if disponible else _T.dim
        lienzo.redondo(gc, 0, rect.top, tamano.x, rect.height, d(RADIO_FILA),
                       fondo)
        lienzo.redondo(gc, 0, rect.top + d(8), d(GROSOR_BARRA),
                       rect.height - d(16), d(GROSOR_BARRA) / 2, barra)
    elif hover:
        lienzo.redondo(gc, 0, rect.top, tamano.x, rect.height, d(RADIO_FILA),
                       _T.soft)
    color_teclas = _T.text if (elegida and disponible) else _T.dim
    color_texto = _T.dim if not disponible else _T.text
    color_icono = _T.accent if (elegida and disponible) else _T.dim
    x_icono = d(INTERIOR_FILA)
    lado = d(ICONO_FILA)
    _dibujar_icono(
        dc, gc, icono_de(resultado), x_icono,
        rect.top + (rect.height - lado) // 2, lado, color_icono)
    x_texto = x_icono + lado + d(HUECO_ICONO)
    limite = _dibujar_derecha(
        w, dc, gc, rect, resultado, tamano, color_teclas, elegida)
    palabras = list(getattr(w, "_consulta_vista", ()) or ())
    _dibujar_texto(w, dc, rect, resultado, palabras, x_texto, limite,
                   color_texto, _T.dim)


def _dibujar_vacio(w, dc, gc, tamano):
    from guyrapu.ui import buscar_medidas
    d = w.FromDIP
    frase = getattr(w, "_vacio_frase", "")
    ayuda = getattr(w, "_vacio_ayuda", "")
    ancho = max(1, tamano.x - 2 * d(MARGEN_CAMPO))
    lf, la, af, aa, total = buscar_medidas.bloque_vacio(
        w, dc, frase, ayuda, ancho)
    y = d(VACIO_ARRIBA)
    flor = laminas.flor(d(FLOR))
    if flor is not None:
        dc.DrawBitmap(flor, (tamano.x - d(FLOR)) // 2, y, True)
    y += d(FLOR) + d(FLOR_HUECO)
    dc.SetTextForeground(_T.text)
    dc.SetFont(letra.fuente(LETRA_FRASE, True))
    for linea in lf:
        ancho_linea = dc.GetTextExtent(linea)[0]
        dc.DrawText(linea, (tamano.x - ancho_linea) // 2, y)
        y += dc.GetCharHeight()
    if la:
        y += d(HUECO_AYUDA)
        dc.SetTextForeground(_T.dim)
        dc.SetFont(letra.fuente(LETRA_AYUDA))
        for linea in la:
            ancho_linea = dc.GetTextExtent(linea)[0]
            dc.DrawText(linea, (tamano.x - ancho_linea) // 2, y)
            y += dc.GetCharHeight()


def pintar_lista(w, dc, gc, tamano):
    """Pinta las filas visibles o el estado vacío sobre la lista nativa."""
    if tema.ALTO_CONTRASTE:
        return
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(_T.surface))
    gc.DrawRectangle(0, 0, tamano.x, tamano.y)
    if getattr(w, "_vacia_vista", True):
        _dibujar_vacio(w, dc, gc, tamano)
        return
    for indice in range(max(0, w.GetTopItem()), w.GetCount()):
        try:
            rect = listas._rect_fila(w, indice)
        except OSError:
            break
        if rect.top >= tamano.y:
            break
        _pintar_fila(w, dc, gc, tamano, indice, rect)


def pintar_panel(panel, dc, gc, tamano):
    """Pinta fondo, borde, la franja del campo, la lupa y las líneas."""
    if tema.ALTO_CONTRASTE:
        return
    d = panel.FromDIP
    borde = color_borde()
    if getattr(panel, "_borde_sistema", False):
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.surface))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
    else:
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, 0,
                       _T.surface, borde, d(1))
    pluma = wx.GraphicsPenInfo(borde).Width(d(GROSOR_LINEA))
    gc.SetPen(gc.CreatePen(pluma))
    gc.StrokeLine(d(MARGEN_CAMPO), d(ALTO_CAMPO),
                  tamano.x - d(MARGEN_CAMPO), d(ALTO_CAMPO))
    pie_y = getattr(panel, "_pie_y", 0)
    if pie_y:
        gc.StrokeLine(0, pie_y, tamano.x, pie_y)
    lado = d(LUPA)
    mapa = iconos_riel.icono("magnifying-glass", _T.dim, lado)
    dc.DrawBitmap(mapa, d(MARGEN_CAMPO),
                  (d(ALTO_CAMPO) - lado) // 2, True)


def vestir_panel(panel) -> None:
    if tema.ALTO_CONTRASTE:
        return
    lienzo.lienzo(panel, lambda dc, gc, tamano:
                  pintar_panel(panel, dc, gc, tamano))


def vestir_lista(lista) -> None:
    if tema.ALTO_CONTRASTE:
        return
    listas._enviar(lista, 0x1A0, 0, lista.FromDIP(ALTO_FILA))
    lienzo.lienzo(lista, lambda dc, gc, tamano:
                  pintar_lista(lista, dc, gc, tamano))
    lienzo.al_cambiar(lista, *lienzo.RATON, *lienzo.FOCO, wx.EVT_LISTBOX,
                      wx.EVT_KEY_DOWN, wx.EVT_MOUSEWHEEL, wx.EVT_SCROLLWIN)


def _es_descarga(resultado) -> bool:
    nombre = str(resultado.nombre or "")
    return (nombre.startswith(_("Descargar"))
            or nombre == _("Administrador de descargas"))


def icono_de(resultado) -> str:
    """El icono del resultado, sacado de su menú o de su categoría."""
    if resultado.tipo == "opcion":
        from guyrapu.core import categorias_preferencias
        lugar = resultado.lugar
        pref = _("Preferencias")
        categoria = (resultado.nombre if lugar == pref
                     else lugar.split(", ", 1)[-1])
        for clave, icono in categorias_preferencias.ICONOS.items():
            if _(clave) == categoria:
                return icono
        return "sliders-horizontal"
    if resultado.tipo == "comando" and _es_descarga(resultado):
        return "download-simple"
    def _menu(etiqueta):
        return wx.Control.RemoveMnemonics(_(etiqueta))
    if (resultado.nombre == _("Preferencias")
            and str(resultado.lugar or "").split(",", 1)[0]
            == _menu("&Herramientas")):
        return "gear"
    por_menu = {
        _menu("&Archivo"): "plugs-connected",
        _menu("&Ver"): "app-window",
        _menu("&Chat"): "chat-centered-dots",
        _menu("Vo&z"): "speaker-high",
        _menu("&Reproductor"): "play-circle",
        _menu("&Transmisión"): "broadcast",
        _menu("&OBS"): "broadcast",
        _menu("&Interacción"): "hand-waving",
        _menu("&Música"): "music-notes",
        _menu("&Herramientas"): "sliders-horizontal",
        _menu("A&yuda"): "question",
    }
    menu = str(resultado.lugar or "").split(",", 1)[0]
    return por_menu.get(menu, "terminal-window")
