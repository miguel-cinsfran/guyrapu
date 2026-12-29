# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué anota la ficha de lo que se elige de una lista de textos.

Lee las opciones de un desplegable por wx y la barra de menús de la ventana,
sin abrir menús ni desplegar listas, y arma sus renglones.
"""

from __future__ import annotations


def leer_control(control, rol):
    """Las opciones de un desplegable, o None si el control no lo es."""
    if rol != 46 or not hasattr(control, "GetStrings"):
        return None
    return {"opciones": [str(opcion) for opcion in control.GetStrings()]}


def _filas_de_menu(menu, ruta, filas):
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        fila = {
            "ruta": list(ruta),
            "etiqueta": item.GetItemLabel(),
            "encendido": bool(item.IsEnabled()),
        }
        if item.IsCheckable():
            fila["marcado"] = bool(item.IsChecked())
        filas.append(fila)
        submenu = item.GetSubMenu()
        if submenu is not None:
            _filas_de_menu(submenu, ruta + [item.GetItemLabel()], filas)


def leer_barra(ventana):
    """Los elementos de la barra de menús, en orden y con su camino."""
    leer = getattr(ventana, "GetMenuBar", None)
    if leer is None:
        return None
    barra = leer()
    if barra is None:
        return None
    filas = []
    for indice in range(barra.GetMenuCount()):
        menu = barra.GetMenu(indice)
        if menu is None:
            continue
        _filas_de_menu(menu, [barra.GetMenuLabel(indice)], filas)
    return {"menus": filas}


def armar(datos, normalizar=None) -> list[str]:
    """Los renglones de las opciones o de la barra, ya normalizados."""
    if not datos:
        return []
    normalizar = normalizar or (lambda valor: valor)
    lineas = []
    if "opciones" in datos:
        opciones = [normalizar(texto) for texto in datos["opciones"]]
        lineas.append(f"opciones={opciones!r}")
    for fila in datos.get("menus") or ():
        ruta = [normalizar(texto) for texto in fila["ruta"]]
        linea = (f"menú ruta={ruta!r} "
                 f"etiqueta={normalizar(fila['etiqueta'])!r} "
                 f"encendido={bool(fila['encendido'])!r}")
        if "marcado" in fila:
            linea += f" marcado={bool(fila['marcado'])!r}"
        lineas.append(linea)
    return lineas
