# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las filas dibujadas de Administrar voces, sin wx."""

import unittest

from guyrapu.core import idioma, lista_voces, voces_disponibles
from guyrapu.ui import fila_voces
from guyrapu.ui.skin.filas import Fila

MEGA = 1024 * 1024


def _voz(nombre, genero=None, atributos=None):
    voz = {"nombre": nombre, "idioma": "es-ES", "genero": genero}
    if atributos is not None:
        voz["atributos"] = atributos
    return voz


def _paquete(identificador, proveedor, voces, uso=None, version=1):
    ficha = {
        "id": identificador, "tipo": "voz", "proveedor": proveedor,
        "nombre": identificador, "idioma": "es", "version": version,
        "licencia": "CC BY 4.0", "licencia_url": "https://ejemplo.test/lic",
        "voces": voces, "archivos": [{"bytes": 10 * MEGA}],
    }
    if uso is not None:
        ficha["uso"] = uso
    return ficha


def _entradas(catalogo=(), instalados=()):
    return voces_disponibles.ordenar(
        voces_disponibles.reunir(list(catalogo), list(instalados)))


class TestFilaDeMotor(unittest.TestCase):

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def test_nombre_y_cuentas_debajo(self):
        fon = _paquete("phonon-es", "phonon",
                       [_voz("Noa"), _voz("Marc"), _voz("Lia")])
        piper = _paquete("piper-a", "piper", [_voz("Ana")])
        instalado = dict(piper, instalado="2026-11-14T12:00:00-03:00")
        filas = lista_voces.filas_motores(_entradas([fon, piper], [instalado]))
        self.assertEqual(fila_voces.motor(filas[0]),
                         Fila("Phonon", "3 voces, 0 instaladas"))
        self.assertEqual(fila_voces.motor(filas[1]),
                         Fila("Piper", "1 voz, 1 instalada"))


class TestFilaDeVoz(unittest.TestCase):

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def test_nombre_con_coma_sin_instalar_y_aviso_a_la_derecha(self):
        voz = _voz("Ana, la cantante", "female",
                   atributos={"calidad": "high"})
        fon = _paquete("phonon-es", "phonon", [voz], uso="no_comercial")
        fila = lista_voces.filas_voces(_entradas([fon]), "phonon")[0]
        self.assertEqual(
            fila_voces.voz(fila),
            Fila("Ana, la cantante",
                 "Femenina, español (España), calidad alta",
                 "Uso no comercial", "", "", "Sin instalar"))

    def test_instalada_lleva_nota_en_acento(self):
        viejo = _paquete("piper-a", "piper", [_voz("Bruno", "male")])
        instalado = dict(viejo, instalado="2026-11-14T12:00:00-03:00")
        fila = lista_voces.filas_voces(
            _entradas([viejo], [instalado]), "piper")[0]
        self.assertEqual(
            fila_voces.voz(fila),
            Fila("Bruno", "Masculina, español (España)", "", "", "acento",
                 "Instalada"))

    def test_actualizable_lleva_nota_de_actualizacion(self):
        viejo = _paquete("piper-a", "piper", [_voz("Bruno", "male")])
        nuevo = dict(viejo, version=2)
        instalado = dict(viejo, instalado="2026-11-14T12:00:00-03:00")
        fila = lista_voces.filas_voces(
            _entradas([nuevo], [instalado]), "piper")[0]
        self.assertEqual(
            fila_voces.voz(fila),
            Fila("Bruno", "Masculina, español (España)", "", "", "acento",
                 "Actualización disponible"))


if __name__ == "__main__":
    unittest.main()
