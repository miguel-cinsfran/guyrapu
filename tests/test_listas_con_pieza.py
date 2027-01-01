# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Toda lista de la interfaz usa la pieza común o está anotada como pendiente."""

import ast
import unittest
from pathlib import Path

RAIZ_UI = Path(__file__).resolve().parent.parent / "guyrapu" / "ui"
PIEZA = "lista_acciones.py"

LLAMADAS_DE_LISTA = (
    "wx.ListBox(",
    "wx.ListCtrl(",
    "wx.ListView(",
    "wx.CheckListBox(",
    "wx.TreeCtrl(",
    "wx.dataview",
)

NOMBRES_DE_LA_PIEZA = ("ListaConAcciones", "ListaConVacio")
# Los montajes que atan una lista a la pieza desde otro módulo de la ventana.
MONTAJES_DE_LA_PIEZA = ("_armar_canciones", "_armar_cola", "_armar_colecciones")

# Lo que todavía no pasó a la pieza, con el motivo. Pasar un módulo a la
# pieza obliga a borrar su línea: el alta sin la pieza y la baja de la lista
# son fallos.
PENDIENTES = {
    "dialogo_estado.py": (
        "lista de solo lectura sin acciones, en dialogo_estado.py:39"),
    "gui_construccion.py": "todavía no pasó a la pieza común",
}

# Lo que una lista vacía dice en una sola frase, con el motivo.
VACIOS_CORTOS = {
    "buscar_ventana.py": "va detrás de «No hay resultados para…»",
    "elegir_de_lista.py": "el cuadro no se abre sin opciones",
}


def _vacios(texto):
    """El texto de cada constante que dice qué muestra una lista vacía."""
    for nodo in ast.parse(texto).body:
        if not isinstance(nodo, ast.Assign):
            continue
        if "VACIO" not in getattr(nodo.targets[0], "id", ""):
            continue
        for hijo in ast.walk(nodo.value):
            if isinstance(hijo, ast.Constant) and isinstance(hijo.value, str):
                yield hijo.value


def _sin_explicar(textos, cortos):
    """Los módulos con una lista vacía que dice solo que está vacía."""
    return sorted({nombre for nombre, texto in textos.items()
                   if nombre not in cortos
                   and any(". " not in vacio for vacio in _vacios(texto))})


def _crea_lista(texto):
    """Si el módulo crea una lista por su cuenta."""
    return any(llamada in texto for llamada in LLAMADAS_DE_LISTA)


def _usa_la_pieza(texto):
    """Si el módulo nombra la pieza común o el montaje que la ata."""
    return any(nombre in texto for nombre in
               NOMBRES_DE_LA_PIEZA + MONTAJES_DE_LA_PIEZA)


def _leer_ui():
    """El texto de cada módulo de la interfaz, por nombre de archivo."""
    return {ruta.name: ruta.read_text(encoding="utf-8")
            for ruta in sorted(RAIZ_UI.rglob("*.py"))}


def _revisar(textos, pendientes):
    """Los fallos en las dos direcciones: sin pieza y pendientes vencidos."""
    sin_pieza = []
    vencidos = []
    for nombre, texto in textos.items():
        if nombre == PIEZA:
            continue
        crea = _crea_lista(texto)
        usa = _usa_la_pieza(texto)
        if crea and not usa and nombre not in pendientes:
            sin_pieza.append(nombre)
        if nombre in pendientes and (usa or not crea):
            vencidos.append(nombre)
    return sin_pieza, vencidos


def _detalle_sin_pieza(nombres):
    return "\n".join(
        f"{nombre}: crea una lista y no usa la pieza común. "
        f"Envuélvela con ListaConAcciones o ListaConVacio o agrégala a "
        f"PENDIENTES con su motivo."
        for nombre in nombres)


def _detalle_vencidos(nombres):
    return "\n".join(
        f"{nombre}: figura en PENDIENTES pero ya usa la pieza o ya no crea "
        f"ninguna lista. Sácala de PENDIENTES."
        for nombre in nombres)


class ListasConPiezaTest(unittest.TestCase):

    def test_una_lista_nueva_usa_la_pieza_o_esta_pendiente(self):
        sin_pieza, _ = _revisar(_leer_ui(), PENDIENTES)
        self.assertEqual(sin_pieza, [], _detalle_sin_pieza(sin_pieza))

    def test_pendientes_que_ya_no_corresponden(self):
        _, vencidos = _revisar(_leer_ui(), PENDIENTES)
        self.assertEqual(vencidos, [], _detalle_vencidos(vencidos))

    def test_una_lista_vacia_dice_que_va_a_haber(self):
        textos = _leer_ui()
        self.assertEqual([], _sin_explicar(textos, VACIOS_CORTOS))
        self.assertGreater(sum(1 for texto in textos.values()
                               for _ in _vacios(texto)), 30)

    def test_detecta_una_lista_vacia_sin_explicar(self):
        textos = {"mala.py": 'VACIO = N_("No hay temas.")',
                  "buena.py": 'VACIO = N_("No hay temas. Usa Agregar.")'}
        self.assertEqual(["mala.py"], _sin_explicar(textos, {}))


if __name__ == "__main__":
    unittest.main()
