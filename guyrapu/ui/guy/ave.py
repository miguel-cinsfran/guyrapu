# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Guy, un pájaro campana (Procnias nudicollis) con volumen.

Cada parte vive en el espacio del ave: f adelante, l a su izquierda, u arriba.
`rumbo` 0 mira de frente, 90 hacia la derecha y 180 de espaldas. El cuerpo es
una cadena de esferas y se dibuja su contorno, así que ningún giro lo aplasta.
Los rasgos de la cara van sobre la esfera de la cabeza, por longitud y latitud.
"""
from guyrapu.ui.guy.trazos import Lamina, coseno, seno

PLUMA, SOMBRA, LINEA, TENUE = "#FFFFFF", "#D9E8E6", "#527A76", "#9DBBB7"
PIEL, PIEL_OSCURA, PARPADO = "#28AFA1", "#15776D", "#17857A"
PICO, PICO_LUZ, BOCA, LENGUA, NARINA = (
    "#1E2B2A", "#3A4C4A", "#120C0E", "#C4606E", "#60716F")
OJO, OJO_CERRADO, PATA, PATA_OSCURA, ORO = (
    "#2A1712", "#0E2B28", "#4A5B59", "#2A3836", "#F2B93B")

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
              otro_abanico=0, otro_pata=0, mudanza=0)


class Ave:
    """Una pose: ubica cada punto del cuerpo y de la cara en el dibujo."""

    def __init__(self, pose=None):
        self.p = p = dict(REPOSO)
        p.update(pose or {})
        q = p["porte"]
        # El porte: pecho afuera, cuello alto y pico apenas levantado.
        # Se va al dormir y en lo tierno.
        p["inclina"] -= 3 * q
        p["cuello"] += .3 * q
        p["cabeceo"] += 5 * q
        self.lamina = Lamina()
        self.gordo = 1 + .13 * p["plumas"]
        self.baja = 4 + 9 * p["agacha"]
        self.r = 19.2
        self.centro = self.torso(9 + 2 * p["cuello"], 0, 100 + 9 * p["cuello"])
        self.cx, self.cy, _z = self.ver(self.centro)

    def torso(self, f, l, u):
        """Gira sobre la cadera con la inclinación, y se levanta para no hundirse en la rama."""
        a, b, du = coseno(self.p["inclina"]), seno(self.p["inclina"]), u - 22
        return f * a + du * b, l, 22 - f * b + du * a - self.baja + 14 * max(0, b)

    def ver(self, punto):
        f, l, u = punto
        p = self.p
        a, b = seno(p["rumbo"]), coseno(p["rumbo"])
        x, z, y = f * a + l * b, f * b - l * a, u - 50
        a, b = coseno(p["vuelco"]), seno(p["vuelco"])
        return (100 + p["x"] + x * a - y * b,
                108 - p["y"] - x * b - y * a, z)

    def bola(self, punto, radio):
        x, y, z = self.ver(punto)
        return (x, y, radio), z

    def cara(self, lon, lat, lejos=1.0):
        """Punto sobre la cabeza, respecto de su centro y con y hacia arriba."""
        p = self.p
        v = (coseno(lat) * coseno(lon), coseno(lat) * seno(lon), seno(lat))
        a, b = coseno(p["cabeceo"]), seno(p["cabeceo"])
        v = (v[0] * a - v[2] * b, v[1], v[0] * b + v[2] * a)
        a, b = seno(p["rumbo"] + p["cara"]), coseno(p["rumbo"] + p["cara"])
        x, z, y = v[0] * a + v[1] * b, v[0] * b - v[1] * a, v[2]
        a, b = coseno(p["ladeo"] + p["vuelco"]), seno(p["ladeo"] + p["vuelco"])
        r = self.r * lejos
        return (x * a - y * b) * r, (x * b + y * a) * r, z * r

    def en(self, punto):
        return self.cx + punto[0], self.cy - punto[1]

    def blancas(self, capa, formas, detalle):
        """Las partes blancas de una capa comparten una sola silueta."""
        for q in formas:
            self.lamina.forma(capa - .5, q, PLUMA, LINEA, 3.4)
        for q in formas:
            self.lamina.forma(capa, q, PLUMA)
        for q, relleno, linea, grosor in detalle:
            self.lamina.forma(capa + .1, q, relleno, linea, grosor)
