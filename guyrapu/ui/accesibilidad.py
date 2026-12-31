# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lector de pantalla (Prism, opcional)
Si Prism no está instalado o no hay un lector de pantalla activo, los
`anunciar()` son no-ops silenciosos; la app funciona igual.

Nombre accesible reforzado (MSAA)
En Windows, `SetName` por sí solo no siempre lo anuncian NVDA/JAWS de forma
fiable (sobre todo en deslizadores y en ventanas genéricas como la superficie
de vídeo). Se refuerza con la anotación dinámica de Windows, que cambia solo
el nombre y deja intactos el rol y el estado que informa el control.
"""

from __future__ import annotations

import wx

from guyrapu.core import avisos_pantalla, diagnostico, nombre_msaa
from guyrapu.voice import sound_player


logger = diagnostico.obtener_logger(__name__)

_lector = None


def _lector_init():
    global _lector
    try:
        from guyrapu.voice.lector import Lector
        _lector = Lector()
        logger.info("Lector de pantalla: %s", _lector.nombre() or "ninguno")
    except Exception as exc:
        logger.warning("La aplicación se quedó sin salida para lector de pantalla: %s", exc)


def _viva_ventana(ventana) -> bool:
    try:
        return bool(ventana) and not ventana.IsBeingDeleted()
    except RuntimeError:
        return False


def _ventana_principal():
    from guyrapu.ui import gui
    ventana = getattr(gui, "_gui_frame", None)
    if _viva_ventana(ventana):
        return ventana
    for actual in wx.GetTopLevelWindows():
        if isinstance(actual, gui.VentanaPrincipal) and _viva_ventana(actual):
            return actual
    return None


def _es_propia(ventana) -> bool:
    return type(ventana).__module__.startswith("guyrapu.")


def _cuelga_de(ventana, principal) -> bool:
    while ventana is not None:
        if ventana is principal:
            return True
        ventana = ventana.GetParent()
    return False


def ventana_en_uso():
    """La ventana de Guyrapu en uso, o la principal si no hay activa."""
    activa = wx.GetActiveWindow()
    if activa is not None and _es_propia(activa):
        return activa
    principal = _ventana_principal()
    if principal is not None:
        return activa if _cuelga_de(activa, principal) else principal
    for actual in reversed(wx.GetTopLevelWindows()):
        if _es_propia(actual) and _viva_ventana(actual):
            return actual
    return None


def modo_de_ventana(ventana) -> str:
    iconizar = getattr(ventana, "IsIconized", None)
    if callable(iconizar) and iconizar():
        return avisos_pantalla.MINIMIZADA
    if ventana.IsShown() and ventana.IsActive():
        return avisos_pantalla.ACTIVO
    return avisos_pantalla.FONDO


def area_contenido(ventana, ancho_cliente: int) -> tuple[int, int]:
    riel = getattr(ventana, "_riel", None)
    contenedor = getattr(riel, "contenedor", None)
    if contenedor is not None and contenedor.IsShown():
        columna = int(riel.ancho_visible())
        columna = max(0, min(ancho_cliente, columna))
        return columna, max(1, ancho_cliente - columna)
    return 0, max(1, ancho_cliente)


def sostener_contenido(ventana) -> None:
    """Deja que el contenido siga llenando la ventana aunque haya un aviso.

    Sin sizer, wx estira solo al hijo único: con el aviso de segundo hijo, el
    contenido quedaba de 20 por 20 y sus controles, de tamaño cero.
    """
    if ventana.GetSizer() is not None:
        return
    contenido = [hijo for hijo in ventana.GetChildren()
                 if not hijo.IsTopLevel()
                 and not isinstance(hijo, wx.StatusBar)
                 and not getattr(hijo, "_es_aviso_pantalla", False)]
    if len(contenido) != 1:
        return
    sizer = wx.BoxSizer(wx.VERTICAL)
    sizer.Add(contenido[0], 1, wx.EXPAND | wx.RESERVE_SPACE_EVEN_IF_HIDDEN)
    ventana.SetSizer(sizer)
    ventana.Layout()


def avisos_habilitados(ventana) -> bool:
    """Si Preferencias, General, tiene encendidos los avisos en pantalla."""
    config = getattr(ventana, "_config", None)
    if config is None:
        principal = _ventana_principal()
        config = getattr(principal, "_config", None) if principal else None
    if config is None:
        return True
    return bool(config.get("avisos_pantalla", True))


def recortar_redondeada(ventana, ancho: int, alto: int, radio: int) -> None:
    """Recorta la ventana a un rectángulo redondeado con SetWindowRgn."""
    if ancho <= 0 or alto <= 0:
        return
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        gdi32.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
        gdi32.CreateRoundRectRgn.restype = wintypes.HRGN
        region = gdi32.CreateRoundRectRgn(
            0, 0, ancho + 1, alto + 1, radio * 2, radio * 2)
        if not region:
            return
        user32.SetWindowRgn.argtypes = [
            wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
        user32.SetWindowRgn.restype = ctypes.c_int
        if not user32.SetWindowRgn(ventana.GetHandle(), region, True):
            gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
            gdi32.DeleteObject.restype = wintypes.BOOL
            gdi32.DeleteObject(region)
    except Exception as exc:
        logger.debug("No se pudo recortar el aviso: %s", exc)


def _mostrar_aviso(texto: str, error: bool = False) -> None:
    try:
        from guyrapu.core import avisos_recientes
        avisos_recientes.registrar(texto, error)
    except Exception as exc:
        logger.debug("No se pudo guardar el aviso reciente: %s", exc)
    try:
        from guyrapu.ui import avisos_ventana
        avisos_ventana.refrescar()
    except Exception as exc:
        logger.debug("No se pudo actualizar Avisos recientes: %s", exc)
    try:
        from guyrapu.ui import aviso_visible
        aviso_visible.mostrar(texto, error)
    except Exception as exc:
        logger.debug("No se pudo mostrar el aviso en pantalla: %s", exc)


def _avisar_en_pantalla(texto: str, error: bool) -> None:
    if not wx.IsMainThread():
        try:
            wx.CallAfter(_mostrar_aviso, texto, error)
        except Exception as exc:
            logger.debug("No se pudo diferir el aviso al hilo de la interfaz: %s", exc)
        return
    _mostrar_aviso(texto, error)


def anunciar(texto: str, urgente: bool = True, a_la_vista: bool = True,
             error: bool = False) -> None:
    if _lector is None:
        if a_la_vista:
            _avisar_en_pantalla(texto, error)
        logger.info("ANUNCIO sin lector %s", texto)
        return
    if not wx.IsMainThread():
        # Prism habla por COM (JAWS) y no es seguro desde otros hilos; el
        # vigilante de OBS y las descargas anuncian desde los suyos, así que se
        # reenvía al hilo de la interfaz, que es donde se crea y se usa el
        # lector porque JAWS crea su COM ahí.
        try:
            if not a_la_vista or error:
                wx.CallAfter(anunciar, texto, urgente, a_la_vista, error)
            else:
                wx.CallAfter(anunciar, texto, urgente)
        except Exception as exc:
            logger.debug("No se pudo pasar el anuncio al hilo de la interfaz: %s", exc)
        return
    if a_la_vista:
        _mostrar_aviso(texto, error)
    logger.info("ANUNCIO %s", texto)
    try:
        # Casi todos responden a una tecla y deben llegar antes del próximo foco.
        _lector.speak(texto, interrupt=urgente)
    except Exception as exc:
        logger.warning("No se pudo anunciar con voz: %s", exc)
    # También a la línea braille, como hace TWBlue (output.speak): quien usa
    # pantalla braille sin voz recibe igualmente los anuncios de la app.
    try:
        _lector.braille(texto)
    except Exception as exc:
        logger.debug("No se pudo enviar el anuncio a la línea braille: %s", exc)


def anunciar_con_sonido(frase: str, sonido: str | None = None) -> None:
    """Reproduce el sonido y anuncia la frase desde el hilo de la interfaz."""
    from guyrapu.core import eventos_sonido
    error = eventos_sonido.es_problema(sonido)

    def _avisar():
        if sonido:
            sound_player.reproducir(sonido)
        if error:
            anunciar(frase, error=True)
        else:
            anunciar(frase)

    try:
        wx.CallAfter(_avisar)
    except Exception as exc:
        logger.debug("No se pudo diferir el aviso con sonido: %s", exc)


def enlazar_anuncio_de_pestana(notebook) -> None:
    """Anuncia el nombre de la pestaña al cambiarla, porque wx no lo hace solo."""
    def _al_cambiar(event):
        idx = event.GetSelection()
        if 0 <= idx < notebook.GetPageCount():
            anunciar(notebook.GetPageText(idx), a_la_vista=False)
        event.Skip()
    notebook.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, _al_cambiar)


def entregar_intro(lista, manejador) -> None:
    """Entrega Intro a `manejador` desde `EVT_CHAR_HOOK`, porque una
    `wx.ListBox` no lo manda por `EVT_KEY_DOWN` (medido el 07/11/2026)."""
    def _al_entregar(evento):
        if (evento.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
                and evento.GetModifiers() == wx.MOD_NONE):
            manejador(evento)
        else:
            evento.Skip()
    lista.Bind(wx.EVT_CHAR_HOOK, _al_entregar)


def nombre_accesible(ctrl, nombre: str, msaa: bool = True) -> None:
    """Pone el nombre accesible de un control. Mantiene su tooltip rico y su
    texto de ayuda; el nombre va por la anotación dinámica de Windows, que no
    cambia el rol ni el estado. `msaa=False` se salta la anotación y se usa en
    listas de contenido dinámico (chat, comentarios), que no la necesitan."""
    ctrl.SetName(nombre)
    if not ctrl.GetToolTip():
        ctrl.SetToolTip(nombre)
    try:
        ctrl.SetHelpText(nombre)   # JAWS lee el help text en algunos controles
    except Exception as exc:
        logger.debug("El control no admite texto de ayuda: %s", exc)
    if not msaa:
        return
    hwnd = ctrl.GetHandle()
    if not nombre_msaa.poner(hwnd, nombre):
        return
    if getattr(ctrl, "_nombre_msaa_atado", False):
        return
    ctrl._nombre_msaa_atado = True

    def _al_destruir(evento):
        if evento.GetEventObject() is ctrl:
            nombre_msaa.quitar(hwnd)
        evento.Skip()

    ctrl.Bind(wx.EVT_WINDOW_DESTROY, _al_destruir)


class ContadorAccesible(wx.SpinCtrl):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.Bind(wx.EVT_SET_FOCUS, self._on_focus)

    def _on_focus(self, event):
        # Selecciona el valor para reemplazarlo sin borrarlo antes.
        self.SetSelection(0, len(self.GetTextValue()))
        event.Skip()


class DecimalAccesible(wx.SpinCtrlDouble):
    """Contador con decimales que dice su nombre al llegar con Tab.

    El control es un contenedor: el foco lo toma el campo de texto de
    adentro, que no hereda el nombre del contenedor ni el del rótulo.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for hijo in self.GetChildren():
            if isinstance(hijo, wx.TextCtrl):
                nombre_accesible(hijo, self.GetName())
