# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Preferencias aplicadas en caliente sin reabrir la app.

Los cuerpos de estas funciones son el antiguo
`VentanaPrincipal._aplicar_preferencias_en_caliente`, partido por lo que aplica
cada una (voz, interfaz y vista, reproductor, música). En la clase queda un
delegado de una línea. Los nombres que las pruebas reemplazan en el módulo
`gui` (`anunciar`, `wx`, `parsear_atajos`, `escala_voz`) se acceden por el
módulo en el momento de la llamada, nunca con un `from` directo.
"""

from __future__ import annotations

import configparser

from guyrapu.core import config as cfg
from guyrapu.core import config_mcp
from guyrapu.core import diagnostico
from guyrapu.core import catalogo_ajustes
from guyrapu.core import ajuste
from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.ui import barra_escondida
from guyrapu.ui import encuadre_camara
from guyrapu.ui import guy_en_la_app
from guyrapu.ui import tema


logger = diagnostico.obtener_logger(__name__)

# Cuántos cuadros de Preferencias hay abiertos: con alguno, la IA no cambia
# ajustes, porque lo que el usuario tiene sin guardar se pisaría.
_abiertas = 0

# Claves que no se cargan en la config en memoria y se leen de su fuente.
_DE_CONFIG_MCP = {
    "mcp_activo": config_mcp.activo,
    "mcp_solo_mirar": config_mcp.solo_mirar,
    "mcp_fuentes_en_vivo": config_mcp.fuentes_en_vivo,
    "mcp_avisos": config_mcp.avisos,
}


def marcar_preferencias(abierto):
    """Suma o resta un cuadro de Preferencias abierto."""
    global _abiertas
    _abiertas = max(0, _abiertas + (1 if abierto else -1))


def preferencias_abiertas():
    return _abiertas > 0


def leer_ajuste(frame, entrada):
    """El valor que se muestra, en la escala de Preferencias."""
    if entrada.en_memoria in frame._config:
        return catalogo_ajustes.mostrado_desde_memoria(
            entrada, frame._config[entrada.en_memoria])
    leer = _DE_CONFIG_MCP.get(entrada.en_memoria)
    if leer is not None:
        return catalogo_ajustes.mostrado_desde_memoria(entrada, leer())
    texto = _texto_del_ini(entrada)
    if texto is not None:
        try:
            memoria = catalogo_ajustes.memoria_desde_ini(entrada, texto)
        except (TypeError, ValueError):
            return catalogo_ajustes.fabrica(entrada)
        return catalogo_ajustes.mostrado_desde_memoria(entrada, memoria)
    return catalogo_ajustes.fabrica(entrada)


def _texto_del_ini(entrada):
    """El texto de la sección y la clave de la entrada en config.ini, o None."""
    parser = configparser.ConfigParser(
        interpolation=None, default_section="__none__")
    try:
        parser.read(paths.config_ini(), encoding="utf-8")
    except (configparser.Error, OSError, UnicodeError):
        return None
    return parser.get(entrada.seccion, entrada.clave, fallback=None)


def fuentes_del_momento(frame, entrada):
    """Las opciones de una fuente del momento, resueltas sin tocar la red."""
    from guyrapu.ai import ajustes_ia
    from guyrapu.ai import fuentes_ia
    if entrada.fuente == ajuste.FUENTE_DISENOS_CHAT:
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat, disenos_chat_propios
        propios = disenos_chat_propios.cargar(
            rutas_escena.disenos_chat_propios())
        return [diseno.clave for diseno in disenos_chat.todos(propios)]
    if entrada.fuente == ajuste.FUENTE_PROVEEDORES_IA:
        return fuentes_ia.proveedores()
    if entrada.fuente == ajuste.FUENTE_MODELOS_IA:
        actuales = ajustes_ia.leer(paths.config_ini())
        return fuentes_ia.modelos(actuales.proveedor, actuales.solo_gratis)
    from guyrapu.voice import motores, proveedores
    if entrada.fuente == catalogo_ajustes.FUENTE_MOTORES_PRINCIPAL:
        return [m for m in motores.MOTORES
                if not proveedores.es_de_nube(m)]
    if entrada.fuente == catalogo_ajustes.FUENTE_MOTORES_SECUNDARIA:
        return [""] + [m for m in motores.MOTORES
                       if not proveedores.es_de_nube(m)]
    voces = list(getattr(frame, "_voces_menu", []))
    if entrada.fuente == catalogo_ajustes.FUENTE_VOCES_PRINCIPAL:
        return voces
    if entrada.fuente == catalogo_ajustes.FUENTE_VOCES_SECUNDARIA:
        motor = frame._config.get("motor_secundaria") or ""
        return [""] + (motores.listar_voces(motor) if motor else voces)
    return []


def aplicar_ajuste(frame, entrada, texto):
    """Cambia un ajuste suelto como Guardar de Preferencias.

    Escribe la clave en config.ini, actualiza la config en memoria y aplica en
    caliente sin anunciar: el aviso lo da quien pidió el cambio. Devuelve el
    valor anterior en la escala que se muestra.
    """
    anterior = leer_ajuste(frame, entrada)
    if not cfg.guardar_opciones(
            paths.config_ini(),
            [(entrada.seccion, entrada.clave, texto)]):
        raise ValueError("Guyrapu could not save config.ini.")
    frame._config[entrada.en_memoria] = catalogo_ajustes.memoria_desde_ini(
        entrada, texto)
    aplicar_cambios(frame, anunciar=False)
    return anterior


def aplicar_en_caliente(frame):
    """Aplica lo guardado en Preferencias y anuncia que se aplicó."""
    aplicar_cambios(frame)
    from guyrapu.ui import gui as _gui
    _gui.anunciar(_("Preferencias aplicadas"))


def aplicar_cambios(frame, anunciar=True):
    """Aplica en caliente la config en memoria, sin anunciar salvo cambios de voz."""
    voces_actuales = _reconstruir_atajos_y_menu(frame)
    _aplicar_voz(frame, voces_actuales, anunciar)
    _aplicar_ajustes_de_voz(frame)
    _aplicar_interfaz_y_vista(frame)
    encuadre_camara.aplicar_preferencia(frame)
    _aplicar_reproductor(frame)
    _aplicar_musica(frame)
    _aplicar_recientes(frame)
    _aplicar_camara_atajos(frame)
    _aplicar_escena_atajos(frame)
    _aplicar_diseno_chat(frame)
    _aplicar_guy(frame)
    from guyrapu.ui import gui_mcp
    gui_mcp.sincronizar(frame)
    frame._actualizar_vigilante_obs()


def _reconstruir_atajos_y_menu(frame):
    from guyrapu.ui import gui as _gui
    # Reconstruir atajos y menú por si cambiaron las teclas.
    frame._atajos = _gui.parsear_atajos(frame._config.get("atajos_raw", {}))
    voces_actuales = getattr(frame, "_voces_menu", [])
    frame._build_menubar()
    return voces_actuales


def _aplicar_voz(frame, voces_actuales, anunciar=True):
    from guyrapu.ui import gui as _gui
    from guyrapu.voice import proveedores
    # Preferencias puede haber cambiado el motor o la voz: aplicarlo en
    # caliente. Con el motor nuevo hay que repoblar la lista de voces.
    try:
        motor_cfg = frame._config.get("motor") or proveedores.PREDETERMINADO
        motor_actual = frame._worker.motor_activo() or ""
        cambia_salida = (proveedores.es_local(motor_cfg)
                         and (frame._config.get("salida_voz") or "")
                         != (frame._worker.salida_voz or ""))
        voz_cfg = frame._config.get("voz")
        voz_fuera = (bool(voces_actuales) and bool(voz_cfg)
                     and _gui.escala_voz.resolver_voz(
                         voz_cfg, voces_actuales) is None)
        if motor_cfg != motor_actual or cambia_salida or voz_fuera:
            _recrear_motor(frame, motor_cfg,
                           anunciar and motor_cfg != motor_actual)
        else:
            # Restaurar la lista de voces tras reconstruir (con lista vacía,
            # poblar_voces repone el nombre «—»).
            frame.poblar_voces(voces_actuales, frame._voz_idx)
            if voces_actuales:
                # Preferencias puede haber cambiado la voz: aplicarla.
                idx_cfg = _gui.escala_voz.resolver_voz(
                    frame._config.get("voz"), voces_actuales)
                if idx_cfg is not None and idx_cfg != frame._voz_idx:
                    if anunciar:
                        frame._aplicar_voz(idx_cfg)
                    else:
                        frame._worker.cambiar_voz(idx_cfg)
                        frame._voz_idx = idx_cfg
                        frame._voz_nombre = voces_actuales[idx_cfg]
                        frame._config["voz"] = frame._voz_nombre
    except Exception as exc:
        logger.debug("aplicar voz desde preferencias: %s", exc)


def _recrear_motor(frame, motor_cfg, anunciar=True):
    from guyrapu.ui import gui as _gui
    from guyrapu.voice import motores
    voces_nuevas = motores.listar_voces(motor_cfg)
    idx_nuevo = _gui.escala_voz.resolver_voz(
        frame._config.get("voz"), voces_nuevas)
    frame.poblar_voces(voces_nuevas, 0 if idx_nuevo is None else idx_nuevo)
    frame._worker.cambiar_motor(motor_cfg, frame._config.get("voz"))
    if anunciar:
        _gui.anunciar(_("Motor de voz: {nombre}").format(
            nombre=_(motores.NOMBRES.get(motor_cfg, motor_cfg))))


def recargar_motor(frame):
    """Reabre el mismo motor al cambiar las voces de Windows."""
    from guyrapu.ui import gui as _gui
    from guyrapu.voice import motores
    from guyrapu.voice import proveedores
    motor_cfg = frame._config.get("motor") or proveedores.PREDETERMINADO
    voces_nuevas = motores.listar_voces(motor_cfg)
    idx_nuevo = _gui.escala_voz.resolver_voz(
        frame._config.get("voz"), voces_nuevas)
    frame.poblar_voces(voces_nuevas, 0 if idx_nuevo is None else idx_nuevo)
    frame._worker.cambiar_motor(motor_cfg, frame._config.get("voz"))
    if idx_nuevo is None and voces_nuevas:
        frame._aplicar_voz(0)


def _aplicar_ajustes_de_voz(frame):
    from guyrapu.ui import gui as _gui
    # Velocidad, volumen y tono absolutos: solo si cambiaron, sin anunciar.
    try:
        vel_cfg = _gui.escala_voz.ajustar_velocidad(
            int(frame._config.get("velocidad_voz", _gui.escala_voz.VELOCIDAD_NORMAL)), 0)
        if vel_cfg != frame._worker.get_rate():
            frame._worker.fijar_rate(vel_cfg)
        _fijar_volumen_y_tono(frame)
        # ElevenLabs: tope, «solo lo importante» y voz de respaldo también
        # se aplican en caliente (el worker los lee solo al crearse).
        frame._worker.configurar_elevenlabs(
            int(frame._config.get("elevenlabs_tope", 0) or 0),
            bool(frame._config.get("elevenlabs_solo_importantes", False)),
            frame._config.get("voz_respaldo") or "")
        frame._worker.configurar_voz_secundaria(
            frame._config.get("voz_secundaria") or "",
            max(0, min(100, int(frame._config.get(
                "velocidad_secundaria",
                _gui.escala_voz.VELOCIDAD_NORMAL)))),
            max(0.0, min(1.0, float(frame._config.get(
                "volumen_secundaria", 1.0)))),
            frame._config.get("voz_respaldo_secundaria") or "",
            frame._config.get("motor_secundaria") or "")
    except Exception as exc:
        logger.debug("aplicar ajustes de voz desde preferencias: %s", exc)


def _fijar_volumen_y_tono(frame):
    # Volumen y tono absolutos: solo si cambiaron, sin anunciar.
    vol_cfg = max(0, min(100, int(round(
        float(frame._config.get("volumen", 1.0)) * 100))))
    if vol_cfg != frame._worker.get_volume():
        frame._worker.fijar_volumen_pct(vol_cfg)
    tono_cfg = max(0, min(100, int(frame._config.get("tono", 50))))
    if tono_cfg != frame._worker.get_tono():
        frame._worker.fijar_tono(tono_cfg)


def _aplicar_interfaz_y_vista(frame):
    frame._chat_acciones._marcar_filtro()
    frame._sincronizar_checks()
    try:
        frame.mi_avisos_sobrecarga.Check(
            bool(frame._config.get("avisar_sobrecarga", True)))
    except Exception as exc:
        logger.debug("aplicar aviso de sobrecarga desde preferencias: %s", exc, exc_info=True)
    # Reconstruir la lista por si cambió "quitar emojis" o el filtro.
    frame.chat_vivo.reconstruir()
    # Restaurar estado de los items de conexión y del envío al chat tras
    # reconstruir el menú.
    frame._set_conectado_ui(frame._conectado)
    frame._actualizar_estado_online()
    # Tamaño de fuente del chat.
    try:
        pt = int(frame._config.get("tamanio_fuente_chat", 12))
        tema.poner_fuente_de_lista(frame.lb_chat, pt)
    except Exception as exc:
        logger.debug("aplicar fuente del chat desde preferencias: %s", exc, exc_info=True)
    # Panel de información del vídeo: mostrar u ocultar la pestaña.
    try:
        frame.set_metadatos_visible(bool(frame._config.get("mostrar_metadatos", True)))
    except Exception as exc:
        logger.debug("aplicar visibilidad de metadatos desde preferencias: %s", exc, exc_info=True)
    barra_escondida.fijar(
        frame, bool(frame._config.get("barra_de_menus_fija", False)))
    if not bool(frame._config.get("avisos_pantalla", True)):
        from guyrapu.ui import aviso_visible
        aviso_visible.ocultar_todo()


def _aplicar_reproductor(frame):
    # Botones del reproductor: aplicar la preferencia al panel (que a su vez
    # sincroniza la casilla del menú vía on_botones_toggle).
    try:
        frame._rep_panel.set_botones_visibles(
            bool(frame._config.get("mostrar_botones_reproductor", True)))
        frame._rep_panel.set_solo_audio(
            bool(frame._config.get("reproductor_solo_audio", False)))
    except Exception as exc:
        logger.debug("aplicar botones del reproductor desde preferencias: %s", exc, exc_info=True)


def _aplicar_musica(frame):
    try:
        from guyrapu.music import atenuacion
        atenuacion.aplicar(frame._config)
        frame._musica.aplicar_preferencias()
    except Exception as exc:
        logger.debug("aplicar música desde preferencias: %s", exc, exc_info=True)


def _aplicar_recientes(frame):
    try:
        frame._recientes.aplicar_preferencias()
    except Exception as exc:
        logger.debug("aplicar recientes desde preferencias: %s", exc, exc_info=True)


def _aplicar_camara_atajos(frame):
    try:
        camara_atajos = getattr(frame, "_camara_atajos", None)
        if camara_atajos is not None:
            camara_atajos.aplicar_preferencias()
    except Exception as exc:
        logger.debug("aplicar atajos de cámara desde preferencias: %s", exc,
                     exc_info=True)


def _aplicar_escena_atajos(frame):
    try:
        escena_atajos = getattr(frame, "_escena_atajos", None)
        if escena_atajos is not None:
            escena_atajos.aplicar_preferencias()
    except Exception as exc:
        logger.debug("aplicar atajos de escena desde preferencias: %s", exc,
                     exc_info=True)


def _aplicar_diseno_chat(frame):
    from guyrapu.obs import overlay_servidor
    overlay_servidor.cambiar_diseno(frame._config.get("overlay_diseno_chat"))


def _aplicar_guy(frame):
    riel = getattr(frame, "_riel", None)
    if riel is not None:
        riel.aplicar_opciones(
            guy_en_la_app.opciones_desde_config(frame._config))
