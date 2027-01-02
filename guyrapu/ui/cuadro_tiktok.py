# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro de escribir de TikTok dentro de una ventana de Guyrapu.

Muestra de la página de un directo solo el cuadro de mensajes, con el nombre
«Mensaje para TikTok», para que con lector de pantalla se oiga como un campo
de edición común. La pieza no escribe en el cuadro ni manda mensajes: lo que
escribe la persona lo recibe la página, y la pieza solo avisa lo que pasa.
Todavía no está conectada a la ventana principal.
"""

from __future__ import annotations

import contextlib
import os
from urllib.parse import urlsplit

import wx

from guyrapu.capture import tiktok_cuadro_avisos, tiktok_cuadro_js
from guyrapu.capture import tiktok_escritura
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import temporizador, tema

logger = diagnostico.obtener_logger(__name__)

# Lo que tarda TikTok en mostrar el cuadro antes de darlo por fallado.
PLAZO_CUADRO_MS = 25000
VAR_CARPETA = "WEBVIEW2_USER_DATA_FOLDER"
VAR_ARGUMENTOS = "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"
ARGUMENTOS_NAVEGADOR = ("--mute-audio --disable-gpu "
                        "--blink-settings=imagesEnabled=false")
_ENFOCAR = "window.guyrapuEnfocar && window.guyrapuEnfocar()"


def _nada(*_args):
    return None


@contextlib.contextmanager
def _variables(nuevas):
    """Pone las variables de entorno y devuelve las anteriores al salir."""
    anteriores = {nombre: os.environ.get(nombre) for nombre in nuevas}
    os.environ.update(nuevas)
    try:
        yield
    finally:
        for nombre, valor in anteriores.items():
            if valor is None:
                os.environ.pop(nombre, None)
            else:
                os.environ[nombre] = valor


def disponible() -> bool:
    """Si el equipo tiene WebView2 para mostrar el cuadro."""
    try:
        import wx.html2 as h
        return bool(h.WebView.IsBackendAvailable(h.WebViewBackendEdge))
    except Exception as exc:
        logger.debug("No se pudo consultar WebView2: %s", exc)
        return False


def _colores():
    """Los colores del tema como texto para la página; None con alto contraste."""
    if tema.ALTO_CONTRASTE:
        return None
    return {"fondo": tema._T.field.GetAsString(wx.C2S_HTML_SYNTAX),
            "texto": tema._T.text.GetAsString(wx.C2S_HTML_SYNTAX)}


class CuadroTikTok(wx.Panel):
    """El cuadro de escribir de un directo de TikTok, sin el resto de la página.

    Con WebView2 ausente, `estado()` da «fallo» y `al_fallar` recibe
    «sin_webview» después del constructor, nunca dentro. Sin sesión, el estado
    es «sin_sesion» y `al_fallar` recibe «sin_sesion».
    """

    def __init__(self, padre, direccion, carpeta_datos, *, al_listo=_nada,
                 al_fallar=_nada, al_resultado=_nada, al_tecla=_nada,
                 al_salir=_nada):
        super().__init__(padre)
        self._direccion = direccion
        self._carpeta = carpeta_datos
        self._anfitrion = urlsplit(direccion).hostname or ""
        self._al_listo = al_listo
        self._al_fallar = al_fallar
        self._al_resultado = al_resultado
        self._al_tecla = al_tecla
        self._al_salir = al_salir
        self._estado = "cargando"
        self._cerrado = False
        self._web = None
        self._plazo = temporizador.una_vez(
            self, PLAZO_CUADRO_MS, self._no_aparecio)
        z = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(z)
        if not disponible():
            self._estado = "fallo"
            self._plazo.Stop()
            temporizador.una_vez(self, 0, self._avisar_sin_webview)
            return
        self._web = self._crear_web()
        z.Add(self._web, 1, wx.EXPAND)
        self._web.LoadURL(self._direccion)

    def estado(self) -> str:
        """«cargando», «listo», «sin_sesion» o «fallo»."""
        return self._estado

    def enfocar(self):
        """Lleva el foco al cuadro; si la página no está lista, no pasa nada."""
        if self._web is not None:
            self._web.SetFocus()
            self._enfocar_cuadro()

    def cerrar(self):
        """Suelta la página. Se puede llamar más de una vez."""
        if self._cerrado:
            return
        self._cerrado = True
        self._plazo.Stop()
        if self._web is not None:
            self._web.Destroy()
            self._web = None

    def _crear_web(self):
        import wx.html2 as h
        # WebViewConfiguration no se puede instanciar desde Python en wx 4.3.1:
        # la carpeta y las opciones llegan por variables de entorno.
        with _variables({VAR_ARGUMENTOS: ARGUMENTOS_NAVEGADOR,
                         VAR_CARPETA: self._carpeta}):
            web = h.WebView.New(self, backend=h.WebViewBackendEdge)
        web.EnableAccessToDevTools(False)
        web.EnableBrowserAcceleratorKeys(False)
        web.AddScriptMessageHandler("guyrapu")
        web.AddUserScript(tiktok_cuadro_js.guion(
            _("Mensaje para TikTok"), _colores()))
        web.Bind(h.EVT_WEBVIEW_SCRIPT_MESSAGE_RECEIVED, self._al_mensaje)
        web.Bind(h.EVT_WEBVIEW_NAVIGATING, self._al_navegar)
        web.Bind(h.EVT_WEBVIEW_NEWWINDOW, self._al_ventana_nueva)
        web.Bind(wx.EVT_SET_FOCUS, self._al_recibir_foco)
        return web

    def _al_mensaje(self, evento):
        self._recibir(evento.GetString())

    def _recibir(self, texto):
        aviso = tiktok_cuadro_avisos.leer(texto)
        if aviso is None or self._cerrado:
            return
        tipo = aviso["tipo"]
        if tipo in ("listo", "sin_sesion"):
            self._estar_listo(aviso)
        elif tipo == "sin_cuadro":
            if self._estado in ("listo", "sin_sesion"):
                self._fallar("desaparecio")
        elif tipo == "navegar":
            self._navegar(aviso["hacia"])
        elif tipo == "escape":
            self._al_salir()
        elif tipo == "tecla":
            self._al_tecla(aviso["codigo"], aviso["modificadores"])
        elif tipo == "respuesta":
            self._al_respuesta(aviso)

    def _avisar_sin_webview(self):
        if not self._cerrado:
            self._al_fallar("sin_webview")

    def _estar_listo(self, aviso):
        if self._estado != "cargando":
            return
        self._plazo.Stop()
        if aviso["tipo"] == "listo":
            self._estado = "listo"
            self._al_listo(aviso["usuario"])
        else:
            self._estado = "sin_sesion"
            self._al_fallar("sin_sesion")

    def _no_aparecio(self):
        if self._estado == "cargando":
            self._fallar("no_aparecio")

    def _fallar(self, motivo):
        self._estado = "fallo"
        self._plazo.Stop()
        self._al_fallar(motivo)

    def _navegar(self, hacia):
        sentido = (wx.NavigationKeyEvent.IsForward if hacia == "adelante"
                   else wx.NavigationKeyEvent.IsBackward)
        self._web.Navigate(sentido)

    def _al_respuesta(self, aviso):
        error = None
        try:
            tiktok_escritura.interpretar(aviso["respuesta"])
        except tiktok_escritura.ErrorEscritura as exc:
            error = exc
        self._al_resultado(aviso["texto"], error)

    def _al_navegar(self, evento):
        if not tiktok_cuadro_avisos.direccion_permitida(
                evento.GetURL(), self._anfitrion):
            evento.Veto()

    def _al_ventana_nueva(self, evento):
        evento.Veto()

    def _al_recibir_foco(self, evento):
        evento.Skip()
        temporizador.una_vez(self, 0, self._enfocar_cuadro)

    def _enfocar_cuadro(self):
        if self._web is not None:
            self._web.RunScriptAsync(_ENFOCAR)
