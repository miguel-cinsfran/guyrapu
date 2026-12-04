# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué entra en un informe de problema y cómo se tapa.

Una sola razón para cambiar: qué datos lleva el informe, qué tramo del
registro entra y cómo se oculta lo que identifica al usuario o al público.
Las funciones puras reciben el texto de los archivos, el momento y las rutas
a tapar; `leer` es la única que abre los archivos de `paths`. Sin wx.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from pathlib import Path

from guyrapu.core import paths, secretos
from guyrapu.core.idioma import N_

TOPE_BYTES = 40 * 1024
MINUTOS_FABRICA = 5
DESPUES = timedelta(minutes=1)

_NIVELES = frozenset(("WARNING", "ERROR", "CRITICAL"))

# Etiquetas de E4 menos ANUNCIO y MENU. La forma cruda de RELEVO_FFMPEG se
# descarta aparte, con _RE_FFMPEG_CRUDO.
ETIQUETAS = (
    "ALERTA_EVENTO", "ALERTA", "META_CUMPLIDA", "META", "COMANDO",
    "PEDIDO_MUSICA", "VIDEO_COLA", "VIDEO_MOSTRADA", "VIDEO_FALLO",
    "VIDEO_DESCARTADA", "VIDEO_ESTADO", "HILOS", "HILO", "INCIDENCIA",
    "ENTORNO", "INTERFAZ", "CIERRE", "SONIDO", "TECLA", "ATAJO",
    "DIRECTO minuto", "TIKTOK_EVENTO", "YOUTUBE_EVENTO",
    "TIKTOK_FLUJO_SONDA", "TIKTOK_FLUJO", "PLAYER_NUEVO",
    "VLC_PRECALENTAMIENTO", "VLC_ESTADO", "TRANSPORTE", "SALTO_SIN_BARRA",
    "SALTO_RECHAZADO", "SALTO_RELEVO", "SALTO", "BUSQUEDA_",
    "INICIO_MUESTRA", "VENTANA_HLS", "RELEVO_FFMPEG", "CARGA",
    "VOD_APERTURA_FALLIDA", "DIRECTO_INTERRUMPIDO", "VOD_RELEVO",
    "REPRODUCCION_ERROR", "REPRODUCCIÓN",
)

_RE_LINEA = re.compile(
    r"^(?P<fecha>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"
    r"(?P<msec>\.\d{3})?\s+(?P<nivel>[A-Z]+)\s+(?P<resto>.*)$")
_RE_DETALLADA = re.compile(r"^.*? (?P<nombre>[\w.]+): (?P<mensaje>.*)$")
_RE_FFMPEG_CRUDO = re.compile(r"^RELEVO_FFMPEG pid=\d+:")
_RE_MARCA = re.compile(r"marca=(\S+)")
_RE_URL = re.compile(r"\b([A-Za-z][A-Za-z0-9+.-]*://)([^/\s\"']+)[^\s\"']*")
_RE_VIDEO = re.compile(r"\bvideo=[A-Za-z0-9_-]+")
_RE_CLAVE_REUTILIZABLE = re.compile(r"(clave reutilizable\s+)\S+")
_RE_DIRECTOS_ACTIVOS = re.compile(r"(directos activos\s+).*$")
_RE_EMISION = re.compile(r"(emisi[oó]n\s+)\S+")
_RE_FIN_PENDIENTE = re.compile(r"(fin pendiente:\s*)\S+")
_RE_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_RE_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_RE_CIERRE = re.compile(r"^=== CIERRE")


def _parsear(linea):
    """Los datos de una línea de registro, o None si es una continuación."""
    encontrada = _RE_LINEA.match(linea)
    if encontrada is None:
        return None
    momento = datetime.strptime(
        encontrada.group("fecha"), "%Y-%m-%d %H:%M:%S")
    resto = encontrada.group("resto")
    if encontrada.group("msec"):
        momento = momento.replace(
            microsecond=int(encontrada.group("msec")[1:]) * 1000)
        detalle = _RE_DETALLADA.match(resto)
        if detalle is None:
            return None
        nombre = detalle.group("nombre")
        mensaje = detalle.group("mensaje")
    else:
        if " — " not in resto:
            return None
        nombre, mensaje = resto.split(" — ", 1)
    return {"momento": momento, "nivel": encontrada.group("nivel").upper(),
            "nombre": nombre, "mensaje": mensaje}


def _bloques(texto):
    """Cada línea de registro con sus líneas de continuación."""
    bloques = []
    actual = None
    for linea in texto.splitlines():
        datos = _parsear(linea)
        if datos is not None:
            if actual is not None:
                bloques.append(actual)
            actual = {**datos, "fisicas": [linea], "indice": len(bloques)}
        elif actual is not None:
            actual["fisicas"].append(linea)
    if actual is not None:
        bloques.append(actual)
    return bloques


def _entro(bloque):
    mensaje = bloque["mensaje"]
    if mensaje.startswith(("ANUNCIO", "MENU")):
        return False
    if _RE_FFMPEG_CRUDO.match(mensaje):
        return False
    if "aviso_importante" in bloque["nombre"]:
        return False
    if bloque["nivel"] in _NIVELES:
        return True
    return any(mensaje.startswith(etiqueta) for etiqueta in ETIQUETAS)


def _costo(bloque):
    return sum(len(linea.encode("utf-8")) + 1 for linea in bloque["fisicas"])


def _tramo(texto, momento, minutos):
    """Las líneas que entran, las más cercanas, y cuántas quedaron afuera."""
    desde = momento - timedelta(minutes=minutos)
    hasta = momento + DESPUES
    candidatos = [
        bloque for bloque in _bloques(texto)
        if _entro(bloque) and desde <= bloque["momento"] <= hasta]
    elegidos = []
    usados = 0
    for bloque in sorted(
            candidatos,
            key=lambda b: abs((b["momento"] - momento).total_seconds())):
        gasto = _costo(bloque)
        if usados + gasto > TOPE_BYTES:
            continue
        elegidos.append(bloque)
        usados += gasto
    elegidos.sort(key=lambda b: b["indice"])
    lineas = [linea for bloque in elegidos for linea in bloque["fisicas"]]
    afuera = sum(len(b["fisicas"]) for b in candidatos) - len(lineas)
    return lineas, afuera


def _ultima_marca(texto):
    marca = None
    for bloque in _bloques(texto):
        if not bloque["mensaje"].startswith("INCIDENCIA"):
            continue
        encontrada = _RE_MARCA.search(bloque["mensaje"])
        if encontrada is None:
            continue
        try:
            valor = datetime.fromisoformat(encontrada.group(1))
        except ValueError:
            continue
        if valor.tzinfo is not None:
            valor = valor.astimezone().replace(tzinfo=None)
        marca = valor
    return marca


def _momento(texto, alrededor):
    if alrededor == "last_mark":
        marca = _ultima_marca(texto)
        if marca is not None:
            return marca, True
    return datetime.now(), False


def _sesion_fallos(texto):
    indice = texto.rfind("=== INICIO")
    return "" if indice < 0 else texto[indice:]


def _entorno(sesion):
    bloque = []
    dentro = False
    for linea in sesion.splitlines():
        if linea.startswith("ENTORNO inicio"):
            dentro = True
        if dentro:
            bloque.append(linea)
            if linea.startswith("ENTORNO fin"):
                break
    return "\n".join(bloque)


def _fallos(sesion):
    lineas = sesion.splitlines()
    inicio = 1 if lineas else 0
    for posicion, linea in enumerate(lineas):
        if linea.startswith("ENTORNO fin"):
            inicio = posicion + 1
            break
    else:
        # Después de la cabecera van la explicación y, si no hay entorno,
        # el vuelco del fallo.
        inicio = min(2, len(lineas))
        while inicio < len(lineas) and not lineas[inicio].strip():
            inicio += 1
    resto = [linea for linea in lineas[inicio:]
             if not _RE_CIERRE.match(linea)]
    return "\n".join(resto).strip()


def _variantes(ruta):
    if not ruta:
        return ()
    base = str(ruta).rstrip("\\/")
    if not base:
        return ()
    return (base, base.replace("\\", "/"), base.replace("/", "\\"))


def _reemplazar(texto, aguja, reemplazo):
    return re.sub(re.escape(aguja), reemplazo, texto, flags=re.IGNORECASE)


def tapar(texto, perfiles, instalacion):
    """Oculta secretos, rutas, URL, identificadores, correos e IPv4."""
    if not texto:
        return texto
    texto = secretos.tachar(texto)
    # Lo más largo primero: la instalación suele estar dentro del perfil y,
    # si se tapa el perfil antes, la ruta de instalación deja de coincidir.
    rutas = [(variante, "%USERPROFILE%")
             for perfil in perfiles for variante in _variantes(perfil)]
    rutas += [(variante, "<Guyrapu>") for variante in _variantes(instalacion)]
    for variante, reemplazo in sorted(
            rutas, key=lambda par: len(par[0]), reverse=True):
        texto = _reemplazar(texto, variante, reemplazo)
    texto = _RE_URL.sub(lambda m: f"{m.group(1)}{m.group(2)}/…", texto)
    texto = _RE_VIDEO.sub("video=[id]", texto)
    texto = _RE_CLAVE_REUTILIZABLE.sub(r"\1[id]", texto)
    texto = _RE_DIRECTOS_ACTIVOS.sub(r"\1[id]", texto)
    texto = _RE_EMISION.sub(r"\1[id]", texto)
    texto = _RE_FIN_PENDIENTE.sub(r"\1[id]", texto)
    texto = _RE_CORREO.sub("[correo]", texto)
    return _RE_IP.sub("[ip]", texto)


def _perfiles():
    candidatos = (os.environ.get("USERPROFILE"), str(Path.home()))
    perfiles = []
    for candidato in candidatos:
        if candidato and candidato not in perfiles:
            perfiles.append(candidato)
    return perfiles


def componer_informe(texto_registro, texto_fallos, *, momento, es_marca,
                     minutos, version, idioma, perfiles, instalacion):
    lineas, afuera = _tramo(texto_registro, momento, minutos)
    sesion = _sesion_fallos(texto_fallos)
    entorno = _entorno(sesion)
    fallos = _fallos(sesion)
    etiqueta = "last incident mark" if es_marca else "now"
    partes = [
        N_("Guyrapu report"),
        N_("Version: {version}").format(version=version),
        N_("Interface language: {idioma}").format(idioma=idioma),
        N_("Moment: {momento} ({etiqueta})").format(
            momento=momento.isoformat(timespec="milliseconds"),
            etiqueta=etiqueta),
        "Environment:",
        entorno or "not available",
        N_("Log ({lineas} lines, {afuera} left out):").format(
            lineas=len(lineas), afuera=afuera),
        "\n".join(lineas),
        N_("Crashes this session:"),
        fallos or "none",
        N_("Repository: miguel-cinsfran/guyrapu"),
        N_("Label: desde-guyrapu"),
    ]
    return tapar("\n".join(partes), perfiles, instalacion)


def _leer(ruta):
    try:
        return Path(ruta).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _texto_registro():
    detallado = paths.log_detallado()
    if Path(detallado).exists():
        respaldo = Path(str(detallado) + ".1")
        partes = []
        if respaldo.exists():
            partes.append(_leer(respaldo))
        partes.append(_leer(detallado))
        return "\n".join(partes)
    return _leer(paths.log_principal())


def leer(argumentos, contexto):
    """El informe listo, con los archivos de la sesión que están abiertos."""
    texto_registro = _texto_registro()
    texto_fallos = _leer(paths.log_fallos())
    momento, es_marca = _momento(
        texto_registro, argumentos.get("around", "last_mark"))
    return componer_informe(
        texto_registro, texto_fallos, momento=momento, es_marca=es_marca,
        minutos=argumentos.get("minutes", MINUTOS_FABRICA),
        version=contexto["version"], idioma=contexto["idioma"],
        perfiles=_perfiles(), instalacion=paths.carpeta_instalacion())
