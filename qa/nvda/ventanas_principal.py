# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las entradas de la ventana principal y sus estados con nombre.

Los estados se arman con los métodos que usa la aplicación y con las
conexiones a internet, Google, TikTok y Edge reemplazadas por dobles. Los
nombres de las cuentas son inventados y las transcripciones no dependen de
los datos de la PC.
"""

from __future__ import annotations

import threading
from concurrent.futures import Future
from contextlib import ExitStack

from unittest import mock

from qa.nvda.estados_paneles import (
    ESTADOS as ESTADOS_PANELES, VENTANAS as VENTANAS_PANELES)

CUENTA_TIKTOK = "cuenta_de_prueba"
VIDEO_ID = "video-de-prueba"
CHAT_ID = "chat-de-prueba"
HORA_MENSAJE = "20:15:00"
MENSAJES = (
    ("Ana", "Hola desde YouTube", HORA_MENSAJE, "youtube"),
    ("Beto", "Buen directo", HORA_MENSAJE, "youtube"),
    ("Cris", "Hola desde TikTok", HORA_MENSAJE, "tiktok"),
)

_CREDENCIALES_FALSAS = {
    "api_key": "clave-de-prueba",
    "oauth_client_id": "cliente-de-prueba",
    "oauth_client_secret": "secreto-de-prueba",
    "token": "token-de-prueba",
    "elevenlabs_clave": "",
    "restream_token": None,
}
_SESION_FALSA = [False]
_LECTURA_FALSA = [None]
_DOBLES = None
_PERMANENTE = False


def _hay_lectura(datos=None):
    if _LECTURA_FALSA[0] is None:
        return _SESION_FALSA[0]
    return _LECTURA_FALSA[0]


def _lectura_falsa(activa):
    _LECTURA_FALSA[0] = activa


class _ClienteFalso:
    def __init__(self, credenciales=None):
        self._credenciales = credenciales

    def enviar_mensaje_live(self, lcid, texto):
        return None

    def token_actualizado(self):
        return None

    def detalles_directo(self, video_id):
        return {"espectadores": 0, "comienzo": ""}

    def datos_chat_directo(self, video_id):
        return {"hay_video": True, "hay_directo": True,
                "live_chat_id": CHAT_ID, "canal_id": ""}

    def leer_comentarios(self, video_id, page_token="", orden=""):
        return [], ""

    def id_canal_propio(self):
        return ""

    def banear_usuario(self, lcid, canal_id, segundos):
        return None


class _EscritorFalso:
    def preparar(self):
        return None

    def enviar(self, usuario, texto):
        futuro = Future()
        futuro.set_result("mensaje-de-prueba")
        return futuro

    def cerrar(self):
        return None


class _EdgeFalso:
    def __init__(self, perfil=None, origen=None):
        self._perfil = perfil
        self._origen = origen

    def abrir(self):
        return None

    def cerrar(self):
        return None

    def tiene_sesion(self):
        return True

    def usuario(self):
        return CUENTA_TIKTOK

    def identificador(self):
        return "1001"

    def evaluar(self, guion, *args):
        return {}


ESCRITOR_FALSO = _EscritorFalso()


def _sin_red(*args, **kwargs):
    raise OSError("red bloqueada en el carril de NVDA")


def _capturar_falso(usuario, config, parada, on_evento=None, **_ignorados):
    parada.wait()


def instalar_dobles(permanente=False):
    """Reemplaza por dobles las conexiones de los estados en este proceso."""
    global _DOBLES, _PERMANENTE
    if _DOBLES is not None:
        _PERMANENTE = _PERMANENTE or permanente
        return
    from guyrapu.capture import (
        tiktok_captura, tiktok_edge, tiktok_escritura, tiktok_sesion)
    from guyrapu.core import red
    from guyrapu.player import reproductor
    from guyrapu.youtube import credenciales, cuota_pagina, youtube_api

    pila = ExitStack()
    cambios = (
        (red, "urlopen", _sin_red),
        (credenciales, "cargar", lambda: dict(_CREDENCIALES_FALSAS)),
        (credenciales, "leer_archivo",
         lambda ruta: dict(_CREDENCIALES_FALSAS)),
        (credenciales, "guardar", lambda datos: False),
        (credenciales, "guardar_campo", lambda clave, valor: False),
        (credenciales, "hay_sesion",
         lambda datos=None: _SESION_FALSA[0]),
        (credenciales, "hay_lectura", _hay_lectura),
        (credenciales, "efectivas",
         lambda datos=None: dict(_CREDENCIALES_FALSAS)),
        (credenciales, "cerrar_sesion", lambda: False),
        (credenciales, "usa_cliente_de_la_app", lambda datos=None: False),
        (youtube_api, "google_disponible", lambda: True),
        (youtube_api, "ClienteYouTube", _ClienteFalso),
        (cuota_pagina, "actualizar_en_segundo_plano", lambda: None),
        (tiktok_captura, "capturar_con_reconexion", _capturar_falso),
        (tiktok_sesion, "hay_sesion", lambda: _SESION_FALSA[0]),
        (tiktok_sesion, "usuario", lambda: CUENTA_TIKTOK),
        (tiktok_sesion, "identificador", lambda: "1001"),
        (tiktok_sesion, "marcar_sesion", lambda *args, **kwargs: None),
        (tiktok_sesion, "olvidar_sesion", lambda: None),
        (tiktok_sesion, "iniciar", lambda parada=None: False),
        (tiktok_sesion, "cerrar", lambda: None),
        (tiktok_escritura, "compartido", lambda: ESCRITOR_FALSO),
        (tiktok_escritura, "cerrar_compartido", lambda: None),
        (tiktok_edge, "EdgeInvisible", _EdgeFalso),
        (reproductor, "_info_video", _sin_red),
    )
    for modulo, nombre, valor in cambios:
        pila.enter_context(mock.patch.object(modulo, nombre, valor))
    pila.enter_context(mock.patch("urllib.request.urlopen", _sin_red))
    _DOBLES = pila
    _PERMANENTE = permanente


def quitar_dobles():
    """Devuelve las conexiones reales del proceso."""
    global _DOBLES, _PERMANENTE
    if _DOBLES is not None:
        _DOBLES.close()
    _DOBLES = None
    _PERMANENTE = False


def _sesion_falsa(activa):
    _SESION_FALSA[0] = bool(activa)


def _sin_entregas_diferidas():
    import wx

    return mock.patch.object(wx, "CallAfter", lambda *args, **kwargs: None)


def _elegir_pagina(ventana, pagina):
    for indice in range(ventana.nb.GetPageCount()):
        if ventana.nb.GetPage(indice) is pagina:
            ventana.nb.ChangeSelection(indice)
            return
    raise RuntimeError("la ventana principal no tiene esa pestaña")


def _limpiar(ventana):
    from guyrapu.capture import chat_adicional

    chat_adicional.detener()
    chat_adicional.usar(None)
    _lectura_falsa(None)
    with _sin_entregas_diferidas():
        ventana.set_conectado(False)


def _poner_directo(ventana):
    from guyrapu.capture import deteccion

    with _sin_entregas_diferidas(), mock.patch.dict(
            ventana._config, {"autoplay_reproductor": False}):
        ventana.set_conectado(True)
        ventana.set_tipo_video(deteccion.LIVE, VIDEO_ID)
        ventana.set_live_chat_id(CHAT_ID, propio=True)
    ventana._actualizar_estado_online()


def _sin_conexion(ventana):
    _sesion_falsa(False)
    instalar_dobles()
    _limpiar(ventana)
    with _sin_entregas_diferidas():
        _elegir_pagina(ventana, ventana._pag_chat)
    if not _PERMANENTE:
        quitar_dobles()


def _directo_youtube(ventana):
    _sesion_falsa(True)
    instalar_dobles()
    _limpiar(ventana)
    _poner_directo(ventana)


def _transmitiendo_dos_redes(ventana):
    _sesion_falsa(True)
    instalar_dobles()
    _limpiar(ventana)
    _poner_directo(ventana)
    url = f"https://www.tiktok.com/@{CUENTA_TIKTOK}/live"
    if not ventana.conectar_chat_adicional(url):
        raise RuntimeError("no se conectó el chat adicional de TikTok")
    for autor, texto, hora, plataforma in MENSAJES:
        ventana.agregar_mensaje_chat(autor, texto, hora,
                                     plataforma=plataforma)
    ventana.chat_vivo.volcar_ya()
    ventana._actualizar_estado_online()


ESTADOS = {
    "sin_conexion": _sin_conexion,
    "directo_youtube": _directo_youtube,
    "transmitiendo_dos_redes": _transmitiendo_dos_redes,
    **ESTADOS_PANELES,
}


def paginas_de_interaccion() -> list:
    """Los nombres que muestra la lista de páginas de Interacción, en su orden."""
    from guyrapu.core import idioma
    from guyrapu.ui import interaccion_ventana

    return [idioma._(etiqueta)
            for _clave, etiqueta in interaccion_ventana.PAGINAS]


def carril_estado(ventana, nombre):
    """Arma el estado con nombre en la ventana principal del carril."""
    if nombre not in ESTADOS:
        raise ValueError(f"no hay estado de carril «{nombre}»")
    ESTADOS[nombre](ventana)


def carril_ficha(ventana, titulo):
    """Recorre la ventana del carril y devuelve sus paradas para la ficha."""
    import wx

    from qa.nvda import ficha_lectura

    if ventana is not None and hasattr(ventana, "_actualizar_sb"):
        ventana._actualizar_sb()
    wx.SafeYield()
    return ficha_lectura.recorrer(ventana, titulo)


def enfocar(banco, entrada):
    """Lleva el foco al primer control pasando antes por otro.

    Al abrir la app el foco ya está ahí, y pedirlo de nuevo no emite ningún
    evento: NVDA se quedaría en lo que tenía antes.
    """
    banco.pedir("foco", nombre=entrada["desde"])
    banco.pedir("foco", nombre=entrada["primero"])


def _obs_que_no_termina_de_abrir(*_args, **_opciones):
    """Espera sin abrir el OBS de la PC ni avisar que falta.

    Sin esto, el panel abría OBS de verdad o, donde no está instalado,
    mostraba un cuadro que tapaba la ventana que se iba a recorrer.
    """
    threading.Event().wait()


def _buscar_control_visible(raiz, nombre):
    from qa import sonda

    objetivo = (nombre or "").strip().lower()
    parciales = []
    for control in sonda._iterar(raiz):
        try:
            visible = bool(control.IsShownOnScreen())
            propio = (control.GetName() or "").strip().lower()
            etiqueta = ((control.GetLabel() or "").strip().lower()
                        .replace("&", ""))
        except Exception:
            continue
        if propio == objetivo or etiqueta == objetivo:
            if visible:
                return control
        elif visible and objetivo and (objetivo in propio
                                       or objetivo in etiqueta):
            parciales.append(control)
    if parciales:
        return parciales[0]
    return sonda._buscar_control(raiz, nombre)


def instalar():
    """Deja carril_estado y carril_ficha al alcance de la sonda y el OBS quieto."""
    import os

    from guyrapu.core import instancia
    from guyrapu.obs import obs_lanzador
    from guyrapu.ui import gui
    from qa import sonda
    from qa.nvda.app import VAR_FICHAS

    gui.VentanaPrincipal.carril_estado = carril_estado
    gui.VentanaPrincipal.carril_ficha = carril_ficha
    if os.environ.get(VAR_FICHAS):
        instancia.verificar_instancia_unica = (
            lambda *argumentos, **opciones: True)
        sonda._buscar_control = _buscar_control_visible
        instalar_dobles(permanente=True)
        # Una carga de fondo de una ventana no puede cambiar la ficha a mitad
        # del recorrido: queda esperando y la ventana conserva su estado.
        from guyrapu.core import red
        red.urlopen = lambda *argumentos, **opciones: threading.Event().wait()
    obs_lanzador.asegurar_obs = _obs_que_no_termina_de_abrir


VENTANAS = (
    {
        "nombre": "principal",
        # Por su cuenta canta a deshora y cada lectura registra otro sonido.
        "ajustes": [{"seccion": "guy", "clave": "sonidos", "valor": "al_tocar"}],
        "titulo": "Ventana principal",
        "desde": "Conectar",
        "primero": "Enlace del directo o vídeo",
        "tope": 60,
        "grupo": "principal",
        "preparar": [{"clase": "estado", "nombre": "sin_conexion"}],
        "deshacer": [{"clase": "estado", "nombre": "sin_conexion"}],
        # La barra de menús está escondida: tiene que oírse como una a la vista.
        "acciones": [{"gesto": tecla} for tecla in (
            "alt", "rightArrow", "downArrow", "escape", "escape",
            "alt+v", "escape", "escape", "tab")],
    },
    {
        "nombre": "principal_youtube",
        "titulo": "Ventana principal",
        "desde": "Desconectar",
        "primero": "Enlace del directo o vídeo (hay una conexión activa)",
        "tope": 60,
        "grupo": "principal",
        "preparar": [{"clase": "estado", "nombre": "directo_youtube"}],
        "deshacer": [{"clase": "estado", "nombre": "sin_conexion"}],
    },
    {
        "nombre": "principal_dos_redes",
        "titulo": "Ventana principal",
        "desde": "Desconectar",
        "primero": "Enlace del directo o vídeo (hay una conexión activa)",
        "tope": 60,
        "grupo": "principal",
        "preparar": [
            {"clase": "estado", "nombre": "transmitiendo_dos_redes"}],
        "deshacer": [{"clase": "estado", "nombre": "sin_conexion"}],
    },
    *VENTANAS_PANELES,
)
