# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Abrir el cuadro Fondo de la cámara desde la pestaña Escena.

Lee el estado de la cámara en OBS, abre el cuadro puro, aplica lo elegido en
un hilo, instala el complemento con la ventana de espera común y anuncia el
resultado. La pestaña solo llama a `abrir`.
"""

from __future__ import annotations

import threading

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.obs import complemento_fondo, fondo_camara, fondo_opciones
from guyrapu.ui import escena_fondo_dialogo
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.ventana_espera import VentanaEspera

logger = diagnostico.obtener_logger(__name__)


class _Cliente:
    """Adapta el `_pedir` del gestor a lo que `fondo_camara` espera."""

    def __init__(self, pedir):
        self._pedir = pedir

    def pedir(self, tipo, datos=None, parada=None):
        return self._pedir(tipo, datos, parada)


def _tipos_disponibles(cliente):
    return cliente.pedir("GetSourceFilterKindList").get(
        "sourceFilterKinds", ()) or ()


def abrir(pagina, fila):
    """Lee el estado de la cámara y abre el cuadro del fondo."""
    if fila is None:
        return
    if not pagina._operaciones.puede_correr():
        return
    camara = fila.nombre
    pagina._operaciones.en_hilo(
        lambda: _leer(pagina, camara),
        lambda datos: _listo(pagina, camara, datos))


def _leer(pagina, camara):
    cliente = _Cliente(pagina._gestor._pedir)
    estado = fondo_camara.estado(cliente, camara)
    _medida, frase = fondo_camara.medir(cliente, camara)
    return (estado, frase, _tipos_disponibles(cliente),
            complemento_fondo.estado().instalado)


def _listo(pagina, camara, datos):
    if pagina._operaciones.cerrando:
        return
    estado, frase, tipos, instalado = datos
    elegido = escena_fondo_dialogo.pedir_fondo(
        pagina, camara, estado, frase, tipos, instalado,
        al_instalar=lambda dialogo: _instalar(dialogo))
    pagina.lst_fuentes.SetFocus()
    if elegido is None:
        return
    if pagina._operaciones.en_vuelo:
        return
    pagina._operaciones.en_hilo(
        lambda: _aplicar(pagina, camara, elegido),
        lambda aplicado: _aplicado(pagina, camara, elegido, aplicado))


def _aplicar(pagina, camara, elegido):
    cliente = _Cliente(pagina._gestor._pedir)
    fondo_camara.aplicar(
        cliente, camara, elegido.modo, elegido.archivo or None,
        elegido.forma, elegido.intensidad)
    _estado, frase = fondo_camara.medir_con_espera(cliente, camara, elegido.modo)
    return frase


def _aplicado(pagina, camara, elegido, frase):
    if pagina._operaciones.cerrando:
        return
    pagina.lst_fuentes.SetFocus()
    anunciar(_("Fondo de {camara}: {resumen}. {frase}").format(
        camara=camara, resumen=fondo_opciones.resumen(elegido), frase=frase))


def _instalar(dialogo):
    """Instala el complemento con la ventana de espera y devuelve si quedó."""
    parada = threading.Event()
    progreso = VentanaEspera(
        dialogo, _("Instalando el complemento de IA"),
        _("Descargando el complemento de IA…"), parada)
    resultado = {}

    def aviso(porcentaje):
        texto = (_("Descargando el complemento de IA: {porcentaje} por "
                   "ciento.").format(porcentaje=porcentaje)
                 if porcentaje is not None else
                 _("Descargando el complemento de IA…"))
        wx.CallAfter(progreso.estado, texto)

    def trabajo():
        try:
            return complemento_fondo.instalar(
                aviso=aviso, cancelar=parada.is_set)
        except Exception as error:
            logger.warning("no se pudo instalar el complemento: %s", error)
            return error

    def terminado(valor):
        resultado["valor"] = valor
        if isinstance(valor, Exception):
            texto, error = _("No se pudo instalar el complemento."), True
        else:
            texto, error = valor.frase, not valor.correcta
        try:
            progreso.terminar(texto, error=error)
            progreso.EndModal(wx.ID_OK)
        except RuntimeError:
            anunciar(texto)

    def lanzar():
        wx.CallAfter(terminado, trabajo())

    try:
        diagnostico.crear_hilo(lanzar, "InstalarComplemento").start()
        progreso.ShowModal()
    finally:
        progreso.Destroy()
    valor = resultado.get("valor")
    return bool(not isinstance(valor, Exception) and valor is not None
                and valor.correcta and not valor.cancelada)
