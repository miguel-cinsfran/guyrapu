# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Enciende y apaga el canal local de las aplicaciones de IA.

Una sola razón para cambiar: cómo se ata el canal a la ventana y cómo se
pasa cada pedido al hilo de la interfaz. No dibuja nada.
"""

from __future__ import annotations

import threading
import time
from functools import partial
from types import SimpleNamespace

import wx

from guyrapu.core import config
from guyrapu.core import config_mcp
from guyrapu.core import idioma
from guyrapu.core import paths
from guyrapu.core import sonidos_ini
from guyrapu.core.eventos_sonido import EVENTOS
from guyrapu.core.idioma import _
from guyrapu.mcp import atender
from guyrapu.mcp import herramientas
from guyrapu.mcp import puerta
from guyrapu.mcp.canal import Canal
from guyrapu.ui import comando_interaccion
from guyrapu.ui import encuesta_en_vivo
from guyrapu.ui.accesibilidad import anunciar_con_sonido
from guyrapu.voice import sound_player as _snd


def _primera_linea(error):
    lineas = str(error).splitlines()
    return lineas[0] if lineas else repr(error)


def encender(frame):
    """Empieza a escuchar a la IA si la configuración lo permite."""
    if not config_mcp.activo():
        return
    clave = puerta.nueva_clave()
    canal = Canal(partial(_despachar, frame=frame), clave)
    try:
        puerto = canal.iniciar()
        puerta.escribir(puerto, clave)
    except OSError as error:
        canal.detener()
        anunciar_con_sonido(
            _("No se pudo abrir la conexión para aplicaciones de IA: "
              "{motivo}.").format(motivo=_primera_linea(error)),
            "error")
        return
    frame._mcp = (canal, clave)


def apagar(frame):
    """Deja de escuchar y borra la puerta propia."""
    estado = vars(frame).get("_mcp")
    if estado is None:
        return
    canal, clave = estado
    canal.detener()
    puerta.borrar_si_es(clave)
    frame._mcp = None


def sincronizar(frame):
    """Abre o cierra el canal si `[mcp] activo` ya no coincide con su estado."""
    encendido = vars(frame).get("_mcp") is not None
    if config_mcp.activo():
        if not encendido:
            encender(frame)
    elif encendido:
        apagar(frame)


def _en_hilo_de_trabajo(nombre):
    entrada = herramientas.buscar(nombre)
    return entrada is not None and \
        entrada.get("hilo") == herramientas.HILO_TRABAJO


def _avisar(frase):
    modo = config_mcp.avisos()
    if modo == "ninguno":
        return
    if modo == "sonido":
        _snd.reproducir("aviso")
        return
    anunciar_con_sonido(frase, "aviso")


def _leer_ajuste(frame, entrada):
    from guyrapu.ui import gui_aplicar_preferencias
    return gui_aplicar_preferencias.leer_ajuste(frame, entrada)


def _leer_config(frame):
    return frame._config


def _aplicar_ajuste(frame, entrada, texto):
    from guyrapu.ui import gui_aplicar_preferencias
    return gui_aplicar_preferencias.aplicar_ajuste(frame, entrada, texto)


def _preferencias_abiertas():
    from guyrapu.ui import gui_aplicar_preferencias
    return gui_aplicar_preferencias.preferencias_abiertas()


def _fuentes_del_momento(frame, entrada):
    from guyrapu.ui import gui_aplicar_preferencias
    return gui_aplicar_preferencias.fuentes_del_momento(frame, entrada)


def _voces_del_motor(motor):
    from guyrapu.voice import motores
    return motores.listar_voces(motor)


def _hay_clave_ia(proveedor):
    from guyrapu.ai import claves
    return claves.leer(proveedor) is not None


def _estado_sesion(frame):
    from guyrapu.capture import estado_sesion
    return estado_sesion.formatear_estado(
        frame._snapshot_sesion(), estado_sesion.COMPONENTES,
        "largo").splitlines()


def _leer_musica(frame):
    return frame._musica


def _leer_encuesta(frame):
    return SimpleNamespace(
        abierta=lambda: encuesta_en_vivo.abierta(frame),
        estado=lambda: encuesta_en_vivo.frase_estado(frame),
        motivo=lambda: encuesta_en_vivo.motivo_para_no_iniciar(frame),
        iniciar=lambda datos: encuesta_en_vivo.iniciar(frame, datos),
        cerrar=lambda: encuesta_en_vivo.cerrar(frame),
    )


def _recargar_programador(frame):
    comando_interaccion.recargar_programador(frame)


def _listas_leer(frame, lista):
    if lista == "sounds":
        callados = sonidos_ini.leer_silenciados(paths.sounds_ini())
        return set(EVENTOS) - callados
    from guyrapu.capture import componentes_estado
    return componentes_estado.activos(getattr(frame, "_config", None) or {})


def _aplicar_sonidos(cambios):
    ruta = paths.sounds_ini()
    callados = sonidos_ini.leer_silenciados(ruta)
    for clave, encendido in cambios.items():
        if encendido:
            callados.discard(clave)
        else:
            callados.add(clave)
    try:
        sonidos_ini.guardar_silenciados(ruta, callados, EVENTOS)
    except OSError as error:
        raise ValueError(f"Could not save sounds.ini: {error}") from None
    _snd.cargar(config.cargar_sonidos())


def _aplicar_estado(frame, cambios):
    pendientes = [("estado", clave, "true" if encendido else "false")
                  for clave, encendido in cambios.items()]
    if not config.guardar_opciones(paths.config_ini(), pendientes):
        raise ValueError("Guyrapu could not save config.ini.")
    from guyrapu.capture import componentes_estado
    activos = componentes_estado.activos(frame._config)
    for clave, encendido in cambios.items():
        if encendido:
            activos.add(clave)
        else:
            activos.discard(clave)
    frame._config["estado_toggles"] = activos


def _listas_aplicar(frame, lista, cambios):
    if lista == "sounds":
        _aplicar_sonidos(cambios)
    elif lista == "status_f2":
        _aplicar_estado(frame, cambios)


def _listas_acceso(frame):
    return SimpleNamespace(
        leer=partial(_listas_leer, frame),
        aplicar=partial(_listas_aplicar, frame),
    )


def _respuesta_de_espera(texto):
    return {"ok": False, "parts": [{"text": texto}]}


def _atender(pedido, plazo, frame=None):
    return atender.atender(
        pedido,
        {
            "version": config.APP_VERSION,
            "idioma": idioma.idioma_actual() or idioma.IDIOMA_ORIGINAL,
            "avisar": _avisar,
            "leer_ajuste": partial(_leer_ajuste, frame),
            "aplicar_ajuste": partial(_aplicar_ajuste, frame),
            "preferencias_abiertas": _preferencias_abiertas,
            "config": partial(_leer_config, frame),
            "fuentes_del_momento": partial(_fuentes_del_momento, frame),
            "voces_del_motor": _voces_del_motor,
            "hay_clave_ia": _hay_clave_ia,
            "estado_sesion": partial(_estado_sesion, frame),
            "musica": partial(_leer_musica, frame),
            "encuesta": partial(_leer_encuesta, frame),
            "interaccion_abierta": comando_interaccion.abierta,
            "recargar_programador": partial(_recargar_programador, frame),
            "listas": partial(_listas_acceso, frame),
        },
        solo_mirar=config_mcp.solo_mirar,
        plazo=plazo,
    )


def _despachar(pedido, plazo, frame=None):
    if _en_hilo_de_trabajo(pedido.get("tool")):
        return _atender(pedido, plazo, frame)
    resultado = {}
    listo = threading.Event()
    candado = threading.Lock()
    estado = {"empezado": False, "cancelado": False}

    def _correr():
        with candado:
            if estado["cancelado"] or time.monotonic() > plazo:
                estado["cancelado"] = True
                listo.set()
                return
            estado["empezado"] = True
        try:
            resultado["valor"] = _atender(pedido, plazo, frame)
        finally:
            listo.set()

    wx.CallAfter(_correr)
    restante = plazo - time.monotonic()
    if restante > 0 and listo.wait(restante):
        if "valor" in resultado:
            return resultado["valor"]
        return _respuesta_de_espera(atender.VENCIDO)
    with candado:
        empezado = estado["empezado"]
        if not empezado:
            estado["cancelado"] = True
    texto = atender.EN_CURSO if empezado else atender.VENCIDO
    return _respuesta_de_espera(texto)
