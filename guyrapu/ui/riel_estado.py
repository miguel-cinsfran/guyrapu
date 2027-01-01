# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Texto y situación del riel, y textos de la barra de estado (sin wx)."""

from __future__ import annotations

from guyrapu.capture import deteccion
from guyrapu.core.idioma import _
from guyrapu.downloads.estados_descarga import DESCARGANDO
from guyrapu.ui.barra_estado import SIN_VOZ
from guyrapu.ui.guy import vida

RAYA = "—"


def estado(conectado, hay_chat, pausada, silenciada, transmitiendo,
           conectando=False):
    """Situación de Guy y texto del primer renglón, por prioridad."""
    if transmitiendo:
        return vida.AL_AIRE, _("En directo")
    if conectando:
        return vida.SIN_CONEXION, _("Conectando")
    if not conectado:
        return vida.SIN_CONEXION, _("Desconectado")
    if pausada:
        return vida.EN_PAUSA, _("Lectura en pausa")
    if silenciada:
        return vida.EN_PAUSA, _("Lectura silenciada")
    if hay_chat:
        return vida.LEYENDO, _("Leyendo el chat")
    return vida.LEYENDO, _("Vídeo conectado")


def nombre_estado(texto):
    """El estado con la primera letra en minúscula, salvo si abre con sigla."""
    if not texto:
        return texto
    primera = texto.split(maxsplit=1)[0]
    if len(primera) > 1 and primera.isupper():
        return texto
    return texto[0].lower() + texto[1:]


def texto_voz(nombre, velocidad):
    """El segundo renglón del riel con la voz y su velocidad."""
    if not nombre or nombre == RAYA:
        return _(SIN_VOZ)
    # Traductores: {nombre} es la voz activa y {velocidad}, su velocidad.
    return _("Voz: {nombre}, velocidad {velocidad}").format(
        nombre=nombre,
        velocidad=RAYA if velocidad is None else velocidad)


def ajustar_texto(texto, medir, ancho):
    """Recorta el texto y agrega puntos suspensivos si no entra."""
    if ancho <= 0:
        return ""
    if medir(texto) <= ancho:
        return texto
    recorte = texto
    while recorte and medir(recorte + "...") > ancho:
        recorte = recorte[:-1]
    return recorte.rstrip() + "..."


def musica_sonando(estado):
    """Si hay una canción sonando y no en pausa ni terminada."""
    if estado is None:
        return False
    return bool(getattr(estado, "actual", None) is not None
                and not getattr(estado, "pausado", False)
                and not getattr(estado, "terminado", False))


def obs_trabajando(transmitiendo, estado_obs):
    """Si OBS transmite o graba según lo último que se supo."""
    if transmitiendo:
        return True
    if estado_obs is None:
        return False
    for campo in ("transmision", "grabacion"):
        datos = getattr(estado_obs, campo, None) or {}
        if isinstance(datos, dict) and datos.get("outputActive"):
            return True
    return False


def descarga_en_curso(items):
    """Si hay una descarga descargando en la cola."""
    return any(getattr(item, "estado", "") == DESCARGANDO
               for item in (items or ()))


def _estado_musica(frame):
    try:
        control = getattr(frame, "_musica", None)
        return control.estado() if control is not None else None
    except Exception:
        return None


def _estado_obs(frame):
    try:
        vigilante = getattr(frame, "_obs_vigilante", None)
        return vigilante.estado() if vigilante is not None else None
    except Exception:
        return None


def _descarga_en_curso():
    try:
        from guyrapu.downloads import descargas
        manejador = getattr(descargas, "_gestor_unico", None)
        return bool(manejador is not None
                    and descarga_en_curso(manejador.lista()))
    except Exception:
        return False


def activos(frame, transmitiendo=False):
    """Los iconos que se mueven sin parar, leído de lo que ya hay en memoria."""
    encontrados = set()
    if musica_sonando(_estado_musica(frame)):
        encontrados.add("music-notes")
    if obs_trabajando(transmitiendo, _estado_obs(frame)):
        encontrados.add("broadcast")
    if _descarga_en_curso():
        encontrados.add("download-simple")
    return encontrados


def transmitiendo(frame):
    """Si la ventana está transmitiendo, según OBS o la supervisión."""
    if getattr(frame, "_obs_transmitiendo", False):
        return True
    if getattr(frame, "_supervisor", None):
        return True
    try:
        vigilante = getattr(frame, "_obs_vigilante", None)
        estado = vigilante.estado() if vigilante is not None else None
        if estado is None:
            return False
        return bool((getattr(estado, "transmision", None) or {}).get(
            "outputActive"))
    except Exception:
        return False


def _hay_chat(frame):
    sesion = getattr(frame, "sesion", None)
    if sesion is None:
        return False
    return bool(getattr(sesion, "live_chat_id", "")
                or getattr(sesion, "tipo_video", "") == deteccion.LIVE)


def pausada(frame):
    """Si la lectura está en pausa según el hilo de voz."""
    try:
        return bool(frame._worker.esta_pausado())
    except Exception:
        return False


def silenciada(frame):
    """Si la lectura está silenciada según la configuración."""
    return bool((getattr(frame, "_config", None) or {}).get(
        "silenciar_lectura", False))


def situacion(frame):
    """Situación de Guy y texto del riel, leídos de la ventana."""
    return estado(
        bool(getattr(frame, "_conectado", False)),
        _hay_chat(frame), pausada(frame), silenciada(frame),
        transmitiendo(frame),
        bool(getattr(frame, "_conectando", False)))


def textos_barra(frame):
    """Los cuatro textos de la barra de estado de la ventana principal."""
    from guyrapu.ui.barra_estado import textos_barra_estado
    try:
        velocidad = frame._worker.get_rate()
    except Exception:
        velocidad = None
    try:
        volumen = frame._worker.get_volume()
    except Exception:
        volumen = None
    try:
        cola = frame._cola.qsize()
    except Exception:
        cola = None
    try:
        leidos = frame._stats.leidos
    except Exception:
        leidos = None
    return textos_barra_estado(
        conectado=bool(frame._conectado), titulo=frame._titulo_stream,
        silenciada=bool(frame._config.get("silenciar_lectura", False)),
        voz=frame._voz_nombre, velocidad=velocidad, volumen=volumen,
        cola=cola, leidos=leidos,
        superchats=frame._formato_total_sc(),
        mostrar_superchats=bool(frame._config.get(
            "mostrar_total_superchats", True)),
        conectando=bool(getattr(frame, "_conectando", False)))
