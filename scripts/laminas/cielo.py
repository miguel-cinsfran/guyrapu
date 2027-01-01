# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El cielo de Guy, pintado: cielo, nubes, estrellas, sol y luna."""
import cv2
import numpy as np

from guyrapu.ui.guy import escena
from scripts.laminas.pincel import (
    ARR, H, K, W, Capa, mez, rgb, ruido, suave)

# arriba, medio, horizonte, sacados de escena.CIELOS.
CIELOS = {par: valores[:3] for par, valores in escena.CIELOS.items()}
ASTRO_X, HORIZONTE = 78, 128


def fondo_liso(par):
    a, b, d = map(rgb, CIELOS[par])
    y = (np.arange(H) / K + ARR - (-148)) / (HORIZONTE + 148)
    t = np.clip(y, 0, 1)[:, None, None]
    col = np.where(
        t < .6, a + (b - a) * suave(0, .6, t),
        b + (d - b) * suave(.6, 1, t))
    return np.broadcast_to(col, (H, W, 3)).astype(np.float32).copy()


def cielo(par):
    c = Capa()
    a, b, d = map(rgb, CIELOS[par])
    y = (np.arange(H) / K + ARR - (-148)) / (HORIZONTE + 148)
    t = np.clip(y, 0, 1)[:, None, None]
    col = np.where(
        t < .6, a + (b - a) * suave(0, .6, t),
        b + (d - b) * suave(.6, 1, t))
    c.c = np.broadcast_to(col, (H, W, 3)).astype(np.float32).copy()
    c.a[:] = 1
    if par[0] == "noche":
        yy, xx = np.mgrid[0:H, 0:W]
        via = ruido(H, W, (240, 180), 4) * np.exp(
            -((xx * .55 + yy * .8 - 640) / 170.) ** 2)
        c.poner(
            0, 0, (via * .22 * (1 - t[..., 0])).astype(np.float32),
            rgb("#9FD0E6"))
        az = np.random.default_rng(5)
        for _i in range(170):
            x, yy = az.uniform(-18, 218), az.uniform(-146, 96)
            q = az.random() ** 6
            op = (.30 + .65 * q) * (1 - suave(20, 116, yy)) * (abs(x - ASTRO_X) > 34)
            tono = ("#F4EBDA", "#E8EEF2", "#D6E4EE")[int(az.integers(3))]
            c.bola(x, yy, .30 + .72 * q, tono, tono, "#FFFDF6", op=op, borde=.35)
    return c


def estrellas():
    """Solo las estrellas del cielo de noche, como capa suelta."""
    c = cielo(("noche", "leyendo"))
    f = fondo_liso(("noche", "leyendo"))
    d = np.clip((c.c - f) / np.maximum(1 - f, .05), 0, 1)
    c.a = d.max(2)
    c.c = np.where(
        c.a[..., None] > .004,
        np.clip(d / np.maximum(d.max(2, keepdims=True), .004), 0, 1),
        1).astype(np.float32)
    c.a = np.where(c.a > .012, c.a, 0)
    return c


def nube(c, x, y, ancho, semilla, noche=False, op=1.0, tormenta=False,
         cimas=((0, 1),), chata=1.0):
    """Un cúmulo: base plana y lomos redondos con luz arriba y sombra abajo."""
    az = np.random.default_rng(semilla)
    w, h = int(ancho * K * 1.5), int(ancho * K * .95)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    alt = np.zeros((h, w), np.float32)
    bx, by = w / 2, h * .72
    for i in range(34):
        u = az.uniform(-1, 1)
        lomo = max(
            alto * max(0, 1 - abs(u - cima) / (1 + abs(cima)))
            for cima, alto in cimas)
        r = ancho * K * (.10 + .17 * lomo * az.uniform(.55, 1.05)) * chata
        cx = bx + u * ancho * K * .46
        cy = (by - r * (az.uniform(.25, .75) * (1 - abs(u) ** 3)
                        + 1.02 * abs(u) ** 3)
              - lomo ** .7 * ancho * K * .14 * chata * az.random())
        d2 = (xx - cx) ** 2 + ((yy - cy) * 1.06) ** 2
        alt = np.maximum(
            alt, np.sqrt(np.clip(r * r - d2, 0, None)) + (alt > 0) * 0)
    alt *= 1 - suave(by - 2, by + ancho * K * .05, yy)
    alt = cv2.GaussianBlur(alt, (0, 0), ancho * K * .010)
    n = cv2.GaussianBlur(
        ruido(h, w, 90, semilla + 3, octavas=3), (0, 0), 5) - .5
    gx, gy = np.gradient(
        cv2.GaussianBlur(alt, (0, 0), ancho * K * .018)
        + n * ancho * K * .05)[::-1]
    lam = np.clip(
        (.45 * gx + .75 * gy) * .55 + .60
        - .30 * suave(by - ancho * K * .34, by, yy), 0, 1)[..., None]
    if tormenta:
        A, B, C = map(rgb, ("#343C43", "#5C6870", "#98A2A5"))
    elif noche:
        A, B, C = map(rgb, ("#22384A", "#345061", "#5D7888"))
    else:
        A, B, C = map(rgb, ("#BCC9CC", "#DFE3DE", "#F6F3EA"))
    col = np.where(lam < .5, A + (B - A) * lam * 2, B + (C - B) * (lam * 2 - 1))
    # El borde se deshilacha y la base se funde: es vapor, no una pieza maciza.
    hebra = cv2.GaussianBlur(
        ruido(h, w, 26, semilla + 8, octavas=4), (0, 0), 1.6) - .5
    m = suave(
        ancho * K * .010, ancho * K * .125,
        alt + (n * .07 + hebra * .11) * ancho * K)
    m = m * suave(0, ancho * K * .022, alt) * (
        1 - .55 * suave(by - ancho * K * .13, by + ancho * K * .03, yy))
    X, Y = c.px(x, y)
    c.poner(
        int(X - w / 2), int(Y - h * .72), (m * op).astype(np.float32),
        col.astype(np.float32))


def sol(c, x, y, r, brillo=1.0):
    """El sol de mañana: el centro casi blanco, el borde cálido y el aire encendido alrededor."""
    X, Y = c.px(x, y)
    yy, xx = np.mgrid[0:c.H, 0:c.W].astype(np.float32)
    xx, yy = (xx - X) / (r * K), (yy - Y) / (r * K)
    d = np.hypot(xx, yy)
    n = cv2.GaussianBlur(ruido(c.H, c.W, 60, 12, octavas=4), (0, 0), 2) - .5
    aire = np.clip(1 - d / 3.3, 0, 1) ** 2 * .62 * (1 + .45 * n)
    c.poner(0, 0, np.clip(aire * brillo, 0, 1).astype(np.float32), rgb("#FFE9B0"))
    cuerpo = rgb("#FFFCEE") + (
        rgb("#FBD987") - rgb("#FFFCEE")) * suave(.35, 1.05, d + n * .25)[..., None]
    c.poner(0, 0, (1 - suave(.90, 1.06, d + n * .06)).astype(np.float32), cuerpo.astype(np.float32))


def luna(c, x, y, r, dorada=0.0):
    """Luna creciente con mares suaves, resplandor y la parte en sombra apenas visible."""
    luz = mez("#A9D6EE", "#FFDF9A", dorada)
    c.halo(x, y, r * 3.6, luz, .30 + .10 * dorada, 2.4)
    c.halo(x, y, r * 1.9, luz, .22, 1.4)
    R = r * K
    k = int(R) + 3
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1].astype(np.float32) / R
    d = np.hypot(xx, yy)
    X, Y = c.px(x, y)
    disco = 1 - suave(.975, 1.012, d)
    n1 = cv2.GaussianBlur(
        ruido(2 * k + 1, 2 * k + 1, k * .62, 21, octavas=4),
        (0, 0), k * .02)
    # La parte en sombra es cielo: el resplandor no pasa por delante de ella.
    filas, columnas = np.ogrid[:c.H, :c.W]
    c.a *= suave(.975, 1.012, np.hypot(columnas - X, filas - Y) / R)
    c.poner(
        int(round(X)) - k, int(round(Y)) - k,
        (disco * .55).astype(np.float32),
        (mez("#26394B", "#3A4247", dorada)
         * (.86 + .28 * n1[..., None])).astype(np.float32))
    corte = np.hypot(xx - .50, yy + .16)
    ilum = suave(.84, 1.02, corte)
    A = mez("#C3D3DE", "#E9CB86", dorada)
    B = mez("#FFFFFF", "#FFF7DE", dorada)
    tono = A + (B - A) * suave(.36, .60, n1)[..., None]
    for cx, cy, cr in (
            (-.66, .10, .13), (-.50, .55, .10), (-.70, -.36, .09),
            (-.86, .30, .06), (-.40, .80, .07)):
        q = np.hypot(xx - cx, yy - cy) / cr
        borde = np.exp(-((q - 1.0) / .18) ** 2) * np.clip(
            .5 - (xx - cx + yy - cy) / cr * .5, -1, 1)
        tono = tono * (1 - (.12 * (1 - suave(.7, 1.0, q)))[..., None]) + (
            .07 * borde)[..., None]
    tono = tono * (
        .80 + .20 * np.sqrt(np.clip(1 - d * d, 0, 1)))[..., None]
    c.poner(
        int(round(X)) - k, int(round(Y)) - k,
        (ilum * disco).astype(np.float32),
        np.clip(tono, 0, 1).astype(np.float32))
