# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuántas veces y en qué orden se recorren las ventanas en una sesión de NVDA.

La copia portátil y la aplicación se abren una sola vez por pasada. Lo que se
repite aquí es el recorrido, nunca el lector: entre pasadas se reinicia la app
sin tocar NVDA.
"""

from __future__ import annotations

import copy

from qa.nvda import app, transcripcion


class VentanasSinRecorrer(app.InstrumentoRoto):
    """Quedaron ventanas pedidas sin recorrer en ninguna pasada."""

    def __init__(self, faltantes, lineas):
        super().__init__(
            "sin recorrer "
            + ", ".join(f"«{nombre}»" for nombre in faltantes))
        self.lineas = lineas


def _confirmar(cliente, args, nombres, lecturas, lineas, revisar):
    """La segunda lectura de cada ventana distinta decide su candidata."""
    if not nombres:
        return
    args_confirmar = copy.copy(args)
    args_confirmar.ventana = list(nombres)
    resultado = {}
    app.recorrer_pasada(cliente, args_confirmar, [], revisar, resultado,
                        perdonar=True, compartir=False)
    for nombre in nombres:
        segunda = resultado["lecturas"].get(nombre)
        if segunda is None:
            continue
        primera = lecturas[nombre]
        candidata = transcripcion.CANDIDATAS / f"{nombre}.txt"
        if segunda == primera:
            transcripcion.escribir(nombre, primera, transcripcion.CANDIDATAS)
            continue
        candidata.unlink(missing_ok=True)
        lineas.append(f"dos lecturas distintas en «{nombre}»")
        lineas.extend(transcripcion.diferencia(primera, segunda).splitlines())


def recorrer(cliente, args, iniciales=(), revisar=None) -> list:
    """Recorre hasta N pasadas y confirma dentro de la misma sesión."""
    total = max(1, int(getattr(args, "pasadas", 1)))
    nombres = [entrada["nombre"] for entrada in app.seleccion(args)]
    pendientes = list(nombres)
    recorridas = set()
    lecturas = {}
    diferentes = set()
    lineas = list(iniciales)
    lineas.append("== ventanas de la aplicación ==")
    for _ in range(total):
        if not pendientes:
            break
        args_pasada = copy.copy(args)
        args_pasada.ventana = list(pendientes)
        resultado = {}
        app.recorrer_pasada(cliente, args_pasada, lineas, revisar, resultado,
                            perdonar=True)
        recorridas.update(resultado["recorridas"])
        lecturas.update(resultado["lecturas"])
        diferentes.update(resultado["diferentes"])
        pendientes = [nombre for nombre in nombres
                      if nombre not in recorridas]
    if getattr(args, "confirmar", False):
        _confirmar(cliente, args, sorted(diferentes), lecturas, lineas,
                   revisar)
    faltantes = [nombre for nombre in nombres if nombre not in recorridas]
    if faltantes:
        raise VentanasSinRecorrer(faltantes, lineas)
    if diferentes:
        raise app.TranscripcionCambiada(lineas)
    return lineas
