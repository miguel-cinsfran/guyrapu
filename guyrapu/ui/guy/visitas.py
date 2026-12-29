# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los que vienen a la rama de Guy: el aprendiz y la visita.

El otro pájaro es la misma figura de Guy con su propia pose, corrida, a escala y con otros
colores. Cada pista `otro_x` es lo que el otro se aparta de su reposo. `otro` dice quién es.
"""
from guyrapu.core.idioma import N_
from guyrapu.ui.guy import figura, pasos
from guyrapu.ui.guy.ave import (
    CLARA, HONDA, LINEA, MEDIA, MEDIA_SOMBRA, PARPADO, PIEL, PIEL_LUZ,
    PIEL_OSCURA, PLUMA, REPOSO, SOMBRA, SOMBRA_HONDA, TENUE, Ave)
from guyrapu.ui.guy.trazos import FILO, Lamina, Plumas, alumbrado, llevado, medio, movido

RUMBO = REPOSO["rumbo"]
_PARTES = (
    "rumbo", "x", "y", "cabeceo", "ladeo", "pico", "inclina", "agacha",
    "cuello", "ala_i", "ala_d", "alza_i", "alza_d", "plumas", "ojo", "ojo2",
    "feliz", "vuelco", "ondas", "cola", "garganta", "ceja", "abanico", "pata")
CLAVES = ("otro",) + tuple("otro_" + k for k in _PARTES)
JOVEN, HEMBRA = 2, 3
SITIO = 28
_TENIDO = (PLUMA, MEDIA, SOMBRA, HONDA, LINEA, TENUE, PIEL, PIEL_LUZ, PIEL_OSCURA, PARPADO)
_HEMBRA = dict(zip(_TENIDO, (
    "#BCCD76", "#A0B658", "#76903C", "#3F5520", "#33431A",
    "#4E6328", "#73813F", "#8D9B55", "#3B4236", "#55622F")))
_JOVEN = dict(zip(_TENIDO, (
    "#D2DFA2", "#BBCD82", "#93AC5C", "#5A7434", "#3D4F24",
    "#657C3E", "#4F9386", "#86C7B8", "#275850", "#3B7468")))
for _colores, _filo in ((_HEMBRA, "#D8E596"), (_JOVEN, "#E6F0BE")):
    _colores[FILO] = _filo
    _colores.update({entre: medio(_colores[x], _colores[y]) for entre, x, y in (
        (CLARA, PLUMA, MEDIA), (MEDIA_SOMBRA, MEDIA, SOMBRA), (SOMBRA_HONDA, SOMBRA, HONDA))})
_CABEZA = {PLUMA: "#7F9048", CLARA: "#73843F", MEDIA: "#667637", MEDIA_SOMBRA: "#586730",
           SOMBRA: "#4A5829", SOMBRA_HONDA: "#3D4A22", HONDA: "#313C1B", FILO: "#9CAD5C"}
_QUIEN = {JOVEN: (.76, _JOVEN), HEMBRA: (.86, _HEMBRA)}


# Cómo se para cada uno: ella, larga y echada hacia adelante; el joven, redondo y encogido.
_PORTE = {JOVEN: {"plumas": .45, "cuello": -.5, "ceja": .3},
          HEMBRA: {"inclina": 9, "cuello": .25, "cabeceo": -5, "cola": 7, "ceja": .25}}


def _estrias(otro):
    """Las vetas claras que bajan por el pecho de la hembra y del joven."""
    vetas = {0: [], 1: [], 2: []}
    for fila, u in enumerate(range(24, 84, 6)):
        for lado in range(-21, 22, 6):
            corre = 3 * (fila % 2) + (lado * 5 + u * 3) % 4 * .5
            x, y, z = otro.ver(otro.torso(17 - abs(lado) * .5, lado + corre, u))
            if z > 5 + (lado + u) % 3:
                vetas[(fila + lado) % 3].append(
                    (x, y - 3, (lado * 7 + u * 3) % 13 - 6,
                     9 + (lado * 3 + u) % 4, 1.7 + (lado + u) % 3 * .4))
    for i, q in vetas.items():
        otro.lamina.forma(.6, Plumas(f"plumon_{i}", q), "#BCCB74")


_vistos = {}


def dibujar(a, luz, cerca):
    """Los trazos del otro pájaro, parado en `SITIO`, con los pies a la altura de los de Guy.

    `cerca` es cuánto se agranda la escena y desde dónde. Mientras no se mueve,
    son los mismos de la vez anterior.
    """
    quien = round(a.p["otro"])
    if quien not in _QUIEN:
        return []
    porte = _PORTE[quien]
    pose = {k: REPOSO[k] + porte.get(k, 0) + a.p["otro_" + k] for k in _PARTES}
    # Solo el canto se mueve con el tiempo.
    pose["fase"] = a.p["fase"] if pose["ondas"] > 0 else 0
    clave = quien, luz, cerca, *pose.values()
    if clave not in _vistos:
        _vistos.clear()
        _vistos[clave] = _trazar(quien, pose, luz, cerca)
    return _vistos[clave]


def _trazar(quien, pose, luz, cerca):
    escala, colores = _QUIEN[quien]
    # La hembra tiene plumas en toda la cabeza, oscuras, y ninguna piel a la vista.
    otro = Ave(pose, desnuda=quien == JOVEN)
    figura._armar(otro, False)
    _estrias(otro)

    def lleva(x, y):
        return SITIO + (x - 100) * escala, 158 + (y - 158) * escala

    def tinta(c):
        if not c:
            return c
        c = tonos.get(c[:7], c[:7]) + c[7:]
        return alumbrado(c, luz) if luz else c

    lamina = Lamina()
    for capa, puntos, relleno, linea, grosor, opacidad in otro.lamina.ordenados():
        tonos = _CABEZA if capa == 4 and quien == HEMBRA else colores
        relleno, linea = (
            llevado(q, lleva, escala, tinta) if isinstance(q, tuple)
            else tinta(q) for q in (relleno, linea))
        # Entero por detrás de Guy.
        lamina.forma(capa / 50 - 1.5 if capa > -1 else capa, movido(puntos, lleva, escala),
                     relleno, linea, grosor * escala, opacidad)
    lamina.acercar(*cerca)
    return lamina.soltar()


def _bate(desde, golpes, ciclo=160, sube=50, baja=-34):
    return sum([[(desde + ciclo * i, sube), (desde + ciclo * (i + .5),
        baja)] for i in range(golpes)], [])


def _llega_y_se_va(sale, fin, quien):
    """Entra volando por la izquierda y, si `sale`, se va por el mismo lado."""
    alas = [(1, 1), (850, 1), (1050, 0)]
    alza = _bate(5, 9, 93) + [(850, 40), (1050, 0)]
    x, y = [(1, -150), (620, -22), (840, 0)], [(1, 82), (450, 46), (840, 0)]
    rumbo, inclina, abanico = [], [(1, 20), (500, 14), (720, -14), (900, 8), (1100, 0)], [(500,
        0), (740, 1.5), (1050, 0)]
    if sale:
        rumbo = [(sale - 420, 0), (sale, -140)]
        alas += [(sale, 0), (sale + 90, 1, "f"), (fin - 30, 1)]
        alza += [(sale, 0)] + _bate(sale + 90, int((fin - sale - 130) / 160))
        x += [(sale + 60, 0), (sale + 820, -165)]
        y += [(sale + 60, 0), (sale + 820, 88)]
        inclina += [(sale, 0), (sale + 300, 24)]
    d = dict(otro=[(1, quien), (fin - 12, quien), (fin - 4, 0)], otro_x=x, otro_y=y,
        otro_ala_i=alas, otro_ala_d=list(alas),
             otro_alza_i=alza, otro_alza_d=list(alza), otro_inclina=inclina, otro_abanico=abanico,
             temblor=[(800, 0), (870, .7)] + pasos(950, 90, -.5, .3, -.15, 0))
    if rumbo:
        d["otro_rumbo"] = rumbo
    return {k: [q for q in v if q[0] < fin] + ([(fin - 2, 0)] if k != "otro" else []) for k,
        v in d.items()}


def _campanada(t, fuerza=1.0, pre=""):
    """Toma aire, se estira de golpe y canta con el pico abierto de par en par."""
    return {pre + k: v for k, v in dict(
        agacha=[(t - 420, 0), (t - 130, .8), (t + 50, -.3, "r"), (t + 620, 0)],
        cuello=[(t - 420, 0), (t - 130, -.5), (t + 50, 1, "r"), (t + 620, 0)],
        garganta=[(t - 420, 0), (t - 130, .5), (t + 60, 1.3 * fuerza, "f"), (t + 700, 0)],
        pico=[(t - 100, 0), (t + 30, fuerza, "f"), (t + 520, fuerza * .9), (t + 700, 0)],
        ondas=[(t - 20, 0), (t + 60, fuerza), (t + 640, fuerza), (t + 950, 0)],
        cola=[(t - 420, 0), (t - 130, -8), (t + 60, 15, "r"), (t + 700, 0)]).items()}


def _junta(*partes):
    todo = {}
    for parte in partes:
        for k, v in parte.items():
            todo.setdefault(k, []).extend(v)
    return {k: sorted(v, key=lambda q: q[0]) for k, v in todo.items()}


_A, _V = 8000, 6800
GESTOS = {
    "aprendiz": (_A, _junta(
        _llega_y_se_va(6950, _A, JOVEN),
        dict(x=[(300, 0), (760, 34), (7000, 34), (7600, 0)], rumbo=[(420, RUMBO), (880, -RUMBO),
            (6900, -RUMBO), (7700, RUMBO)],
             ladeo=[(1900, 0), (2150, -14), (2700, -14), (2900, 0)], ceja=[(900, .35), (1200, 0),
                 (6900, 0), (7900, .35)],
             feliz=[(5790, 0), (5800, 1), (6700, 1), (6710, 0)], cabeceo=[(5700, 0), (5850, -16),
                 (6000, 0), (6150, -16), (6300, 0)],
             otro_ojo=[(1950, 0), (2050, .2), (2500, .2), (2700, 0)], otro_ojo2=[(1950, 0), (2050,
                 .2), (2500, .2), (2700, 0)],
             otro_inclina=[(2060, 0), (2300, 12), (2800, 12), (3050, 0)], otro_cabeceo=[(2060, 0),
                 (2300, -30), (2800, -30), (3050, 0)],
             otro_plumas=[(3300, 0), (3420, .9, "f"), (3900, 0)],
             otro_y=[(5700, 0), (5820, 13, "f"), (5950, 0, "a"), (6050, 0), (6170, 13, "f"),
                 (6300, 0, "a")],
             otro_feliz=[(5690, 0), (5700, 1), (6500, 1), (6510, 0)]),
        _campanada(1700, .55, "otro_"), _campanada(3300), _campanada(5000, .85, "otro_"))),
    "visita": (_V, _junta(
        _llega_y_se_va(5650, _V, HEMBRA),
        dict(x=[(300, 0), (760, 34), (5900, 34), (6500, 0)],
             rumbo=[(420, RUMBO), (880, -RUMBO), (1700, -RUMBO), (2060, RUMBO), (2330, RUMBO),
                 (2790, -68), (5800, -RUMBO), (6600, RUMBO)],
             inclina=[(1150, 0), (1450, 30), (1650, 30), (1900, 0)], cabeceo=[(1150, 0), (1450,
                 -30), (1650, -30), (1900, 0), (2600, 0), (2860, 14), (3300, 12), (3600, 0)],
             ala_d=[(1150, 0), (1450, .5), (1650, .5), (1900, 0)], ceja=[(900, .35), (1100, 0),
                 (6600, .35)],
             ojo=[(500, 1), (650, 1.15), (1100, 1.15), (1200, 1)], ojo2=[(500, 1), (650, 1.15),
                 (1100, 1.15), (1200, 1)],
             corazon=[(3900, 0), (4200, 1), (5400, 1), (5900, 0)], feliz=[(4090, 0), (4100, 1),
                 (5300, 1), (5310, 0)],
             otro_inclina=[(2720, 0), (2830, -20, "f"), (3300, -18), (3700, 0)],
                 otro_plumas=[(2720, 0), (2830, 1.2, "f"), (3300, .8), (3700, 0)],
             otro_ojo=[(2720, 0), (2800, -.8), (3300, -.8), (3500, 0)], otro_ojo2=[(2720, 0),
                 (2800, -.8), (3300, -.8), (3500, 0)],
             otro_ladeo=[(3900, 0), (4200, 16), (4800, 16), (5100, 0)], otro_feliz=[(4390, 0),
                 (4400, 1), (5000, 1), (5010, 0)]),
        _campanada(2830))),
}


def _acercar(gesto, entra=840, dura=1440):
    """Alarga solo la llegada, para que se vea y se oiga venir; lo demás corre igual, más tarde."""
    fin, pistas = gesto

    def cuando(t):
        return round(t * dura / entra) if t < entra else t + dura - entra

    return fin + dura - entra, {k: [(cuando(q[0]), *q[1:]) for q in v] for k, v in pistas.items()}


GESTOS = {nombre: _acercar(gesto) for nombre, gesto in GESTOS.items()}
TEXTOS = {
    "aprendiz": (
        N_("Un pájaro campana joven, todavía verde, prueba su campanada y le "
           "sale chillona. Guy le muestra cómo se hace."),
        N_("Guy le enseña a cantar a un joven. El segundo intento ya casi "
           "suena a campana.")),
    "visita": (
        N_("Llega una hembra, verde como las hojas. Guy le hace una reverencia "
           "y le canta de frente."),
        N_("Guy canta para su visita. Ella se despeina, lo piensa y se queda "
           "un rato.")),
}


def golpes():
    """Cuándo empuja el ala del que llega, para armar el sonido con los tiempos del dibujo."""
    salida = {}
    for nombre, (_dura, pistas) in GESTOS.items():
        alza = pistas["otro_alza_i"]
        salida[nombre] = [((a[0] + b[0]) / 2000, .75) for a, b in zip(alza,
            alza[1:]) if a[1] > 35 and b[1] < -20]
    return salida
