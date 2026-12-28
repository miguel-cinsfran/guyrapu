# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Resumen del estado de OBS para el panel de transmisión, sin wx.

Su única razón para cambiar es cómo se resume el estado de OBS en el panel.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from guyrapu.core.idioma import _
from guyrapu.obs.obs_estado import _duracion

SIMBOLO_TRANSMITIENDO = "transmitiendo"
SIMBOLO_SIN_TRANSMITIR = "sin_transmitir"
SIMBOLO_AVISO = "aviso"
SIMBOLO_SIN_CONEXION = "sin_conexion"


@dataclass(frozen=True, slots=True)
class EstadoPanel:
    titular: str
    tono: str
    lineas: tuple
    destino: str = field(default="", compare=False, repr=False)


def _titular(destino, transmision, problemas) -> tuple:
    if bool(transmision.get("outputActive", False)):
        duracion = _duracion(int(transmision.get("outputDuration", 0) or 0))
        if not destino:
            return _("Transmisión activa desde hace {duracion}").format(
                duracion=duracion), "activo"
        return (_("Transmisión a {destino} activa desde hace {duracion}").format(
            destino=destino, duracion=duracion), "activo")
    if not destino:
        return _("Elige a dónde transmitir"), "listo"
    if problemas:
        return (_("Revisa antes de transmitir: {primer_problema}").format(
            primer_problema=problemas[0]), "aviso")
    return _("Preparado para transmitir a {destino}").format(destino=destino), "listo"


def _lineas(escena, microfono, silenciado, grabacion) -> tuple:
    lineas = []
    if escena:
        lineas.append(_("Escena actual: {escena}").format(escena=escena))
    if microfono:
        estado = _("silenciado") if silenciado else _("activado")
        lineas.append(_("Micrófono {nombre}: {estado}").format(
            nombre=microfono, estado=estado))
    if bool(grabacion.get("outputActive", False)):
        tiempo = str(grabacion.get("outputTimecode", "")).split(".", 1)[0]
        if bool(grabacion.get("outputPaused", False)):
            lineas.append(_("Grabación: en pausa, {tiempo}").format(tiempo=tiempo))
        else:
            lineas.append(_("Grabación: en curso, {tiempo}").format(tiempo=tiempo))
    else:
        lineas.append(_("Grabación: detenida"))
    return tuple(lineas)


def resumir(destino, transmision, grabacion, escena, microfono, silenciado,
            problemas) -> EstadoPanel:
    """Resume en un titular, un tono y las líneas que lo acompañan."""
    transmision = transmision or {}
    grabacion = grabacion or {}
    problemas = tuple(problemas or ())
    titular, tono = _titular(destino, transmision, problemas)
    return EstadoPanel(
        titular=titular, tono=tono,
        lineas=_lineas(escena, microfono, silenciado, grabacion),
        destino=destino)


def _detalle(estado) -> str:
    if estado is None:
        return ""
    return ". ".join(linea for linea in estado.lineas if linea)


def franja(estado, transmision, conectado) -> tuple:
    """Devuelve el símbolo, el titular y el detalle de la franja superior."""
    if not conectado:
        return (SIMBOLO_SIN_CONEXION, _("Sin conexión con OBS"), "")
    transmision = transmision or {}
    activa = bool(transmision.get("outputActive", False))
    if estado is not None and estado.tono == "aviso" and not activa:
        return SIMBOLO_AVISO, estado.titular, _detalle(estado)
    if activa or (estado is not None and estado.tono == "activo"):
        titular = estado.titular if estado is not None else _(
            "Sin conexión con OBS")
        return SIMBOLO_TRANSMITIENDO, titular, _detalle(estado)
    return SIMBOLO_SIN_TRANSMITIR, _("Sin transmitir"), _detalle(estado)


def titular_con_duracion(estado, transmision, segundos):
    """Rearma el titular de la transmisión con la duración transcurrida."""
    if estado is None:
        return None
    datos = dict(transmision or {})
    datos["outputActive"] = True
    datos["outputDuration"] = int(segundos)
    titular, tono = _titular(estado.destino, datos, ())
    return replace(estado, titular=titular, tono=tono)
