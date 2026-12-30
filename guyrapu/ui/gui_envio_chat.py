# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Enviar al chat del directo por API oficial y mensajes programados.

Los cuerpos de estas funciones son los antiguos métodos de `VentanaPrincipal`
movidos sin cambios: `_on_enviar_live`, `_enviar_live_redactado`,
`_accion_api`, `_api_ok`, `_api_err`, `_actualizar_estado_online`,
`_actualizar_motivo_redaccion`, `_iniciar_programados_si_corresponde`,
`_enviar_programado`, `_programado_enviado`, `_programado_fallo`,
`_procesar_programado` y `_moderar`. En la clase quedan delegados de una
o dos líneas con el mismo nombre y la misma firma, porque los usan el
menú Chat, el compositor, el temporizador y las pruebas.

`_sesion_api_disponible` queda en la clase: es una sola línea que solo
pregunta si hay sesión.

Los nombres que las pruebas reemplazan en el módulo `gui` (`anunciar`,
`_snd`, `wx`, `diagnostico`, `logger`, `youtube_api`, `credenciales`,
`redaccion`, `deteccion`, `programados`, `time`, `random`) se acceden
siempre por el módulo en el momento de la llamada, nunca con un `from`
directo.
"""

from __future__ import annotations

from guyrapu.core import plataformas
from guyrapu.core.idioma import N_, _
from guyrapu.interaction import destinos, ensayo
from guyrapu.ui import confirmar
from guyrapu.ui.aviso_importante import avisar
from guyrapu.youtube import errores_envio

# Traductores: se agrega al motivo cuando el texto volvió al cuadro.
TEXTO_DEVUELTO = N_("El texto volvió al cuadro {cuadro}.")
# Traductores: se agrega al motivo cuando el texto queda guardado para después.
TEXTO_GUARDADO = N_(
    "El texto vuelve al cuadro cuando envíes lo que estás escribiendo.")


def frase_devuelto(panel) -> str:
    return _(TEXTO_DEVUELTO).format(cuadro=panel.nombre_cuadro())


def on_enviar_live(frame, event):
    from guyrapu.ui import gui as _gui
    actualizar_motivo_redaccion(frame)
    # Alt+Enter sin poder escribir (sin conexión, TikTok, sin sesión…): decir
    # por qué en vez de callar; el motivo lo lleva el propio compositor.
    motivo = frame._panel_redactar.motivo()
    if motivo:
        _gui.anunciar(motivo)
        return
    frame._panel_redactar.enfocar()


def enviar_live_redactado(frame, texto):
    lcid = frame.sesion.live_chat_id
    frame._accion_api(lambda cli: cli.enviar_mensaje_live(lcid, texto),
                      _("Mensaje enviado al chat"), texto=texto)


def accion_api(frame, accion, mensaje_ok: str, sonido: str = "enviado",
               texto: str = "") -> None:
    from guyrapu.ui import gui as _gui
    # Traductores: aviso breve mientras se envía.
    _gui.anunciar(_("Enviando"))

    def _run():
        try:
            cli = _gui.youtube_api.ClienteYouTube(_gui.credenciales.efectivas())
            accion(cli)
            if cli.token_actualizado():
                _gui.credenciales.guardar_campo("token", cli.token_actualizado())
            _gui.wx.CallAfter(frame._api_ok, mensaje_ok, sonido)
        except Exception as exc:
            _gui.logger.warning("acción API: %s", exc)
            if _gui.youtube_api.sesion_caducada(exc):
                _gui.credenciales.cerrar_sesion()
            _gui.wx.CallAfter(frame._api_err, exc, texto)

    _gui.diagnostico.crear_hilo(_run, "AccionAPI").start()


def api_ok(frame, mensaje, sonido: str = "enviado"):
    if not frame:   # la ventana pudo cerrarse mientras respondía la API
        return
    avisar(mensaje, sonido)


def api_err(frame, exc, texto=""):
    from guyrapu.ui import gui as _gui
    if not frame:
        return
    msg = _gui.youtube_api.mensaje_error_api(exc)
    if texto:
        msg = _gui.redaccion.como_frase(msg)
        if frame._panel_redactar.devolver(texto, plataformas.YOUTUBE):
            msg = f"{msg} {frase_devuelto(frame._panel_redactar)}"
        else:
            msg = f"{msg} {_(TEXTO_GUARDADO)}"
    if _gui.youtube_api.sesion_caducada(exc):
        _gui._snd.reproducir("error")
        _gui.anunciar(msg)
        frame._actualizar_estado_online()
        try:
            from guyrapu.ui.gui_preferencias import ofrecer_iniciar_sesion
            if ofrecer_iniciar_sesion(frame, frame._config):
                frame._aplicar_preferencias_en_caliente()
        except Exception as exc_:
            _gui.logger.warning("No se pudo ofrecer iniciar sesión: %s", exc_)
        return
    _gui._snd.reproducir("error")
    _gui.anunciar(msg)
    confirmar.avisar(frame, msg, _("Error de la API"), _("Aceptar"), icono=confirmar.ICON_ERROR)
    actualizar_motivo_redaccion(frame)


def actualizar_estado_online(frame):
    from guyrapu.ui import gui as _gui
    frame._actualizar_motivo_redaccion()
    try:    frame._com_panel.actualizar_estado()
    except Exception as error: _gui.logger.debug("no se pudo actualizar el estado: %s", error)


def actualizar_motivo_redaccion(frame):
    from guyrapu.ui import gui as _gui
    try:
        from guyrapu.ui import envio_redes
        envio_redes.refrescar(frame)
    except Exception as error:
        _gui.logger.debug("no se pudo mostrar el motivo de redacción: %s", error)


def iniciar_programados_si_corresponde(frame, ahora: float) -> None:
    from guyrapu.ui import gui as _gui
    if frame.programador.reloj_iniciado:
        return
    if not frame._config.get("programados_activo", False):
        return
    frame.programador.iniciar_reloj_si_falta(ahora, _gui.random.randint)


def enviar_programado(frame, mensaje: dict, ahora: float) -> None:
    from guyrapu.ui import gui as _gui
    frame.programador.empezar_envio()
    lcid = frame.sesion.live_chat_id
    texto = mensaje.get("texto", "")

    def _run():
        try:
            cli = _gui.youtube_api.ClienteYouTube(_gui.credenciales.efectivas())
            cli.enviar_mensaje_live(lcid, texto)
            if cli.token_actualizado():
                _gui.credenciales.guardar_campo("token", cli.token_actualizado())
            _gui.wx.CallAfter(frame._programado_enviado, mensaje)
        except Exception as exc:
            _gui.logger.warning("mensaje automático: error del servicio: %s",
                                errores_envio.describir_error(exc))
            if _gui.youtube_api.sesion_caducada(exc):
                _gui.credenciales.cerrar_sesion()
            _gui.wx.CallAfter(programado_fallo, frame, exc, mensaje)

    _gui.diagnostico.crear_hilo(_run, "MensajeProgramado").start()


def enviar_respuesta_chat(frame, texto: str) -> None:
    """Manda la respuesta al chat en un hilo; un fallo solo se registra."""
    from guyrapu.ui import gui as _gui
    lcid = frame.sesion.live_chat_id

    def _run():
        try:
            cli = _gui.youtube_api.ClienteYouTube(_gui.credenciales.efectivas())
            cli.enviar_mensaje_live(lcid, texto)
            if cli.token_actualizado():
                _gui.credenciales.guardar_campo("token", cli.token_actualizado())
        except Exception as exc:
            _gui.logger.warning(
                "respuesta de comando: error del servicio: %s",
                errores_envio.describir_error(exc))
            if _gui.youtube_api.sesion_caducada(exc):
                _gui.credenciales.cerrar_sesion()

    _gui.diagnostico.crear_hilo(_run, "ComandoChat").start()


def programado_enviado(frame, mensaje: dict) -> None:
    from guyrapu.ui import gui as _gui
    frame.programador.envio_hecho(mensaje, _gui.time.time(), _gui.random.randint)


def programado_fallo(frame, exc, mensaje=None) -> None:
    from guyrapu.ui import gui as _gui
    if mensaje is not None and errores_envio.es_pasajero(exc):
        sigue = frame.programador.envio_fallido_pasajero(
            mensaje, _gui.time.time())
        if sigue:
            if frame._config.get("programados_activo", False):
                _gui.anunciar_con_sonido(
                    _("No se pudo enviar el mensaje automático. "
                      "Se vuelve a intentar en un minuto."), "espera")
            return
    else:
        frame.programador.envio_fallido()
    if not frame._config.get("programados_activo", False):
        return
    frame._config["programados_activo"] = False
    if _gui.youtube_api.sesion_caducada(exc):
        _gui.anunciar_con_sonido(
            _("Los mensajes automáticos se detuvieron porque la sesión de "
              "YouTube caducó."), "aviso")
    else:
        _gui.anunciar_con_sonido(
            _("Los mensajes automáticos se detuvieron por un error del "
              "servicio."), "aviso")


def capa_de_video(frame):
    """La capa del vídeo, creada la primera vez que un mensaje la necesita."""
    capa = getattr(frame, "_capa_video", None)
    if capa is None:
        from guyrapu.ui.capa_video import CapaVideo
        capa = CapaVideo(frame)
        frame._capa_video = capa
    return capa


def destinos_disponibles(frame) -> set:
    """El chat y el vídeo que se pueden usar ahora mismo."""
    from guyrapu.ui import gui as _gui
    if ensayo.en_ensayo(frame):
        return ensayo.destinos()
    propio = bool(frame.sesion.chat_propio or frame.sesion.conexion_propia)
    disponibles = set()
    puede_chat = _gui.programados.puede_enviar(
        True, frame._conectado, frame.sesion.es_tiktok,
        frame.sesion.live_chat_id, propio, True)
    if puede_chat and _gui.programados.puede_enviar(
            True, frame._conectado, frame.sesion.es_tiktok,
            frame.sesion.live_chat_id, propio,
            frame._sesion_api_disponible()):
        disponibles.add(destinos.CHAT)
    if frame._conectado:
        disponibles.add(destinos.VIDEO)
    return disponibles


def _repartir_programado(frame, mensaje, ahora, disponibles) -> None:
    """Manda el mensaje elegido a cada destino que le toca y se puede usar."""
    destino = mensaje.get("destino", "chat")
    va_al_chat = destinos.va_al_chat(destino)
    va_al_video = destinos.va_al_video(destino)
    if va_al_video and destinos.VIDEO in disponibles:
        capa_de_video(frame).agregar(mensaje)
    if va_al_chat and destinos.CHAT in disponibles:
        frame._enviar_programado(mensaje, ahora)
    elif va_al_video and destinos.VIDEO in disponibles:
        frame._programado_enviado(mensaje)


def procesar_programado(frame) -> None:
    if ensayo.en_ensayo(frame):
        # El ensayo no es un directo: nada de lo programado arranca ni se envía.
        return
    from guyrapu.ui import gui as _gui
    activo = bool(frame._config.get("programados_activo", False))
    if not activo:
        frame.programador.detener_reloj()
        return
    chat_vivo = getattr(frame, "chat_vivo", None)
    if chat_vivo is not None:
        frame.programador.fijar_mensajes_chat(chat_vivo.recibidos)
    disponibles = destinos_disponibles(frame)
    if not disponibles:
        # Sin las condiciones para mandar, el reloj no corre: al
        # reconectar arranca de nuevo en vez de salir todo de golpe.
        frame.programador.detener_reloj()
        return
    ahora = _gui.time.time()
    frame._iniciar_programados_si_corresponde(ahora)
    mensaje = frame.programador.siguiente(ahora, disponibles)
    if mensaje is not None:
        _repartir_programado(frame, mensaje, ahora, disponibles)


def moderar(frame, autor: str, canal_id: str, segundos: int | None) -> None:
    if segundos:
        # Traductores: confirmación de moderación; {autor} es su nombre.
        pregunta = _("¿Suspender temporalmente a {autor} durante 5 minutos?")
        etiqueta_si = _("&Suspender")
        # Traductores: aviso de suspensión; {autor} es su nombre.
        ok = _("{autor} suspendido 5 minutos")
    else:
        # Traductores: confirmación de moderación; {autor} es su nombre.
        pregunta = _("¿Ocultar a {autor} en el canal de YouTube? "
                     "Se puede deshacer desde YouTube Studio.")
        etiqueta_si = _("&Ocultar")
        # Traductores: aviso de ocultación; {autor} es su nombre.
        ok = _("{autor} oculto en el canal de YouTube")
    if not confirmar.preguntar(frame, pregunta.format(autor=autor),
                               _("Confirmar moderación"), etiqueta_si,
                               _("&Cancelar"), predeterminado_si=True):
        return
    lcid = frame.sesion.live_chat_id
    frame._accion_api(
        lambda cli: cli.banear_usuario(lcid, canal_id, segundos),
        ok.format(autor=autor), sonido="moderacion")
