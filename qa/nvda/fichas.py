# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Fichas de accesibilidad de las ventanas del carril, sin NVDA.

`fichas.py sacar` abre cada ventana en el escritorio oculto y guarda lo que
Windows entrega por MSAA en cada parada de Tab. `comparar` dice qué fichas
cambiaron, faltan o sobran; no abre ventanas.

    python qa/nvda/fichas.py sacar --salida CARPETA [VENTANAS...]
    python qa/nvda/fichas.py comparar VIEJA NUEVA
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

COD_OK = 0
COD_FALLO = 1
COD_INSTRUMENTO = 2
COD_CAMBIOS = 7
PROCESOS_POR_DEFECTO = 4
ESCRITORIO_VISIBLE = "Default"


def nombre_escritorio():
    """El nombre del escritorio de este hilo, o vacío si Windows no lo da."""
    import ctypes
    from ctypes import wintypes

    usuario = ctypes.WinDLL("user32", use_last_error=True)
    nucleo = ctypes.WinDLL("kernel32", use_last_error=True)
    usuario.GetThreadDesktop.argtypes = [wintypes.DWORD]
    usuario.GetThreadDesktop.restype = wintypes.HANDLE
    usuario.GetUserObjectInformationW.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    usuario.GetUserObjectInformationW.restype = wintypes.BOOL
    nucleo.GetCurrentThreadId.restype = wintypes.DWORD
    escritorio = usuario.GetThreadDesktop(nucleo.GetCurrentThreadId())
    if not escritorio:
        return ""
    bufer = ctypes.create_unicode_buffer(256)
    necesarios = wintypes.DWORD()
    ok = usuario.GetUserObjectInformationW(
        escritorio, 2, ctypes.cast(bufer, ctypes.c_void_p),
        ctypes.sizeof(bufer), ctypes.byref(necesarios))
    return bufer.value if ok else ""


def _tabla():
    from qa.nvda import ventanas_app, ventanas_principal

    salida = []
    vistas = set()
    for entrada in (list(ventanas_app.VENTANAS)
                    + list(ventanas_principal.VENTANAS)):
        nombre = entrada["nombre"]
        if nombre not in vistas:
            vistas.add(nombre)
            salida.append(entrada)
    return salida


def elegir_entradas(nombres):
    """Las entradas pedidas, o todas las de ambas tablas si no hay ninguna."""
    tabla = _tabla()
    if not nombres:
        return tabla
    por_nombre = {entrada["nombre"]: entrada for entrada in tabla}
    salida = []
    vistas = set()
    for nombre in nombres:
        if nombre not in por_nombre:
            raise ValueError(f"no hay ventana «{nombre}»")
        if nombre not in vistas:
            vistas.add(nombre)
            salida.append(por_nombre[nombre])
    return salida


def repartir(entradas, procesos=PROCESOS_POR_DEFECTO):
    """Las listas salteadas por orden: 0, 4, 8... al primero."""
    if procesos < 1:
        raise ValueError("la cantidad de procesos tiene que ser al menos 1")
    return [list(entradas[indice::procesos]) for indice in range(procesos)]


def _indice_pagina(entrada, ventana):
    from qa.nvda import ventanas_principal

    pagina = entrada["pagina"]
    paginas = entrada.get("paginas")
    if paginas is None:
        paginas = ventanas_principal.paginas_de_interaccion()
    try:
        return list(paginas).index(pagina)
    except ValueError:
        raise RuntimeError(
            f"la lista de páginas de «{ventana}» no tiene «{pagina}»") from None


def _elegir_pagina(banco, entrada, ventana):
    indice = _indice_pagina(entrada, ventana)
    banco.pedir("pestanas", ventana=ventana, indice=indice)


def _abrir(banco, entrada):
    from qa.nvda import app, ventanas_principal

    if not entrada.get("menu"):
        ventanas_principal.enfocar(banco, entrada)
        return
    banco.pedir("menu_click", etiqueta=entrada["menu"], tiempo=10.0)
    app._contestar_cuadro_previo(entrada)
    titulo = entrada.get("titulo_menu") or entrada["titulo"]
    if banco.esperar_ventana(titulo, segundos=15.0) is None:
        raise RuntimeError(f"no se abrió la ventana «{titulo}»")
    if entrada.get("pagina"):
        _elegir_pagina(banco, entrada, titulo)
    if entrada.get("pulsar"):
        banco.pedir("pulsar", ventana=titulo, nombre=entrada["pulsar"],
                    responder_ya=True)
        if banco.esperar_ventana(entrada["titulo"], segundos=15.0) is None:
            raise RuntimeError(
                f"no se abrió la ventana «{entrada['titulo']}»")


def _ventana_visible(banco, titulo):
    objetivo = titulo.strip().lower()
    for ventana in banco.ventanas():
        if ventana.get("visible") and objetivo in (
                ventana.get("titulo") or "").lower():
            return True
    return False


def _cerrar_ventana(banco, titulo):
    limite = time.monotonic() + 5.0
    while time.monotonic() < limite:
        if not _ventana_visible(banco, titulo):
            # Cerrar una pregunta puede abrir la siguiente con el mismo título.
            time.sleep(0.2)
            if not _ventana_visible(banco, titulo):
                return
            continue
        try:
            banco.pedir("cerrar_ventana", ventana=titulo, tiempo=10.0)
        except Exception:
            return
        time.sleep(0.05)


def _cerrar(banco, entrada):
    if not entrada.get("menu"):
        return
    _cerrar_ventana(banco, entrada["titulo"])
    titulo_menu = entrada.get("titulo_menu")
    if titulo_menu and titulo_menu != entrada["titulo"]:
        _cerrar_ventana(banco, titulo_menu)


def _extraer(banco, entrada):
    from qa.nvda import ficha_lectura, preparaciones

    with preparaciones.preparada(banco, entrada):
        try:
            _abrir(banco, entrada)
            respuesta = banco.pedir(
                "llamar", metodo="carril_ficha", args=[entrada["titulo"]],
                tiempo=120.0)
            devuelto = respuesta.get("datos", {}).get("devuelto") or {}
            return ficha_lectura.texto(
                devuelto.get("cuadro") or {},
                devuelto.get("paradas") or [],
                entrada.get("valor_variable") or ())
        finally:
            _cerrar(banco, entrada)


def _motivo(exc):
    texto = str(exc).strip()
    return texto or exc.__class__.__name__


def _recorrer_parte(parte):
    if not parte:
        return []
    from qa.nvda import app

    resultados = []
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as base:
            banco = app.Aplicacion(Path(base))
            try:
                banco.arrancar()
                if not banco.esperar_lista():
                    raise RuntimeError(
                        "la aplicación no abrió su ventana principal")
                for entrada in parte:
                    try:
                        texto = _extraer(banco, entrada)
                    except Exception as exc:
                        resultados.append(
                            (entrada["nombre"], None, _motivo(exc)))
                    else:
                        resultados.append((entrada["nombre"], texto, None))
            finally:
                banco.cerrar()
    except Exception as exc:
        hechos = {nombre for nombre, _texto, _motivo in resultados}
        motivo = _motivo(exc)
        for entrada in parte:
            if entrada["nombre"] not in hechos:
                resultados.append((entrada["nombre"], None, motivo))
    return resultados


def sacar(salida, nombres=(), procesos=PROCESOS_POR_DEFECTO):
    """Saca las fichas pedidas y devuelve el código de salida."""
    from qa.nvda import app as carril

    escritorio = nombre_escritorio().strip().casefold()
    if escritorio == ESCRITORIO_VISIBLE.casefold():
        print("Las fichas no se sacan en el escritorio que se ve; hay que "
              "correrlas en un escritorio aparte.", flush=True)
        return COD_INSTRUMENTO
    if procesos < 1:
        print("La cantidad de procesos tiene que ser al menos 1.",
              flush=True)
        return COD_INSTRUMENTO
    try:
        entradas = elegir_entradas(nombres)
    except ValueError as exc:
        print(f"Sin ventana: {exc}", flush=True)
        return COD_INSTRUMENTO
    os.environ[carril.VAR_FICHAS] = "1"
    carpeta = Path(salida)
    carpeta.mkdir(parents=True, exist_ok=True)
    partes = [parte for parte in repartir(entradas, procesos) if parte]
    resultados = []
    if partes:
        with ThreadPoolExecutor(max_workers=len(partes)) as ejecutor:
            for resultado in ejecutor.map(_recorrer_parte, partes):
                resultados.extend(resultado)
    fallos = {}
    for nombre, texto, motivo in resultados:
        destino = carpeta / f"{nombre}.txt"
        if motivo is not None:
            destino.unlink(missing_ok=True)
            fallos[nombre] = motivo
        else:
            destino.write_text(texto, encoding="utf-8", newline="\n")
    for entrada in entradas:
        nombre = entrada["nombre"]
        if nombre in fallos:
            print(f"sin ficha {nombre}: {fallos[nombre]}", flush=True)
    return COD_FALLO if fallos else COD_OK


def _fichas(carpeta):
    return {archivo.stem: archivo.read_bytes()
            for archivo in Path(carpeta).glob("*.txt")}


def comparar(vieja, nueva):
    """Dice una por renglón las fichas que cambiaron, faltan o sobran."""
    viejas = _fichas(vieja)
    nuevas = _fichas(nueva)
    distintas = 0
    for nombre in sorted(set(viejas) | set(nuevas)):
        if (nombre not in viejas or nombre not in nuevas
                or viejas[nombre] != nuevas[nombre]):
            print(nombre, flush=True)
            distintas += 1
    return COD_CAMBIOS if distintas else COD_OK


def main(argv=None):
    analizador = argparse.ArgumentParser(
        description="Fichas de accesibilidad de las ventanas del carril.")
    ordenes = analizador.add_subparsers(dest="orden", required=True)
    sacar_p = ordenes.add_parser("sacar", help="escribe las fichas")
    sacar_p.add_argument("--salida", required=True, metavar="CARPETA")
    sacar_p.add_argument(
        "--procesos", type=int, default=PROCESOS_POR_DEFECTO,
        metavar="N", help="procesos de la aplicación a la vez")
    sacar_p.add_argument("ventanas", nargs="*", metavar="VENTANA")
    comparar_p = ordenes.add_parser(
        "comparar", help="dice qué fichas cambiaron, faltan o sobran")
    comparar_p.add_argument("vieja", metavar="VIEJA")
    comparar_p.add_argument("nueva", metavar="NUEVA")
    args = analizador.parse_args(argv)
    if args.orden == "sacar":
        return sacar(args.salida, args.ventanas, args.procesos)
    return comparar(args.vieja, args.nueva)


if __name__ == "__main__":
    sys.exit(main())
