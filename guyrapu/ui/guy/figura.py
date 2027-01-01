# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La figura completa de Guy y sus puntos de control."""
from guyrapu.ui.guy import efectos, escena, lapacho, utileria
from guyrapu.ui.guy.ave import REPOSO, Ave
from guyrapu.ui.guy.cara import auriculares, ceja, garganta, mancha, ojo, pico
from guyrapu.ui.guy.momento import DIA
from guyrapu.ui.guy.plumaje import patas, plumaje, sombra_en_la_rama
from guyrapu.ui.guy.trazos import Lamina

# Cuánto más grandes que la rama se ven los pájaros y sus cosas: con las alas abiertas o
# corrido por una visita, Guy se aleja un poco para entrar entero.
CERCA, LEJOS = .26, .13
ANCHO, ALTO, IZQUIERDA, ARRIBA = 236, 330, -18, -148
# Con poca altura la escena se acerca menos, y hasta la postura más estirada entra entera.
SIN_ACERCARSE, ACERCADA_DEL_TODO = 160, 200


def fondo(par=(DIA, "leyendo"), desde=None, t=1.0, gran=0.0, fase=0.0,
          color="rosa", otro=None, mudanza=0.0):
    """Cielo, astro, monte y rama alta de la escena, para el botón."""
    lamina = Lamina()
    escena.fondo(lamina, par, desde, t, gran, fase, color, otro, mudanza)
    return lamina.ordenados()


# Lo que la pose le cambia al cuerpo: si nada de esto se movió, sirve el de antes.
DEL_CUERPO = ("rumbo", "x", "y", "cabeceo", "ladeo", "cara", "inclina", "agacha", "cuello",
              "porte", "vuelco", "plumas", "ala_i", "ala_d", "alza_i", "alza_d", "cola", "abanico",
              "pata", "terere")
_cuerpos = {}


def _cuerpo(a, luz, acerca):
    """El cuerpo, las plumas y las patas, que cuestan casi todo el cuadro."""
    clave = luz, acerca, *(a.p[k] for k in DEL_CUERPO)
    if clave not in _cuerpos:
        sombra_en_la_rama(a)
        plumaje(a)
        patas(a)
        a.lamina.alumbrar(luz)
        a.lamina.acercar(*_acercado(a.p, acerca))
        _cuerpos.clear()
        _cuerpos[clave] = a.lamina.soltar()
    return _cuerpos[clave]


def _armar(a, rama=False, color="rosa", luz=None, cuerpo=True):
    if cuerpo:
        sombra_en_la_rama(a)
        plumaje(a)
        patas(a)
    if a.desnuda:
        garganta(a)
        mancha(a)
    ojo(a, 1, a.p["ojo"])
    ojo(a, -1, a.p["ojo2"])
    ceja(a, 1, a.p["ojo"])
    ceja(a, -1, a.p["ojo2"])
    pico(a)
    auriculares(a)
    if luz:
        a.lamina.alumbrar(luz)
    efectos.dibujar(a, color)
    if rama:
        lapacho.rama(a.lamina, DIA, a.p["temblor"], a.p["viento"], color)


def _acercado(p, acerca=1.0):
    """Cuánto crece lo dibujado y desde qué punto, para que nada se salga del cuadro.

    Crece desde los pies de Guy, y en la rama alta, cerca del borde, ya no. Con algo
    grande a la derecha o echado hacia adelante, crece desde ese borde.
    """
    alto = max(0, min(1, p["y"] / 60))
    derecha = max(0, min(1, max(p["terere"], (p["inclina"] - 45) / 35)))
    aparta = max(0, min(1, max(p["ala_i"], p["ala_d"], abs(p["x"]) / 34)))
    return (1 + acerca * (CERCA + (LEJOS - CERCA) * aparta) * (1 - alto),
            100 + p["x"] * alto + 112 * derecha, 160 - p["y"] * alto)


def guy(pose=None, color="rosa", otro=None, par=(DIA, "leyendo"), desde=None, t=1.0,
        alto=ALTO):
    """Guy, la rama baja, los efectos, la utilería y las visitas, sin el cielo.

    `alto` es cuánto de la escena se ve, desde abajo.
    """
    from guyrapu.ui.guy import visitas

    a = Ave(pose)
    v = a.p["mudanza"] if otro else 0
    tono = otro if v > .5 else color
    tormenta = max(0, 1 - abs(a.p["nubes"] - 1)) if a.p["nubes"] else 0
    luz, momento = escena.luz(par, desde, t, tormenta), par[0]
    acerca = max(0, min(1, (alto - SIN_ACERCARSE) / (ACERCADA_DEL_TODO - SIN_ACERCARSE)))
    cuerpo = _cuerpo(a, luz, acerca)
    _armar(a, False, tono, luz, cuerpo=False)
    utileria.dibujar(a)
    cerca = _acercado(a.p, acerca)
    a.lamina.acercar(*cerca)
    a.lamina.con(visitas.dibujar(a, luz, cerca))
    a.lamina.con(cuerpo)
    lapacho.rama(a.lamina, momento, a.p["temblor"], a.p["viento"], color,
                 -escena.PASO * v, tormenta)
    if otro and v > .4:
        lapacho.rama(a.lamina, momento, a.p["temblor"], 0, otro,
                     escena.PASO * (1 - v))
    return a.lamina.ordenados()


def dibujar(pose=None, rama=True, par=(DIA, "leyendo"), desde=None, t=1.0,
            color="rosa", otro=None):
    """Los trazos de la pose, de atrás hacia adelante, en un cuadro de ANCHO por ALTO."""
    if not rama:
        a = Ave(pose)
        _armar(a)
        return a.lamina.ordenados()
    p = dict(REPOSO)
    p.update(pose or {})
    return sorted(
        fondo(par, desde, t, p["gran"], p["fase"], color, otro,
              p["mudanza"]) + guy(pose, color, otro, par, desde, t),
        key=lambda trazo: trazo[0])


def puntos_de_control(pose=None):
    """Cabeza, pico, cuerpo y cola de la pose, para medir el movimiento.

    El giro a tres cuartos de la cara es del dibujo y puede cambiar de lado al
    cruzar de frente: no es parte del movimiento de la pose.
    """
    p = dict(pose or {})
    p.update(pico=0, ojo=1, ojo2=1, feliz=0)
    a = Ave(p)
    return [
        (a.cx, a.cy),
        a.en(a.cara(0, -4, 1.6)),
        *[a.ver(a.torso(*q))[:2] for q in ((-4, 0, 38), (-35, 0, -15))],
    ]
