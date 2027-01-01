# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Formateo del panel de información del vídeo (lógica pura, sin wx).

Toma el dict de metadatos que arma `main._metadatos_desde_ytdlp` (lo que trae
yt-dlp en la extracción `process=False`) y lo convierte en el texto, en orden,
que muestra el cuadro de solo lectura. Aislado aquí para poder probarlo sin GUI.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _


# Traductores: aviso del panel de información cuando no hay datos.
_SIN_INFO = N_("Sin información del vídeo.")
# Traductores: aviso del panel de información con un vídeo conectado que no trajo datos.
_SIN_INFO_CONECTADO = N_("No hay información de este vídeo.")
# Traductores: aviso del panel de información sin ningún vídeo conectado.
_SIN_INFO_VACIO = N_(
    "No hay información. Aquí aparecen el canal, las vistas y la descripción "
    "del vídeo. Conecta un vídeo o un directo para verlos.")


def texto_vacio(conectado: bool = False) -> str:
    """Texto del panel de información cuando no hay datos que mostrar."""
    return _(_SIN_INFO_CONECTADO if conectado else _SIN_INFO_VACIO)


def _fmt_num(n) -> str:
    """Miles con punto, al estilo español: 30044 → «30.044». Vacío si no es número."""
    try:
        return f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return ""


def _fmt_fecha(yyyymmdd) -> str:
    """«20240131» → «31/01/2024». Vacío si no encaja el formato de yt-dlp."""
    s = str(yyyymmdd or "").strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[6:8]}/{s[4:6]}/{s[0:4]}"
    return ""


def _fmt_duracion(seg) -> str:
    """Segundos → «H:MM:SS» (o «M:SS» si dura menos de una hora). Vacío si <=0."""
    try:
        s = int(seg)
    except (TypeError, ValueError):
        return ""
    if s <= 0:
        return ""
    h, m, sec = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


TITULO = "titulo"
ETIQUETA = "etiqueta"
VALOR = "valor"
DESCRIPCION = "descripcion"
CUERPO = "cuerpo"
TEXTO = "texto"

_MARCA = "\x00"


def _linea(plantilla, clave, valor):
    """La línea de la plantilla partida en etiqueta y valor. Así la etiqueta
    sale de la misma traducción que el texto, sin una lista aparte."""
    antes, despues = plantilla.format(**{clave: _MARCA}).split(_MARCA)
    return [(ETIQUETA, antes), (VALOR, valor), (ETIQUETA, despues)]


def _lineas_de_datos(meta):
    """Las líneas de título, canal, cifras, fecha y duración, cada una en tramos."""
    en_vivo = bool(meta.get("en_vivo"))
    lineas = []
    titulo = (meta.get("titulo") or "").strip()
    if titulo:
        lineas.append([(TITULO, titulo)])
    canal = (meta.get("canal") or "").strip()
    if canal:
        # Traductores: línea del panel de información. {canal} es el nombre del canal.
        lineas.append(_linea(_("Canal: {canal}"), "canal", canal))

    vistas = _fmt_num(meta.get("vistas"))
    if vistas:
        # Traductores: línea del panel de información de un directo. {vistas} es cuántas personas miran.
        # Traductores: línea del panel de información de un vídeo. {vistas} es cuántas vistas tiene.
        plantilla = _("Espectadores: {vistas}") if en_vivo else _("Vistas: {vistas}")
        lineas.append(_linea(plantilla, "vistas", vistas))
    me_gusta = _fmt_num(meta.get("me_gusta"))
    if me_gusta:
        # Traductores: línea del panel de información. {cuantos} es cuántos me gusta tiene.
        lineas.append(_linea(_("Me gusta: {cuantos}"), "cuantos", me_gusta))
    comentarios = _fmt_num(meta.get("comentarios"))
    if comentarios:
        # Traductores: línea del panel de información. {cuantos} es cuántos comentarios tiene.
        lineas.append(_linea(_("Comentarios: {cuantos}"), "cuantos", comentarios))

    fecha = _fmt_fecha(meta.get("fecha"))
    if fecha:
        # Traductores: línea del panel de información. {fecha} es la fecha de publicación.
        lineas.append(_linea(_("Publicado: {fecha}"), "fecha", fecha))
    # En un directo la «duración» no tiene sentido (crece en vivo): se omite.
    if not en_vivo:
        dur = _fmt_duracion(meta.get("duracion"))
        if dur:
            # Traductores: línea del panel de información. {duracion} es cuánto dura.
            lineas.append(_linea(_("Duración: {duracion}"), "duracion", dur))
    return lineas


def tramos(meta: dict, conectado: bool = False) -> list[tuple[str, str]]:
    """El texto de `formatear` partido en tramos (clase, texto), para pintarlo.

    Unidos dan exactamente lo que devuelve `formatear`. La clase dice qué es
    cada tramo: título, etiqueta, valor, encabezado o cuerpo de la descripción,
    o texto sin clase (saltos y avisos).
    """
    if not meta:
        return [(TEXTO, texto_vacio(conectado))]

    cabecera = []
    for indice, linea in enumerate(_lineas_de_datos(meta)):
        if indice:
            cabecera.append((TEXTO, "\n"))
        cabecera.extend(linea)
    if not cabecera:
        cabecera = [(TEXTO, _(_SIN_INFO))]

    desc = (meta.get("descripcion") or "").strip()
    if not desc:
        return [t for t in cabecera if t[1]]
    return [t for t in cabecera if t[1]] + [
        (TEXTO, "\n\n"), (DESCRIPCION, _("Descripción:")),
        (TEXTO, "\n"), (CUERPO, desc)]


def formatear(meta: dict, conectado: bool = False) -> str:
    """Texto del panel de información, en orden: título, canal, vistas (o
    espectadores si es directo), me gusta, comentarios, fecha, duración y
    descripción. Omite lo que no venga. Devuelve un aviso si no hay nada."""
    return "".join(texto for _clase, texto in tramos(meta, conectado))
