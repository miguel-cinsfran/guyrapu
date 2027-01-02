# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de la ventana Buscar en Guyrapu, armadas como en sus pruebas."""

from __future__ import annotations

from guyrapu.core.busqueda_general import Resultado
from guyrapu.ui import buscar_ventana, busqueda_comandos

MUESTRAS = []


def _registrar(nombre, variante, armar):
    MUESTRAS.append((nombre, "VentanaBuscar", variante, armar))


def _principal(datos):
    import galeria_muestras

    return galeria_muestras._principal(datos)


def _resultado(nombre, lugar, atajo="", estado="", disponible=True,
               tipo="comando"):
    return Resultado(
        clave=f"{lugar}, {nombre}", nombre=nombre, lugar=lugar,
        atajo=atajo, estado=estado, disponible=disponible, tipo=tipo)


def _cuatro():
    return [
        _resultado("Grabar", "OBS", "Alt+Shift+G"),
        _resultado("Grabar clip", "OBS", "Alt+Shift+R"),
        _resultado("Grabar al transmitir", "Preferencias, Transmisión",
                   estado="Desactivado", tipo="opcion"),
        _resultado("Grabar pantalla", "OBS", "Alt+Shift+P",
                   estado="Desactivado", disponible=False),
    ]


def _con_resultados(datos):
    frame = _principal(datos)
    ventana = buscar_ventana.VentanaBuscar(frame)
    ventana._todos = _cuatro()
    ventana.txt_buscar.ChangeValue("grab")
    ventana._filtrar()
    return ventana


def _usado_hace_poco(datos):
    from guyrapu.core import config
    ruta = datos.carpeta / "config.ini"
    ruta.write_text(config._CONFIG_FALLBACK, encoding="utf-8")
    frame = _principal(datos)
    resultados = _cuatro()
    busqueda_comandos.guardar_recientes(
        [resultados[1].clave, resultados[0].clave], ruta)
    ventana = buscar_ventana.VentanaBuscar(frame)
    ventana._todos = resultados
    ventana._filtrar()
    return ventana


def _para_empezar(datos):
    frame = _principal(datos)
    ventana = buscar_ventana.VentanaBuscar(frame)
    ventana._filtrar()
    return ventana


def _sin_resultados(datos):
    frame = _principal(datos)
    ventana = buscar_ventana.VentanaBuscar(frame)
    ventana._todos = _cuatro()
    ventana.txt_buscar.ChangeValue("zzz")
    ventana._filtrar()
    return ventana


def _nombre_largo(datos):
    frame = _principal(datos)
    resultados = [
        _resultado(
            "Configuración general de la aplicación con un nombre "
            "larguísimo que se corta antes del atajo y del estado",
            "Preferencias, General", "Ctrl+Alt+Shift+P",
            estado="Activado", tipo="opcion"),
        _resultado("Grabar", "OBS", "Alt+Shift+G"),
    ]
    ventana = buscar_ventana.VentanaBuscar(frame)
    ventana._todos = resultados
    ventana.txt_buscar.ChangeValue("configuracion")
    ventana._filtrar()
    return ventana


def _no_disponible(datos):
    frame = _principal(datos)
    ventana = buscar_ventana.VentanaBuscar(frame)
    ventana._todos = [r for r in ventana._todos if r.tipo == "comando"]
    ventana.txt_buscar.ChangeValue("conectar")
    ventana._filtrar()
    for indice, resultado in enumerate(ventana._resultados):
        if not resultado.disponible:
            ventana._seleccionar(indice)
            break
    return ventana


_registrar("buscar_con_resultados", "con_resultados", _con_resultados)
_registrar("buscar_usado_hace_poco", "usado_hace_poco", _usado_hace_poco)
_registrar("buscar_para_empezar", "para_empezar", _para_empezar)
_registrar("buscar_sin_resultados", "sin_resultados", _sin_resultados)
_registrar("buscar_nombre_largo", "nombre_largo", _nombre_largo)
_registrar("buscar_no_disponible", "no_disponible", _no_disponible)


def _descargas_con_resultados(datos):
    import galeria_muestras
    from guyrapu.downloads import busqueda_youtube

    dialogo = galeria_muestras._descargas(datos, vacia=True)
    pagina = dialogo.pagina_buscador
    pagina._texto = "cumbia"
    pagina._resultados = [
        busqueda_youtube.Resultado(
            id=f"v{i}", url=f"https://www.youtube.com/watch?v=v{i}",
            titulo=titulo, canal=canal, duracion=duracion, vistas=vistas,
            marca_tiempo=1700000000, descripcion="", tipo="video",
            en_directo=False, programado=False)
        for i, (titulo, canal, duracion, vistas) in enumerate((
            ("Cumbia del río con una letra bastante larga para cortar",
             "Canal uno", 1068, 4353830),
            ("Cumbia villera en vivo", "Canal dos", 3725, 12500),
            ("Cumbia sureña", "Canal tres", 245, 981),
            ("Cumbia mix", "Canal cuatro", None, None)))]
    pagina._poner_filas()
    return dialogo


MUESTRAS.append(("buscar_descargas_con_resultados", "GestorDescargasDialog",
                 "con_resultados", _descargas_con_resultados))
