# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cambia solo la entrada de Guyrapu en los archivos JSON de configuración.

opencode, Claude Desktop y Cursor leen su configuración de un archivo que
pertenece a la persona. Se conserva el resto tal cual, con una copia previa
al lado, y si algo falla el archivo queda como estaba.
"""

from __future__ import annotations

import codecs
import json
import os

from guyrapu.core import archivos
from guyrapu.core import rutas_clientes_ia
from guyrapu.mcp import clientes

_CLAVES = {
    "opencode": ("mcp", "guyrapu"),
    "claude_desktop": ("mcpServers", "guyrapu"),
    "cursor": ("mcpServers", "guyrapu"),
}


def _candidatos(identificador):
    if identificador == "opencode":
        rutas = rutas_clientes_ia.opencode_archivos()
        return list(rutas), rutas[1]
    if identificador == "claude_desktop":
        carpetas = rutas_clientes_ia.claude_desktop_carpetas()
        if len(carpetas) > 1:
            rutas = tuple(carpeta / "claude_desktop_config.json"
                          for carpeta in carpetas[1:])
        else:
            rutas = (rutas_clientes_ia.claude_desktop_archivo(),)
        return list(rutas), rutas[0]
    ruta = rutas_clientes_ia.cursor_archivo()
    return [ruta], ruta


def _leer(ruta):
    try:
        if not ruta.exists():
            return "falta", None, None, None, False
        original = ruta.read_bytes()
    except OSError:
        return "error", None, None, None, False
    bom = original.startswith(codecs.BOM_UTF8)
    try:
        texto = original.decode("utf-8-sig" if bom else "utf-8")
    except UnicodeDecodeError:
        return "error", original, None, None, bom
    try:
        datos = json.loads(texto)
    except Exception:
        return "invalido", original, texto, None, bom
    if not isinstance(datos, dict):
        return "invalido", original, texto, None, bom
    return "ok", original, texto, datos, bom


def _entrada(identificador, datos):
    padre_clave = _CLAVES[identificador][0]
    if padre_clave not in datos:
        return "sin", None
    padre = datos[padre_clave]
    if not isinstance(padre, dict):
        return "estructura", None
    if "guyrapu" not in padre:
        return "sin", None
    return "ok", padre["guyrapu"]


def _elegir(identificador):
    candidatos, por_defecto = _candidatos(identificador)
    leidos = [(ruta, _leer(ruta)) for ruta in candidatos]
    for ruta, leido in leidos:
        if leido[0] == "ok" and _entrada(identificador, leido[3])[0] == "ok":
            return ruta, leido
    for ruta, leido in leidos:
        if leido[0] == "ok":
            return ruta, leido
    for ruta, leido in leidos:
        if leido[0] != "falta":
            return ruta, leido
    for ruta, leido in leidos:
        try:
            if ruta == por_defecto and ruta.parent.is_dir():
                return ruta, leido
        except OSError:
            continue
    for ruta, leido in leidos:
        try:
            if ruta.parent.is_dir():
                return ruta, leido
        except OSError:
            continue
    for ruta, leido in leidos:
        if ruta == por_defecto:
            return ruta, leido
    return candidatos[0], leidos[0]


def _esperada(identificador, comando):
    datos = json.loads(clientes.configuracion(identificador, comando))
    padre, clave = _CLAVES[identificador]
    return datos[padre][clave]


def _misma_orden(entrada, esperada):
    if not isinstance(entrada, dict):
        return False
    if "args" in esperada:
        return (entrada.get("command") == esperada.get("command")
                and entrada.get("args") == esperada.get("args"))
    return entrada.get("command") == esperada.get("command")


def _sangria(texto):
    if not texto:
        return 2
    for linea in texto.splitlines()[1:]:
        limpia = linea.lstrip(" \t")
        if limpia and len(limpia) != len(linea):
            return linea[:len(linea) - len(limpia)]
    return None


def _serializar(datos, sangria):
    return json.dumps(datos, ensure_ascii=False, indent=sangria)


def _texto_nuevo(datos, texto, bom, sangria):
    cuerpo = _serializar(datos, sangria)
    if texto is None or texto.endswith(("\n", "\r")):
        cuerpo += "\n"
    if bom:
        cuerpo = "\ufeff" + cuerpo
    return cuerpo


def _restaurar(destino, original):
    try:
        if original is None:
            if destino.exists():
                destino.unlink()
            return
        temporal = destino.with_name(destino.name + ".restaurar.tmp")
        with open(temporal, "wb") as salida:
            salida.write(original)
            salida.flush()
            os.fsync(salida.fileno())
        os.replace(temporal, destino)
    except OSError:
        return


def _verificar(destino, esperado, bom):
    escrito = destino.read_bytes()
    if bom != escrito.startswith(codecs.BOM_UTF8):
        return False
    if bom and esperado.startswith("\ufeff"):
        esperado = esperado[1:]
    texto = escrito.decode("utf-8-sig" if bom else "utf-8")
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    return texto == esperado.replace("\r\n", "\n").replace("\r", "\n")


def _fin_de_linea(original):
    if original is None:
        return None
    if b"\r\n" in original:
        return "\r\n"
    if b"\n" in original:
        return "\n"
    if b"\r" in original:
        return "\r"
    return None


def _guardar(ruta, original, texto, datos, bom, exito):
    destino = ruta.resolve()
    sangria = _sangria(texto)
    nuevo = _texto_nuevo(datos, texto, bom, sangria)
    fin_de_linea = _fin_de_linea(original)
    if original is None:
        if destino.exists():
            return clientes.ERROR
    else:
        try:
            if destino.read_bytes() != original:
                return clientes.ERROR
        except OSError:
            return clientes.ERROR
    respaldo = destino.with_name(destino.name + ".guyrapu.bak")
    intento = False
    try:
        if original is not None:
            respaldo.write_bytes(original)
        else:
            destino.parent.mkdir(parents=True, exist_ok=True)
        intento = True
        archivos.escribir_texto_atomico(
            destino, nuevo, fin_de_linea=fin_de_linea)
        if not _verificar(destino, nuevo, bom):
            raise ValueError("no coincidió lo escrito")
    except Exception:
        if intento:
            _restaurar(destino, original)
        return clientes.ERROR
    return exito


def estado(identificador, comando):
    if identificador not in _CLAVES:
        return clientes.A_MANO
    try:
        _ruta, leido = _elegir(identificador)
        situacion, _original, _texto, datos, _bom = leido
        if situacion == "falta":
            return clientes.SIN_AGREGAR
        if situacion != "ok":
            return clientes.A_MANO
        tipo, entrada = _entrada(identificador, datos)
        if tipo == "sin":
            return clientes.SIN_AGREGAR
        if tipo != "ok":
            return clientes.A_MANO
        esperada = _esperada(identificador, comando)
        if _misma_orden(entrada, esperada):
            return clientes.CON_ESTA_ORDEN
        return clientes.CON_OTRA_ORDEN
    except Exception:
        return clientes.A_MANO


def agregar(identificador, comando):
    if identificador not in _CLAVES:
        return clientes.A_MANO
    try:
        ruta, leido = _elegir(identificador)
        situacion, original, texto, datos, bom = leido
        if situacion in ("error", "invalido"):
            return clientes.A_MANO
        if situacion == "falta":
            datos, texto, original, bom = {}, None, None, False
        padre_clave = _CLAVES[identificador][0]
        padre = datos.get(padre_clave)
        if padre is None:
            padre = datos[padre_clave] = {}
        elif not isinstance(padre, dict):
            return clientes.A_MANO
        esperada = _esperada(identificador, comando)
        if _misma_orden(padre.get("guyrapu"), esperada):
            return clientes.AGREGADO
        padre["guyrapu"] = esperada
        return _guardar(ruta, original, texto, datos, bom,
                        clientes.AGREGADO)
    except Exception:
        return clientes.ERROR


def quitar(identificador):
    if identificador not in _CLAVES:
        return clientes.A_MANO
    try:
        ruta, leido = _elegir(identificador)
        situacion, original, texto, datos, bom = leido
        if situacion == "falta":
            return clientes.QUITADO
        if situacion != "ok":
            return clientes.A_MANO
        padre_clave = _CLAVES[identificador][0]
        padre = datos.get(padre_clave)
        if padre is None:
            return clientes.QUITADO
        if not isinstance(padre, dict):
            return clientes.A_MANO
        if "guyrapu" not in padre:
            return clientes.QUITADO
        del padre["guyrapu"]
        return _guardar(ruta, original, texto, datos, bom,
                        clientes.QUITADO)
    except Exception:
        return clientes.ERROR
