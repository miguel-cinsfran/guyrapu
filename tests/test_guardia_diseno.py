# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de cuándo la escena al aire se apartó de su diseño."""

import unittest

from guyrapu.obs import disenos_escena, guardia_diseno


DISENO = disenos_escena.Diseno(
    clase="imagen_en_imagen", principal="Juego", secundaria="Camara")


def _colocaciones():
    fuentes = [
        disenos_escena.Fuente("Juego", "captura", 1600, 900),
        disenos_escena.Fuente("Camara", "camara", 1280, 720),
    ]
    return disenos_escena.calcular(1600, 900, fuentes, DISENO)


def _elemento(colocacion, indice, **cambios):
    transformacion = {clave: valor for clave, valor in colocacion.items()
                      if clave not in ("nombre", "estado", "ancho", "alto")}
    transformacion.update(cambios)
    return {"sourceName": colocacion["nombre"], "sceneItemIndex": indice,
            "sceneItemTransform": transformacion}


def _elementos(**cambios):
    """Los dos elementos del diseño en su lugar, con cambios por nombre."""
    colocaciones = _colocaciones()
    indices = {"Camara": 2, "Juego": 1}
    return [_elemento(colocacion, indices[colocacion["nombre"]],
                      **cambios.get(colocacion["nombre"], {}))
            for colocacion in colocaciones]


class ApartadasTest(unittest.TestCase):

    def test_todo_en_su_lugar_no_hay_nada_que_aplicar(self):
        self.assertFalse(guardia_diseno.apartadas(
            _colocaciones(), _elementos()))

    def test_una_fuente_movida_dos_pixeles_pide_aplicar(self):
        self.assertTrue(guardia_diseno.apartadas(
            _colocaciones(),
            _elementos(Juego={"positionX": 2})))

    def test_una_fuente_movida_medio_pixel_no_pide_aplicar(self):
        self.assertFalse(guardia_diseno.apartadas(
            _colocaciones(),
            _elementos(Juego={"positionX": 0.5})))

    def test_el_orden_invertido_entre_dos_fuentes_pide_aplicar(self):
        elementos = _elementos()
        for elemento in elementos:
            elemento["sceneItemIndex"] = (
                2 if elemento["sourceName"] == "Juego" else 1)
        self.assertTrue(guardia_diseno.apartadas(_colocaciones(), elementos))

    def test_un_recorte_de_sin_recorte_no_cuenta(self):
        self.assertFalse(guardia_diseno.apartadas(
            _colocaciones(),
            _elementos(Camara={"cropLeft": 4}),
            sin_recorte=("Camara",)))

    def test_un_recorte_de_otra_fuente_cuenta(self):
        self.assertTrue(guardia_diseno.apartadas(
            _colocaciones(),
            _elementos(Juego={"cropLeft": 4}),
            sin_recorte=("Camara",)))

    def test_una_fuente_del_diseno_que_falta_no_aplica(self):
        elementos = [elemento for elemento in _elementos()
                     if elemento["sourceName"] != "Camara"]
        self.assertFalse(guardia_diseno.apartadas(_colocaciones(), elementos))


if __name__ == "__main__":
    unittest.main()
