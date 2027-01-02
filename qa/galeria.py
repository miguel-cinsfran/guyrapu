# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Galería de las ventanas de la aplicación, fuera de la aplicación.

Cada muestra se arma en un proceso propio con su biblioteca gráfica, como
prepara `main.py` la ventana principal: idioma español, tema de la app y
datos aislados en una carpeta temporal. Se abre sin activar, se recorren
sus páginas como las elegiría el usuario y se guarda un PNG y un JSON por
captura. Ninguna muestra sale a la red ni lee los datos reales.
"""

from __future__ import annotations

import contextlib
import json
import logging
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

_RAIZ = Path(__file__).resolve().parent.parent
_QA = Path(__file__).resolve().parent
for _ruta in (str(_QA), str(_RAIZ)):
    if _ruta not in sys.path:
        sys.path.insert(0, _ruta)

import capturas
import galeria_geometria as geo
import galeria_muestras as muestras
import galeria_pantalla
from qa import galeria_argumentos as argumentos
from qa import proceso_con_tope
from qa import valores_de_la_pc as pc

logger = logging.getLogger(__name__)


def main(argv=None):
    args = argumentos._argumentos(argv, __doc__)
    if args._muestra:
        return _hijo(args)
    por_nombre = {entrada[0]: entrada for entrada in muestras.MUESTRAS}
    desconocidas = [nombre for nombre in args.solo if nombre not in por_nombre]
    if desconocidas:
        print("No hay muestra con este nombre: " + ", ".join(desconocidas),
              file=sys.stderr)
        return 2
    elegidas = ([por_nombre[n] for n in args.solo] if args.solo
                else list(muestras.MUESTRAS))
    carpeta = argumentos._carpeta_de(args)
    carpeta.mkdir(parents=True, exist_ok=True)
    lineas = []
    siguiente = 1
    fallidas = 0
    for nombre, clase, variante, _armar in elegidas:
        nuevas = _una_muestra(args.numeros.get(nombre, siguiente), nombre,
                              clase, variante, carpeta, args.oscura)
        lineas.extend(nuevas)
        fallidas += sum("FALLIDA:" in linea for linea in nuevas)
        siguiente += len(nuevas)
        # Una galería que calla varios minutos parece colgada.
        print(f"{nombre}: {len(nuevas)}", flush=True)
    (carpeta / "indice.md").write_text(geo.indice(lineas), encoding="utf-8")
    print(f"{len(lineas)} capturas, {fallidas} fallidas en {carpeta}")
    return 1 if fallidas else 0


def _una_muestra(numero, nombre, clase, variante, carpeta, oscura=False):
    import os
    orden = argumentos.orden_del_hijo(
        Path(__file__), numero, nombre, carpeta, oscura)
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        proc = proceso_con_tope.correr(
            orden, 90, cwd=str(_RAIZ), env=entorno)
    except subprocess.TimeoutExpired:
        return [geo.linea_indice(numero, nombre, clase, variante, "", "",
                                 0, 0) + " · FALLIDA: tardó más de 90 s"]
    datos = None
    for linea in reversed(proc.stdout.splitlines()):
        if linea.strip().startswith("{"):
            try:
                datos = json.loads(linea)
            except ValueError:
                pass
            break
    if datos is None:
        motivo = (proc.stderr.strip().splitlines() or ["sin salida"])[-1]
        return [geo.linea_indice(numero, nombre, clase, variante, "", "",
                                 0, 0) + " · FALLIDA: " + motivo[-160:]]
    return datos.get("lineas", [])


def _aislar(destino, pila):
    """Redirige las rutas a `destino`, con lo que la ventana lee al dibujarse."""
    from tests.rutas_temporales import redirigir_rutas

    if (_RAIZ / "app.ico").is_file():
        shutil.copy2(_RAIZ / "app.ico", destino)
    if (_RAIZ / "fonts").is_dir():
        shutil.copytree(_RAIZ / "fonts", Path(destino) / "fonts",
                        dirs_exist_ok=True)
    pila.enter_context(redirigir_rutas(destino))


def _preparar_muestra(nombre, oscura, pila):
    """Arma una muestra aislada, en silencio y con la pantalla simulada."""
    import wx
    from guyrapu.core import idioma

    por_nombre = {entrada[0]: entrada for entrada in muestras.MUESTRAS}
    entrada = por_nombre[nombre]
    app = wx.App(False)
    argumentos.preparar_apariencia(app, oscura)
    idioma.instalar("es")
    temporal = pila.enter_context(
        tempfile.TemporaryDirectory(prefix="galeria-"))
    datos = SimpleNamespace(carpeta=Path(temporal), pila=pila)
    pila.enter_context(galeria_pantalla.simular())
    _aislar(datos.carpeta, pila)
    _silenciar(pila)
    ventana = entrada[3](datos)
    ventana.ShowWithoutActivating()
    _aplicar_layout(ventana)
    return ventana, entrada, app


def _hijo(args):
    with contextlib.ExitStack() as pila:
        ventana, entrada, app = _preparar_muestra(
            args._muestra, args._oscura, pila)
        valores = pc.calcular()
        lineas = _capturar(ventana, entrada[0], entrada[1], entrada[2],
                           args._carpeta, args._numero, valores,
                           argumentos.apariencia_de(args._oscura))
    del app
    print(argumentos.responder(args, lineas))
    return 0


def _silenciar(pila):
    """Sin voz, sin sonidos y sin hilos que puedan salir a la red."""
    from unittest import mock
    from guyrapu.core import diagnostico
    from guyrapu.ui import accesibilidad
    from guyrapu.voice import sound_player

    pila.enter_context(mock.patch.object(
        accesibilidad, "anunciar", mock.Mock()))
    pila.enter_context(mock.patch.object(
        accesibilidad, "anunciar_con_sonido", mock.Mock()))
    pila.enter_context(mock.patch.object(
        diagnostico, "crear_hilo", mock.Mock()))
    try:
        sound_player.silenciar_todo(True)
    except Exception as exc:
        logger.debug("No se pudieron callar los sonidos: %s", exc)


def _aplicar_layout(ventana):
    """Corre los sizers: mostrar la ventana no basta para que wx los aplique.

    Sin esto los controles quedan en su tamaño mínimo y amontonados en el
    origen, aunque `IsShownOnScreen` diga que están visibles. Medido el
    20/11/2026 con la galería completa.
    """
    import wx
    ventana.Layout()
    for control in _descendientes(ventana):
        sizer = getattr(control, "GetSizer", None)
        if callable(sizer) and sizer():
            control.Layout()
    wx.SafeYield()


def _descendientes(ventana):
    hijos = list(ventana.GetChildren())
    for hijo in hijos:
        yield hijo
        yield from _descendientes(hijo)


def _libros(ventana):
    """Cuadernos de páginas del árbol, reconocidos por lo que saben hacer."""
    hallados = []

    def recorrer(control):
        metodos = ("GetPageCount", "GetPageText", "SetSelection",
                   "GetSelection")
        if all(hasattr(control, metodo) for metodo in metodos):
            if not any(control is libro for libro in hallados):
                hallados.append(control)
        try:
            hijos = list(control.GetChildren())
        except Exception:
            hijos = []
        for hijo in hijos:
            recorrer(hijo)

    recorrer(ventana)
    return hallados


def _capturar(ventana, nombre, clase, variante, salida, numero, valores=(),
              apariencia="clara"):
    import wx
    import captura_ventana as cap

    paginas = [(None, None)]
    libros = _libros(ventana)
    if libros:
        paginas = [(libro, i) for libro in libros
                   for i in range(libro.GetPageCount())]
    lineas = []
    for desplazamiento, (libro, i) in enumerate(paginas):
        pagina = None if libro is None else str(libro.GetPageText(i))
        if libro is not None:
            libro.SetSelection(i)
            wx.SafeYield()
            perezoso = getattr(ventana, "_libro_perezoso", None)
            if perezoso is not None:
                perezoso.construir(i)
            _aplicar_layout(ventana)
        n = numero + desplazamiento
        archivo = f"{n:02d}_{nombre}_{capturas.plegar(pagina or 'base')}.png"
        ruta = Path(salida) / archivo
        cap.pintar_completo(ventana, (ventana, *_descendientes(ventana)))
        ancho, alto = cap._guardar_png(ventana, ruta)
        contenido = _escribir_json(ventana, ruta.with_suffix(".json"),
                                   nombre, clase, variante, pagina, archivo,
                                   valores, apariencia)
        esquina = ventana.GetPosition()
        cliente = ventana.ClientToScreen((0, 0))
        desplazamiento = (cliente.x - esquina.x, cliente.y - esquina.y)
        if cap.botones_sin_pintar(wx.Image(str(ruta)), contenido["controles"],
                                  desplazamiento):
            logger.debug("Control sin pintar en %s, se repite la captura", ruta)
            cap.pintar_completo(ventana, (ventana, *_descendientes(ventana)))
            ancho, alto = cap._guardar_png(ventana, ruta)
        tapados = cap.botones_sin_pintar(
            wx.Image(str(ruta)), contenido["controles"], desplazamiento)
        motivo = (f"controles sin dibujar: {tapados}" if tapados else
                  geo.motivo_invalido(contenido["controles"],
                                      _colores_imagen(ruta),
                                      contenido["tamano"]))
        if motivo:
            lineas.append(geo.linea_fallida(n, nombre, clase, variante,
                                            motivo))
        else:
            lineas.append(geo.linea_indice(n, nombre, clase, variante,
                                           pagina, archivo, ancho, alto))
    return lineas


def _escribir_json(ventana, ruta, nombre, clase, variante, pagina, png,
                   valores=(), apariencia="clara"):
    origen = ventana.ClientToScreen((0, 0))
    pantalla = _area_de_trabajo()
    contenido = geo.captura_diccionario(
        muestra=nombre, clase=clase, variante=variante, pagina=pagina,
        png=png, tamano=_par(ventana.GetSize()),
        cliente=_par(ventana.GetClientSize()),
        tamano_minimo=_par(ventana.GetMinSize()), pantalla=pantalla,
        controles=_controles(ventana, origen, _ppi(), valores))
    contenido["apariencia"] = apariencia
    ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return contenido


def _colores_imagen(ruta):
    """Muestra de píxeles del PNG, para detectar una imagen casi de un color."""
    import wx
    imagen = wx.Image(str(ruta))
    if not imagen.IsOk():
        return []
    ancho_, alto_ = imagen.GetWidth(), imagen.GetHeight()
    paso = max(8, min(ancho_, alto_) // 40)
    return [(imagen.GetRed(x, y), imagen.GetGreen(x, y),
             imagen.GetBlue(x, y))
            for y in range(0, alto_, paso)
            for x in range(0, ancho_, paso)]


def _ppi():
    import wx
    try:
        ppi = wx.Display(0).GetPPI()
        return (int(ppi.GetWidth()), int(ppi.GetHeight()))
    except Exception:
        return (96, 96)


def _area_de_trabajo():
    import wx
    try:
        area = wx.Display(0).GetClientArea()
        return [int(area.GetWidth()), int(area.GetHeight())]
    except Exception as exc:
        logger.debug("No se pudo leer el área de trabajo: %s", exc)
        return list(wx.GetDisplaySize())


def _par(tamano):
    return [int(tamano.GetWidth()), int(tamano.GetHeight())]


def _controles(ventana, origen, ppi, valores=()):
    salida = []
    pendientes = [(ventana, None)]
    while pendientes:
        control, padre = pendientes.pop()
        if not getattr(control, "_es_aviso_pantalla", False):
            salida.append(_describir_control(
                control, padre, ventana, origen, ppi, valores))
        try:
            hijos = list(control.GetChildren())
        except Exception:
            hijos = []
        pendientes.extend((hijo, control) for hijo in reversed(hijos))
    return salida


def _describir_control(control, padre, ventana, origen, ppi, valores=()):
    pos = (origen if control is ventana else
           control.GetParent().ClientToScreen(control.GetPosition()))
    tamano = control.GetSize()
    etiqueta = _etiqueta(control)
    fuente = control.GetFont()
    return geo.control_diccionario(
        id=control.GetId(),
        padre=(None if padre is None or padre is ventana else padre.GetId()),
        clase=control.GetClassName(), nombre=control.GetName(),
        etiqueta=etiqueta,
        rect=geo.rect_relativo((pos.x, pos.y, tamano.x, tamano.y), origen),
        visible=control.IsShownOnScreen(), habilitado=control.IsEnabled(),
        enfocable=control.AcceptsFocus(),
        fg=geo.color_hex(control.GetForegroundColour()),
        bg=geo.color_hex(control.GetBackgroundColour()),
        fuente=geo.fuente_diccionario(fuente, ppi),
        texto_px=geo.medida_de_etiqueta(
            geo.texto_dibujado(control, etiqueta), control.GetFullTextExtent),
        valores=valores)


def _etiqueta(control):
    try:
        return control.GetLabel() or ""
    except Exception:
        return ""


class VerificacionGaleria(unittest.TestCase):
    """Corrida real con tres muestras, una con páginas, en la PC sin dueño."""

    def test_tres_muestras_con_paginas(self):
        destino = _QA / "salida" / "galeria" / "verificacion"
        inicio = time.monotonic()
        codigo = main(["--solo", "interaccion", "--solo", "musica",
                       "--solo", "principal_desconectada",
                       "--salida", str(destino)])
        texto = (destino / "indice.md").read_text(encoding="utf-8")
        capturas = [linea for linea in texto.splitlines()
                    if linea.startswith("- ")]
        print(f"GALERIA: {len(capturas)} capturas, "
              f"{time.monotonic() - inicio:.1f} s, {destino}")
        self.assertEqual(codigo, 0)
        self.assertGreaterEqual(len(capturas), 3)

    def test_galeria_completa(self):
        import collections
        import visual_reglas

        inicio = time.monotonic()
        codigo = main([])
        destino = max((_QA / "salida" / "galeria").glob("20*"),
                      key=lambda ruta: ruta.name)
        texto = (destino / "indice.md").read_text(encoding="utf-8")
        lineas = [linea for linea in texto.splitlines()
                  if linea.startswith("- ")]
        fallidas = [linea for linea in lineas if "FALLIDA:" in linea]
        hallazgos, _ = visual_reglas.analizar(visual_reglas.leer_carpeta(destino))
        conteo = collections.Counter(h["regla"] for h in hallazgos)
        errores = [h for h in hallazgos if h["gravedad"] == "error"]
        print("COMPLETA " + json.dumps({
            "carpeta": destino.name, "capturas": len(lineas),
            "fallidas": len(fallidas), "segundos": round(time.monotonic() - inicio, 1),
            "motivos": [linea.split("FALLIDA: ", 1)[-1] for linea in fallidas],
            "hallazgos": dict(sorted(conteo.items())),
            "errores": len(errores),
            "primeros_errores": [visual_reglas.formatear_hallazgo(h) for h in errores[:10]],
        }, ensure_ascii=False))
        self.assertEqual(codigo, 0)


if __name__ == "__main__":
    sys.exit(main())
