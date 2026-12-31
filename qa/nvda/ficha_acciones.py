# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué anota la ficha de las acciones de un control, sin abrir ventanas.

Arma el menú de verdad de una lista con acciones y lo lee, elemento por
elemento, igual que lo oiría la persona. El motivo de un botón y el texto de
una lista vacía salen de la pieza que los guarda.
"""

from __future__ import annotations


def _filas_de_menu(menu):
    filas = []
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        fila = {
            "etiqueta": item.GetItemLabel(),
            "encendida": bool(item.IsEnabled()),
        }
        submenu = item.GetSubMenu()
        if submenu is not None:
            fila["opciones"] = [
                hijo.GetItemLabel() for hijo in submenu.GetMenuItems()]
        filas.append(fila)
    return filas


def _leer_menu(pieza):
    try:
        menu = pieza.menu()
    except Exception as exc:
        return {"menu_no_leido": type(exc).__name__}
    try:
        return {"acciones": _filas_de_menu(menu)}
    except Exception as exc:
        return {"menu_no_leido": type(exc).__name__}
    finally:
        menu.Destroy()


def _motivo_de_boton(control) -> str:
    if not getattr(control, "_con_motivo", False):
        return ""
    try:
        return control.GetToolTipText() or ""
    except Exception:
        return ""


def leer(control):
    """Lo que hay que anotar de un control, solo con datos simples."""
    pieza = getattr(control, "lista_acciones", None)
    vacio_pieza = getattr(control, "lista_vacio", None)
    motivo_boton = _motivo_de_boton(control)
    if pieza is None and vacio_pieza is None and not motivo_boton:
        return None
    datos = {}
    if pieza is not None:
        datos.update(_leer_menu(pieza))
    if vacio_pieza is not None:
        texto_vacio = getattr(vacio_pieza, "_texto_vacio", "")
        if texto_vacio:
            datos["vacio"] = texto_vacio
    if motivo_boton:
        datos["motivo"] = motivo_boton
    return datos or None


def armar(datos, normalizar=None) -> list[str]:
    """Los renglones de las acciones, ya normalizados los valores de la PC."""
    if not datos:
        return []
    normalizar = normalizar or (lambda valor: valor)
    lineas = []
    if "menu_no_leido" in datos:
        lineas.append(
            f"menú no leído ({normalizar(datos['menu_no_leido'])})")
    for fila in datos.get("acciones") or ():
        linea = (f"accion etiqueta={normalizar(fila['etiqueta'])!r} "
                 f"encendida={bool(fila['encendida'])!r}")
        if "opciones" in fila:
            opciones = [normalizar(texto) for texto in fila["opciones"]]
            linea += f" opciones={opciones!r}"
        lineas.append(linea)
    if datos.get("vacio"):
        lineas.append(f"vacio={normalizar(datos['vacio'])!r}")
    if datos.get("motivo"):
        lineas.append(f"motivo={normalizar(datos['motivo'])!r}")
    return lineas
