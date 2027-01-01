# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Botones y comandos para mostrar u ocultar lo que se ve en el reproductor.

Armar y enlazar sus dos alternadores vive acá para que el reproductor, el
acomodo y la ventana principal no crezcan con esos controles.
"""

from __future__ import annotations

import wx

from guyrapu.core import config as _cfg, diagnostico, paths
from guyrapu.core.idioma import _
from guyrapu.player.busqueda_video import _ESTADOS_FINALES
from guyrapu.player.formatos_youtube import fuentes_de_vod
from guyrapu.ui import tema
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.tema import _T, _pintar

logger = diagnostico.obtener_logger(__name__)

CLAVE = "reproductor_solo_audio"


def etiqueta_alternador(visibles):
    """La acción completa: es lo que lee el lector de pantalla."""
    return (_("Ocultar botones del reproductor") if visibles
            else _("Mostrar botones del reproductor"))


def rotular_alternador(boton, visibles):
    """Rotula el botón; a la vista va corto, que entero no cabe en la columna."""
    boton.SetLabel(etiqueta_alternador(visibles))
    boton._rotulo_visible = (_("Ocultar botones") if visibles
                             else _("Mostrar botones"))


def etiqueta_video(solo_audio):
    return _("Mostrar vídeo") if solo_audio else _("Ocultar vídeo")


def rotular_video(boton, solo_audio):
    texto = etiqueta_video(solo_audio)
    boton.SetLabel(texto)
    boton.SetName(texto)
    boton._rotulo_visible = texto


def botones(rep):
    return (rep.btn_play, rep.btn_retro, rep.btn_avanz,
            rep.btn_stop, rep.btn_mute, rep.btn_fs)


def _botones_con_texto(rep, sizer):
    # El botón nativo suma el icono a su texto: de a dos por renglón se corta.
    for boton in botones(rep):
        boton.SetMinSize((-1, -1))
        boton.SetMaxSize((-1, -1))
        sizer.Add(boton, 0, wx.EXPAND | wx.BOTTOM, rep.FromDIP(4))


def poner_botones(rep, estrecho):
    d = rep.FromDIP
    sizer = rep._fila_botones
    for boton in botones(rep):
        contenedor = boton.GetContainingSizer()
        if contenedor is not None:
            contenedor.Detach(boton)
    sizer.Clear(False)
    if tema.ALTO_CONTRASTE:
        _botones_con_texto(rep, sizer)
        return
    if estrecho:
        filas = (botones(rep)[:3], botones(rep)[3:])
        for indice, fila in enumerate(filas):
            horizontal = wx.BoxSizer(wx.HORIZONTAL)
            for posicion, boton in enumerate(fila):
                horizontal.Add(boton, 0, wx.LEFT if posicion else 0, d(8))
            sizer.Add(horizontal, 0, wx.BOTTOM if indice == 0 else 0, d(8))
        return
    horizontal = wx.BoxSizer(wx.HORIZONTAL)
    for posicion, boton in enumerate(botones(rep)):
        horizontal.Add(boton, 0, wx.LEFT if posicion else 0, d(8))
    sizer.Add(horizontal, 0)


def _crear_boton(rep, etiqueta, nombre, tooltip):
    boton = wx.Button(rep, name=nombre, label=etiqueta)
    _pintar(boton, bg=_T.btn, fg=_T.btn_t)
    boton.SetToolTip(tooltip)
    return boton


def armar(rep):
    """Crea y enlaza los dos alternadores del final de la columna."""
    rep.btn_toggle_video = _crear_boton(
        rep, etiqueta_video(rep._solo_audio), "AlternarVideoReproductor",
        _("Muestra u oculta el vídeo del reproductor. También en el menú "
          "Reproductor."))
    rep.btn_toggle_botones = _crear_boton(
        rep, etiqueta_alternador(rep._botones_visibles),
        "AlternarBotonesReproductor",
        _("Muestra u oculta los botones de control del reproductor. También "
          "en el menú Reproductor. Los atajos funcionan estén o no visibles."))
    rotular_video(rep.btn_toggle_video, rep._solo_audio)
    rotular_alternador(rep.btn_toggle_botones, rep._botones_visibles)
    rep.btn_toggle_video.Bind(wx.EVT_BUTTON,
                              lambda e: alternar_video(rep))
    rep.btn_toggle_botones.Bind(wx.EVT_BUTTON,
                                lambda e: rep.alternar_botones())
    rep._fila_alternadores = wx.BoxSizer(wx.VERTICAL)
    try:
        rep._marco = rep.GetTopLevelParent()
    except Exception as error:
        logger.debug("no se pudo leer la ventana del reproductor: %s", error)
        rep._marco = None


def acomodar(rep, estrecho):
    """Los dos alternadores en un renglón, o apilados en la columna angosta."""
    sizer = getattr(rep, "_fila_alternadores", None)
    video = getattr(rep, "btn_toggle_video", None)
    botones = getattr(rep, "btn_toggle_botones", None)
    if sizer is None or video is None or botones is None:
        return
    d = rep.FromDIP
    for boton in (video, botones):
        contenedor = boton.GetContainingSizer()
        if contenedor is not None:
            contenedor.Detach(boton)
    sizer.Clear(False)
    if estrecho or tema.ALTO_CONTRASTE:
        sizer.Add(video, 0, wx.BOTTOM, d(8))
        sizer.Add(botones, 0)
        return
    horizontal = wx.BoxSizer(wx.HORIZONTAL)
    horizontal.Add(video, 0)
    horizontal.Add(botones, 0, wx.LEFT, d(8))
    sizer.Add(horizontal, 0)


def _ruta_config():
    try:
        from guyrapu.ui import gui
        if getattr(gui, "RUTA_CONFIG", None):
            return gui.RUTA_CONFIG
    except Exception as error:
        logger.debug("no se pudo leer la ruta de config.ini: %s", error)
    return paths.config_ini()


def _casilla(rep):
    marco = getattr(rep, "_marco", None)
    return getattr(marco, "mi_rep_video", None)


def actualizar_controles(rep):
    boton = getattr(rep, "btn_toggle_video", None)
    if boton is not None:
        rotular_video(boton, getattr(rep, "_solo_audio", True))
    casilla = _casilla(rep)
    if casilla is not None:
        try:
            casilla.Check(not bool(getattr(rep, "_solo_audio", True)))
        except Exception as error:
            logger.debug("no se pudo marcar la casilla del vídeo: %s", error)


def fijar_solo_audio(rep, solo_audio):
    rep._solo_audio = bool(solo_audio)
    actualizar_controles(rep)


def _guardar_solo_audio(rep):
    valor = bool(rep._solo_audio)
    configuracion = getattr(rep, "_config", None)
    if isinstance(configuracion, dict):
        configuracion[CLAVE] = valor
    marco = getattr(rep, "_marco", None)
    de_marco = getattr(marco, "_config", None) if marco is not None else None
    if isinstance(de_marco, dict) and de_marco is not configuracion:
        de_marco[CLAVE] = valor
    _cfg.guardar_opcion(_ruta_config(), "ui", CLAVE,
                        "true" if valor else "false")


def _sin_medio_en_marcha(rep):
    if bool(getattr(rep, "_cargando", False)):
        return False
    estado_relevo = getattr(rep, "_estado_relevo", None)
    if getattr(estado_relevo, "vod_destino_en_pausa", None) is not None:
        return False
    try:
        estado = str(rep._estado_vlc_actual()).lower()
    except Exception as error:
        logger.debug("no se pudo leer el estado del reproductor: %s", error)
        return False
    return estado in _ESTADOS_FINALES


def _hay_medio(rep):
    if _sin_medio_en_marcha(rep):
        return False
    if getattr(rep, "_url_flujo", ""):
        return (getattr(rep, "_player", None) is not None
                or bool(getattr(rep, "_intencion_reproducir", False)))
    info = getattr(rep, "_info", None)
    return bool(getattr(rep, "_video_id", "")) and isinstance(info, dict)


def _esta_en_pausa(rep):
    if not bool(getattr(rep, "_intencion_reproducir", True)):
        return True
    try:
        return str(rep._estado_vlc_actual()).lower() == "paused"
    except Exception as error:
        logger.debug("no se pudo leer el estado del reproductor: %s", error)
        return False


def _posicion(rep):
    bus = getattr(rep, "_estado_busqueda", None)
    confirmada = getattr(bus, "confirmada", None) if bus is not None else None
    if (isinstance(confirmada, int) and not isinstance(confirmada, bool)
            and confirmada > 0):
        return confirmada
    try:
        crudo = rep._lectura_cruda()
        if isinstance(crudo, int) and not isinstance(crudo, bool) and crudo > 0:
            return crudo
    except Exception as error:
        logger.debug("no se pudo leer la posición del reproductor: %s", error)
    pos = getattr(rep, "_pos_ms", 0)
    return int(pos) if isinstance(pos, int) and not isinstance(pos, bool) else 0


def _relevo_vod(rep):
    info = getattr(rep, "_info", None)
    if not isinstance(info, dict) or info.get("is_live"):
        return None
    url, slave = fuentes_de_vod(
        info, getattr(rep, "_calidad_sel", None),
        bool(getattr(rep, "_solo_audio", False)))
    return (url, slave) if url and slave else None


def _pausar_ui(rep, posicion):
    posicion = int(posicion)
    rep._intencion_reproducir = False
    rep._cargando = False
    if hasattr(rep, "_estado_inicio"):
        rep._estado_inicio.cancelar()
    rep._mostrar_pausa(False)
    bus = getattr(rep, "_estado_busqueda", None)
    if bus is not None:
        bus.confirmada = posicion
    rep._marcar_destino(posicion, anunciar_usuario=False)
    bus = getattr(rep, "_estado_busqueda", None)
    if bus is not None:
        bus.confirmada = posicion
        bus.cancelar()
    try:
        rep._timer.Stop()
    except Exception as error:
        logger.debug("no se pudo detener el timer en pausa: %s", error)
    rep._fijar_estado(_("Pausa"))


def _dejar_relevo_en_pausa(rep, url, slave, posicion, gen):
    # En pausa no se reabre el relevo: _toggle_play lo reabre desde este
    # destino al reanudar, como ya hace _ir_a con un salto en pausa.
    rep._cancelar_busqueda()
    rep._tiene_esclavo = False
    rep._cache_video.local = False
    estado = rep._estado_relevo
    estado.vod_por_relevo = True
    estado.fuentes = (url, slave)
    estado.vod_destino_en_pausa = int(posicion)
    estado.ventana = None
    _pausar_ui(rep, posicion)
    if not getattr(rep, "_solo_audio", False):
        video_id = getattr(rep, "_video_id", "")
        if video_id and hasattr(rep, "_descargar_video_cache"):
            rep._descargar_video_cache(video_id, gen)


def _rearmar(rep):
    if not _hay_medio(rep):
        return
    pausado = _esta_en_pausa(rep)
    posicion = _posicion(rep)
    rep._gen = int(getattr(rep, "_gen", 0)) + 1
    gen = rep._gen
    if getattr(rep, "_url_flujo", ""):
        if pausado:
            rep._reproducir_flujo(False)
        else:
            rep._reproducir_flujo()
        return
    info = getattr(rep, "_info", None)
    if bool(info.get("is_live")):
        rep._reproducir_calidad(getattr(rep, "_calidad_sel", None),
                                reproducir=not pausado)
        return
    if pausado:
        relevo = _relevo_vod(rep)
        if relevo is not None:
            _dejar_relevo_en_pausa(rep, relevo[0], relevo[1], posicion, gen)
            return
    rep._inicio_rearme_ms = posicion
    try:
        rep._reproducir_calidad(getattr(rep, "_calidad_sel", None),
                                reproducir=not pausado)
    finally:
        rep._inicio_rearme_ms = None
    if (not getattr(rep, "_cargando", False)
            and getattr(rep, "_player", None) is not None):
        if pausado:
            # VLC ignora set_time sin play y en pausa informa tiempo 0:
            # arrancar, situar y pausar, como en _cache_video_lista.
            rep._player.play()
            rep._player.set_time(posicion)
            rep._player.set_pause(1)
            _pausar_ui(rep, posicion)
        else:
            rep._player.set_time(posicion)
    if not getattr(rep, "_solo_audio", False):
        video_id = getattr(rep, "_video_id", "")
        if video_id and hasattr(rep, "_descargar_video_cache"):
            rep._descargar_video_cache(video_id, gen)


def alternar_video(rep):
    """Cambia el vídeo visible u oculto, lo guarda y rearma lo que está en marcha."""
    rep._solo_audio = not bool(rep._solo_audio)
    _guardar_solo_audio(rep)
    actualizar_controles(rep)
    anunciar(_("Vídeo oculto") if rep._solo_audio else _("Vídeo visible"))
    _rearmar(rep)


def alternar_video_rep(frame):
    panel = getattr(frame, "_rep_panel", None)
    if panel is not None:
        alternar_video(panel)


def alternar_botones_rep(frame):
    panel = getattr(frame, "_rep_panel", None)
    if panel is None:
        return
    try:
        panel.alternar_botones()
    except Exception as error:
        logger.debug("alternar botones reproductor: %s", error)


def sincronizar_botones(frame, visibles):
    try:
        frame.mi_rep_botones.Check(bool(visibles))
    except Exception as error:
        logger.debug("no se pudo marcar la casilla: %s", error)
    configuracion = getattr(frame, "_config", None)
    if isinstance(configuracion, dict):
        configuracion["mostrar_botones_reproductor"] = bool(visibles)
    _cfg.guardar_opcion(_ruta_config(), "ui", "mostrar_botones_reproductor",
                        "true" if visibles else "false")
