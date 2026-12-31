# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Reparto de un mensaje entre redes y resultado de todas.

Única razón para cambiar: cómo se manda un mensaje a cada red, cómo se cuenta
lo que pasó y qué destinos ofrece el cuadro combinado.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable

from guyrapu.capture import (
    chat_adicional, destino_chat, mensajes_propios, mensajes_vistos,
    redaccion, tiktok_escritura, tiktok_textos)
from guyrapu.core import plataformas
from guyrapu.core.idioma import _
from guyrapu.ui import confirmar, temporizador
from guyrapu.ui.aviso_importante import avisar


@dataclass(frozen=True)
class FormaEnvio:
    """Lo que cada red necesita para decir si se puede y para enviar."""

    motivo: Callable[[object], str]
    enviar: Callable[[object, str], None]
    texto_error: Callable[[object], str]
    caducada: Callable[[object], bool]
    cerrar_sesion: Callable[[], None] | None = None


def _motivo_youtube(frame):
    from guyrapu.ui import gui as _gui
    consultar = getattr(frame, "_sesion_api_disponible", None)
    if callable(consultar):
        hay_sesion = consultar()
    else:
        hay_sesion = bool(
            _gui.youtube_api.google_disponible()
            and _gui.credenciales.hay_sesion())
    return _gui.redaccion.motivo_chat(
        bool(getattr(frame, "_conectado", False)), False,
        frame.sesion.tipo_video == _gui.deteccion.LIVE,
        _gui.youtube_api.google_disponible(), hay_sesion,
        bool(frame.sesion.live_chat_id), frame.sesion.causa_sin_chat)


def _motivo_tiktok(frame):
    from guyrapu.capture import tiktok_sesion
    from guyrapu.ui import gui as _gui
    return _gui.redaccion.motivo_chat(
        bool(getattr(frame, "_conectado", False)), True, True, True,
        tiktok_sesion.hay_sesion(), True)


def _enviar_youtube(frame, texto):
    from guyrapu.ui import gui as _gui
    cli = _gui.youtube_api.ClienteYouTube(_gui.credenciales.efectivas())
    cli.enviar_mensaje_live(frame.sesion.live_chat_id, texto)
    if cli.token_actualizado():
        _gui.credenciales.guardar_campo("token", cli.token_actualizado())


def _texto_error_youtube(error):
    from guyrapu.ui import gui as _gui
    return _gui.youtube_api.mensaje_error_api(error)


def _caducada_youtube(error):
    from guyrapu.ui import gui as _gui
    return bool(_gui.youtube_api.sesion_caducada(error))


def _cerrar_sesion_youtube():
    from guyrapu.ui import gui as _gui
    _gui.credenciales.cerrar_sesion()


def _usuario_tiktok(frame):
    if frame.sesion.es_tiktok:
        return frame.sesion.usuario_tiktok
    return chat_adicional.usuario()


def _conexion_vistos(frame):
    sesion = frame.sesion
    usuario = _usuario_tiktok(frame)
    marca = getattr(frame, "_conexion_vistos", None)
    if (not isinstance(marca, tuple) or len(marca) != 2
            or marca[0] is not sesion or marca[1] != usuario):
        marca = (sesion, usuario)
        frame._conexion_vistos = marca
    return marca


def _enviar_tiktok(frame, texto):
    futuro = tiktok_escritura.compartido().enviar(
        _usuario_tiktok(frame), texto)
    return futuro.result()


def _nunca_caducada(_error):
    return False


FORMAS: dict[str, FormaEnvio] = {
    plataformas.YOUTUBE: FormaEnvio(
        motivo=_motivo_youtube, enviar=_enviar_youtube,
        texto_error=_texto_error_youtube, caducada=_caducada_youtube,
        cerrar_sesion=_cerrar_sesion_youtube),
    plataformas.TIKTOK: FormaEnvio(
        motivo=_motivo_tiktok, enviar=_enviar_tiktok,
        texto_error=tiktok_textos.texto, caducada=_nunca_caducada),
}


def _principal(frame):
    if getattr(frame.sesion, "es_tiktok", False):
        return plataformas.TIKTOK
    return plataformas.YOUTUBE


def _adicional():
    if chat_adicional.activo():
        return plataformas.TIKTOK
    return ""


def _propio(frame):
    return bool(frame.sesion.conexion_propia or frame.sesion.chat_propio)


def redes_actuales(frame):
    if not getattr(frame, "_conectado", False):
        return ()
    return destino_chat.redes(
        _principal(frame), _adicional(), _propio(frame))


def _conectadas(frame):
    if not getattr(frame, "_conectado", False):
        return ()
    lista = [_principal(frame)]
    if chat_adicional.activo():
        lista.append(plataformas.TIKTOK)
    return tuple(dict.fromkeys(lista))


def motivo_red(frame, red):
    forma = FORMAS.get(red)
    if forma is None:
        return ""
    return forma.motivo(frame) or ""


def _nombre(red):
    return plataformas.nombre(red) or red


def _unir(redes):
    nombres = [_nombre(red) for red in redes]
    if not nombres:
        return ""
    if len(nombres) == 1:
        return nombres[0]
    return _("{anteriores} y {ultimo}").format(
        anteriores=", ".join(nombres[:-1]), ultimo=nombres[-1])


def preparar(frame):
    redes = _redes_elegidas(frame)
    if plataformas.TIKTOK not in redes:
        return
    if motivo_red(frame, plataformas.TIKTOK):
        return
    tiktok_escritura.compartido().preparar()


def _redes_elegidas(frame):
    panel = getattr(frame, "_panel_redactar", None)
    if panel is not None:
        redes = tuple(panel.redes_elegidas())
        if redes:
            return redes
    redes = redes_actuales(frame)
    if redes:
        return redes
    return (_principal(frame),)


def enviar(frame, texto):
    from guyrapu.ui import gui_envio_chat
    redes = _redes_elegidas(frame)
    if redes == (plataformas.YOUTUBE,):
        gui_envio_chat.enviar_live_redactado(frame, texto)
        return
    usables = [red for red in redes if not motivo_red(frame, red)]
    if not usables:
        usables = list(redes)
    if tuple(usables) == (plataformas.YOUTUBE,):
        gui_envio_chat.enviar_live_redactado(frame, texto)
        return
    _enviar_varias(frame, texto, tuple(usables))


def _enviar_uno(frame, red, texto):
    from guyrapu.ui import gui as _gui
    forma = FORMAS[red]
    try:
        forma.enviar(frame, texto)
        return None
    except Exception as exc:
        _gui.logger.warning("envío a %s: %s", red, exc)
        if forma.caducada(exc) and forma.cerrar_sesion is not None:
            try:
                forma.cerrar_sesion()
            except Exception as error:
                _gui.logger.debug("no se pudo cerrar la sesión: %s", error)
        return exc


def _enviar_varias(frame, texto, redes):
    from guyrapu.ui import gui as _gui
    _gui.anunciar(_("Enviando"))
    if len(redes) > 1:
        mensajes_propios.anotar(texto, time.monotonic())
    anotados = {}
    if plataformas.TIKTOK in redes:
        conexion = _conexion_vistos(frame)
        anotados[plataformas.TIKTOK] = (
            mensajes_vistos.anotar_envio(time.monotonic(), conexion),
            conexion, conexion[0], conexion[1])
    resultados = {}
    cerrojo = threading.Lock()

    def _trabajar(red):
        error = _enviar_uno(frame, red, texto)
        with cerrojo:
            resultados[red] = error
            completo = len(resultados) == len(redes)
        if completo:
            _gui.wx.CallAfter(
                _terminar_envio, frame, texto, redes, dict(resultados),
                anotados)

    for red in redes:
        _gui.diagnostico.crear_hilo(
            lambda r=red: _trabajar(r), "EnviarChat").start()


def _mensaje_resultado(bien, fallos):
    partes = []
    if bien:
        # Traductores: confirmación de un mensaje enviado. {redes} son las redes.
        partes.append(_("Mensaje enviado a {redes}.").format(
            redes=_unir(bien)))
    for red, error in fallos:
        motivo = redaccion.como_frase(FORMAS[red].texto_error(error))
        partes.append(f"{_nombre(red)}: {motivo}")
    return " ".join(partes)


def _avisar_error(frame, mensaje):
    from guyrapu.ui import gui as _gui
    _gui._snd.reproducir("error")
    _gui.anunciar(mensaje)
    # Traductores: título del cuadro cuando falla el envío de un mensaje.
    confirmar.avisar(
        frame, mensaje, _("Error al enviar el mensaje"), _("Aceptar"),
        icono=confirmar.ICON_ERROR)


def _ofrecer_sesion(frame):
    from guyrapu.ui import gui as _gui
    try:
        frame._actualizar_estado_online()
    except Exception as error:
        _gui.logger.debug("no se pudo actualizar el estado: %s", error)
    try:
        from guyrapu.ui.gui_preferencias import ofrecer_iniciar_sesion
        if ofrecer_iniciar_sesion(frame, frame._config):
            frame._aplicar_preferencias_en_caliente()
    except Exception as exc:
        _gui.logger.warning(
            "No se pudo ofrecer iniciar sesión: %s", exc)


def _avisar_si_no_aparece(frame, envio, conexion, sesion, usuario):
    from guyrapu.capture import tiktok_sesion
    if not getattr(frame, "_conectado", False):
        return
    if getattr(frame, "sesion", None) is not sesion:
        return
    if _usuario_tiktok(frame) != usuario:
        return
    if not tiktok_sesion.identificador():
        mensajes_vistos.olvidar_envio(envio)
        return
    if not mensajes_vistos.corresponde_avisar(
            envio, conexion, time.monotonic()):
        return
    # Traductores: aviso cuando un mensaje aceptado por TikTok no aparece en el chat.
    avisar(_("Tu mensaje no apareció en el chat de TikTok. "
             "Puede que los demás no lo vean."), "aviso")


def _terminar_envio(frame, texto, redes, resultados, anotados=None):
    from guyrapu.ui import gui_envio_chat
    if not frame:
        return
    fallos = [(red, resultados.get(red)) for red in redes
              if resultados.get(red) is not None]
    bien = [red for red in redes if resultados.get(red) is None]
    anotado = (anotados or {}).get(plataformas.TIKTOK)
    if anotado is not None:
        envio, conexion, sesion, usuario = anotado
        if plataformas.TIKTOK in bien:
            temporizador.una_vez(
                frame, 15000, _avisar_si_no_aparece, frame, envio,
                conexion, sesion, usuario)
        else:
            mensajes_vistos.olvidar_envio(envio)
    if not fallos:
        avisar(_("Mensaje enviado a {redes}.").format(
            redes=_unir(bien)), "enviado")
        return
    if (len(redes) > 1
            and any(red == _principal(frame) for red, _e in fallos)):
        mensajes_propios.olvidar(texto)
    mensaje = _mensaje_resultado(bien, fallos)
    panel = getattr(frame, "_panel_redactar", None)
    red_fallida = fallos[0][0] if len(fallos) == 1 else ""
    if panel is not None:
        if panel.devolver(texto, red_fallida):
            mensaje = f"{mensaje} {gui_envio_chat.frase_devuelto(panel)}"
        else:
            mensaje = f"{mensaje} {_(gui_envio_chat.TEXTO_GUARDADO)}"
    _avisar_error(frame, mensaje)
    refrescar(frame)
    if any(FORMAS[red].caducada(error) for red, error in fallos):
        _ofrecer_sesion(frame)


def _revisar_cuenta(frame):
    from guyrapu.capture import tiktok_sesion
    from guyrapu.ui import gui as _gui
    if not getattr(frame, "_conectado", False) or not _propio(frame):
        frame._aviso_cuenta = ""
        return
    directo = ""
    if frame.sesion.es_tiktok:
        directo = frame.sesion.usuario_tiktok
    elif chat_adicional.activo():
        directo = chat_adicional.usuario()
    if not directo:
        frame._aviso_cuenta = ""
        return
    cuenta = tiktok_sesion.usuario()
    if not cuenta:
        return
    marca = getattr(frame, "_aviso_cuenta", None)
    if (isinstance(marca, tuple) and len(marca) == 2
            and marca[0] is frame.sesion and marca[1] == directo):
        return
    frame._aviso_cuenta = (frame.sesion, directo)
    if (cuenta.strip().lstrip("@").lower()
            == directo.strip().lstrip("@").lower()):
        return
    _gui._snd.reproducir("aviso")
    # Traductores: aviso de cuenta distinta en el directo propio. {cuenta} y {directo} son usuarios de TikTok.
    _gui.anunciar(
        _("La sesión de TikTok es de {cuenta} y el directo es de "
          "{directo}. Tus mensajes van a salir con la cuenta {cuenta}.")
        .format(cuenta=cuenta, directo=directo))


def refrescar(frame):
    from guyrapu.ui import gui as _gui
    panel = getattr(frame, "_panel_redactar", None)
    if panel is not None:
        sesion = getattr(frame, "sesion", None)
        if getattr(frame, "_sesion_destino", sesion) is not sesion:
            panel.reiniciar_destino()
        frame._sesion_destino = sesion
        conectadas = _conectadas(frame)
        motivos = {red: motivo_red(frame, red) for red in conectadas}
        maximos = {}
        for red in conectadas:
            plataforma = plataformas.obtener(red)
            if plataforma is not None:
                maximos[red] = plataforma.maximo_chat
        redes = redes_actuales(frame)
        motivo_sin = ""
        if not redes and not getattr(frame, "_conectado", False):
            motivo_sin = _gui.redaccion.motivo_chat(
                False, False, False, True, True, False)
        panel.actualizar_redes(redes, motivos, maximos, motivo_sin)
    _revisar_cuenta(frame)
