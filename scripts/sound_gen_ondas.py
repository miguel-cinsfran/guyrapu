# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Constantes de formato y primitivas de onda para los sonidos generados."""

import math
import struct
import wave
from pathlib import Path

SR       = 44100
BITS     = 16
CANALES  = 2         # Estéreo real: permite un leve paneo por evento para que
                     # el oído los ubique sin pensar (útil sin lectura visual).
AMP      = 0.55      # Margen sobre 1.0 para evitar clipping al sumar ondas.


# ── Primitivas ────────────────────────────────────────────────────────────────

def _seno(freq, dur, amp=AMP, fase=0.0):
    n = int(SR * dur)
    return [amp * math.sin(2 * math.pi * freq * i / SR + fase) for i in range(n)]


def _triangular(freq, dur, amp=AMP):
    # Más cálida que la senoidal y menos agresiva que la cuadrada: apta
    # para tonos de UI que van a sonar muchas veces seguidas.
    n = int(SR * dur)
    p = SR / freq
    out = []
    for i in range(n):
        x = (i % p) / p
        y = 4 * x - 1 if x < 0.5 else 3 - 4 * x
        out.append(amp * y)
    return out


def _glide(f0, f1, dur, amp=AMP, fn=math.sin):
    # Barrido de frecuencia (glissando) integrando la fase: para sonidos de
    # "deslizar/limpiar" sin saltos audibles entre notas.
    n = int(SR * dur)
    out = []
    fase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        f = f0 * (f1 / f0) ** t            # interpolación exponencial (musical)
        fase += 2 * math.pi * f / SR
        out.append(amp * fn(fase))
    return out


def _silencio(dur):
    return [0.0] * int(SR * dur)


def _suma(*ondas):
    if not ondas:
        return []
    n = min(len(o) for o in ondas)
    return [sum(o[i] for o in ondas) for i in range(n)]


def _concat(*ondas):
    r = []
    for o in ondas:
        r.extend(o)
    return r


def _detune(freq, dur, amp=AMP, cents=7.0, fn=_triangular):
    # Dos osciladores levemente desafinados (unos pocos cents): añaden cuerpo
    # y un sutil efecto coro, sin que llegue a sonar desafinado de verdad.
    f2 = freq * (2 ** (cents / 1200.0))
    return _suma(fn(freq, dur, amp), fn(f2, dur, amp))


def _perc(muestras, ataque=0.004, tau=0.10):
    # Ataque rápido + caída EXPONENCIAL (e^-t/τ): imita cómo decae un sonido
    # real (campana, pulsación). Más natural y "premium" que el fade lineal
    # para blips y notas sueltas. τ menor = decae antes.
    n = len(muestras)
    if n == 0:
        return muestras
    na = min(max(1, int(SR * ataque)), n)
    out = []
    for i, m in enumerate(muestras):
        a = (i / na) if i < na else 1.0
        out.append(m * a * math.exp(-i / (SR * tau)))
    return out


def _normalizar(muestras, objetivo=0.85):
    if not muestras:
        return muestras
    pico = max(abs(x) for x in muestras)
    if pico < 1e-9:
        return muestras
    k = objetivo / pico
    return [x * k for x in muestras]


def _escribir_wav(path: Path, muestras, pan: float = 0.0):
    """Escribe el WAV. `pan` en [-1, 1] reparte la señal entre L y R con ley de
    'balance': el lado dominante queda a nivel completo y solo se atenúa el
    contrario. Así el centro (pan=0) conserva todo el volumen (a diferencia de
    la ley de potencia constante, que dejaría el centro a -3 dB)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    maxv = (1 << (BITS - 1)) - 1
    frames = bytearray()
    if CANALES == 1:
        for x in muestras:
            x = max(-1.0, min(1.0, x))
            frames += struct.pack("<h", int(x * maxv))
    else:
        pan = max(-1.0, min(1.0, pan))
        gl = 1.0 if pan <= 0 else (1.0 - pan)
        gr = 1.0 if pan >= 0 else (1.0 + pan)
        for x in muestras:
            x = max(-1.0, min(1.0, x))
            l = int(max(-1.0, min(1.0, x * gl)) * maxv)
            r = int(max(-1.0, min(1.0, x * gr)) * maxv)
            frames += struct.pack("<hh", l, r)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(CANALES)
        w.setsampwidth(BITS // 8)
        w.setframerate(SR)
        w.writeframes(bytes(frames))
