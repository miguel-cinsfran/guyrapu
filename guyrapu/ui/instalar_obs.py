# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana que instala OBS y comprueba que responde.

El recorrido de la ventana y nada más: baja, pide permiso, instala, abre OBS
para comprobar que responde y ofrece crear los perfiles. La descarga y la
instalación las hace `obs_instalador` en un hilo; acá solo se muestra cada
etapa y se espera la respuesta de la persona.
"""

from __future__ import annotations

import threading

import wx

from guyrapu.core import diagnostico, ventana_al_frente
from guyrapu.core.idioma import N_, _
from guyrapu.downloads import ytdlp_actualizar
from guyrapu.obs import obs_cliente, obs_instalador, obs_lanzador
from guyrapu.ui.accesibilidad import anunciar, anunciar_con_sonido
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)

TITULO = N_("Instalar OBS")
# Traductores: {megas} es el peso de la descarga en megabytes.
TEXTO_INICIAL = N_(
    "OBS no está instalado. Guyrapu lo descarga de su sitio oficial, lo "
    "instala y lo deja configurado. La descarga pesa {megas} MB y Windows "
    "va a pedir permiso una vez.")
TEXTO_YA_INSTALADO = N_("OBS ya está instalado.")
TEXTO_DESCARGANDO = N_("Descargando OBS.")
# Traductores: {porcentaje} es el avance de 0 a 100.
TEXTO_AVANCE = N_("Descargando OBS: {porcentaje} por ciento")
TEXTO_PERMISO = N_("Windows va a pedir permiso para instalar OBS. Acéptalo "
                   "para seguir.")
TEXTO_ESPERA_PERMISO = N_("OBS está listo para instalarse. Falta tu "
                          "permiso.")
TEXTO_INSTALANDO = N_("Instalando OBS. Puede tardar unos minutos.")
# El servidor de OBS escucha en todas las redes y Windows pregunta la primera
# vez que se abre. Guyrapu se conecta desde el mismo equipo y no lo necesita.
TEXTO_COMPROBANDO = N_(
    "Abriendo OBS para comprobar que responde. Si Windows pregunta si "
    "permites que las redes accedan a OBS, elige Cancelar: Guyrapu no lo "
    "necesita.")
TEXTO_LISTO = N_("OBS está instalado y responde. Falta crear los perfiles, "
                 "con la mejor configuración para este equipo.")
BOTON_INSTALAR = N_("&Instalar OBS")
BOTON_CREAR = N_("&Crear perfiles")
BOTON_CONTINUAR = N_("&Continuar")
BOTON_REINTENTAR = N_("&Reintentar")
CERRAR_AHORA_NO = N_("&Ahora no")
ERROR_AL_INSTALAR = N_("No se pudo instalar OBS. Vuelve a intentarlo.")


class _Cancelado(Exception):
    """Se cerró la ventana mientras se esperaba el permiso."""


def _enfocar(ventana) -> None:
    control = ventana.btn_accion if ventana.btn_accion.IsShown() else (
        ventana.btn_cerrar)
    try:
        control.SetFocus()
    except Exception as error:
        logger.debug("no se pudo enfocar el botón: %s", error)


def abrir(frame, empezar=False):
    """Abre la ventana de instalación o enfoca la que ya está abierta."""
    from guyrapu.ui.gui_actualizacion import DialogoActualizacion

    abierta = getattr(frame, "_ventana_instalar_obs", None)
    if abierta is not None and not abierta.cerrado:
        try:
            abierta.Raise()
        except Exception as error:
            logger.debug("no se pudo traer al frente la ventana: %s", error)
        _enfocar(abierta)
        return
    ventana = DialogoActualizacion(frame, _(TITULO), con_novedades=False)
    frame._ventana_instalar_obs = ventana
    ventana.etiqueta_cerrar(_(CERRAR_AHORA_NO))
    ventana.Show()
    flujo = _FlujoInstalar(frame, ventana)
    if obs_lanzador.ruta_obs():
        flujo.ya_instalado()
    elif empezar:
        flujo.empezar_descarga()
    else:
        flujo.preguntar()


class _FlujoInstalar:
    """El recorrido de la ventana: descarga, permiso, instalación y final."""

    def __init__(self, frame, ventana):
        self.frame = frame
        self.ventana = ventana
        self.ultimo_texto = None
        self._continuar = threading.Event()

    def preguntar(self):
        megas = round(obs_instalador.VERSION.bytes / (1024 * 1024))
        texto = _(TEXTO_INICIAL).format(megas=megas)
        self.ventana.estado(texto, None)
        self.ventana.ofrecer_accion(_(BOTON_INSTALAR), self.empezar_descarga)

    def ya_instalado(self):
        self.ventana.estado(_(TEXTO_YA_INSTALADO), None)
        self.ventana.ofrecer_accion(_(BOTON_CREAR), self.crear_perfiles)

    def empezar_descarga(self):
        self.ultimo_texto = None
        self._continuar.clear()
        self.ventana.quitar_accion()
        self.ventana.estado(_(TEXTO_DESCARGANDO))
        diagnostico.crear_hilo(
            self._esperar_instalador, "InstalarObs").start()

    def _esperar_instalador(self):
        try:
            resultado = obs_instalador.instalar(
                aviso=self._aviso,
                cancelar=self.ventana.cancelado.is_set,
                al_pedir_permiso=self._al_pedir_permiso)
        except _Cancelado:
            return
        except Exception as error:
            logger.warning("instalador de OBS: %s", error)
            resultado = obs_instalador.Resultado(
                False, _(ERROR_AL_INSTALAR), obs_instalador.FALLO)
        if self.ventana.cerrado:
            self._decir_sin_ventana(resultado)
            return
        self.ventana.en_hilo_principal(self._tras_instalar, resultado)

    @staticmethod
    def _decir_sin_ventana(resultado):
        if resultado.motivo == obs_instalador.CANCELADO:
            return
        anunciar_con_sonido(
            resultado.frase, "listo" if resultado.correcta else "error")

    def _tras_instalar(self, resultado):
        if resultado.correcta:
            self._lanzar_comprobacion()
            return
        self.ventana.progreso(0)
        sonido = (None if resultado.motivo == obs_instalador.CANCELADO
                  else "error")
        self.ventana.estado(resultado.frase, sonido)
        self.ventana.ofrecer_accion(
            _(BOTON_REINTENTAR), self.empezar_descarga)

    def _aviso(self, porcentaje):
        self.ventana.en_hilo_principal(
            self._actualizar_progreso, porcentaje)

    def _actualizar_progreso(self, porcentaje):
        self.ventana.progreso(porcentaje)
        if ytdlp_actualizar.debe_actualizar_texto_progreso(
                self.ultimo_texto, porcentaje):
            self.ultimo_texto = porcentaje
            self.ventana.avance(
                _(TEXTO_AVANCE).format(porcentaje=porcentaje))

    def _al_pedir_permiso(self):
        if ventana_al_frente.guyrapu_al_frente():
            if not self._en_ui(self._mostrar_permiso):
                raise _Cancelado()
        else:
            self._continuar.clear()
            if not self._en_ui(self._mostrar_espera_permiso):
                raise _Cancelado()
            self._esperar_continuar()
        self._en_ui(self._mostrar_instalando)

    def _esperar_continuar(self):
        while not self._continuar.wait(0.05):
            if self.ventana.cerrado or self.ventana.cancelado.is_set():
                raise _Cancelado()
        if self.ventana.cerrado:
            raise _Cancelado()

    def _en_ui(self, funcion):
        hecho = threading.Event()

        def correr():
            try:
                if not self.ventana.cerrado:
                    funcion()
            finally:
                hecho.set()

        try:
            wx.CallAfter(correr)
        except Exception as error:
            logger.debug("no se pudo avisar la interfaz: %s", error)
            return False
        hecho.wait()
        return not self.ventana.cerrado

    def _mostrar_permiso(self):
        self.ventana.quitar_accion()
        self.ventana.estado(_(TEXTO_PERMISO))

    def _mostrar_espera_permiso(self):
        self.ventana.quitar_accion()
        _snd.reproducir("aviso")
        self.ventana.estado(_(TEXTO_ESPERA_PERMISO), None)
        self.ventana.ofrecer_accion(
            _(BOTON_CONTINUAR), self._continuar.set)

    def _mostrar_instalando(self):
        self.ventana.quitar_accion()
        self.ventana.progreso(None)
        self.ventana.estado(_(TEXTO_INSTALANDO))

    def _lanzar_comprobacion(self):
        self.ventana.quitar_accion()
        self.ventana.progreso(None)
        self.ventana.estado(_(TEXTO_COMPROBANDO))
        diagnostico.crear_hilo(
            self._comprobar_obs, "ComprobarObs").start()

    def _comprobar_obs(self):
        from guyrapu.ui import ensayo_ventana
        try:
            obs_lanzador.asegurar_obs(
                ensayo_ventana._responde_obs,
                al_anunciar=lambda frase: self.ventana.en_hilo_principal(
                    anunciar, frase))
        except Exception as error:
            frase = obs_cliente.mensaje_de_fallo_obs(error)
            self._entregar(self._mostrar_fallo_obs, frase)
        else:
            self._entregar(self._mostrar_listo)

    def _entregar(self, funcion, *args):
        if self.ventana.cerrado:
            return
        self.ventana.en_hilo_principal(funcion, *args)

    def _mostrar_fallo_obs(self, frase):
        self.ventana.progreso(0)
        self.ventana.estado(frase, "error")
        self.ventana.ofrecer_accion(
            _(BOTON_REINTENTAR), self._lanzar_comprobacion)

    def _mostrar_listo(self):
        self.ventana.progreso(100)
        self.ventana.estado(_(TEXTO_LISTO), "listo")
        self.ventana.ofrecer_accion(_(BOTON_CREAR), self.crear_perfiles)

    def crear_perfiles(self):
        from guyrapu.ui import obs_ventana
        self.ventana.Close()
        obs_ventana.abrir_obs(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES, preparar=True)
