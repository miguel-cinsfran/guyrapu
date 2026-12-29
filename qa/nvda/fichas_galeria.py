# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ficha de accesibilidad de las muestras de la galería, sin NVDA.

    python qa/nvda/fichas_galeria.py [MUESTRA...]

Abre cada muestra de la galería en un proceso propio, en un escritorio
oculto, y la recorre página por página con Tab y Mayús+Tab. Cada
incumplimiento es un renglón con la muestra, la página, el control y la
regla. Sin nombres recorre todas las muestras; con nombres, solo esas.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

COD_OK = 0
COD_FALLO = 1
COD_INSTRUMENTO = 2
PROCESOS = 4
ESCRITORIO_VISIBLE = "Default"
TOPE_SEGUNDOS = 90


def nombre_escritorio():
    """El nombre del escritorio de este hilo, como lo lee `fichas.py`."""
    from qa.nvda import fichas

    return fichas.nombre_escritorio()


def elegir_muestras(nombres=()):
    """Las entradas de la galería pedidas, o todas si no hay nombres."""
    from qa import galeria

    por_nombre = {entrada[0]: entrada for entrada in galeria.muestras.MUESTRAS}
    if not nombres:
        return list(galeria.muestras.MUESTRAS)
    desconocidas = [nombre for nombre in nombres if nombre not in por_nombre]
    if desconocidas:
        raise ValueError(", ".join(desconocidas))
    vistas = set()
    salida = []
    for nombre in nombres:
        if nombre not in vistas:
            vistas.add(nombre)
            salida.append(por_nombre[nombre])
    return salida


def _motivo(exc) -> str:
    texto = str(exc).strip()
    return texto or exc.__class__.__name__


def _resultado_fallido(nombre, motivo) -> dict:
    from qa.nvda import reglas_ficha

    return {
        "muestra": nombre,
        "paginas": [],
        "hallazgos": [reglas_ficha.fallo_muestra(nombre, motivo)],
    }


def _json_de(texto):
    for linea in reversed(str(texto or "").splitlines()):
        if not linea.strip().startswith("{"):
            continue
        try:
            datos = json.loads(linea)
        except ValueError:
            continue
        if isinstance(datos, dict):
            return datos
    return None


def _una_muestra(nombre) -> dict:
    orden = [sys.executable, "-B", str(Path(__file__).resolve()),
             "--_muestra", nombre]
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1")
    try:
        procesado = subprocess.run(
            orden, cwd=str(RAIZ), capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=entorno,
            timeout=TOPE_SEGUNDOS)
    except subprocess.TimeoutExpired:
        return _resultado_fallido(
            nombre, f"tardó más de {TOPE_SEGUNDOS} s")
    datos = _json_de(procesado.stdout)
    if datos is not None and "muestra" in datos:
        return datos
    motivo = (procesado.stderr.strip().splitlines() or ["sin salida"])[-1]
    return _resultado_fallido(nombre, motivo[-200:])


def _leer(control, metodo, defecto=None):
    try:
        return getattr(control, metodo)()
    except Exception:
        return defecto


def _id_control(control) -> int:
    hwnd = int(_leer(control, "GetHandle", 0) or 0)
    if hwnd:
        return hwnd
    return -int(_leer(control, "GetId", 0) or 0)


def _acepta_foco(control) -> bool:
    import wx

    if not isinstance(control, wx.Control) or isinstance(
            control, (wx.BookCtrlBase, wx.RadioBox)):
        return False
    try:
        enfocable = bool(control.AcceptsFocus())
    except Exception:
        return False
    grupo = getattr(control, "_grupo_foco", None)
    if grupo is None:
        return enfocable
    try:
        return enfocable and bool(grupo.es_vigente(control))
    except Exception:
        return False


def _atajo_msaa(control, clase, visible, habilitado) -> str:
    if not visible or not habilitado:
        return ""
    if not (clase in ("wxButton", "wxCheckBox", "wxRadioButton",
                      "wxToggleButton") or clase.endswith("Button")):
        return ""
    hwnd = _id_control(control)
    if hwnd <= 0:
        return ""
    try:
        from qa.nvda import ficha_lectura
        return str(ficha_lectura.leer_msaa(hwnd).get("atajo") or "")
    except Exception:
        return ""


def _datos_control(control, padre_id, grupos, rb_group) -> dict:
    clase = str(_leer(control, "GetClassName", type(control).__name__))
    visible = bool(_leer(control, "IsShownOnScreen", False))
    habilitado = bool(_leer(control, "IsEnabled", False))
    datos = {
        "id": _id_control(control),
        "padre": padre_id,
        "clase": clase,
        "nombre": str(_leer(control, "GetName", "") or ""),
        "etiqueta": str(_leer(control, "GetLabel", "") or ""),
        "visible": visible,
        "habilitado": habilitado,
        "enfocable": _acepta_foco(control),
        "boton_opcion": clase.endswith("RadioButton"),
        "elegido": False,
        "grupo_opcion": "",
        "atajo": _atajo_msaa(control, clase, visible, habilitado),
    }
    if datos["boton_opcion"]:
        datos["elegido"] = bool(control.GetValue())
        try:
            nuevo = bool(control.GetWindowStyleFlag() & rb_group)
        except Exception:
            nuevo = False
        actual = grupos.get(padre_id)
        if actual is None or nuevo:
            actual = grupos.get(("siguiente", padre_id), 0) + 1
            grupos[("siguiente", padre_id)] = actual
        grupos[padre_id] = actual
        datos["grupo_opcion"] = f"{padre_id}:{actual}"
    return datos


def _controles_de(ventana) -> list:
    import wx

    salida = []
    grupos = {}

    def recorrer(control, padre_id):
        try:
            hijos = list(control.GetChildren())
        except Exception:
            hijos = []
        for hijo in hijos:
            datos = _datos_control(hijo, padre_id, grupos, wx.RB_GROUP)
            salida.append(datos)
            recorrer(hijo, datos["id"])

    recorrer(ventana, None)
    return salida


def _paginas_de(ventana) -> list:
    from qa import galeria

    libros = galeria._libros(ventana)
    if not libros:
        return [(None, None, None)]
    paginas = []
    for libro in libros:
        for indice in range(libro.GetPageCount()):
            try:
                texto = str(libro.GetPageText(indice))
            except Exception:
                texto = f"página {indice + 1}"
            paginas.append((libro, indice, texto))
    return paginas


def _activa_pagina(ventana, libro, indice) -> None:
    from qa import galeria

    if libro is not None:
        import wx

        libro.SetSelection(indice)
        wx.SafeYield()
        perezoso = getattr(ventana, "_libro_perezoso", None)
        if perezoso is not None:
            perezoso.construir(indice)
    galeria._aplicar_layout(ventana)


def _recorrer_con_ids(ventana) -> dict:
    from unittest import mock

    from qa.nvda import ficha_lectura

    original = ficha_lectura.leer_control

    def leer(control):
        datos = original(control)
        clase = str(_leer(control, "GetClassName", type(control).__name__))
        datos["id"] = _id_control(control)
        datos["declarado"] = str(_leer(control, "GetName", "") or "")
        datos["clase"] = clase
        datos["boton_opcion"] = clase.endswith(("RadioButton", "RadioBox"))
        return datos

    with mock.patch.object(ficha_lectura, "leer_control", leer):
        return ficha_lectura.recorrer(ventana, "")


def _recorrer_pagina(ventana, muestra, pagina) -> list:
    from qa.nvda import reglas_ficha

    try:
        controles = _controles_de(ventana)
        recorrido = _recorrer_con_ids(ventana)
    except Exception as exc:
        return [reglas_ficha.fallo_recorrido(muestra, pagina, _motivo(exc))]
    return reglas_ficha.analizar({
        "muestra": muestra,
        "pagina": pagina,
        "paradas": recorrido.get("paradas") or [],
        "controles": controles,
    })


def recorrer_ventana(ventana, muestra="ventana") -> dict:
    """Recorre una ventana abierta por sus páginas y devuelve lo hallado."""
    from qa.nvda import reglas_ficha

    hallazgos = []
    paginas = []
    try:
        lista = _paginas_de(ventana)
    except Exception as exc:
        return {
            "muestra": muestra,
            "paginas": [],
            "hallazgos": [reglas_ficha.fallo_recorrido(
                muestra, None, _motivo(exc))],
        }
    for libro, indice, pagina in lista:
        paginas.append(pagina)
        try:
            _activa_pagina(ventana, libro, indice)
            hallazgos.extend(_recorrer_pagina(ventana, muestra, pagina))
        except Exception as exc:
            hallazgos.append(
                reglas_ficha.fallo_recorrido(muestra, pagina, _motivo(exc)))
    return {"muestra": muestra, "paginas": paginas, "hallazgos": hallazgos}


def _mostrar_padres(ventana) -> None:
    """Muestra los padres ocultos de la muestra para que el foco los vea."""
    if not hasattr(ventana, "GetParent"):
        return
    padre = ventana.GetParent()
    while padre is not None:
        if not padre.IsShown():
            padre.ShowWithoutActivating()
        padre = padre.GetParent()


def recorrer_muestra(nombre) -> dict:
    """Arma una muestra como la galería y la recorre entera."""
    import contextlib

    import wx

    from qa import galeria

    encontrar_foco = wx.Window.FindFocus
    with contextlib.ExitStack() as pila:
        ventana, _entrada, app = galeria._preparar_muestra(
            nombre, False, pila)
        wx.Window.FindFocus = encontrar_foco
        _mostrar_padres(ventana)
        resultado = recorrer_ventana(ventana, nombre)
    del app
    return resultado


def _hijo(nombre) -> int:
    from qa.nvda import reglas_ficha

    try:
        resultado = recorrer_muestra(nombre)
    except Exception as exc:
        resultado = {
            "muestra": nombre,
            "paginas": [],
            "hallazgos": [reglas_ficha.fallo_muestra(nombre, _motivo(exc))],
        }
    print(json.dumps(resultado, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("muestras", nargs="*", metavar="MUESTRA")
    analizador.add_argument("--_muestra", help=argparse.SUPPRESS)
    args = analizador.parse_args(argv)
    if args._muestra:
        return _hijo(args._muestra)
    if nombre_escritorio().strip().casefold() == (
            ESCRITORIO_VISIBLE.casefold()):
        print("La ficha de la galería no se recorre en el escritorio que se "
              "ve; hay que correrla en un escritorio aparte.", flush=True)
        return COD_INSTRUMENTO
    try:
        elegidas = elegir_muestras(args.muestras)
    except ValueError as exc:
        print(f"No hay muestra con este nombre: {exc}", file=sys.stderr)
        return COD_INSTRUMENTO
    inicio = time.monotonic()
    with ThreadPoolExecutor(max_workers=PROCESOS) as ejecutor:
        resultados = list(ejecutor.map(
            _una_muestra, [entrada[0] for entrada in elegidas]))
    hallazgos = [hallazgo for resultado in resultados
                 for hallazgo in (resultado.get("hallazgos") or [])]
    from qa.nvda import reglas_ficha

    for hallazgo in hallazgos:
        print(reglas_ficha.formatear(hallazgo), flush=True)
    paginas = sum(len(resultado.get("paginas") or [])
                  for resultado in resultados)
    segundos = time.monotonic() - inicio
    print(f"{len(elegidas)} muestras, {paginas} páginas, "
          f"{len(hallazgos)} incumplimientos en {segundos:.1f} s", flush=True)
    return COD_FALLO if hallazgos else COD_OK


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main())
