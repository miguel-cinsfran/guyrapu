# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Instalar y eliminar las voces naturales desde Administrar voces.

El aviso, la espera, el permiso de Windows y el recargado del motor van
acá; la descarga y la instalación las hace `naturales_windows` en un hilo.
"""

from __future__ import annotations

import threading

import wx

from guyrapu.core import (diagnostico, esperas, naturales_catalogo,
                          naturales_registro, naturales_windows,
                          ventana_al_frente, voces_disponibles)
from guyrapu.core.idioma import N_, _
from guyrapu.ui import confirmar, voces_cambiadas, voces_instalacion
from guyrapu.voice import sound_player as _snd

_TITULO_INSTALAR = N_("Instalar voces naturales")
_TITULO_ELIMINAR = N_("Eliminar voces naturales")
_AVISO = N_(
    "Las voces naturales son de Microsoft, pero se descargan del servidor "
    "de un tercero. Funcionan con un adaptador de otro autor. Pueden dejar "
    "de funcionar si Microsoft o ese autor cambian algo.")
_PESO_PERMISO = N_("Son {megas} MB y Windows va a pedir permiso una vez.")
_PESO = N_("Son {megas} MB.")
_TEXTO_DESCARGANDO = N_("Descargando las voces naturales.")
_TEXTO_ELIMINANDO = N_("Eliminando las voces naturales.")
_TEXTO_PERMISO = N_(
    "Windows va a pedir permiso para instalar las voces. Acéptalo para "
    "seguir.")
_TEXTO_ESPERA_PERMISO = N_(
    "Las voces están listas para instalarse. Vuelve a Guyrapu para dar el "
    "permiso.")
_TEXTO_USO = N_(
    "Para usarlas, elige el motor de voz Windows SAPI 5 en Preferencias, "
    "Voces.")
_NOMBRE_AVANCE = N_("las voces naturales")
_PASO_PERMISO = 0.05


class _Cancelado(Exception):
    """Se canceló la espera del permiso antes de pedirlo."""


def _voces(entradas):
    nombres = {voces_disponibles.nombre(entrada) for entrada in entradas}
    return [voz for voz in naturales_catalogo.VOCES
            if voz.nombre in nombres]


def _megas(entradas, falta_adaptador) -> int:
    faltan = [entrada for entrada in entradas
              if entrada.instalado is None]
    total = sum(voz.bytes for voz in _voces(faltan))
    if falta_adaptador:
        total += naturales_catalogo.ADAPTADOR.bytes
    return round(total / (1024 * 1024))


def _confirmar_instalar(padre, entradas) -> bool:
    falta_adaptador = naturales_registro.adaptador_registrado() is None
    plantilla = _PESO_PERMISO if falta_adaptador else _PESO
    peso = _(plantilla).format(
        megas=_megas(entradas, falta_adaptador))
    return confirmar.preguntar(
        padre, f"{_(_AVISO)} {peso}", _(_TITULO_INSTALAR), _("&Instalar"),
        _("&Cancelar"), predeterminado_si=False)


def _en_ui(funcion):
    hecho = threading.Event()

    def correr():
        try:
            funcion()
        finally:
            hecho.set()

    try:
        wx.CallAfter(correr)
    except Exception:
        return False
    hecho.wait()
    return True


def _mostrar_permiso(espera):
    espera.estado(_(_TEXTO_PERMISO))


def _mostrar_espera_permiso(espera):
    _snd.reproducir("aviso")
    espera.estado(_(_TEXTO_ESPERA_PERMISO))


def _al_pedir_permiso(espera, parada):
    if parada.is_set():
        raise _Cancelado()
    if ventana_al_frente.guyrapu_al_frente():
        _en_ui(lambda: _mostrar_permiso(espera))
        return
    _en_ui(lambda: _mostrar_espera_permiso(espera))
    esperas.esperar(
        ventana_al_frente.guyrapu_al_frente, bool,
        cadencia=esperas.Fija(_PASO_PERMISO), parada=parada)
    if parada.is_set():
        raise _Cancelado()


def _texto_final(resultado, con_uso):
    texto = resultado.frase
    if con_uso and resultado.correcta:
        texto = f"{texto} {_(_TEXTO_USO)}"
    if resultado.motivo == naturales_windows.CANCELADO:
        sonido = None
    elif resultado.correcta:
        sonido = "listo"
    else:
        sonido = "error"
    return texto, sonido


def _instalar_en_hilo(voces, parada, espera, al_preparar, al_progreso,
                      al_terminar, resultado):
    wx.CallAfter(al_preparar)

    def aviso(porcentaje):
        wx.CallAfter(al_progreso, porcentaje, _(_NOMBRE_AVANCE))

    try:
        salida = naturales_windows.instalar(
            voces, aviso=aviso, cancelar=parada.is_set,
            al_pedir_permiso=lambda: _al_pedir_permiso(espera, parada))
    except _Cancelado:
        salida = naturales_windows.Resultado(
            False, _("Instalación cancelada."), naturales_windows.CANCELADO)
    resultado.append(salida)
    texto, sonido = _texto_final(salida, con_uso=True)
    wx.CallAfter(al_terminar, texto, sonido)


def instalar(padre, entradas, crear_espera, poner_espera, al_progreso,
             al_preparar, al_terminar):
    """Avisa, instala las naturales elegidas en un hilo y recarga la voz."""
    if not _confirmar_instalar(padre, entradas):
        return None
    voces = _voces([entrada for entrada in entradas
                    if entrada.instalado is None])
    parada = threading.Event()
    titulo = _(_TITULO_INSTALAR)
    espera = crear_espera(titulo, _(_TEXTO_DESCARGANDO), parada)
    poner_espera(espera)
    resultado = []

    def trabajar():
        _instalar_en_hilo(
            voces, parada, espera, al_preparar, al_progreso, al_terminar,
            resultado)

    diagnostico.crear_hilo(trabajar, titulo).start()
    try:
        espera.ShowModal()
    finally:
        espera.Destroy()
        poner_espera(None)
    salida = resultado[0] if resultado else None
    if salida is not None and salida.correcta:
        voces_cambiadas.avisar(padre)
    return salida


def _quitar_en_hilo(voces, al_terminar, resultado):
    salida = naturales_windows.quitar(voces)
    resultado.append(salida)
    texto, sonido = _texto_final(salida, con_uso=False)
    wx.CallAfter(al_terminar, texto, sonido)


def eliminar(padre, entradas, indice, anunciar, error, al_cambiar):
    """Elimina las naturales elegidas con una sola confirmación y espera."""
    for entrada in entradas:
        if entrada.instalado is None:
            anunciar(_("{nombre} no está instalado.").format(
                nombre=voces_disponibles.nombre(entrada)))
            return False
    if not voces_instalacion.confirmar_eliminar(padre, entradas):
        return False
    voces = _voces(entradas)
    titulo = _(_TITULO_ELIMINAR)
    espera = padre._crear_espera(titulo, _(_TEXTO_ELIMINANDO), None)
    padre._poner_espera(espera)
    resultado = []

    def trabajar():
        _quitar_en_hilo(voces, padre._terminar_instalacion, resultado)

    diagnostico.crear_hilo(trabajar, titulo).start()
    try:
        espera.ShowModal()
    finally:
        espera.Destroy()
        padre._poner_espera(None)
    salida = resultado[0] if resultado else None
    if salida is None or not salida.correcta:
        return False
    al_cambiar(entradas[0], indice)
    voces_cambiadas.avisar(padre)
    return True
