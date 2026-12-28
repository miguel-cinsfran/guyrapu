# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Iconos de las categorías de Preferencias, salidos del material de Phosphor.

Trazos de Phosphor Icons, licencia MIT, Copyright (c) 2023 Phosphor Icons.
"""

from __future__ import annotations

import math
import re

import wx

_TOKENOS = re.compile(
    r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
_ANALIZADOS: dict[str, list[list[tuple[float, float]]]] = {}

TRAZOS = {
    "app-window": (
        "M216,40H40A16,16,0,0,0,24,56V200a16,16,0,0,0,16,16H216a16,16,0,0,0,16-16V56A16,16,"
        "0,0,0,216,40ZM68,96A12,12,0,1,1,80,84,12,12,0,0,1,68,96Zm40,0a12,12,0,1,1,12-12A12"
        ",12,0,0,1,108,96Z"
    ),
    "bird": (
        "M236.44,73.34,213.21,57.86A60,60,0,0,0,156,16h-.29C122.79,16.16,96,43.47,96,"
        "76.89V96.63L11.63,197.88l-.1.12A16,16,0,0,0,24,224h88A104.11,104.11,0,0,0,216,"
        "120V100.28l20.44-13.62a8,8,0,0,0,0-13.32ZM126.15,133.12l-60,72a8,8,0,1,1-12.29"
        "-10.24l60-72a8,8,0,1,1,12.29,10.24ZM164,80a12,12,0,1,1,12-12A12,12,0,0,1,164,80Z"
    ),
    "bell-ringing": (
        "M224,71.1a8,8,0,0,1-10.78-3.42,94.13,94.13,0,0,0-33.46-36.91,8,8,0,1,1,8.54-13.54,"
        "111.46,111.46,0,0,1,39.12,43.09A8,8,0,0,1,224,71.1ZM35.71,72a8,8,0,0,0,7.1-4.32A94"
        ".13,94.13,0,0,1,76.27,30.77a8,8,0,1,0-8.54-13.54A111.46,111.46,0,0,0,28.61,60.32,8"
        ",8,0,0,0,35.71,72Zm186.1,103.94A16,16,0,0,1,208,200H167.2a40,40,0,0,1-78.4,0H48a16"
        ",16,0,0,1-13.79-24.06C43.22,160.39,48,138.28,48,112a80,80,0,0,1,160,0C208,138.27,2"
        "12.78,160.38,221.81,175.94ZM150.62,200H105.38a24,24,0,0,0,45.24,0Z"
    ),
    "book-open-text": (
        "M232,48H168a32,32,0,0,0-32,32v87.73a8.17,8.17,0,0,1-7.47,8.25,8,8,0,0,1-8.53-8V80A"
        "32,32,0,0,0,88,48H24a8,8,0,0,0-8,8V200a8,8,0,0,0,8,8H96a24,24,0,0,1,24,23.94,7.9,7"
        ".9,0,0,0,5.12,7.55A8,8,0,0,0,136,232a24,24,0,0,1,24-24h72a8,8,0,0,0,8-8V56A8,8,0,0"
        ",0,232,48ZM208,168H168.27a8.17,8.17,0,0,1-8.25-7.47,8,8,0,0,1,8-8.53h39.73a8.17,8."
        "17,0,0,1,8.25,7.47A8,8,0,0,1,208,168Zm0-32H168.27a8.17,8.17,0,0,1-8.25-7.47,8,8,0,"
        "0,1,8-8.53h39.73a8.17,8.17,0,0,1,8.25,7.47A8,8,0,0,1,208,136Zm0-32H168.27A8.17,8.1"
        "7,0,0,1,160,96.53,8,8,0,0,1,168,88h39.73A8.17,8.17,0,0,1,216,95.47,8,8,0,0,1,208,1"
        "04Z"
    ),
    "broadcast": (
        "M168,128a40,40,0,1,1-40-40A40,40,0,0,1,168,128Zm40,0a79.74,79.74,0,0,0-20.37-53.33"
        ",8,8,0,1,0-11.92,10.67,64,64,0,0,1,0,85.33,8,8,0,0,0,11.92,10.67A79.79,79.79,0,0,0"
        ",208,128ZM80.29,85.34A8,8,0,1,0,68.37,74.67a79.94,79.94,0,0,0,0,106.67,8,8,0,0,0,1"
        "1.92-10.67,63.95,63.95,0,0,1,0-85.33Zm158.28-4A119.48,119.48,0,0,0,213.71,44a8,8,0"
        ",1,0-11.42,11.2,103.9,103.9,0,0,1,0,145.56A8,8,0,1,0,213.71,212,120.12,120.12,0,0,"
        "0,238.57,81.29ZM32.17,168.48A103.9,103.9,0,0,1,53.71,55.22,8,8,0,1,0,42.29,44a119."
        "87,119.87,0,0,0,0,168,8,8,0,1,0,11.42-11.2A103.61,103.61,0,0,1,32.17,168.48Z"
    ),
    "download-simple": (
        "M224,144v64a8,8,0,0,1-8,8H40a8,8,0,0,1-8-8V144a8,8,0,0,1,16,0v56H208V144a8,8,0,0,1"
        ",16,0Zm-101.66,5.66a8,8,0,0,0,11.32,0l40-40A8,8,0,0,0,168,96H136V32a8,8,0,0,0-16,0"
        "V96H88a8,8,0,0,0-5.66,13.66Z"
    ),
    "funnel": (
        "M227.81,66.76l-.08.09L160,139.17v55.49A16,16,0,0,1,152.87,208l-32,21.34A16,16,0,0,"
        "1,96,216V139.17L28.27,66.85l-.08-.09A16,16,0,0,1,40,40H216a16,16,0,0,1,11.84,26.76"
        "Z"
    ),
    "info": (
        "M128,24A104,104,0,1,0,232,128,104.11,104.11,0,0,0,128,24Zm-4,48a12,12,0,1,1-12,12A"
        "12,12,0,0,1,124,72Zm12,112a16,16,0,0,1-16-16V128a8,8,0,0,1,0-16,16,16,0,0,1,16,16v"
        "40a8,8,0,0,1,0,16Z"
    ),
    "keyboard": (
        "M224,48H32A16,16,0,0,0,16,64V192a16,16,0,0,0,16,16H224a16,16,0,0,0,16-16V64A16,16,"
        "0,0,0,224,48ZM64,168H48a8,8,0,0,1,0-16H64a8,8,0,0,1,0,16Zm96,0H96a8,8,0,0,1,0-16h6"
        "4a8,8,0,0,1,0,16Zm48,0H192a8,8,0,0,1,0-16h16a8,8,0,0,1,0,16Zm0-32H48a8,8,0,0,1,0-1"
        "6H208a8,8,0,0,1,0,16Zm0-32H48a8,8,0,0,1,0-16H208a8,8,0,0,1,0,16Z"
    ),
    "magic-wand": (
        "M248,152a8,8,0,0,1-8,8H224v16a8,8,0,0,1-16,0V160H192a8,8,0,0,1,0-16h16V128a8,8,0,0"
        ",1,16,0v16h16A8,8,0,0,1,248,152ZM56,72H72V88a8,8,0,0,0,16,0V72h16a8,8,0,0,0,0-16H8"
        "8V40a8,8,0,0,0-16,0V56H56a8,8,0,0,0,0,16ZM184,192h-8v-8a8,8,0,0,0-16,0v8h-8a8,8,0,"
        "0,0,0,16h8v8a8,8,0,0,0,16,0v-8h8a8,8,0,0,0,0-16ZM219.31,80,80,219.31a16,16,0,0,1-2"
        "2.62,0L36.68,198.63a16,16,0,0,1,0-22.63L176,36.69a16,16,0,0,1,22.63,0l20.68,20.68A"
        "16,16,0,0,1,219.31,80ZM208,68.69,187.31,48l-32,32L176,100.69Z"
    ),
    "music-notes": (
        "M212.92,17.71a7.89,7.89,0,0,0-6.86-1.46l-128,32A8,8,0,0,0,72,56V166.1A36,36,0,1,0,"
        "88,196V102.25l112-28V134.1A36,36,0,1,0,216,164V24A8,8,0,0,0,212.92,17.71Z"
    ),
    "play-circle": (
        "M128,24A104,104,0,1,0,232,128,104.11,104.11,0,0,0,128,24Zm40.55,110.58-52,36A8,8,0"
        ",0,1,104,164V92a8,8,0,0,1,12.55-6.58l52,36a8,8,0,0,1,0,13.16Z"
    ),
    "plugs-connected": (
        "M88.57,35A8,8,0,0,1,103.43,29l8,20A8,8,0,0,1,96.57,55ZM29,103.43l20,8A8,8,0,1,0,55"
        ",96.57l-20-8A8,8,0,0,0,29,103.43ZM227,152.57l-20-8A8,8,0,1,0,201,159.43l20,8A8,8,0"
        ",0,0,227,152.57ZM159.43,201A8,8,0,0,0,144.57,207l8,20A8,8,0,1,0,167.43,221ZM237.91"
        ",18.52a8,8,0,0,0-11.5-.18L174,70.75l-5.38-5.38a32,32,0,0,0-45.28,0L106.14,82.54a4,"
        "4,0,0,0,0,5.66l61.7,61.66a4,4,0,0,0,5.66,0l16.74-16.74a32.76,32.76,0,0,0,9.81-22.5"
        "2,31.82,31.82,0,0,0-9.37-23.17l-5.38-5.37,52.2-52.17A8.22,8.22,0,0,0,237.91,18.52Z"
        "M85.64,90.34a8,8,0,0,0-11.49.18,8.22,8.22,0,0,0,.41,11.37L80.67,108,65.34,123.31A3"
        "1.82,31.82,0,0,0,56,146.47,32.75,32.75,0,0,0,65.77,169l5,4.94L18.49,226.13a8.21,8."
        "21,0,0,0-.61,11.1,8,8,0,0,0,11.72.43L82,185.25l5.37,5.38a32.1,32.1,0,0,0,45.29,0L1"
        "48,175.31l6.34,6.35a8,8,0,0,0,11.32-11.32Z"
    ),
    "queue": (
        "M208,32H48A16,16,0,0,0,32,48V208a16,16,0,0,0,16,16H208a16,16,0,0,0,16-16V48A16,16,"
        "0,0,0,208,32ZM64,72H192a8,8,0,0,1,0,16H64a8,8,0,0,1,0-16Zm40,112H64a8,8,0,0,1,0-16"
        "h40a8,8,0,0,1,0,16Zm0-48H64a8,8,0,0,1,0-16h40a8,8,0,0,1,0,16Zm92.44,22.66-48,32A8,"
        "8,0,0,1,144,192a8,8,0,0,1-8-8V120a8,8,0,0,1,12.44-6.66l48,32a8,8,0,0,1,0,13.32Z"
    ),
    "robot": (
        "M200,48H136V16a8,8,0,0,0-16,0V48H56A32,32,0,0,0,24,80V192a32,32,0,0,0,32,32H200a32"
        ",32,0,0,0,32-32V80A32,32,0,0,0,200,48ZM172,96a12,12,0,1,1-12,12A12,12,0,0,1,172,96"
        "ZM96,184H80a16,16,0,0,1,0-32H96ZM84,120a12,12,0,1,1,12-12A12,12,0,0,1,84,120Zm60,6"
        "4H112V152h32Zm32,0H160V152h16a16,16,0,0,1,0,32Z"
    ),
    "sliders-horizontal": (
        "M32,80a8,8,0,0,1,8-8H77.17a28,28,0,0,1,53.66,0H216a8,8,0,0,1,0,16H130.83a28,28,0,0"
        ",1-53.66,0H40A8,8,0,0,1,32,80Zm184,88H194.83a28,28,0,0,0-53.66,0H40a8,8,0,0,0,0,16"
        "H141.17a28,28,0,0,0,53.66,0H216a8,8,0,0,0,0-16Z"
    ),
    "speaker-high": (
        "M160,32.25V223.69a8.29,8.29,0,0,1-3.91,7.18,8,8,0,0,1-9-.56l-65.57-51A4,4,0,0,1,80"
        ",176.16V79.84a4,4,0,0,1,1.55-3.15l65.57-51a8,8,0,0,1,10,.16A8.27,8.27,0,0,1,160,32"
        ".25ZM60,80H32A16,16,0,0,0,16,96v64a16,16,0,0,0,16,16H60a4,4,0,0,0,4-4V84A4,4,0,0,0"
        ",60,80Zm126.77,20.84a8,8,0,0,0-.72,11.3,24,24,0,0,1,0,31.72,8,8,0,1,0,12,10.58,40,"
        "40,0,0,0,0-52.88A8,8,0,0,0,186.74,100.84Zm40.89-26.17a8,8,0,1,0-11.92,10.66,64,64,"
        "0,0,1,0,85.34,8,8,0,1,0,11.92,10.66,80,80,0,0,0,0-106.66Z"
    ),
    "tiktok-logo": (
        "M232,80v40a8,8,0,0,1-8,8,103.25,103.25,0,0,1-48-11.71V156a76,76,0,0,1-152,0c0-36.9"
        ",26.91-69.52,62.6-75.88A8,8,0,0,1,96,88v42.69a8,8,0,0,1-4.57,7.23A20,20,0,1,0,120,"
        "156V24a8,8,0,0,1,8-8h40a8,8,0,0,1,8,8,48.05,48.05,0,0,0,48,48A8,8,0,0,1,232,80Z"
    ),
    "user-sound": (
        "M198.13,202.85A8,8,0,0,1,192,216H24a8,8,0,0,1-6.12-13.15c14.94-17.78,33.52-30.41,5"
        "4.17-37.17a68,68,0,1,1,71.9,0C164.6,172.44,183.18,185.07,198.13,202.85ZM196.86,61."
        "39a8,8,0,0,0-4.22,10.5,92.26,92.26,0,0,1,0,72.22,8,8,0,1,0,14.72,6.29,108.36,108.3"
        "6,0,0,0,0-84.8A8,8,0,0,0,196.86,61.39Zm39.85-8.54a8,8,0,1,0-14.7,6.3,124.43,124.43"
        ",0,0,1,0,97.7,8,8,0,1,0,14.7,6.3,140.34,140.34,0,0,0,0-110.3Z"
    ),
    "video-camera": (
        "M192,72V184a16,16,0,0,1-16,16H32a16,16,0,0,1-16-16V72A16,16,0,0,1,32,56H176A16,16,"
        "0,0,1,192,72Zm58,.25a8.23,8.23,0,0,0-6.63,1.22L209.78,95.86A4,4,0,0,0,208,99.19v57"
        ".62a4,4,0,0,0,1.78,3.33l33.78,22.52a8,8,0,0,0,8.58.19,8.33,8.33,0,0,0,3.86-7.17V80"
        "A8,8,0,0,0,250,72.25Z"
    ),
    "youtube-logo": (
        "M234.33,69.52a24,24,0,0,0-14.49-16.4C185.56,39.88,131,40,128,40s-57.56-.12-91.84,1"
        "3.12a24,24,0,0,0-14.49,16.4C19.08,79.5,16,97.74,16,128s3.08,48.5,5.67,58.48a24,24,"
        "0,0,0,14.49,16.41C69,215.56,120.4,216,127.34,216h1.32c6.94,0,58.37-.44,91.18-13.11"
        "a24,24,0,0,0,14.49-16.41c2.59-10,5.67-28.22,5.67-58.48S236.92,79.5,234.33,69.52Zm-"
        "73.74,65-40,28A8,8,0,0,1,108,156V100a8,8,0,0,1,12.59-6.55l40,28a8,8,0,0,1,0,13.1Z"
    ),
}


def _angulo(ux, uy, vx, vy):
    return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)


def _curva(actual, c1, c2, destino, pasos=12):
    x0, y0 = actual
    x1, y1 = c1
    x2, y2 = c2
    x3, y3 = destino
    puntos = []
    for paso in range(1, pasos + 1):
        t = paso / pasos
        u = 1 - t
        puntos.append((
            u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2
            + t * t * t * x3,
            u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2
            + t * t * t * y3))
    puntos[-1] = destino
    return puntos


def _arco(actual, rx, ry, giro, mayor, barrido, destino):
    x1, y1 = actual
    x2, y2 = destino
    if not rx or not ry or actual == destino:
        return [destino]
    rx, ry = abs(rx), abs(ry)
    coseno, seno = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p = coseno * dx + seno * dy
    y1p = -seno * dx + coseno * dy
    ajuste = x1p * x1p / (rx * rx) + y1p * y1p / (ry * ry)
    if ajuste > 1:
        raiz = math.sqrt(ajuste)
        rx, ry = rx * raiz, ry * raiz
    numerador = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    denominador = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    factor = math.sqrt(max(0.0, numerador / denominador)) if denominador else 0.0
    if bool(mayor) == bool(barrido):
        factor = -factor
    cxp = factor * rx * y1p / ry
    cyp = -factor * ry * x1p / rx
    cx = coseno * cxp - seno * cyp + (x1 + x2) / 2
    cy = seno * cxp + coseno * cyp + (y1 + y2) / 2
    inicial = _angulo(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    delta = _angulo((x1p - cxp) / rx, (y1p - cyp) / ry,
                    (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not barrido and delta > 0:
        delta -= 2 * math.pi
    elif barrido and delta < 0:
        delta += 2 * math.pi
    pasos = max(2, int(abs(delta) / (math.pi / 16)) + 1)
    puntos = []
    for paso in range(1, pasos + 1):
        t = inicial + delta * paso / pasos
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        puntos.append((coseno * ex - seno * ey + cx,
                       seno * ex + coseno * ey + cy))
    puntos[-1] = destino
    return puntos


def _punto(tokens, i, rel, x, y):
    nx, ny = float(tokens[i]), float(tokens[i + 1])
    return (nx + x, ny + y) if rel else (nx, ny)


def _paso_curva(tokens, i, nombre, rel, x, y, control):
    if nombre == "C":
        valores = [float(t) for t in tokens[i:i + 6]]
        i += 6
        c1 = ((valores[0] + x, valores[1] + y) if rel
              else tuple(valores[:2]))
        c2 = ((valores[2] + x, valores[3] + y) if rel
              else tuple(valores[2:4]))
        destino = ((valores[4] + x, valores[5] + y) if rel
                   else tuple(valores[4:6]))
    else:
        valores = [float(t) for t in tokens[i:i + 4]]
        i += 4
        c1 = ((2 * x - control[0], 2 * y - control[1]) if control
              else (x, y))
        c2 = ((valores[0] + x, valores[1] + y) if rel
              else tuple(valores[:2]))
        destino = ((valores[2] + x, valores[3] + y) if rel
                   else tuple(valores[2:4]))
    return _curva((x, y), c1, c2, destino), destino, c2, i


def _paso_recto(tokens, i, nombre, rel, x, y, inicio, sub, figuras):
    if nombre == "M":
        punto = _punto(tokens, i, rel, x, y)
        if len(sub) > 1:
            figuras.append(sub)
        x, y = inicio = punto
        return x, y, inicio, [(x, y)], "l" if rel else "L", i + 2
    if nombre == "L":
        punto = _punto(tokens, i, rel, x, y)
        x, y = punto
        sub.append(punto)
        return x, y, inicio, sub, "l" if rel else "L", i + 2
    valor = float(tokens[i])
    if nombre == "H":
        x = x + valor if rel else valor
    else:
        y = y + valor if rel else valor
    sub.append((x, y))
    return x, y, inicio, sub, nombre.lower() if rel else nombre, i + 1


def _analizar(texto):
    tokens = _TOKENOS.findall(texto)
    i = 0
    x = y = 0.0
    inicio = (0.0, 0.0)
    sub: list[tuple[float, float]] = []
    figuras = []
    comando = None
    control = None
    while i < len(tokens):
        if tokens[i].isalpha():
            comando = tokens[i]
            i += 1
            if comando in "Zz":
                if len(sub) > 1:
                    figuras.append(sub)
                sub = []
                x, y = inicio
                control = None
                continue
        elif comando is None:
            raise ValueError("trazo sin comando")
        rel = comando.islower()
        nombre = comando.upper()
        if nombre in ("M", "L", "H", "V"):
            x, y, inicio, sub, comando, i = _paso_recto(
                tokens, i, nombre, rel, x, y, inicio, sub, figuras)
            control = None
        elif nombre in ("C", "S"):
            puntos, punto, control, i = _paso_curva(
                tokens, i, nombre, rel, x, y, control)
            sub.extend(puntos)
            x, y = punto
        elif nombre == "A":
            valores = [float(t) for t in tokens[i:i + 7]]
            i += 7
            punto = ((valores[5] + x, valores[6] + y) if rel
                     else (valores[5], valores[6]))
            sub.extend(_arco((x, y), valores[0], valores[1], valores[2],
                             int(valores[3]), int(valores[4]), punto))
            x, y = punto
            control = None
        else:
            raise ValueError(f"comando de trazo no admitido: {comando}")
    if len(sub) > 1:
        figuras.append(sub)
    return figuras


def _figuras(nombre):
    figuras = _ANALIZADOS.get(nombre)
    if figuras is None:
        trazo = TRAZOS.get(nombre)
        figuras = _analizar(trazo) if trazo else []
        _ANALIZADOS[nombre] = figuras
    return figuras


def dibujar(gc, nombre, x, y, lado, color):
    """Pinta el icono pedido en el cuadrado de `lado` que empieza en (x, y)."""
    figuras = _figuras(nombre)
    if not figuras:
        return
    escala = lado / 256.0
    ruta = gc.CreatePath()
    for figura in figuras:
        for indice, (px, py) in enumerate(figura):
            punto = (x + px * escala, y + py * escala)
            if indice == 0:
                ruta.MoveToPoint(*punto)
            else:
                ruta.AddLineToPoint(*punto)
        ruta.CloseSubpath()
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(color))
    gc.FillPath(ruta)
