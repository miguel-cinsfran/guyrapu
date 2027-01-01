# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Guy, un pájaro campana (Procnias nudicollis) con volumen.

Cada parte vive en el espacio del ave: f adelante, l a su izquierda, u arriba.
`rumbo` 0 mira de frente, 90 hacia la derecha y 180 de espaldas. El cuerpo es
una cadena de esferas y se dibuja su contorno, así que ningún giro lo aplasta.
Los rasgos de la cara van sobre la esfera de la cabeza, por longitud y latitud.
"""
from guyrapu.ui.guy.trazos import Lamina, Union, coseno, radial, seno

# La luz llega de arriba a la izquierda, del lado del sol y de la luna.
PLUMA, MEDIA, SOMBRA, HONDA = "#FCFAF4", "#E7E9E6", "#BCC5C8", "#93A0A9"
# Los tonos de entre medio, para que el plumón pase de la luz a la sombra sin escalones.
CLARA, MEDIA_SOMBRA, SOMBRA_HONDA = "#F3F3EE", "#D3D9D9", "#A6B2B8"
LINEA, TENUE = "#55727E", "#A3B9C3"
PIEL, PIEL_LUZ, PIEL_OSCURA, PARPADO = "#3FA092", "#92CFBE", "#1F5C56", "#2C7A6F"
PICO, PICO_LUZ, BOCA, LENGUA, NARINA = (
    "#2B3236", "#6A7679", "#120C0E", "#C4606E", "#8A9C9D")
OJO, IRIS, OJO_CERRADO, PATA, PATA_LUZ, PATA_OSCURA, ORO = (
    "#160C0A", "#74452A", "#0E2B28", "#6B7C84", "#A9B8BE", "#38474F", "#F2B93B")

REPOSO = dict(rumbo=58, cara=0, cabeceo=0, ladeo=0, inclina=0, agacha=0,
              y=0, x=0, vuelco=0, pico=0, ojo=1, ojo2=1, feliz=0, ala_i=0,
              ala_d=0, alza_i=0, alza_d=0, cola=0, abanico=0, plumas=0,
              garganta=0, cuello=0, pata=0, ondas=0, aura=0, notas=0,
              corazon=0, sueno=0, fruta=0, auriculares=0, chispas=0, fase=0,
              ceja=.35, porte=1, temblor=0, viento=0, hojas=0, gran=0,
              respuesta=0, arpa=0, terere=0, gota=0, semilla=0, luz=0,
              mariposa=0, pluma=0, tapa=0, burbuja=0, rayo=0, coro=0,
              viaje=0, trae=0, nubes=0, capa=0, otro=0, otro_rumbo=0,
              otro_x=0, otro_y=0, otro_cabeceo=0, otro_ladeo=0, otro_pico=0,
              otro_inclina=0, otro_agacha=0, otro_cuello=0, otro_ala_i=0,
              otro_ala_d=0, otro_alza_i=0, otro_alza_d=0, otro_plumas=0,
              otro_ojo=0, otro_ojo2=0, otro_feliz=0, otro_vuelco=0,
              otro_ondas=0, otro_cola=0, otro_garganta=0, otro_ceja=0,
              otro_abanico=0, otro_pata=0, mudanza=0, petalos=0)


class Ave:
    """Una pose: ubica cada punto del cuerpo y de la cara en el dibujo."""

    def __init__(self, pose=None, desnuda=True):
        # La cara y la garganta sin plumas son del macho.
        self.desnuda = desnuda
        self.p = p = dict(REPOSO)
        p.update(pose or {})
        q = p["porte"]
        # El porte: pecho afuera, cuello alto y pico apenas levantado.
        # Se va al dormir y en lo tierno.
        p["inclina"] -= 3 * q
        p["cuello"] += .3 * q
        p["cabeceo"] += 5 * q
        # De frente, el pico abierto o los ojos cerrados no se entienden: gira a tres cuartos.
        de_frente = max(0, coseno(p["rumbo"] + p["cara"]) - .6) / .4
        lado = 1 if p["rumbo"] + p["cara"] >= 0 else -1
        p["cara"] += 40 * lado * de_frente * min(
            1, max(p["pico"], 1 - min(p["ojo"], p["ojo2"]), p["feliz"]))
        self.lamina = Lamina()
        # Los giros de la pose, que cada punto del dibujo vuelve a usar.
        self._inclina, self._rumbo, self._vuelco, self._cabeceo, self._cara, self._ladeo = (
            (coseno(g), seno(g)) for g in (
                p["inclina"], p["rumbo"], p["vuelco"], p["cabeceo"],
                p["rumbo"] + p["cara"], p["ladeo"] + p["vuelco"]))
        self.gordo = 1 + .13 * p["plumas"]
        self.baja = 4 + 9 * p["agacha"]
        self.r = 19.2
        # De frente la cabeza es más ancha que el cuello: si no, parece la de un buitre.
        self.ancha = 1 + .13 * max(0, self._cara[0] * self._cabeceo[0]) ** 3
        self.centro = self.torso(9 + 2 * p["cuello"], 0, 100 + 9 * p["cuello"])
        self.cx, self.cy, _z = self.ver(self.centro)

    def torso(self, f, l, u):
        """Gira sobre la cadera con la inclinación, y se levanta para no hundirse en la rama."""
        (a, b), du = self._inclina, u - 22
        return f * a + du * b, l, 22 - f * b + du * a - self.baja + 14 * max(0, b)

    def ver(self, punto):
        f, l, u = punto
        p = self.p
        b, a = self._rumbo
        x, z, y = f * a + l * b, f * b - l * a, u - 50
        a, b = self._vuelco
        return (100 + p["x"] + x * a - y * b,
                108 - p["y"] - x * b - y * a, z)

    def bola(self, punto, radio):
        x, y, z = self.ver(punto)
        return (x, y, radio), z

    def cara(self, lon, lat, lejos=1.0):
        """Punto sobre la cabeza, respecto de su centro y con y hacia arriba."""
        v = (coseno(lat) * coseno(lon), coseno(lat) * seno(lon) * self.ancha, seno(lat))
        a, b = self._cabeceo
        v = (v[0] * a - v[2] * b, v[1], v[0] * b + v[2] * a)
        b, a = self._cara
        x, z, y = v[0] * a + v[1] * b, v[0] * b - v[1] * a, v[2]
        a, b = self._ladeo
        r = self.r * lejos
        return (x * a - y * b) * r, (x * b + y * a) * r, z * r

    def en(self, punto):
        return self.cx + punto[0], self.cy - punto[1]

    def blancas(self, capa, formas, detalle):
        """El bulto de las partes blancas, y encima sus plumas."""
        if formas:
            x, y, _z = self.ver(self.torso(4, 0, 66))
            self.lamina.forma(capa, Union(formas),
                              radial(x - 12, y - 16, 74, PLUMA, MEDIA, SOMBRA, HONDA))
        for q, relleno, linea, grosor in detalle:
            self.lamina.forma(capa + .1, q, relleno, linea, grosor)
