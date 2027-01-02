# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Resumen del estado de OBS para el panel de transmisión, sin wx.

Su única razón para cambiar es cómo se resume el estado de OBS en el panel.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from guyrapu.core.idioma import N_, _
from guyrapu.obs.obs_estado import _duracion

SIMBOLO_TRANSMITIENDO = "transmitiendo"
SIMBOLO_SIN_TRANSMITIR = "sin_transmitir"
SIMBOLO_AVISO = "aviso"
SIMBOLO_SIN_CONEXION = "sin_conexion"

CONEXION_CONECTANDO = "conectando"
CONEXION_CONECTADO = "conectado"
CONEXION_SIN_CONEXION = "sin_conexion"

TEXTO_SIN_CONEXION = N_(
    "Sin conexión con OBS. Abre OBS y elige Conectar.")
TEXTO_SIN_CONEXION_FUERA = N_(
    "Sin conexión con OBS. Abre OBS y elige Conectar, en General.")
TEXTO_CONECTANDO = N_(
    "Conectando con OBS. Si estaba cerrado, puede tardar un poco.")
TEXTO_FUENTES_SIN_CONEXION = N_(
    "No hay fuentes. Aparecen al conectar con OBS.")
TEXTO_ESCENAS_SIN_CONEXION = N_("No hay escenas. Abre OBS y elige Conectar.")
TEXTO_GENERAL_SIN_CONEXION = N_(
    "No hay datos de OBS. Abre OBS y elige Conectar.")

# Las listas de la pestaña Escena dicen cómo conectar sin nombrar a General.
LUGAR_ESCENAS = "escenas"
LUGAR_FUENTES = "fuentes"

_TEXTO_FRANJA = {
    CONEXION_CONECTANDO: N_("Conectando con OBS"),
    CONEXION_SIN_CONEXION: N_("Sin conexión con OBS"),
}
_TEXTO_LISTA = {
    CONEXION_CONECTANDO: TEXTO_CONECTANDO,
    CONEXION_SIN_CONEXION: TEXTO_SIN_CONEXION_FUERA,
}
_TEXTO_LISTA_POR_LUGAR = {
    LUGAR_ESCENAS: {CONEXION_SIN_CONEXION: TEXTO_ESCENAS_SIN_CONEXION},
    LUGAR_FUENTES: {CONEXION_SIN_CONEXION: TEXTO_FUENTES_SIN_CONEXION},
}


def normalizar_conexion(conectado) -> str:
    """Devuelve el estado de conexión, también desde un booleano."""
    if isinstance(conectado, str):
        return conectado
    return CONEXION_CONECTADO if conectado else CONEXION_SIN_CONEXION


def texto_lista(conexion, lugar=""):
    """El texto de las listas vacías, o None si hay conexión."""
    estado = normalizar_conexion(conexion)
    clave = _TEXTO_LISTA_POR_LUGAR.get(lugar, {}).get(estado)
    clave = clave or _TEXTO_LISTA.get(estado)
    return _(clave) if clave else None


def texto_aviso(motivo, conectado=False):
    """El motivo que llegó, con el paso para conectar si hace falta.

    Un motivo con segunda frase ya trae su propio paso, en cualquier idioma.
    """
    motivo = str(motivo or "").strip()
    if not motivo or conectado or ". " in motivo:
        return motivo
    if not motivo.endswith("."):
        motivo += "."
    paso = _(TEXTO_SIN_CONEXION).split(". ", 1)[1]
    return f"{motivo} {paso}"


def titular_conexion(conexion) -> str:
    """El titular de la franja para el estado de conexión, o vacío."""
    clave = _TEXTO_FRANJA.get(normalizar_conexion(conexion))
    return _(clave) if clave else ""


@dataclass(frozen=True, slots=True)
class EstadoPanel:
    titular: str
    tono: str
    lineas: tuple
    destino: str = field(default="", compare=False, repr=False)
    microfono: str = field(default="", compare=False, repr=False)
    silenciado: bool = field(default=False, compare=False, repr=False)
    grabacion: str = field(default="", compare=False, repr=False)
    escena: str = field(default="", compare=False, repr=False)
    en_directo: str = field(default="", compare=False, repr=False)


def _titular(destino, transmision, problemas) -> tuple:
    if bool(transmision.get("outputActive", False)):
        duracion = _duracion(int(transmision.get("outputDuration", 0) or 0))
        if not destino:
            return (_("Transmisión activa desde hace {duracion}").format(
                duracion=duracion), _("En directo: {duracion}").format(
                    duracion=duracion), "activo")
        return (_("Transmisión a {destino} activa desde hace {duracion}").format(
            destino=destino, duracion=duracion),
            _("En directo en {destino}: {duracion}").format(
                destino=destino, duracion=duracion), "activo")
    if not destino:
        return _("Elige a dónde transmitir"), "", "listo"
    if problemas:
        return (_("Revisa antes de transmitir: {primer_problema}").format(
            primer_problema=problemas[0]), "", "aviso")
    return (_("Preparado para transmitir a {destino}").format(destino=destino),
            "", "listo")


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


def _grabacion_corta(grabacion) -> str:
    if bool(grabacion.get("outputActive", False)):
        tiempo = str(grabacion.get("outputTimecode", "")).split(".", 1)[0]
        if bool(grabacion.get("outputPaused", False)):
            return _("Grabación en pausa, {tiempo}").format(tiempo=tiempo)
        return _("Grabación en curso, {tiempo}").format(tiempo=tiempo)
    return _("Grabación detenida")


def resumir(destino, transmision, grabacion, escena, microfono, silenciado,
            problemas) -> EstadoPanel:
    """Resume en un titular, un tono y las líneas que lo acompañan."""
    transmision = transmision or {}
    grabacion = grabacion or {}
    problemas = tuple(problemas or ())
    titular, en_directo, tono = _titular(destino, transmision, problemas)
    return EstadoPanel(
        titular=titular, tono=tono,
        lineas=_lineas(escena, microfono, silenciado, grabacion),
        destino=destino,
        microfono=microfono or "",
        silenciado=bool(silenciado),
        grabacion=_grabacion_corta(grabacion),
        escena=escena or "",
        en_directo=en_directo)


def _detalle(estado, sin_sonido=False, rotulo_visible=False) -> str:
    if estado is None:
        return ""
    if not (estado.microfono or estado.grabacion or estado.escena):
        return ". ".join(linea for linea in estado.lineas if linea)
    partes = []
    # Con el rótulo del medidor a la vista, él dice el micrófono.
    if estado.microfono and not rotulo_visible:
        if estado.silenciado:
            partes.append(_("Micrófono silenciado"))
        elif sin_sonido:
            partes.append(_("Micrófono sin sonido"))
        else:
            partes.append(_("Micrófono activado"))
    if estado.grabacion:
        partes.append(estado.grabacion)
    if estado.escena:
        partes.append(_("Escena: {escena}").format(escena=estado.escena))
    return ". ".join(partes)


def franja(estado, transmision, conectado, sin_sonido=False,
           rotulo_visible=False) -> tuple:
    """Devuelve el símbolo, el titular y el detalle de la franja superior."""
    conexion = normalizar_conexion(conectado)
    if conexion != CONEXION_CONECTADO:
        if conexion not in _TEXTO_FRANJA:
            conexion = CONEXION_SIN_CONEXION
        return (SIMBOLO_SIN_CONEXION, titular_conexion(conexion), "")
    transmision = transmision or {}
    activa = bool(transmision.get("outputActive", False))
    if estado is not None and estado.tono == "aviso" and not activa:
        return (SIMBOLO_AVISO, estado.titular,
                _detalle(estado, sin_sonido, rotulo_visible))
    if activa or (estado is not None and estado.tono == "activo"):
        if estado is not None:
            titular = estado.en_directo or estado.titular
        else:
            titular = titular_conexion(CONEXION_SIN_CONEXION)
        return SIMBOLO_TRANSMITIENDO, titular, _detalle(
            estado, sin_sonido, rotulo_visible)
    return (SIMBOLO_SIN_TRANSMITIR, _("Sin transmitir"),
            _detalle(estado, sin_sonido, rotulo_visible))


def titular_con_duracion(estado, transmision, segundos):
    """Rearma el titular de la transmisión con la duración transcurrida."""
    if estado is None:
        return None
    datos = dict(transmision or {})
    datos["outputActive"] = True
    datos["outputDuration"] = int(segundos)
    titular, en_directo, tono = _titular(estado.destino, datos, ())
    return replace(estado, titular=titular, tono=tono, en_directo=en_directo)
