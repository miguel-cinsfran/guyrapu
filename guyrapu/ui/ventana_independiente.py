# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventanas que viven aparte de la principal, como Música y el Panel de OBS.

Una sola pieza: las muestra sin bloquear, guarda cuál está abierta, la trae
al frente, corre su limpieza una sola vez y las cierra todas al salir.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import icono_app, recordar_lugar

logger = diagnostico.obtener_logger(__name__)

_ABIERTAS: dict[str, "_Registro"] = {}


class _Registro:

    def __init__(self, clave, ventana):
        self.clave = clave
        self.ventana = ventana
        self.principal = None
        self.al_limpiar = None
        self.al_enfocar = None
        self.foco_principal = None
        self.foco_ventana = None
        self.activa = False
        self.trabajo = False
        self.cerrada = False


def registrar(clave, ventana, *, principal=None, al_limpiar=None,
              al_enfocar=None):
    """Anota la ventana abierta en `clave` y lo que corre al cerrarla."""
    registro = _ABIERTAS.get(clave)
    if registro is None or registro.ventana is not ventana:
        registro = _Registro(clave, ventana)
        _ABIERTAS[clave] = registro
    if principal is not None:
        registro.principal = principal
    if al_limpiar is None:
        al_limpiar = getattr(ventana, "_limpiar", None)
    if al_limpiar is not None:
        registro.al_limpiar = al_limpiar
    if al_enfocar is None:
        al_enfocar = getattr(ventana, "enfocar_primer_control", None)
    if al_enfocar is not None:
        registro.al_enfocar = al_enfocar
    return registro


def olvidar(clave, ventana=None):
    """Borra la ventana anotada en `clave`, si es la misma."""
    registro = _ABIERTAS.get(clave)
    if registro is None:
        return
    if ventana is None or registro.ventana is ventana:
        _ABIERTAS.pop(clave, None)
        registro.cerrada = True


def ventana_de(clave):
    """La ventana abierta en `clave`, o None."""
    registro = _ABIERTAS.get(clave)
    if registro is None or registro.cerrada:
        return None
    return registro.ventana


def limpiada(ventana) -> bool:
    """Dice si la ventana ya corrió su limpieza."""
    return bool(getattr(ventana, "_limpieza_hecha", False))


def en_uso(clave) -> bool:
    """Dice si la ventana de `clave` está activa o tiene trabajo en curso."""
    registro = _ABIERTAS.get(clave)
    if registro is None or registro.cerrada:
        return False
    return bool(registro.activa or registro.trabajo)


def anotar_trabajo(ventana, en_curso):
    """Anota en el hilo de la interfaz si la ventana tiene trabajo en curso."""
    registro = _registro_de(ventana)
    if registro is not None:
        registro.trabajo = bool(en_curso)


def mostrar(clave, ventana, *, principal=None, al_limpiar=None,
            al_enfocar=None):
    """Muestra la ventana sin bloquear y la deja anotada como abierta."""
    registro = registrar(clave, ventana, principal=principal,
                         al_limpiar=al_limpiar, al_enfocar=al_enfocar)
    _preparar(registro)
    ventana.Show()
    _enfocar(registro)
    _revisar_activa(registro)
    return registro


def abrir(clave, crear, *args, principal=None, al_traer=None, **kwargs):
    """Abre la ventana o trae al frente la que ya está abierta en `clave`."""
    registro = _ABIERTAS.get(clave)
    if registro is not None and not registro.cerrada:
        if al_traer is not None:
            try:
                al_traer(registro.ventana)
            except Exception as error:
                logger.debug("no se pudo preparar la ventana %s: %s",
                             clave, error)
        traer_al_frente(clave)
        return registro.ventana
    ventana = crear(*args, **kwargs)
    registro = registrar(clave, ventana, principal=principal)
    _preparar(registro)
    ventana.Show()
    _enfocar(registro)
    _revisar_activa(registro)
    return ventana


def traer_al_frente(clave) -> bool:
    """Trae al frente la ventana de `clave`, aunque esté minimizada."""
    registro = _ABIERTAS.get(clave)
    if registro is None or registro.cerrada:
        return False
    ventana = registro.ventana
    try:
        minimizada = (ventana.IsIconized()
                      if isinstance(ventana, wx.Window)
                      else getattr(ventana, "IsIconized", lambda: False)())
        if minimizada:
            ventana.Iconize(False)
        ventana.Raise()
    except Exception as error:
        logger.debug("no se pudo traer al frente la ventana %s: %s",
                     clave, error)
    _enfocar(registro)
    return True


def cerrar(ventana, *, al_salir=False, al_limpiar=None, principal=None):
    """Cierra la ventana, corre su limpieza una vez y la destruye."""
    registro = _registro_de(ventana)
    foco = None
    if registro is not None:
        if registro.cerrada:
            return
        recordar_lugar.guardar(ventana, registro.clave)
        registro.cerrada = True
        _ABIERTAS.pop(registro.clave, None)
        if al_limpiar is None:
            al_limpiar = registro.al_limpiar
        if principal is None:
            principal = registro.principal
        foco = registro.foco_principal
        registro.activa = False
        registro.trabajo = False
    if al_limpiar is None:
        al_limpiar = getattr(ventana, "_limpiar", None)
    if isinstance(ventana, wx.Window) and not ventana:
        _limpiar_una_vez(ventana, al_limpiar)
        return
    _limpiar_una_vez(ventana, al_limpiar)
    try:
        ventana.Hide()
    except Exception as error:
        logger.debug("no se pudo ocultar la ventana al cerrarla: %s", error)
    try:
        ventana.Destroy()
    except Exception as error:
        logger.debug("no se pudo destruir la ventana al cerrarla: %s", error)
    if not al_salir:
        _volver_a_principal(principal, foco)


def cerrar_todas():
    """Cierra todas las ventanas abiertas sin mover el foco ni anunciar."""
    for clave in list(_ABIERTAS):
        registro = _ABIERTAS.get(clave)
        if registro is None or registro.cerrada:
            continue
        cerrar(registro.ventana, al_salir=True)


def anunciar_diferido(ventana, frase, anunciar):
    """Anuncia la frase en el hilo de la interfaz si la ventana sigue abierta."""
    def _avisar():
        if ventana and not limpiada(ventana):
            anunciar(frase)

    wx.CallAfter(_avisar)


def cerrar_en_hilo(cerrar, nombre):
    """Corre en un hilo aparte el cierre de un recurso, sin dejarlo colgado."""
    def _correr():
        try:
            cerrar()
        except Exception as error:
            logger.debug("no se pudo cerrar %s: %s", nombre, error)

    diagnostico.crear_hilo(_correr, nombre).start()


def es_la_activa(ventana) -> bool:
    """Dice si la ventana o un cuadro suyo es la ventana activa de la app."""
    try:
        if isinstance(ventana, wx.Window) and ventana.IsActive():
            return True
    except Exception as error:
        logger.debug("no se pudo preguntar si la ventana está activa: %s",
                     error)
    try:
        activa = wx.GetActiveWindow()
        if activa is None:
            activa = wx.Window.FindFocus()
    except Exception:
        return False
    if activa is None:
        return False
    actual = activa
    while actual is not None:
        if actual is ventana:
            return True
        try:
            actual = actual.GetParent()
        except Exception:
            return False
    return False


def _registro_de(ventana):
    for registro in _ABIERTAS.values():
        if registro.ventana is ventana:
            return registro
    return None


def _preparar(registro):
    ventana = registro.ventana
    if not isinstance(ventana, wx.Window):
        return
    try:
        icono_app.poner(ventana)
    except Exception as error:
        logger.debug("no se pudo poner el icono a la ventana: %s", error)
    try:
        ventana.EnableMinimizeButton(True)
    except Exception as error:
        logger.debug("no se pudo habilitar minimizar: %s", error)
    recordar_lugar.poner(
        ventana, registro.clave,
        lambda: _centrar_sobre(ventana, registro.principal))
    registro.foco_principal = _foco_en(registro.principal)
    ventana.Bind(wx.EVT_ACTIVATE,
                 lambda evento: _al_activar(registro, evento))
    ventana.Bind(wx.EVT_WINDOW_DESTROY,
                 lambda evento: _al_destruir(registro, evento))
    cerrar = getattr(ventana, "_cerrar", None)
    if callable(cerrar):
        ventana.Bind(wx.EVT_CLOSE, cerrar)


def _centrar_sobre(ventana, principal):
    try:
        if isinstance(principal, wx.Window):
            indice = wx.Display.GetFromWindow(principal)
            if indice != wx.NOT_FOUND:
                area = wx.Display(indice).GetClientArea()
                centro = principal.GetRect().GetCentre()
                tamano = ventana.GetSize()
                x = max(area.x, min(centro.x - tamano.width // 2,
                                    area.x + area.width - tamano.width))
                y = max(area.y, min(centro.y - tamano.height // 2,
                                    area.y + area.height - tamano.height))
                ventana.SetPosition((x, y))
                return
        ventana.Centre()
    except Exception as error:
        logger.debug("no se pudo centrar la ventana: %s", error)


def _foco_en(principal):
    if not isinstance(principal, wx.Window):
        return None
    try:
        foco = principal.FindFocus()
    except Exception:
        return None
    return foco if _misma_ventana(foco, principal) else None


def _misma_ventana(foco, raiz) -> bool:
    if foco is None or raiz is None:
        return False
    try:
        return foco.GetTopLevelParent() is raiz
    except Exception:
        return False


def _enfocar(registro):
    enfocar = registro.al_enfocar
    if enfocar is None:
        return
    try:
        enfocar()
    except Exception as error:
        logger.debug("no se pudo enfocar la ventana: %s", error)


def _al_activar(registro, evento):
    if evento.GetActive():
        registro.activa = True
        _restaurar_foco(registro)
    else:
        _guardar_foco(registro)
        wx.CallAfter(_revisar_activa, registro)
    evento.Skip()


def _guardar_foco(registro):
    try:
        foco = wx.Window.FindFocus()
    except Exception:
        foco = None
    if foco is None:
        return
    if _misma_ventana(foco, registro.ventana):
        registro.foco_ventana = foco
    elif _misma_ventana(foco, registro.principal):
        registro.foco_principal = foco


def _restaurar_foco(registro):
    if not isinstance(registro.ventana, wx.Window):
        return
    try:
        actual = wx.Window.FindFocus()
    except Exception:
        actual = None
    if actual is not None and _misma_ventana(actual, registro.ventana):
        return
    foco = registro.foco_ventana
    if foco is None:
        return
    try:
        if foco and foco.IsShown():
            foco.SetFocus()
    except Exception as error:
        logger.debug("no se pudo devolver el foco a la ventana: %s", error)


def _revisar_activa(registro):
    if registro.cerrada or _ABIERTAS.get(registro.clave) is not registro:
        return
    registro.activa = es_la_activa(registro.ventana)


def _al_destruir(registro, evento):
    if (not registro.cerrada
            and evento.GetEventObject() is registro.ventana):
        registro.cerrada = True
        _ABIERTAS.pop(registro.clave, None)
        registro.activa = False
        registro.trabajo = False
    evento.Skip()


def _limpiar_una_vez(ventana, al_limpiar):
    if al_limpiar is None or limpiada(ventana):
        return
    try:
        setattr(ventana, "_limpieza_hecha", True)
    except Exception as error:
        logger.debug("no se pudo marcar la limpieza hecha: %s", error)
    al_limpiar()


def _volver_a_principal(principal, foco):
    if principal is None:
        return
    try:
        principal.Raise()
    except Exception as error:
        logger.debug("no se pudo traer al frente la principal: %s", error)
    if foco is not None:
        try:
            foco.SetFocus()
        except Exception as error:
            logger.debug("no se pudo devolver el foco a la principal: %s",
                         error)
