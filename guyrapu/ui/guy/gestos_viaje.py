# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los viajes de Guy: de un lapacho a otro, y de la rama baja a la alta para cantar.

`mudanza` corre el paisaje de 0 a 1 mientras él vuela casi en el centro del cuadro.
"""
from guyrapu.ui.guy import pasos
from guyrapu.ui.guy.ave import REPOSO

RUMBO = REPOSO["rumbo"]
ALTA_X, ALTA_Y = 76, 149


def _alas(ala, alza):
    return dict(ala_i=list(ala), ala_d=list(ala), alza_i=list(alza), alza_d=list(alza))


def _aleteo(desde, hasta, ciclo=160, sube=48, baja=-32):
    """Golpes de ala parejos y rápidos, unos seis por segundo: arriba al
    empezar cada ciclo, abajo a la mitad."""
    n = int(round((hasta - desde) / ciclo))
    return sum([[(desde + ciclo * i, sube), (desde + ciclo * (i + .5), baja)] for i in range(n)],
        [])


def _sostiene(golpes, base, empuje):
    """El cuerpo sube un poco con cada golpe hacia abajo y cede mientras el ala vuelve."""
    return [(ms + 40, base + (empuje if alza < 0 else -empuje)) for ms, alza in golpes]


# Sale con todo, sigue parejo, planea antes de llegar y frena con tres golpes grandes.
_SALE, _SIGUE, _FRENA = _aleteo(450, 1010, 140, 60, -46), _aleteo(1010, 2130, 160), _aleteo(2560,
    3100, 180, 62, -30)
_LATE = _SALE + _SIGUE
MUDARSE = (4400, dict(
    mudanza=[(430, 0), (3040, 1)],
    agacha=[(300, 1.15), (440, -.35, "f"), (900, 0), (3080, 0), (3200, 1.1, "f"), (3650, 0)],
    y=[(330, 0), (640, 30, "f")] + _sostiene(_LATE[4:], 58, 3) + [(2350, 50), (2560,
        34)] + _sostiene(_FRENA, 26, 4)[:4] + [(3110, 0)],
    x=[(330, 0), (1100, -16), (2300, -14), (3070, 0)],
    rumbo=[(320, 82), (3070, 82), (3800, RUMBO)],
    inclina=[(300, 14), (440, 4), (760, 34), (2200, 36), (2560, 6), (2760, -20), (3110, -12),
        (3260, 12), (3700, 0)],
    cabeceo=[(300, 6), (760, -26), (2200, -26), (2760, 6), (3300, -10), (3700, 0)],
    **_alas([(330, 0), (450, 1, "f"), (3140, 1), (3400, .12), (3500, .3), (3680, 0)],
            [(330, 0)] + _LATE + [(2130, 16), (2330, 10), (2480, 20)] + _FRENA + [(3130, 40),
                (3400, 0)]),
    abanico=[(500, 0), (800, .5), (2300, .5), (2700, 1.9), (3130, 1.6), (3600, 0)],
    pata=[(2560, 0), (3000, 0)],
    temblor=[(3100, 0), (3180, 1)] + pasos(3270, 90, -.7, .45, -.28, .15, 0),
    hojas=[(3100, 0), (3300, .8), (3700, .8), (4300, 0)],
    plumas=[(3650, 0), (3800, .8, "f"), (4150, 0)],
    ceja=[(280, 1), (3200, 1), (3700, .1), (4350, .35)],
    cara=[(3500, 0), (3750, -26), (4000, -26), (4380, 0)],
))
SUBIR = (1700, dict(
    agacha=[(260, 1.1), (390, -.35, "f"), (1180, 0), (1290, .9, "f"), (1650, 0)],
    x=[(300, 0), (700, 6), (1200, ALTA_X)], y=[(300, 0), (1040, ALTA_Y + 12), (1200, ALTA_Y)],
    rumbo=[(300, 78), (900, 78), (1250, 10), (1690, -RUMBO)],
    inclina=[(300, -6), (600, 12), (1050, -14), (1300, 8), (1650, 0)],
    **_alas([(300, 0), (410, 1, "f"), (1250, 1), (1500, 0)], [(300, 0)] + _aleteo(410, 1110, 140,
        60, -46) + [(1190, 46), (1500, 0)]),
))
# La bajada es un planeo: salta de la rama, abre las alas, se desliza y frena con dos golpes.
BAJAR = (1980, dict(
    agacha=[(264, 1.0), (396, -.3, "f"), (1375, 0), (1518, 1.0, "f"), (1936, 0)],
    x=[(0, ALTA_X), (308, ALTA_X), (1375, 0)],
    y=[(0, ALTA_Y), (308, ALTA_Y), (462, ALTA_Y + 8, "f"), (1375, 0)],
    rumbo=[(0, -RUMBO), (308, -78), (1375, -78), (1925, RUMBO)],
    inclina=[(308, 8), (660, -10), (1155, 16), (1485, -8), (1925, 0)],
    abanico=[(440, 0), (770, .6), (1265, 1.7), (1650, 0)],
    **_alas([(308, 0), (440, 1, "f"), (1485, 1), (1815, 0)],
            [(308, 0), (462, 50), (660, 10), (1100, 14), (1100, 62), (1199, -30),
             (1298, 62), (1397, -30), (1540, 40), (1870, 0)]),
))


def en_alto(gesto):
    """Sube, hace el gesto en la rama alta y baja: una sola pista por parámetro, sin saltos.

    Lo que el gesto mueve de lugar se suma a la rama alta, y mira hacia el otro lado.
    """
    sube, medio = SUBIR[0], gesto[0]
    fin = sube + medio
    claves = set(SUBIR[1]) | set(gesto[1]) | set(BAJAR[1])
    corre = {"x": ALTA_X, "y": ALTA_Y}
    salida = {}
    for clave in claves:
        reposo = REPOSO.get(clave, 0)
        pista = list(SUBIR[1].get(clave, ()))
        llega = pista[-1][1] if pista else reposo
        pista.append((sube, llega))
        for q in gesto[1].get(clave, ()):
            valor = -q[1] if clave == "rumbo" else q[1] + corre.get(clave, 0)
            pista.append((q[0] + sube, valor, *q[2:]))
        pista.append((fin, llega))
        pista += [(q[0] + fin, *q[1:]) for q in BAJAR[1].get(clave, ()) if q[0] > 0]
        salida[clave] = pista
    return fin + BAJAR[0], salida


def golpes_de(gesto):
    """Cuándo empuja el ala, en segundos, y con cuánta fuerza: de acá sale el sonido del vuelo."""
    alza = sorted(gesto[1]["alza_i"])
    return [(round((a[0] + b[0]) / 2000, 3), round(min(1, (a[1] - b[1]) / 106), 2))
            for a, b in zip(alza, alza[1:]) if a[1] > 35 and b[1] < -20]
