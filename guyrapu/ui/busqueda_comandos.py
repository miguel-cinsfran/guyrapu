# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""De dónde salen los resultados de la búsqueda general y cómo se ejecutan.

Los comandos se leen de la barra de menús de la ventana en el momento, sin
una lista aparte. Se ejecutan con un `WM_COMMAND` a la ventana, igual que
Windows al elegirlos en el menú. Las opciones salen de Preferencias y abren
su cuadro con el foco puesto en la opción.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import busqueda_general as core
from guyrapu.core import config as cfg
from guyrapu.core import diagnostico
from guyrapu.core import paths
from guyrapu.core.idioma import N_, _
from guyrapu.ui import preferencias_ir_a

logger = diagnostico.obtener_logger(__name__)

WM_COMMAND = 0x0111

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.PostMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.PostMessageW.restype = wintypes.BOOL

# Traductores: estado de una casilla de menú encendida.
ESTADO_ACTIVADO = N_("Activado")
# Traductores: estado de una casilla de menú apagada.
ESTADO_DESACTIVADO = N_("Desactivado")
# Traductores: estado del elemento elegido de un grupo de opciones.
ESTADO_ELEGIDO = N_("Elegido")
# Traductores: lugar de las opciones de Preferencias en la búsqueda.
PREFERENCIAS = N_("Preferencias")

# Traductores: menú y comando que se ofrecen al empezar, sin nada usado.
INICIALES = (
    (N_("&Archivo"), N_("&Conectar")),
    (N_("&Transmisión"), N_("Transm&itir en directo…")),
    (N_("Vo&z"), N_("&Administrar voces…")),
    (N_("&Música"), N_("&Elegir música…")),
    (N_("&Herramientas"), N_("&Preferencias…")),
)


def _sin_puntos(texto: str) -> str:
    texto = texto.strip()
    for puntos in ("…", "..."):
        if texto.endswith(puntos):
            return texto[:-len(puntos)].rstrip()
    return texto


def _nombre_etiqueta(etiqueta: str) -> str:
    return _sin_puntos(wx.Control.RemoveMnemonics(str(etiqueta or "")))


def _partes_item(item):
    etiqueta, _tab, atajo = item.GetItemLabel().partition("\t")
    return _nombre_etiqueta(etiqueta), atajo.strip()


def _clave_comando(lugar: str, nombre: str) -> str:
    return ", ".join((lugar, nombre))


def _items_de(menu, camino):
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        if item.IsSubMenu():
            submenu = item.GetSubMenu()
            if submenu is not None:
                titulo = _nombre_etiqueta(item.GetItemLabel())
                yield from _items_de(submenu, camino + [titulo])
            continue
        yield item, camino


def _items_con_camino(frame):
    barra = frame.GetMenuBar()
    if barra is None:
        return
    for indice in range(barra.GetMenuCount()):
        menu = barra.GetMenu(indice)
        if menu is None:
            continue
        lugar = _nombre_etiqueta(barra.GetMenuLabel(indice))
        yield from _items_de(menu, [lugar])


def _estado_item(item) -> str:
    if not item.IsCheckable():
        return ""
    if item.IsRadio():
        return _(ESTADO_ELEGIDO) if item.IsChecked() else ""
    return (_(ESTADO_ACTIVADO) if item.IsChecked()
            else _(ESTADO_DESACTIVADO))


def _resultado_item(item, camino) -> core.Resultado:
    nombre, atajo = _partes_item(item)
    lugar = ", ".join(camino)
    return core.Resultado(
        clave=_clave_comando(lugar, nombre),
        nombre=nombre,
        lugar=lugar,
        atajo=atajo,
        estado=_estado_item(item),
        disponible=bool(item.IsEnabled()),
        tipo="comando",
    )


def _avisar_apertura_obs(frame) -> None:
    item = getattr(frame, "mi_obs_micro", None)
    if item is None:
        return
    menu = item.GetMenu()
    evento = wx.MenuEvent(wx.wxEVT_MENU_OPEN, 0, menu)
    frame.ProcessEvent(evento)


def _clave_opcion(entrada) -> str:
    destino = tuple(entrada.destino or ())
    if destino and destino[0] == "categoria":
        return f"categoria/{entrada.nombre}"
    return "/".join(str(parte) for parte in destino)


def _opciones() -> list:
    pref = _(PREFERENCIAS)
    resultados = []
    for entrada in preferencias_ir_a.entradas():
        destino = tuple(entrada.destino or ())
        if destino and destino[0] == "categoria":
            lugar = pref
        else:
            lugar = f"{pref}, {entrada.categoria}"
        resultados.append(core.Resultado(
            clave=_clave_opcion(entrada),
            nombre=entrada.nombre,
            lugar=lugar,
            atajo="",
            estado="",
            disponible=True,
            tipo="opcion",
        ))
    return resultados


def reunir(frame) -> list:
    """Todos los comandos de la barra y las opciones de Preferencias."""
    _avisar_apertura_obs(frame)
    comandos = [_resultado_item(item, camino)
                for item, camino in _items_con_camino(frame)]
    return comandos + _opciones()


def _ruta_config(ruta=None):
    return paths.config_ini() if ruta is None else ruta


def cargar_recientes(ruta=None) -> list:
    """Los últimos elegidos guardados en config.ini, o lista vacía."""
    lector = cfg._mk_parser()
    try:
        lector.read(_ruta_config(ruta), encoding="utf-8")
    except Exception as exc:
        logger.debug("no se pudo leer buscar_recientes: %s", exc)
        return []
    texto = lector.get("ui", "buscar_recientes", fallback="")
    return core.leer_recientes(texto)


def guardar_recientes(recientes, ruta=None) -> bool:
    """Guarda la lista JSON en [ui] buscar_recientes."""
    return cfg.guardar_opcion(
        _ruta_config(ruta), "ui", "buscar_recientes",
        core.escribir_recientes(recientes))


def recordar(resultado, ruta=None) -> list:
    """Suma el resultado a los últimos elegidos, del más nuevo al más viejo."""
    lista = core.agregar_reciente(cargar_recientes(ruta), resultado.clave)
    guardar_recientes(lista, ruta)
    return lista


def quitar(clave, ruta=None) -> list:
    """Quita una clave de los últimos elegidos."""
    if not isinstance(clave, str):
        clave = clave.clave
    lista = core.quitar_reciente(cargar_recientes(ruta), clave)
    guardar_recientes(lista, ruta)
    return lista


def claves_iniciales() -> tuple:
    return tuple(
        _clave_comando(_nombre_etiqueta(_(menu)), _nombre_etiqueta(_(nombre)))
        for menu, nombre in INICIALES)


def inicio(frame, ruta=None) -> list:
    """Los usados hace poco o, sin nada usado, los cinco para empezar."""
    resultados = reunir(frame)
    return core.inicio(
        resultados, cargar_recientes(ruta), claves_iniciales())


def _item_para(frame, clave: str):
    for item, camino in _items_con_camino(frame):
        resultado = _resultado_item(item, camino)
        if resultado.clave == clave:
            return item
    return None


def _entrada_para(clave: str):
    for entrada in preferencias_ir_a.entradas():
        if _clave_opcion(entrada) == clave:
            return entrada
    return None


def ejecutar(frame, resultado, ruta=None) -> bool:
    """Ejecuta el comando u opción elegidos. Un comando apagado no corre."""
    if not resultado.disponible:
        return False
    if resultado.tipo == "opcion":
        entrada = _entrada_para(resultado.clave)
        if entrada is None:
            return False
        recordar(resultado, ruta)
        frame._on_preferencias(None, entrada)
        return True
    item = _item_para(frame, resultado.clave)
    # Pudo apagarse con la búsqueda abierta.
    if item is None or not item.IsEnabled():
        return False
    hwnd = int(frame.GetHandle())
    ident = int(item.GetId()) & 0xFFFF
    if not _USER32.PostMessageW(hwnd, WM_COMMAND, ident, 0):
        return False
    recordar(resultado, ruta)
    return True
