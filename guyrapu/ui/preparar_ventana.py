# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana Preparar Guyrapu: los pasos iniciales de voz y lectura."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico, paths, primera_vez
from guyrapu.core.config import APP_NAME
from guyrapu.core.idioma import _
from guyrapu.ui import (formulario, paleta, preparar_pasos, tecla_escape,
                        tema)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.guy import estampa
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.skin import letra
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)


class VentanaPreparar(wx.Dialog):
    """Ventana corta por pasos que deja elegido lo básico al empezar."""

    def __init__(self, parent, frame=None):
        self._main = parent if frame is None else frame
        super().__init__(parent, title=_("Preparar Guyrapu"),
                         name="VentanaPreparar")
        self._contexto = preparar_pasos.Contexto(self._main)
        self.pasos = [clase(self._contexto)
                      for clase in preparar_pasos.PASOS
                      if clase.corresponde(self._contexto)]
        self._indice = 0
        self._paneles = {}
        self._terminada = False
        self._etiqueta_siguiente = ""
        self.estampa = None
        self._crear_controles()
        if self.pasos:
            self._mostrar_paso(0, anunciar_ahora=True)
        self.SetClientSize((preparar_pasos.ANCHO_VENTANA,
                            preparar_pasos.ALTO_VENTANA))
        paleta.pintar_ventana(self)
        self.SetClientSize((preparar_pasos.ANCHO_VENTANA,
                            preparar_pasos.ALTO_VENTANA))
        self.Layout()
        self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.Bind(wx.EVT_CLOSE, self._al_cerrar)
        self.Bind(wx.EVT_SHOW, self._al_mostrar)

    def _crear_controles(self):
        self._panel = wx.Panel(self, name="PanelPreparar")
        horizontal = wx.BoxSizer(wx.HORIZONTAL)
        if not tema.ALTO_CONTRASTE:
            self.estampa = estampa.EstampaGuy(self._panel)
            horizontal.Add(self.estampa, 0, wx.EXPAND)
        self._derecha = wx.Panel(self._panel, name="PanelDerechaPreparar")
        horizontal.Add(self._derecha, 1, wx.EXPAND)
        self._panel.SetSizer(horizontal)

        vs = wx.BoxSizer(wx.VERTICAL)
        self.lbl_paso = self._texto(_("Paso"), letra.fuente(15), tema._T.dim)
        vs.Add(self.lbl_paso, 0, wx.EXPAND)
        self.lbl_titulo = self._texto("", letra.fuente(20, True),
                                      tema._T.text)
        vs.Add(self.lbl_titulo, 0, wx.EXPAND | wx.TOP,
               formulario.ETIQUETA_A_CONTROL)
        self.lbl_frase = self._texto("", letra.fuente(16), tema._T.text)
        vs.Add(self.lbl_frase, 0, wx.EXPAND | wx.TOP,
               formulario.ETIQUETA_A_CONTROL)

        self._cuerpo = wx.Panel(self._derecha, name="CuerpoPreparar")
        self._cuerpo_sizer = wx.BoxSizer(wx.VERTICAL)
        self._cuerpo.SetSizer(self._cuerpo_sizer)
        vs.Add(self._cuerpo, 1, wx.EXPAND | wx.TOP,
               formulario.CONTROL_A_ETIQUETA)

        self.btn_atras = self._boton(_("A&trás"), self._al_atras)
        self.btn_siguiente = self._boton(_("&Siguiente"), self._al_siguiente)
        self.btn_ahora_no = self._boton(_("&Ahora no"), self._al_ahora_no)
        self.btn_siguiente.SetDefault()
        tema.boton_principal(self.btn_siguiente)
        formulario.agregar_pie(
            vs, [self.btn_atras, self.btn_siguiente, self.btn_ahora_no])

        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(vs, 1, wx.EXPAND | wx.ALL, preparar_pasos.MARGEN)
        self._derecha.SetSizer(marco)

    def _texto(self, texto, fuente, color):
        control = wx.StaticText(self._derecha, label=texto, name=texto)
        control.SetFont(fuente)
        control.SetForegroundColour(color)
        return control

    @staticmethod
    def _poner_texto(control, texto):
        control.SetLabel(texto)
        control.SetName(texto)

    def _boton(self, etiqueta, manejador):
        boton = wx.Button(self._derecha, label=etiqueta,
                          name=nombre_de_etiqueta(etiqueta))
        self._poner_etiqueta(boton, etiqueta)
        boton.Bind(wx.EVT_BUTTON, manejador)
        return boton

    @staticmethod
    def _poner_etiqueta(boton, etiqueta):
        boton.SetLabel(etiqueta)
        nombre = nombre_de_etiqueta(etiqueta)
        boton.SetToolTip(nombre)
        nombre_accesible(boton, nombre)

    def _texto_anuncio(self, paso, indice):
        cuenta = _("Paso {n} de {total}").format(
            n=indice + 1, total=len(self.pasos))
        if paso.frase:
            return f"{cuenta}. {paso.titulo}. {paso.frase}"
        return f"{cuenta}. {paso.titulo}"

    def _mostrar_paso(self, indice, anunciar_ahora=False):
        if indice not in self._paneles:
            paso = self.pasos[indice]
            panel = paso.construir(self._cuerpo)
            paleta.pintar_ventana(panel)
            self._paneles[indice] = panel
            self._cuerpo_sizer.Add(panel, 1, wx.EXPAND)
        else:
            paso = self.pasos[indice]
            panel = self._paneles[indice]
        for posicion, otro in self._paneles.items():
            otro.Show(posicion == indice)
        self._indice = indice
        refrescar = getattr(paso, "refrescar", None)
        if callable(refrescar):
            refrescar()

        self._poner_texto(self.lbl_paso, _("Paso {n} de {total}").format(
            n=indice + 1, total=len(self.pasos)))
        self._poner_texto(self.lbl_titulo, paso.titulo)
        self._poner_texto(self.lbl_frase, paso.frase)
        self.lbl_frase.Wrap(self.FromDIP(
            preparar_pasos.ANCHO_VENTANA - preparar_pasos.ANCHO_FRANJA
            - 2 * preparar_pasos.MARGEN))
        self.SetTitle(_("Preparar {app}, paso {n} de {total}: {titulo}").format(
            app=APP_NAME, n=indice + 1, total=len(self.pasos),
            titulo=paso.titulo))

        ultimo = indice == len(self.pasos) - 1
        self.btn_atras.Show(indice > 0)
        self.btn_ahora_no.Show(not ultimo)
        self._acomodar_separacion_pie(ultimo)
        # Primero el foco: NVDA dice el nombre nuevo del botón que lo tiene.
        self._enfocar_paso()
        etiqueta = _("&Iniciar") if ultimo else _("&Siguiente")
        if etiqueta != self._etiqueta_siguiente:
            self._poner_etiqueta(self.btn_siguiente, etiqueta)
            self._etiqueta_siguiente = etiqueta
        self._cuerpo.Layout()
        self._derecha.Layout()
        if anunciar_ahora:
            anunciar(self._texto_anuncio(paso, indice))

    def _acomodar_separacion_pie(self, ultimo: bool) -> None:
        fila = self.btn_siguiente.GetContainingSizer()
        if fila is None:
            return
        elemento = fila.GetItem(self.btn_siguiente)
        if elemento is not None:
            elemento.SetBorder(0 if ultimo else formulario.ENTRE_BOTONES)

    def _enfocar_paso(self):
        if not self.pasos:
            return
        control = self.pasos[self._indice].primer_control()
        if control is not None:
            try:
                control.SetFocus()
            except Exception as exc:
                logger.debug("no se pudo enfocar el primer control: %s", exc)

    def _al_mostrar(self, evento):
        if evento.IsShown():
            self._enfocar_paso()
        evento.Skip()

    def _al_tecla(self, evento):
        codigo = evento.GetKeyCode()
        if tecla_escape.es_escape(codigo):
            self._cerrar_con_aviso()
            return
        evento.Skip()

    def _al_atras(self, evento=None):
        if self._indice > 0:
            self._mostrar_paso(self._indice - 1, anunciar_ahora=True)

    def _al_siguiente(self, evento=None):
        if not self.pasos:
            return
        paso = self.pasos[self._indice]
        if not paso.guardar():
            return
        if self._indice == len(self.pasos) - 1:
            self._empezar()
        else:
            self._mostrar_paso(self._indice + 1, anunciar_ahora=True)

    def _al_ahora_no(self, evento=None):
        self._cerrar_con_aviso()

    def _cerrar_con_aviso(self):
        self._marcar_hecha()
        anunciar(_("Puedes volver a abrirlo desde el menú Ayuda."))
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()

    def _empezar(self):
        self._marcar_hecha()
        if self.IsModal():
            self.EndModal(wx.ID_OK)
        else:
            self.Hide()
        try:
            self._main.txt_url.SetFocus()
        except Exception as exc:
            logger.debug("no se pudo enfocar el campo de dirección: %s", exc)

    def _al_cerrar(self, evento):
        if self._terminada:
            evento.Skip()
            return
        self._marcar_hecha()
        anunciar(_("Puedes volver a abrirlo desde el menú Ayuda."))
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            evento.Skip()

    def _marcar_hecha(self):
        if self._terminada:
            return
        self._terminada = True
        try:
            if not primera_vez.marcar_hecha(paths.config_ini()):
                logger.warning("No se pudo marcar la preparación como hecha.")
        except Exception as exc:
            logger.warning("No se pudo marcar la preparación como hecha: %s",
                           exc)
        try:
            self._main._config["preparacion"] = primera_vez.HECHA
        except Exception as exc:
            logger.debug("no se pudo actualizar preparación en memoria: %s",
                         exc)


def abrir(frame, con_sonido: bool = False):
    """Abre la ventana modal y, si se empezó, enfoca el campo de dirección."""
    if con_sonido:
        _snd.reproducir("aviso")
    ventana = VentanaPreparar(frame)
    try:
        resultado = ventana.ShowModal()
    finally:
        ventana.Destroy()
    if resultado == wx.ID_OK:
        if ventana._contexto.transmitir:
            from guyrapu.obs import obs_lanzador
            from guyrapu.ui import instalar_obs, obs_ventana

            if obs_lanzador.ruta_obs():
                obs_ventana.abrir_obs(
                    frame, frame, pestana=obs_ventana.PESTANA_PERFILES,
                    preparar=True)
            else:
                instalar_obs.abrir(frame, empezar=True)
        else:
            try:
                frame.txt_url.SetFocus()
            except Exception as exc:
                logger.debug("no se pudo enfocar el campo de dirección: %s", exc)
