# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El reproductor en marcha con vídeos reales: saltos, pausa y directo."""

from __future__ import annotations

import time

import bloqueo_youtube
from banco_app import (
    Aplicacion, DIRECTO_YOUTUBE, OrdenRechazada, Resultado, VentanaNoActiva,
    conectar_de_verdad,
)
from guyrapu.player.busqueda_video import desfase_tras_salto

# Vídeo grabado para `reproductor_en_marcha`, que se pasa con `--url-vod`.
VOD_YOUTUBE = "https://www.youtube.com/watch?v=j906Pf7n7Sg"

# Cuánto se espera a que la posición avance después de un salto.
ESPERA_AVANCE = 10.0


def desfase_esperado(desfase_inicial, segmento_s, ventana_seg,
                     flechas: int = 3) -> int:
    """Desfase del directo tras `flechas` retrocesos de 10 s en el deslizador."""
    desfase = int(desfase_inicial or 0)
    segmento_ms = int(round(float(segmento_s) * 1000))
    for _ in range(flechas):
        desfase = desfase_tras_salto(desfase, -10000, segmento_ms,
                                     ventana_seg)
    return desfase


def esperar_reproductor(app: Aplicacion, condicion, segundos: float):
    """Sondea el estado del reproductor hasta que `condicion` se cumpla.

    Devuelve el último estado y si se cumplió. Espera hechos, no relojes.
    """
    ultimo: dict = {}
    limite = time.time() + segundos
    while True:
        try:
            ultimo = app.reproductor() or {}
        except Exception:
            ultimo = {}
        if ultimo and condicion(ultimo):
            return ultimo, True
        if time.time() >= limite:
            return ultimo, False
        time.sleep(0.25)


def _en_marcha_teclas(app: Aplicacion, res: Resultado, donde: str,
                      *pasos) -> bool:
    """Pasa las teclas, y si la ventana no está al frente no juzga nada."""
    try:
        app.teclas(*pasos)
    except VentanaNoActiva as exc:
        res.no_probado(f"{donde}: no se pudo probar, {exc}")
        return False
    return True


def _esperar_avance(app: Aplicacion, pos: int,
                    plazo: float = ESPERA_AVANCE):
    """Espera a que la posición supere `pos`; devuelve posición, demora y ok."""
    t0 = time.time()
    limite = t0 + plazo
    while True:
        actual = app.reproductor() or {}
        pos2 = actual.get("pos_ms") or 0
        if pos2 > pos:
            return pos2, time.time() - t0, True
        ahora = time.time()
        if ahora >= limite:
            return pos2, ahora - t0, False
        time.sleep(0.25)


def _en_marcha_salto(app: Aplicacion, res: Resultado, donde: str, p0: int,
                     delta_ms: int, dur_ms: int, espera: float = 30.0):
    """Juzga un salto ya pulsado: destino, tolerancia y que siga avanzando.

    Devuelve la posición final, o None si no pasó.
    """
    destino = p0 + delta_ms
    if dur_ms > 0:
        destino = min(max(destino, 0), dur_ms)
    else:
        destino = max(destino, 0)
    t0 = time.time()

    def _cerca(e):
        pos = e.get("pos_ms") or 0
        return (e.get("estado") == "playing"
                and destino - 5000 <= pos <= destino + 20000)

    estado, ok = esperar_reproductor(app, _cerca, espera)
    pos = (estado.get("pos_ms") or 0) if estado else 0
    if not ok:
        res.fallo(f"{donde}: desde {p0 / 1000:.1f} s no quedó cerca de "
                  f"{destino / 1000:.1f} s en {espera:.0f} s; está en "
                  f"{pos / 1000:.1f} s con estado {estado.get('estado')!r}")
        return None
    pos2, demora, avanzó = _esperar_avance(app, pos)
    if not avanzó:
        res.fallo(f"{donde}: quedó en {pos / 1000:.1f} s pero no avanzó en "
                  f"{ESPERA_AVANCE:.0f} s (sigue en {pos2 / 1000:.1f} s)")
        return None
    res.nota(f"{donde}: de {p0 / 1000:.1f} s a {pos / 1000:.1f} s "
             f"(destino {destino / 1000:.1f} s) en {time.time() - t0:.1f} s, "
             f"y sigue a {pos2 / 1000:.1f} s (tardó {demora:.1f} s en avanzar)")
    return pos2


def _grabado_reproduce(app: Aplicacion, args, res: Resultado) -> bool:
    """Conecta el vídeo grabado y comprueba que reproduce hacia adelante."""
    url = getattr(args, "url_vod", None) or VOD_YOUTUBE
    res.nota(f"reproductor en marcha (grabado): {url}")
    n = len(app.anuncios)
    antes = bloqueo_youtube.marca()
    if not conectar_de_verdad(app, res, url, "reproductor en marcha"):
        return False
    if not app.esperar_dicho("reproduciendo", segundos=60, desde=n):
        res.fallo("reproductor en marcha: no se oyó «Reproduciendo» en 60 s"
                  + bloqueo_youtube.motivo(antes))
        return False
    estado, ok = esperar_reproductor(
        app, lambda e: e.get("estado") == "playing", 60.0)
    if not ok:
        res.fallo("reproductor en marcha: no llegó a «playing» en 60 s; "
                  f"estado {estado.get('estado')!r}")
        return False
    pa = estado.get("pos_ms") or 0
    time.sleep(2.0)
    pb = app.reproductor().get("pos_ms") or 0
    if pb <= pa:
        res.fallo("reproductor en marcha: en «playing» la posición no avanza "
                  f"({pa / 1000:.1f} s y {pb / 1000:.1f} s)")
        return False
    res.nota(f"reproductor en marcha: reproduce desde {pa / 1000:.1f} s "
             f"y avanza a {pb / 1000:.1f} s en 2 s")
    return True


def _grabado_saltos(app: Aplicacion, res: Resultado) -> bool:
    """Los saltos de +2 min y -1 min en un vídeo grabado."""
    # Dos avances seguidos, sin espera entre ellos, como hace cualquiera
    # cuando el primero no contestó.
    p0 = app.reproductor().get("pos_ms") or 0
    dur = app.reproductor().get("dur_ms") or 0
    if not _en_marcha_teclas(app, res, "reproductor en marcha",
                             ("right", ["ctrl"])):
        return False
    if not _en_marcha_teclas(app, res, "reproductor en marcha",
                             ("right", ["ctrl"])):
        return False
    _en_marcha_salto(app, res, "reproductor en marcha, salto +2 min",
                     p0, 120000, dur)

    p1 = app.reproductor().get("pos_ms") or 0
    if not _en_marcha_teclas(app, res, "reproductor en marcha",
                             ("left", ["ctrl"])):
        return False
    _en_marcha_salto(app, res, "reproductor en marcha, salto -1 min",
                     p1, -60000, dur)
    return True


def _grabado_pausa(app: Aplicacion, res: Resultado):
    """Entra en pausa y comprueba que queda quieta; devuelve la posición."""
    if not _en_marcha_teclas(app, res, "reproductor en marcha",
                             ("p", ["ctrl"])):
        return None
    estado, ok = esperar_reproductor(
        app, lambda e: e.get("estado") == "paused", 5.0)
    if not ok:
        res.fallo("reproductor en marcha: no entró en pausa en 5 s; "
                  f"estado {estado.get('estado')!r}")
        return None
    pa = estado.get("pos_ms") or 0
    time.sleep(2.0)
    pb = app.reproductor().get("pos_ms") or 0
    if abs(pb - pa) > 1000:
        res.fallo(f"reproductor en marcha: en pausa se movió de "
                  f"{pa / 1000:.1f} s a {pb / 1000:.1f} s en 2 s")
        return None
    res.nota(f"reproductor en marcha: en pausa queda en {pa / 1000:.1f} s "
             f"y no se mueve")
    return pa


def _grabado_reanuda(app: Aplicacion, res: Resultado, pa: int) -> None:
    """Salta en pausa, reanuda y comprueba que quedó cerca del destino."""
    if not _en_marcha_teclas(app, res, "reproductor en marcha",
                             ("right", ["ctrl"])):
        return
    if not _en_marcha_teclas(app, res, "reproductor en marcha",
                             ("p", ["ctrl"])):
        return
    destino = pa + 60000

    def _reanudado(e):
        pos = e.get("pos_ms") or 0
        return (e.get("estado") == "playing"
                and destino - 5000 <= pos <= destino + 20000)

    estado, ok = esperar_reproductor(app, _reanudado, 30.0)
    pos = (estado.get("pos_ms") or 0) if estado else 0
    if not ok:
        res.fallo(f"reproductor en marcha: tras saltar en pausa desde "
                  f"{pa / 1000:.1f} s no reanudó cerca de "
                  f"{destino / 1000:.1f} s en 30 s; está en "
                  f"{pos / 1000:.1f} s con estado {estado.get('estado')!r}")
    else:
        res.nota(f"reproductor en marcha: salto en pausa y reanudado en "
                 f"{pos / 1000:.1f} s (destino {destino / 1000:.1f} s)")


def _en_marcha_grabado(app: Aplicacion, args, res: Resultado) -> None:
    """Saltos y pausa en un vídeo grabado, con los atajos de verdad."""
    if not _grabado_reproduce(app, args, res):
        return
    if not _grabado_saltos(app, res):
        return
    pa = _grabado_pausa(app, res)
    if pa is None:
        return
    _grabado_reanuda(app, res, pa)


def _directo_reproduce(app: Aplicacion, args, res: Resultado) -> bool:
    """Conecta el directo y comprueba que llega a «playing»."""
    url = getattr(args, "url_youtube", None) or DIRECTO_YOUTUBE
    res.nota(f"reproductor en marcha (directo): {url}")
    n = len(app.anuncios)
    antes = bloqueo_youtube.marca()
    if not conectar_de_verdad(app, res, url, "reproductor en marcha "
                                             "(directo)"):
        return False
    if not app.esperar_dicho("reproduciendo", segundos=60, desde=n):
        res.fallo("reproductor en marcha (directo): no se oyó "
                  "«Reproduciendo» en 60 s" + bloqueo_youtube.motivo(antes))
        return False
    estado, ok = esperar_reproductor(
        app, lambda e: e.get("estado") == "playing", 60.0)
    if not ok:
        res.fallo("reproductor en marcha (directo): no llegó a «playing» "
                  f"en 60 s; estado {estado.get('estado')!r}")
        return False
    res.nota("reproductor en marcha (directo): reproduce el directo")
    return True


def _directo_retroceso(app: Aplicacion, res: Resultado):
    """Tres flechas en la posición; None si corta, o si la ventana es corta."""
    # Tres flechas seguidas en el deslizador: cada una son 10 s, y el desfase
    # esperado sale de la duración del segmento que leyó la aplicación.
    try:
        app.pedir("foco", nombre="Posición de reproducción")
    except OrdenRechazada as exc:
        res.fallo("reproductor en marcha (directo): no se llega a la "
                  f"posición, {exc}")
        return False
    estado = app.reproductor() or {}
    esperado = desfase_esperado(
        estado.get("desfase") or 0, estado.get("segmento_s"),
        estado.get("ventana_seg"))
    n = len(app.anuncios)
    for _ in range(3):
        if not _en_marcha_teclas(app, res,
                                 "reproductor en marcha (directo)",
                                 "left"):
            return None
    if app.esperar_dicho("no se puede retroceder más", segundos=5,
                         desde=n):
        res.nota("reproductor en marcha (directo): YouTube da una "
                 "ventana corta de 30 s y no deja retroceder; se sigue "
                 "con la vuelta al directo")
        return True
    t0 = time.time()

    def _atras(e):
        return (e.get("desfase") == esperado
                and e.get("estado") == "playing")

    estado, ok = esperar_reproductor(app, _atras, 20.0)
    if not ok:
        res.fallo("reproductor en marcha (directo): tras tres "
                  "flechas el desfase no llegó a "
                  f"{esperado} en 20 s; "
                  f"desfase {(estado.get('desfase') if estado else '?')}, "
                  f"estado {(estado.get('estado') if estado else '?')!r}")
    else:
        res.nota("reproductor en marcha (directo): tres flechas "
                 f"dejan el desfase en {esperado} en "
                 f"{time.time() - t0:.1f} s")
    return False


def _directo_al_borde(app: Aplicacion, res: Resultado) -> bool:
    """Ctrl+Fin vuelve al borde del directo."""
    n = len(app.anuncios)
    if not _en_marcha_teclas(app, res, "reproductor en marcha (directo)",
                             ("end", ["ctrl"])):
        return False
    app.esperar_dicho("en el directo", segundos=8, desde=n)
    t0 = time.time()

    def _al_borde(e):
        return e.get("desfase") == 0 and e.get("estado") == "playing"

    estado, ok = esperar_reproductor(app, _al_borde, 20.0)
    junto = " ".join(a.get("texto", "") for a in app.anuncios[n:]).lower()
    dijo_borde = ("en el directo" in junto
                  and "ya estás en el directo" not in junto)
    if not dijo_borde or not ok:
        res.fallo("reproductor en marcha (directo): Ctrl+Fin no volvió "
                  f"al borde en 20 s; dijo «{junto[:80]}», desfase "
                  f"{(estado.get('desfase') if estado else '?')}, estado "
                  f"{(estado.get('estado') if estado else '?')!r}")
    else:
        res.nota("reproductor en marcha (directo): Ctrl+Fin dice «En el "
                 f"directo» y el desfase vuelve a 0 en "
                 f"{time.time() - t0:.1f} s")
    return True


def _directo_borde_aviso(app: Aplicacion, res: Resultado) -> None:
    """Ctrl+Fin en el borde avisa de que ya está en el directo."""
    n = len(app.anuncios)
    if not _en_marcha_teclas(app, res, "reproductor en marcha (directo)",
                             ("end", ["ctrl"])):
        return
    if app.esperar_dicho("ya estás en el directo", segundos=8, desde=n):
        res.nota("reproductor en marcha (directo): Ctrl+Fin en el borde "
                 "dice «Ya estás en el directo»")
    else:
        junto = " ".join(a.get("texto", "") for a in app.anuncios[n:])
        res.fallo("reproductor en marcha (directo): Ctrl+Fin en el borde no "
                  f"avisó; dijo «{junto[:80]}»")


def _en_marcha_directo(app: Aplicacion, args, res: Resultado) -> None:
    """Retroceso por relevo y vuelta al borde en un directo real."""
    if not _directo_reproduce(app, args, res):
        return
    ventana_corta = _directo_retroceso(app, res)
    if ventana_corta is None:
        return
    if not ventana_corta and not _directo_al_borde(app, res):
        return
    _directo_borde_aviso(app, res)


def escenario_reproductor_en_marcha(app: Aplicacion, args, res: Resultado):
    """El reproductor en marcha: saltos, pausa y vuelta al directo, de verdad.

    El banco nunca lo probaba: ningún escenario comprobaba que después de un
    salto el vídeo siga desde el destino, ni la pausa, ni volver al directo.
    Acá se pulsan los atajos de verdad contra un vídeo grabado y un directo
    reales, y se juzga la posición que la aplicación le da al usuario, no
    solo lo que anuncia. La segunda parte corre aunque la primera falle.
    """
    _en_marcha_grabado(app, args, res)
    app.llamar("set_conectado", False)
    _en_marcha_directo(app, args, res)
    app.llamar("set_conectado", False)
