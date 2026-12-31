# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pincel: capas RGBA en numpy, ruido, esferas con luz y mallas con textura."""
import math

import cv2
import numpy as np

K = 4  # píxeles por unidad al pintar
ANCHO, ALTO, IZQ, ARR = 236, 330, -18, -148
W, H = ANCHO * K, ALTO * K
LUZ = np.array([-.45, -.70, .55])
LUZ = LUZ / np.linalg.norm(LUZ)
CORTEZA = ("#2E2925", "#5E544A", "#8B7F70", "#B4A996")


def rgb(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def mez(a, b, t):
    a, b = (rgb(q) if isinstance(q, str) else np.asarray(q, np.float32)
            for q in (a, b))
    return a + (b - a) * t


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ruido(alto, ancho, celda, semilla, ciclo=False, octavas=4):
    """Ruido de valor entre 0 y 1; con `ciclo` se repite de lado a lado."""
    cx, cy = celda if isinstance(celda, tuple) else (celda, celda)
    r = np.random.default_rng(semilla)
    total, peso = np.zeros((alto, ancho), np.float32), 0
    for o in range(octavas):
        nx = max(2, round(ancho / cx * 2 ** o))
        ny = max(2, round(alto / cy * 2 ** o))
        g = r.random((ny + 3, nx), dtype=np.float32)
        if ciclo:
            g = np.concatenate([g[:, -2:], g, g[:, :3]], 1)
        else:
            g = r.random((ny + 3, nx + 5), dtype=np.float32)
        X = (np.arange(ancho, dtype=np.float32) / ancho * nx + 2)[None]
        X = X.repeat(alto, 0)
        Y = (np.arange(alto, dtype=np.float32) / alto * ny + 1)[:, None]
        Y = Y.repeat(ancho, 1)
        total += cv2.remap(g, X, Y, cv2.INTER_CUBIC) * .5 ** o
        peso += .5 ** o
    return np.clip(total / peso, 0, 1)


class Capa:
    def __init__(self, x=IZQ, y=ARR, ancho=ANCHO, alto=ALTO):
        self.x, self.y, self.ancho, self.alto = x, y, ancho, alto
        self.W, self.H = round(ancho * K), round(alto * K)
        self.c = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)

    def px(self, x, y):
        return (x - self.x) * K, (y - self.y) * K

    def poner(self, x0, y0, mascara, color):
        """Compone una ventana (máscara 0..1, color RGB o arreglo) sobre la capa."""
        h, w = mascara.shape
        X0 = max(0, x0)
        Y0 = max(0, y0)
        X1 = min(self.W, x0 + w)
        Y1 = min(self.H, y0 + h)
        if X0 >= X1 or Y0 >= Y1:
            return
        v = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
        m = mascara[v][..., None]
        col = (color[v] if getattr(color, "ndim", 1) == 3
               else np.asarray(color, np.float32))
        z = (slice(Y0, Y1), slice(X0, X1))
        a0 = self.a[z][..., None]
        a1 = m + a0 * (1 - m)
        self.c[z] = np.where(
            a1 > 1e-5,
            (col * m + self.c[z] * a0 * (1 - m)) / np.maximum(a1, 1e-5),
            self.c[z])
        self.a[z] = a1[..., 0]

    def forma(self, pts, color, op=1.0, blando=0.0, dentro=False):
        """Polígono. `color` puede ser función de (x, y) en unidades.
        Con `dentro`, solo mancha lo que ya está pintado."""
        p = np.array([self.px(*q) for q in pts], np.float32)
        b = int(math.ceil(blando * K * 3)) + 2
        x0, y0 = np.floor(p.min(0)).astype(int) - b
        x1, y1 = np.ceil(p.max(0)).astype(int) + b
        if x1 < 0 or y1 < 0 or x0 > self.W or y0 > self.H:
            return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(
            m, [np.round((p - (x0, y0)) * 16).astype(np.int32)],
            255, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
        if blando:
            m = cv2.GaussianBlur(m, (0, 0), blando * K)
        if callable(color):
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            color = color(xx / K + self.x, yy / K + self.y).astype(np.float32)
        elif isinstance(color, str):
            color = rgb(color)
        if dentro:
            v = np.zeros_like(m)
            X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(self.W, x1), min(self.H, y1)
            if X0 < X1 and Y0 < Y1:
                v[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] = self.a[Y0:Y1, X0:X1]
            m = m * v
        self.poner(x0, y0, m * op, color)

    def bola(self, x, y, r, oscuro, medio, claro, op=1.0, chato=1.0,
             rizo=0.0, semilla=0, borde=.12):
        """Una bola con luz de arriba a la izquierda y borde desparejo."""
        cx, cy = self.px(x, y)
        R = r * K
        n = int(R * 1.35) + 2
        yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32)
        yy = yy / chato
        d = np.hypot(xx, yy) / R
        if rizo:
            ang = np.arctan2(yy, xx)
            s = semilla * 1.7
            d = d * (1 + rizo * (np.sin(5 * ang + s) * .5
                                 + np.sin(9 * ang - 2 * s) * .32
                                 + np.sin(14 * ang + 3 * s) * .2))
        z = np.sqrt(np.clip(1 - d * d, 0, 1))
        lam = np.clip(
            (xx / R * LUZ[0] + yy / R * LUZ[1] + z * LUZ[2]), -1, 1) * .5 + .5
        A, B, C = (
            rgb(q) if isinstance(q, str) else np.asarray(q, np.float32)
            for q in (oscuro, medio, claro))
        t = lam[..., None]
        col = np.where(
            t < .55, A + (B - A) * suave(.15, .55, t),
            B + (C - B) * suave(.55, .98, t))
        self.poner(
            int(round(cx)) - n, int(round(cy)) - n,
            (1 - suave(1 - borde, 1 + borde * .3, d)) * op,
            col.astype(np.float32))

    def halo(self, x, y, r, color, op, dureza=2.0):
        cx, cy = self.px(x, y)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        d = np.hypot(xx - cx, yy - cy) / (r * K)
        color = rgb(color) if isinstance(color, str) else color
        self.poner(0, 0, op * np.clip(1 - d, 0, 1) ** dureza, color)

    def sobre(self, otra, op=1.0):
        self.poner(0, 0, otra.a * op, otra.c)

    def final(self, escala=2):
        """RGBA de 8 bits, reducido con promedio de área y alfa premultiplicado."""
        q = np.dstack([self.c * self.a[..., None], self.a])
        q = cv2.resize(
            q, (round(self.ancho * escala), round(self.alto * escala)),
            interpolation=cv2.INTER_AREA)
        a = q[..., 3:]
        c = np.where(a > 1e-4, q[..., :3] / np.maximum(a, 1e-4), 0)
        return (np.clip(np.dstack([c, a]), 0, 1) * 255 + .5).astype(np.uint8)


def bezier(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n + 1)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1
            + 3 * (1 - t) * t * t * p2 + t ** 3 * p3)


def madera(capa, eje, radios, semilla=1, tonos=CORTEZA, tiras=22,
           grieta=1.0, luz=1.0):
    """Una rama: cilindro con luz de arriba, grietas a lo largo y nudos."""
    eje = np.asarray(eje, float)
    paso = np.hypot(*np.diff(eje, axis=0).T)
    s = np.concatenate([[0], np.cumsum(paso)])
    n = max(4, int(s[-1] / .9))
    u = np.linspace(0, s[-1], n)
    x = np.interp(u, s, eje[:, 0])
    y = np.interp(u, s, eje[:, 1])
    r = np.interp(u, np.linspace(0, s[-1], len(radios)), radios)
    bulto = ruido(8, n, (9, 8), semilla + 5)[3]
    r = r * (1 + .22 * (bulto - .5))
    tx, ty = np.gradient(x), np.gradient(y)
    q = np.hypot(tx, ty) + 1e-9
    nx, ny = -ty / q, tx / q
    if ny.mean() < 0:
        nx, ny = -nx, -ny
    fibra = ruido(tiras, n, (16, 3.2), semilla, octavas=3)
    raja = np.abs(ruido(tiras, n, (24, 4.0), semilla + 9, octavas=3) - .5) * 2
    A, B, C, D = map(rgb, tonos)
    v = np.linspace(-1, 1, tiras + 1)
    for i in range(n - 1):
        for j in range(tiras):
            m = (v[j] + v[j + 1]) / 2
            pro = math.sqrt(max(0, 1 - m * m))
            # normal del cilindro en pantalla: hacia abajo con m positivo
            lam = max(0, (nx[i] * LUZ[0] + ny[i] * LUZ[1]) * m
                       + pro * LUZ[2]) * luz
            t = lam * (.72 + .55 * fibra[j, i])
            if t < .45:
                col = A + (B - A) * min(1, t / .45)
            else:
                col = B + (C - B) * min(1, (t - .45) / .4)
            if t > .78:
                col = col + (D - col) * min(1, (t - .78) / .35)
            f = grieta * max(0, 1 - raja[j, i] / .16)
            col = col + (A * .8 - col) * f * .75
            rebote = max(0, m - .75) * .5
            col = col + (rgb("#5A6660") - col) * rebote * .5
            p = [
                (x[a] + nx[a] * r[a] * b, y[a] + ny[a] * r[a] * b)
                for a, b in (
                    (i, v[j]),
                    (min(n - 1, i + 1), v[j]),
                    (min(n - 1, i + 1), min(1, v[j + 1] + .06)),
                    (i, min(1, v[j + 1] + .06)),
                )
            ]
            capa.forma(p, np.clip(col, 0, 1).astype(np.float32))


def toque(c, x, y, largo, ancho, ang, color, az, op=.95):
    """Un toque de pincel plano: una mancha de un solo color con el borde desparejo."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for k in range(9):
        t = k * 6.2832 / 9
        q = az.uniform(.78, 1.16)
        u, v = largo * .5 * q * math.cos(t), ancho * .5 * q * math.sin(t)
        pts.append((x + u * ca - v * sa, y + u * sa + v * ca))
    c.forma(pts, color, op)


def _sectores(r, n=8):
    g = np.arange(-r, r + 1, dtype=np.float32)
    xx, yy = np.meshgrid(g, g)
    d = np.hypot(xx, yy)
    ang = np.arctan2(yy, xx)
    peso = np.exp(-(d / (r * .62)) ** 2) * (d <= r + .2)
    ks = []
    for i in range(n):
        dif = np.abs((ang - i * 2 * np.pi / n + np.pi) % (2 * np.pi) - np.pi)
        k = peso * np.clip(1.25 - dif / (np.pi / n) * .62, 0, 1)
        k[r, r] = peso[r, r] * .5
        ks.append((k / k.sum()).astype(np.float32))
    return ks


def a_pinceladas(c, r=5, dureza=9.0):
    """Junta los degradados en pinceladas: cada punto toma el color del lado más parejo."""
    q = np.dstack([c.c * c.a[..., None], c.a]).astype(np.float32)
    num = np.zeros_like(q)
    den = np.zeros(q.shape[:2], np.float32)
    for k in _sectores(r):
        m = cv2.filter2D(q, -1, k, borderType=cv2.BORDER_REPLICATE)
        m2 = cv2.filter2D(q * q, -1, k, borderType=cv2.BORDER_REPLICATE)
        s = np.sqrt(np.clip(m2 - m * m, 0, None)).sum(2)
        w = (1 + 40 * s) ** -dureza + 1e-12
        num += m * w[..., None]
        den += w
    q = num / den[..., None]
    c.a = np.clip(q[..., 3], 0, 1)
    c.c = np.where(c.a[..., None] > 1e-4, q[..., :3] / np.maximum(c.a[..., None], 1e-4), 0)
    return c
