# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se muestra en la escena según la ventana en primer plano.

Puro, sin ctypes ni OBS: decide entre capturar una ventana, mostrar la
pantalla entera o dejar lo anterior, a partir del dato que arma
`guyrapu.core.ventana_al_frente`.
"""

from __future__ import annotations

CLASES_DE_PASO = frozenset((
    "shell_traywnd", "shell_secondarytraywnd", "notifyiconoverflowwindow",
    "multitaskingviewframe", "taskswitcherwnd",
    "xamlexplorerhostislandwindow", "foregroundstaging", "#32768",
))
PROGRAMAS_DE_PASO = frozenset((
    "obs64.exe", "nvda.exe", "nvda_slave.exe", "shellexperiencehost.exe",
    "searchhost.exe", "startmenuexperiencehost.exe", "lockapp.exe",
))
CLASES_DE_ESCRITORIO = frozenset(("progman", "workerw"))
ANCHO_MINIMO = 300
ALTO_MINIMO = 200


def lugar_heredado(transformacion) -> dict:
    """El lugar de la captura que sale, para la captura que entra.

    Sin cuadro delimitador, el tamaño que la fuente ocupaba en el vídeo
    pasa a ser el cuadro, para que la otra no se deforme. No se copia el
    recorte: lo decide el seguidor según la ventana que haya que mostrar.
    """
    origen = transformacion or {}
    if origen.get("boundsType") in (None, "", "OBS_BOUNDS_NONE"):
        ancho = origen.get("width")
        alto = origen.get("height")
        if not ancho or not alto:
            return {}
        cuadro = {
            "boundsType": "OBS_BOUNDS_SCALE_INNER",
            "boundsWidth": ancho,
            "boundsHeight": alto,
            "boundsAlignment": 0,
        }
    else:
        cuadro = {
            "boundsType": origen.get("boundsType"),
            "boundsWidth": origen.get("boundsWidth"),
            "boundsHeight": origen.get("boundsHeight"),
            "boundsAlignment": origen.get("boundsAlignment", 0),
        }
    return {
        "positionX": origen.get("positionX"),
        "positionY": origen.get("positionY"),
        "alignment": origen.get("alignment"),
        "rotation": origen.get("rotation"),
        **cuadro,
    }


def elegir(ventana, mostrada_viva, pid_propio):
    """Elige qué mostrar: ("ventana", cadena), ("pantalla", recorte) o None.

    None significa dejar lo que ya está. `mostrada_viva` dice si la ventana
    que hoy se captura sigue viva, para volver a la pantalla si se cerró o
    se minimizó mientras el primer plano es una ventana de paso.
    """
    if ventana is None:
        return None
    if _minusculas(ventana.clase) in CLASES_DE_ESCRITORIO:
        return ("pantalla", _recorte_sin_barra(ventana))
    if _es_de_paso(ventana, pid_propio):
        if mostrada_viva:
            return None
        return ("pantalla", _recorte_sin_barra(ventana))
    if _es_pantalla_completa(ventana.rectangulo, ventana.monitor):
        return ("pantalla", (0, 0, 0, 0))
    return ("ventana", cadena_de_obs(ventana))


def cadena_de_obs(ventana) -> str:
    """El valor que OBS guarda para una ventana: título:clase:programa."""
    return ":".join(_escapar(parte) for parte in (
        ventana.titulo, ventana.clase, ventana.programa))


def _escapar(texto) -> str:
    partes = []
    for caracter in texto or "":
        if caracter == "#":
            partes.append("#22")
        elif caracter == ":":
            partes.append("#3A")
        else:
            partes.append(caracter)
    return "".join(partes)


def _es_de_paso(ventana, pid_propio) -> bool:
    if ventana.pid == pid_propio:
        return True
    if _minusculas(ventana.clase) in CLASES_DE_PASO:
        return True
    if _minusculas(ventana.programa) in PROGRAMAS_DE_PASO:
        return True
    izquierda, arriba, derecha, abajo = ventana.rectangulo
    return (derecha - izquierda < ANCHO_MINIMO
            or abajo - arriba < ALTO_MINIMO)


def _es_pantalla_completa(rectangulo, monitor) -> bool:
    izquierda, arriba, derecha, abajo = rectangulo
    monitor_izq, monitor_arr, monitor_der, monitor_aba = monitor
    return (izquierda <= monitor_izq and arriba <= monitor_arr
            and derecha >= monitor_der and abajo >= monitor_aba)


def _recorte_sin_barra(ventana):
    monitor_izq, monitor_arr, monitor_der, monitor_aba = ventana.monitor
    area_izq, area_arr, area_der, area_aba = ventana.area_trabajo
    return (max(0, area_izq - monitor_izq), max(0, area_arr - monitor_arr),
            max(0, monitor_der - area_der), max(0, monitor_aba - area_aba))


def _minusculas(texto) -> str:
    return (texto or "").lower()
