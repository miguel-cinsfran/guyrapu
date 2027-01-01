# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las frases de la pestaña General del panel de OBS, sin wx.

Su única razón para cambiar es cómo se cuenta el perfil y el rendimiento del
equipo a partir de `GetStats`.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core.idioma import _
from guyrapu.music.pregunta_igualar import texto_tamano

_BYTES_POR_MB = 1024 * 1024
_MINIMO_DISCO_MB = 5 * 1024


@dataclass(frozen=True, slots=True)
class FilaGeneral:
    """Un renglón de General: lo que se lee y lo que se dibuja."""

    texto: str
    nombre: str
    valor: str
    atencion: bool = False


def _entero(valor):
    try:
        return int(round(float(valor)))
    except (TypeError, ValueError):
        return None


def _valor_de(linea):
    """Lo que sigue a los dos puntos, sin el punto final de la frase."""
    if ": " not in linea:
        return ""
    return linea.split(": ", 1)[1].strip().rstrip(".")


def lineas(perfil, estadisticas) -> list[FilaGeneral]:
    """Las frases del perfil y del equipo, una por fila y en orden.

    Si falta un dato, su fila no se escribe.
    """
    estadisticas = estadisticas or {}
    resultado = []
    if perfil:
        resultado.append(FilaGeneral(
            _("Conectado con OBS. Perfil: {perfil}.").format(perfil=perfil),
            _("Perfil"), perfil))
    cpu = _entero(estadisticas.get("cpuUsage"))
    if cpu is not None:
        texto = _("Uso de CPU: {porcentaje} %.").format(porcentaje=cpu)
        resultado.append(FilaGeneral(
            texto, _("Uso de CPU"), _valor_de(texto)))
    omitidos = _entero(estadisticas.get("outputSkippedFrames"))
    totales = _entero(estadisticas.get("outputTotalFrames"))
    if omitidos is not None and totales is not None:
        texto = _(
            "Fotogramas omitidos por retraso en la codificación: "
            "{n} de {total}.").format(n=omitidos, total=totales)
        resultado.append(FilaGeneral(
            texto, _("Fotogramas omitidos"), _valor_de(texto)))
    perdidos = _entero(estadisticas.get("renderSkippedFrames"))
    totales_render = _entero(estadisticas.get("renderTotalFrames"))
    if perdidos is not None and totales_render is not None:
        texto = _(
            "Fotogramas perdidos por retraso de procesamiento: "
            "{n} de {total}.").format(n=perdidos, total=totales_render)
        resultado.append(FilaGeneral(
            texto, _("Fotogramas perdidos"), _valor_de(texto)))
    espacio = _entero(estadisticas.get("availableDiskSpace"))
    if espacio is not None:
        aviso = _(", queda poco espacio") if espacio < _MINIMO_DISCO_MB else ""
        # Traductores: {aviso} es el texto de arriba cuando el disco está lleno.
        texto = _("Espacio en disco disponible: {tamano}{aviso}.").format(
            tamano=texto_tamano(espacio * _BYTES_POR_MB), aviso=aviso)
        resultado.append(FilaGeneral(
            texto, _("Espacio en disco"), _valor_de(texto),
            espacio < _MINIMO_DISCO_MB))
    return resultado


def resumen(estado, perfil, estadisticas) -> list[FilaGeneral]:
    """El estado de General completo, sin repetir ningún dato.

    Primero el titular de la transmisión, después sus líneas y al final el
    perfil y el rendimiento del equipo. Las filas que piden atención van
    delante sin cambiar su orden relativo.
    """
    resultado = []
    vistos = set()

    def agregar(fila):
        if fila.texto and fila.texto not in vistos:
            vistos.add(fila.texto)
            resultado.append(fila)

    agregar(FilaGeneral(
        estado.titular, _("Transmisión"),
        estado.en_directo or estado.titular,
        not estado.destino or estado.tono == "aviso"))
    if estado.escena:
        agregar(FilaGeneral(
            _("Escena actual: {escena}").format(escena=estado.escena),
            _("Escena"), estado.escena))
    if estado.microfono:
        palabra = _("silenciado") if estado.silenciado else _("activado")
        agregar(FilaGeneral(
            _("Micrófono {nombre}: {estado}").format(
                nombre=estado.microfono, estado=palabra),
            _("Micrófono"), f"{estado.microfono}: {palabra}"))
    if estado.lineas:
        texto = estado.lineas[-1]
        agregar(FilaGeneral(
            texto, _("Grabación"), _valor_de(texto)))
    for fila in lineas(perfil, estadisticas):
        agregar(fila)
    return ([fila for fila in resultado if fila.atencion]
            + [fila for fila in resultado if not fila.atencion])
